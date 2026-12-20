"""X4 Pro scenarios. All coordinates are physical 480 x 800 panel pixels.
A checkpoint is (name, input sequence, OCR pattern, minimum changed pixels,
optional rectangle). Empty pattern means a non-text action such as rotation.
Coverage describes intended assertions, not execution results; see coverage.json.
Sources and preserved-binary limitations are recorded there. In particular,
the six nested-path applications require the explicitly diagnostic fixture.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    app: str
    name: str
    route: str
    title: str
    steps: tuple
    leave: str = 'home'


CASES = []


def add(app, name, route, title, *steps, leave='home'):
    CASES.append(Case(app, name, route, title, steps, leave))


def step(name, actions, pattern='', pixels=200, area=(16, 95, 464, 780)):
    return name, actions, pattern, pixels, area


# Key strings use "x,y", "home", "down", "<direction>!" for swipe,
# and "+N" for guest time. Each tap includes one guest second to render.
add('paper_clock', 'clock', '', 'POINTS|CONTEXTS|NEXT POINT',
    step('down', 'down', '@name=navigation', 0),
    step('up', 'up', '@name=navigation', 0),
    step('quick', 'down! +2', 'QUICK ACTIONS'),
    step('close', 'home +3', '=boot'))
add('paper_clock', 'quiet', '', 'POINTS|CONTEXTS|NEXT POINT',
    step('open', 'down! +2', 'QUICK ACTIONS'),
    step('dnd-on', '112,350 +2', '@quick-action state=apply', 2500, (30,300,240,398)),
    step('dnd-off', '112,350 +1', '=open', 2500, (30,300,240,398)),
    step('dismiss', 'home +3', '=boot'),
    step('responsive', 'down! +2', 'QUICK ACTIONS'),
    step('close', 'home +3', '=boot'))
add('paper_clock', 'light', '', 'POINTS|CONTEXTS|NEXT POINT',
    step('open', 'down! +2', 'QUICK ACTIONS'),
    step('brightness', '366,144 +2', 'FRONTLIGHT', 300, (40,93,450,188)),
    step('temperature', '148,243 +2', 'WARM', 300, (40,192,450,278)),
    step('disable-light', '110,551 +3', 'FRONTLIGHT', 2000, (23,502,240,601)),
    step('restore-light', '110,551 +3', 'FRONTLIGHT', 2000, (23,502,240,601)),
    step('close', 'home +3', '=boot'))
add('paper_clock', 'radios', '', 'POINTS|CONTEXTS|NEXT POINT',
    step('open', 'down! +2', 'QUICK ACTIONS'),
    step('airplane', '350,349 +4', 'AIRPLANE'),
    step('restore', '350,349 +4', 'AIRPLANE'),
    step('bluetooth', '350,449 +5', 'BLUETOOTH'),
    step('bluetooth-off', '350,449 +5', 'BLUETOOTH'),
    step('wifi-off', '117,448 +4', 'WI.?FI'),
    step('wifi-on', '117,448 +4', 'WI.?FI'),
    step('context-detection', '112,650 +4', 'CONTEXT'),
    step('close', 'home +3', '=boot'))
add('springboard', 'pages', 'grid', 'APPS',
    step('page-two', 'left! +2', 'STOPWATCH|HOLLOW|READER'),
    step('end-clamp', 'left! +2', '=page-two', 0),
    step('page-one', 'right! +2', '=entry'),
    step('down', 'down', 'APPS', 60), step('up', 'up', 'APPS', 60))
add('file_browser', 'folders', '84,690', 'FILES',
    step('apps', '100,237 +5', 'BLE.?BUTTONS|CALCULATOR'),
    step('scroll', 'up! +4', 'FILES'),
    step('menu', '415,53 +2', 'FILE OPTIONS'),
    step('hidden', '178,340 +2', 'ON|FILES'),
    step('back-home', 'home +4', '=boot'), leave='')
add('file_browser', 'search', '84,690', 'FILES',
    step('options', '415,53 +2', 'FIND BY NAME'),
    step('search-editor', '145,139 +3', 'FIND|SEARCH|NAME|CANCEL|KEYBOARD'),
    step('cancel-editor', '56,46 +3', 'FILES|FILE OPTIONS'))
add('app_store', 'catalog', '1:0,2', 'APP STORE',
    step('next', '404,735 +2', 'INSTALLED'),
    step('previous', '185,735 +2', '=entry'),
    step('select', '174,249 +3', 'MANAGE|INSTALLED'),
    step('manage', '291,731 +3', 'REMOVE|UNINSTALL|VERSION|DETAIL|INSTALLED|MANAGE'))
add('app_store', 'check-store', '1:0,2', 'INSTALLED',
    step('offline-check', '296,736 +8', 'CANCEL|NETWORK|CONNECT|OFFLINE|FAILED|RETRY', 0))
add('ota_update', 'firmware', '1:2,1', 'FIRMWARE UPDATE',
    step('offline-check', '296,732 +8', 'CANCEL|CONNECT|OFFLINE|FAILED|RETRY', 0))
add('wifi_settings', 'wireless', '1:1,1', 'WI.?FI SETTINGS',
    step('scan', '160,431 +7', 'NETWORK|SCAN|FOUND|ACCESS|RETRY'))
add('wifi_settings', 'ssid', '1:1,1', 'NETWORK NAME',
    step('network-editor', '150,178 +3', 'NETWORK|CANCEL|KEYBOARD|SSID'),
    step('cancel-editor', '56,46 +3', 'WI.?FI SETTINGS'),
    step('unchanged-network', '+1', 'ENTER MANUALLY OR SCAN', 0))
add('usb_sd_transfer', 'usb', '1:1,2', 'READY TO TRANSFER',
    step('virtual-host', '201,651 +6', 'USB|TRANSFER|HOST|EJECT'),
    # Home is deliberately locked while USB owns the card. Cleanup must be
    # confirmed before testing the Home transition; retained PHY is a failure.
    step('stop', '201,651 +6', '@USB transfer stopped: result=0', 0),
    step('released', '+1', 'TRANSFER ENDED|SAFELY EJECTED|DISCONNECTED|READY TO TRANSFER', 0))
add('battery', 'gauge', '1:2,0', 'BATTERY',
    step('refresh', '358,726 +2', 'CHARGING|GAUGE', 0),
    step('details', '111,627 +1', 'VOLT|CELL|DETAIL|BATTERY|POWER|GAUGE'),
    step('refresh-details', '358,728 +2', 'BATTERY VOLTAGE|POWER DETAILS', 0),
    step('previous', '111,728 +2', '=entry'))
add('battery', 'broadcast', '1:2,0', 'BATTERY',
    step('options', '357,626 +2', 'BROADCAST|BLUETOOTH|UNAVAILABLE'))
add('stopwatch', 'lap', '2:1,2', 'STOPWATCH',
    step('start', '95,630 +3', 'RUNNING'),
    step('advance', '+3', 'RUNNING', 40, (27,140,450,350)),
    step('pause', '95,630 +2', 'PAUSED'),
    step('paused-stable', '+3', '=pause', 0, (27,140,450,350)),
    step('reset-confirm', '232,630 +1', 'CONFIRM|RESET', 300),
    step('reset-keeps-time', '+1', '=pause', 0, (27,140,450,350)),
    step('zero', '232,630 +1', '=entry', 40, (27,140,450,350)),
    step('zero-state', '+1', 'PAUSED', 0))
for app, route, edit, title in [('alarms','1:0,1','220,340','ALARMS'),
                              ('countdown','1:2,3','220,365','COUNT[DO]OWN|DURATION')]:
    # Alarms initially suggests the next minute. Advance its hour so the
    # schedule cannot expire during the rendering/guest-time waits below.
    future_hour = [step('hours', '220,212 +2', 'HOUR|DONE'),
                   step('future-hour', '348,452 +1', '', 20),
                   step('hour-done', '240,628 +2', 'DRAFT|HOUR')]
    add(app, app, route, title,
        step('refresh', '360,733 +2', 'NOT SCHEDULED|DURATION|ALERT', 0),
        step('edit', edit+' +2', 'HOUR|MINUTE|DRAFT'),
        *(future_hour if app == 'alarms' else []),
        step('minutes', '220,316 +2', 'MINUTE|DONE'),
        step('increment', '335,450 +1', '', 20),
        step('decrement', '145,450 +1', '=minutes', 20),
        step('accept', '204,625 +2', 'DRAFT|HOUR'),
        step('back', '171,729 +2', title),
        step('schedule', '109,626 +4', 'ONCE.*SCHEDULED' if app == 'alarms' else 'COUNTDOWN RUNNING'),
        step('cancel', '345,627 +4', 'CANCEL SAVED|NOT SCHEDULED'))
add('countdown', 'countdown-zero', '1:2,3', 'COUNT[DO]OWN|DURATION',
    # The verified fresh pair starts at 00:05:00. Assert that precondition
    # before decrementing, rather than silently depending on prior app state.
    step('edit', '240,372 +2', 'MINUTE.*05'),
    step('minutes', '240,324 +2', 'MINUTE'),
    step('zero-minutes', '132,452 132,452 132,452 132,452 132,452', r'\b[0O]{2}\b', 20),
    step('accept', '240,628 +2', 'DRAFT'),
    step('back', '132,732 +2', 'DURATION'),
    step('reject-zero', '132,628 +2', 'CHOOSE A NONZERO DURATION'))
add('calculator', 'arithmetic', '1:1,3', 'CALCULATOR',
    step('multiply', '80,280 397,385 185,280 292,595', '#56', 100, (32,105,440,180)),
    step('tools', '350,727', 'CLEAR|DELETE|SIGN'),
    step('negate', '222,385', '#-56'),
    step('backspace', '350,727 210,485', '#-5', 35, (32,105,440,204)),
    step('clear', '350,727 210,276', '#0', 30, (32,105,440,204)),
    step('division-zero', '80,280 395,275 82,590 291,592', 'DIVIDE BY ZERO|DIGIT OR CLEAR'),
    step('recover', '81,493', '#1', 30, (32,105,440,204)),
    step('recover-arithmetic', '399,599 187,493 293,599', '#3', 30, (32,105,440,204)))
add('calculator', 'keys', '1:1,3', 'CALCULATOR',
    step('add', '83,490 398,594 187,489 293,595', '#3'),
    step('subtract', '398,487 185,488 292,590', '#1'),
    step('clear-before-decimal', '348,732 240,276', '#0', 30, (32,105,440,204)),
    step('decimal', '185,593 +2 185,383 +2', '#0.5'),
    step('duplicate-decimal', '187,599', '#0.5', 0),
    step('divide', '396,280 +2 295,489 +2 294,596 +2', '#0.166667'))
add('calculator', 'error-clear', '1:1,3', 'CALCULATOR',
    step('division-zero', '81,493 399,281 81,599 293,599', 'DIVIDE BY ZERO'),
    step('clear-error', '348,732 240,276', '#0', 30, (32,105,440,204)),
    step('decimal-after-clear', '187,599 187,387', '#0.5', 30, (32,105,440,204)),
    step('tools', '348,732', 'CLEAR|DELETE|SIGN'),
    step('nested-back', '240,732', '#0.5', 0))

# Settings rows share the same draft/save editor. Isolate changes per VM.
for name, y, title, scroll in [
        ('set-time', 130, 'SET TIME|HOUR', False),
        ('time-zone', 224, 'TIME ZONE|UTC', False),
        ('rtc', 410, 'RTC BASIS|LOCAL TIME', False),
        ('hardware-key', 496, 'TOP.RIGHT KEY|DESK CLOCK', False),
        ('about', 585, 'ABOUT|VERSION|BUILD', False),
        ('face', 662, 'CLOCK FACE|SPARSE', False),
        ('flip', 374, 'FLIP UI|ROTATION', True),
        ('language', 460, 'LANGUAGE|ENGLISH', True),
        ('desk', 545, 'DESK ORIENTATION|LANDSCAPE', True),
        ('sleep', 635, 'TIME TO SLEEP|SECONDS', True),
        ('storage', 720, 'STORAGE|SETTINGS AVAILABLE', True)]:
    before = [step('scroll', 'up! +2', 'TIME TO SLEEP')] if scroll else []
    editable = name in {'set-time', 'time-zone', 'face', 'flip', 'language', 'desk', 'sleep'}
    # Editors hold a draft even before it changes. Explicit Cancel -> Discard
    # returns to Settings; Home then leaves the application. Read-only pages
    # only need their nested Back. Do not label this editor-open coverage a save.
    close = [step('cancel-draft', '132,732 +2', 'UNSAVED DRAFT'),
             step('discard-draft', '348,732 +2', 'SETTINGS')]
    add('settings', name, '396,690', 'SETTINGS', *before,
        step('open-'+name, f'188,{y} +2', title),
        *(close if editable else [step('back-settings', '132,732 +2', 'SETTINGS')]))
for action, result in [('discard', '12.HOUR'), ('save', '24.HOUR')]:
    finish = [step('prompt', 'home +2', 'UNSAVED DRAFT'),
              step('keep', '131,727 +2', 'TIME FORMAT'),
              step('prompt-again', 'home +2', 'UNSAVED DRAFT'),
              step('discard', '345,727 +3', 'SETTINGS'),
              step('exit', 'home +4', '=boot')] if action == 'discard' else [
              step('save', '345,727 +3', 'SETTINGS'), step('exit', 'home +4', '=boot')]
    add('settings', 'format-'+action, '396,690', 'SETTINGS',
        step('editor', '153,330 +2', 'TIME FORMAT'),
        step('change', '233,300 +1', 'DRAFT ONLY|SAVE', 3000, (32,145,446,354)),
        *finish, step('reopen', '396,690 +7', result),
        step('reopen-editor', '153,330 +2', '=editor' if action == 'discard' else '=change',
             0, (32,144,448,344)),
        step('cancel-reopened', '132,732 +2', 'UNSAVED DRAFT'),
        step('discard-reopened', '348,732 +2', 'SETTINGS'))
add('settings', 'format-cancel', '396,690', 'SETTINGS',
    step('editor', '153,330 +2', 'TIME FORMAT'),
    step('change', '233,300 +1', 'DRAFT ONLY', 3000, (32,145,446,354)),
    step('cancel', '132,732 +2', 'UNSAVED DRAFT'),
    step('keep', '132,732 +2', '=change', 0, (32,144,448,344)),
    step('cancel-again', '132,732 +2', 'UNSAVED DRAFT'),
    step('discard', '348,732 +2', 'SETTINGS'),
    step('reopen-editor', '153,330 +2', '=editor', 0, (32,144,448,344)),
    step('cancel-reopened', '132,732 +2', 'UNSAVED DRAFT'),
    step('discard-reopened', '348,732 +2', 'SETTINGS'))
add('settings', 'sleep-cancel', '396,690', 'SETTINGS',
    step('scroll', 'up! +2', 'TIME TO SLEEP'),
    step('editor', '188,635 +2', 'TIME TO SLEEP'),
    step('increase', '392,294 +1', 'SECONDS', 20, (32,120,448,190)),
    step('cancel', '132,732 +2', 'UNSAVED DRAFT'),
    step('discard', '348,732 +2', 'SETTINGS'),
    step('reopen-editor', '188,635 +2', '=editor', 0, (32,120,448,190)),
    step('cancel-reopened', '132,732 +2', 'UNSAVED DRAFT'),
    step('discard-reopened', '348,732 +2', 'SETTINGS'))
add('ble_buttons', 'buttons', '1:2,2', 'BLE BUTTONS',
    step('page-up', '122,313', 'UNAVAILABLE', 0),
    step('page-down', '352,313', 'UNAVAILABLE', 0),
    step('copy', '126,527', 'UNAVAILABLE', 0),
    step('paste', '355,527', 'UNAVAILABLE', 0),
    step('reconnect', '130,728 +4', 'RECONNECT|PAIR|UNAVAILABLE', 0))
add('ble_touchpad', 'pad', '1:0,3', 'TOUCHPAD',
    step('click', '216,322', 'PAIR|RECONNECT', 0),
    step('motion', 'left!', 'TOUCHPAD', 0),
    step('reconnect', '130,728 +4', 'RECONNECT|PAIR|UNAVAILABLE', 0))
for app, route in [('ble_buttons','1:2,2'), ('ble_touchpad','1:0,3')]:
    add(app, app.replace('_', '-')+'-settings', route, 'BLE BUTTONS|TOUCHPAD',
        step('pairing-settings', '346,725 +5', 'BLUETOOTH|PAIRING|SETTINGS'))
add('daily-digest', 'news', '2:0,0', 'WI.?FI CONNECTION F[A-R]ILED|SAVE A NETWORK',
    step('retry', '242,415 +5', 'WI.?FI CONNECTION F[A-R]ILED|SAVE A NETWORK', 0),
    step('close', '244,521 +4', '=boot'), leave='')
add('ebook-reader', 'reader', '2:1,0', 'LIBRARY|BOOKS|OPEN BOOK|NO BOOK',
    step('browse', 'down', 'BOOK|LIBRARY|OPEN'),
    step('options', '420,52 +2', 'SETTINGS|OPTIONS|FONT|MENU'))
add('gameboy', 'game', '2:2,0', 'SAVE|ROTATE|SETTING',
    step('controls', '127,532 380,540 310,608', '', 40, (36,68,442,436)),
    step('save', '315,34 +2', 'SAV|STATE'),
    step('load', '406,34 +2', 'LOAD|STATE'),
    step('settings', '389,772 +2', 'SETTINGS|SOUND|SPEED'))
add('gameboy', 'rotate', '2:2,0', 'SAVE|ROTATE|SETTING',
    step('rotate', '86,461 +2', '', 5000))
add('hollow_trail', 'trail', '2:0,1', 'HOLLOW|TRAIL|CHAPTER',
    step('movement', 'down +2', '', 500),
    step('reverse', 'up +2', '', 500))
add('model_viewer', 'model', '2:1,1', 'VIEWER|BUILTIN|WIRE',
    step('shading', '413,34 +2', 'SHADED', 1000),
    step('rotate', 'left! +2', '', 1000, (32,110,445,690)),
    step('pan', '240,770 right! +2', '', 500, (32,110,445,690)),
    step('zoom', '392,769 up! +2', '', 500, (32,110,445,690)))
add('obd-dashboard', 'dashboard', '2:2,1', 'RPM|GAUGES|CONNECT MODULE|SPEED',
    step('next-panel', 'left! +2', 'RPM|SPEED|TEMPERATURE|GAUGE'))
add('obd-test', 'module', '2:0,2', 'NO MODULE|ELM327|OBD.II MODULE',
    step('search-module', '211,688 +5', 'SEARCHING|BLUETOOTH|MODULE|SCAN'))

# Nested apps use three launcher pages on the diagnostic layout.
add('ble_scanner', 'scanner', '1:0,3', 'BLE SCANNER',
    step('sensors', '352,731 +1', 'SHOW ALL', 100, (245,685,450,782)),
    step('all', '352,731 +1', '=entry', 100, (245,685,450,782)),
    step('scan', '114,731 +3', 'ENABLE|BLUETOOTH|SCAN|STOP'))
add('points_in_time', 'points', '185,695', 'POINTS IN TIME',
    step('edit', '150,235 +2', 'EDIT POINT'),
    step('notify-end', '416,338 +2', 'NOTIFY', 100, (380,310,449,368)),
    step('warning', '416,399 +2', 'WARNING', 100, (380,370,449,430)),
    step('weekend', '380,620 +2', 'WEEKEND|DAYS|EDIT POINT', 300, (28,519,454,646)),
    step('weekdays', '233,620 +2', 'MON.FRI|WEEKEND|DAYS|EDIT POINT', 300, (28,519,454,646)),
    step('daily', '92,620 +2', 'EVERY DAY|DAYS|EDIT POINT', 100, (28,519,454,646)),
    step('enabled', '377,687 +2', 'ENABLED|EDIT POINT'))
for name,y,pattern in [('type',150,'TYPE|BREAK'),('time',213,'TIME|HOUR'),
                       ('duration',279,'DURATION|MIN'),('notify',462,'NOTIFY|VISUAL')]:
    add('points_in_time', 'point-'+name, '185,695', 'POINTS IN TIME',
        step('edit', '150,235 +2', 'EDIT POINT'), step(name, f'247,{y} +2', pattern))
add('points_in_time', 'add-point', '185,695', 'POINTS IN TIME',
    step('new', '419,46 +2', 'NEW POINT|ADD POINT|TYPE'))
for name,y,pattern in [('rules',390,'CONTEXT|NEW'),('library',482,'LIBRARY|RECOGNI'),
                       ('activity',563,'ACTIVITY|HISTORY'),('sources',648,'SOURCES|AUDIO|RF')]:
    add('contexts', 'context-'+name, '295,695', 'AUTO SWITCH',
        step(name, f'212,{y} +2', pattern), leave='64,47 +2 home')
add('contexts', 'auto-switch', '295,695', 'AUTO SWITCH',
    step('enable', '401,162 +2', 'AUTO IS ON|ENABLE|CONFIRM'),
    step('disable', '349,162 +2', 'AUTO IS OFF'))
for name,y in [('today',342), ('all-tasks',421)]:
    add('lists', name, '2:0,2', 'MY LISTS|YOUR FIRST LIST',
        step('filter', f'190,{y} +2', 'TODAY|ALL TASKS|NO TASK|ADD TASK'),
        step('back-lists', '56,46 +2', 'MY LISTS|YOUR FIRST LIST'))
add('lists', 'new-list', '2:0,2', 'MY LISTS|YOUR FIRST LIST',
    # NEW LIST follows the empty-state card, below the initial viewport.
    step('reveal-create', 'up! +2', 'NEW LIST'),
    step('create', '240,728 +2', 'NEW LIST|GROCERIES|CUSTOM'),
    step('cancel-create', '56,46 +2', 'MY LISTS|YOUR FIRST LIST'))
add('timecard', 'weeks', '3:0,0', 'TIME CARD',
    step('previous-week', '397,737', 'WEEKS'),
    step('this-week', '185,737', '=entry'),
    step('open', '293,738 +2', 'PUNCH|START|DAY'),
    step('select-day', '297,737 +2', 'TIME|PUNCH|START|END|EDIT'),
    step('edit-punch', '293,738 +2', 'CLOCK IN|DONE SAVES|CANCEL KEEPS ORIGINAL'),
    step('cancel-punch', '132,740 +2', '=select-day', 0, (32,130,448,620)))
add('waterfall', 'spectrum', '3:1,0', 'CAPTURE|MONITOR|SPEC',
    step('waterfall', '165,51 +2', 'FALL|MONITOR', 200, (10,12,460,693)),
    step('spectrum', '56,52 +2', 'SPEC|CAPTURE', 200, (10,12,460,693)),
    step('retry', '39,770 +2', 'CAPTURE FAILED|START RETRY|STOP', 0),
    leave='380,769')

add('wifi_settings', 'wifi-security', '1:1,1', 'PASSWORD PROTECTED',
    step('open', '116,334 +2', 'OPEN NETWORK'),
    step('secured', '116,334 +2', 'PASSWORD PROTECTED'))
add('wifi_settings', 'wifi-password', '1:1,1', 'WI.?FI SETTINGS',
    step('password-editor', '142,257 +2', 'PASSWORD|CANCEL|KEYBOARD'),
    step('cancel-editor', '56,46 +3', 'WI.?FI SETTINGS'),
    step('unchanged-password', '+1', 'NOT ENTERED', 0))
add('wifi_settings', 'wifi-invalid', '1:1,1', 'WI.?FI SETTINGS',
    step('empty-ssid', '145,501 +3', 'ENTER|REQUIRED|EMPTY|MISSING', 40),
    step('disconnect', '163,580 +3', 'DISCONNECTED', 40))
add('wifi_settings', 'wifi-profiles', '1:1,1', 'WI.?FI SETTINGS',
    step('profiles', 'up! +2', 'SAVE CREDENTIALS|SAVED NETWORKS|PRIVACY'),
    step('top', 'down! +2', 'NETWORK NAME'))
add('file_browser', 'file-options', '84,690', 'FILES',
    step('menu', '415,53 +2', 'FILE OPTIONS'),
    step('refresh', '122,229 +2', 'FILES'),
    step('options', '415,53 +2', 'FILE OPTIONS'),
    step('item', '166,505 +3', 'SELECTED ITEM|COPY|RENAME|PROPERTIES|DETAILS'))
add('file_browser', 'volumes', '84,690', 'FILES',
    step('menu', '415,53 +2', 'FILE OPTIONS'),
    step('switch', '190,590 +3', 'VOLUME|SD CARD|STORAGE|INTERNAL'))
add('app_store', 'installed-scroll', '1:0,2', 'APP STORE',
    step('more', 'up! +3', 'INSTALLED'),
    step('top', 'down! +3', 'CHECK / RETRY|REPOSITORY RELEASE'))
add('paper_clock', 'quick-swipe', '', 'NEXT POINT|CONTEXTS',
    step('quick', 'down! +2', 'QUICK ACTIONS'),
    step('swipe-close', 'up! +3', '=boot'))
add('paper_clock', 'quick-usb', '', 'NEXT POINT|CONTEXTS',
    step('quick', 'down! +2', 'QUICK ACTIONS'),
    step('transfer', '350,551 +7', 'READY TO TRANSFER|USB SD TRANSFER'),
    step('close', 'home +4', '=boot'))
