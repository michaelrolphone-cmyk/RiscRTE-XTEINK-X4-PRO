"""Real X4 UI tests. One new virtual device and paired SD per scenario."""
import argparse
import concurrent.futures
import datetime
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parent / 'x4_bench_124/emulator')]
import test_125 as bench
import x4_ui as ui
from features.flows import CASES, step
from features.fixture import prepare, NESTED

OCR = shutil.which('tesseract') or '/opt/homebrew/bin/tesseract'
FATAL = re.compile(r'RTE_BOOT error=|PORTABLE_APP error=|stage=app-retain|app retention file=|'
                   r'app load end file=\S+ result=failed|RTE_BOOT state=idle|'
                   r'app init skipped(?! file=\S+ reason=no-init-hook(?:\s|$))|phase=init-or-entry-rejected|Guru Meditation|panic.ed|'
                   r'abort\(\) was called|assert failed:|Backtrace:|allocation failed|restart required')
CALC = {
        '-56': '52594801d551ad6a96d5c8cedd3e1c30af3e169a849e6f9a3466a99e31d0b776',
        '-5': '1ff43c3049c9084f8667a9c0da6c4aaa9174b380b2be39282b11d7829dcc0ac1',
        '3': '3caef9a7ecba72f837e328111c4e36de2d5876934b5e9b4badbb4f2ddf15fed2',
        '0.5': 'a25113b5bfb6df8e38409696bd07bc9a933492076120f976a7d3b3762d9317d7',
        '0.166667': 'e53ca4c7fcd1176874b252c740057cc9b257ef8fb9291d04488c15885c1f836c',
        '56': '87e3a68ee1361372c5bc861365145c5e8c3afd12f81dd44791c4b0b63a6cdc04',
        '0': '40873712aabbdefdc07ae7a1205f05dc3e2a7a785099bc8231386eb829058705',
        '1': '6c7319b164805ad4c78a72aca123b1a5d633d3ce607b61f7fb5297552d5787a2'}
DOCK = (22, 634, 458, 770)
BODY = (16, 95, 464, 780)


def actions(spec):
    for item in spec.split():
        if re.fullmatch(r'\+[1-9]\d{0,2}', item):
            yield 'wait:' + item[1:]
            continue
        if re.fullmatch(r'(up|down|left|right)!', item):
            yield 'swipe:' + item[:-1]
        elif re.fullmatch(r'\d{1,3},\d{1,3}', item):
            x, y = map(int, item.split(','))
            ui.require(0 <= x < 480 and 0 <= y < 800, 'touch outside physical panel')
            yield 'touch:' + item
        elif item in ('home', 'up', 'down', 'left', 'right', 'confirm', 'back'):
            yield 'press:' + item
        else:
            raise ValueError('unsupported input token: ' + item)
        yield 'wait:1'


def plan(case, diagnostic=False):
    route = case.route
    if case.app in NESTED and ':' in route and not diagnostic:
        # Prove the original grid ends before these tiles. Do not dispatch
        # a different app at a diagnostic coordinate on the unmodified kit.
        yield step('launcher', 'up! +4', 'APPS')
        yield step('page2', 'left! +2', 'APPS')
        yield step('page3', 'left! +2', 'APPS', 1000)
        yield step('home', 'home +4', '=boot')
        return
    if route == 'grid' or ':' in route:
        yield step('launcher', 'up! +4', 'APPS')
        if route != 'grid':
            page, tile = route.split(':')
            for n in range(2, int(page)+1):
                yield step('page'+str(n), 'left! +2', 'APPS')
            x, y = map(int, tile.split(','))
            route = f'{80+x*160},{160+y*160}'
        else:
            route = ''
    yield step('entry', route + ' +7' if route else '+1', case.title, 1000 if route else 0)
    yield from case.steps
    if case.leave and case.app != 'paper_clock':
        yield step('home', case.leave + ' +4', '=boot')


