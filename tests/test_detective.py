import numpy as np

from detective import naive, solve, stage
from detective.crime import LEAVES, mask, segments
from detective.evaluate import evaluate


def test_beats_the_dashboard_reflex_and_rarely_frames_anyone():
    scores = evaluate(range(30_000, 30_200))
    assert scores["culprit and motive correct"] > scores["baseline: biggest % drop"] + 0.1
    assert scores["accused someone when nobody did it"] < 0.12


def test_same_seed_same_crime():
    assert np.array_equal(stage(3).orders, stage(3).orders)


def test_pair_segment_is_the_intersection_of_its_parts():
    pair = next(s for s in segments() if len(s) == 2)
    assert np.array_equal(mask(pair), mask(pair[:1]) & mask(pair[1:]))
    assert 0 < mask(pair).sum() < len(LEAVES)


def test_company_wide_drop_is_not_pinned_on_a_segment():
    case = stage(1, guilty=False)
    half = case.sessions.shape[1] // 2
    case.sessions[:, half:] = case.sessions[:, :half] // 2
    case.orders[:, half:] = case.orders[:, :half] // 2
    assert solve(case) is None
    assert naive(case) is not None  # the reflex always blames somebody
