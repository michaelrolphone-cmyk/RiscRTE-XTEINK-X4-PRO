"""Run against both offline X4 Pro pairs after build.py."""
from pathlib import Path
import sys
from verify_125 import FACTORY, descriptor, verify, unpack_store


def reject(elf, role):
    try:
        descriptor(elf, role, "negative fixture")
    except ValueError:
        return
    raise AssertionError("accepted missing or mismatched resident descriptor")


def store(folder):
    return unpack_store((folder / FACTORY).read_bytes()[0x2f0000:0x800000])


if __name__ == "__main__":
    old, new = map(Path, sys.argv[1:])
    verify(new)
    before, after = store(old), store(new)
    assert set(before) == set(after)
    assert {k for k in before if before[k] != after[k]} == {
        "file_browser.json", "file_browser.elf", "cohort.json"}
    reject(before["file_browser.elf"], 2)
    reject(after["file_browser.elf"], 1)
    reject(after["default.elf"], 2)
    candidate = bytearray(after["file_browser.elf"])
    pos = candidate.index(b"risc_resident_app_descriptor_v1")
    candidate[pos] ^= 1
    reject(candidate, 2)
    print("PASS   original Files rejected, host/foreground swap and hidden symbol rejected")
