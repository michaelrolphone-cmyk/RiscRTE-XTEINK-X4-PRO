# Historical X4 source from PR #24

Source: [PR #24](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/pull/24), head `f9756ea43c3cc91791d7d59c3fa120b378132b9f`, original comparison base branch `recovered/gt911-019-source-20261010`, observed base tip `89884c5f839dd35d65d7f96742a11371ddcd22f8`. Snapshot content is retained exactly, with its original file-relative structure, for comparison and provenance. It is not executable product guidance. Historical workflow files are outside the active workflow directory.

This preserves the historical 22,284-byte GT911 target and its ordered contact, HID equivalence, keyboard, cancellation, and negative-control records. This qualification is distinct from the October 21 campaign and its 14,068-byte delivered ELF. The matching active driver and three matching fixture sources are recorded below. The five differing test and workflow paths are preserved here without replacing the active pins or tests.

- `.github/workflows/minimal-drivers.yml` → `snapshot/.github/workflows/minimal-drivers.yml`, Git blob `0b222ad4085782beb57c2dc9f05647fa56b930b3`.
- `minimal/docs/gt911-contact-order-0110/README.md` → `snapshot/minimal/docs/gt911-contact-order-0110/README.md`, Git blob `bcd73a0213911059f22915ea37153fa546f9b850`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/README.md` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/README.md`, Git blob `313662b47642d7fe2713d2fbd9d6006329d8bf4c`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/board_keepalive_cpu-0.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/board_keepalive_cpu-0.log`, Git blob `b666caef75d6270990edbbb8206d5e8ed17e6853`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/board_keepalive_cpu-1.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/board_keepalive_cpu-1.log`, Git blob `b666caef75d6270990edbbb8206d5e8ed17e6853`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/frontlight_cpu_port-0.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/frontlight_cpu_port-0.log`, Git blob `03b0e0a240389c5ac577669069d297297dd95c7c`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/frontlight_cpu_port-1.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/frontlight_cpu_port-1.log`, Git blob `03b0e0a240389c5ac577669069d297297dd95c7c`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/hosted-lock-rejection.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/hosted-lock-rejection.log`, Git blob `af93409caf95e822f048172fa1c95c5bebd4acac`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/native_gpio_readback-0.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/native_gpio_readback-0.log`, Git blob `3630a9ce146bd1cee8cc95ce76d527eec6962b6a`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/native_gpio_readback-1.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/native_gpio_readback-1.log`, Git blob `3630a9ce146bd1cee8cc95ce76d527eec6962b6a`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/ordinary-build-origin.json` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/ordinary-build-origin.json`, Git blob `dcaa0fc37563ced2e3a77765b724ad8861365891`.
- `minimal/docs/gt911-contact-order-0110/ci-reconciliation/ordinary-products.json` → `snapshot/minimal/docs/gt911-contact-order-0110/ci-reconciliation/ordinary-products.json`, Git blob `1fde45f77ab700241fbdb0af685d5bae78ea2400`.
- `minimal/docs/gt911-contact-order-0110/hid-baseline.log` → `snapshot/minimal/docs/gt911-contact-order-0110/hid-baseline.log`, Git blob `7426232b9d7c51ea202cbecaff6fa61e6853326b`.
- `minimal/docs/gt911-contact-order-0110/hid-equivalence.json` → `snapshot/minimal/docs/gt911-contact-order-0110/hid-equivalence.json`, Git blob `28f4c1a40f7543ffdc3a78a9cf2d4e8e2b5eba2a`.
- `minimal/docs/gt911-contact-order-0110/hid-ready.log` → `snapshot/minimal/docs/gt911-contact-order-0110/hid-ready.log`, Git blob `7426232b9d7c51ea202cbecaff6fa61e6853326b`.
- `minimal/docs/gt911-contact-order-0110/keyboard-runtime-sanitized.json` → `snapshot/minimal/docs/gt911-contact-order-0110/keyboard-runtime-sanitized.json`, Git blob `cb015524ece3537f8440b50443fae60cef2327fb`.
- `minimal/docs/gt911-contact-order-0110/keyboard-runtime-sanitized.log` → `snapshot/minimal/docs/gt911-contact-order-0110/keyboard-runtime-sanitized.log`, Git blob `3631418aebb7007c00ce9273e0c58461096033c7`.
- `minimal/docs/gt911-contact-order-0110/keyboard-runtime.json` → `snapshot/minimal/docs/gt911-contact-order-0110/keyboard-runtime.json`, Git blob `e9c3f5e16c20120e72e17b2d034e4e826ab3b66b`.
- `minimal/docs/gt911-contact-order-0110/keyboard-runtime.log` → `snapshot/minimal/docs/gt911-contact-order-0110/keyboard-runtime.log`, Git blob `3631418aebb7007c00ce9273e0c58461096033c7`.
- `minimal/docs/gt911-contact-order-0110/negative-additions-before-motion.log` → `snapshot/minimal/docs/gt911-contact-order-0110/negative-additions-before-motion.log`, Git blob `07722f6e8e68a65202c255f1a85c1c0202bd5739`.
- `minimal/docs/gt911-contact-order-0110/negative-controls.json` → `snapshot/minimal/docs/gt911-contact-order-0110/negative-controls.json`, Git blob `dbf92259448c0e17c456c75deaf08b58037a5021`.
- `minimal/docs/gt911-contact-order-0110/negative-earlier-report-order.log` → `snapshot/minimal/docs/gt911-contact-order-0110/negative-earlier-report-order.log`, Git blob `9d2a00bbb509ea6ddedcb4ea1def6c40cd14075d`.
- `minimal/docs/gt911-contact-order-0110/ordered-019-control.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ordered-019-control.log`, Git blob `7c7088d014fe3d3f1feb2d087199e1b23c741b87`.
- `minimal/docs/gt911-contact-order-0110/ordered-baseline-control.json` → `snapshot/minimal/docs/gt911-contact-order-0110/ordered-baseline-control.json`, Git blob `77d13e383ddab52c6091ea66df408ae2128afa1b`.
- `minimal/docs/gt911-contact-order-0110/ordered-consumer.json` → `snapshot/minimal/docs/gt911-contact-order-0110/ordered-consumer.json`, Git blob `fade524409d5141ca844f5a578f76990e0db6123`.
- `minimal/docs/gt911-contact-order-0110/ordered-final.log` → `snapshot/minimal/docs/gt911-contact-order-0110/ordered-final.log`, Git blob `91242a0fd04e6c6cfa9cdbbce29c4f087d509f2c`.
- `minimal/docs/gt911-contact-order-0110/provider-normal.log` → `snapshot/minimal/docs/gt911-contact-order-0110/provider-normal.log`, Git blob `3dbbe8a95f38e6ca3839183d2bbcb6dfd3ecad66`.
- `minimal/docs/gt911-contact-order-0110/provider-sanitized.log` → `snapshot/minimal/docs/gt911-contact-order-0110/provider-sanitized.log`, Git blob `3dbbe8a95f38e6ca3839183d2bbcb6dfd3ecad66`.
- `minimal/docs/gt911-contact-order-0110/qualification.json` → `snapshot/minimal/docs/gt911-contact-order-0110/qualification.json`, Git blob `8e35daa075c8e99c1f01e979263669d0e0212bbc`.
- `minimal/docs/gt911-contact-order-0110/rebuild-target.sh` → `snapshot/minimal/docs/gt911-contact-order-0110/rebuild-target.sh`, Git blob `cb4276db852a03b8a321cd51837d4760f79cff6d`.
- `minimal/docs/gt911-contact-order-0110/target.json` → `snapshot/minimal/docs/gt911-contact-order-0110/target.json`, Git blob `71d934899607569edbfc6732592e23b17160bbbe`.
- `minimal/docs/gt911-contact-order-reservation.json` → `snapshot/minimal/docs/gt911-contact-order-reservation.json`, Git blob `89d3cda8a5903053b12c2931669f3861d13cdddd`.
- `minimal/drivers/x4pro_gt911/README.md` → `unchanged active path`, Git blob `2d36a83e528675f703bd2c6fb747842a2dba5c80`.
- `minimal/drivers/x4pro_gt911/driver.c` → `unchanged active path`, Git blob `0722e57d5641baf9343fb86ea3009598c090c0da`.
- `minimal/drivers/x4pro_gt911/manifest.json` → `unchanged active path`, Git blob `93cad850f747ca69753469ab665cd6e7e6f85823`.
- `minimal/test/board_keepalive_cpu_test.cpp` → `unchanged active path`, Git blob `4cf68275dc42523381a06295676413a3120763d5`.
- `minimal/test/frontlight_cpu_port_test.cpp` → `unchanged active path`, Git blob `d9b6ab213e81453da45029f8cef96c8e69ee5ed7`.
- `minimal/test/gt911_multicontact_test.c` → `snapshot/minimal/test/gt911_multicontact_test.c`, Git blob `ca28ee59a253a3e65baa90c6a57ac4ace8e97be4`.
- `minimal/test/native_gpio_readback.cpp` → `unchanged active path`, Git blob `5495e3a12a35c3530e962fc5cea0b3fdb0b5d074`.
- `minimal/test/ordinary-driver-sources.lock.json` → `snapshot/minimal/test/ordinary-driver-sources.lock.json`, Git blob `de9fe774c66fbbac4a0c2952989301f9efaad323`.
- `minimal/test/run_gt911_test.sh` → `snapshot/minimal/test/run_gt911_test.sh`, Git blob `d2a616d7da7c5ed9123053b32e2c4a2d68523631`.
- `minimal/test/run_hid_gt911_test.py` → `snapshot/minimal/test/run_hid_gt911_test.py`, Git blob `fa850534aed00aac3c20ff96bdf0f8eab8f7df4e`.
