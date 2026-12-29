"""Stage a crime: synthetic shop traffic with one hidden culprit (or none)."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

DIMENSIONS = {
    "region": ["India", "Europe", "US", "Brazil"],
    "device": ["mobile", "desktop", "tablet"],
    "channel": ["search", "email", "social", "direct"],
}
LEAVES = list(product(*DIMENSIONS.values()))  # every region x device x channel combination
WINDOW = 14  # days before, days after

Segment = tuple[tuple[str, str], ...]  # (("region", "India"), ("device", "mobile"))


@dataclass
class Case:
    sessions: np.ndarray  # leaf x day
    orders: np.ndarray  # leaf x day
    culprit: Segment | None
    motive: str | None  # "traffic" or "conversion"
    severity: float  # fraction lost inside the culprit segment


def mask(segment: Segment) -> np.ndarray:
    position = {name: i for i, name in enumerate(DIMENSIONS)}
    return np.array([all(leaf[position[d]] == v for d, v in segment) for leaf in LEAVES])


def segments() -> list[Segment]:
    """Every single value and every pair of values from two dimensions."""
    singles = [((d, v),) for d, values in DIMENSIONS.items() for v in values]
    pairs = [a + b for i, a in enumerate(singles) for b in singles[i + 1 :] if a[0][0] != b[0][0]]
    return singles + pairs


def stage(seed: int, guilty: bool = True) -> Case:
    rng = np.random.default_rng(seed)
    days = 2 * WINDOW
    size = np.ones(len(LEAVES)) * 150
    for i, values in enumerate(DIMENSIONS.values()):
        share = dict(zip(values, rng.dirichlet(np.full(len(values), 4)) * len(values)))
        size *= [share[leaf[i]] for leaf in LEAVES]
    cvr = rng.uniform(0.03, 0.12, len(LEAVES))

    weekday = 1 + 0.2 * np.sin(2 * np.pi * np.arange(days) / 7)
    traffic = size[:, None] * weekday * rng.lognormal(0, 0.10, (len(LEAVES), days))
    rate = cvr[:, None] * rng.lognormal(0, 0.10, (len(LEAVES), days))
    # A company-wide drift hits everybody, so "it went down" is not evidence by itself.
    traffic[:, WINDOW:] *= rng.uniform(0.92, 1.05)

    culprit = motive = None
    severity = 0.0
    if guilty:
        options = segments()
        culprit = options[rng.integers(len(options))]
        motive = str(rng.choice(["traffic", "conversion"]))
        severity = float(rng.uniform(0.25, 0.6))
        target = traffic if motive == "traffic" else rate
        target[mask(culprit), WINDOW:] *= 1 - severity

    sessions = rng.poisson(traffic)
    return Case(sessions, rng.binomial(sessions, np.clip(rate, 0, 1)), culprit, motive, severity)
