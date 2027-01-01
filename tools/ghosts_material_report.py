"""Read the bounded TU0 BC sampler experiment for one ReNUT launch."""
import argparse
import hashlib
import json
from pathlib import Path
import re

CHAIN = re.compile(
    r'\[TU0 chain\] mode=(\d+) fmt=(\d+) n=(\d+) frame=(\d+) size=(\d+)x(\d+) '
    r'pages=([0-9A-F]+)/([0-9A-F]+) device=([0-9A-F]+)/([0-9A-F]+) range=(\d+)/(\d+) '
    r'levels=(\d+) present=(\d+)/(\d+)/(\d+) uv01=(\d+)/(\d+) uv12=(\d+)/(\d+) '
    r'match=(true|false) eligible=(true|false)')
SAMPLER = re.compile(r'\[TU0 material sampler\] count=(\d+) fmt=(\d+) original_max=(\d+) test_max=(\d+)')
FORMATS = {18, 19, 20, 49}


def summarize(log):
    groups = {}
    selected = 0
    mode = None
    for line in log.splitlines():
        if '[TU0 material sampler]' in line:
            m = SAMPLER.search(line)
            if not m:
                raise ValueError('bad sampler record')
            n, fmt, hi, test = map(int, m.groups())
            if (n != max(1, selected * 2) or not 1 <= hi <= 15 or test != 0 or
                    fmt not in FORMATS or not mode or (mode == 2 and fmt == 49) or
                    (mode == 3 and fmt != 49)):
                raise ValueError('invalid sampler selection or mixed launches')
            selected = n
        if '[TU0 chain]' not in line:
            continue
        m = CHAIN.search(line)
        if not m:
            raise ValueError('bad chain record')
        row = m.groups()
        current, fmt, n, frame, width, height = map(int, row[:6])
        if mode is None:
            mode = current
        lo, hi, levels, a, b, c, same, far, same2, far2 = map(int, row[10:20])
        match, eligible = [s == 'true' for s in row[20:]]
        expected = (mode == 1 or (mode == 2 and fmt != 49) or (mode == 3 and fmt == 49))
        if (current != mode or mode > 3 or fmt not in FORMATS or levels not in (2, 3) or
                min(width, height) < 64 or max(lo, hi) > 15 or max(a, b, c) > 32 or
                (levels == 2 and (c or same2 or far2)) or max(same, far, same2, far2) > 32 * 374 or
                (match and row[6:8] != row[8:10]) or eligible != (expected and match and a >= 16)):
            raise ValueError('invalid chain or inconsistent material policy')
        g = groups.setdefault(fmt, dict(last_n=0, sampled_uploads=0, unmatched=0, eligible=0,
                                        empty_base=0, empty_second=0, pairs_01=[], pairs_12=[]))
        if n != g['last_n'] + (1 if g['last_n'] < 32 else 32) or n > 2048:
            raise ValueError('nonconsecutive trace or mixed launches')
        g['last_n'] = n
        g['sampled_uploads'] += 1
        g['unmatched'] += not match
        g['eligible'] += eligible
        g['empty_base'] += not a
        g['empty_second'] += bool(a and not b)
        if a and b:
            g['pairs_01'].append((same, far))
        if levels == 3 and b and c:
            g['pairs_12'].append((same2, far2))
    if not groups:
        raise ValueError('no material observations')
    for g in groups.values():
        for key in ('pairs_01', 'pairs_12'):
            pairs = g[key]
            same = sum(pair[0] for pair in pairs)
            far = sum(pair[1] for pair in pairs)
            g[key] = dict(sampled=len(pairs), lower_distance_at_matching_uv=sum(x < y for x, y in pairs),
                          same_to_control=round(same / far, 4) if far else None)
    return dict(mode=mode, sampler_changes_at_least=selected, formats=groups)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    raw = parser.parse_args().log.read_bytes()
    result = summarize(raw.decode('utf-8-sig', errors='replace'))
    print(json.dumps(dict(log_sha256=hashlib.sha256(raw).hexdigest(), **result), indent=2))
    if result['mode'] and not result['sampler_changes_at_least']:
        raise SystemExit('diagnostic enabled but no changed sampler observed')
