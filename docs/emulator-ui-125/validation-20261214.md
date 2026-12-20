# X4 Pro emulator feature regression validation

Validation date: December 13, 2026, America/Boise (December 14 UTC).

## Outcome

The test extension is committed as
[`1074a685015caa2d8aec9298798939511cfd64ff`](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/commit/1074a685015caa2d8aec9298798939511cfd64ff)
on the existing `collapse/x4-remaining-20261115` branch and
[PR #56](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/pull/56).
The suite contains **75 scenarios covering all 28 paired application IDs in its
plan**, plus an explicit inventory of remaining app and core OS gaps.

**Fresh execution of the expanded suite remains incomplete.** The original
calibrated Mac switching scenario passed. Host validation and exact historical
evidence reanalysis completed. Later Mac execution commands stopped returning
results, and the Linux fallback was denied local sockets before QEMU could start.

The companion [machine-readable receipt](validation-20261214.json) records exact
input/source hashes, execution classes, CI identity and evidence digests.

## Catalog compared with existing work

The supplied baseline `a19a41e8b2128b11d438fba0d0a0b9ea3a8bf15d` contains the four
smoke selections `files`, `store`, `settings` and `switch`. They cover startup
settlement, some Home/quick-panel navigation, selected entry/unload, broad screen
changes and Home restoration. They do not establish individual app outcomes.

The paired-image verifier identifies 28 apps, 33 drivers and 78 SD files, including
25 resident apps with the host and three legacy apps: Game Boy, Hollow Trail and
3D Viewer. Eighteen apps have Store entries. Old 19/24-entry source catalogs do
not describe this installed pair.

Inspection also recovered a newer, uncommitted Mac feature suite with 71
scenarios. Its original hashes are preserved in
[`recovered-work.json`](../../tools/x4_bench_125/features/recovered-work.json).
The extension imports and improves that work instead of replacing it with a
second test framework. Main was older than the supplied .125 baseline; the
existing development branch was preserved.

The full catalog-to-case mapping, source pins, lifecycle roles and missing
features are in
[`coverage.json`](../../tools/x4_bench_125/features/coverage.json) and the
[feature-suite guide](../../tools/x4_bench_125/features/README.md).

## Feature regressions added or strengthened

| Area | Concrete assertions |
|---|---|
| Calculator | Exact numeric results; divide-by-zero; digit recovery followed by correct arithmetic; clear recovery; decimal and duplicate-decimal behavior; nested Tools Back |
| Stopwatch | Digits advance while running; paused digits remain identical; first Reset preserves elapsed time and requests confirmation; second Reset restores the initial zero display |
| Alarms and Countdown | A future-hour alarm avoids the old expiry race; explicit schedule/cancel states; zero-duration rejection |
| Settings | Nested Cancel/Discard before Home; Keep versus Discard; selected time-format option restored on reopen; Save/reopen attempted; cancelled sleep edit restores the original value |
| Keyboard consumers | Explicit cancellation of Files search and Wi-Fi SSID/password editors; cancelled credentials remain unset |
| USB | Explicit Stop receipt and ended/released UI before returning Home |
| 3D Viewer | Exact SHADED state, plus bounded rotation, pan and zoom image changes |
| Lists and Timecard | Reach the actual New List control; cancel creation; cancel punch editing without changing day values, on the separately labeled diagnostic fixture |

Four new scenarios are `error-clear`, `countdown-zero`, `format-cancel` and
`sleep-cancel`. The remaining work strengthens the recovered scenarios and their
verifier. The original smoke selections remain available, with `switch` still
the default.

Core OS checks include verified pairing/admission, launch roles and foreground
lifecycle, input/focus, settings transactions, guest-time behavior, ownership
cleanup and display content. The separate serial-update protocol matrix is not
counted as an executed UI suite.

## Evidence checks corrected

The verifier previously accepted two adversarial examples: a screenshot with
no CLI receipt, and an earlier checkpoint satisfied by a later log event. Both
now fail admission. Each evaluated image must have a successful unique capture
receipt, the exact preceding input sequence, monotonic guest time, 480 x 800
size and a pixel hash matching the actual PNG. Log events must fall between the
preceding and current captures; ambiguous or future events cannot qualify them.

Every invocation needs its own successful return/unload and post-exit redraw.
A legitimate `reason=no-init-hook` message no longer falsely rejects admitted
legacy apps, but missing entry, loader rejection, retention, panic and incomplete
exit still fail. Numeric/selection equality uses a strict comparison in the
relevant region instead of the old broad 500-pixel allowance.

The run ledger distinguishes passed, failed and unexecuted checks, app entry,
execution stage and replay. A denied emulator startup is `not_run`, not a
firmware defect. Rejected replay cannot credit copied frames. Timeouts preserve
input identities and partial receipts. An initial pilot caught a new output-
directory ordering mistake in that preservation change; it was fixed and is
covered by a CLI-contract regression test.

## Actual results

| Evidence class | Result | What it establishes |
|---|---|---|
| Fresh Mac emulator, original calibrated `switch` | **Passed**, exit 0, 179.714 seconds | One scenario, four app visits: Files → Store → Settings → Store, successful lifecycle and Home restoration |
| Local host tests with exact .125 kit | **27/27 passed** | Plan validity, paired inventory/private-fixture preservation, assertion rejection behavior and execution/reporting contracts |
| GitHub host CI on implementation commit | **Passed: 26 tests, 1 explicit skip** | Independent host run; the paired-kit test skips because CI was not given the offline kit; all 75 plans list successfully |
| Exact prior 3D Viewer evidence replay | **Passed: 8 checkpoints** | Current assertions accept the recorded entry, shading, geometry operations and exit, with script/input/capture integrity verified |
| Exact prior Files evidence replay | **Failed: 5 checkpoints passed, 1 failed** | The recorded scroll had zero changed pixels against a required minimum of 200; the verifier correctly rejects it |
| Native Linux emulator build | **Passed** | Pinned source plus the two existing patches builds; it does not establish guest execution |

GitHub CI:
[run 49223907271](https://github.com/michaelrolphone-cmyk/RiscRTE-XTEINK-X4-PRO/actions/runs/49223907271).

Both replays use evidence from `features-20261213T165727-995376Z`. They are
**not fresh guest executions**. The Files observation is not a newly reproduced
root-cause finding; it is a visible failure in the saved run under the current
assertion. Existing tracked firmware issues remain separate from this test change.

## Unexecuted checks and host restrictions

**All 75 current scenarios still need a fresh full-suite run.** Eight pilot cases
were selected on Linux: `ssid`, `usb`, `countdown-zero`, `arithmetic`,
`format-cancel`, `model`, `keys` and `error-clear`. The corrected pilot reached
the CLI but failed at local Unix-listener creation with EPERM, before QEMU spawn.
There were zero ROM boot messages, zero bytes of guest log, zero failed feature
checkpoints and **68 unexecuted checkpoints**. The old pilot summary counted
eight failed attempts; those are not eight firmware failures.

The documented `require_escalated` path was attempted once. The executor rejected
it before command execution because its approval policy disables sandbox
escalation and permission requests. No permission changes or alternate socket
routing were attempted.

The Mac baseline completed before this obstruction. At the final reconciliation,
2026-12-14 05:48:51.911 UTC, two later original operations remained claimed with
no result: a raw-capture experiment and its read-only progress probe. Their last
progress times were 05:32:50.074 and 05:34:52.093 UTC. Controller health was active
while terminal consumer health was degraded. The operations were not replayed;
the expanded suite was not installed or submitted on that Mac during this task.

## Diagnostic and remaining coverage limits

The unchanged pair cannot reach six nested-path apps through its ordinary
launcher/dock: Points in Time, Contexts, Lists, Bluetooth Scanner, Timecard and
RF Spectrogram. The explicit diagnostic fixture changes launch paths on a private
copy and stages byte-identical app payloads. Its results are marked
`verified_pair=false`; none of its feature checks ran fresh in this task.

Continuously animated Game Boy screens can keep the CLI's settled capture from
completing. The raw HMP experiment remains unvalidated and was not integrated.
A capture timeout alone does not prove a Game Boy defect, and generic animation
pixel changes do not prove a specific controller effect. A deterministic ROM
state or semantic control oracle is still required.

Catalog coverage is not complete feature coverage. Remaining software scenarios
include Reader content/pagination, actual Game Boy save-state equivalence,
Lists task CRUD, full online install/update flows, alert delivery and recurrence,
reboot restoration, calendar/DST transitions, cold-boot persistence and switching
soak. Each app's specific omissions are listed in the coverage inventory.

## Hardware-only checks

No physical-device qualification occurred. Remaining checks include touch/key
calibration and debounce; charging, low-battery shutdown, sleep current and wake;
real e-paper refresh/ghosting and frontlight output; Wi-Fi/BLE association and
peer traffic; actual USB enumeration, host writes and safe eject; physical SD
compatibility/removal and brownout recovery; and vehicle/RF data acquisition.

## Reproduce from the checked-out extension

Use the existing Mac runtime without replacing its installed script copy:

```sh
X4_UI_HOME="$HOME/Developer/RiscRTE-X4-UI" \
  "$HOME/Developer/RiscRTE-X4-UI/buildenv/bin/python3" -B \
  tools/x4_bench_125/test_125.py --suite features --jobs 3 \
  --kit "$HOME/Developer/RiscRTE-X4-UI/input-125"
```

Use `--calibrated` for the established calibrated mode, `--case` or `--app` to
select regressions, and `--list` to inspect plans without starting a guest.
Detailed setup and interpretation are in the feature-suite guide. The remaining
acceptance gate is a fresh expanded run on an available emulator host, followed
by separately executed hardware checks.
