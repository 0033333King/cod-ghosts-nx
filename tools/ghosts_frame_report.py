"""Report TU0 scene windows, keeping submissions, swaps and render calls distinct."""
from pathlib import Path
import argparse
import re
from ghosts_logs import read_session


def values(row):
    return {k:float(v) for k,v in re.findall(r'([a-z_]+)=(-?\d+(?:\.\d+)?)',row)}


def summarize(path):
    lines = path.read_text('utf-8',errors='replace').splitlines()
    print(lines[0])
    before = None
    samples = []
    for line in lines:
        if line.startswith("TU0 pace:"):
            current = values(line)
            if before and current["t"]>before["t"] and current['elapsed_ms'] > 0:
                swaps, calls = (current[j]-before[j] for j in ('ack','draw'))
                if calls < 0 or swaps < 0:
                    raise ValueError('mixed sessions')
                elapsed = current['elapsed_ms']/1000
                samples.append(dict(t=current['t'],elapsed=elapsed,ack=swaps,draw=calls))
            before=current
        if line.startswith("TU0 display:"):
            d=values(line)
            if samples and samples[-1]['t']==d['t']:
                samples[-1].update(d)
    if not samples:
        return
    periods = [s for s in samples if s['draw']>=600 and s['draw']>=s['ack']*180]
    print('Heavy windows',len(periods),'of',len(samples))
    for s in periods[-24:]:
        more=' '.join(k+'='+str(s[k]) for k in ('fps','frame_ms','render_ms','gpu_ms','acquire_ms','present_ms','drain_ms') if k in s and s[k]>=0)
        print('%5d s %6.2f swaps/s %6d calls %s'%(s['t'],s['ack']/s['elapsed'],s['draw'],more))
    if periods:
        print('Totals for heavy windows:',int(sum(s['ack'] for s in periods)),'swaps,',int(sum(s['draw'] for s in periods)),'calls, %.3f s'%sum(s['elapsed'] for s in periods))
    profile=path.parent/'banjo_profiler.log'
    if profile.is_file():
        _, files = read_session(path.parent)
        session = files.get('banjo_profiler.log', b'')
        print('Scene snapshots', sum(s.startswith(b'[stall] TU0 scene ') for s in session.splitlines()))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('log',type=Path,nargs='+')
    for f in p.parse_args().log:
        summarize(f)
