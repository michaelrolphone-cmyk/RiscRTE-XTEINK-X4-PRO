"""Run with X4_KIT pointing to an extracted, unmodified 125 bench."""
import os
import json
import hashlib
from pathlib import Path
import re
import sys
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from features import runner as r, fixture
from features.flows import Case, step

KIT = Path(os.environ.get('X4_KIT', r.bench.KIT)).resolve()


def write_receipts(out, case, shot_times=None):
    """Small CLI evidence fixture, including every requested input and capture."""
    blocks = [('boot', r.receipt_steps(r.ui.START))]
    blocks += [(name, list(r.actions(keys))+['shot:'+name])
               for name, keys, *_ in r.plan(case)]
    events = []
    for index, (name, texts) in enumerate(blocks):
        end = (shot_times or {}).get(name, (index+1)*100)
        for offset, text in enumerate(texts):
            event = dict(type='step', text=text, step=text.split(':',1)[0], ok=True,
                         guest_ms=end-len(texts)+offset+1, i=len(events))
            if event['step'] == 'shot':
                event['name'] = text.split(':',1)[1]
                event['size'] = [480,800]
                path = out/'shots'/(event['name']+'.png')
                if path.is_file():
                    with Image.open(path) as im:
                        event['pixels_sha256'] = hashlib.sha256(im.convert('L').tobytes()).hexdigest()
                else:
                    event['pixels_sha256'] = '0'*64
            events.append(event)
    events.append(dict(type='end', ok=True))
    (out/'cli.stdout').write_text('\n'.join(json.dumps(e) for e in events)+'\n')
    return events


class Contracts(unittest.TestCase):
    def test_live_plan_validation(self):
        r.validate_cases()

    def test_input_grammar_rejects_unbounded_and_invalid_commands(self):
        for value in ('+0', '+-1', '+1000', '480,0', '0,800', '-1,20', 'hmp:quit',
                      '../escape', 'north!', 'touch:3,4'):
            with self.subTest(value=value), self.assertRaises((ValueError, RuntimeError)):
                list(r.actions(value))

    def test_inventory_ledger_matches_every_scenario(self):
        import json
        coverage = json.loads((r.ROOT/'features/coverage.json').read_text())
        rows = {row['id']: row for row in coverage['applications']}
        self.assertEqual({c.app for c in r.CASES}, set(rows))
        for app, row in rows.items():
            self.assertEqual({c.name for c in r.CASES if c.app == app}, set(row['case_ids']))

    def test_scenarios(self):
        names = set()
        for case in r.CASES:
            with self.subTest(case=case.name):
                self.assertNotIn(case.name, names)
                names.add(case.name)
                self.assertRegex(case.name, r'^[a-z0-9-]+$')
                self.assertTrue(case.steps)
                for diagnostic in (False, True):
                    shots = {'boot'}
                    for name, actions, expected, delta, area in r.plan(case, diagnostic):
                        self.assertNotIn(name, shots)
                        self.assertGreaterEqual(delta, 0)
                        self.assertTrue(0 <= area[0] < area[2] <= 480)
                        self.assertTrue(0 <= area[1] < area[3] <= 800)
                        if expected.startswith('='):
                            self.assertIn(expected[1:], shots)
                        elif expected.startswith('#'):
                            self.assertIn(expected[1:], r.CALC)
                        elif not expected.startswith('@'):
                            re.compile(expected)
                            self.assertTrue(expected or delta)
                        shots.add(name)
                        for token in r.actions(actions):
                            if token.startswith('touch:'):
                                x, y = map(int, token[6:].split(','))
                                self.assertTrue(0 <= x < 480 and 0 <= y < 800)
                            else:
                                self.assertRegex(token, r'^(wait:[1-9]\d*|press:(home|up|down)|swipe:(up|down|left|right))$')
                if case.app in fixture.NESTED and ':' in case.route:
                    self.assertFalse(any(a.startswith('touch:') for a in r.script(case)))
                    self.assertTrue(any(a.startswith('touch:') for a in r.script(case, True)))

    @unittest.skipUnless((KIT/fixture.FACTORY).is_file(), 'exact offline kit not supplied')
    def test_inventory_and_fixture(self):
        inventory = r.bench.pair.verify(KIT)
        self.assertEqual(set(inventory['apps']), {c.app for c in r.CASES})
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as card:
            tmp = fixture.prepare(KIT, Path(temp))
            before = (KIT/fixture.FACTORY).read_bytes()
            after = (tmp/fixture.FACTORY).read_bytes()
            self.assertEqual(before[:0x2f0000], after[:0x2f0000])
            self.assertEqual(before[0x800000:0xff2038], after[0x800000:0xff2038])
            self.assertEqual(before[0xff2060:], after[0xff2060:])
            self.assertNotEqual(before, after)
            fixture.seed(tmp, Path(card))
            for app in fixture.NESTED:
                path = Path(card)/inventory['apps'][app]['path']
                for file in (path, path.with_name('manifest.json')):
                    self.assertEqual(file.read_bytes(), (file.parent.parent/file.name).read_bytes())
        self.assertEqual(inventory, r.bench.pair.verify(KIT))


