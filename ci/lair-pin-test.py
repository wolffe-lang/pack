#!/usr/bin/env python3
"""The engine pin names a lair commit whose toolchain fetcher retries a download through any error.

    ci/lair-pin-test.py        (after tools/fetch-lair has staged the engine into .lair/)

The toolchain download in this game's gate is run by the staged engine's own
tools/fetch-toolchain, so the fetcher at lair.pin decides what a failed release
download does. A lair commit before the fetch ladder retries only what curl counts
as transient: an HTTP 618 from GitHub ended the stage at the first answer. Each row
prints PASS or FAIL by name, reads no network, and has no skip: a row that cannot
reach a verdict (no staged engine) FAILs.

- lair-pin-is-a-commit: the first line of lair.pin is 40 hex digits.
- lair-pin-not-before-the-ladder: the pin is one of the commits recorded as having
  the ladder (FIRST_GOOD, then any later pin a re-pin adds here), and none of the
  commits known to carry the old fetcher.
- lair-pin-is-staged: .lair/LAIR-REV names the pin, so the files read below are the
  pin's own.
- lair-pin-fetcher-has-the-ladder: in the staged engine, tools/lib-fetch.sh has
  --retry-all-errors and --max-time, and tools/fetch-toolchain downloads through
  fetch_url.

Ends with LAIR-PIN-ROWS rows=N failed=M. Exit 0 all pass; 1 any FAIL.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# lair trunk where tools/fetch-toolchain first downloads through tools/lib-fetch.sh. A later pin is added here
# in the change that moves it, once the rows below pass on its staged tree.
FIRST_GOOD = 'a3d39ae29854f8ae970fe28bb7b9a9ab3c20a3f8'
GOOD = {FIRST_GOOD}
# Engine commits whose tools/fetch-toolchain still runs a bare `curl --retry 3`.
OLD_FETCHERS = {'80b1565e59f7841d47457a92b9a637f0644a0b92'}


def pin():
    m = re.match(r'([0-9a-f]{40})\b', (ROOT / 'lair.pin').read_text())
    return m[1] if m else None


def row_commit():
    return '' if pin() else 'lair.pin does not start with 40 hex digits'


def row_good():
    p = pin()
    if p in OLD_FETCHERS:
        return 'lair.pin names %s, whose fetcher has no retry through any error' % p
    return '' if p in GOOD else 'lair.pin names %s, which is not recorded as having the ladder (first good: %s)' % (p, FIRST_GOOD)


def row_staged():
    rev = ROOT / '.lair' / 'LAIR-REV'
    if not rev.exists():
        return '.lair/LAIR-REV does not exist: run tools/fetch-lair first'
    got = rev.read_text().strip()
    return '' if got == pin() else '.lair holds %s, lair.pin names %s' % (got, pin())


def row_ladder():
    lib, fetch = ROOT / '.lair' / 'tools' / 'lib-fetch.sh', ROOT / '.lair' / 'tools' / 'fetch-toolchain'
    why = []
    if not lib.exists():
        why.append('the staged engine has no tools/lib-fetch.sh')
    else:
        text = lib.read_text()
        why += ['lib-fetch.sh lacks ' + n for n in ('--retry-all-errors', '--max-time') if n not in text]
    if not fetch.exists() or 'fetch_url ' not in fetch.read_text():
        why.append('the staged tools/fetch-toolchain does not download through fetch_url')
    return '; '.join(why)


def main():
    rows = [('lair-pin-is-a-commit', row_commit), ('lair-pin-not-before-the-ladder', row_good),
            ('lair-pin-is-staged', row_staged), ('lair-pin-fetcher-has-the-ladder', row_ladder)]
    failed = 0
    for name, row in rows:
        try:
            why = row()
        except Exception as e:
            why = '%s: %s' % (type(e).__name__, e)
        if why:
            failed += 1
            print('FAIL %s %s' % (name, why), flush=True)
        else:
            print('PASS %s' % name, flush=True)
    print('LAIR-PIN-ROWS rows=%d failed=%d' % (len(rows), failed), flush=True)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
