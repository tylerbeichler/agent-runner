"""B1004: run a test suite as CI's ubuntu-latest sees it, with no ttyd on PATH.
python3 no_ttyd.py <checkout>/tests/test_home_service.py"""
import os
import runpy
import shutil
import sys

sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[1]))

_which = shutil.which
shutil.which = lambda cmd, *a, **k: None if cmd == 'ttyd' else _which(cmd, *a, **k)
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name='__main__')