class Evidence(unittest.TestCase):
    LOG = """ESP-ROM:
RTE_BOOT board=validated drivers=admitted
settings entry window elapsed_ms=6234 pending=0
app entry begin file=/bootfs/settings.elf
app entry returned file=/bootfs/settings.elf
app unload end file=/bootfs/settings.elf result=ok
stage=display-complete
"""

    def inspect(self, log=None, stale=False, wrong=False, missing=False, receipts='valid', details=False):
        case = Case('settings', 'test', '396,690', 'SETTINGS', (step('edit', '200,200', 'EDIT'),))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'log.txt').write_text(log or self.LOG)
            (root/'shots').mkdir()
            for name, x in [('boot', 24), ('entry', 159), ('edit', 159 if stale else 280), ('home', 24)]:
                if missing and name == 'edit':
                    continue
                im = Image.new('L', (480, 800), 255)
                ImageDraw.Draw(im).rectangle((x, 120, x+80, 710), fill=0)
                im.save(root/'shots'/(name+'.png'))
            events = write_receipts(root, case)
            if receipts == 'missing':
                (root/'cli.stdout').unlink()
            elif receipts != 'valid':
                target = next(e for e in events if e.get('name') == 'edit')
                if receipts == 'failed-shot':
                    target['ok'] = False
                elif receipts == 'unconfirmed-shot':
                    target.pop('ok')
                elif receipts == 'missing-shot':
                    events.remove(target)
                elif receipts == 'duplicate-shot':
                    events.insert(events.index(target)+1, dict(target))
                elif receipts == 'wrong-action':
                    next(e for e in events if e.get('text') == 'touch:200,200')['text'] = 'touch:201,200'
                elif receipts == 'failed-action':
                    next(e for e in events if e.get('text') == 'touch:200,200')['ok'] = False
                elif receipts == 'missing-time':
                    target.pop('guest_ms')
                elif receipts == 'reversed-time':
                    target['guest_ms'] = 1
                elif receipts == 'wrong-size':
                    target['size'] = [240,240]
                elif receipts == 'missing-pixel-identity':
                    target.pop('pixels_sha256')
                elif receipts == 'swapped-frame':
                    im = Image.new('L',(480,800),255)
                    ImageDraw.Draw(im).rectangle((360,120,440,710),fill=0)
                    im.save(root/'shots/edit.png')
                else:
                    raise ValueError(receipts)
                (root/'cli.stdout').write_text('\n'.join(json.dumps(e) for e in events)+'\n')
            inv = dict(apps={'settings': {'path':'settings.elf'}})
            with patch.object(r, 'read_text', return_value='WRONG' if wrong else 'SETTINGS EDIT'):
                result = r.inspect(case, root, inv)
                return result if details else result[1]

    def test_ok(self):
        self.assertEqual(self.inspect(), [])

    def test_screen_regressions(self):
        for flag in ['stale', 'wrong', 'missing']:
            with self.subTest(flag=flag):
                self.assertTrue(self.inspect(**{flag: True}))

    def test_capture_requires_successful_named_receipt_and_exact_inputs(self):
        for mode in ('missing', 'failed-shot', 'unconfirmed-shot', 'missing-shot',
                     'duplicate-shot', 'wrong-action', 'failed-action', 'missing-time', 'reversed-time',
                     'wrong-size', 'missing-pixel-identity', 'swapped-frame'):
            with self.subTest(mode=mode):
                checks, errors = self.inspect(receipts=mode, details=True)
                self.assertTrue(errors)
                edit = next(c for c in checks if c['check'] == 'edit')
                self.assertFalse(edit['passed'])
                self.assertEqual(edit['status'], 'not_run')

    def test_lifecycle_regressions(self):
        for old, new in [('settings.elf', 'Apps/other/settings.elf'), ('result=ok','result=failed'),
                         ('pending=0', 'pending=1'), ('display-complete', 'display-failed'),
                         ('entry returned', 'entry missing'), ('ESP-ROM:', 'ESP-ROM: ESP-ROM:')]:
            with self.subTest(old=old):
                self.assertTrue(self.inspect(self.LOG.replace(old, new)))
        for fault in ['Guru Meditation', 'app retention file=x', 'PSRAM allocation failed',
                      'app init skipped', 'RTE_BOOT error=failed']:
            self.assertTrue(self.inspect(self.LOG+fault))

    def test_optional_init_hook_is_not_a_failure(self):
        marker = 'app init skipped file=/bootfs/settings.elf reason=no-init-hook\n'
        self.assertEqual(self.inspect(marker+self.LOG), [])
        for reason in ('rejected', 'no-init-hook-invalid', ''):
            self.assertTrue(self.inspect(marker.replace('no-init-hook', reason)+self.LOG))

    def test_second_invocation_needs_its_own_unload(self):
        self.assertTrue(self.inspect(self.LOG+'app entry begin file=/bootfs/settings.elf\n'))

    def test_missing_entry_never_counts_feature_as_executed(self):
        case = Case('settings', 'sample', '396,690', 'SETTINGS', (step('edit','200,200','EDIT'),))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out/'log.txt').write_text(self.LOG.replace('entry begin', 'entry missing'))
            checks, errors = r.inspect(case, out, {'apps': {'settings': {'path':'settings.elf'}}})
            self.assertTrue(errors)
            self.assertTrue(all(c['status'] == 'not_run' for c in checks))

    def test_numeric_equality_rejects_a_small_digit_change(self):
        case = Case('settings', 'sample', '396,690', 'SETTINGS',
                    (step('stable', '+2', '=entry', 0, (27,140,450,350)),))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out/'log.txt').write_text(self.LOG)
            (out/'shots').mkdir()
            for name,x in [('boot',24),('entry',159),('stable',159),('home',24)]:
                im = Image.new('L',(480,800),255)
                draw = ImageDraw.Draw(im)
                draw.rectangle((x,120,x+80,710),fill=0)
                if name=='stable':
                    draw.rectangle((280,200,284,205),fill=0)  # 30 pixels, below old500 tolerance
                im.save(out/'shots'/(name+'.png'))
            write_receipts(out, case)
            with patch.object(r,'read_text',return_value='SETTINGS'):
                checks,errors=r.inspect(case,out,{'apps':{'settings':{'path':'settings.elf'}}})
            self.assertTrue(errors)
            stable=next(c for c in checks if c['check']=='stable')
            self.assertEqual(stable['difference'],30)
            self.assertFalse(stable['passed'])

    def test_firmware_fault_marks_later_features_unexecuted(self):
        import json
        case=Case('settings','sample','396,690','SETTINGS',
                  (step('save','200,200','SAVED'),step('reopen','200,200','SETTINGS')))
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            (out/'log.txt').write_text(self.LOG+'RTE_STAGE us=150000 app retention file=x\n')
            write_receipts(out, case, dict(boot=10,entry=100,save=160,reopen=200,home=250))
            checks,errors=r.inspect(case,out,{'apps':{'settings':{'path':'settings.elf'}}})
            by_name={row['check']:row for row in checks}
            self.assertTrue(errors)
            self.assertEqual(by_name['save']['status'],'failed')
            self.assertEqual(by_name['reopen']['status'],'not_run')
            self.assertEqual(by_name['home']['status'],'not_run')


