"""Offline regression tests for the installed RAM report reader."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
from statistics import median
import unittest


spec = importlib.util.spec_from_file_location("replay", Path(__file__).with_name("replay-installed-ram.py"))
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def sample(arm, block):
    shift = (-10 if arm == 'A' else 0) + block
    return {
        'switchUSS': 410 + shift, 'uss6': 404 + shift,
        'uss12': 402 + shift, 'uss18': 400 + shift,
        'uss24': 398 + shift, 'restUSS': 396 + shift,
        'meanRestUSS': 401.4 + shift, 'restSeconds': 30,
        'idleSamplesComplete': 1, 'restCPU': 1,
        'restParentUSS': 180, 'restTabUSS': 180 + shift,
        'restOtherUSS': 36,
        'activeSecCPU': 5, 'restSecCPU': 0.3, 'activePlusRestSecCPU': 5.3,
        'first18SecCPU': 0.2, 'tailSecCPU': 0.1,
        'backMs': 100, 'returnMs': 40, 'slowestMs': 80, 'lateMiB': 600 + shift,
        'heapWorkMs': 100, 'heapWorkMaxMs': 130,
        'decodeReadyMs': 0, 'revisitSecCPU': 0.2,
    }


def report(rows):
    lines = []
    by_arm = {a: [] for a in 'AB'}
    for index, order in enumerate(('AB','BA','BA','AB','AB','BA')):
        for arm in order:
            row = dict(rows[(index, arm)])
            lines.append(f'RESULT {arm} {json.dumps(row)}')
            by_arm[arm].append(row)
    for arm, bag in by_arm.items():
        keys = set.intersection(*(set(row) for row in bag)) - {'idleSamplesComplete'}
        values = {k: round(median(row[k] for row in bag), 4) for k in keys}
        lines.append(f'MEDIAN {arm} {json.dumps(values)}')
    keys = set.intersection(*(set(row) for row in by_arm['A']+by_arm['B'])) - {'idleSamplesComplete'}
    for key in keys:
        delta = [a[key]-b[key] for a,b in zip(by_arm['A'],by_arm['B'])]
        lines.append(f'A minus B {key} {round(median(delta),4)} lower in {sum(d<0 for d in delta)} of 6')
    lines.append('PASS installed RAM trials')
    return lines


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.rows = {(i,a):sample(a,i) for i in range(6) for a in 'AB'}

    def test_balanced_and_exact(self):
        lines = report(self.rows)
        blocks = replay.read_blocks(lines,30)
        metrics = {r[2]:r for r in replay.compare(blocks,'B')}
        self.assertEqual(metrics['meanRestUSS'][3:5], (-10,6))
        self.assertEqual(replay.verify_logged(lines,'B')[0], 12)

    def test_incomplete_optional_revisit(self):
        del self.rows[(2,'A')]['revisitSecCPU']
        lines = report(self.rows)
        blocks = replay.read_blocks(lines,30)
        with self.assertRaisesRegex(ValueError,'Incomplete revisit'):
            list(replay.compare(blocks,'B'))
        with contextlib.redirect_stdout(io.StringIO()) as output:
            metrics = list(replay.compare(blocks,'B',True))
        self.assertIn('INCOMPLETE A vs B revisitSecCPU 5 of 6',output.getvalue())
        self.assertNotIn('revisitSecCPU',{r[2] for r in metrics})
        self.assertEqual(replay.verify_logged(lines,'B')[0],12)

    def test_corrupted_report(self):
        lines = report(self.rows)
        lines = [line.replace('A minus B meanRestUSS -10.0','A minus B meanRestUSS -100.0')
                 if line.startswith('A minus B meanRestUSS ') else line for line in lines]
        with self.assertRaisesRegex(ValueError,'Incorrect paired result'):
            replay.verify_logged(lines,'B')

    def test_role_mismatch(self):
        self.rows[(0,'B')]['restTabUSS'] -= 1
        with self.assertRaisesRegex(ValueError,'Role memory does not sum'):
            replay.read_blocks(report(self.rows),30)

    def test_missing_idle_sample(self):
        del self.rows[(1,'A')]['uss12']
        with self.assertRaisesRegex(ValueError,'Unexpected or missing sample'):
            replay.read_blocks(report(self.rows),30)

    def test_missing_pass(self):
        with self.assertRaisesRegex(ValueError,'Missing PASS'):
            replay.verify_logged(report(self.rows)[:-1],'B')


if __name__ == '__main__':
    unittest.main()
