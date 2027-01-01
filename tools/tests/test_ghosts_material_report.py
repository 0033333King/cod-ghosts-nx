from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghosts_material_report import summarize

CHAIN = ('[TU0 chain] mode=1 fmt=18 n=1 frame=143 size=256x256 pages=A0/B0 device=A0/B0 '
         'range=0/8 levels=3 present=32/26/16 uv01=500/1200 uv12=800/1200 match=true eligible=true')
SAMPLE = '[TU0 material sampler] count=1 fmt=18 original_max=8 test_max=0'


class TestMaterialReport(unittest.TestCase):
    def test_control_and_changed(self):
        for mode in (0, 1, 2, 3):
            use = mode in (1, 2)
            line = CHAIN.replace('mode=1', f'mode={mode}').replace('eligible=true', f'eligible={str(use).lower()}')
            result = summarize(line + ('\n'+SAMPLE if use else ''))
            self.assertEqual(result['mode'], mode)
            self.assertEqual(result['sampler_changes_at_least'], int(use))
            self.assertEqual(result['formats'][18]['pairs_01']['same_to_control'], 0.4167)

    def test_missing(self):
        result = summarize(CHAIN.replace('32/26/16', '32/0/16'))
        self.assertEqual(result['formats'][18]['empty_second'], 1)
        self.assertIsNone(result['formats'][18]['pairs_01']['same_to_control'])

    def test_sparse_logging(self):
        ns = [*range(1,33), 64, 96]
        result = summarize('\n'.join(CHAIN.replace(' n=1 ', f' n={n} ') for n in ns))
        self.assertEqual(result['formats'][18]['sampled_uploads'], len(ns))

    def test_reject_mixed_and_impossible(self):
        for bad in (CHAIN, CHAIN.replace(' n=1 ', ' n=3 '),
                    SAMPLE.replace('test_max=0', 'test_max=5'),
                    SAMPLE.replace('count=1', 'count=2'),
                    CHAIN.replace('n=1 ', 'n=2 ').replace('device=A0', 'device=C0'),
                    CHAIN.replace('n=1 ', 'n=2 ').replace('32/26/', '0/26/')):
            with self.assertRaises(ValueError):
                summarize(CHAIN + '\n' + bad)
        with self.assertRaises(ValueError):
            summarize('unrelated log')
