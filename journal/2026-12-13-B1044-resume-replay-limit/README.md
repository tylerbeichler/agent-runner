# B1044: a resumed slot re-suspended on its own redrawn limit line

## Bug

star-wars-TTRPG, 2026-12-13: F61b (slot 2) and F64a (slot 3) were suspended at 15:17 on a real session limit
(resets 6pm). At 18:00:09 and again at 19:00:29 the reap resumed them, and 10 s later `suspend_capped` suspended
them again for `SUSPEND_FALLBACK` (1 h, the named reset being past), every hour.

Cause: `claude --resume` redraws the old conversation into the pane, so `slot<n>.log` after the new `=== … resume`
header holds the old "You've hit your session limit · resets 6pm" line, and the resume prompt that quotes it.
`fallback.pane_cap` matched any limit line there.

## Fix

`pane_cap` now counts the pane only when the limit menu's choice ("Stop and wait for limit to reset") is drawn,
and returns the limit line drawn before it. A redraw never draws the menu (it is an interactive dialog, not part of
the transcript); B906's live menu always does.

## Evidence

- Before: `tests/test_fallback.py::test_resume_replay_no_limit` failed on master's code (`got "You've hit your
  session limit · resets 6pm"`, want `''`).
- After: the whole file passes.
- Real logs: every `resume` section of star-wars-TTRPG's slot2.log and slot3.log (12 of them, 2026-12-10 to
  2026-12-13), cut at the section's end. Old code: 8 return a stale limit line (F4c, F55, F61b, F64a are the
  hourly re-suspend loop). New code: all return ''. F24's section (2026-12-10 13:41) does draw the live menu, mid
  section; F24 got past it and went on working, so '' at the end is right.

## Not verified

- A live slot sitting at the menu right after a resume was not reproduced on a real session (it needs a real usage
  limit); the test covers it with a log shaped like the real menu.
- A pane showing only Claude Code's "Usage limit reached · continuing automatically at …" banner (no menu) is no
  longer suspended: Claude Code waits and carries on there by itself, so the slot is not stalled.