def script(case, diagnostic=False):
    steps = list(ui.START)
    for name, keys, *_ in plan(case, diagnostic):
        steps.extend(actions(keys))
        steps.append('shot:'+name)
    return steps


def read_text(im, psm=11):
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    p = subprocess.run([OCR, 'stdin', 'stdout', '--psm', str(psm)], input=buf.getvalue(),
                       capture_output=True, timeout=15, check=True)
    return ' '.join(p.stdout.decode().split())


def validate_cases():
    """Reject broken plans before starting an expensive virtual device."""
    names = set()
    for case in CASES:
        ui.require(case.name not in names and re.fullmatch(r'[a-z0-9-]+', case.name),
                   'invalid or duplicate case ' + case.name)
        names.add(case.name)
        for diagnostic in (False, True):
            shots = {'boot'}
            for name, keys, expected, minimum, box in plan(case, diagnostic):
                ui.require(name not in shots and re.fullmatch(r'[a-z0-9-]+', name),
                           'duplicate or unsafe screenshot name: ' + name)
                ui.require(minimum >= 0 and 0 <= box[0] < box[2] <= 480 and
                           0 <= box[1] < box[3] <= 800, 'invalid screenshot region')
                if expected.startswith('='):
                    ui.require(expected[1:] in shots, 'forward frame reference')
                elif expected.startswith('#'):
                    ui.require(expected[1:] in CALC, 'missing calculator oracle')
                elif not expected.startswith('@'):
                    re.compile(expected)
                    ui.require(expected or minimum, 'checkpoint has no assertion')
                list(actions(keys))
                shots.add(name)


def receipt_steps(scenario):
    """CLI option/value pairs are configuration, not emitted step receipts."""
    steps = list(scenario)
    if steps[:1] == ['--rtc']:
        ui.require(len(steps) > 1, 'missing RTC argument')
        steps = steps[2:]
    ui.require(not any(s.startswith('--') for s in steps), 'unsupported script option')
    return steps


def check_cli(text, expected_steps=None):
    events = [json.loads(s) for s in text.splitlines() if s.startswith('{')]
    ui.require(events and events[-1].get('type') == 'end' and events[-1].get('ok') is True,
               'incomplete CLI run')
    ui.require(not any(x.get('restarts', 0) for x in events), 'unexpected reboot')
    ui.require(not any(x.get('ok') is False for x in events), 'failed emulator step')
    ui.require(not any(x.get('type') == 'error' for x in events), 'CLI reported an error')
    emitted = [e for e in events if e.get('type') == 'step']
    ui.require(all(e.get('ok') is True for e in emitted), 'unconfirmed emulator step')
    if expected_steps is not None:
        ui.require([e.get('text') for e in emitted] == receipt_steps(expected_steps),
                   'CLI receipts differ from the requested script')


def shot_receipts(text):
    """Keep the entire input segment ending in each named capture."""
    receipts = {}
    pending = []
    for line in text.splitlines():
        if not line.startswith('{'):
            continue
        event = json.loads(line)
        if event.get('type') != 'step':
            continue
        pending.append({k: event[k] for k in ('text', 'ok', 'guest_ms') if k in event})
        if event.get('step') == 'shot':
            name = event.get('name')
            receipt = dict(guest_ms=event.get('guest_ms'), shot_ok=event.get('ok'),
                           input_receipts=pending, size=event.get('size'),
                           pixels_sha256=event.get('pixels_sha256'))
            if name in receipts:
                receipt['duplicate'] = True
            receipts[name] = receipt
            pending = []
    return receipts


