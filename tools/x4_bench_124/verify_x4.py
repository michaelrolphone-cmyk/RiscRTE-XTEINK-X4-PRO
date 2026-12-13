#!/usr/bin/env python3
"""Read-only offline checker for the exact X4 Pro 0.1.124 bench pair."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct
import sys
import zipfile

SOURCE = "6cfe184f07116be2ad8195c7ab1b7eb2eb033970"
FACTORY = "factory-candidate-erases-data-0x0.bin"
SD = "X4-0.1.124-Complete-SD-Keep-Existing.zip"
LOCKS = {
    "pair-admission.json": "c19fdf7b3cb3f6c28e19300331e2d49c5f585ade763bccf5c6fff5f7ba0e85e7",
    "native-packages-v1.json": "e0895d3b3ba177b4ea047cc08a43e8ec7aafe0716cb9779fcc183519295f9743",
    "source-lock.json": "542952ef35957d422cc44c38a6fb75fb4199a9c426acddabc58fd3272d979898",
    "payload-transport-normal.json": "d8bd80f218efbb1dc61396ec2fa86ac2291eeff2e4e9309bb64ca588f348d791",
    "payload-transport-sanitized.json": "7a74865f6e041cbff5d4d2b8f0b7be8b4360957c61bf29bf0989fd9b14dc57e8",
}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def match(raw, row, label):
    check(len(raw) == row["bytes"] and sha(raw) == row["sha256"], label)


def unpack_store(raw):
    """Decode this pinned clean IDF SPIFFS layout, including index page chains."""
    pages = {}
    indices = {}
    for offset in range(0, len(raw), 4096):
        for slot, obj in enumerate(struct.unpack_from("<15H", raw, offset), 1):
            if obj == 0xffff:
                continue
            addr = offset + slot * 256
            page = raw[addr:addr+256]
            oid, span, flags = struct.unpack_from("<HHB", page)
            check(obj == oid, "SPIFFS lookup")
            if obj & 0x8000:
                chain = indices.setdefault(obj & 0x7fff, {})
                check(flags == 0xf8 and span not in chain, "SPIFFS index")
                chain[span] = page
            else:
                check(flags == 0xfc, "SPIFFS data")
                pages[addr // 256] = (obj, span, page[5:])
    files = {}
    for obj, chain in indices.items():
        first = chain[0]
        length = struct.unpack_from("<I", first, 8)[0]
        name = first[13:45].split(b"\0")[0].decode("ascii").lstrip("/")
        check(name and name not in files, "SPIFFS file name")
        refs = []
        for number in range(len(chain)):
            start = 49 if number == 0 else 8
            refs.extend(n for n, in struct.iter_unpack("<H", chain[number][start:255 if start == 49 else 256])
                        if n != 0xffff)
        check(len(refs) == (length + 250) // 251, name + " index length")
        data = bytearray()
        for span, ref in enumerate(refs):
            owner, index, chunk = pages.pop(ref)
            check((owner, index) == (obj, span), name + " page ownership")
            data.extend(chunk)
        files[name] = bytes(data[:length])
    check(not pages and len(files) == 107, "unreferenced pages or wrong boot file count")
    return files


def verify_card(folder, files):
    for name, row in files.items():
        p = folder
        for part in PurePosixPath(name).parts:
            p = p / part
            check(not p.is_symlink(), "symlink on card: " + name)
        check(p.is_file() and p.stat().st_size == row["bytes"], "missing or wrong length: " + name)
        match(p.read_bytes(), row, "card content: " + name)


def validate_feed(feed, apps, drivers):
    check(feed["product"] == "xteink-x4-pro" and len(feed["apps"]) == 18, "X4 feed")
    labels = {}
    for item in feed["apps"]:
        m = item["manifest"]
        key = m["id"]
        check(key not in labels and key in apps, "missing or duplicate store app " + key)
        actual = apps[key]
        if item["sha256"] == actual["sha256"]:
            check(m["version"] == actual["version"] and item["size"] == actual["bytes"], key)
            labels[key] = "identical"
        else:
            check((m["version"], actual["version"]) == {
                "ble_buttons": ("0.1.25", "0.1.26"), "gameboy": ("1.3.24", "1.3.25"),
                "obd-test": ("0.2.3", "0.2.4")}.get(key), "unexpected store difference: " + key)
            labels[key] = "newer than " + m["version"]
        for provider in item.get("provider_catalog", []):
            pid = provider["manifest"]["id"]
            check(drivers[pid]["sha256"] == provider["sha256"], "store dependency " + pid)
    check(set(labels) == {k for k, v in apps.items() if v["location"] == "SD"}, "SD app set")
    return labels


def verify(root, card=None):
    evidence = root / "evidence"
    locked = {}
    for name, digest in LOCKS.items():
        raw = (evidence / name).read_bytes()
        check(sha(raw) == digest, name)
        locked[name] = json.loads(raw)
    a = locked["pair-admission.json"]
    check(a["source_commit"] == SOURCE and a["hardware_profile"] == "x4", "product source")
    check(locked["source-lock.json"]["ci"]["source_commit"] == SOURCE, "producer")
    raw = (evidence / "qualification.json").read_bytes()
    match(raw, a["qualification"], "qualification")
    q = json.loads(raw)
    image = (root / FACTORY).read_bytes()
    match(image, a["factory"], "factory")
    check(len(image) == 0x1000000 and image[0] == 0xe9, "16 MiB factory image")
    partitions = {}
    for off in range(0x8000, 0x8c00, 32):
        magic, _, _, start, size, label, _ = struct.unpack_from("<HBBII16sI", image, off)
        if magic != 0x50aa:
            break
        partitions[label.rstrip(b"\0").decode()] = image[start:start+size]
    store = partitions["bootfs0"]
    check(sha(store) == q["packing"]["sha256"], "bootfs0")
    files = unpack_store(store)
    cohort = json.loads(files["cohort.json"])
    firmware = partitions["app0"][:cohort["firmware_size"]]
    check(sha(firmware) == cohort["firmware_sha256"] and cohort["source_revision"] == SOURCE
          and cohort["version"] == a["version"] and a["native_marker"].encode() in firmware,
          "firmware cohort")
    sd = root / SD
    match(sd.read_bytes(), a["sd_archive"], "SD archive")
    table = a["payload_files"]
    with zipfile.ZipFile(sd) as archive:
        check(len(archive.namelist()) == len(table) == 78 and set(archive.namelist()) == set(table),
              "SD file inventory")
        payload = {k: archive.read(k) for k in table}
    for name, content in payload.items():
        match(content, table[name], name)
    for mode, suffix in [("normal", ""), ("sanitized", "_sanitized")]:
        adm = q["admission" + suffix]
        check(adm["prepared"] and adm["cohort_validated"] and adm["elf_count"] == 43
              and not adm["error"], mode + " boot admission")
        results = q["sd_admission" + suffix]["results"]
        check(len(results) == 50 and {r["path"] for r in results} ==
              {n for n in table if n.endswith(".elf")}, mode + " SD admission")
        for r in results:
            check(r["strict_admission"] and r["wrong_role_rejected"] and r["each_missing_import_rejected"]
                  and r["unsafe_operation_rejected"] and r["sha256"] == table[r["path"]]["sha256"], r["path"])
        tx = locked["payload-transport-" + mode + ".json"]
        check(tx["archive_sha256"] == a["sd_archive"]["sha256"] and tx["full_roundtrip_verified"]
              and tx["preservation_and_interruption_cases_passed"], mode + " transport")
    boot = json.loads(files["boot.json"])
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
                caps = lambda entries: {(r["capability"], r["api"]) for r in entries}
                check(caps(manifest["requires"]) <= caps(row["grants"]), "missing grant " + key)
            items[key] = dict(version=manifest["version"], location="SD" if src else "internal",
                              path=name, bytes=len(elf), sha256=sha(elf))
    check((len(apps), len(drivers), len(external)) == (28, 33, 49), "boot coverage")
    labels = validate_feed(locked["native-packages-v1.json"], apps, drivers)
    if card is not None:
        verify_card(card, table)
    return dict(apps=apps, drivers=drivers, store=labels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--card", type=Path, help="also verify a mounted card, without writing")
    parser.add_argument("--json", action="store_true", help="print exact inventory")
    args = parser.parse_args()
    try:
        result = verify(args.kit, args.card)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, struct.error) as exc:
        sys.exit("FAIL: " + str(exc))
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print("PASS   X4 Pro 0.1.124 factory and 78 SD files | 18/18 store apps | 28 apps | 33 drivers")
        if args.card is not None:
            print("PASS   read back all 78 required files from the card")
        print("Hardware behavior remains untested.")
