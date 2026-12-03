#!/usr/bin/env python3
"""Replace the K60 Data window in the unixnu SHNGROOT with a streamed, larger one.

`install-k60-ufs-data.py` adds the *first* Data window and pushes the whole
image; both are wrong for the repair this exists for.  The Data window on this
board is already present at 7420 MiB (a 34 MiB fresh-install seed, because a
22 GiB-class window was replaced by flashing a three-window image), and pushing
20 GiB over adb to rewrite it is neither necessary nor safe.

So this script keeps that script's gates verbatim -- geometry from board
constants, SHNGROOT version/count, window names, no holders, not mounted, guards
against eating the tail reserve -- and changes only the write:

  * the new window is a list of non-empty 4 KiB-aligned segments (payload +
    "src_4k dst_4k count_4k"), so a 20 GiB window costs about 25 MiB of transfer;
    APFS never reads a block it has not allocated, so untouched bytes stay
    whatever the previous window left there;
  * the data segments are written first and the single SHNGROOT block last, so a
    run that dies halfway leaves the device pointing at the old window;
  * after the write the SHNGROOT block and every segment are read back from the
    device and compared byte for byte.

`--dry-run` prints the plan and writes nothing.
"""
import argparse
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

FIRST_4K = 53342976
LAST_4K = 61731583
BLOCK = 4096
PARTITION_BYTES = (LAST_4K - FIRST_4K + 1) * BLOCK        # 32 GiB
TARGET = '/dev/block/by-name/unixnu'
GUARD_BYTES = 16 * 1024 ** 2
TAIL_RESERVE = 1024 ** 3
ENTRY = 128
HEADER = 4096
KERNEL_CAP = 0x600000000                                  # patch 0302


