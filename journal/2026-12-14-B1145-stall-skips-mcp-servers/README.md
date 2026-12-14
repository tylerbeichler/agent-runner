# B1145: the stall check leaves the agent's MCP servers out

## The bug

T134's real 72 min run (journal/2026-12-14-T134-stall-real-wall-time) never said its hung session stalled. The cause:
`watch.stalled()` counted the session's MCP servers (godot-mcp, `npm exec @playwright/mcp`) as a running tool, and
their output (about 128 bytes a minute) made `tree_out` grow on every look. The T132 test passed because its
stand-in session had no MCP servers.

## Reproduced on main (before the fix)

New test `tests/test_watch.py::test_stall_skips_mcp_servers`: a stand-in session (real processes) with a
long-lived child named `stand-in-mcp` that writes a few bytes every 50 ms, and a hung tool (`sleep 600`), on a
simulated clock with the default 1200 s limit. Run against main's `watch.py`:

    ok   hung: the stand-in session runs its MCP server and its tool
    FAIL hung: said stalled at 21 min (past the 20 min limit), MCP server writing
           got None
           want 1260

So, as in T134, the hung tool was never said stalled.

## The fix

`watch.mcp_server(pid)`: a child of the agent whose command names `mcp` as a word and is not a shell.
`watch.tool_kids(pid)`: the agent's children without these. `stalled()` uses it for "busy", and `tree_cpu` and
`tree_out` skip MCP server subtrees at the top level. Claude Code runs its Bash tool through a shell, so a
tool command that only mentions mcp (`bash -c 'pytest test_mcp.py'`) still counts as a tool.
I picked the command name and left out "started with the session": a name check needs no start times and works
when the session restarts a server.

## After the fix

- `python3 tests/test_watch.py`: all checks passed. The new test says the hung session stalled at 21 min, says a
  session with only an MCP server is "at a prompt" at 21 min, and the server's writes and CPU leave `tree_out` and
  `tree_cpu` unchanged.
- Live re-run: `live.py` here (T134's script, with the limit and checkout as arguments) with a 120 s limit on
  two real `claude -p` sessions with their MCP servers. Its log is `live.log`. Result: see below.

## What failed on the way

- I first checked `mcp_server` before the stall loop in the test, so on main it failed on the missing function and
  not on the bug. I moved those checks after the loop so the before run shows the real failure.
- I waited for live.py with a `pgrep -f` pid lookup (against the rules). It returned at once and stopped nothing.
  I waited for the background command's own end instead.

## Not verified

- Windows and macOS: `plat.cmdline` reads the command there too, but this Linux machine cannot run them.
