# Historical X4 0.1.30 offline boot diagnostics

This directory preserves all four source blobs proposed by [PR #15](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/pull/15) at `e31c2ecb6ee624a7ec95b15b097ea65e8b91e62f`. It is historical source, not an active workflow, package, or install procedure. The original workflow is stored outside `.github/workflows` so that the retired assembler cannot run as an active candidate. Its original source paths are listed below.

The old Arduino/native assembler pinned Runtime `dc41f90795d7580abea335f082e1132936bffe50`. It was limited to the native half of 0.1.30 and required separate admission of the 0.1.29 store. The linked [old job](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/actions/runs/37879749979/job/113656462888) did log a successful compiler run, but its overall job was unsuccessful and no archive is now listed. Nothing here demonstrates a completed 0.1.30 package, persistent logging on a specific device, or a fix for battery startup.

Current product source retains its separately evolved [boot owner](../../../../minimal/native/X4EarlyBoot.cpp), including bounded NVS checkpoints, fail-closed initialization without erase, and independent current and previous `/appdata/x4-boot` logs. The current native profile and hosted tests use that code, not this archived assembler. This archive makes no claim about live startup or persistence on hardware.

- `.github/workflows/x4-offline-boot.yml`: Git blob `7449dd68855d224c065dfbc3851b9016333a5244`
- `minimal/native/X4BootRecord.h`: Git blob `2f6e64658d4787b6330631221e9ae2bdafce0545`
- `minimal/native/X4EarlyBoot.cpp`: Git blob `7d5fd8abbc8325dc9ff206e4921165ea4539ca3e`
- `minimal/scripts/build_offline_boot.py`: Git blob `3172bcf8eaf65a48fdf667bf57ab2c37d11dde6a`
