#!/usr/bin/env python3
"""Build the offline successor from the frozen 124 pair and two rebuilt components."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from verify_125 import FACTORY, SD, HERE, check, sha, unpack_store, verify
import verify_x4

PRODUCT = HERE.parents[1]


def revision(repo):
    return subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("kit", "sources", "firmware", "files", "out"):
        p.add_argument("--" + arg, type=Path, required=True)
    args = p.parse_args()
    sources = json.loads((PRODUCT / "docs/native-paired-125/source-inputs.json").read_text())
    for name, ref in sources["sources"].items():
        check(revision(args.sources / name) == ref["revision"], "source " + name)
    sys.path[:0] = [str(args.sources / d / "scripts") for d in ("runtime", "image_helper")]
    from current_bootfs import build
    from paired_bank_images import initial_bank_state
    from prepare_preserving_update import pair, layout

    verify_x4.verify(args.kit)
    raw = (args.kit / FACTORY).read_bytes()
    files = unpack_store(raw[0x2f0000:0x800000])
    fw = args.firmware.read_bytes()
    product = revision(PRODUCT)
    runtime = sources["sources"]["runtime"]["revision"]
    for token in ("RTE_SOURCE=" + runtime, "X4_SOURCE=" + product + " X4_VERSION=0.1.125-",
                  "RISC_RUNTIME_VERSION:0.4.16", "RISC_PAIRED_STORE_ABI:2"):
        check(token.encode() in fw, token)
    check(len(fw) <= 0x260000 and fw[0] == 0xe9, "firmware size or format")
    cohort = json.loads(files["cohort.json"])
    cohort.update(source_revision=product, version="0.1.125", runtime_version="0.4.16",
                  firmware_size=len(fw), firmware_sha256=sha(fw))
    files["cohort.json"] = (json.dumps(cohort, indent=2) + "\n").encode()
    # Preserve the frozen installation manifest shape and all grants.
    manifest = json.loads(files["file_browser.json"])
    manifest["version"] = "1.5.39"
    actual = json.loads((args.files / "file_browser.json").read_bytes())
    check(all(actual.get(k) == v for k, v in manifest.items()), "Files contract drift")
    files["file_browser.elf"] = (args.files / "file_browser.elf").read_bytes()
    files["file_browser.json"] = (json.dumps(manifest, separators=(",", ":")) + "\n").encode()
    packed, packing = build(files, size=0x510000)
    check(unpack_store(packed) == files, "SPIFFS round trip")
    image = bytearray(raw)
    image[0x10000:0x270000] = fw.ljust(0x260000, b"\xff")
    image[0x2f0000:0x800000] = packed
    image[0xff2000:0xff4000] = initial_bank_state(fw, packed, True, False)
    check(pair(image, 0, layout(image))[1:] == (fw, packed), "bank pair")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    (out / "evidence").mkdir()
    for name in ("pair-admission.json", "native-packages-v1.json"):
        shutil.copyfile(args.kit / "evidence" / name, out / "evidence" / name)
    for path in (args.kit / SD, HERE / "verify_125.py", Path(verify_x4.__file__)):
        shutil.copyfile(path, out / path.name)
    (out / FACTORY).write_bytes(image)
    record = dict(sha256=sha(image), runtime=runtime, cohort=cohort, baseline_sha256=sha(raw),
                  files_sha256=sha(files["file_browser.elf"]), packing=packing)
    (out / "pair-125.json").write_text(json.dumps(record, indent=2) + "\n")
    inventory = verify(out)
    (out / "evidence/inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    print("Verified", record["sha256"])


if __name__ == "__main__":
    main()
