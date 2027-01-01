"""Block reports are cumulative and belong to one Switch launch."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghosts_block_report import summarize

Q = '[TU0 transfer] fmt=18 endian=1 mip=0 level=256x256 bytes=4096 diff=0 checked=1 mismatches=0\n'
P = ('[TU0 palette] fmt=18 endian=1 lower=false count=32 zero=5 '
     'adj=160/1120/0/0 step2=384/1280/0/0 far=1920/2560/0/0\n')


class MaterialTests(unittest.TestCase):
    def test_latest_complete_record(self):
        report = summarize(Q + P + P.replace('count=32', 'count=64'))
        self.assertEqual(report['checked'], 1)
        self.assertFalse(report['different'] or report['anomalies'])
        base = report['palettes']['18/e1/base']
        self.assertEqual(base['count'], 64)
        self.assertEqual(base['upload']['adj_to_far'], .0833)
        self.assertNotIn('control', base)
        self.assertIsNone(summarize(P.replace('fmt=18','fmt=20'))['palettes']['20/e1/base']['control']['adj_to_far'])

    def test_bad_trace(self):
        for log in (Q+Q, P+P, Q.replace('4096','8192'), P.replace('count=32','count=31')):
            with self.assertRaises(ValueError):
                summarize(log)
        bad = Q.replace('diff=0','diff=6').replace('mismatches=0','mismatches=1')
        report = summarize(bad + '[TU0 transfer] map failed fmt=19 mip=0')
        self.assertEqual(len(report['anomalies']), 2)
        self.assertEqual(report['different'], 1)
