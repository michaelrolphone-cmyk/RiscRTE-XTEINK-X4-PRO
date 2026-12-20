# X4 Pro 0.1.124 offline hardware checks

This read-only utility checks the exact ESP32-S3 16 MiB pair built at
[6cfe184f](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/actions/runs/46192081595).
It neither flashes hardware nor authorizes a catalog release. The factory
image erases saved internal data. No OTA or preserving upgrade is provided.

## Recreate the check directory

From candidate artifact 15282553478, copy the original
`factory-candidate-erases-data-0x0.bin` and
`X4-0.1.124-Complete-SD-Keep-Existing.zip` into a new directory.
Under its `evidence/` directory put the unchanged `pair-admission.json`,
`source-lock.json`, `qualification.json`, `payload-transport-normal.json`
and `payload-transport-sanitized.json` from the same artifact. Also put the
[product App Store index](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/blob/3db2473cc36b60a40524a5e13da487079fd90c73/native-packages-v1.json)
there as `native-packages-v1.json`. The producer's feed directory contains a
different, unpublished boot profile. Preserve the original bytes of each file.
The pinned checks fail if artifacts from another producer are substituted.

Run from this source directory using Python 3.9 or newer.

```sh
python3 verify_x4.py --kit /path/to/kit
python3 verify_x4.py --kit /path/to/kit --card /path/to/mounted/card
python3 verify_x4.py --kit /path/to/kit --json
python3 test_verify_x4.py /path/to/kit
```

The verifier decodes the factory's partition table and clean SPIFFS layout,
checks the actual cohort and active boot references, checks all external
file bytes, compares package IDs and versions with the X4 feed, and checks
the normal and sanitized producer receipts. BLE Buttons, Game Boy and OBD
Test use the later admitted X4 binaries. All other X4 feed apps match by
digest. The optional card check reads only the 78 expected files and tolerates
other content. Use a spare card for hardware testing. Live downloads, USB
host operation and physical device behavior are outside these checks.
