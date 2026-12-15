# V95 Release 0.128.3

- Bumped `agent_runner.__version__` from 0.128.2 to 0.128.3 (patch: the two Unreleased entries are a test and a check; nothing breaking for the task-line format, CLI, config keys or `__all__`, per docs/SETUP.md#versions).
- Moved CHANGELOG.md's Unreleased entries under `## 0.128.3 (2026-12-14)`, and added the missing blank line before `## 0.128.2`.

**Not verified**: the release workflow run and `gh release view v0.128.3`: they run after the merge to main, and the runner checks them.
