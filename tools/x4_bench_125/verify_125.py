#!/usr/bin/env python3
"""Offline X4 Pro 0.1.125 pair and resident launch contract checks."""
import argparse
import json
from pathlib import Path, PurePosixPath
import struct
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
if (HERE.parent / "x4_bench_124").is_dir():
    sys.path.insert(0, str(HERE.parent / "x4_bench_124"))
from verify_x4 import (FACTORY, SD, LOCKS, check, sha, match, unpack_store,
                       validate_feed, verify_card)


def descriptor(elf, role, name):
    # Runtime resolves the public object via .dynsym, not the debug symbol table.
    shoff = struct.unpack_from("<I", elf, 32)[0]
    size, count = struct.unpack_from("<HH", elf, 46)
    check(size == 40 and shoff + size*count <= len(elf), name + " sections")
    sections = [struct.unpack_from("<10I", elf, shoff + i*size) for i in range(count)]
    found = []
    for section in sections:
        if section[1] != 11:
            continue
        strings = sections[section[6]]
        pool = elf[strings[4]:strings[4]+strings[5]]
        check(section[9] == 16, name + " symbol size")
        for i in range(section[4], section[4]+section[5], 16):
            off, addr, length, info, vis, ix = struct.unpack_from("<IIIBBH", elf, i)
            if pool[off:].split(b"\0", 1)[0] != b"risc_resident_app_descriptor_v1":
                continue
            check(0 < ix < count and info == 17 and vis == 0 and length == 16,
                  name + " descriptor export")
            target = sections[ix]
            pos = addr - target[3]
            check(target[1] == 1 and target[2] & 6 == 2 and 0 <= pos <= target[5]-16,
                  name + " descriptor bounds")
            found.append(struct.unpack_from("<4I", elf, target[4]+pos))
    check(found == [(1, 16, role, 0)], name + " missing or wrong resident descriptor")


def verify(root, card=None):
    evidence = root / "evidence"
    locked = {}
    for name in ("pair-admission.json", "native-packages-v1.json"):
        data = (evidence / name).read_bytes()
        check(sha(data) == LOCKS[name], "baseline " + name)
        locked[name] = json.loads(data)
    pair = json.loads((root / "pair-125.json").read_bytes())
    image = (root / FACTORY).read_bytes()
    check(len(image) == 0x1000000 and sha(image) == pair["sha256"], "factory SHA-256")
    raw = image[0x2f0000:0x800000]
    files = unpack_store(raw)
    cohort = json.loads(files["cohort.json"])
    fw = image[0x10000:0x10000+cohort["firmware_size"]]
    check(cohort == pair["cohort"] and cohort["version"] == "0.1.125" and
          cohort["runtime_version"] == "0.4.16" and sha(fw) == cohort["firmware_sha256"]
          and ("X4_SOURCE=" + cohort["source_revision"]).encode() in fw
          and ("RTE_SOURCE=" + pair["runtime"]).encode() in fw, "firmware cohort")
    record = struct.pack("<6I32s32sI", 0x314b4252, 1, 0, len(fw), len(raw), 2,
                         bytes.fromhex(sha(fw)), bytes.fromhex(sha(raw)), 0)
    check(image[0xff2000:0xff2060] == record + struct.pack("<I", zlib.crc32(record)), "bank 0")
    a = locked["pair-admission.json"]
    sd = root / SD
    match(sd.read_bytes(), a["sd_archive"], "SD archive")
    table = a["payload_files"]
    with zipfile.ZipFile(sd) as archive:
        check(len(archive.namelist()) == len(table) == 78 and set(archive.namelist()) == set(table),
              "SD file inventory")
        payload = {k: archive.read(k) for k in table}
    for name, content in payload.items():
        match(content, table[name], name)
    boot = json.loads(files["boot.json"])
    roles = boot["resident_shell"]
    admitted = {roles["host"]: 1, **dict.fromkeys(roles["foreground"], 2)}
    check(len(admitted) == 25 and len(roles["legacy"]) == 3, "role counts")
    seen = set()
    apps, drivers, external = {}, {}, set()
    for section, items in [("app_capabilities", apps), ("drivers", drivers)]:
        for row in boot[section]:
            path = PurePosixPath(row["manifest"])
            manifest = json.loads(files[str(path)])
            key = manifest["id"]
            check(key not in items and manifest["architecture"] == "xtensa-esp32s3", key)
            src = row.get("image_source")
            internal = str(path.with_name(manifest["file_name"]))
            if src:
                name = src["path"]
                check(src["volume_instance"] == 9 and name not in external, name)
                external.add(name)
                elf = payload[name]
                if items is apps:
                    check(payload[str(PurePosixPath(name).with_name("manifest.json"))] == files[str(path)], key)
                else:
                    check(elf == files[internal], "driver mirror " + key)
            else:
                name, elf = internal, files[internal]
            check(elf[:6] == b"\x7fELF\x01\x01" and struct.unpack_from("<H", elf, 18)[0] == 94, name)
            if items is apps:
                app = manifest["file_name"]
                check(app not in seen, app)
                seen.add(app)
                if app in admitted:
                    descriptor(elf, admitted[app], app)
                caps = lambda entries: {(r["capability"], r["api"]) for r in entries}
                check(caps(manifest["requires"]) <= caps(row["grants"]), "missing grant " + key)
            items[key] = dict(version=manifest["version"], location="SD" if src else "internal",
                              path=name, bytes=len(elf), sha256=sha(elf))
    check((len(apps), len(drivers), len(external)) == (28, 33, 49), "boot coverage")
    labels = validate_feed(locked["native-packages-v1.json"], apps, drivers)
    check(seen == set(admitted) | set(roles["legacy"]), "launch policy coverage")
    check(apps["file_browser"]["version"] == "1.5.39" and
          apps["file_browser"]["sha256"] == pair["files_sha256"], "Files")
    if card is not None:
        verify_card(card, table)
    return dict(apps=apps, drivers=drivers, store=labels, resident=admitted, legacy=roles["legacy"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE)
    parser.add_argument("--card", type=Path)
    args = parser.parse_args()
    verify(args.kit, args.card)
    print("PASS   X4 Pro 0.1.125 | 78 SD files | 18 store apps | 25 resident + 3 legacy | 33 drivers")
