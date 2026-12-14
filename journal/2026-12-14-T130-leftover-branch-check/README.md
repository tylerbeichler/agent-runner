# T130: run B1139's skipped check (leftover branches dropped on origin)

- **Task:** run the check B1139 skipped: a real run's merge deleting leftover/<ID> branches on origin.
- **Found:** B1139 never landed. Its plan line is ticked "dropped: dropped from the run app" (commit b23c7ae94b). Its work commits (f90d73acd0, dddab8c261: `drop_leftovers`/`prune_leftovers` in agent_runner/done.py) are on no branch and not ancestors of main. On main nothing deletes leftover/<ID> branches on the remote (leftover/T116 is still here and on origin, as expected without B1139).
- **So:** there is no merge that deletes leftover branches to observe; the check cannot be run. Re-doing B1139 is outside this task (a person dropped it), so no code changed.
- **Earlier attempt:** wip/T130 found the same; it was parked only because its merge conflicted (CHANGELOG/plan lines). This attempt redoes it on a fresh branch from main.
- **Result:** not-possible.
- **Not verified:** the check itself (a real run's merge deleting leftover/<ID> on origin): the feature under check is not on main.
