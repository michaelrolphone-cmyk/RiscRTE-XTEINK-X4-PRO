#!/usr/bin/env python3
"""Run a fresh X4 Pro session on a copy of an offline RiscRTE bench kit."""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "eink-qemu.app/Contents/MacOS/eink-qemu"
ENGINE = ROOT / "engine-src/build"
CHECK = ROOT / "reader-simulator/emulator/check.py"
SHARE = ROOT / "eink-qemu.app/Contents/Resources/qemu/share"
BOARD = "X4 Pro"
PROFILE = "x4pro"
GUEST = "factory-candidate-erases-data-0x0.bin"
CARD = "X4-0.1.124-Complete-SD-Keep-Existing.zip"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def seed(kit, folder):
    """Require the exact pair and preserve existing card contents elsewhere."""
    require(digest(ROOT / "input/verify_x4.py") ==
            "595195647a24a54db70b1ace8655bf53093305ea3a348dcf208d9dce1be98b0a",
            "unexpected bench verifier")
    verify = read_module("verify_x4", ROOT / "input/verify_x4.py")
    inventory = verify.verify(kit)
    with zipfile.ZipFile(kit / CARD) as z:
        z.extractall(folder)
    table = json.loads((kit / "evidence/pair-admission.json").read_text())["payload_files"]
    verify.verify_card(folder, table)
    return inventory, table


def execute(kit, stock, calibrated, scenario, out, cold):
    sim = read_module("reader_check", CHECK)
    require(sim.MACHINE[BOARD] == PROFILE, "unexpected simulator mapping")
    env = dict(os.environ, EINK_QEMU_SHARE=str(SHARE))
    env.pop("EINK_QEMU_BIN", None)
    with tempfile.TemporaryDirectory(prefix="x4-ui-") as tmp:
        folder = Path(tmp)
        inventory, table = seed(kit, folder)
        provenance = dict(
            factory=digest(kit / GUEST), sd=digest(kit / CARD), payload_files=len(table),
            apps=len(inventory["apps"]), drivers=len(inventory["drivers"]),
            emulator=digest((ROOT / "eink-qemu.app/Contents/Resources/qemu/bin" if stock else ENGINE)
                            / "qemu-system-xtensa"),
            cli=digest(CLI), stock=stock, cold_gauge=stock or cold, calibrated=calibrated,
            reader_check=digest(CHECK), steps=scenario)
        cmd = [str(CLI), "run", str(kit / GUEST), "--machine", PROFILE, "--out", str(out),
               "--timeout", "180", "--ready-timeout", "180", "--ready-quiet", "3", "--input-quiet", "0"]
        if not stock:
            cmd += ["--qemu", str(ENGINE)]
            if not cold:
                for option in ("cw2017.mode=0", "cw2017.soc-alert=128"):
                    cmd += ["--qemu-arg=-global", "--qemu-arg=" + option]
        if not calibrated:
            cmd += ["--qemu-arg=-global",
                    "--qemu-arg=driver=esp32s3.icache,property=psram-read-ns,value=0"]
        for name in ("Apps", "Drivers", "fonts"):
            cmd.extend(["--put", str(folder / name)])
        cmd += scenario
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=420)
        except subprocess.TimeoutExpired as exc:
            # Preserve the receipt and input identities even when firmware hangs.
            out.mkdir(parents=True, exist_ok=True)
            for name, content in (("stdout", exc.stdout), ("stderr", exc.stderr)):
                if isinstance(content, bytes):
                    content = content.decode(errors="replace")
                (out / ("cli." + name)).write_text(content or "")
            raise RuntimeError("emulator exceeded 420 seconds; partial evidence retained") from exc
        finally:
            # The reader CLI requires --out to be absent or empty on entry.
            # Keep metadata in memory until it has admitted the run directory.
            out.mkdir(parents=True, exist_ok=True)
            (out / "provenance.json").write_text(json.dumps(provenance, indent=2))
    (out / "cli.stderr").write_text(proc.stderr)
    (out / "cli.stdout").write_text(proc.stdout)
    console = (out / "log.txt").read_text(errors="replace") if (out / "log.txt").exists() else ""
    # app_main-only applications legitimately have no optional init hook.
    # Runtime emits no-init-hook only when admission succeeded; the caller
    # still has to prove actual entry, feature outcomes and successful exit.
    errors = re.findall(r"(?im)^.*(?:RTE_BOOT error=|PORTABLE_APP error=|stage=app-retain|"
                        r"app init skipped(?! file=\S+ reason=no-init-hook(?:\s|$))|"
                        r"app load end file=\S+ result=failed|phase=init-or-entry-rejected|Guru Meditation|panic'ed|"
                        r"abort\(\) was called|assert failed:|Backtrace:).*", console)
    require(not errors, "firmware error: " + str(errors[:3]))
    require(proc.returncode == 0, "emulator failed: " + proc.stderr[-500:] + proc.stdout[-500:])
    events = [json.loads(s) for s in proc.stdout.splitlines() if s.startswith("{")]
    require(events and events[-1].get("type") == "end" and events[-1]["ok"], "incomplete emulation")
    require(not any(e.get("ok") is False for e in events), "failed emulator step")
    require(not any(e.get("restarts", 0) for e in events), "unexpected reboot")
    require(console.count("ESP-ROM:") <= 1, "repeat ROM boot")
    require("RTE_BOOT state=idle" not in console, "premature return to idle")


def frame(out, name):
    path = out / "shots" / (name + ".png")
    with Image.open(path) as source:
        im = source.convert("L")
    require(im.size == (480, 800), "wrong panel dimensions")
    dark = sum(im.histogram()[:128])
    require(500 < dark < 383500, name + " is blank or nearly blank")
    return im


