# B1147 — CI: ci.yml on main is red

Run 49450843118 on 1652f2c8 failed on ubuntu-latest and windows-latest.

## Reproduced before the fix (main's code)

- Ubuntu (2 suites), in a python:3.12 container (CI's Python; this machine has 3.14, where both pass):
  - tests/test_tools_terminal.py: "RuntimeError: Could not determine home directory." at test_windows. Path.home() ran after os.name was set to 'nt', so Python 3.12's Path made a WindowsPath.
  - tests/test_web_chats_box.py: "the snapshot carries the install command when ttyd is missing: got 'sudo apt install ttyd', want 'sudo pacman -S ttyd'". The mock patched agent_runner.web, but with_extras calls web_snapshot's own ttyd_install_cmd. This Arch machine has pacman, so it passed here.
- Windows (30 suites): no Windows machine here, so the CI log's FAIL lines are the before capture. Four were also reproduced on Linux by simulating the Windows condition. Each failed on main's code and passes after the fix:
  - test_quiet, session_cpu forced to None (no /proc): "busy with CPU only: not stopped, got ('idle', None)" and "it ran longer than the idle limit 1.2".
  - test_sent_responses, time.time_ns frozen (Windows' coarse clock): "two in one clock step: both kept, newest first, got ['second', '32']".
  - test_page_copy, new check of a Windows drive path (D:\shots\a.png): "B1147: a Windows drive path names a file, not a URL scheme".
  - test_snapshot_speed, AGENT_RUNNER_GIT_ANSWERS set to a file (on by default on Windows, F653): "after clear_git_cache it asks git again", with no git calls.

## Fixed in the product (real Windows bugs behind the failures)

- done.keep_plan (B999a guard) built `HEAD:plan\TODO.md` with a backslash, which git reads as no file, so the guard never ran on Windows. Now as_posix.
- slots.usage / stale_first: os.walk walked into the junction that plat.link makes for a `links` folder on Windows, so linked data counted toward slot_max_gb and could be picked as stale build output. Junctions are now skipped like symlinks.
- sent_responses.keep: ids from time.time_ns() collide within one Windows clock step, so a quick second response overwrote the first. The id is bumped until free.
- setting_checks: `/etc/hosts` (rooted, no drive) is not is_absolute() on Windows, so a `links` entry outside the project passed. `~nobody/x.md` expanded to a sibling of the home folder on Windows. p.anchor is now checked, and a `~user` with no home folder is refused.
- page_copy._image_path read a Windows drive path as a URL scheme (D:) and left the picture out.
- shot.url_of built `file://D:\x.html`. It now uses Path.as_uri().
- build_clean: shutil.rmtree cannot remove git's read-only objects on Windows, so a build folder with a repository CMake fetched stayed. New build_clean.rm_tree clears the read-only bit, the same way demo.py already does.
- quiet.communicate: where no /proc can be read (Windows, macOS), the idle rule (no output and no CPU) is off, since busy and hung look alike there. The total limit still stops a gate. Before, a busy but silent gate was stopped after idle_timeout there.
- .gitattributes: `* text=auto eol=lf`, so Git for Windows' autocrlf no longer checks files out with CRLF. The page drivers in tests (test_web_chats_new, test_web_tool_buttons, test_web_tools) slice the page on "\n}\n" and broke on CRLF. `git add --renormalize` changed no file, since the index was all LF already.

## Tests made portable, or POSIX-only parts skipped on Windows

- Made portable: TOML paths with backslashes (test_config, test_no_claude: as_posix); `./run` started directly (test_brief_main_plan: sys.executable); paths compared with '/' (test_home, test_login); a Windows path used as a regex (test_home_service); SIGKILL missing and exit code 1 not -15 (test_watch); two hooks appending to one file at once lost a line on Windows (test_halts_on_exit: one file each); a port held on 0.0.0.0 does not stop a 127.0.0.1 bind on Windows (test_web_home_start); git's read-only objects in temp cleanup (test_build_clean: ignore_errors); core.longpaths in Git for Windows' system config (test_setting_checks: --local).
- Skipped on Windows (POSIX shell gates or stand-in scripts, Unix sockets, 0600 modes): test_antigravity (whole), test_gate_pool side-by-side and cancel, test_merge B1097 gate hang, test_merge_queue_run (whole), test_release_queue landing test, test_outcome_release T137 stand-in gh, test_no_claude (whole; it already said SKIP but still ran test_uses without its PATH setup), test_plan_brief failing-outline check, test_secret_logins askpass (now checks the refusal) and the 0600 mode.

## Checks run

- Every touched suite passes on this machine (Python 3.14) and in python:3.12 docker. The container-only failures (git's dubious-ownership check once tests swap HOME, and the main checkout's .runner not mounted) in test_config, test_halts_on_exit, test_login and test_merge pass on the host and passed on ubuntu-latest before.

**Not verified**: the Windows CI run itself. There is no Windows machine here, and a task session cannot push its branch to dispatch ci.yml on it (`git push` is fenced). Failures hidden behind the crashes in the old log (test_home_service after test_install_held_registry, test_config after test_device_file_f574, test_watch after test_stall_default_ends_and_blocks, test_web_tools after its node driver) may still show on the next run; the runner files a new CI task if main stays red. test_build_clean's "local change: None" on Windows is probably caused by the read-only-objects removal (the same error the test's own cleanup hit), but that is not proven; the test prints what kept the folder if it fails again.
