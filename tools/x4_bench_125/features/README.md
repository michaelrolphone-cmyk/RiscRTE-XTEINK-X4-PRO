# X4 Pro feature regressions

## Catalog and baseline

The authoritative catalog is `verify_125.verify(kit)`: it reads the paired image's
`boot.json`, validates application launch roles, and checks the preserved SD
payload. This pair contains **28 apps, 33 drivers and 78 SD files**: 25 resident
apps including the host and three legacy apps (`gameboy`, `hollow_trail`,
`model_viewer`). Eighteen apps have Store entries. Older source catalogs with
19 or 24 entries are not the installed application inventory.

At product commit `a19a41e8b2128b11d438fba0d0a0b9ea3a8bf15d`, `test_125.py`
provided `files`, `store`, `settings`, and `switch`. These prove boot settlement,
selected app entry/unload, broad screen changes and Home restoration. They do
not prove a calculator result, timer reset, editor cancellation or saved setting.
All four smoke choices remain available and `switch` remains the default.

The existing Mac bench also contained an uncommitted 71-scenario feature runner.
`recovered-work.json` preserves those original file hashes and location. This
extension imports that work, audits it against pinned app/runtime sources,
corrects its controls and assertions, and adds four regression scenarios. It
also fixes a false failure for legacy applications that legitimately have no
optional init hook. Entry, successful return/unload and post-exit rendering
are still required.

## Implemented application coverage

The 75 scenarios below describe intended checks. `coverage.json` additionally
lists remaining feature gaps, exact source pins and preserved-binary limitations.
A scenario appearing here does not mean its application launched or passed.

| Paired app ID | Scenarios | Feature checks |
|---|---:|---|
| `paper_clock` | 6 | navigation and quick controls; DND round trip; frontlight slider/toggle rendering; radio/context preference actions; quick-panel dismissal; USB entry |
| `springboard` | 1 | page navigation, terminal page clamp and key focus round trip |
| `file_browser` | 4 | folder entry/scroll; options; hidden visibility toggle; search editor cancellation; selected-item menu; volume menu |
| `app_store` | 3 | installed catalogue selection and detail navigation; list navigation; offline check/retry rendering |
| `settings` | 15 | editor and read-only page navigation; explicit nested cancel/discard; time-format changed-selection, keep/discard and reopen; explicit save and reopen; sleep-timer edit cancelled then original value restored |
| `battery` | 2 | refresh/detail navigation; capability-dependent broadcast availability |
| `alarms` | 1 | time editor increment/decrement; choose a future hour; arm-once status and cancel |
| `wifi_settings` | 6 | scan/offline state; SSID/password editor cancellation without values; security toggle; empty-SSID rejection; disconnect; profile list navigation |
| `ota_update` | 1 | offline check/retry rendering |
| `usb_sd_transfer` | 1 | Start; explicit Stop receipt; released ownership before Home |
| `ble_buttons` | 2 | button page/copy/paste actions in unavailable mode; reconnect; pairing settings entry |
| `ble_touchpad` | 2 | click/gesture in disconnected mode; reconnect; pairing settings entry |
| `ble_scanner` | 1 | all/sensors filter round trip; scan command/state rendering |
| `calculator` | 3 | exact multiply/add/subtract/divide results; negate/delete/clear; decimal and duplicate-decimal handling; divide-by-zero; digit recovery with subsequent correct arithmetic; clear recovery; nested Tools Back |
| `contexts` | 5 | rules/library/activity/source pages; auto-switch preference toggle |
| `countdown` | 2 | duration minute edit round trip; start-running state; cancel; reject explicitly zero duration |
| `daily-digest` | 1 | offline error, retry and close |
| `ebook-reader` | 1 | library selection and options entry |
| `gameboy` | 2 | control input region; save/load UI commands; settings entry; rotation rendering |
| `hollow_trail` | 1 | forward/reverse movement changes rendered scene |
| `lists` | 3 | Today/All Tasks views; scroll to New List; open and cancel list creation |
| `model_viewer` | 1 | shading mode; rotation, pan and zoom visible geometry changes |
| `obd-dashboard` | 1 | panel switch and empty-module UI |
| `obd-test` | 1 | module-search command and unavailable/search state |
| `points_in_time` | 6 | point editor; notification/warning/day/enabled controls; nested type/time/duration/notify pages; New Point entry |
| `stopwatch` | 1 | start; elapsed digits change; pause remains unchanged; first reset asks confirmation and preserves elapsed digits; second reset restores exact fresh zero display |
| `timecard` | 1 | week selection round trip; week/day navigation; punch editor entry and cancel preserving day values |
| `waterfall` | 1 | waterfall/spectrum tab navigation; capture retry/unavailable state; explicit exit control |

