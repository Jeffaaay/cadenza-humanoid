"""Rescore a fixed-key, 1 kHz piano trace without a simulator."""

import argparse
import json

import numpy as np


def _events(stroke):
    # Each key latches independently. Sample zero is the end of millisecond one.
    events = []
    for column in np.flatnonzero((stroke >= 0.9).any(axis=0)):
        active = None
        for tick, depth in enumerate(stroke[:, column], start=1):
            if active is None and depth >= 0.9:
                active = [tick, int(column) + 21, None]
                events.append(active)
            elif active is not None and depth < 0.2:
                active[2] = tick
                active = None
    return sorted(events)


def score(stroke, key, targets, tip_contact, unexpected_count=None):
    """Score one repeated MIDI key. Other contacts require a separate observation."""
    stroke, targets, tip_contact = map(np.asarray, (stroke, targets, tip_contact))
    if stroke.ndim != 2 or stroke.shape[1] != 88 or not len(stroke):
        raise ValueError("stroke must have shape (milliseconds, 88)")
    if stroke.dtype.kind not in "iuf" or not np.isfinite(stroke).all():
        raise ValueError("expected finite real key depths")
    if not isinstance(key, (int, np.integer)) or not 21 <= key <= 108:
        raise ValueError("expected a MIDI key from 21 to 108")
    if tip_contact.shape != (len(stroke),) or tip_contact.dtype.kind != "b":
        raise ValueError("expected one boolean fingertip flag per millisecond")
    if targets.ndim != 2 or targets.shape[1] != 2 or not len(targets) or targets.dtype.kind not in "iu":
        raise ValueError("expected one or more integer onset/release pairs")
    if (np.any(targets[:, 0] < 1) or np.any(targets[:, 1] <= targets[:, 0])
            or np.any(targets[1:, 0] <= targets[:-1, 0])):
        raise ValueError("expected positive, increasing onsets with later releases")
    if unexpected_count is not None and (type(unexpected_count) is not int or unexpected_count < 0):
        raise ValueError("unexpected_count must be a nonnegative integer")

    events = _events(stroke)
    expected = iter(targets.tolist())
    target = next(expected)
    onset_errors, release_errors = [], []
    verified = 0
    for on, midi, off in events:
        if midi != key:
            continue
        # Pair in order. Neither an early event nor an expired target is reusable.
        while target is not None and on - target[0] >= 400:
            target = next(expected, None)
        if target is None:
            break
        if on - target[0] <= -400:
            continue
        onset_errors.append(abs(on - target[0]))
        if off is not None:
            release_errors.append(abs(off - target[1]))
        verified += int(tip_contact[max(0, on - 71):on].any())
        target = next(expected, None)

    matched = len(onset_errors)
    missing = len(targets) - matched
    extra = len(events) - matched
    held = sum(off is None for _, _, off in events)
    max_on = max(onset_errors, default=None)
    max_off = max(release_errors, default=None)
    notes_ok = not (missing or extra or held) and max_on <= 50 and max_off <= 100
    # The tip signal alone cannot rule out contact elsewhere on the piano.
    contact_ok = None if unexpected_count is None else verified == len(targets) and unexpected_count == 0
    return dict(matched=matched, missing=missing, extra=extra, held=held, events=events,
                max_on_ms=max_on, max_off_ms=max_off, tip_verified=verified,
                notes_ok=notes_ok, contact_ok=contact_ok)


def score_trace(path, key, unexpected_count=None):
    with np.load(path, allow_pickle=False) as trace:
        return score(trace["stroke"], key, trace["targets"], trace["tip_contact"], unexpected_count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", help="NPZ with stroke, targets and tip_contact")
    parser.add_argument("--key", type=int, required=True, help="target MIDI pitch")
    parser.add_argument("--unexpected-count", type=int, help="independently recorded other contacts")
    args = parser.parse_args()
    print(json.dumps(score_trace(args.trace, args.key, args.unexpected_count)))