def require_shot(receipts, name, expected):
    receipt = receipts.get(name)
    ui.require(receipt is not None, 'missing named shot receipt: '+name)
    ui.require(not receipt.get('duplicate'), 'duplicate shot receipt: '+name)
    ui.require(receipt.get('shot_ok') is True, 'shot did not succeed: '+name)
    ui.require(receipt.get('size') == [480,800], 'shot has the wrong panel size: '+name)
    ui.require(isinstance(receipt.get('pixels_sha256'), str) and
               re.fullmatch(r'[0-9a-f]{64}', receipt['pixels_sha256']),
               'shot is missing its pixel identity: '+name)
    events = receipt['input_receipts']
    ui.require([e.get('text') for e in events] == expected,
               'checkpoint input receipts differ: '+name)
    ui.require(all(e.get('ok') is True for e in events), 'checkpoint input failed: '+name)
    times = [e.get('guest_ms') for e in events]
    ui.require(all(type(t) is int and t >= 0 for t in times) and times == sorted(times),
               'missing or unordered guest time: '+name)
    return receipt


def require_frame_identity(receipt, frame, name):
    actual = hashlib.sha256(frame.tobytes()).hexdigest()
    ui.require(actual == receipt['pixels_sha256'], 'shot pixels differ from the CLI receipt: '+name)


def log_intervals(log):
    """Bound untimestamped lines by both neighboring timestamped lines."""
    rows = []
    offset = 0
    for line in log.splitlines(keepends=True):
        tick = re.search(r'\b(?:us=(\d+)|t_ms=(\d+))', line)
        ms = (int(tick[1])/1000 if tick[1] else int(tick[2])) if tick else None
        rows.append(dict(line=line, offset=offset, low=ms, high=ms))
        offset += len(line)
    previous = None
    for row in rows:
        if row['low'] is None:
            row['low'] = previous
        else:
            previous = row['low']
    following = None
    for row in reversed(rows):
        if row['high'] is None:
            row['high'] = following
        else:
            following = row['high']
    return rows


def bounded_log_event(rows, needle, position, previous_ms, current_ms):
    for row in rows:
        start = max(0, position-row['offset'])
        at = row['line'].find(needle, start)
        low, high = row['low'], row['high']
        if (at >= 0 and low is not None and high is not None and
                previous_ms < low <= high <= current_ms):
            return row['offset']+at+len(needle), [low, high]
    raise RuntimeError('no ordered log event within checkpoint guest-time bounds: '+needle)


def unexecuted_checks(case, diagnostic, reason):
    checks = [dict(check=name, actions=keys, expected=expected, passed=False,
                   status='not_run', reason=reason)
              for name, keys, expected, _, _ in plan(case, diagnostic)]
    if case.app in NESTED and ':' in case.route and not diagnostic:
        checks += [dict(check=name, actions=keys, expected=expected, passed=False,
                        status='not_run', reason=reason)
                   for name, keys, expected, _, _ in case.steps]
    return checks


def check_replay(provenance, case, args):
    """Reanalysis is allowed only for the same input bytes and exact actions."""
    ui.require(provenance['steps'] == script(case), 'different replay script')
    ui.require(provenance['calibrated'] is args.calibrated, 'timing mismatch')
    ui.require(provenance['factory'] == ui.digest(args.kit/ui.GUEST), 'different factory')
    ui.require(provenance['sd'] == ui.digest(args.kit/ui.CARD), 'different card')
    ui.require(provenance['stock'] is False and provenance['cold_gauge'] is False,
               'different simulation')
    for key in ('emulator', 'reader_check'):
        ui.require(re.fullmatch(r'[0-9a-f]{64}', provenance[key]), 'missing ' + key + ' identity')


