"""Summarize TU0 block round trips and palette continuity without mixing runs."""
from pathlib import Path
import argparse
import collections
import json
import re

TRANSFER = re.compile(r'\[TU0 transfer\] fmt=(\d+) endian=(\d+) mip=(\d+) level=(\d+)x(\d+) bytes=(\d+) diff=(\d+) checked=(\d+) mismatches=(\d+)')
PALETTE = re.compile(r'\[TU0 palette\] fmt=(\d+) endian=(\d+) lower=(true|false|1|0) count=(\d+) zero=(\d+) adj=([\d/]+) step2=([\d/]+) far=([\d/]+)')


def summarize(log):
    transfers = collections.Counter()
    palettes = {}
    seen = failed = 0
    anomalies = []
    for line in log.splitlines():
        if '[TU0 transfer]' in line:
            m = TRANSFER.search(line)
            if not m:
                anomalies.append(line.split('[TU0 transfer]')[-1].strip())
                continue
            fmt, endian, level, w, h, size, diff, nth, wrong = map(int, m.groups())
            seen += 1
            failed += diff > 0
            if (fmt not in (18, 19, 20, 49) or endian > 3 or level > 1 or w < 128 or h < 64 or
                    size != (4096 if fmt == 18 else 8192) or diff > size or nth != seen or wrong != failed):
                raise ValueError('inconsistent or incomplete TU0 transfer sequence')
            k = f'{fmt}/e{endian}/mip{level}'
            transfers[k] += 1
            if diff:
                anomalies.append(f'{k} {w}x{h}: {diff} of {size} bytes differ')
        if '[TU0 palette]' in line:
            m = PALETTE.search(line)
            if not m:
                raise ValueError('malformed TU0 palette record')
            fmt, endian, lower, count, zero, *scores = m.groups()
            count, zero = int(count), int(zero)
            key = f'{fmt}/e{endian}/' + ('lower' if lower in ('true','1') else 'base')
            if (int(fmt) not in (18, 19, 20) or int(endian) > 3 or not 32 <= count <= 8192 or
                    count & (count - 1) or zero > count or count <= palettes.get(key, {}).get('count', 0)):
                raise ValueError('mixed runs or invalid TU0 palette counts')
            data = [list(map(int, row.split('/'))) for row in scores]
            if any(len(row) != 4 or max(row) > 374 * count for row in data):
                raise ValueError('out-of-range palette distances')
            # Log entries are cumulative. Preserve the latest complete sample per group.
            group = {'count': count, 'zero': zero}
            for label, (a, b, d) in zip(('upload', 'swap8in16', 'control', 'control_swap'), zip(*data)):
                if fmt == '18' and label.startswith('control'):
                    continue
                group[label] = {'adj': round(a/count, 3), 'step2': round(b/count, 3),
                                'far': round(d/count, 3), 'adj_to_far': round(a/d, 4) if d else None}
            palettes[key] = group
    return {'checked': seen, 'different': failed, 'transfers': dict(transfers),
            'anomalies': anomalies, 'palettes': palettes}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    result = summarize(args.log.read_text(encoding='utf-8-sig', errors='replace'))
    print(json.dumps(result, indent=2))
    if not result['checked'] or not result['palettes'] or result['anomalies']:
        raise SystemExit(1)
