#!/usr/bin/env python3
"""The directional-chords row against a scripted game, so no build is needed.

`Game` keeps the two rules of pack's loop that the row depends on: a late
frame steps every tick that fell due and draws once (the engine's clock), and
under `--trace` each tick prints a line and the frame that carries a key names
the tick it drew.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('pty_rows', Path(__file__).with_name('pty_rows.py'))
rows = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rows)

TICK_S = 1 / 30
ARROWS = {b'\x1b[A': (0, 1), b'\x1b[B': (0, -1), b'\x1b[C': (1, 0), b'\x1b[D': (-1, 0)}
NAMES = {(0, 1): 'N', (1, 1): 'NE', (1, 0): 'E', (1, -1): 'SE',
         (0, -1): 'S', (-1, -1): 'SW', (-1, 0): 'W', (-1, 1): 'NW'}


def games(plan):
    """A Session class whose Nth session (1 first) runs under plan(N):
    late (ticks fallen due beside the leap's), label (what is drawn, None the
    right one), aim (what the simulation takes, None the right one), fail (the
    call that raises)."""
    class Game:
        started = 0

        def __init__(self, argv, *_):
            Game.started += 1
            self.plan = dict(late=0, label=None, aim=None, fail=None)
            self.plan.update(plan(Game.started))
            self.out, self.err = b'partial pty bytes', b'partial stderr\n'
            self.pid = self.job = self.status = None
            self.trace = '--trace' in argv
            self.tick = self.frames = 0
            self.keys = b''
            if self.plan['fail'] == 'constructor':
                raise OSError('constructor broke')

        def type(self, data, settle=0.08):
            if self.plan['fail'] == ('quit' if data == b'q' else 'input'):
                raise OSError(self.plan['fail'] + ' broke')
            self.keys += data
            self.pump(settle)

        def pump(self, seconds):
            for _ in range(max(1, round(seconds / TICK_S))):
                self.frame()

        def frame(self):
            keys, self.keys = self.keys, b''
            aim, leap = (0, 0), b' ' in keys
            for arrow, (x, y) in ARROWS.items():
                if arrow in keys:
                    aim = (aim[0] + x, aim[1] + y)
            aim = self.plan['aim'] or (aim if aim != (0, 0) else (0, 1))
            due = 1 + (self.plan['late'] if leap else 0)
            for n in range(due):
                self.tick += 1
                if self.trace:
                    tell = leap and n == 0
                    self.err += b'trace tick %d in 0 keys %d aim_x %d aim_y %d tell %d\n' % (
                        self.tick, bool(keys) and n == 0, *(aim if tell else (0, 0)), tell)
            self.frames += 1
            if leap and due == 1:
                label = self.plan['label']
                self.out += b'\x1b[3;1H' + (('Leap ' + NAMES[aim]) if label is None else label).encode() + b'\x1b[0m'
            if keys and self.trace:
                self.err += b'trace frame %d tick %d carries_key inner_us 0 wall_us 0\n' % (self.frames, self.tick)

        def finish(self):
            if self.plan['fail'] == 'finish':
                raise RuntimeError('finish broke')
            self.status = 0

    return Game


def context(root, game):
    class Ctx:
        ROOT = root
        Session = game
        env_for = staticmethod(lambda: {})
        common_checks = staticmethod(lambda s, status, problems: None)
    return Ctx


class DirectionalDiagnostics(unittest.TestCase):
    def exercise(self, failure):
        with tempfile.TemporaryDirectory() as root:
            ctx = context(root, games(lambda n: {'fail': failure}))
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises((OSError, RuntimeError)):
                rows.row_directional_chords('/not/used', ctx)
            folder = Path(root) / 'target/pty/directional-chords'
            metadata = list(folder.glob('*.json'))
            self.assertEqual(len(metadata), 1)
            info = json.loads(metadata[0].read_text())
            self.assertEqual((info['session'], info['tier'], info['case'], info['stage']),
                             (1, 'rich', 'N', failure))
            self.assertGreaterEqual(info['elapsed_seconds'], 0)
            self.assertTrue(metadata[0].with_suffix('.bin').read_bytes().startswith(b'partial pty bytes'))
            self.assertTrue(metadata[0].with_suffix('.err').read_bytes().startswith(b'partial stderr'))
            self.assertIn('broke', metadata[0].with_suffix('.traceback').read_text())
            self.assertIn('pid', info['child'])

    def test_constructor(self): self.exercise('constructor')
    def test_input(self): self.exercise('input')
    def test_quit(self): self.exercise('quit')
    def test_finish(self): self.exercise('finish')


class DrawnLabel(unittest.TestCase):
    """The label is on screen for one tick, and a late frame drops drawings,
    never ticks: so it is owed only when its tick was drawn."""

    def drive(self, plan):
        game = games(plan)
        with tempfile.TemporaryDirectory() as root, contextlib.redirect_stderr(io.StringIO()):
            _, problems = rows.row_directional_chords('/not/used', context(root, game))
            kept = len(list(Path(root).glob('target/pty/directional-chords/*.json')))
        return problems, game.started, kept

    def test_every_aim_drawn_on_time(self):
        self.assertEqual(self.drive(lambda n: {}), ([], 18, 0))

    def test_a_dropped_drawing_is_driven_again(self):
        # Session 9 is rich NW: the leap's tick and two more fall due at once.
        self.assertEqual(self.drive(lambda n: {'late': 2} if n == 9 else {}), ([], 19, 0))

    def test_a_drawn_tick_without_its_label_fails_and_is_not_driven_again(self):
        problems, started, kept = self.drive(lambda n: {'label': ''} if n == 9 else {})
        self.assertEqual((len(problems), started, kept), (1, 18, 1), problems)
        self.assertRegex(problems[0], r'^rich NW: tick \d+ was drawn without "Leap NW"')

    def test_a_wrong_label_fails(self):
        problems, started, _ = self.drive(lambda n: {'label': 'Leap SE'} if n == 9 else {})
        self.assertEqual(started, 18)
        self.assertTrue(any('"Leap SE"' in p for p in problems), problems)

    def test_a_wrong_aim_fails_even_when_its_drawing_was_dropped(self):
        problems, started, _ = self.drive(lambda n: {'late': 2, 'aim': (1, 1)} if n == 9 else {})
        self.assertEqual((len(problems), started), (1, 18), problems)
        self.assertIn('the game aims 1,1', problems[0])

    def test_a_label_never_drawn_fails_by_its_own_name(self):
        problems, started, _ = self.drive(lambda n: {'late': 2})
        self.assertEqual((len(problems), started), (18, 18 * rows.AIM_ATTEMPTS), problems[:2])
        self.assertTrue(all('SCHEDULE' in p for p in problems), problems[:2])


if __name__ == '__main__':
    unittest.main()