Core OS checks span verified pairing and admission, foreground lifecycle,
resident/legacy launch roles, input/focus, settings transactions, guest time,
resource cleanup and rendered display content. The separate serial update
protocol matrix remains separate; no serial protocol execution is claimed by
these UI tests.

## Run the same entry point

Install the Mac engine with the existing `tools/x4_bench_124/emulator/setup-mac.sh`
and copy the updated files as shown in the parent README. The existing Mac
`buildenv` supplies Pillow; Tesseract is required for semantic screen assertions.

```sh
# Preserve the original calibrated switching test.
./run-ui-125 --case switch --calibrated --kit /path/to/extracted-125

# List plans without an emulator or kit.
./run-ui-125 --suite features --list

# Fresh virtual device and paired SD for every scenario; one case per app first.
./run-ui-125 --suite features --jobs 3 --kit /path/to/extracted-125

# Repeat --case or --app to select a regression. Both filters intersect.
./run-ui-125 --case arithmetic --case error-clear --kit /path/to/extracted-125
./run-ui-125 --app settings --calibrated --kit /path/to/extracted-125
```

Use `--output /new/absolute/directory` to choose a new feature evidence directory.
The default is `$X4_UI_HOME/runs/features-<UTC timestamp>`. Existing output
directories are refused. Omitting `--calibrated` uses the existing fast-PSRAM
setting with normal panel timing. Calibrated results are recorded separately.
Neither mode represents measured physical timing.

To run the checked-out code against an already installed runtime:

```sh
X4_UI_HOME="$HOME/Developer/RiscRTE-X4-UI" \
  "$HOME/Developer/RiscRTE-X4-UI/buildenv/bin/python3" -B \
  tools/x4_bench_125/test_125.py --suite features --kit /path/to/extracted-125
```

An equivalent Linux installation may set `X4_UI_CLI`, `X4_UI_ENGINE` (directory
containing `qemu-system-xtensa`), `X4_UI_CHECK` (pinned reader `emulator/check.py`)
and `X4_UI_SHARE` (QEMU data directory). Defaults preserve the installed Mac
layout. Use the pinned reader/engine revisions and two existing engine patches
from `tools/x4_bench_124/emulator`; a different engine is a different test input.
Binary digests are recorded for every run.

## Assertions and evidence

Every scenario uses a private VM/card seeded from the verified pair. No physical
device is flashed. Each result records the requested app, exact ELF entry,
ordered lifecycle, input receipts, screenshots, guest timestamps, semantic
assertions and failures. Every invocation must have its own successful exit;
a prior exit cannot qualify a later invocation that hangs.
Each evaluated image must match a successful named capture, its exact preceding
input sequence, dimensions and recorded pixel hash. Log assertions must occur
between the previous and current capture times. A later log line or a PNG with
no receipt cannot satisfy an earlier feature check.

Calculator outputs use exact thresholded display-region hashes from the paired
rendering. Timer pause/reset and Settings restoration compare the specified
value or selection region with zero changed pixels. Only the Home dock uses
the inherited bounded tolerance. Geometry actions compare an explicit region
and minimum changed-pixel count. OCR uses sparse text segmentation, with a
second segmentation mode when the required text is absent (for example, the
white-on-black `SHADED` button). Both modes must satisfy the same assertion.

