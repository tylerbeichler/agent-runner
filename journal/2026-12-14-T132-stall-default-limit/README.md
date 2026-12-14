# T132: check the real stall limit and the end-and-block step

## What was done

T132 is the check that T116 skipped: the real stall limit, and stall_act ending the session and blocking its task. T116 checked live with a 2 minute limit and did not run stall_act, because ending its own session would have killed the check.

The "65 min" in the task title: the default `[run]` stall is 1200 s (20 min). The run loop says a session stalled once it is quiet past 20 min, then stall_act (ACT_AFTER = 2 stall periods) ends it 40 min later. With one-minute looks that is 21 min and 61 min; the run's real tick spacing adds up to a tick more.

Waiting 61 real minutes in a session was not done. Instead, a simulated clock (time.time mocked) drives the run loop's real Run.watch_stall each simulated minute, against real processes. A stand-in session (a python process) has a child that is the tool. stalled(), tree_cpu and tree_out read the real /proc. The real plat.terminate sends SIGTERM to the stand-in session, never to this session.

New test `test_stall_default_ends_and_blocks` in tests/test_watch.py. Results:

- The hung tool (`sleep 600`) is said stalled at exactly 21 min. Its session is ended at exactly 61 min. The process really exits with SIGTERM (-15). The end is logged as "T9 stalled for 40 min ... ending its session".
- block_pending waits while the slot still holds the task, then blocks T9 in a real temp git repo's TODO.md with stall_act.WHY, and commits "Plan: block T9, its session stalled".
- A busy tool (a python busy loop child), looked at every 5 simulated minutes with real time between looks so it burns CPU, is never said stalled nor ended over 70 min.
- The whole suite passes in about 22 s.

No product code changed. The real code worked as meant.

## What failed on the way

- The first run of the test hit loop's MUX.where, which needs a loaded config (C is None). The test now stands in for MUX.
- Then a recursion: the test's terminate stand-in called W.plat.terminate, which is the patched one (same module object). Fixed by keeping the real function first.

## Not verified

- 61 minutes of real wall time. The clock is simulated; the process readings, the termination and the plan block are real.
- A live claude session as the stand-in. A python process stands in, so the Stop hook, tmux and the runner's real slot reaping are not in the loop. test_loop covers reaping with stubs.
- Windows and macOS. There, terminate is taskkill, and there is no /proc. This Linux machine did not test them.
