"""B1145: T134's live.py with a stall limit of your choosing, against live claude sessions (with their MCP servers).
Starts two `claude -p` sessions (a hung tool, a busy tool), then drives the run loop's real Run.watch_stall every
10 s (the run's tick) on the real clock, with the limit given. Logs to the file given; ends after `secs`.
python3 live.py <workdir> <secs> <log file> <limit secs> <agent-runner checkout>"""
import json, os, re, subprocess, sys, time, types, uuid
from pathlib import Path
from unittest import mock
sys.path.insert(0, sys.argv[5])
from agent_runner import config as CF, loop, stall_act as SA, state as ST, watch as W

work, secs, out = Path(sys.argv[1]), int(sys.argv[2]), open(sys.argv[3], 'a', buffering=1)
limit = int(sys.argv[4])
TOOLS = {'hung': 'timeout 4500 tail -f /dev/null',  # a bare `sleep` is refused by Claude Code's Bash tool
         'busy': 'timeout 4500 python3 -c "import time\nwhile 1: sum(range(2000000)); time.sleep(1)"'}


def say(m):
    out.write(f'{time.strftime("%H:%M:%S")} +{(time.time() - T0) / 60:5.1f}m {m}\n')


env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE')}
env.update(BASH_DEFAULT_TIMEOUT_MS='5000000', BASH_MAX_TIMEOUT_MS='5000000')
sess, paths = {}, {}
T0 = time.time()
for n, (name, tool) in enumerate(TOOLS.items(), 1):
    cwd = work / name
    cwd.mkdir(parents=True, exist_ok=True)
    sid = str(uuid.uuid4())
    prompt = (f'Run exactly this one shell command in the foreground (not in the background), with the Bash tool '
              f'timeout set to 5000000 ms, and wait for it to finish: {tool}\nThen reply "done".')
    p = subprocess.Popen(['claude', '-p', prompt, '--session-id', sid, '--model', 'haiku',
                          '--allowedTools', 'Bash', '--settings', json.dumps({'disableAllHooks': True})],
                         cwd=cwd, env=env, stdout=open(work / f'{name}.out', 'w'), stderr=subprocess.STDOUT,
                         start_new_session=True)
    sess[n] = (name, p, sid)
    paths[sid] = str(Path.home() / '.claude/projects' / re.sub(r'[^A-Za-z0-9]', '-', str(cwd)) / f'{sid}.jsonl')
    say(f'slot {n} {name}: claude pid {p.pid} sid {sid}')

said = []
run = types.SimpleNamespace(procs={n: (p.pid, sid, 0) for n, (_, p, sid) in sess.items()},
                            running={n: (f'T9{n}', '', set(), set()) for n in sess}, stall_said=set(), stall=limit,
                            branch='main')
terminate = W.plat.terminate
logged = lambda m, *a, **k: (said.append(m), say('LOG ' + m))
with mock.patch.object(W, 'transcript', lambda s: paths.get(s)), \
        mock.patch.object(W, 'transcript_drift', lambda s: False), \
        mock.patch.object(loop, 'finished_mark', lambda n: None), \
        mock.patch.object(loop, 'MUX', types.SimpleNamespace(where=lambda n: f'slot {n}')), \
        mock.patch.object(loop, 'log', logged), mock.patch.object(SA, 'log', logged), \
        mock.patch.object(SA.plat, 'terminate', lambda pid: (say(f'TERMINATE {pid}'), terminate(pid))):
    look = 0
    while time.time() - T0 < secs:
        for n, (name, p, sid) in sess.items():
            if n in run.procs and p.poll() is not None:
                say(f'slot {n} {name}: claude exited {p.returncode}')
                run.procs.pop(n)
            if n in run.procs:
                loop.Run.watch_stall(run, n)
        if look % 6 == 0:  # every minute: what the readings are
            for n, (name, p, sid) in sess.items():
                if n in run.procs:
                    t = paths[sid]
                    q = time.time() - os.path.getmtime(t) if os.path.exists(t) else None
                    say(f'slot {n} {name}: kids={W.plat.children(p.pid)} tools={W.tool_kids(p.pid)} cpu={W.tree_cpu(p.pid)} '
                        f'out={W.tree_out(p.pid)} quiet={q and int(q)} said={sid in run.stall_said} '
                        f'since={getattr(run, "stall_since", {}).get(sid)}')
        look += 1
        time.sleep(10)
for n, (name, p, sid) in sess.items():
    say(f'slot {n} {name}: at the end alive={p.poll() is None} returncode={p.returncode} '
        f'stall_block={getattr(run, "stall_block", set())}')
    if p.poll() is None:
        os.killpg(p.pid, 15)
        say(f'slot {n} {name}: ended by the script (end of the check)')
say('END')
