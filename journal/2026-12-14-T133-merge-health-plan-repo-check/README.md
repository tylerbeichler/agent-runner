# T133: check merge health's [plan] repo path

## Context

Task filed from B1144's skipped check: "plan_external path (plansync.publish) after merge health files an item: not covered by the new test". The file list was mis-parsed from the text (words like "still" and "broken" were read as files), which made the task look size 40 and asked for a split.

It is really one part, so I did not split it. Instead I ran `plan edit T133` with the real text and files (`agent_runner/merge_health.py`, `tests/test_merge_health.py`). Nothing was filed.

## What changed

- `tests/test_merge_health.py`: added `file_publishes()`. It sets up a bare plan repo and a code repo whose `runner.toml` sets `[plan] repo` and `dir` (a clone outside the code repo). It calls `merge_health.file_item` there, then asserts:
  - the code checkout and the plan clone both have empty `git status --porcelain`;
  - the plan repo's `main` has the task as `[~]` with `BLOCKED: DECIDE:`.

## Result

- The new test passed with no code change. `_commit_plan` already publishes through `plansync.publish`.
- Mutation check: with the `_commit_plan` call disabled, the new test and the B1144 test both fail. The clone keeps ` M TODO.md`, and the plan repo still shows the task as `[ ]`. The call was restored afterwards.
- Tried and failed: nothing.

Not verified: none.