def inspect(case, out, inventory, diagnostic=False):
    log = (out/'log.txt').read_text(errors='replace')
    intervals = log_intervals(log)
    errors = [line for line in log.splitlines() if FATAL.search(line)]
    fatal_ms = None
    last_ms = None
    for line in log.splitlines():
        tick = re.search(r'\b(?:us=(\d+)|t_ms=(\d+))', line)
        if tick:
            last_ms = int(tick[1])/1000 if tick[1] else int(tick[2])
        if FATAL.search(line):
            fatal_ms = last_ms
            break
    receipts = shot_receipts((out/'cli.stdout').read_text(errors='replace')) if (out/'cli.stdout').is_file() else {}
    if log.count('ESP-ROM:') != 1 or 'RTE_BOOT board=validated drivers=admitted' not in log:
        errors.append('boot count or driver admission')
    if not re.search(r'settings entry window elapsed_ms=\d+ pending=0', log):
        errors.append('startup did not settle')
    filename = inventory['apps'][case.app]['path']
    if diagnostic and case.app in NESTED:
        path = Path(filename)
        filename = str(path.parent.parent/path.name)
    entries = list(re.finditer(r'app entry begin file=(\S+)', log))
    entry = next((m for m in entries if m[1] == '/bootfs/'+filename), None)
    if not entry:
        errors.append('missing app entry '+filename)
    elif case.route and ':' in case.route and not any(
            m[1] == '/bootfs/springboard.elf' and m.start() < entry.start() for m in entries):
        errors.append('launcher did not precede app')
    elif case.app != 'paper_clock':
        target_entries = [m for m in entries if m[1] == entry[1]]
        for index, occurrence in enumerate(target_entries):
            # A prior successful exit cannot qualify a second invocation.
            stop = target_entries[index+1].start() if index+1 < len(target_entries) else len(log)
            tail = log[occurrence.end():stop]
            if not re.search('app entry returned file='+re.escape(entry[1])+r'\s.*?app unload end file='+
                             re.escape(entry[1])+r' result=ok.*?stage=display-complete', tail, re.S):
                errors.append('missing successful exit, unload or post-exit redraw '+filename+
                              ' invocation '+str(index+1))
    frames = {}
    try:
        require_shot(receipts, 'boot', receipt_steps(ui.START))
        boot = ui.frame(out, 'boot')
        require_frame_identity(receipts['boot'], boot, 'boot')
        frames['boot'] = boot
    except Exception as exc:
        errors.append('boot: ' + str(exc))
    previous = 'boot'
    pos = 0
    checks = []
    fault_seen = False
    for name, keys, expected, minimum, box in plan(case, diagnostic):
        preceding = previous
        previous = name
        row = dict(check=name, actions=keys, expected=expected, passed=False, status='not_run')
        checks.append(row)
        row.update(receipts.get(name, {}))
        try:
            require_shot(receipts, name, list(actions(keys))+['shot:'+name])
            ui.require(preceding in receipts and
                       type(receipts[preceding].get('guest_ms')) is int and
                       receipts[preceding]['guest_ms'] <= row['input_receipts'][0]['guest_ms'],
                       'checkpoint time precedes the prior capture')
        except Exception as exc:
            row['reason'] = 'checkpoint execution is unproven: '+str(exc)
            continue
        if errors and any(FATAL.search(line) for line in errors) and fatal_ms is None:
            row['reason'] = 'firmware fault has no timestamp; checkpoint completion cannot be established'
            continue
        if fatal_ms is not None and row.get('guest_ms', -1) >= fatal_ms:
            row['status'] = 'not_run' if fault_seen else 'failed'
            row['reason'] = 'firmware fault preceded this checkpoint at guest ms ' + str(fatal_ms)
            fault_seen = True
            continue
        path = out/'shots'/(name+'.png')
        if not path.is_file():
            row['reason'] = 'screenshot was not produced; checkpoint did not execute'
            continue
        if entry is None and name not in ('launcher', 'page2', 'page3', 'home'):
            row['reason'] = 'target application never entered; feature not exercised'
            continue
        try:
            im = ui.frame(out, name)
            require_frame_identity(receipts[name], im, name)
            frames[name] = im
        except Exception as exc:
            row['reason'] = 'captured frame identity is unproven: '+str(exc)
            continue
        try:
            row['status'] = 'failed'
            ui.require(preceding in frames, 'previous checkpoint has no valid frame')
            changed = ui.changed(im, frames[preceding], box)
            row.update(delta=changed, minimum=minimum, area=box)
            if expected.startswith('@'):
                pos, row['log_guest_ms_interval'] = bounded_log_event(
                    intervals, expected[1:], pos, receipts[preceding]['guest_ms'], row['guest_ms'])
            elif expected.startswith('='):
                region = DOCK if expected == '=boot' else box
                row['difference'] = ui.changed(im, frames[expected[1:]], region)
                # A digit can differ by fewer than 40 pixels. A 500-pixel
                # allowance used to accept a running timer as a paused one.
                row['equality_tolerance'] = 499 if expected == '=boot' else 0
                ui.require(row['difference'] <= row['equality_tolerance'],
                           'did not restore '+expected[1:])
            elif expected.startswith('#'):
                pixels = im.crop((30,112,450,160)).point(lambda x: 255 if x>127 else 0)
                row['display_sha256'] = hashlib.sha256(pixels.tobytes()).hexdigest()
                ui.require(row['display_sha256'] == CALC[expected[1:]], 'wrong calculator result')
            elif expected:
                row['text'] = read_text(im)
                if not re.search(expected, row['text'], re.I):
                    # Sparse OCR can omit white-on-black controls. A second
                    # segmentation mode must still find the same required text.
                    row['text_fallback'] = read_text(im, psm=6)
                ui.require(re.search(expected, row['text']+' '+row.get('text_fallback', ''), re.I),
                           'screen text mismatch')
            if name == 'entry':
                ui.require(entry is not None, 'app never entered')
                if case.app not in ('paper_clock','springboard'):
                    ui.require(ui.changed(im, frames['boot'], DOCK)>1000, 'still at Home')
            ui.require(changed >= minimum, 'expected panel region did not change')
            row['passed'] = True
            row['status'] = 'passed'
        except Exception as exc:
            row['error'] = str(exc)
            errors.append(name+': '+str(exc))
    if previous not in frames or 'boot' not in frames or ui.changed(frames[previous], frames['boot'], DOCK) >= 500:
        errors.append('last screenshot lacks Home dock')
    if case.app in NESTED and ':' in case.route and not diagnostic:
        for name, keys, expected, minimum, box in case.steps:
            checks.append(dict(check=name, actions=keys, expected=expected, passed=False,
                               status='not_run', reason='nested application is not reachable in the paired launcher'))
    if any(row['status'] == 'not_run' for row in checks):
        errors.append('one or more feature checkpoints did not execute')
    return checks, errors


