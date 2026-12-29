"""Solve a case from your own data: `python -m detective.csv_input orders.csv`.

The file needs a `period` column (before / after), `sessions`, `orders`, and any
number of other columns, which are treated as dimensions. Rows are summed, so
daily rows are fine as long as both periods have the same length.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from itertools import combinations

import numpy as np

from .crime import Segment
from .solve import Suspect, solve_totals

REQUIRED = {"period", "sessions", "orders"}


def solve_csv(path: str, threshold: float = 9.0) -> Suspect | None:
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        if missing := REQUIRED - set(columns):
            raise ValueError(f"missing column(s): {', '.join(sorted(missing))}")
        dimensions = [c for c in columns if c not in REQUIRED]
        leaves: dict[tuple[str, ...], list[float]] = defaultdict(lambda: [0.0] * 4)
        for line, row in enumerate(reader, 2):
            if row["period"] not in ("before", "after"):
                raise ValueError(f"line {line}: period must be before or after, got {row['period']!r}")
            offset = int(row["period"] == "after")
            leaf = leaves[tuple(row[d] for d in dimensions)]
            leaf[offset] += float(row["sessions"])
            leaf[2 + offset] += float(row["orders"])

    names = list(leaves)
    if not dimensions or len(names) < 3:
        raise ValueError("need at least one dimension and three distinct segments")
    totals = tuple(np.array(list(leaves.values())).T)
    if min(t.sum() for t in totals) <= 0:
        raise ValueError("sessions and orders must be above zero in both periods")

    singles = [((d, v),) for i, d in enumerate(dimensions) for v in sorted({n[i] for n in names})]
    suspects: list[Segment] = singles + [a + b for a, b in combinations(singles, 2) if a[0][0] != b[0][0]]
    masks = np.array([[all(n[dimensions.index(d)] == v for d, v in s) for n in names] for s in suspects])
    keep = masks.any(axis=1) & ~masks.all(axis=1)  # a segment that is everything, or nothing, is no suspect
    return solve_totals(totals, [s for s, k in zip(suspects, keep) if k], masks[keep], threshold)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m detective.csv_input FILE.csv")
    try:
        answer = solve_csv(sys.argv[1])
    except (OSError, ValueError) as err:
        sys.exit(f"cannot open the case: {err}")
    if answer is None:
        print("Not enough evidence to accuse anyone.")
    else:
        where = " + ".join(f"{d}={v}" for d, v in answer.segment)
        print(f"{where}: {answer.motive} moved {answer.change:+.0%} relative to everyone else (evidence {answer.evidence:.1f})")
