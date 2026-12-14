# T130: run B1139's skipped check (leftover branches dropped on origin)

- **Task:** run the check B1139 skipped: a real run's merge deleting leftover/<ID> branches on origin.
- **Found:** B1139 never landed. Its plan line is ticked "dropped: dropped from the run app" (commit b23c7ae94b). Its work commits (f90d73acd0 adding `drop_leftovers`/`prune_leftovers` to agent_runner/done.py and a hook in agent_runner/loop.py; dddab8c261) are on no branch and are not ancestors of main. grep on main finds no code that deletes leftover/<ID> branches on the remote (gitops.drop_remote exists, but nothing calls it for leftover branches).
- **So:** there is no merge that deletes leftover branches to observe; the check cannot be run. Re-doing B1139 is outside this task (a person dropped it), so nothing was changed in code.
- **Result:** not-possible.
- **Not verified:** the check itself (a real run's merge deleting leftover/<ID> on origin): the feature under check is not on main.