class LogEvidence(unittest.TestCase):
    def inspect_event(self, event):
        case = Case('settings', 'log-test', '396,690', 'SETTINGS',
                    (step('change', '200,200', '@name=changed'),))
        log = ('ESP-ROM:\nRTE_BOOT board=validated drivers=admitted\n'
               'settings entry window elapsed_ms=6234 pending=0\n'
               'RTE_STAGE us=150000 app entry begin file=/bootfs/settings.elf\n'+event+
               '\nRTE_STAGE us=350000 app entry returned file=/bootfs/settings.elf\n'
               'RTE_STAGE us=360000 app unload end file=/bootfs/settings.elf result=ok\n'
               'APP t_ms=380 stage=display-complete\n')
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out/'log.txt').write_text(log)
            (out/'shots').mkdir()
            for name,x in [('boot',24),('entry',159),('change',280),('home',24)]:
                im = Image.new('L',(480,800),255)
                ImageDraw.Draw(im).rectangle((x,120,x+80,710),fill=0)
                im.save(out/'shots'/(name+'.png'))
            write_receipts(out, case)
            with patch.object(r,'read_text',return_value='SETTINGS'):
                checks, errors = r.inspect(case,out,{'apps':{'settings':{'path':'settings.elf'}}})
        return next(c for c in checks if c['check']=='change'), errors

    def test_event_must_follow_previous_capture_and_precede_current_capture(self):
        for ms in (150, 200, 301, 900):
            with self.subTest(ms=ms):
                check, errors = self.inspect_event(f'RTE_STAGE us={ms*1000} stage=action name=changed')
                self.assertTrue(errors)
                self.assertFalse(check['passed'])
        check, errors = self.inspect_event('APP t_ms=250 stage=action name=changed')
        self.assertEqual(errors, [])
        self.assertTrue(check['passed'])
        self.assertEqual(check['log_guest_ms_interval'], [250,250])

    def test_untimestamped_event_needs_both_neighboring_clocks_inside_window(self):
        check, errors = self.inspect_event('APP t_ms=210 before\nname=changed\nAPP t_ms=290 after')
        self.assertEqual(errors, [])
        self.assertEqual(check['log_guest_ms_interval'], [210,290])
        for low,high in ((190,290),(210,310),(290,210)):
            with self.subTest(low=low,high=high):
                check, errors = self.inspect_event(f'APP t_ms={low} before\nname=changed\nAPP t_ms={high} after')
                self.assertTrue(errors)
                self.assertFalse(check['passed'])

    def test_duration_is_not_a_timestamp_and_order_is_preserved(self):
        check, errors = self.inspect_event('elapsed_us=250000 name=changed')
        self.assertTrue(errors)
        self.assertFalse(check['passed'])
        rows = r.log_intervals('APP t_ms=210 name=changed\nAPP t_ms=220 name=changed\n')
        position, interval = r.bounded_log_event(rows,'name=changed',0,200,300)
        next_position, next_interval = r.bounded_log_event(rows,'name=changed',position,200,300)
        self.assertGreater(next_position,position)
        self.assertEqual((interval,next_interval),([210,210],[220,220]))
        with self.assertRaises(RuntimeError):
            r.bounded_log_event(rows,'name=changed',next_position,200,300)