def changed(a, b, box):
    return sum(ImageChops.difference(a, b).crop(box).histogram()[80:])


START = ["--rtc", "2026-01-01T09:06:00", "wait-log:stage=boot-animation-end", "wait:8", "shot:boot"]
SMOKE = START + [
    "press:down", "wait:2", "shot:down", "swipe:down", "wait:3", "shot:quick",
    "press:home", "wait:4", "shot:back", "touch:396,690", "wait:8",
    "shot:settings", "press:home", "wait:5", "shot:home"]
STORE = START + [
    "swipe:up", "wait:5", "shot:apps", "touch:80,480", "wait:10",
    "shot:store", "press:home", "wait:5", "shot:home"]
FILES = START + ["touch:84,690", "wait:8", "shot:files", "press:home", "wait:5", "shot:home"]


def validate(out, store, files):
    console = (out / "log.txt").read_text(errors="replace")
    expected = ["RTE_BOOT board=validated drivers=admitted", "app entry begin file=/bootfs/default.elf",
                "stage=boot-animation-end", "stage=display-complete"]
    if files:
        expected += ["stage=action name=clock-launch", "app entry begin file=/bootfs/file_browser.elf",
                     "app entry returned file=/bootfs/file_browser.elf", "stage=display-complete"]
    elif store:
        expected += ["stage=action name=clock-launch", "app entry begin file=/bootfs/springboard.elf",
                     "app entry begin file=/bootfs/app_store.elf",
                     "app entry returned file=/bootfs/app_store.elf", "stage=display-complete"]
    else:
        expected += ["stage=action name=navigation", "stage=action name=quick-controls-open",
                     "stage=action name=physical-home", "stage=action name=quick-controls-close",
                     "stage=touch-picked-up", "stage=touch-released tap=eligible",
                     "stage=action name=clock-launch", "app entry begin file=/bootfs/settings.elf",
                     "app entry returned file=/bootfs/settings.elf", "stage=display-complete"]
    pos = 0
    for event in expected:
        start = console.find(event, pos)
        require(start >= 0, "missing or out-of-order firmware event " + event)
        pos = start + len(event)
    frames = ("boot", "apps", "store", "home") if store else (
        "boot", "down", "quick", "back", "settings", "home")
    if files:
        frames = ("boot", "files", "home")
    photos = {name: frame(out, name) for name in frames}
    # Ignore clock changes. Compare the action area and persistent Home dock separately.
    region, dock = (20, 255, 460, 770), (22, 634, 458, 770)
    counts = {}
    for a, b in zip(frames, frames[1:]):
        count = changed(photos[a], photos[b], region)
        counts[a + " to " + b] = count
        if b != "down":
            require(count > 6000, f"{a} -> {b} did not redraw the expected content ({count})")
    for name in ("home",) if store or files else ("down", "back", "home"):
        require(changed(photos["boot"], photos[name], dock) < 500, name + " lacks Home dock")
    return {"changed_pixels": counts, "firmware_events": expected}

def control(out):
    sim = read_module("reader_check", CHECK)
    catalog = json.loads((CHECK.parent.parent / "web/site/emulator.json").read_text())
    ref = next(r for r in catalog["builds"] if r["id"] ==
               "crosspoint-reader-crosspoint-reader-2-1-0rc-x4-pro")
    binary = ROOT / "control.bin"
    sim.fetch(ref["url"], str(binary))
    require(digest(binary) == ref["sha256"], "wrong reference image")
    booted, keys, error = sim.boot(str(CLI), str(binary), BOARD, str(out), ref["power_hold"])
    require(booted and keys and not error, f"reference failed {booted=} {keys=} {error=}")
    require(changed(frame(out, "boot"), frame(out, "down"), (0, 0, 480, 800)) > 100,
            "reference Down had no visible effect")
    return {"control": ref["id"], "sha256": ref["sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--store", action="store_true", help="test launcher and App Store on a fresh boot")
    group.add_argument("--files", action="store_true", help="test the Files shortcut on a fresh boot")
    group.add_argument("--control", action="store_true", help="run upstream CrossPoint smoke test only")
    group.add_argument("--stock", action="store_true", help="unmodified QEMU (diagnostic)")
    group.add_argument("--cold-gauge", action="store_true", help="simulate unconfigured battery (diagnostic)")
    parser.add_argument("--calibrated", action="store_true", help="use default peripheral and PSRAM timing")
    parser.add_argument("--script", type=Path, help="additional eink-qemu steps after the smoke test")
    args = parser.parse_args()
    if args.control and (args.script or args.calibrated):
        parser.error("upstream control uses its own fixed steps and timing")
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)
    out = runs / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
    result = {"target": "CrossPoint (control)" if args.control else "RiscRTE X4 Pro 0.1.124",
              "pass": False, "run": str(out)}
    print(out, flush=True)
    try:
        if args.control:
            result.update(control(out))
        else:
            steps = list(STORE if args.store else FILES if args.files else SMOKE)
            if args.script:
                extra = args.script.read_text()
                steps.extend(line.strip() for line in extra.splitlines() if line.strip()
                             and not line.lstrip().startswith("#"))
            execute(ROOT / "input", args.stock, args.calibrated, steps, out, args.cold_gauge)
            result.update(validate(out, args.store, args.files))
        result["pass"] = True
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    out.mkdir(parents=True, exist_ok=True)
    report = json.dumps(result, indent=2)
    (out / "result.json").write_text(report + "\n")
    print(report)
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