def adb_local_path(path, adb_exe):
    path = Path(path)
    if str(adb_exe).lower().endswith('.exe'):
        out = subprocess.run(['wslpath', '-w', str(path)], capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    return str(path)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--adb', type=Path, required=True)
    p.add_argument('--serial', required=True)
    p.add_argument('--payload', type=Path, required=True,
                   help='concatenated non-empty segment bytes')
    p.add_argument('--seeks', type=Path, required=True,
                   help='"src_4k dst_4k count_4k", dst relative to the window')
    p.add_argument('--offset', type=lambda v: int(v, 0), default=7420 * 1024 * 1024)
    p.add_argument('--size', type=lambda v: int(v, 0), required=True,
                   help='declared window size (GPT image bytes)')
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()

    adb = [str(a.adb), '-s', a.serial]
    out = a.output_dir
    out.mkdir(parents=True, exist_ok=True)
    log = {}

    def run(args, **kw):
        return subprocess.run(args, check=True, capture_output=True, text=True, **kw)

    def run_bytes(args):
        return subprocess.run(args, check=True, capture_output=True).stdout

    def shell(command):
        return run(adb + ['exec-out', 'su', '-c', command]).stdout

    size = a.size
    if size % BLOCK or a.offset % BLOCK:
        raise SystemExit('window offset/size must be 4 KiB aligned')
    if size > KERNEL_CAP:
        raise SystemExit(f'window {size} exceeds the kernel cap {KERNEL_CAP} (patch 0302)')
    if a.offset + size > PARTITION_BYTES - TAIL_RESERVE:
        raise SystemExit('window would eat the 1 GiB tail reserve')
    if a.offset < GUARD_BYTES:
        raise SystemExit('window starts below the 16 MiB guard')

    partition = int(shell(f'blockdev --getsize64 {TARGET}').strip())
    if partition != PARTITION_BYTES:
        raise SystemExit(f'unixnu is {partition} bytes, board says {PARTITION_BYTES}')
    # `unixnu` is only a by-name symlink; /sys/class/block/unixnu does not exist,
    # and `su -c` folds ls's error into stdout, so testing that path directly
    # always looks like "holders present".  Resolve the real node first.
    node = shell(f'basename "$(readlink -f {TARGET})"').strip()
    holders = shell(f'ls /sys/class/block/{node}/holders 2>/dev/null').strip()
    if holders:
        raise SystemExit(f'unixnu ({node}) has active device-mapper holders: {holders}')
    mounts = shell('cat /proc/mounts').splitlines()
    if any(line.split() and line.split()[0] in (TARGET, '/dev/block/' + node) for line in mounts):
        raise SystemExit('unixnu must be unmounted')

    raw = run_bytes(adb + ['exec-out', 'su', '-c', f'dd if={TARGET} bs=4096 count=1 status=none'])
    if len(raw) != HEADER or raw[:8] != b'SHNGROOT':
        raise SystemExit('existing SHNGROOT directory unavailable')
    version, count, total = struct.unpack_from('<IIQ', raw, 8)
    if version != 1 or count not in (2, 3) or total > PARTITION_BYTES:
        raise SystemExit('unsupported SHNGROOT directory')
    records = []
    for i in range(count):
        name, offset, length, block, flags = struct.unpack_from('<32sQQII', raw, 24 + ENTRY * i)
        records.append(dict(name=name.split(b'\0')[0].decode('ascii'),
                            offset=offset, size=length, block=block, flags=flags))
    for r in records:
        if r['block'] != 512 or r['flags'] != 1 or not r['size']:
            raise SystemExit(f"invalid window geometry: {r['name']}")
    names = {r['name'] for r in records}
    if names != {'OS', 'SystemOS', 'Data'}:
        raise SystemExit(f'expected OS/SystemOS/Data, found {sorted(names)}')
    old = next(r for r in records if r['name'] == 'Data')
    if old['offset'] != a.offset:
        raise SystemExit(f"existing Data window is at {old['offset']}, not {a.offset}")
    if any(r['name'] != 'Data' and r['offset'] + r['size'] > a.offset for r in records):
        raise SystemExit('OS/SystemOS overlap the Data window')
    if a.offset + size > PARTITION_BYTES:
        raise SystemExit('window runs past the partition')

    segments = []
    payload_size = a.payload.stat().st_size
    consumed = 0
    for line in a.seeks.read_text().splitlines():
        if not line.strip():
            continue
        src, dst, cnt = (int(x) for x in line.split())
        src_off, dst_off, n = src * BLOCK, dst * BLOCK, cnt * BLOCK
        if src_off != consumed:
            raise SystemExit(f'payload is not contiguous at segment {src_off}')
        if dst_off % BLOCK or n % BLOCK:
            raise SystemExit('segment is not 4 KiB aligned')
        if dst_off + n > size:
            raise SystemExit('segment runs past the window end')
        segments.append((src_off, dst_off, n))
        consumed += n
    if consumed != payload_size:
        raise SystemExit(f'segments cover {consumed} bytes, payload is {payload_size}')

    header = bytearray(raw)
    for i in range(count):
        name = struct.unpack_from('<32s', header, 24 + ENTRY * i)[0].split(b'\0')[0].decode()
        if name == 'Data':
            struct.pack_into('<32sQQII32s40s', header, 24 + ENTRY * i,
                             b'Data', a.offset, size, 512, 1, bytes(32), bytes(40))
    end = a.offset + size
    struct.pack_into('<IIQ', header, 8, 1, count, max(total, end))
    header[4064:] = hashlib.sha256(bytes(header[:4064])).digest()

    plan = dict(partition=partition, target=TARGET,
                windows=records,
                old_data=dict(offset=old['offset'], size=old['size']),
                new_data=dict(offset=a.offset, size=size),
                segments=len(segments), payload_bytes=payload_size,
                payload_sha256=hashlib.sha256(a.payload.read_bytes()).hexdigest(),
                shngroot_before=raw.hex()[:64] + '...',
                shngroot_after_sha256=hashlib.sha256(bytes(header)).hexdigest(),
                dry_run=a.dry_run)
    print(json.dumps(plan, indent=2), flush=True)
    out.joinpath('plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    out.joinpath('shngroot-before.bin').write_bytes(raw)
    out.joinpath('shngroot-after.bin').write_bytes(bytes(header))
    if a.dry_run:
        print('dry run: nothing written', flush=True)
        return 0

    remote = '/data/local/tmp/k60-data-20g-payload.bin'
    run(adb + ['push', adb_local_path(a.payload, a.adb), remote])
    staged = int(shell(f'stat -c %s {remote}').strip())
    if staged != payload_size:
        raise SystemExit(f'pushed payload is {staged} bytes, expected {payload_size}')
    remote_header = '/data/local/tmp/k60-shngroot-after.bin'
    run(adb + ['push', adb_local_path(out / 'shngroot-after.bin', a.adb), remote_header])

    written = []
    try:
        for index, (src_off, dst_off, n) in enumerate(segments):
            absolute_4k = (a.offset + dst_off) // BLOCK
            cmd = (f'dd if={remote} of={TARGET} bs=4096 skip={src_off // BLOCK} '
                   f'seek={absolute_4k} count={n // BLOCK} conv=notrunc')
            shell(cmd)
            written.append(dict(segment=index, dst=a.offset + dst_off, bytes=n))
            print(f'  segment {index}: {n} B -> 0x{a.offset + dst_off:x}', flush=True)

        # read every segment back before the directory is committed
        mismatches = 0
        for index, (src_off, dst_off, n) in enumerate(segments):
            absolute_4k = (a.offset + dst_off) // BLOCK
            back = run_bytes(adb + ['exec-out', 'su', '-c',
                                     f'dd if={TARGET} bs=4096 skip={absolute_4k} count={n // BLOCK} status=none'])
            expect = a.payload.open('rb')
            expect.seek(src_off)
            want = expect.read(n)
            expect.close()
            if back != want:
                mismatches += 1
                print(f'  READBACK MISMATCH segment {index}', flush=True)
        if mismatches:
            raise SystemExit('readback failed; SHNGROOT NOT committed, device still boots the old window')

        shell(f'dd if={remote_header} of={TARGET} bs=4096 count=1 conv=notrunc')
        shell('sync')
        back = run_bytes(adb + ['exec-out', 'su', '-c', f'dd if={TARGET} bs=4096 count=1 status=none'])
        if back != bytes(header):
            raise SystemExit('SHNGROOT readback differs from what was written')
        print('SHNGROOT committed and verified', flush=True)
    finally:
        shell(f'rm -f {remote} {remote_header}')

    plan['state'] = 'installed'
    plan['written'] = written
    out.joinpath('installation.json').write_text(json.dumps(plan, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
