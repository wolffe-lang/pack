#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('pty_rows', Path(__file__).with_name('pty_rows.py'))
rows = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rows)


class DirectionalDiagnostics(unittest.TestCase):
    def exercise(self, failure):
        class Session:
            def __init__(self, *args):
                self.out = b'partial pty bytes'
                self.err = b'partial stderr'
                self.pid = None
                self.job = None
                if failure == 'constructor':
                    raise OSError('constructor broke')

            def type(self, data, **kwargs):
                if failure == 'input' and data != b'q':
                    raise OSError('input broke')
                if failure == 'quit' and data == b'q':
                    raise OSError('quit broke')

            def finish(self):
                if failure == 'finish':
                    raise RuntimeError('finish broke')

        with tempfile.TemporaryDirectory() as root:
            class Ctx:
                ROOT = root
                env_for = staticmethod(lambda: {})
                common_checks = staticmethod(lambda s, status, problems: None)
            Ctx.Session = Session
            with self.assertRaises((OSError, RuntimeError)):
                rows.row_directional_chords('/not/used', Ctx)
            folder = Path(root) / 'target/pty/directional-chords'
            metadata = list(folder.glob('*.json'))
            self.assertEqual(len(metadata), 1)
            info = json.loads(metadata[0].read_text())
            self.assertEqual((info['session'], info['tier'], info['case'], info['stage']),
                             (1, 'rich', 'N', failure))
            self.assertGreaterEqual(info['elapsed_seconds'], 0)
            self.assertEqual(metadata[0].with_suffix('.bin').read_bytes(), b'partial pty bytes')
            self.assertEqual(metadata[0].with_suffix('.err').read_bytes(), b'partial stderr')
            self.assertIn('broke', metadata[0].with_suffix('.traceback').read_text())
            self.assertIn('pid', info['child'])

    def test_constructor(self): self.exercise('constructor')
    def test_input(self): self.exercise('input')
    def test_quit(self): self.exercise('quit')
    def test_finish(self): self.exercise('finish')


if __name__ == '__main__':
    unittest.main()
