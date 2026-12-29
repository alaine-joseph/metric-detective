import argparse

from .crime import WINDOW, stage
from .solve import solve


def name(segment) -> str:
    return " + ".join(value for _, value in segment)


parser = argparse.ArgumentParser(prog="detective", description="Open a synthetic case file.")
parser.add_argument("case", nargs="?", type=int, default=7, help="case number (any integer >= 0)")
parser.add_argument("--innocent", action="store_true", help="stage a period where nothing happened")
args = parser.parse_args()

case = stage(args.case, guilty=not args.innocent)
before, after = case.orders[:, :WINDOW].sum(), case.orders[:, WINDOW:].sum()
answer = solve(case)
print(f"CASE FILE #{args.case}\n{'-' * 48}")
print(f"The scene     orders went from {before:,} to {after:,} ({after / before - 1:+.1%})")
if answer is None:
    print("The verdict   not enough evidence to accuse anyone")
else:
    print(f"The culprit   {name(answer.segment)}")
    print(f"The motive    {answer.motive} fell {-answer.change:.0%} relative to everyone else" if answer.change < 0
          else f"The motive    {answer.motive} rose {answer.change:.0%} relative to everyone else")
    print(f"The evidence  {answer.evidence:.1f} (9 is needed to accuse)")
print(f"{'-' * 48}\nThe truth     {name(case.culprit) + ', ' + case.motive if case.culprit else 'nobody did it'}")