def summarize(results, inventory, selected, replay=False, diagnostic=False):
    not_run = [r for r in results if r.get('status') == 'not_run']
    failed = sum(not r['passed'] and r not in not_run for r in results)
    apps = {}
    for app in inventory['apps']:
        rows = [r for r in results if r['app'] == app]
        apps[app] = dict(version=inventory['apps'][app]['version'],
                        cases_passed=sum(r['passed'] for r in rows),
                        cases_failed=sum(not r['passed'] and r not in not_run for r in rows),
                        cases_not_started=[r['case'] for r in rows if r in not_run],
                        cases_not_run=[c.name for c in CASES if c.app == app and c not in selected],
                        app_entered=any(r.get('app_entered') for r in rows),
                        checkpoints_not_run=sum(r['checkpoint_counts']['not_run'] for r in rows))
    return dict(schema=2, verified_pair=not diagnostic, replay=replay,
                attempted=len(results), passed=sum(r['passed'] for r in results),
                failed=failed, not_run=len(not_run), apps=apps,
                untested_apps=sorted(set(inventory['apps'])-{r['app'] for r in results}),
                unentered_apps=sorted(app for app, row in apps.items() if not row['app_entered']),
                unexecuted_cases=[dict(app=c.app, case=c.name, status='not_run', reason='not selected')
                                  for c in CASES if c not in selected] +
                                 [dict(app=r['app'], case=r['case'], status='not_run',
                                       reason=(r.get('errors') or ['execution did not start'])[0])
                                  for r in not_run],
                hardware_status='not_tested', cases=results)


