# metric-detective documentation

Everything about the project: what it solves, how it works, how to use it, and where it fails. For a quick start, see the [README](README.md).

## Contents

- [The problem](#the-problem)
- [Setup](#setup)
- [The idea](#the-idea)
- [The calculation](#the-calculation)
- [Traffic or conversion](#traffic-or-conversion)
- [A worked example](#a-worked-example)
- [Choosing the threshold](#choosing-the-threshold)
- [The simulator](#the-simulator)
- [Your own data](#your-own-data)
- [Code reference](#code-reference)
- [The browser game](#the-browser-game)
- [Testing and evaluation](#testing-and-evaluation)
- [Design decisions](#design-decisions)
- [Files](#files)
- [Limits](#limits)
- [What I would add next](#what-i-would-add-next)

## The problem

Orders fell. The business has 4 regions, 3 devices and 4 channels, which gives 11 single segments and 40 pairs. Which of those 51 explains the drop, and is there really anything to explain?

Sorting by biggest percentage drop has two flaws:

- **It prefers small slices.** If mobile fell 40%, some slice of mobile fell 48% by chance and tops the list.
- **It always names someone,** even when nothing happened.

## Setup

You need Python 3.10 or newer. The only runtime dependency is NumPy.

```bash
git clone https://github.com/alaine-joseph/metric-detective
cd metric-detective
pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `python -m detective 7` | Stages case 7 and solves it. Any whole number from 0 works |
| `python -m detective 7 --innocent` | The same, with no culprit |
| `python -m detective.evaluate` | Scores 1,000 crimes and 1,000 innocent periods |
| `python -m detective.csv_input FILE.csv` | Solves a case from your own data |
| `python -m detective.export` | Rebuilds the cases for the browser game |
| `pytest -q` | Runs the tests |

## The idea

For each suspect, compare two explanations of the "after" period:

- **A:** everything moved by the same factor.
- **B:** the suspect moved by one factor, and everyone else by another.

Then ask how much better B fits. The true culprit gives the best fit, because both groups become consistent inside. A segment that is too broad mixes affected and unaffected traffic. One that is too narrow leaves affected traffic in the "everyone else" group.

## The calculation

The code is `_scan` in `detective/solve.py`. Data is first summed per leaf, which is one region, device and channel combination. There are 48 leaves.

1. **Baseline.** Scale the "before" counts so their total matches "after". This is explanation A, and it removes any company-wide movement.
2. **Ratios.** For each suspect, divide actual by baseline, inside and outside the segment.
3. **Gain.** `inside × log(ratio_in) + outside × log(ratio_out)`. This is the log-likelihood ratio for counts that follow a Poisson distribution, the standard model for counting events.
4. **Noise.** Real data varies more than Poisson predicts. Measure how much variation the best explanation leaves over, and divide the gain by it.

The result is the **evidence**. The suspect with the most evidence is accused if it reaches 9.

## Traffic or conversion

Orders can fall because fewer people came, or because fewer of them bought. The scan runs twice:

- **Traffic:** sessions after, against sessions before.
- **Conversion:** orders after, against orders before multiplied by each leaf's change in sessions. That multiplication removes the traffic effect, so only conversion remains.

The scan with more evidence gives the motive.

## A worked example

`python -m detective 7`. The hidden truth is that desktop + search lost 56% of its traffic.

| | Sessions before | Sessions after | Change |
|---|---|---|---|
| desktop + search | 18,474 | 8,424 | −54% |
| everyone else | 82,096 | 86,055 | +5% |

The strongest traffic suspects:

| Suspect | Evidence |
|---|---|
| desktop + search | 537.2 |
| search | 135.8 |
| desktop | 104.7 |
| India + search | 34.5 |

Search and desktop look suspicious because each contains the culprit, but they fit far worse. The best conversion suspect scores 6.6, below the threshold, so the motive is traffic.

## Choosing the threshold

A lower threshold solves more cases and frames more innocent segments. The value 9 was chosen on seeds 0 to 499, where about 5% of innocent periods scored higher. The published results use seeds 10,000 to 10,999, which played no part in that choice.

An earlier version accused someone in far too many innocent periods. It treated the "before" counts as exact, when they are noisy too. Measuring the noise from the data fixed that. The cost was a few more real cases answered with "not enough evidence".

## The simulator

`detective/crime.py` stages each case from a seed: random segment sizes, a weekly pattern, daily noise, a company-wide drift between −8% and +5%, and one culprit losing 25% to 60%. The same seed always gives the same case. Knowing the truth is what makes accuracy measurable, since real incidents rarely come with a confirmed cause.

## Your own data

`python -m detective.csv_input orders.csv` accepts any dimensions and shares the solver with the simulator. A test checks that both give the same answer. The threshold was tuned on simulated data, so check it against a few incidents you already understand.

The file looks like this:

```csv
period,region,device,sessions,orders
before,India,mobile,1200,60
before,India,desktop,800,56
before,US,mobile,900,54
after,India,mobile,1180,31
after,India,desktop,810,57
after,US,mobile,905,55
```

- `period` must be `before` or `after`. Both should cover the same number of days and the same weekdays.
- Every column except `period`, `sessions` and `orders` is a dimension.
- Rows with the same dimensions are added together, so daily rows are fine.
- You need at least three distinct combinations. With very few, there is little to compare against, so expect "not enough evidence" more often.
- Mistakes such as a missing column or an unknown period stop with a message that names the problem.

## Code reference

### `detective/crime.py`

| Name | Description |
|---|---|
| `DIMENSIONS`, `LEAVES`, `WINDOW` | The segments, their 48 combinations, and 14 days per period |
| `Case` | One case: `sessions` and `orders` (leaf by day), plus the hidden `culprit`, `motive` and `severity` |
| `mask` | Marks which leaves belong to a segment |
| `segments` | Lists all 11 single segments and 40 pairs |
| `stage` | Builds a case from a seed. `guilty=False` leaves out the culprit |

A segment is a tuple of `(dimension, value)` pairs, such as `(("device", "desktop"), ("channel", "search"))`.

### `detective/solve.py`

| Name | Description |
|---|---|
| `Suspect` | The answer: `segment`, `motive`, `change` relative to everyone else, and `evidence` |
| `_totals` | Sums sessions and orders per leaf, before and after |
| `_scan` | Scores every suspect at once and returns evidence and change |
| `solve_totals` | Runs both scans and applies the threshold. Works with any dimensions |
| `solve` | `solve_totals` for a simulated `Case` |
| `naive` | The baseline: the segment with the biggest percentage drop in orders |

`_scan` holds all suspects in one matrix, so scoring them is a matrix multiplication and not a loop. It adds 0.5 to counts before dividing, which avoids division by zero in empty segments.

### Other modules

| Name | Description |
|---|---|
| `evaluate` in `evaluate.py` | Returns the five rates in the README for a range of seeds |
| `solve_csv` in `csv_input.py` | Reads and checks a file, builds its segments and solves it |
| `export`, `label` in `export.py` | Build the data for the game |
| `name` in `__main__.py` | Formats a segment for printing |

## The browser game

`docs/index.html` is plain HTML, CSS and JavaScript with no libraries. `docs/cases.js` holds ten cases as data:

| Field | Contents |
|---|---|
| `id` | The seed |
| `daily` | Orders per day for 28 days |
| `rows` | Dimension, value, change in traffic, change in conversion |
| `truth`, `motive` | The real culprit, or an empty list |
| `answer` | What the algorithm said |

The cases use seeds 20,000 to 20,009 in order. They were not chosen to flatter the algorithm. Every fifth case is innocent. Players see single segments only, so spotting a guilty pair means noticing two values that look bad together.

## Testing and evaluation

| Measure | Result |
|---|---|
| Culprit and motive both correct | 93.0% |
| Not enough evidence | 6.6% |
| Wrong accusation | 0.4% |
| Accused someone in an innocent period | 3.6% |
| Baseline, culprit correct | 75.4% |

The baseline is judged only on the culprit, because it does not name a motive. The tests use a third set of seeds. They check that the solver clearly beats the baseline, rarely frames anyone, ignores a company-wide drop, repeats exactly for the same seed, and agrees with the CSV reader. GitHub Actions runs the linter and tests on every push and pull request.

## Design decisions

| Decision | Alternative | Reason |
|---|---|---|
| Compare two explanations | Rank by percentage drop | Accounts for segment size and overlap |
| A statistical test | A trained classifier | Needs no labelled incidents, and every score can be explained |
| Allow "not enough evidence" | Always name the top suspect | A false accusation wastes a team's day |
| Separate traffic and conversion | Scan orders only | They lead to different teams and fixes |
| Stop at pairs | Search deeper combinations | More suspects mean more false alarms and less data in each |

## Files

| Path | Contents |
|---|---|
| `detective/crime.py` | Simulator, segments and leaves |
| `detective/solve.py` | The scan, the decision and the baseline |
| `detective/evaluate.py` | Held-out scoring |
| `detective/csv_input.py` | Real data |
| `detective/export.py` | Writes the ten cases for the game |
| `docs/` | The [browser game](https://alaine-joseph.github.io/metric-detective/) |

The game shows answers calculated in advance by the Python code. After changing the solver, run `python -m detective.export`.

## Limits

- **One culprit.** With two causes, it names the stronger one.
- **Pairs at most.** A cause such as India + mobile + email would be reported as a broader segment, or not at all.
- **Easy conditions.** The simulator follows assumptions close to the solver's own, so real accuracy will be lower than 93%.
- **Where, not why.** It cannot say that a broken checkout page caused the drop.

## What I would add next

1. Repeat the scan after removing the first culprit, to find a second.
2. Compare against several past periods, so holidays and seasons do not look like crimes.
3. Test on real incidents with known causes.
