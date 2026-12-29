import csv

import pytest

from detective import solve, stage
from detective.crime import DIMENSIONS, LEAVES, WINDOW
from detective.csv_input import solve_csv


def write(path, case):
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["period", *DIMENSIONS, "sessions", "orders"])
        for i, leaf in enumerate(LEAVES):
            for day in range(2 * WINDOW):
                out.writerow(["after" if day >= WINDOW else "before", *leaf, case.sessions[i, day], case.orders[i, day]])


@pytest.mark.parametrize("seed", range(5))
def test_csv_gives_the_same_answer_as_the_simulator(tmp_path, seed):
    case = stage(seed)
    write(tmp_path / "case.csv", case)
    ours, theirs = solve_csv(tmp_path / "case.csv"), solve(case)
    assert (ours and (ours.segment, ours.motive)) == (theirs and (theirs.segment, theirs.motive))


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("period,sessions\n", "missing column"),
        ("period,region,sessions,orders\nlater,US,1,1\n", "line 2"),
        ("period,region,sessions,orders\nbefore,US,1,1\n", "three distinct"),
    ],
)
def test_bad_files_get_a_clear_error(tmp_path, text, message):
    (tmp_path / "bad.csv").write_text(text)
    with pytest.raises(ValueError, match=message):
        solve_csv(tmp_path / "bad.csv")
