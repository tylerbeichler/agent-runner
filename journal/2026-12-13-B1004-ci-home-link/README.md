# B1004 CI red on main: Home's link line

CI run 45466277726 on main commit 3a442f44 (2026-11-24 19:04 UTC) failed
`one line: Home's link` in tests/test_home_service.py on ubuntu-latest. It got
"(ttyd is not installed, so a chat cannot show its session)" and wanted
"(no terminal tab: ttyd is not installed)". CI has no ttyd. This machine has
/usr/bin/ttyd, so the test passes here unless ttyd is hidden. `no_ttyd.py` in
this folder runs a suite with `shutil.which('ttyd')` returning None, as CI sees it.

Before, on the CI run's code: `git archive 3a442f44` into a scratch folder, then
`python3 no_ttyd.py tests/test_home_service.py` there. Exit 1, "FAIL one line:
Home's link", got the new wording, want the old one, "1 FAILED".

Cause: the test's expected wording was stale after the code's message changed.
B765 (commit c80f474bd0, "B765 CI: expected ttyd line, and the Windows failures")
landed after that CI run and already updated the test to use `U.find_ttyd()` and
the new wording.

After, on current main (this branch): the same command on
tests/test_home_service.py exits 0, "ok one line: Home's link", "all checks
passed".

So no code change in this task. The fix was already on main; this task adds only
the harness and this journal.

**Not verified**: a green ci.yml run on GitHub for main. Pushing is off for this
run, and no CI run on main has happened since 2026-11-24 (the last 5 runs all
predate B765's push). It runs once a person pushes. Other ubuntu-only failures
that might appear then were not seen, since the CI log named only this one.

Next: none.
