# Historical X4 source from PR #27

[Original PR](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/pull/27) · exact head `92f752bac8f7a12c86144cd8eaeab6a6f43faad7` · source tree `92f752bac8f7a12c86144cd8eaeab6a6f43faad7` · original base branch `fix/x4-render-performance`.

The old .65 all-internal plan reached 6,704,743 bytes before overhead against 5,308,416 bytes. This is historical, not a current partition request. Audited .123 holds a 659-byte internal ebook_reader.json descriptor and a 1,918,724-byte Reader ELF on SD (Apps/ebook-reader/ebook_reader.elf, SHA-256 395eb0ad04b1c86b26f713b2c82e7d3f2a7a26dd802778bf4d355a5b55b351b2); .124 fixture retains those bytes. Keep the current FatFs callbacks and storage worker. [Shared Reader composition and release owner](https://github.com/michaelrolphone-cmyk/RiscRTE-Productivity/pull/31) remains responsible for the newer Reader overlay; neither an installed identity nor physical launch is established.

These exact snapshots support review and provenance. They are not active build inputs or device instructions.

- `Drivers/x4pro_board/x4pro_proto.h`: archived snapshot; `c4bcb4000df136097a8e47ab3c86ec156c6ba671`.
- `minimal/READER.md`: archived snapshot; `820205ed4656e3c14d124e1b39ed0fbac4b77a98`.
- `minimal/drivers/x4pro_sd/BootLog.h`: archived snapshot; `6d71ea315415294a4d3a98cadd5164811764b062`.
- `minimal/drivers/x4pro_sd/driver.c`: archived snapshot; `447beda0fa862b2c5a23c9228ad363973b300592`.
- `minimal/drivers/x4pro_sd/manifest.json`: archived snapshot; `d5a579e8938815f48193ab907fd7ceb37d858360`.
- `minimal/reader-qualification.json`: archived snapshot; `d1e0f83c6d4a60f3faa077eb5ebdf5eb6120e5bf`.
- `minimal/scripts/build_storage_fs.py`: archived snapshot; `9c861cd387eae2d0f403d6184642e0b6721492c5`.
- `minimal/scripts/stage_reader.py`: archived snapshot; `45874e9a570f935ba7b0e5417ba0e10327b44200`.
- `minimal/scripts/test_storage_fs.py`: archived snapshot; `397286d730fdccf1738975753ec7b77d58df2728`.
- `minimal/test/sd_filesystem_extensions.inc`: unchanged at active path; `82ef733ee6bead77752e906b6d7a736feec68724`.
- `minimal/test/sd_test.c`: archived snapshot; `1783fc63b1e613788883c279997a65ce4c8fbf14`.