class Replay(unittest.TestCase):
    def test_end_receipt_and_restarts(self):
        r.check_cli('{"type":"end","ok":true}')
        for receipt in ('', '{"type":"step","ok":true}', '{"type":"end","ok":false}',
                        '{"type":"step","ok":false}\n{"type":"end","ok":true}',
                        '{"type":"step","restarts":1}\n{"type":"end","ok":true}'):
            with self.subTest(receipt=receipt),self.assertRaises(RuntimeError):
                r.check_cli(receipt)

    def test_replay_requires_the_whole_exact_emitted_sequence(self):
        case=next(c for c in r.CASES if c.name=='clock')
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            events=write_receipts(out,case)
            r.check_cli((out/'cli.stdout').read_text(),r.script(case))
            for altered in (events[1:],events[:-2]+events[-1:],
                            events[:2]+[dict(events[2],text='shot:wrong')]+events[3:],
                            [events[-1]]):
                with self.subTest(altered=altered[:1]),self.assertRaises(RuntimeError):
                    r.check_cli('\n'.join(json.dumps(e) for e in altered),r.script(case))

    def test_exact_actions_pair_timing_and_engine_identity(self):
        case=next(c for c in r.CASES if c.name=='clock')
        with tempfile.TemporaryDirectory() as tmp:
            kit=Path(tmp)
            (kit/r.ui.GUEST).write_bytes(b'factory fixture')
            (kit/r.ui.CARD).write_bytes(b'SD fixture')
            args=SimpleNamespace(kit=kit,calibrated=False)
            valid=dict(steps=r.script(case),calibrated=False,stock=False,cold_gauge=False,
                       factory=r.ui.digest(kit/r.ui.GUEST),sd=r.ui.digest(kit/r.ui.CARD),
                       emulator='a'*64,reader_check='b'*64)
            r.check_replay(valid,case,args)
            for key,value in [('steps',[]),('calibrated',True),('factory','c'*64),
                              ('sd','d'*64),('stock',True),('cold_gauge',True),
                              ('emulator','unknown'),('reader_check','unknown')]:
                with self.subTest(key=key),self.assertRaises(RuntimeError):
                    r.check_replay(dict(valid,**{key:value}),case,args)

    def test_replayed_pass_is_not_reported_as_fresh_execution(self):
        case=next(c for c in r.CASES if c.name=='clock')
        inv={'apps':{'paper_clock':{'version':'test'},'settings':{'version':'test'}}}
        result=dict(app='paper_clock',case=case.name,passed=True,app_entered=True,
                    checkpoint_counts={'passed':5,'failed':0,'not_run':0})
        summary=r.summarize([result],inv,[case],replay=True)
        self.assertTrue(summary['replay'])
        self.assertEqual(summary['unentered_apps'],['settings'])
        self.assertEqual(summary['hardware_status'],'not_tested')
        self.assertTrue(summary['unexecuted_cases'])

    def test_failed_launch_remains_unentered(self):
        case=next(c for c in r.CASES if c.name=='clock')
        inv={'apps':{'paper_clock':{'version':'test'}}}
        result=dict(app='paper_clock',case=case.name,passed=False,app_entered=False,
                    checkpoint_counts={'passed':0,'failed':1,'not_run':4})
        summary=r.summarize([result],inv,[case])
        self.assertEqual(summary['passed'],0)
        self.assertEqual(summary['unentered_apps'],['paper_clock'])
        self.assertEqual(summary['apps']['paper_clock']['checkpoints_not_run'],4)

    def test_entry_point_delegates_feature_selection(self):
        for args in (['--suite','features'],['--case','arithmetic'],['--app=calculator'],['--list']):
            with self.subTest(args=args),patch.object(r,'main',return_value=23) as run:
                self.assertEqual(r.bench.main(args),23)
                run.assert_called_once_with(args)

    def test_pre_vm_failure_is_not_a_failed_firmware_feature(self):
        case=next(c for c in r.CASES if c.name=='arithmetic')
        inv={'apps':{'calculator':{'path':'Apps/calculator/calculator.elf','version':'fixture'}}}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            args=SimpleNamespace(replay=None,kit=root,diagnostic=False,calibrated=False)
            with patch.object(r.ui,'execute',side_effect=RuntimeError('Unix socket permission denied')):
                result=r.run(case,args,root,inv)
            self.assertEqual(result['status'],'not_run')
            self.assertEqual(result['execution_state'],'not_started')
            self.assertEqual(result['failure_stage'],'emulator_startup')
            self.assertFalse(result['app_entered'])
            self.assertTrue(all(c['status']=='not_run' for c in result['checks']))
            summary=r.summarize([result],inv,[case])
            self.assertEqual((summary['passed'],summary['failed'],summary['not_run']),(0,0,1))

    def test_rejected_replay_never_credits_existing_frames_or_app_entries(self):
        case=Case('settings','rejected','396,690','SETTINGS',(step('edit','200,200','EDIT'),))
        inv={'apps':{'settings':{'path':'settings.elf'}}}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source=root/'replay'/case.name
            source.mkdir(parents=True)
            (source/'shots').mkdir()
            (source/'log.txt').write_text(Evidence.LOG)
            (source/'provenance.json').write_text(json.dumps({'steps':['wrong script']}))
            (source/'cli.stdout').write_text('{"type":"end","ok":true}\n')
            (source/'cli.stderr').write_text('')
            (root/'output').mkdir()
            args=SimpleNamespace(replay=root/'replay',kit=root,diagnostic=False,calibrated=False)
            with patch.object(r,'inspect') as inspect:
                result=r.run(case,args,root/'output',inv)
            inspect.assert_not_called()
            self.assertEqual(result['status'],'not_run')
            self.assertEqual(result['execution_state'],'rejected_replay')
            self.assertEqual(result['failure_stage'],'evidence_admission')
            self.assertFalse(result['app_entered'])
            self.assertEqual(result['checkpoint_counts']['passed'],0)
            self.assertTrue(all(c['status']=='not_run' for c in result['checks']))


