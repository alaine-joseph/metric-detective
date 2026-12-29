"""Score the detective. `python -m detective.evaluate` prints the table used in the README.

The threshold was chosen on seeds 0-499. These seeds were not used for that.
"""

from .crime import stage
from .solve import naive, solve

HELD_OUT = range(10_000, 11_000)


def evaluate(seeds=HELD_OUT) -> dict[str, float]:
    right = wrong = silent = baseline = framed = 0
    for seed in seeds:
        case = stage(seed)
        answer = solve(case)
        if answer is None:
            silent += 1
        elif (answer.segment, answer.motive) == (case.culprit, case.motive):
            right += 1
        else:
            wrong += 1
        baseline += naive(case) == case.culprit
        framed += solve(stage(seed, guilty=False)) is not None
    n = len(seeds)
    return {
        "culprit and motive correct": right / n,
        "wrong accusation": wrong / n,
        "said 'not enough evidence'": silent / n,
        "baseline: biggest % drop": baseline / n,
        "accused someone when nobody did it": framed / n,
    }


if __name__ == "__main__":
    for name, value in evaluate().items():
        print(f"{name:36} {value:.1%}")
