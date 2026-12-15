# T135: run B1146's skipped check (the next release starts by itself through the dispatch fallback)

## What I found (2026-12-15 ~01:40 UTC)
- No V (release) task has landed since B1146 and none is queued, so there was no "next release" to watch yet.
- GitHub now starts workflow runs on push again: B1146's merge (b39c255d67) and the plan commit 0333ff5b92 each started a `release` run by `push` (runs 49440176302, 49440189513), both success, log "v0.128.1 already released". So the cause B1146 worked around (pushes started no runs on the new repo) no longer shows.

## What I did
- Ran the real `agent_runner.outcome_release.dispatch_release()` against GitHub from this worktree: it returned True and started release run 49440264974 (event `workflow_dispatch`), which succeeded as a no-op ("v0.128.1 already released"). So the fallback's dispatch step works on the live repo, and the workflow is safe to start by hand at any time.
- `gh_release()` right after reported `pending` (a run had started), as designed.
- No code change.

## Not verified
- A real next release going through the fallback end to end: it needs a new version to land (a V task), and GitHub currently runs the push itself, so the fallback would not even be needed. The runner's own after-release check (outcome_release.check_releases) watches the next release and files a fix task if none appears, so a failure will not pass silently.
