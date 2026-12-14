# T129: live check of B1135's merge queue fix

## Task

Run the check B1135 skipped: a live run, with real agent fix and repair sessions, of B1135's merge queue fix.

B1135: the merge queue parks nearly every task because QueueRun builds stacks with a raw git merge, so CHANGELOG.md and plan/TODO.md conflicts go to a repair session that commits nothing.

## Outcome

Not possible. B1135's fix never reached main.

- B1135's session finished at 2026-12-13 23:47 (slot 2). Its own merge went through the broken queue and was parked as wip/B1135 at 23:48: "Automatic merge failed; fix conflicts and then commit the result ... the repair session committed nothing."
- On 2026-12-14 at 11:20 the person dropped B1135 from the run app, along with the other parked tasks (F709, F741, F658, B1005, B1139, and others). wip/B1135 was deleted at 11:20:58.
- agent_runner/merge_run.py on main has none of the fix: `grep joined\|renumber\|refix agent_runner/merge_run.py` finds nothing. [run] merge_queue is still not in config.py.

## What the live run log shows instead

From .runner/run.log, 2026-12-13 23:47 to 2026-12-14 00:20:

- The unfixed queue parked B1135, F709, F741, F658, B1005 and B1139 the same way: the gate failed on a merge conflict, and the repair session either committed nothing or rewrote the merge.
- V92, B1004 and B1044 landed.

So the B1135 problem is still live on main.

## Second attempt (2026-12-14, after 12:13)

The first attempt (wip/T129) was parked by the same unfixed queue: "Automatic merge failed" on its CHANGELOG/plan lines. Checked again from main: merge_run.py still has no join, renumber or refix (grep count 0), config.py has no merge_queue, and run.log 11:36 to 12:13 shows T130, T131 and T116 parked the same way. The finding stands; this attempt carries the journal over and lands it.

## Changes

- None to code.
- No follow-up filed. The person dropped B1135 on purpose, so refiling its fix is their call. This task ends not-possible so it shows under Needs you.

## Not verified

The live check itself. B1135's fix is not on main and its branch is deleted, so there is nothing to run it on.
