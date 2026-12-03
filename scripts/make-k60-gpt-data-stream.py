#!/usr/bin/env python3
"""GPT-wrap a bare APFS container for the K60 Data window, streaming and sparse.

`make-k60-gpt-data-image.py` reads the container with `read_bytes()` and then
allocates a bytearray of the whole image, so it dies with MemoryError on
anything past a couple of GiB -- which is exactly the wall
`docs/archive/DATA-SPACE-2026-10-31.md` predicted for the 22 GiB plan ("the GPT
wrapper currently reads the whole image and reallocates bytearrays; change it to
streaming/sparse writes before building for real").

The layout here is byte-identical to that script's: protective MBR at LBA 0,
primary header at LBA 1, primary table at LBA 2..33, 1 MiB of lead space, the
APFS partition from LBA 2048, the backup table and header in the last 1 MiB, the
same disk/partition GUIDs and the same `K60 Data` entry.  What changes is how
the bytes get there: the container is copied in chunks, empty chunks are left as
holes, and every region actually written is also recorded as a 4 KiB-aligned
segment.

Those segments are what the on-device install needs.  Writing a 20 GiB window
over adb means streaming 20 GiB; writing only the segments that are not zero
means streaming a few tens of MiB, because APFS never reads a block it has not
allocated.  `--payload` collects the segment bytes in segment order and
`--seeks` writes `src_4k dst_4k count_4k` lines, the format
`scripts/data2g-stream.sh` already uses.
"""
import argparse
import binascii
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

LBA = 512
GPT_ENTRIES = 128
GPT_ENTRY_SIZE = 128
GPT_ENTRY_SECTORS = GPT_ENTRIES * GPT_ENTRY_SIZE // LBA        # 32
APFS_TYPE = '7C3457EF-0000-11AA-AA11-00306543ECAC'
SEGMENT = 4096
CHUNK = 8 << 20


def guid_bytes(text):
    h = text.replace('-', '')
    if len(h) != 32:
        raise SystemExit(f'bad GUID: {text}')
    raw = bytes.fromhex(h)
    return raw[0:4][::-1] + raw[4:6][::-1] + raw[6:8][::-1] + raw[8:]


def crc32(data):
    return binascii.crc32(data) & 0xFFFFFFFF


def protective_mbr(total_sectors):
    mbr = bytearray(LBA)
    entry = bytearray(16)
    entry[0] = 0x00
    entry[1:4] = b'\x00\x02\x00'
    entry[4] = 0xEE
    entry[5:8] = b'\xff\xff\xff'
    entry[8:12] = struct.pack('<I', 1)
    entry[12:16] = struct.pack('<I', min(total_sectors - 1, 0xFFFFFFFF))
    mbr[446:462] = entry
    mbr[510:512] = b'\x55\xAA'
    return bytes(mbr)


def gpt_header(current_lba, backup_lba, first_usable, last_usable,
               entries_lba, disk_guid, entries_crc, header_size=92):
    header = bytearray(LBA)
    struct.pack_into('<8sIIIIQQQQ16sQIII', header, 0,
                     b'EFI PART', 0x00010000, header_size, 0, 0,
                     current_lba, backup_lba, first_usable, last_usable,
                     guid_bytes(disk_guid), entries_lba,
                     GPT_ENTRIES, GPT_ENTRY_SIZE, entries_crc)
    struct.pack_into('<I', header, 16, crc32(bytes(header[:header_size])))
    return bytes(header)


