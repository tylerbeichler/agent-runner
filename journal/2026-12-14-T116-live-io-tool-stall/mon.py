"""T116: watch a live session with watch.stalled() every 10 s, like the run loop, and log what it says.
python3 mon.py <session pid> <session id> <limit s> <run for s> <log file>"""
import sys, time
sys.path.insert(0, '/home/novictus/runs/agent-runner/s2')
from agent_runner import watch

pid, sid, limit, secs, out = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
# the transcript lookup needs a loaded run config: point it at the session's real transcript instead
path = f'/home/novictus/.claude/projects/-home-novictus-runs-agent-runner-s2/{sid}.jsonl'
watch.transcript = lambda s: path
watch.transcript_drift = lambda s: False
end = time.time() + secs
with open(out, 'a') as f:
    while time.time() < end:
        why = watch.stalled(pid, sid, limit)
        f.write(f'{time.strftime("%H:%M:%S")} kids={len(watch.plat.children(pid))} cpu={watch.tree_cpu(pid)} '
                f'out={watch.tree_out(pid)} busy_ago={time.time() - watch._busy_at.get(sid, 0):.0f} why={why}\n')
        f.flush()
        time.sleep(10)
