# B1144 Merge health commits the block it files

## What was wrong

Merge health files an R task (a DECIDE under Needs you) when it finds something off. `merge_health.file_item`
(agent_runner/merge_health.py) did this in two steps:

1. It filed the R task through `plan add`, which commits.
2. It then called `plan.block()` directly to mark the item `[~] BLOCKED`.

`block()` writes plan/TODO.md but does not commit it. Only the plan CLI's
`say()` path commits, through `plan._commit` or `plansync.publish`. So the
BLOCKED marker was left as an uncommitted edit.

This happened in TylersPrinterQueue on 2026-12-14:

- R4 was filed at 05:27.
- The BLOCKED marker stayed uncommitted in the main checkout.
- A slot took R4, because HEAD still said `[ ]`.
- R4's merge was refused every 30 minutes for 6 hours with
  "uncommitted edits in the main checkout".

## Why B1033's check missed it

B1033 added a check, `test_loop_tick_commits` in tests/test_watcher.py. It
covered only the watcher's loop_tick, which files with `plan.add`. Merge
health is a separate filer with its own block step, and that step never went
through the code B1033 checked.

Merge health's existing test stubbed out both `add` and `block`, so nothing
touched git and the test could not catch the missing commit.

## Reproduced (before the fix)

A new check, `file_commits()` in tests/test_merge_health.py, makes a temp git
repo, chdirs into it, and runs the real `file_item` with real `add` and real
`block`.

On the unfixed code, `python3 tests/test_merge_health.py` printed:

    FAIL file (git): the main checkout is clean after the item is filed
    FAIL file (git): the item is [~] BLOCKED in HEAD
    2 FAILED

## Fix

After the real `plan.block`, `file_item` now calls a new `_commit_plan(msg)`.
It commits TODO.md and DONE.md the way `plan block` does: `plansync.publish`
when the plan is external, otherwise `plan._commit`.

A stub `block` passed in by a test is not committed. Only the real `block`
path is covered by the new check.

## After

The same suite now prints:

    ok file (git): the main checkout is clean after the item is filed
    ok file (git): the item is [~] BLOCKED in HEAD
    all checks passed

## Second attempt

The first attempt (wip/B1144) was parked only for a merge conflict (CHANGELOG/plan lines), not a code fault.
Its code commit applied cleanly on today's main. Re-checked here: with main's merge_health.py the suite printed
`FAIL file (git): the main checkout is clean after the item is filed` and `FAIL file (git): the item is [~]
BLOCKED in HEAD` (2 FAILED); with the fix, all checks passed.

## Not verified

- The plan_external path (`plansync.publish`) is not exercised by the new
  test. It is the same call the plan CLI and the watcher already use.
- The fix was not run against the live TylersPrinterQueue run.
