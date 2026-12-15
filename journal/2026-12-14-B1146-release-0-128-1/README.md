# B1146: fix the release of V93 (0.128.1)

## Before (main)

- `gh release view v0.128.1` → `release not found`; `gh release list` empty; `git ls-remote origin 'refs/tags/*'` empty.
- `gh api repos/tylerbeichler/agent-runner/actions/runs` → `total_count: 0`. The GitHub repo was created
  2026-12-14T05:09Z and no push to main has ever started a workflow run (ci or release), though both
  workflows are `active`, Actions is enabled, and no commit carries a skip-ci marker. The commit
  34a0c307cb (V93) has check suites from other apps only, none from GitHub Actions.
- So there was no failure log to read: the release workflow never ran.
- `gh workflow run ci.yml --ref main` started run 49437392023 at once: dispatch works, push does not.
- New test `tests/test_outcome_release.py` against main's `outcome_release.py` fails:
  `TypeError: check_releases() got an unexpected keyword argument 'dispatch'` (main has no way to start the run).

## Done

- Published v0.128.1 by hand, as the workflow would: `gh release create v0.128.1 --target 34a0c307cb…`, notes
  from CHANGELOG's 0.128.1 section plus the workflow's install text.
  https://github.com/tylerbeichler/agent-runner/releases/tag/v0.128.1
- `release.yml` gains `workflow_dispatch`.
- `outcome_release.gh_release` says `none` when no release/publish run started since the merge;
  `check_releases` then, 10 min (`DISPATCH_AFTER`) after the merge, runs `gh workflow run <release workflow>` once
  (`dispatch_release`) and waits RELEASE_WAIT from then; when no workflow can be started it files the fix task as before.

## After

- `gh release view` → v0.128.1, published 2026-12-15T01:21:33Z.
- `python3 tests/test_outcome_release.py` and `tests/test_task_outcome.py`: all checks passed.

## Not verified

- Why GitHub starts no run for pushes to this new repo: not found from the API (no error is exposed). The dispatch
  fallback covers it; the first release after this lands is the real check.
- Earlier versions (0.127.0 and before) have local tags only and no GitHub release on this new repo; not
  republished, the task asked for this release.
