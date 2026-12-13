"""Run on the installed Apple silicon reader-simulator bench."""
import argparse
import datetime
import json
from pathlib import Path
import re
import sys
import zipfile
import x4_ui as ui
import verify_125 as pair

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "input-125"


def seed(kit, folder):
    inventory = pair.verify(kit)
    table = json.loads((kit / "evidence/pair-admission.json").read_bytes())["payload_files"]
    with zipfile.ZipFile(kit / pair.SD) as archive:
        archive.extractall(folder)
    pair.verify_card(folder, table)
    return inventory, table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calibrated", action="store_true")
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--case", choices=("switch", "store", "files", "settings"), default="switch")
    args = parser.parse_args()
    ui.seed = seed
    ui.CARD = pair.SD
    out = ROOT / "runs" / datetime.datetime.now(datetime.timezone.utc).strftime("125-%Y%m%dT%H%M%S-%fZ")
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
