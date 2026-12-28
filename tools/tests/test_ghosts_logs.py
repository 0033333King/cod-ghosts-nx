import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghosts_logs import addresses, archive, crash_delta, read_session, stalled_threads, version


OLD = b'Ghosts RU TU0 Switch diagnostic 111111111111 boot-05\n'
NEW = b'Ghosts RU TU0 Switch diagnostic 222222222222 boot-06\n'


def crash(stamp, pc):
    return b'==== memory access fault ====\n'+stamp+b'pc 0x08 = image+0x'+pc+b'\n  #00 image+0x222\n'


class LogTests(unittest.TestCase):
    def test_only_matching_build_and_new_tail(self):
        first = crash(OLD, b'111')
        second = crash(NEW, b'333')
        third = crash(NEW, b'444')
        same_version = crash(NEW.replace(b'222222', b'333333'), b'555')
        build = version(NEW)
        self.assertEqual(crash_delta(first+second+same_version, [], build), second)
        self.assertEqual(crash_delta(first+second+third, [first+second, first], build), third)
        self.assertEqual(crash_delta(third, [first+second], build), third)
        self.assertFalse(crash_delta(second, [second], build))
        self.assertEqual(addresses(second+third), [0x333, 0x222, 0x444])

    def test_card_is_read_only_and_duplicates_are_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'sd'
            folder = card/'switch/cod-ghosts-nx/logs'
            rex = folder/'rex'
            rex.mkdir(parents=True)
            (rex/'ghosts_boot.log').write_bytes(NEW+b'TU0 profile copy 4/4\n')
            (rex/'rex_crash.log').write_bytes(crash(OLD, b'111')+crash(NEW, b'333'))
            (folder/'renut_099.log').write_bytes(NEW)
            (folder/'renut_100.log').write_bytes(NEW+b'Last line')
            (folder/'renut_101.log').write_bytes(OLD)
            (folder/'other.txt').write_bytes(b'leave on card')
            def snapshot():
                return {p: p.read_bytes() for p in card.rglob('*') if p.is_file()}
            before = snapshot()
            target = Path(tmp)/'runs'
            dest, fresh = archive(card, target, symbols=False)
            self.assertTrue(fresh)
            self.assertEqual(archive(folder, target, symbols=False), (dest, False))
            self.assertEqual(before, snapshot())
            self.assertFalse((dest/'other.txt').exists())
            self.assertEqual((dest/'crash-delta.log').read_bytes(), crash(NEW, b'333'))
            self.assertIn('renut_100.log', (dest/'report.txt').read_text(encoding='utf-8'))
            with (rex/'rex_crash.log').open('ab') as log:
                log.write(crash(NEW, b'444'))
            next_dest, fresh = archive(card, target, symbols=False)
            self.assertTrue(fresh)
            self.assertEqual((next_dest/'crash-delta.log').read_bytes(), crash(NEW, b'444'))

    def test_offline_startup_and_ui_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'logs'
            card.mkdir()
            (card/'ghosts_boot.log').write_bytes(NEW+b'TU0 menu: UI polling\nTU0 menu: handled\nend\n')
            (card/'renut_028.log').write_bytes(OLD+b'game menu: frame 120 drawn\n')
            (card/'renut_029.log').write_bytes(NEW+b'[net] offline socket: bound to port 1000\n'
                                                b'game menu: frame 1 drawn\nend\n')
            dest, _ = archive(card, Path(tmp)/'runs', symbols=False)
            report = (dest/'report.txt').read_text(encoding='utf-8')
            for marker in ('UI polling', 'TU0 menu: handled', 'bound to port 1000', 'frame 1 drawn'):
                self.assertIn(marker, report)
            self.assertNotIn('frame 120 drawn', report)

    def test_late_progress_reaches_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'logs'
            card.mkdir()
            pace = b'TU0 pace: t=65 enter=42 return=41 ack=41 texture=39 draw=78 delta=0 elapsed_ms=5012 reads=212'
            (card/'ghosts_boot.log').write_bytes(NEW + pace + b'\nend\n')
            dest, _ = archive(card, Path(tmp)/'runs', symbols=False)
            self.assertIn(pace, (dest/'report.txt').read_bytes())

    def test_material_and_draw_use_the_same_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'logs'
            card.mkdir()
            (card/'ghosts_boot.log').write_bytes(NEW+b'TU0 input: pass vs=10203040 streams=0001 binding=9\n')
            (card/'renut_029.log').write_bytes(NEW+b'info TU0 draw input: vs=10203040 binding=9 streams=0001\n'
                                               b'info missing-input stream on vertex buffer 15 (streams used 0001)\nend\n')
            (card/'renut_030.log').write_bytes(OLD+b'info TU0 draw input: vs=ffffffff streams=0000\n')
            dest, _ = archive(card, Path(tmp)/'runs', symbols=False)
            report = (dest/'report.txt').read_text(encoding='utf-8')
            self.assertIn('TU0 input: pass vs=10203040', report)
            self.assertIn('TU0 draw input: vs=10203040 binding=9 streams=0001', report)
            self.assertIn('streams used 0001', report)
            self.assertNotIn('vs=ffffffff', report)

    def test_render_list_and_swap_status_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)/'logs'
            card.mkdir()
            stages = ('TU0 lists: begin', 'TU0 render: indexed recorded', 'TU0 lists: ready',
                      'TU0 lists: run queued', 'TU0 swap: host=empty ack=1',
                      'TU0 input: pass streams=0001', 'TU0 render: resolve queued',
                      'TU0 swap: host=texture ack=1')
            stamp = b'Ghosts RU TU0 Switch diagnostic 333333333333 boot-15\n'
            (card/'ghosts_boot.log').write_bytes(stamp+('\n'.join(stages)+'\nend\n').encode())
            dest, _ = archive(card, Path(tmp)/'runs', symbols=False)
            lines = (dest/'report.txt').read_text(encoding='utf-8').splitlines()
            self.assertEqual(tuple(line for line in lines if line in stages), stages)

    def test_profiler_only_from_this_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)
            marker = b'[TU0 session] '+NEW.strip()+b' 000000000000002a\n'
            stale = marker.replace(b'002a\n', b'001a\n')
            (card/'ghosts_boot.log').write_bytes(NEW+marker+b'TU0 stage: main-loop 823C8D60 enter\n')
            profiler = card/'banjo_profiler.log'
            profiler.write_bytes(stale+b'[stall]   prior; pc +0x999\n')
            self.assertNotIn(profiler.name, read_session(card)[1])
            current = (b'[stall] boot wait 1 at 8 s, no guest frame; module base 0xDEAD\n'
                       b'[stall]   main; pc +0x1af lr +0x002; frames +0x1af; stack +0x2a 0xa\n')
            with profiler.open('ab') as log:
                log.write(marker+current+stale+b'[stall]   next; pc +0x333\n')
            data = read_session(card)[1][profiler.name]
            self.assertNotIn(b'prior', data)
            self.assertNotIn(b'next', data)
            lines, offsets = stalled_threads(data)
            self.assertEqual(len(lines), 2)
            self.assertEqual(offsets, [0x1af, 2, 0x2a])

    def test_scene_window_uses_current_tick(self):
        import contextlib
        import io
        from ghosts_frame_report import summarize
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp)
            marker = b'[TU0 session] '+NEW.strip()+b' 000000000000002a\n'
            stale = marker.replace(b'002a\n', b'001a\n')
            log = card/'ghosts_boot.log'
            log.write_bytes(NEW+marker+b'TU0 pace: t=5 ack=1 draw=10 elapsed_ms=5000\n'
                            b'TU0 pace: t=10 ack=6 draw=2300 elapsed_ms=5000\n')
            scene = b'[stall] TU0 scene 1 at 10 s\n'
            (card/'banjo_profiler.log').write_bytes(stale+scene+marker+scene+stale+scene)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                summarize(log)
            self.assertIn('Scene snapshots 1\n', out.getvalue())
            self.assertEqual(stalled_threads(scene)[0], [scene.decode().strip()])

    def test_scene_stacks_exclude_loads_and_unwound_data(self):
        from ghosts_scene_profile import records
        sample = (b'[stall]   Worker2 (F8000011): paused, 1.0 ms of CPU since the last look; '
                  b'pc +0x10 lr +0x20; frames +0x30; stack +0x88\n')
        rows = list(records(sample+b'[stall] TU0 scene 2 at 356 s, draws=1000 swaps=2\n'+sample+
                            b'[stall] boot wait 8 at 400 s\n'+sample))
        self.assertEqual(rows, [(356, 'Worker2', 1., [16, 32, 48])])

    def test_early_failure_does_not_pick_previous_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'ghosts_boot.log').write_bytes(NEW)
            (folder/'renut_024.log').write_bytes(OLD)
            self.assertEqual(read_session(folder), (version(NEW), {'ghosts_boot.log': NEW}))
            (folder/'ghosts_boot.log').write_bytes(b'main')
            with self.assertRaises(ValueError):
                read_session(folder)
