#!/usr/bin/env python3
"""Rewrite inode owner/group inside an APFS container, then fix block checksums.

macOS refuses to honour chown on a hdiutil-attached raw image (the volume is mounted
noowners, so chown returns 0 and writes nothing).  The Data seed therefore keeps the
uid 99 that the Mac wrote, and every iOS process that runs as uid 501 or 0 cannot
create a single child directory -- which is what kills fileproviderd and friends.

So the fix happens at the APFS level instead: walk the file-system tree's leaf nodes,
rewrite the owner/group fields of each inode record, and recompute the Fletcher-64 of
every block touched.  `--dry-run` reports what it would change.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, "/root/k60/UniXNU-mondrian/tools/apfs")
import apfs

OBJ_ID_MASK = 0x0FFFFFFFFFFFFFFF
OBJ_TYPE_SHIFT = 60
OBJ_TYPE_INODE = 3
INODE_OWNER_OFF = 72
INODE_GROUP_OFF = 76

# Top-level directories that iOS keeps as root-owned (from the OS volume template).
SYSTEM_TOP = {
    "root", "db", "log", "logs", "Keychains", "keybags", "preferences", "audit",
    "installd", "pong", "vm", "folders", "select", "protected", "datamigrator",
    "staged_system_apps", "wireless", "dextcores", "hardware", "networkd", "empty",
    "MobileAsset", "MobileDevice", "MobileSoftwareUpdate", "Managed Preferences",
    "msgs", "buddy",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()

    path = Path(a.image)
    c = apfs.Container(str(path))
    v = c.volumes()[0]
    bs = c.block_size
    tree = v.tree

    # 1. oid -> path
    oid_path = {v.lookup('/')[0]: "/"}

    def walk_dirs(oid, p, depth=0):
        if depth > 9:
            return
        try:
            ents = v.dir_entries(oid)
        except Exception:
            return
        for name, o2, t in ents:
            if name in ('.', '..'):
                continue
            cp = f"{p.rstrip('/')}/{name}"
            oid_path.setdefault(o2, cp)
            try:
                ino = v.inode(o2)
            except Exception:
                continue
            if ino.is_dir:
                walk_dirs(o2, cp, depth + 1)

    walk_dirs(v.lookup('/')[0], "")
    print(f"路径条目 {len(oid_path)}", flush=True)

    def target(oid):
        p = oid_path.get(oid)
        if p is None:
            return (501, 501)
        if p == "/":
            return (0, 0)
        top = p.strip('/').split('/')[0]
        if p.startswith("/mobile"):
            return (501, 501)
        if top in SYSTEM_TOP:
            return (0, 0)
        return (501, 501)

    # 2. walk the tree's leaves
    seen_leaves = 0
    changed_blocks = 0
    changed_inodes = 0
    buf_cache = {}

    def load(addr):
        if addr not in buf_cache:
            with path.open("rb") as f:
                f.seek(addr * bs)
                buf_cache[addr] = bytearray(f.read(bs))
        return buf_cache[addr]

    to_write = []

    def visit(node, depth=0):
        nonlocal seen_leaves, changed_blocks, changed_inodes
        if depth > 12:
            return
        if node.is_leaf:
            seen_leaves += 1
            blk = load(node.addr)
            dirty = False
            for i in range(node.nkeys):
                koff = struct.unpack_from("<H", blk, node.toc_off + 8 * i)[0]
                klen, voff, vlen = struct.unpack_from("<HHH", blk, node.toc_off + 8 * i + 2)
                if voff == 0xFFFF:
                    continue
                k = struct.unpack_from("<Q", blk, node.key_base + koff)[0]
                obj_id = k & OBJ_ID_MASK
                rtype = k >> OBJ_TYPE_SHIFT
                if rtype != OBJ_TYPE_INODE:
                    continue
                vpos = node.val_end - voff
                if vpos < 0 or vpos + vlen > len(blk) or vlen < 84:
                    continue
                uid, gid = target(obj_id)
                cur_u, cur_g = struct.unpack_from("<II", blk, vpos + INODE_OWNER_OFF)
                if cur_u == uid and cur_g == gid:
                    continue
                struct.pack_into("<II", blk, vpos + INODE_OWNER_OFF, uid, gid)
                changed_inodes += 1
                dirty = True
                if a.verbose and changed_inodes <= 20:
                    print(f"    {oid_path.get(obj_id,'?')}: {cur_u}:{cur_g} -> {uid}:{gid}", flush=True)
            if dirty:
                blk[0:8] = apfs.fletcher64(bytes(blk[8:])).to_bytes(8, "little")
                to_write.append((node.addr, bytes(blk)))
                changed_blocks += 1
        else:
            for i in range(node.nkeys):
                visit(tree.child(node, i), depth + 1)

    visit(tree.root)
    print(f"leaf 块 {seen_leaves}，改动 inode {changed_inodes}，改动块 {changed_blocks}", flush=True)

    if a.dry_run:
        print("dry run：不写盘")
        c.close()
        return 0

    with path.open("r+b") as f:
        for addr, data in to_write:
            f.seek(addr * bs)
            f.write(data)
        f.flush()
        import os
        os.fsync(f.fileno())
    print(f"已写回 {len(to_write)} 个块", flush=True)
    c.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
