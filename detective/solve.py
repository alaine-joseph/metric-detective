"""Solve the case with a likelihood-ratio scan.

For each suspect segment, compare two stories about the "after" period:
  A. everything moved by the same factor
  B. the suspect moved by one factor and everybody else by another
The best suspect is the one for which story B explains the data best.
Because the rest of the business gets its own factor, a segment that is merely
large, or merely overlaps the culprit, does not look guilty.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .crime import WINDOW, Case, Segment, mask, segments

SUSPECTS = segments()
MASKS = np.array([mask(s) for s in SUSPECTS])


@dataclass(frozen=True)
class Suspect:
    segment: Segment
    motive: str
    change: float  # relative to how the rest of the business moved
    evidence: float  # log-likelihood gain, corrected for noise


def _totals(case: Case) -> tuple[np.ndarray, ...]:
    return (
        case.sessions[:, :WINDOW].sum(1).astype(float),
        case.sessions[:, WINDOW:].sum(1).astype(float),
        case.orders[:, :WINDOW].sum(1).astype(float),
        case.orders[:, WINDOW:].sum(1).astype(float),
    )


def _scan(before: np.ndarray, after: np.ndarray, exposure: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Score every suspect at once. Returns (evidence, relative change)."""
    # Story A: the "before" picture, scaled so its total matches "after".
    base = before * exposure
    base *= after.sum() / base.sum()

    inside, inside_base = MASKS @ after, MASKS @ base
    outside, outside_base = after.sum() - inside, base.sum() - inside_base
    ratio_in = (inside + 0.5) / (inside_base + 0.5)
    ratio_out = (outside + 0.5) / (outside_base + 0.5)
    gain = inside * np.log(ratio_in) + outside * np.log(ratio_out)

    # Real data is noisier than Poisson. Measure how much from what the best story
    # leaves unexplained, and discount the evidence by that factor.
    best = int(np.argmax(gain))
    fitted = base * np.where(MASKS[best], ratio_in[best], ratio_out[best])
    noise = max(1.0, float(((after - fitted) ** 2 / np.maximum(fitted, 1)).sum() / (len(after) - 2)))
    return gain / noise, ratio_in / ratio_out - 1


def solve(case: Case, threshold: float = 9.0) -> Suspect | None:
    """Name the culprit, or return None when the evidence would not hold up."""
    s0, s1, o0, o1 = _totals(case)
    ones = np.ones_like(s0)
    candidates = []
    for motive, before, after, exposure in (
        ("traffic", s0, s1, ones),
        ("conversion", o0, o1, s1 / np.maximum(s0, 1)),
    ):
        gain, change = _scan(before, after, exposure)
        i = int(np.argmax(gain))
        candidates.append(Suspect(SUSPECTS[i], motive, float(change[i]), float(gain[i])))
    top = max(candidates, key=lambda s: s.evidence)
    return top if top.evidence >= threshold else None


def naive(case: Case) -> Segment:
    """What a dashboard invites you to do: blame the segment with the biggest % drop in orders."""
    _, _, before, after = _totals(case)
    drop = (MASKS @ after) / np.maximum(MASKS @ before, 1)
    return SUSPECTS[int(np.argmin(drop))]
