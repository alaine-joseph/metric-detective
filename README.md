# metric-detective

**Orders dropped. Who did it?**

```
CASE FILE #7
------------------------------------------------
The scene     orders went from 7,350 to 6,860 (-6.7%)
The culprit   desktop + search
The motive    traffic fell 56% relative to everyone else
The evidence  537.2 (9 is needed to accuse)
------------------------------------------------
The truth     desktop + search, traffic
```

When a KPI moves, the usual reflex is to sort a dashboard by biggest drop and blame the top row. That often names a segment that only overlaps with the real cause. metric-detective tests every segment and pair of segments, and stays silent when the evidence is weak.

## Play against it

`docs/index.html` is a browser game with ten cases. Clone the repo and open the file, make your accusation, then compare it with the algorithm's.

## Run it

```bash
pip install -e .
python -m detective 7
python -m detective 7 --innocent
python -m detective.evaluate
```

## Use your own data

```bash
python -m detective.csv_input orders.csv
```

The file needs `period` (`before` or `after`), `sessions` and `orders`. Every other column is treated as a dimension. Use two periods of equal length that cover the same weekdays.

## How it works

For each suspect, compare two explanations of the "after" period:

- everything moved by the same factor
- the suspect moved by one factor, and everyone else by another

The suspect whose explanation fits best wins, measured by likelihood ratio. The evidence is then discounted by how noisy the data is. The scan runs once for traffic and once for conversion, which gives the motive.

## Results

1,000 staged crimes and 1,000 innocent periods, on seeds not used to set the threshold:

| | Rate |
|---|---|
| Culprit and motive both correct | 93.0% |
| Said "not enough evidence" | 6.6% |
| Accused the wrong segment | 0.4% |
| Accused someone when nobody did it | 3.6% |
| Baseline: blame the biggest % drop, culprit correct | 75.4% |

## Where it fails

- **The data is synthetic.** Each case has at most one culprit, and the drop is 25% to 60% inside that segment. Real incidents are messier.
- **Two simultaneous causes.** It names only the stronger one.
- **Correlation only.** It finds where the change happened, not why.

---
Full explanation of the design, code and tests: [documentation](DOCUMENTATION.md).

Built with [Claude Code](https://claude.com/claude-code).
