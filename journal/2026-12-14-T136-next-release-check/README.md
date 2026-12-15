# T136: run T135's skipped check (a real next release through the dispatch fallback, end to end)

## What I found (2026-12-15 ~02:00 UTC)
- Latest release is still v0.128.1 (gh release list). The next release, V94 (auto release, queued at critical), has not landed yet, so there is no new version to watch.
- gh run list: the release workflow runs on push again (runs 49442716639, 49442750052 by `push`, success), so the dispatch fallback may not even be needed for V94.

## What I did
- No code change. Parked the task with `done --blocked --after V94` so the run reopens it once V94 merges; then check `gh run list --workflow release` and `gh release view` for the new tag, and whether the run came from `push` or `workflow_dispatch` (the fallback).

## Not verified
- The end-to-end check itself: waits on V94 landing.
