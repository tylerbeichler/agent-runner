# T136: run T135's skipped check (a real next release through the dispatch fallback, end to end)

## What I found (2026-12-15 ~02:00 UTC)
- Latest release is still v0.128.1 (gh release list). The next release, V94 (auto release, queued at critical), has not landed yet, so there is no new version to watch.
- gh run list: the release workflow runs on push again (runs 49442716639, 49442750052 by `push`, success), so the dispatch fallback may not even be needed for V94.

## What I did
- No code change. Parked the task with `done --blocked --after V94` so the run reopens it once V94 merges; then check `gh run list --workflow release` and `gh release view` for the new tag, and whether the run came from `push` or `workflow_dispatch` (the fallback).

## Not verified
- The fallback dispatching a new, not yet released version: GitHub ran this release on push, so the fallback had nothing to do; forcing it would mean breaking the push trigger on the live repo. Its dispatch step alone was shown by T135, and its decision logic is covered by tests/test_outcome_release.py.

## Reopened after V94 landed (2026-12-15 ~02:18 UTC)
- V94 (Release 0.128.2) landed on main at 21:15 local (02:15 UTC).
- GitHub release v0.128.2 is published (gh release list: v0.128.2 Latest, 02:15:29Z).
- The release workflow run 49445202414 was started by `push` (not `workflow_dispatch`) and succeeded; its log ends with the release URL .../releases/tag/v0.128.2.
- So the next release went through end to end, and the dispatch fallback stayed idle, as it should: check_releases only dispatches when no release workflow run appears 600 s (DISPATCH_AFTER) after the merge.
- The runner's after-release check for V94: `gh_release(<V94's at>)` from agent_runner/outcome_release.py returns ('ok', ''), so the runner clears .runner/outcome-release/V94.json on its next look (release_tick, every 300 s, when Needs you is listed) and files nothing.
- Pending file cleared: yes, at 21:19:10 local, by the runner's own release_tick (.checked touched then; V94.json gone); no B task filed, no dispatch.
- The dispatch path itself (the workflow starting by hand) was already shown live by T135 (run 49440264974, workflow_dispatch, success).
