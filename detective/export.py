"""Write the cases for the browser game: `python -m detective.export`."""

import json
from pathlib import Path

import numpy as np

from .crime import DIMENSIONS, WINDOW, mask, stage
from .solve import solve

# Ten cases, in order, not picked for flattering answers. Every fifth is innocent.
SEEDS = range(20_000, 20_010)


def label(segment) -> list[str]:
    return [value for _, value in segment]


def export() -> list[dict]:
    out = []
    for i, seed in enumerate(SEEDS):
        case = stage(seed, guilty=i % 5 != 4)
        answer = solve(case)
        rows = []
        for dimension, values in DIMENSIONS.items():
            for value in values:
                m = mask(((dimension, value),))
                s0, s1 = (case.sessions[m][:, w].sum() for w in (np.s_[:WINDOW], np.s_[WINDOW:]))
                o0, o1 = (case.orders[m][:, w].sum() for w in (np.s_[:WINDOW], np.s_[WINDOW:]))
                rows.append([dimension, value, round(float(s1 / s0 - 1), 4), round(float((o1 / s1) / (o0 / s0) - 1), 4)])
        out.append({
            "id": seed,
            "daily": case.orders.sum(0).tolist(),
            "rows": rows,
            "truth": label(case.culprit) if case.culprit else [],
            "motive": case.motive,
            "answer": label(answer.segment) if answer else [],
        })
    return out


if __name__ == "__main__":
    Path("docs/cases.js").write_text(f"const CASES = {json.dumps(export())};\n")
