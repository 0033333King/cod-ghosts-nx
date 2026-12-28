"""Summarize only in-scene TU0 snapshots, using the exact launch marker and saved ELF."""
import argparse
from collections import Counter
import re
from pathlib import Path
from ghosts_logs import local_image, read_session, symbolize

DRAW_THREADS = ('Main XThread', 'Server', 'Worker0', 'Worker1', 'Backend')


def records(data):
    age = None
    for line in data.decode('utf8', errors='replace').splitlines():
        if line.startswith(('[stall] TU0 scene ', '[stall] boot wait ')):
            match = re.match(r'\[stall\] TU0 scene \d+ at (\d+) s', line)
            age = int(match[1]) if match else None
        thread = re.match(r'\[stall\]   (.+?): paused, ([\d.]+) ms of CPU', line)
        if age is not None and thread:
            # Drop the raw stack scan. PC, LR and frame records can be attributed.
            pcs = re.findall(r'\+0x([\da-fA-F]+)', line.split('; stack', 1)[0])
            name = thread[1].split(' (F')[0]
            yield age, name, float(thread[2]), [int(a, 16) for a in pcs]


def describe(path):
    build, files = read_session(path)
    rows = list(records(files.get('banjo_profiler.log', b'')))
    if not rows:
        raise ValueError('Нет снимков 3D с меткой этого запуска')
    app = local_image(build)
    if not app:
        raise ValueError('Нет локальной сборки и ELF с этой меткой')
    addresses = sorted({a for _, _, _, stack in rows for a in stack})
    names = {}
    for i in range(0, len(addresses), 512):
        batch = addresses[i:i+512]
        for pc, line in zip(batch, symbolize(app, batch)):
            names[pc] = line.split('  ', 2)[1]
    result = Counter()
    seen = Counter()
    stats = Counter()
    first = min(t for t, *_ in rows)
    print(build, 'snapshots', len(set(t for t, *_ in rows)))
    for t, name, ms, addresses in rows:
        frames = [names[a] for a in addresses]
        if t != first:  # initialization and the movie can contribute to the first CPU delta
            stats[name] += ms
        if name in DRAW_THREADS and frames:
            seen[name] += 1
            if 'svcArbitrateLock' in frames:
                result['all mutex waits'] += 1
                path = ' '.join(frames)
                if 'HostReady()' in path:
                    result['HostReady'] += 1
                elif 'ReadableInput(' in path and 'QueryRangeAccess(' in path:
                    result['declaration page access'] += 1
                elif 'InternBinding(' in path:
                    result['InternBinding'] += 1
                elif 'GhostsDispatchTU0' in path or 'GhostsCommandsTU0' in path:
                    result['dispatch/list'] += 1
                else:
                    result['other'] += 1
        print(t, name, ms, ' -> '.join(frames))
    duration = max(t for t, *_ in rows) - first
    if duration > 0:
        # CPU time follows threads across migrations. It cannot disaggregate the
        # three game cores unless the sampled thread is actually pinned.
        print('Profile window (s)', duration, 'observed thread CPU seconds', round(sum(stats.values()) / 1000, 3))
        print('Thread CPU ms (confirm affinity in ReNUT)', {
            key: round(stats[key], 1) for key in ('renut stage', 'renut render', 'uam compile')
        })
    print('CPU ms after first sample', stats.most_common(12))
    print('Draw thread samples', sum(seen.values()), dict(seen))
    print('Lock samples', dict(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    describe(parser.parse_args().folder)
