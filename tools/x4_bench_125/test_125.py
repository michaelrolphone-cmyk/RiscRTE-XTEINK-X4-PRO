"""X4 smoke and feature regressions on the installed reader-simulator bench.

The original four smoke cases remain available. Use --suite features to run
the catalog-wide suite, --case arithmetic for one feature, or --list to plan.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import sys
import zipfile
ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT.parent / "x4_bench_124" / "emulator"))
import x4_ui as ui
import verify_125 as pair

BENCH_ROOT = Path(os.environ.get("X4_UI_HOME", ROOT if (ROOT / "eink-qemu.app").exists()
                                else Path.home() / "Developer/RiscRTE-X4-UI")).expanduser()
KIT = BENCH_ROOT / "input-125"


def configure_ui():
    """Use the installed engine without copying or changing firmware inputs."""
    ui.ROOT = BENCH_ROOT
    ui.CLI = Path(os.environ.get("X4_UI_CLI", BENCH_ROOT / "eink-qemu.app/Contents/MacOS/eink-qemu")).expanduser()
    ui.ENGINE = Path(os.environ.get("X4_UI_ENGINE", BENCH_ROOT / "engine-src/build")).expanduser()
    ui.CHECK = Path(os.environ.get("X4_UI_CHECK", BENCH_ROOT / "reader-simulator/emulator/check.py")).expanduser()
    ui.SHARE = Path(os.environ.get("X4_UI_SHARE", BENCH_ROOT / "eink-qemu.app/Contents/Resources/qemu/share")).expanduser()
    ui.seed = seed
    ui.CARD = pair.SD


def seed(kit, folder):
    inventory = pair.verify(kit)
    table = json.loads((kit / "evidence/pair-admission.json").read_bytes())["payload_files"]
    with zipfile.ZipFile(kit / pair.SD) as archive:
        archive.extractall(folder)
    pair.verify_card(folder, table)
    return inventory, table


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    selector = argparse.ArgumentParser(add_help=False)
    selector.add_argument("--suite", choices=("smoke", "features"), default=None)
    selector.add_argument("--case", action="append", default=[])
    selector.add_argument("--list", action="store_true")
    selected, _ = selector.parse_known_args(argv)
    feature = (selected.suite == "features" or selected.list or
               any(c not in ("switch", "store", "files", "settings") for c in selected.case)
               or any(x.split('=', 1)[0] in ("--app", "--replay", "--diagnostic") for x in argv))
    if selected.suite == "smoke" and feature:
        selector.error("feature selectors require --suite features")
    if feature:
        from features.runner import main as feature_main
        return feature_main(argv)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("smoke",), default="smoke")
    parser.add_argument("--calibrated", action="store_true")
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--case", choices=("switch", "store", "files", "settings"), default="switch")
    args = parser.parse_args(argv)
    configure_ui()
    out = BENCH_ROOT / "runs" / datetime.datetime.now(datetime.timezone.utc).strftime("125-%Y%m%dT%H%M%S-%fZ")
    print(out, flush=True)
    steps = dict(store=ui.STORE, settings=ui.SMOKE, files=ui.FILES)
    chain = ["files", "store", "settings", "store"] if args.case == "switch" else [args.case]
    scenario = list(ui.START)
    for index, name in enumerate(chain):
        for step in steps[name][len(ui.START):]:
            scenario.append(step + str(index) if step.startswith("shot:") else step)
    result = dict(target="RiscRTE X4 Pro 0.1.125", run=str(out), cases=chain, calibrated=args.calibrated)
    result["pass"] = False
    try:
        ui.execute(args.kit.resolve(), False, args.calibrated, scenario, out, False)
        console = (out / "log.txt").read_text(errors="replace")
        ui.require("app retention file=" not in console, "custody retained")
        ui.require(re.search(r"settings entry window elapsed_ms=\d+ pending=0", console), "unsettled settings")
        pos = 0
        boot = ui.frame(out, "boot")
        for index, name in enumerate(chain):
            if name == "store":
                expected = ["app entry begin file=/bootfs/springboard.elf"]
            elif name == "settings":
                expected = ["name=navigation", "name=quick-controls-open", "name=quick-controls-close"]
            else:
                expected = []
            app = dict(store="app_store", settings="settings", files="file_browser")[name]
            expected += [f"app entry begin file=/bootfs/{app}.elf",
                         f"app entry returned file=/bootfs/{app}.elf",
                         f"app unload end file=/bootfs/{app}.elf result=ok", "stage=display-complete"]
            for event in expected:
                at = console.find(event, pos)
                ui.require(at >= 0, "missing event " + event)
                pos = at + len(event)
            home = ui.frame(out, "home" + str(index))
            view = ui.frame(out, name + str(index))
            ui.require(ui.changed(home, boot, (22, 634, 458, 770)) < 500, "Home dock")
            ui.require(ui.changed(home, view, (20, 255, 460, 770)) > 6000, "app redraw")
        result["pass"] = True
    except Exception as exc:
        result["error"] = str(exc)
    out.mkdir(parents=True, exist_ok=True)
    report = json.dumps(result, indent=2)
    (out / "result.json").write_text(report + "\n")
    print(report)
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
