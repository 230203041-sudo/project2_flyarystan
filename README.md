# FlyArystan: the 30-minute turnaround passes delays down the day

**DA Project 2, Task 2.** Problem → bottleneck → H1 → H0 → data → test → outcome.

| Step | Answer |
|---|---|
| **Problem** | Delays still cost FlyArystan money: court cases (a 12-hour delay, May 2026), compensation and fines, even though on-time performance rose from 73% to 84% in summer 2026. |
| **Bottleneck** | The **turnaround** between flights of the same aircraft. It is planned at about 30 minutes, so a late inbound plane makes every later flight of that aircraft late (a "domino effect", in the airline's own words). |
| **H1** | When the inbound plane is late, the next departure is late too. |
| **H0** | Average departure delay is the same after an on-time and after a late (>15 min) inbound plane. |
| **Result** | **H0 rejected**: 40.7 vs 6.4 min, **+34.4 minutes** (Welch t-test, p < 0.001). |
| **Advice** | 40-minute buffers before the 4th+ flight of the day and into weather-prone airports in winter, a ready ground crew for planes that are already late, and one standby aircraft at ALA. A/B test it on half the fleet for a month first. |

## All tests (α = 0.05)

| # | H0 | Result | Decision |
|---|---|---|---|
| 1 | Same departure delay after on-time vs late inbound plane | 6.4 vs 40.7 min | H0 rejected |
| 2 | Same share of late flights for flights 1-2 vs 4+ of the day | 17.1% vs 22.4% | H0 rejected |
| 3 | With a late inbound plane: same delay with 30-min vs 40-50-min turnaround | 45.9 vs 31.4 min | H0 rejected |
| 4 | Other reason: same share late in winter vs spring | 24.0% vs 16.0% | H0 rejected |

## Files

```
project2-flyarystan/
├── data_raw.csv        # simulated raw data, messy on purpose (7,544 rows, 15 columns)
├── data_clean.csv      # clean data (6,994 rows, 19 columns)
├── analysis.ipynb      # cleaning steps + hypothesis tests + charts
├── simulate_data.py    # how data_raw.csv was generated (seed 2026)
├── data_note.pdf       # sources, cleaning, bias check, data dictionary
├── memo.pdf            # 1 page: problem, bottleneck, H1, H0, result, advice
├── results.json        # test results written by the notebook
└── figures/key_charts.png
```

## Reproduce

```bash
pip install pandas numpy scipy matplotlib
python simulate_data.py          # -> data_raw.csv (same file every time)
jupyter notebook analysis.ipynb  # Run All -> data_clean.csv, results.json, figures
```

## Data honesty

The flight rows are **simulated**, because there is no public flight-level FlyArystan log to download. The simulation is calibrated to real public figures: about a 30-minute turnaround (BES.media), about 81% on-time in Jan-Aug 2026 (DKNews), and per-flight average delays of about 14-20 minutes (FlightStats). Sources and links are in `data_note.pdf`. The delay-chain mechanism is built into the simulation, so the tests measure how large the effect is under that assumption. They do not prove it on real flights. There is no personal data in the files.