class ExecutionContract(unittest.TestCase):
    def execute(self, timeout):
        import json
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            engine=root/'engine'
            engine.mkdir()
            for path in (root/'cli',root/'check.py',root/r.ui.GUEST,root/r.ui.CARD,
                         engine/'qemu-system-xtensa'):
                path.write_bytes(b'contract fixture')
            out=root/'run'
            stdout='{"type":"end","ok":true}\n'
            def run(cmd, **kwargs):
                self.assertEqual(Path(cmd[cmd.index('--out')+1]),out)
                self.assertFalse(out.exists() and any(out.iterdir()),
                                 'reader CLI rejects a nonempty --out directory')
                if timeout:
                    raise subprocess.TimeoutExpired(cmd,420,output=stdout.encode(),stderr=b'partial')
                out.mkdir(exist_ok=True)
                (out/'log.txt').write_text('ESP-ROM:\napp init skipped file=/bootfs/model_viewer.elf reason=no-init-hook\n')
                return SimpleNamespace(returncode=0,stdout=stdout,stderr='')
            with patch.multiple(r.ui, ROOT=root, CLI=root/'cli', ENGINE=engine,CHECK=root/'check.py'), \
                 patch.object(r.ui,'read_module',return_value=SimpleNamespace(MACHINE={r.ui.BOARD:r.ui.PROFILE})), \
                 patch.object(r.ui,'seed',return_value=({'apps':{},'drivers':{}},{})), \
                 patch.object(r.ui.subprocess,'run',side_effect=run):
                if timeout:
                    with self.assertRaisesRegex(RuntimeError,'partial evidence retained'):
                        r.ui.execute(root,False,False,['shot:boot'],out,False)
                else:
                    r.ui.execute(root,False,False,['shot:boot'],out,False)
            self.assertEqual((out/'cli.stdout').read_text(),stdout)
            self.assertEqual(json.loads((out/'provenance.json').read_text())['steps'],['shot:boot'])
            if timeout:
                self.assertEqual((out/'cli.stderr').read_text(),'partial')

    def test_cli_receives_empty_output_directory(self):
        self.execute(False)

    def test_timeout_preserves_partial_receipts_and_identity(self):
        self.execute(True)


if __name__ == '__main__':
    unittest.main()
