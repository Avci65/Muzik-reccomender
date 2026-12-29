"""Checks for the optional demo catalogue (scripts/build_demo_catalog.py)."""

import numpy as np

from scripts.build_demo_catalog import pick_tracks, to_int8


def test_to_int8_restores_each_row_within_half_a_step():
    rows = np.array([[0.5, -1.0, 0.25], [0.0, 0.0, 0.0], [40.0, 10.0, -20.0]])
    packed, scale = to_int8(rows, axis=1)
    assert packed.dtype == np.int8
    assert np.all(np.abs(packed * scale[:, None] - rows) <= scale[:, None] / 2 + 1e-6)


def test_to_int8_can_scale_columns():
    rows = np.array([[1.0, 100.0], [-2.0, 40.0]])
    packed, scale = to_int8(rows, axis=0)
    assert packed.tolist() == [[64, 127], [-127, 51]]
    assert np.allclose(scale, [2 / 127, 100 / 127])


def test_pick_tracks_keeps_history_tracks_and_sorts_by_id():
    listeners = np.array([5, 1, 9, 3])
    ids = np.array(["d", "c", "b", "a"])
    chosen = pick_tracks(listeners, [np.array([1])], ids, 2)
    assert chosen.tolist() == [2, 1, 0]  # ids b, c, d; track 1 is there only because it is in a history
