# RiscRTE X4 Pro UI tests on Apple silicon

Run the installed suite on the Mac from a terminal.

```bash
cd ~/Developer/RiscRTE-X4-UI
./run-ui
```

Each run uses a fresh copy of the complete factory image and a new virtual FAT card populated from the verified offline kit. It opens no USB device. Keep the Mac awake. Allow several minutes for a cold boot. A run prints its own directory under `runs` and returns nonzero on failure. Review `result.json`, `report.html`, `shots/`, `run.jsonl`, `log.txt` and `provenance.json`. The upstream HTML report tracks whether scripted commands completed. Always check the runner result for guest failures and UI assertions. A logo alone can satisfy the upstream screen readiness check even after a runtime failure.

## Install or reproduce

Use Apple silicon macOS, Xcode command line tools, Homebrew in /opt/homebrew and Python 3.11 with venv. Extract the X4 Pro 0.1.124 offline test kit first. In a checkout, run `./setup-mac.sh /path/to/extracted-kit` from this directory. Set X4_UI_HOME to choose a different installation directory. Setup fetches the pinned repositories and desktop image, installs build prerequisites, then builds the Xtensa engine. Run the installed copy of `run-ui`. The pinned kit includes the factory binary, paired SD archive, offline verifier and evidence. Replacing the candidate requires updating the verifier and its pins.

[reader-simulator](https://github.com/PewPewzxc/reader-simulator/tree/1a931dd72427ef0ca96d757d77a588ac14b0f52e) provides the X4 Pro machine mapping, reference firmware catalog and boot harness. The runner uses its headless [eink-qemu](https://github.com/serialx/eink-qemu/tree/08ab82fc6a74e6dbde3aac9cd118f7191b543261) path for arbitrary factory images. The browser's preselected firmware list is unchanged.

## Diagnostics

- `./run-ui --control` runs the upstream CrossPoint 2.1.0rc X4 Pro boot and Down check. It downloads and hash-checks that reference image on first use. This independently checks the emulator.
- `./run-ui --stock` runs the unmodified engine. It is expected to fail digital pin verification on 0.9.3.
- `./run-ui --cold-gauge` leaves the CW2017 in its power-on state. The read-only driver rejects it in this build.
- `./run-ui --script extra.txt` appends one eink-qemu step per line after the default sequence. Use unique shot names. Extra screenshots require manual review unless you add assertions. Example steps include `press:home`, `wait:2` and `shot:extra-home` on separate lines.

The two patches are changes to GPL-licensed QEMU sources, under the same GPL-2.0-or-later terms as their upstream files. The GPIO change implements register readback for IO_MUX and matrix output selection while the virtual pins retain their fixed board routing. The CW2017 change exposes writable emulation properties for mode and profile status. Normal UI runs model an already initialized gauge with the upstream simulated 80% charge and 3950 mV. No firmware bytes are altered. Physical pin routing, battery calibration, real e-paper behavior, network access and hardware sleep/wake require separate testing.

## Replaying the X4 scenarios

| Command | Checked path |
| --- | --- |
| `./run-ui` | Boot to the clock, send Down and check navigation in the guest, swipe down to Quick Actions, return Home, tap Settings, return Home. |
| `./run-ui --store` | Boot, swipe up, open App Store from the launcher, check application entry and return, then verify the Home dock. |
| `./run-ui --files` | Boot, tap Files and require entry and return. The 0.1.124 kit rejects the Files binary before entry. |
| `./run-ui --calibrated` | Restore the emulator's default PSRAM latency. This option also works with `--files` and `--store`. |

The clock starts at 09:06 on 1 January 2026 to avoid the 09:00 alarm during launch. The default mode removes simulated PSRAM read delay. Both modes keep panel timing enabled. Avoid turbo for qualification. It can fail after the logo. The runner checks ordered guest events and 480 × 800 frame differences below the ticking clock. The Down key can emit a navigation event without changing the clock face. Missing app initialization, restart-required errors, blank frames, failed commands and missing transitions fail the test.

This is an offline UI test. The store can show installed apps and a cancelled catalog check. This scenario does not verify downloads, installation, or every app and driver. The fresh kit can show a settings recovery warning. Rerun from a clean boot and inspect the console after returning Home. An intermittent runtime failure can occur even if the last screenshot looks correct.
