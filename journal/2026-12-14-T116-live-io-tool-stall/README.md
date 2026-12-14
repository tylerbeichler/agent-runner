# T116: live check of the I/O-bound tool stall case

T100 made the stall check (`agent_runner/watch.py`, `stalled()`) count a tool whose output grows (`tree_out`, `/proc/<pid>/io` wchar) as working. T116 is the live check that T100 skipped: a real long I/O-bound tool in a live session.

## What was done

- Ran `mon.py` (in this folder) against this live session. It calls `watch.stalled()` every 10 s, as the run loop does. It was started detached with `setsid -f`, so it sits outside the session's process tree.
- Used a 120 s limit instead of the real 65 min.
- Replaced `watch.transcript` and `transcript_drift` with the session's real transcript path, because those need a loaded run config.
- Logs: `mon.log`, `mon-silent-before.log` (before the fix), `mon-after.log` (after the fix).
- Fixed the bug in `agent_runner/watch.py` `tree_out` and added `test_tree_out_skips_the_agent` in `tests/test_watch.py`.

## What failed on the way

- The first monitor start died at once. The transcript lookup needs the run config (`C` is None). The first 6-minute ping run therefore went unwatched. That ping also used `-q`, which prints nothing, so the run gave no output to check.
- `mon.log` was first watched with the shim's pid (3642118). The run loop watches the agent pid from `<notes>/slotN.live` (3642127, `claude` itself). I re-ran the monitor with the right pid.

## Findings

- Bug in T100: `tree_out` counted the watched pid itself. The agent CLI (`claude`) writes a few KB every 10 s while any tool runs (terminal redraws). Measured: 20718 bytes in 20 s for `claude`, and 7990 bytes for the shim, while the tool was silent.
- Effect: a hung silent tool (`tail -f /dev/null`, 3.5 min past a 2 min limit) was never flagged. `mon-silent-before.log` shows `why=None` throughout. `mon.log` showed the same with the shim pid.
- Fix: `tree_out` now leaves out `pid` itself and counts only its descendants (the tools).
- New test `test_tree_out_skips_the_agent` uses real processes. The test process's own 200 KB write leaves `tree_out` unchanged, while a child's writes grow it. Main's old `tree_out` grew by 200004 bytes on the same write.
- After the fix (`mon-after.log`):
  - The hung `tail -f /dev/null` was flagged at 128 s: "no transcript activity for 2 min, its tool used no CPU for 2 min".
  - `ping -i 2` (a line every 2 s, near no CPU) ran 4 min, past the 2 min limit, and was never flagged. Its output grew about 390 bytes per 10 s.
- CPU side: `claude`'s own CPU was also counted by `tree_cpu` (about 0.1 to 0.3 s per 10 s look, under the 0.5 s threshold). After the spec review, `tree_cpu` leaves out `pid` too, the same as `tree_out`, so heavier redraws cannot hide a hung tool. The test checks that the watched process's own CPU (0.6 s busy loop) leaves `tree_cpu` unchanged. The live monitor was not re-run after this change.
- `tests/test_watch.py` passes.

## Not verified

- The real 65-minute limit, and the end-and-block step in `stall_act` after it. The check used a 120 s limit with the real `stalled()` code. `stall_act` was not run, so this session was not ended.
- Windows and macOS: `/proc/<pid>/io` is missing there, and `tree_out` returns None, so CPU decides. Not checkable on this Linux machine.