A successful tap is not a feature pass. Missing app entry leaves its feature
checks `not_run`. Firmware faults fail the triggering checkpoint and leave
later checkpoints `not_run`; missing or rejected evidence cannot become a pass.
The suite returns nonzero when a selected case fails or cannot complete.
Failures before any guest boot have case status `not_run` and failure stage
`emulator_startup`, separately from firmware and assertion failures. Rejected
replays are also unexecuted evidence, not new firmware failures.

Each run contains:

- `plan.json`: source-file hashes, exact selected scripts, firmware/SD digests
  and simulation mode.
- `summary.json`: per-app and per-case results, unselected cases, apps that never
  entered, selected cases that could not start, checkpoint counts and the
  complete coverage scope. `failed` excludes case-level `not_run` results.
- `<case>/result.json`: assertions, receipt references, error reasons and hashes
  of retained evidence.
- `<case>/provenance.json`, `log.txt`, `cli.stdout`, `cli.stderr`, `shots/*.png`:
  actual VM evidence, including partial output on a timeout.

Private virtual flash and SD images are removed after the case. Screenshots,
logs and receipts are retained. Host checks and evidence replay are distinct
from a new guest execution. `hardware_status` is always `not_tested` here.

### Unreachable nested apps

The original pair has six nested-path apps: `points_in_time`, `contexts`,
`lists`, `ble_scanner`, `timecard` and `waterfall`. Their diagnostic coordinates
must not accidentally open a different app in the original launcher. The
unmodified-pair plans record the absent entry and mark feature checks unexecuted.

The recovered `--diagnostic` option creates a private fixture with only flattened
boot paths, corresponding integrity fields and duplicate byte-identical SD
ELFs/manifests. It never modifies the supplied kit. It selects only those six
apps and records `verified_pair=false`. A diagnostic pass does not qualify the
original image's packaging or launch behavior.

```sh
./run-ui-125 --suite features --diagnostic --jobs 3 --kit /path/to/extracted-125
```

### Reanalyze existing evidence

`--replay /old/features-run` validates original factory/SD hashes, exact action
sequence, engine identity, timing mode and the complete CLI receipt before
running current assertions on copied evidence. It cannot accept changed scripts
or diagnostic output. It is labeled `replay`, even when all assertions pass.

```sh
./run-ui-125 --case model --replay /old/features-run --kit /path/to/extracted-125
```

## Check the harness itself

```sh
python3 -B tools/x4_bench_125/features/test_runner.py -v
X4_KIT=/path/to/extracted-125 python3 -B tools/x4_bench_125/features/test_runner.py -v
```

These host tests reject invalid plans, stale or missing screenshots, incorrect
entry/exit evidence, unverified replays and false numeric stability. With
`X4_KIT`, they also verify the actual inventory and that the diagnostic fixture
preserves every original input. Without the exact kit, that one test explicitly
skips. The `X4 emulator harness host checks` GitHub workflow runs these tests;
it does not run firmware or qualify hardware.

## Remaining limits

See every app's `unimplemented_checks` and the core OS matrix in `coverage.json`.
In particular, same-VM reopen checks do not prove cold-boot durability. App Store,
OTA and radio tests exercise their offline/disconnected UI; they do not prove
remote install, authenticated networking or peer data transfer. Reader content,
GameBoy state equivalence and persistence, Lists task CRUD, complete scheduling,
all clock faces and long-running switching still need dedicated scenarios.
Continuously animating GameBoy screens can prevent the reader CLI's settled
screenshot operation from completing. The HMP capture experiment was not
validated and is not enabled in this suite; a capture timeout does not prove
that the game's controls or save/load implementation failed.
Generic pixel changes during animation also do not prove correct controller
behavior; a deterministic ROM state or semantic control oracle is still needed.

Physical touch and key behavior, power/sleep/charging, e-paper quality and
frontlight output, Wi-Fi/BLE association and HID delivery, real USB host and SD
write/eject behavior, vehicle/RF sources and power-interruption recovery remain
hardware checks. They must be reported separately from emulator results.
