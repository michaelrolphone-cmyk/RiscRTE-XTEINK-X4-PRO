# Historical X4 source from PR #18

Source: [PR #18](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/pull/18), head `b7cc7ef8f7df02691b76d4edc8e901c8a15859aa`, original comparison base branch `checkpoint/x4-026`, observed base tip `c89fb777b9332e7be46e5ae13872858cab9a3934`. Snapshot content is retained exactly, with its original file-relative structure, for comparison and provenance. It is not executable product guidance. Historical workflow files are outside the active workflow directory.

The legacy 0.1.26 recipe was initial-provisioning only, with a synthetic wrapper-test cohort. No private owner input, credentials, NVS image, or device dump is included. Its four host runners added ProviderQueueHost.cpp and AppStreamSessions.cpp; the current runners already link both. The extra workflow change repinned the historical Runtime. The current tests and pins stay unchanged.

- `.github/workflows/minimal-drivers.yml` → `snapshot/.github/workflows/minimal-drivers.yml`, Git blob `1cb70f0cd145d3df7c8314bc52355e102efafeef`.
- `minimal/provisioning-image-026.json` → `snapshot/minimal/provisioning-image-026.json`, Git blob `73720bfa867f194a85ad68867d3fcb052b96f20f`.
- `minimal/scripts/x4_image_provisioning.py` → `snapshot/minimal/scripts/x4_image_provisioning.py`, Git blob `7812ee20d5a255937a1176744cc4f5b335410a15`.
- `minimal/test/run_board_keepalive_cpu_test.sh` → `snapshot/minimal/test/run_board_keepalive_cpu_test.sh`, Git blob `1b44b9d6dd9ddb9cca20e690d39f19480cc00384`.
- `minimal/test/run_frontlight_cpu_port_test.sh` → `snapshot/minimal/test/run_frontlight_cpu_port_test.sh`, Git blob `ebf208ca543aacfeaf969898abc8a2603dd3d77b`.
- `minimal/test/run_native_gpio_readback_test.sh` → `snapshot/minimal/test/run_native_gpio_readback_test.sh`, Git blob `a830ba5b4faaf01d7371fe8688097ecea937e1c5`.
- `minimal/test/run_profile_test.sh` → `snapshot/minimal/test/run_profile_test.sh`, Git blob `b61dfd3df851d6e181e2f181ab1407574a458ea7`.
- `minimal/test/x4_image_provisioning_test.py` → `snapshot/minimal/test/x4_image_provisioning_test.py`, Git blob `c229ae848c72c902934d7cf673574925b2645fd0`.
