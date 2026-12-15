#!/usr/bin/env python3
"""B97: `upgrade_argv` picks the upgrade command by where agent_runner itself lives, not by sys.prefix.

    python3 tests/test_watch.py        (no network; a temp folder; well under a second)

A wrapper (openmx's ./kit) runs the system python3 with uv's site-packages on sys.path: sys.prefix is /usr,
and the old test fell through to `git -C …/site-packages pull`, which fails with exit 128. Now a clone (a .git
beside agent_runner/) pulls, a pipx install upgrades with pipx, and any other install with uv tool, wherever
UV_TOOL_DIR put it.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import watch as W  # noqa: E402
from agent_runner import watch_upgrade as WU, watch_usage as WUS  # noqa: E402

UV = ['uv', 'tool', 'upgrade', 'agent-runner']


def make(root: Path, rel: str, git: bool = False) -> Path:
    """agent_runner/watch.py at `rel` under `root`, with a .git beside agent_runner/ when `git`."""
    f = root / rel / 'agent_runner' / 'watch.py'
    f.parent.mkdir(parents=True)
    f.write_text('', encoding='utf-8')
    if git:
        (root / rel / '.git').mkdir()
    return f


def test_by_file() -> None:
    real = sys.prefix
    sys.prefix = '/usr'  # the wrapper: system python3, whatever site-packages it put on sys.path
    try:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uv = make(root, '.local/share/uv/tools/agent-runner/lib/python3.13/site-packages')
            moved = make(root, 'tools/agent-runner/lib/python3.13/site-packages')
            pipx = make(root, '.local/share/pipx/venvs/agent-runner/lib/python3.13/site-packages')
            clone = make(root, 'repos/uv/agent-runner', git=True)
            eq(W.upgrade_argv(uv), UV, 'uv tool install under a wrapper')
            eq(W.upgrade_argv(moved), UV, 'uv tool install under UV_TOOL_DIR, no uv in its path')
            eq(W.upgrade_argv(pipx), ['pipx', 'upgrade', 'agent-runner'], 'pipx install under a wrapper')
            eq(W.upgrade_argv(clone), ['git', '-C', str((root / 'repos/uv/agent-runner').resolve()), 'pull', '-q',
                                       '--ff-only'], 'a clone pulls in its own root, even under a folder named uv')
    finally:
        sys.prefix = real
    here = Path(W.__file__).resolve().parents[1]
    if (here / '.git').exists():
        eq(W.upgrade_argv()[:3], ['git', '-C', str(here)], 'this checkout pulls in itself')
    check(W.upgrade_argv()[0] != 'git' or 'site-packages' not in W.upgrade_argv()[2], 'never a pull in site-packages')


def test_breaking() -> None:
    """C28: 0.60.0 dropped tmux, so a run below it never restarts (or auto-upgrades) onto 0.60+."""
    eq(W.breaking('0.59.3', '0.60.0'), True, '0.59 -> 0.60 refused: its tmux sessions cannot be adopted')
    eq(W.breaking('0.41.0', '0.62.1'), True, 'from further back across 0.60 too')
    eq(W.breaking('0.60.0', '0.61.0'), False, '0.60 -> 0.61 restarts by itself')
    eq(W.breaking('0.58.0', '0.59.1'), False, '0.58 -> 0.59 restarts by itself')
    eq(W.breaking('0.61.0', '1.0.0'), True, 'a major version still breaks')
    eq(W.auto_upgrade_due('0.60.0', '0.59.0', '0.59.0', False, ''), False, 'no auto upgrade from 0.59 onto 0.60')
    eq(W.auto_upgrade_due('0.61.0', '0.60.0', '0.60.0', False, ''), True, 'auto upgrade from 0.60 onto 0.61')


def test_claude_login() -> None:
    """F126: an ending, ended or missing Claude login, from a fake credentials file."""
    from agent_runner import status as R, ui_model as U, watch_usage as WU
    now, day = 1_800_000_000.0, 86400
    off = ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_BASE_URL', 'CLAUDE_CODE_OAUTH_TOKEN',
           'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX', 'CLAUDE_CODE_USE_FOUNDRY')
    with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': d}), \
            mock.patch.object(sys, 'platform', 'linux'), \
            mock.patch('agent_runner.state.C', mock.Mock(run={'agent': 'claude'}, pr=None)):
        for k in off:
            os.environ.pop(k, None)
        f = Path(d) / '.credentials.json'

        def given(left: float | None, **kw) -> str:
            o = {'accessToken': 'a', 'refreshToken': 'r', 'expiresAt': (now - day) * 1000, **kw}
            if left is not None:
                o['refreshTokenExpiresAt'] = int((now + left) * 1000)
            f.write_text(json.dumps({'claudeAiOauth': o}), encoding='utf-8')
            return W.claude_login(now)

        none = 'No Claude login: log in'
        eq(W.claude_login(now), none, 'no file')
        eq(given(7 * day), '', 'far away, the access token past: nothing')
        eq(given(3 * day), '', '3 days: not under 3 days')
        eq(given(3 * day - 1), 'Claude login expires in 2 days: log in again', 'under 3 days')
        eq(given(1.5 * day), 'Claude login expires in 1 day: log in again', 'one day')
        eq(given(5 * 3600), 'Claude login expires in 5 hours: log in again', 'hours')
        eq(given(60), 'Claude login expires in under 1 hour: log in again', 'minutes')
        eq(given(0), 'Claude login has expired: log in again', 'now')
        eq(given(-day), 'Claude login has expired: log in again', 'past')
        eq(given(None), '', 'no refreshTokenExpiresAt: cannot tell')
        eq(given(7 * day, refreshToken=''), none, 'no token')
        for bad in ('{}', 'null', 'no json', '{"claudeAiOauth": null}'):
            f.write_text(bad, encoding='utf-8')
            eq(W.claude_login(now), none, f'missing: {bad}')
        with mock.patch.object(sys, 'platform', 'darwin'):
            f.unlink()
            eq(W.claude_login(now), '', 'macOS: in the Keychain')

        given(-day)
        for k in ('ANTHROPIC_API_KEY', 'CLAUDE_CODE_OAUTH_TOKEN'):
            with mock.patch.dict(os.environ, {k: 'x'}):
                eq(W.claude_login(now), '', f'{k}: no login to renew')
        eq(W.claude_login(now, agent='other'), '', 'another agent')
        (Path(d) / 'settings.json').write_text('{"apiKeyHelper": "key"}', encoding='utf-8')
        eq(W.claude_login(now), '', 'an apiKeyHelper')
        (Path(d) / 'settings.json').unlink()

        with mock.patch.object(W.time, 'time', lambda: now), \
                mock.patch('agent_runner.state.C', mock.Mock(run={'agent': 'claude'}, root=Path(d), notes=lambda n='': Path(d) / n)):  # watch_usage reads state.C
            line = W.claude_login_line()
            eq(line, 'Claude login has expired: log in again (claude auth login)', 'the line names the command')
            with mock.patch.object(U, 'no_settings', lambda **kw: ''), \
                    mock.patch.object(U, 'unpushed_line', lambda: ''):
                check(line in U.status_rows(False, {}, ''), 'the TUI status pane has it')
                given(7 * day)
                check(not any('login' in x for x in U.status_rows(False, {}, '')), 'far away: no line')
            eq(W.claude_login_line(), '', 'far away: nothing for status')
        with mock.patch.object(R, 'no_gate_line', lambda: ''), mock.patch.object(R.pitch, 'waiting_line', lambda: ''), \
                mock.patch('agent_runner.control_held.lines', lambda: []):
            eq(R.status_text(False, {}, [], {}, 0.0, login=line), f'no run is up\n{line}', 'status has it')


def test_upgrade_at_start() -> None:
    """F594: the run upgrades and restarts before its first tick when a newer release is due, and starts
    at once when the check fails (offline) or the release is not due."""
    from agent_runner import __version__
    newer = '.'.join(map(str, WU.vtuple(__version__)[:-1] + (WU.vtuple(__version__)[-1] + 1,)))
    did = []

    def up():
        did.append('upgrade')
        WU.UPGRADED[0] = True
        return True
    with mock.patch.object(WU, 'upgrade', up), mock.patch.object(WU, 'restart_run', lambda: did.append('restart')), \
            mock.patch.object(WU, 'installed_version', lambda: __version__), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(WU.plat, 'WINDOWS', False), mock.patch.object(WU, 'AUTO_TRIED', ['']), \
            mock.patch.object(WU, 'UPGRADED', [False]):
        with mock.patch.object(WU, 'latest_release', lambda: None):
            eq(WU.upgrade_at_start(True), False, 'offline: start at once')
        with mock.patch.object(WU, 'latest_release', lambda: __version__):
            eq(WU.upgrade_at_start(True), False, 'the latest already: start at once')
        with mock.patch.object(WU, 'latest_release', lambda: newer):
            eq(WU.upgrade_at_start(False), False, 'auto_upgrade off: start at once')
            eq(did, [], 'nothing upgraded yet')
            eq(WU.upgrade_at_start(True), True, 'a newer release: upgraded first')
            eq(did, ['upgrade', 'restart'], 'upgrade, then restart, before the first tick')
    with mock.patch('urllib.request.urlopen', side_effect=OSError('offline')):
        eq(WU.latest_release(), None, 'the check fails: no version')


def test_windows_exe_upgrade() -> None:
    """B960: on Windows the running exe is renamed before the upgrade, restored when it fails, and a
    stale .old is deleted on the next start."""
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / 'agent-runner.exe'
        old = Path(d) / 'agent-runner.exe.old'
        exe.write_text('v1')
        seen = []

        def run(argv, **kw):
            seen.append((exe.exists(), old.exists()))
            return subprocess.CompletedProcess(argv, run.code, '', 'os error 32')
        run.code = 1
        with mock.patch.object(WU, '_on_windows', lambda: True), mock.patch.object(WU.shutil, 'which', lambda n: str(exe)), \
                mock.patch.object(WU, 'upgrade_argv', lambda: ['uv', 'tool', 'upgrade', 'agent-runner']), \
                mock.patch.object(WU, 'uv_tool_dir', lambda: None), \
                mock.patch.object(WU.sp, 'run', run), mock.patch.object(WU, 'log', lambda *a: None):
            eq(WU.upgrade(), False, 'the upgrade fails')
            eq(seen, [(False, True)], 'renamed to .old before the upgrade ran')
            check(exe.read_text() == 'v1' and not old.exists(), 'restored on failure')
            old.write_text('stale')
            WU.clear_old_exe()
            check(not old.exists() and exe.exists(), 'a stale .old is deleted on start')


def test_windows_tool_dir_upgrade() -> None:
    """B982: on Windows the uv tool folder is renamed aside, uv installs fresh, the folder comes back when
    that fails, the locked file is logged, and a stale .old folder is cleared on the next start."""
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        tool = Path(d) / 'agent-runner'
        old = Path(d) / 'agent-runner.old'
        tool.mkdir()
        (tool / 'python.exe').write_text('v1')
        (tool / 'uv-receipt.toml').write_text('requirements = [{ name = "agent-runner", git = "https://x/a.git" }]\n')
        seen, logs = [], []

        def run(argv, **kw):
            seen.append((argv, tool.exists(), old.exists()))
            if run.code == 0:
                tool.mkdir()
            else:
                tool.mkdir()
                (tool / 'half').write_text('')
            return subprocess.CompletedProcess(argv, run.code, '', "error: failed to remove `C:\\t\\python.exe`: os error 32")
        with mock.patch.object(WU, '_on_windows', lambda: True), mock.patch.object(WU, 'uv_tool_dir', lambda: tool), \
                mock.patch.object(WU, 'running_exe', lambda: None), \
                mock.patch.object(WU, 'upgrade_argv', lambda: ['uv', 'tool', 'upgrade', 'agent-runner']), \
                mock.patch.object(WU.sp, 'run', run), mock.patch.object(WU, 'log', logs.append):
            run.code = 1
            eq(WU.upgrade(), False, 'the install fails')
            eq(seen[0], (['uv', 'tool', 'install', '--force', 'agent-runner @ git+https://x/a.git'], False, True),
               'moved aside before a fresh install from the receipt')
            check((tool / 'python.exe').read_text() == 'v1' and not (tool / 'half').exists() and not old.exists(),
                  'restored on failure')
            check(any('C:\\t\\python.exe' in m for m in logs), 'the locked file is logged')
            with mock.patch.object(WU.sp, 'run', side_effect=subprocess.TimeoutExpired('uv', 300)):
                eq(WU.upgrade(), False, 'the install times out')
            check((tool / 'python.exe').read_text() == 'v1' and not old.exists(), 'restored after a timeout')
            (Path(d) / 'agent-runner.old').mkdir()
            run.code = 0
            WU.upgrade()
            check(old.is_dir() and tool.is_dir(), 'on success the old folder stays aside')
            WU.clear_old_tool_dir()
            check(not old.exists() and tool.exists(), 'a stale .old folder is cleared on start')




def test_update_notice_once() -> None:
    """F635: a newer LATEST sets the status line and pushes once per version, across restarts too."""
    from agent_runner import web_push
    with tempfile.TemporaryDirectory() as d:
        sent = []
        said = [""]
        resp = mock.Mock()
        resp.read.return_value = b"__version__ = '999.0.0'\n"
        with mock.patch('urllib.request.urlopen', lambda *a, **k: resp), \
                mock.patch.object(WU, 'C', mock.Mock(notes=lambda name='': Path(d) / name)), \
                mock.patch.object(WU, 'banner', lambda *a, **k: None), \
                mock.patch.object(web_push, 'notify', lambda line, paths: sent.append(line)), \
                mock.patch.object(W, 'stopping', lambda: False), mock.patch.object(W, 'LATEST_SAID', said), \
                mock.patch.object(WU, 'LATEST_SAID', said):
            WU.update_notice()
            check('agent-runner 999.0.0 is out' in W.state_line(), 'the status line says it')
            WU.update_notice()
            WU.LATEST_SAID[0] = ''  # a restarted run
            WU.update_notice()
            eq(len(sent), 1, 'one push per version')


def test_windows_restart_hands_over() -> None:
    """F638: on Windows a due upgrade runs, and the restart starts a new run process that waits for run.lock, then
    this one ends; the run page is handed to the page-only process (it stays up) and the control server ends."""
    import os
    from agent_runner import __version__
    newer = '.'.join(map(str, WU.vtuple(__version__)[:-1] + (WU.vtuple(__version__)[-1] + 1,)))
    eq(WU.auto_upgrade_due(newer, __version__, __version__, False, ''), True, 'Windows: a due upgrade runs')
    did = []
    with mock.patch.object(WU.plat, 'WINDOWS', True), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(WU, 'restart_run', lambda: did.append('restart')), mock.patch.object(WU, 'RESTART', [True]), \
            mock.patch.object(WU, 'state_line', lambda: ''):
        WU.restart_if_upgraded()
    eq(did, ['restart'], 'Windows: a restart asked of the run happens')
    started, ended, pages, left = [], [], [], []
    from agent_runner import control, teardown
    # call it straight, with a mocked Popen and exit
    with mock.patch.object(WU.plat, 'WINDOWS', True), mock.patch.object(WU, 'log', lambda *a: None), \
            mock.patch.object(control, 'control_server_live', lambda: 4321), \
            mock.patch.object(WU.plat, 'terminate', ended.append), \
            mock.patch.object(teardown, 'close_page', lambda keep, *a: pages.append(keep)), \
            mock.patch.object(WU.plat, 'alive', lambda p: p == os.getpid()), mock.patch.dict(os.environ, {}):
        WU.hand_over_run(lambda argv, env: started.append((argv, env)), left.append)
        eq(len(started), 1, 'a new run process is started')
        eq(started[0][0], list(sys.orig_argv), 'with the same argv')
        eq(started[0][1].get(WU.HANDOVER_ENV), str(os.getpid()), 'it knows which run hands over')
        eq(ended, [4321], 'the control server ends, so the new run starts it on the new code')
        eq(pages, [True], 'the run page stays up, served by the page-only process')
        eq(left, [0], 'then this run ends, letting go of run.lock')
        with mock.patch.dict(os.environ, {WU.HANDOVER_ENV: str(os.getpid())}):
            eq(WU.handing_over(), True, 'the new process waits for run.lock while the old one is up')
            calls = []
            with mock.patch.object(teardown.plat, 'lock', lambda f: calls.append(1) or (object() if len(calls) > 2 else None)), \
                    mock.patch.object(teardown.time, 'sleep', lambda s: None), \
                    mock.patch.object(teardown.S, 'C', mock.Mock(notes=lambda n: Path(n))), \
                    mock.patch.object(teardown, 'stopping', lambda: False), \
                    mock.patch.object(teardown, 'last_event_stopped', lambda: False):
                check(teardown.wait_last_run(5) is not None, 'and takes it once the old one lets go')
        with mock.patch.dict(os.environ, {WU.HANDOVER_ENV: '999999999'}):
            eq(WU.handing_over(), False, 'no wait once the old run is gone')

        def fail(argv, env):
            raise OSError('no')
        left.clear()
        WU.hand_over_run(fail, left.append)
        eq(left, [], 'a new run that cannot start: this one goes on')


def test_stalled_busy_tool():
    """B1096: a tool that keeps burning CPU for 70 min (mocked clock) is not stalled; an idle one is."""
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (0, 0))
        # B1145: 'slow' burns 0.18 s a look, under the 0.5 s step: T134/B1145's live busy tool (1 s a min, 10 s looks)
        for name, burn, want in (('busy', 1.0, False), ('slow', 0.003, False), ('idle', 0.0, True)):
            clock, cpu = [0.0], [0.0]
            sid = 'sid-' + name
            with mock.patch.object(W, 'transcript', lambda s: str(t)), \
                    mock.patch.object(W, 'transcript_drift', lambda s: False), \
                    mock.patch.object(W.plat, 'children', lambda p: [99]), \
                    mock.patch.object(W, 'tree_cpu', lambda p: cpu[0], create=True), \
                    mock.patch.object(W, 'tree_out', lambda p: None), \
                    mock.patch.object(W.time, 'time', lambda: clock[0]):
                why = None
                for m in range(0, 71):
                    clock[0] = m * 60.0
                    cpu[0] += burn * 60
                    why = W.stalled(1, sid, 1200)
                    if why:
                        break
            eq(bool(why), want, f'a {name} tool past 70 min: stalled={want} ({why})')


def test_stalled_output_growth():
    """T100: a tool with no CPU but growing output (a remote build it waits on) is not stalled; one with neither is."""
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (0, 0))
        for name, grow, want in (('writing', 100, False), ('silent', 0, True)):
            clock, out = [0.0], [0]
            sid = 'sid-out-' + name
            with mock.patch.object(W, 'transcript', lambda s: str(t)), \
                    mock.patch.object(W, 'transcript_drift', lambda s: False), \
                    mock.patch.object(W.plat, 'children', lambda p: [99]), \
                    mock.patch.object(W, 'tree_cpu', lambda p: 5.0), \
                    mock.patch.object(W, 'tree_out', lambda p: out[0]), \
                    mock.patch.object(W.time, 'time', lambda: clock[0]):
                why = None
                for m in range(0, 71):
                    clock[0] = m * 60.0
                    out[0] += grow
                    why = W.stalled(1, sid, 1200)
                    if why:
                        break
            eq(bool(why), want, f'a {name} tool past 70 min: stalled={want} ({why})')
    eq(isinstance(W.tree_out(os.getpid()), (int, type(None))), True, 'tree_out reads this process')


def test_tree_out_skips_the_agent() -> None:
    """T116: in a live session the agent CLI writes a few KB every 10 s while a hung tool runs, and counting it
    kept a silent tool 'working' for ever. Real processes: this one's own writes do not count, a child's do."""
    import subprocess
    import time
    if not os.path.exists('/proc/self/io'):
        print('  (no /proc/<pid>/io here: tree_out reads None, the CPU check alone decides)')
        return
    quiet = subprocess.Popen(['sleep', '30'])
    try:
        before = W.tree_out(os.getpid())
        with tempfile.TemporaryFile() as f:
            f.write(b'x' * 200_000)
        eq(W.tree_out(os.getpid()), before, "the watched process's own writes leave tree_out as it was")
        cpu, end = W.tree_cpu(os.getpid()), time.process_time() + 0.6
        while time.process_time() < end:
            pass
        eq(W.tree_cpu(os.getpid()), cpu, "the watched process's own CPU leaves tree_cpu as it was")
    finally:
        quiet.kill()
        quiet.wait()
    loud = subprocess.Popen([sys.executable, '-c', "import os,time\nfor _ in range(60): os.write(1, b'x' * 1000); time.sleep(0.05)"],
                            stdout=subprocess.DEVNULL)
    try:
        start, grew = W.tree_out(os.getpid()) or 0, False
        for _ in range(50):
            if (W.tree_out(os.getpid()) or 0) > start:
                grew = True
                break
            time.sleep(0.05)
        eq(grew, True, "a child's writes grow tree_out")
    finally:
        loud.kill()
        loud.wait()


def _session(tool: str):
    """A stand-in session: a real process whose one child is the tool it runs. (session, tool pid)"""
    import subprocess
    import time
    code = f'import subprocess, time; subprocess.Popen({tool!r}, shell=True); time.sleep(600)'
    s = subprocess.Popen([sys.executable, '-c', code])
    end = time.monotonic() + 20
    while not (kids := W.plat.children(s.pid)) and time.monotonic() < end:
        time.sleep(0.05)
    return s, kids[0] if kids else None


def _end(s, tool) -> None:
    import signal
    for p in (tool, s.pid):
        try:
            os.kill(p, getattr(signal, 'SIGKILL', signal.SIGTERM))  # B1147: Windows has no SIGKILL
        except (OSError, TypeError):
            pass
    s.wait()


def test_stall_default_ends_and_blocks():
    """T132: the real default limit ([run] stall, 1200 s) end to end, on a simulated clock: a session with a hung
    tool (real processes, real /proc readings) is said stalled at 21 min, and at 61 min (21 + 2 * 20) the run
    loop's watch_stall ends the session for real (SIGTERM) and stall_act blocks its task in a real plan.
    A session whose tool keeps working is never ended, 70 min on."""
    import subprocess
    import time
    import types
    from agent_runner import config as CF, loop, stall_act as SA, state as ST
    limit = CF.DEFAULTS['run']['stall']
    eq(limit, 1200, 'the default stall limit is 20 min')
    T0 = 1_000_000.0
    terminate = W.plat.terminate  # the real one, under the stand-in that notes when it ran
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (T0, T0))
        repo = Path(d) / 'proj'
        repo.mkdir()
        for a in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@t'], ['config', 'user.name', 't']):
            subprocess.run(['git', *a], cwd=repo, check=True)
        (repo / 'TODO.md').write_text('# Plan\n\n- [ ] **T9** a task whose tool hangs\n', encoding='utf-8')
        subprocess.run(['git', 'add', '-A'], cwd=repo, check=True)
        subprocess.run(['git', 'commit', '-qm', 'plan'], cwd=repo, check=True)
        for name, tool, step in (('hung', 'sleep 600', 60), ('busy', 'exec ' + sys.executable + ' -c "while 1: pass"', 300)):
            said, ended = [], []
            clock = [T0]
            s, kid = _session(tool)
            try:
                check(kid is not None, f'{name}: the stand-in session runs its tool')
                sid = 'sid-t132-' + name
                run = types.SimpleNamespace(procs={1: (s.pid, sid, 0)}, running={1: ('T9', '', set(), set())},
                                            stall_said=set(), stall=limit, branch='main')
                with mock.patch.object(W, 'transcript', lambda x: str(t)), \
                        mock.patch.object(W, 'transcript_drift', lambda x: False), \
                        mock.patch.object(W.time, 'time', lambda: clock[0]), \
                        mock.patch.object(loop, 'finished_mark', lambda n: None), \
                        mock.patch.object(loop, 'MUX', types.SimpleNamespace(where=lambda n: f'slot {n}')), \
                        mock.patch.object(loop, 'log', lambda m, *a, **k: said.append(m)), \
                        mock.patch.object(SA, 'log', lambda m, *a, **k: said.append(m)), \
                        mock.patch.object(SA.plat, 'terminate', lambda p: (ended.append(clock[0]), terminate(p))):
                    cpu = W.tree_cpu(s.pid)
                    first = None
                    for m in range(0, 71 * 60 + 1, step):
                        clock[0] = T0 + m
                        if name == 'busy':  # real time for the tool to burn a little CPU between looks
                            end = time.monotonic() + 15
                            while (W.tree_cpu(s.pid) or 0) < (cpu or 0) + 0.6 and time.monotonic() < end:
                                time.sleep(0.05)
                            cpu = W.tree_cpu(s.pid)
                        loop.Run.watch_stall(run, 1)
                        if first is None and sid in run.stall_said:
                            first = m
                        if ended:
                            break
                if name == 'busy':
                    eq((ended, first), ([], None), 'a tool that keeps working is never said stalled nor ended, 70 min on')
                    continue
                eq(first, 21 * 60, 'the hung tool is said stalled at 21 min (past the 20 min limit)')
                eq([e - T0 for e in ended], [61 * 60.0], 'its session is ended at 61 min: stalled 2 more limits')
                check(any('T9 stalled for 40 min' in x and 'ending its session' in x for x in said),
                      'the end is logged', said)
                try:
                    s.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
                # B1147: Windows ends it by TerminateProcess, exit code 1, with no signal to read
                eq(s.returncode, 1 if os.name == 'nt' else -15, 'the session process really ended, by SIGTERM')
                with mock.patch.object(SA, 'ROOT', repo), mock.patch.object(ST, 'ROOT', repo), \
                        mock.patch.object(SA, 'C', types.SimpleNamespace(plan_external=False)), \
                        mock.patch.object(ST, 'C', types.SimpleNamespace(plan_external=False)), \
                        mock.patch.object(SA, 'plan_rel', lambda n: n), \
                        mock.patch.object(SA, 'log', lambda m, *a, **k: said.append(m)):
                    SA.block_pending(run)
                    check('T9' in run.stall_block, 'not blocked while its slot still holds it')
                    run.running.pop(1)
                    SA.block_pending(run)
                plan = (repo / 'TODO.md').read_text(encoding='utf-8')
                check('- [~] **T9**' in plan and SA.WHY in plan, 'T9 is blocked in the plan with its why', plan)
                last = subprocess.run(['git', 'log', '-1', '--format=%s'], cwd=repo, capture_output=True, text=True).stdout
                eq(last.strip(), 'Plan: block T9, its session stalled', 'the block is committed')
                check(any('T9 blocked' in x for x in said), 'the block is logged', said)
            finally:
                _end(s, kid)


def test_stall_skips_mcp_servers():
    """B1145: a live claude session's MCP servers (godot-mcp, npm exec @playwright/mcp) are its children for
    its whole life and write a few bytes now and then; counted as a tool working, they kept a hung tool from ever
    being said stalled (T134's real 72 min run). Real processes, simulated clock: a stand-in session holding a
    long-lived MCP server that keeps writing plus a hung tool is said stalled past the limit; with only the MCP
    server it is at its prompt; the server's writes and CPU are left out of tree_out and tree_cpu."""
    import subprocess
    import time
    server = "import os, time\nwhile 1: os.write(1, b'{}\\n'); time.sleep(0.05)"
    code = (f'import subprocess, sys, time; subprocess.Popen([sys.executable, "-c", {server!r}, "stand-in-mcp"], '
            'stdout=subprocess.DEVNULL); time.sleep(0.5); '
            'subprocess.Popen(sys.argv[1], shell=True) if sys.argv[1] else None; time.sleep(600)')
    T0 = 1_000_000.0
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / 's.jsonl'
        t.write_text('{}\n', encoding='utf-8')
        os.utime(t, (T0, T0))
        for name, tool, want in (('hung', 'sleep 600', 'its tool used no CPU'), ('prompt', '', 'at a prompt')):
            s = subprocess.Popen([sys.executable, '-c', code, tool])
            try:
                end, want_kids = time.monotonic() + 20, 2 if tool else 1
                while len(W.plat.children(s.pid)) < want_kids and time.monotonic() < end:
                    time.sleep(0.05)
                kids = W.plat.children(s.pid)
                eq(len(kids), want_kids, f'{name}: the stand-in session runs its MCP server' + (' and its tool' if tool else ''))
                clock, sid, first = [T0], 'sid-b1145-' + name, None
                with mock.patch.object(W, 'transcript', lambda x: str(t)), \
                        mock.patch.object(W, 'transcript_drift', lambda x: False), \
                        mock.patch.object(W.time, 'time', lambda: clock[0]):
                    for m in range(0, 30 * 60 + 1, 60):
                        clock[0] = T0 + m
                        time.sleep(0.12)  # real time for the MCP server to write between looks
                        if (why := W.stalled(s.pid, sid, 1200)) and first is None:
                            first = m
                            check(want in why, f'{name}: says why', why)
                eq(first, 21 * 60, f'{name}: said stalled at 21 min (past the 20 min limit), MCP server writing')
                eq(sum(W.mcp_server(k) for k in kids), 1, f'{name}: one child is taken for an MCP server')
                out, cpu = W.tree_out(s.pid), W.tree_cpu(s.pid)
                time.sleep(0.3)
                eq(W.tree_out(s.pid), out, "the MCP server's writes leave tree_out as it was")
                eq(W.tree_cpu(s.pid), cpu, "the MCP server's CPU leaves tree_cpu as it was")
            finally:
                for k in W.plat.children(s.pid):
                    try:
                        os.kill(k, 9)
                    except OSError:
                        pass
                s.kill()
                s.wait()


def test_latest_is_this_repo() -> None:
    """The update check reads the same repo the project's Homepage names (the fork), never a hard-coded other one."""
    import tomllib
    home = tomllib.loads((Path(__file__).resolve().parents[1] / 'pyproject.toml').read_text())['project']['urls']['Homepage']
    slug = home.removeprefix('https://github.com/')
    eq(WU.LATEST, f'https://raw.githubusercontent.com/{slug}/main/agent_runner/__init__.py', 'LATEST follows the Homepage repo')


if __name__ == '__main__':
    sys.exit(report([test_stalled_busy_tool, test_stalled_output_growth, test_tree_out_skips_the_agent, test_stall_default_ends_and_blocks, test_by_file, test_breaking, test_claude_login, test_upgrade_at_start, test_windows_restart_hands_over,
                     test_windows_exe_upgrade, test_windows_tool_dir_upgrade, test_update_notice_once, test_stall_skips_mcp_servers, test_latest_is_this_repo]))
