"""B1146: a merged release whose push GitHub never ran: the runner starts the release workflow by hand."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _check import check, eq, report  # noqa: E402
from agent_runner import outcome_release as R  # noqa: E402
from test_task_outcome import Conf  # noqa: E402


def _pend(c, landed):
    c.done.write_text(c.done.read_text() + '- [x] **V9** Release 1.4.0\n', encoding='utf-8')
    f = R.pend_release(c, 'V9', 'Release 1.4.0')
    f.write_text(json.dumps({'at': landed, 'landed': landed, 'title': 'Release 1.4.0'}), encoding='utf-8')
    return f


def test_dispatch_when_no_run():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        f = _pend(c, 1e9)
        calls = []
        none = lambda since: ('none', '')  # noqa: E731
        eq(R.check_releases(c, now=1e9 + 60, released=none, dispatch=lambda: calls.append(1) or True), [],
           'too soon after the merge: nothing')
        eq(calls, [], 'and no dispatch yet')
        eq(R.check_releases(c, now=1e9 + R.DISPATCH_AFTER, released=none, add=lambda a: 'B1',
                            dispatch=lambda: calls.append(1) or True), [], 'no run after the wait: no fix task yet')
        eq(calls, [1], 'the release workflow is started by hand once')
        check(f.exists(), 'the release check stays pending')
        R.check_releases(c, now=1e9 + R.DISPATCH_AFTER + 300, released=none, dispatch=lambda: calls.append(1) or True)
        eq(calls, [1], 'never twice')
        eq(R.check_releases(c, now=1e9 + R.DISPATCH_AFTER + 600, released=lambda s: ('ok', ''),
                            add=lambda a: 'B2'), [], 'the started run releases: nothing filed')
        check(not f.exists(), 'and the check clears')


def test_dispatch_refused():
    with tempfile.TemporaryDirectory() as d:
        c = Conf(Path(d))
        _pend(c, 1e9)
        eq(R.check_releases(c, now=1e9 + R.RELEASE_WAIT, released=lambda s: ('none', ''), add=lambda a: 'B3',
                            dispatch=lambda: False), ['B3'], 'no workflow to start: the fix task is queued as before')


def test_gh_release_none():
    old = R._gh
    try:
        R._gh = lambda args, cwd=None: '[]' if args[0] == 'run' else ''
        eq(R.gh_release(1e9), ('none', ''), 'no release and no release run: none')
        R._gh = lambda args, cwd=None: (json.dumps([{'name': 'release', 'createdAt': '2099-01-01T00:00:00Z',
                                                     'conclusion': ''}]) if args[0] == 'run' else '')
        eq(R.gh_release(1e9), ('pending', ''), 'a release run in progress: pending')
    finally:
        R._gh = old


if __name__ == '__main__':
    sys.exit(report([test_dispatch_when_no_run, test_dispatch_refused, test_gh_release_none]))
