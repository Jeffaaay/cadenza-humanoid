import io
import unittest

import numpy as np

from score_trace import score, score_trace


def grade(signal, targets, **kwargs):
    stroke = np.zeros((len(signal), 88))
    stroke[:, 31] = signal
    return score(stroke, 52, targets, np.ones(len(signal), dtype=bool), **kwargs)


class FixedKeyScoring(unittest.TestCase):
    def test_hysteresis_and_one_based_timestamps(self):
        result = grade([.89, .90, .50, .92, .20, .19], [(2, 6)])
        self.assertEqual(result["events"], [[2, 52, 6]])
        self.assertTrue(result["notes_ok"])
        self.assertIsNone(result["contact_ok"])

    def test_each_target_and_trigger_is_used_once(self):
        result = grade([1, 0, 0, 0], [(1, 2), (3, 4)])
        self.assertEqual((result["matched"], result["missing"]), (1, 1))
        self.assertFalse(result["notes_ok"])
        result = grade([1, 0, 1], [(1, 2)])
        self.assertEqual((result["extra"], result["held"]), (1, 1))
        self.assertFalse(result["notes_ok"])

    def test_silent_and_unreleased(self):
        silent = grade([0, 0], [(1, 2)])
        self.assertEqual(silent["missing"], 1)
        self.assertIsNone(silent["max_on_ms"])
        held = grade([1, 1], [(1, 2)])
        self.assertEqual(held["events"], [[1, 52, None]])
        self.assertIsNone(held["max_off_ms"])
        self.assertFalse(held["notes_ok"])

    def test_simultaneous_keys_release_independently(self):
        stroke = np.zeros((4, 88))
        stroke[:3, 0] = 1
        stroke[:2, 87] = 1
        result = score(stroke, 108, [(1, 3)], [True] * 4)
        self.assertEqual(result["events"], [[1, 21, 4], [1, 108, 3]])
        self.assertEqual(result["extra"], 1)
        self.assertFalse(result["notes_ok"])

    def test_open_matching_window_and_skipped_beats(self):
        for delta in (-400, -399, 399, 400):
            with self.subTest(delta=delta):
                result = grade([0] * (400 + delta) + [1, 0] + [0] * 400, [(401, 402)])
                self.assertEqual(result["matched"], int(abs(delta) < 400))
        late = grade([0] * 400 + [1, 0], [(1, 2), (401, 402)])
        self.assertEqual((late["missing"], late["max_on_ms"]), (1, 0))
        early = grade([1, 0] + [0] * 398 + [1, 0], [(401, 402)])
        self.assertEqual((early["extra"], early["max_on_ms"]), (1, 0))

    def test_timing_limits_are_inclusive(self):
        self.assertTrue(grade([0] * 50 + [1, 0], [(1, 2)])["notes_ok"])
        self.assertFalse(grade([0] * 51 + [1, 0], [(1, 2)])["notes_ok"])
        self.assertTrue(grade([1] * 101 + [0], [(1, 2)])["notes_ok"])
        self.assertFalse(grade([1] * 102 + [0], [(1, 2)])["notes_ok"])

    def test_contact_window_and_other_contacts(self):
        stroke = np.zeros((73, 88))
        stroke[71, 31] = 1
        for tick in (1, 2, 72, 73):
            contact = np.arange(1, 74) == tick
            result = score(stroke, 52, [(72, 73)], contact, 0)
            self.assertEqual(result["contact_ok"], tick in (2, 72))
        other = grade([1, 0], [(1, 2)], unexpected_count=1)
        self.assertTrue(other["notes_ok"])
        self.assertFalse(other["contact_ok"])

    def test_trace_archive(self):
        archive = io.BytesIO()
        stroke = np.zeros((4, 88))
        stroke[::2, 31] = 1
        np.savez_compressed(archive, stroke=stroke, targets=[[1, 2], [3, 4]],
                            tip_contact=[True, False, True, False])
        archive.seek(0)
        result = score_trace(archive, 52, 0)
        self.assertTrue(result["notes_ok"] and result["contact_ok"])
        self.assertEqual(result["matched"], 2)

    def test_invalid_inputs(self):
        valid = [np.zeros((4, 88)), 52, [(1, 2)], [True] * 4, 0]
        for index, value in [(0, np.zeros((4, 87))), (0, np.full((4, 88), np.nan)),
                             (1, 109), (2, []), (2, [(3, 4), (1, 2)]), (2, [(1, 1)]),
                             (3, [True]), (3, [1] * 4), (4, -1)]:
            with self.subTest(index=index), self.assertRaises(ValueError):
                args = valid.copy()
                args[index] = value
                score(*args)


if __name__ == "__main__":
    unittest.main()