def plan(total_sectors, apfs_bytes, spare_mib, disk_guid, part_guid):
    apfs_sectors = -(-apfs_bytes // LBA)
    lead_sectors = 2048
    tail_sectors = (spare_mib * 1024 * 1024) // LBA
    total = lead_sectors + apfs_sectors + tail_sectors
    first_lba = lead_sectors
    last_lba = lead_sectors + apfs_sectors - 1
    entries = bytearray(GPT_ENTRIES * GPT_ENTRY_SIZE)
    struct.pack_into('<16s16sQQQ72s', entries, 0,
                     guid_bytes(APFS_TYPE), guid_bytes(part_guid),
                     first_lba, last_lba, 0, 'K60 Data'.encode('utf-16-le'))
    entries_crc = crc32(bytes(entries))
    primary = gpt_header(1, total - 1, 34, total - GPT_ENTRY_SECTORS - 2,
                         2, disk_guid, entries_crc)
    backup_entries_lba = total - 1 - GPT_ENTRY_SECTORS
    backup = gpt_header(total - 1, 1, 34, total - GPT_ENTRY_SECTORS - 2,
                        backup_entries_lba, disk_guid, entries_crc)
    return dict(total_sectors=total, total_bytes=total * LBA,
                lead_bytes=lead_sectors * LBA,
                apfs_sectors=apfs_sectors, apfs_bytes=apfs_bytes,
                first_lba=first_lba, last_lba=last_lba,
                entries=bytes(entries), entries_crc=entries_crc,
                primary=primary, backup=backup,
                backup_entries_lba=backup_entries_lba,
                mbr=protective_mbr(total))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--apfs', type=Path, required=True, help='bare APFS container')
    p.add_argument('--output', type=Path, required=True, help='sparse GPT disk image')
    p.add_argument('--spare-mib', type=int, default=1)
    p.add_argument('--payload', type=Path, help='concatenated non-empty segments')
    p.add_argument('--seeks', type=Path, help='"src_4k dst_4k count_4k" plan')
    p.add_argument('--json', type=Path, help='report')
    a = p.parse_args()
    if a.output.exists():
        raise SystemExit(f'refusing to overwrite {a.output}')

    apfs_size = a.apfs.stat().st_size
    with a.apfs.open('rb') as handle:
        head = handle.read(64)
    if head[32:36] != b'NXSB':
        raise SystemExit(f'{a.apfs} is not an APFS container (no NXSB at offset 32)')
    if apfs_size % SEGMENT:
        raise SystemExit(f'{a.apfs} is not 4 KiB aligned ({apfs_size} bytes)')

    disk_guid = '4B363044-4154-4131-3030-000000000001'
    part_guid = '4B363044-4154-4131-3030-000000000002'
    lay = plan(0, apfs_size, a.spare_mib, disk_guid, part_guid)
    total = lay['total_bytes']

    # Two 4 KiB-aligned zones, each written once.  Emitting the MBR, the primary
    # header and the primary table as three separate blocks looked correct but
    # the later blocks' zero padding overwrote the earlier ones, leaving LBA 0..1
    # zeroed -- a window the driver accepts and the GPT then rejects.
    head_end = (2 + GPT_ENTRY_SECTORS) * LBA
    head = bytearray(head_end)
    head[0:LBA] = lay['mbr']
    head[LBA:2 * LBA] = lay['primary']
    head[2 * LBA:head_end] = lay['entries']
    head_off = 0

    tail_off = lay['backup_entries_lba'] * LBA
    tail = bytearray(lay['total_bytes'] - tail_off)
    tail[0:len(lay['entries'])] = lay['entries']
    tail[len(tail) - LBA:] = lay['backup']
    regions = [(head_off, bytes(head)), (tail_off, bytes(tail))]

    segments = []            # (dst_offset, length) in window bytes, 4 KiB aligned
    payload_bytes = 0

    out = a.output.open('wb')
    pay = a.payload.open('wb') if a.payload else None
    seek_lines = []

    def emit(dst, data):
        nonlocal payload_bytes
        if not data or data.count(0) == len(data):
            return
        if dst % SEGMENT:
            raise SystemExit(f'segment not 4 KiB aligned: {dst}')
        if len(data) % SEGMENT:
            raise SystemExit(f'segment not 4 KiB sized: {len(data)}')
        out.seek(dst)
        out.write(data)
        if pay:
            pay.write(data)
            seek_lines.append('%d %d %d' % (payload_bytes // SEGMENT,
                                            dst // SEGMENT, len(data) // SEGMENT))
        payload_bytes += len(data)
        segments.append((dst, len(data)))

    out.truncate(total)
    for dst, data in regions:
        block_start = dst // SEGMENT * SEGMENT
        prefix = dst - block_start
        padded = bytearray(prefix) + bytearray(data)
        padded.extend(b'\x00' * ((-len(padded)) % SEGMENT))
        emit(block_start, bytes(padded))

    with a.apfs.open('rb') as src:
        offset = 0
        while offset < apfs_size:
            data = src.read(CHUNK)
            if not data:
                break
            if data.count(0) != len(data):
                emit(lay['lead_bytes'] + offset, data)
            offset += len(data)

    out.flush()
    os.fsync(out.fileno())
    out.close()
    if pay:
        pay.flush()
        os.fsync(pay.fileno())
        pay.close()

    if a.seeks:
        a.seeks.write_text('\n'.join(seek_lines) + '\n')

    digest = hashlib.sha256()
    with a.output.open('rb') as handle:
        while True:
            block = handle.read(CHUNK)
            if not block:
                break
            digest.update(block)

    report = dict(apfs=str(a.apfs), apfs_bytes=apfs_size,
                  output=str(a.output), output_bytes=total,
                  total_sectors=lay['total_sectors'],
                  partition=dict(first_lba=lay['first_lba'], last_lba=lay['last_lba'],
                                 type_guid=APFS_TYPE, name='K60 Data'),
                  segments=len(segments), segment_bytes=sum(s for _, s in segments),
                  payload_bytes=payload_bytes,
                  payload_image_sha256=digest.hexdigest(),
                  on_disk_bytes=a.output.stat().st_blocks * 512,
                  kernel_cap_bytes=0x600000000,
                  fits_kernel_cap=total <= 0x600000000)
    if a.json:
        a.json.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
