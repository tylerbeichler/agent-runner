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


FAKE_GH = '''import json, sys, time
from pathlib import Path
st = Path(__file__).with_name('state.json')
s = json.loads(st.read_text())
a = sys.argv[1:]
s['calls'].append(a)
stamp = lambda t: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))
out, code = '', 0
if a[:2] == ['release', 'view']:
    out, code = (json.dumps({'publishedAt': stamp(s['released'])}), 0) if s['released'] else ('', 1)
elif a[:2] == ['run', 'list']:
    out = json.dumps(s['runs'])
elif a[:2] == ['workflow', 'list']:
    out = json.dumps([{'name': 'ci', 'path': '.github/workflows/ci.yml'},
                      {'name': 'release', 'path': '.github/workflows/release.yml'}])
elif a[:2] == ['workflow', 'run']:
    # the dispatched release workflow finds a new version on main and publishes it
    s['runs'].append({'databaseId': 7, 'name': 'release', 'createdAt': stamp(time.time()), 'conclusion': 'success'})
    s['released'] = time.time()
st.write_text(json.dumps(s))
print(out)
sys.exit(code)
'''


def test_fallback_releases_new_version():
    """T137: a new version merged, GitHub starts no run for the push: the real gh_release, dispatch_release and
    check_releases, through a stand-in `gh` on PATH, start the release workflow once and clear the check."""
    import os
    import time
    with tempfile.TemporaryDirectory() as d:
        bin_dir = Path(d) / 'bin'
        bin_dir.mkdir()
        gh = bin_dir / 'gh'
        gh.write_text(f'#!{sys.executable}\n' + FAKE_GH, encoding='utf-8')
        gh.chmod(0o755)
        state = bin_dir / 'state.json'
        state.write_text(json.dumps({'calls': [], 'runs': [], 'released': 0}), encoding='utf-8')
        old_path = os.environ.get('PATH', '')
        os.environ['PATH'] = f'{bin_dir}{os.pathsep}{old_path}'
        try:
            c = Conf(Path(d))
            merged = time.time() - R.DISPATCH_AFTER - 60
            f = _pend(c, merged)
            filed = []
            eq(R.check_releases(c, add=lambda a: filed.append(a) or 'B4'), [], 'no run for the push: nothing filed')
            s = json.loads(state.read_text())
            eq([a for a in s['calls'] if a[:2] == ['workflow', 'run']], [['workflow', 'run', 'release.yml']],
               'only the release workflow is started, by hand, once')
            check(json.loads(f.read_text()).get('dispatched', 0) > 0, 'the check stays pending, marked dispatched')
            eq(R.check_releases(c, add=lambda a: filed.append(a) or 'B4'), [], 'the next look: still nothing filed')
            check(not f.exists(), 'the dispatched run published the new version: the check clears')
            s = json.loads(state.read_text())
            eq(len([a for a in s['calls'] if a[:2] == ['workflow', 'run']]), 1, 'never started twice')
            eq(filed, [], 'no fix task')
        finally:
            os.environ['PATH'] = old_path


if __name__ == '__main__':
    # B1147: Windows runs only a gh.exe for 'gh', so the stand-in script is never found there (the real gh is)
    sys.exit(report([test_dispatch_when_no_run, test_dispatch_refused, test_gh_release_none,
                     *([] if sys.platform == 'win32' else [test_fallback_releases_new_version])]))
