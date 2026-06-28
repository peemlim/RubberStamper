#!/usr/bin/env python3
"""
Rubberstamper — Claude Code auto-approve bot with live analytics dashboard.
Setup:  .venv\Scripts\pip install keyboard pygetwindow rich
Run:    run.bat  (or .venv\Scripts\python rubberstamper.py as admin)
Toggle: Ctrl+Shift+A
"""
import keyboard, time, threading
from datetime import datetime
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.console import Group
from rich import box

LOGO = ('''\
       ..---..
     .'  _    `.
 __.'  (o)    :
`..._          ;
     `.       /
       ;      `..---...___
     .'                   `~-. .-')
    .                         ' _.'
   :                           :
   \\                           '
    +                         J
     `._                   _.'
        `~--....___...---~' mh\
''').rstrip()

# --- Config ---
HOTKEY     = 'ctrl+shift+a'
IDLE_SECS  = 1.0                # seconds idle before firing
COOLDOWN   = 3.0                # min seconds between approves
KEYS       = ['enter']          # Allow is pre-selected; just Enter confirms it
                                # ponytail: if wrong option gets picked, switch to ['y', 'enter']
TERMINALS  = ('claude', 'powershell', 'windows terminal', 'cmd', 'wt', 'visual studio code')
# --------------

state = {
    'enabled':       False,
    'approved':      0,
    'activity':      'Idle — toggle OFF',
    'last_approved': None,
    'start_time':    datetime.now(),
    'log':           [],           # recent activity log (last 5)
}

_last_key   = time.time()
_last_fire  = 0.0
_lock       = threading.Lock()

# Track all keypresses to measure idle time
def _on_key(_):
    global _last_key
    _last_key = time.time()

keyboard.hook(_on_key)

def _log(msg):
    ts = datetime.now().strftime('%H:%M:%S')
    with _lock:
        state['log'].append(f"[dim]{ts}[/dim]  {msg}")
        if len(state['log']) > 5:
            state['log'].pop(0)

def toggle(*_):
    state['enabled'] = not state['enabled']
    status = 'ON' if state['enabled'] else 'OFF'
    state['activity'] = 'Watching...' if state['enabled'] else 'Idle — toggle OFF'
    _log(f"Toggled [{'green' if state['enabled'] else 'red'}]{status}[/]")

keyboard.add_hotkey(HOTKEY, toggle)

def _is_terminal():
    try:
        import pygetwindow as gw
        w = gw.getActiveWindow()
        return w and any(k in w.title.lower() for k in TERMINALS)
    except:
        return True  # ponytail: assume terminal if pygetwindow unavailable

def _worker():
    global _last_key, _last_fire
    while True:
        time.sleep(0.2)
        if not state['enabled']:
            continue
        now   = time.time()
        idle  = now - _last_key
        since = now - _last_fire
        state['activity'] = f'Watching... (idle {idle:.1f}s)'

        if idle >= IDLE_SECS and since >= COOLDOWN and _is_terminal():
            state['activity'] = '[yellow]Approving...[/yellow]'
            for k in KEYS:
                keyboard.send(k)
                time.sleep(0.1)
            state['approved']      += 1
            state['last_approved']  = datetime.now()
            _last_fire = _last_key  = time.time()
            state['activity']       = '[green]Approved![/green] Watching...'
            _log(f"[green]Approved[/green]  (total: {state['approved']})")

threading.Thread(target=_worker, daemon=True).start()

def _uptime():
    delta = datetime.now() - state['start_time']
    h, rem = divmod(int(delta.total_seconds()), 3600)
    m, s   = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"

def _last_approved_str():
    if not state['last_approved']:
        return 'Never'
    secs = int((datetime.now() - state['last_approved']).total_seconds())
    if secs < 60:   return f'{secs}s ago'
    if secs < 3600: return f'{secs // 60}m ago'
    return f'{secs // 3600}h ago'

def _build():
    enabled = state['enabled']

    # Stats
    stats = Table(box=None, show_header=False, padding=(0, 1))
    stats.add_column('k', style='dim', width=14)
    stats.add_column('v')
    stats.add_row('Status',   Text('ON' if enabled else 'OFF', style='bold green' if enabled else 'bold red'))
    stats.add_row('Uptime',   _uptime())
    stats.add_row('Approved', f"[bold]{state['approved']}[/bold] commands")
    stats.add_row('Last',     _last_approved_str())
    stats.add_row('Activity', state['activity'])

    log_lines = '\n'.join(state['log']) if state['log'] else '[dim]No activity yet[/dim]'

    keys = Table(box=None, show_header=False, padding=(0, 1))
    keys.add_column('k', style='dim', width=14)
    keys.add_column('v', style='dim')
    keys.add_row('Toggle', HOTKEY)
    keys.add_row('Quit',   'Ctrl+C')

    # Two-column layout: stats left, logo right
    layout = Table(box=None, show_header=False, padding=(0, 2), expand=True)
    layout.add_column('left')
    layout.add_column('right', min_width=11, max_width=11, no_wrap=True, vertical='middle')
    layout.add_row(Group(stats, '', log_lines, '', keys), Text.from_markup(LOGO))

    return Panel(
        layout,
        title='[bold blue]Rubberstamper[/bold blue]',
        subtitle='[dim]made by peem with claude[/dim]',
        subtitle_align='right',
        border_style='blue',
        padding=(1, 2),
    )

with Live(_build(), refresh_per_second=4, screen=False) as live:
    try:
        while True:
            live.update(_build())
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass

print("\nStopped.")