def run(case, args, root, inventory):
    out = root/case.name
    result = dict(schema=2, app=case.app, case=case.name, passed=False, status='failed',
                  errors=[], checks=[], evidence_mode='replay' if args.replay else 'executed',
                  diagnostic=args.diagnostic, calibrated=args.calibrated,
                  verified_pair=not args.diagnostic, run=str(out))
    replay_admitted = args.replay is None
    try:
        if args.replay is None:
            with tempfile.TemporaryDirectory(prefix='x4-features-') as folder:
                source = args.kit.resolve()
                if args.diagnostic:
                    source = prepare(source, Path(folder))
                ui.execute(source, False, args.calibrated, script(case, args.diagnostic), out, False)
                check_cli((out/'cli.stdout').read_text(), script(case, args.diagnostic))
        else:
            src = args.replay/case.name
            out.mkdir()
            for item in ('log.txt','provenance.json','cli.stdout','cli.stderr'):
                shutil.copyfile(src/item, out/item)
            shutil.copytree(src/'shots', out/'shots')
            provenance = json.loads((out/'provenance.json').read_bytes())
            check_replay(provenance, case, args)
            check_cli((out/'cli.stdout').read_text(), script(case))
            result['replayed_from'] = str(src.resolve())
            replay_admitted = True
    except Exception as exc:
        result['errors'].append(str(exc))
    out.mkdir(parents=True, exist_ok=True)
    if args.replay is None:
        # Keep screenshots, logs and CLI receipts. Never archive private VM disks.
        for disk in ('card.img', 'flash.bin'):
            (out/disk).unlink(missing_ok=True)
    try:
        if replay_admitted:
            result['checks'], errors = inspect(case, out, inventory, args.diagnostic)
            result['errors'].extend(errors)
        else:
            result['checks'] = unexecuted_checks(case, args.diagnostic, 'replay evidence was not admitted')
    except Exception as exc:
        result['errors'].append(str(exc))
        result['checks'] = unexecuted_checks(case, args.diagnostic, 'execution evidence is unavailable: '+str(exc))
    result['passed'] = not result['errors'] and bool(result['checks'])
    result['checkpoint_counts'] = {state: sum(c['status'] == state for c in result['checks'])
                                   for state in ('passed', 'failed', 'not_run')}
    filename = inventory['apps'][case.app]['path']
    if args.diagnostic and case.app in NESTED:
        filename = str(Path(filename).parent.parent/Path(filename).name)
    console = (out/'log.txt').read_text(errors='replace') if (out/'log.txt').is_file() else ''
    result['app_entered'] = replay_admitted and bool(re.search(r'app entry begin file=/bootfs/'+re.escape(filename)+r'(?:\s|$)', console))
    guest_started = 'ESP-ROM:' in console
    result['execution_state'] = ('replayed' if replay_admitted else 'rejected_replay') if args.replay else (
        'guest_started' if guest_started else 'not_started')
    if result['execution_state'] in ('not_started', 'rejected_replay'):
        result['evidence_mode'] = 'not_executed' if args.replay is None else 'rejected_replay'
        result['status'] = 'not_run'
    else:
        result['status'] = 'passed' if result['passed'] else 'failed'
    result['failure_stage'] = None if result['passed'] else (
        'evidence_admission' if not replay_admitted else
        'emulator_startup' if not guest_started else
        'app_entry' if not result['app_entered'] else
        'firmware_runtime' if FATAL.search(console) else
        'incomplete_run' if result['checkpoint_counts']['not_run'] else 'assertion')
    result['evidence_sha256'] = {str(p.relative_to(out)): ui.digest(p)
        for p in sorted(out.rglob('*')) if p.is_file() and (p.suffix in ('.json', '.jsonl', '.txt', '.png')
                                                         or p.name in ('cli.stdout', 'cli.stderr'))
        and p.name != 'result.json'}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(case.name, result['status'].upper(), result['errors'][:3], flush=True)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kit', type=Path, default=bench.KIT)
    p.add_argument('--suite', choices=('features',), default='features')
    p.add_argument('--case', action='append', choices=['all']+[c.name for c in CASES])
    p.add_argument('--app', action='append', choices=sorted(set(c.app for c in CASES)))
    p.add_argument('--calibrated', action='store_true')
    p.add_argument('--diagnostic', action='store_true', help='test-only flat paths for six nested apps')
    p.add_argument('--list', action='store_true')
    p.add_argument('--jobs', type=int, choices=range(1,5), default=1)
    p.add_argument('--replay', type=Path)
    p.add_argument('--output', type=Path, help='new directory for this run and its coverage ledger')
    a = p.parse_args(argv)
    try:
        validate_cases()
    except (RuntimeError, ValueError) as exc:
        p.error(str(exc))
    selected = [c for c in CASES if (not a.case or 'all' in a.case or c.name in a.case)
                and (not a.app or c.app in a.app)]
    if a.diagnostic:
        selected = [c for c in selected if c.app in NESTED]
        if a.replay:
            p.error('replay requires an unmodified pair')
    if not selected:
        p.error('no cases selected')
    if a.list:
        for c in selected:
            print(c.app, c.name, ' '.join(s[0] for s in plan(c, a.diagnostic)))
        return 0
    a.kit = a.kit.expanduser().resolve()
    inventory = bench.pair.verify(a.kit)
    if set(inventory['apps']) != {c.app for c in CASES}:
        p.error('paired application inventory changed')
    root = (a.output or bench.BENCH_ROOT/'runs'/datetime.datetime.now(datetime.timezone.utc)
            .strftime('features-%Y%m%dT%H%M%S-%fZ')).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=False)
    print(root, flush=True)
    bench.configure_ui()
    if a.replay is None:
        for path in (ui.CLI, ui.ENGINE/'qemu-system-xtensa', ui.CHECK, Path(OCR)):
            if not path.is_file():
                p.error('missing emulator prerequisite: '+str(path))
    if a.diagnostic:
        from features.fixture import seed
        ui.seed = seed
    # Put one case per app first, so a partial run covers more of the inventory.
    by_app = {}
    for case in selected:
        by_app.setdefault(case.app, case)
    first = list(by_app.values())
    selected = first + [c for c in selected if c not in first]
    plan_record = dict(schema=2, evidence_mode='replay' if a.replay else 'executed',
        diagnostic=a.diagnostic, calibrated=a.calibrated, verified_pair=not a.diagnostic,
        factory=ui.digest(a.kit/ui.GUEST), sd=ui.digest(a.kit/ui.CARD),
        source_sha256={str(path.relative_to(ROOT)): ui.digest(path) for path in
                       [ROOT/'test_125.py', *sorted((ROOT/'features').glob('*.py'))]},
        cases={c.name: dict(app=c.app, steps=script(c, a.diagnostic)) for c in selected}
    )
    plan_record['source_sha256']['x4_ui.py'] = ui.digest(Path(ui.__file__))
    (root/'plan.json').write_text(json.dumps(plan_record, indent=2)+'\n')
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results = list(pool.map(lambda c: run(c,a,root,inventory), selected))
    summary = summarize(results, inventory, selected, bool(a.replay), a.diagnostic)
    coverage_path = ROOT/'features/coverage.json'
    if coverage_path.exists():
        summary['coverage_scope'] = json.loads(coverage_path.read_text())
    (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(f"{summary['passed']}/{len(results)} passed; {summary['failed']} failed; "
          f"{summary['not_run']} not run", flush=True)
    return int(any(not r['passed'] for r in results))


if __name__ == '__main__':
    sys.exit(main())
