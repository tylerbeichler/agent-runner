# T137: run T136's skipped check (the dispatch fallback releasing a new version)

## What I found
- Releases now start on push (T136: v0.128.2 via run 49445202414, event push), so a live fallback release only happens when GitHub skips a push. Forcing that would mean removing the push trigger from release.yml on the live repo, which risks the next real release; not done.
- The live pieces were each already shown: T135 dispatched the real release workflow on GitHub (run 49440264974, workflow_dispatch, success); T136 showed a new version published by that same workflow on push and the runner's after-release check clearing it.
- .github/workflows/release.yml has no step that depends on the event: on a dispatch it reads the version on main and publishes it when no release exists, exactly as on push. So dispatch + new version = the same steps as T136's push release.

## What I did
- Added test_fallback_releases_new_version to tests/test_outcome_release.py: a stand-in `gh` script on PATH plays GitHub (no release, no run for the push; `gh workflow run` starts a release run that publishes the new version). It drives the real gh_release, dispatch_release and check_releases (real subprocess calls) 11 minutes after the merge: only release.yml is dispatched (not ci.yml), once; the check stays pending marked dispatched; the next look sees the release and clears the check; no fix task is filed.
- `python3 tests/test_outcome_release.py`: all checks passed.

## Not verified
- The fallback dispatching a new version on the live GitHub repo end to end: it needs GitHub to skip a push, which no longer happens, and forcing it means disabling the live push trigger. Covered instead by the live dispatch (T135), the live new-version release (T136), the workflow having no event-specific step, and the new stand-in test. If GitHub skips a push again, the runner's after-release check dispatches and, failing that, files a fix task, so it will not pass silently.
