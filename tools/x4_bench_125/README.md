# X4 Pro 0.1.125 offline bench

This builds a factory image for a spare ESP32-S3 X4 Pro with 16 MiB flash.
Writing it destroys all internal data. No update feed or preserving upgrade is produced.
Use a verified backup and the supplied card contents on a spare SD.

## Build on Linux

* Use this product revision in src/product. Clone the four repositories under
  src/ using the keys and revisions in docs/native-paired-125/source-inputs.json.
  Keep full history in src/runtime for the native-time SDK checkout at
  274bc66f193cbe29018d2a85c9400cb0dce8aacc.
* Extract the frozen X4 Pro 0.1.124 offline bench kit into kit/ with its image,
  SD ZIP and evidence intact. The builder checks it before repacking.
* Install ESP-IDF 6.1 at the pinned sdk_commit with submodules. Install esp32s3
  tools and source its export.sh. Include pyelftools in the Python environment.
  Install PlatformIO toolchain-xtensa-esp32s3 (GCC 8.4.0, 2021r2-patch5)
  in the default packages directory for the portable app compiler.
* Run `bash src/product/tools/x4_bench_125/rebuild.sh` from the workspace.
  Use a clean output directory. Verify with `python3 candidate-125/verify_125.py`.
  Add `--card /path/to/card` after extracting the unchanged SD ZIP to its root.
  The 124 evidence identifies the frozen inputs. Refer to pair-125.json
  and evidence/inventory.json for the successor image.

## Apple silicon UI regression

From the product checkout on macOS, run the 124 emulator setup once per Mac.
See tools/x4_bench_124/emulator/README.md for engine prerequisites and limitations.

```sh
bash tools/x4_bench_124/emulator/setup-mac.sh /path/to/extracted-124
bench="$HOME/Developer/RiscRTE-X4-UI"
cp tools/x4_bench_125/{run-ui-125,test_125.py,verify_125.py} "$bench/"
cp tools/x4_bench_124/emulator/x4_ui.py "$bench/"
cp -R tools/x4_bench_125/features "$bench/"
cp "$bench/input/verify_x4.py" "$bench/"
cd "$bench"
./run-ui-125 --calibrated --kit /path/to/extracted-125
```

The default kit directory is input-125. The switch test uses a fresh virtual
card, checks the startup settings pass, opens Files, Store, Settings and Store
again, checks unload events, captures the panel and compares each return with
Home. Use --case files, --case settings or --case store to isolate a transition.
Omit --calibrated for fast PSRAM. Each run writes its own runs/125-* directory.
The emulated gauge starts configured. Physical power, sleep, wireless, USB,
touch calibration, card compatibility and panel behavior require board tests.

## Application and OS feature regressions

The same entry point now also selects the recovered and extended feature suite.
It contains 75 scenarios for the 28 application IDs in the verified pair. This
is a coverage plan, not a claim that all scenarios or all product features pass.

```sh
./run-ui-125 --suite features --list
./run-ui-125 --suite features --jobs 3 --kit /path/to/extracted-125
./run-ui-125 --case arithmetic --case error-clear --kit /path/to/extracted-125
./run-ui-125 --app settings --calibrated --kit /path/to/extracted-125
```

See [the feature-suite guide](features/README.md) for the complete catalog,
assertion design, running from a checkout, evidence interpretation and remaining
hardware or unimplemented checks. `features/coverage.json` is the machine-readable
inventory; the generated `summary.json` records what actually ran.
