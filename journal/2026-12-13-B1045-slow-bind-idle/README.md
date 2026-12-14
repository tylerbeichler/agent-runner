# B1045: test_page_only test_ends failed on Morse, a 5 s bind counted as idle

## Bug

`tests/test_page_only.py` `test_ends` failed on Morse, every time: 'with a page open it stays past the idle time'
got (True, True), want (True, False). Every full gate failed with it, so every take's done was refused (B1044 was
held on it).

## Cause

Not the events stream: it stays open, and `Use` counts it (`open` is 1 for the whole 4 s the test holds it).
`home_starts` was asked before the stream opened:

- `http.server.HTTPServer.server_bind` sets `server_name = socket.getfqdn(host)`. On Morse the reverse lookup of
  0.0.0.0 resolves to `paradise-s1.battleye.com` (a hosts blocklist entry) and takes 5.0 s
  (`python3 -c "import socket; socket.getfqdn('0.0.0.0')"`: real 5.014 s). cProfile of `web.start_web`: 5.004 s
  of its 5.006 s in `_socket.gethostbyaddr`.
- `page_only.serve` made its `Use()` (whose idle clock starts at once) before `start_web`, so the process was
  already 5 s idle when it began to serve. With the test's IDLE of 2 s, the first look asked Home.

## Fix

- `WebServer.server_bind` and `HomeServer.server_bind` bind with `TCPServer.server_bind` and name the server by its
  address: no reverse lookup. Nothing reads `server_name`. Every run page and Home start on Morse is 5 s faster.
- `page_only.serve` starts the idle clock once the page is served, so a slow start for any other reason does not
  count as a page not opened.

## Evidence

- Before: `test_ends` failed 3 of 3 runs alone on Morse; `start_web took 5.01s` each time.
- New `test_idle_from_serving` (a start made 3 s slow, IDLE 2 s) and `test_bind_no_lookup` (getfqdn raises) both
  fail on the old code and pass on the new.
- `python3 tests/test_page_only.py`: all checks passed, 3 runs in a row. `tests/test_home.py` passes.

## Not verified

- Windows and macOS: `TCPServer.server_bind` is what `HTTPServer.server_bind` calls there too, so the change is the
  same, but it was run only on Linux.
