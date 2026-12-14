# T134: the default stall limit in real wall time, against live claude sessions

## What was done

- `live.py` (in this folder) starts two live `claude -p` sessions (haiku, hooks off). One runs a hung tool (`timeout 4500 tail -f /dev/null`), the other a busy one (a CPU loop with a 1 s sleep in it). It then calls the run loop's real `Run.watch_stall` every 10 s on the real clock, with the default limit (1200 s). Its log is `live.log`.
- The full run lasted 72 min (12:37 to 13:49 on 2026-12-14).

## Result: the check fails

- The hung session was **never** said stalled and never ended. Its transcript was quiet for 70 min (`quiet=4252`), and `said=False` held on every look.
- Cause: the session's children are its MCP servers (godot-mcp, npm exec playwright-mcp). `stalled()` counts any child as a tool running. Their output grows by about 128 bytes a minute (`out` went from 45551 to 51663), so `tree_out` grows on every look and the session counts as working. The hung tool's CPU did not move (0.54 s to 0.58 s).
- The busy session was rightly never flagged.
- Filed B1145 to leave MCP server subtrees out of the stall check. I filed it at high priority by mistake: no person asked for high, so normal is right.
- The simulated T132 test passed because its stand-in session had no MCP servers.

## What failed on the way

- The first smoke run: Claude Code's Bash tool refused a bare `sleep 4500` in the foreground, so the hung tool is now `tail -f /dev/null` under `timeout`.

## Not verified

- The end-and-block step (stall_act) in real time. It never ran, because the stall was never flagged. T132 checked it on a simulated clock.
- Windows and macOS: this Linux machine cannot run them.
