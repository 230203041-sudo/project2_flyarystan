"""
simulate_data.py - builds data_raw.csv for the FlyArystan delay-chain project.

The data is SIMULATED, but anchored to real public numbers (see data_note.pdf):
  * 30-minute scheduled turnaround between flights (FlyArystan via BES.media, 17 Dec 2024)
  * On-time performance (arrival within 15 min) about 81% in Jan-Aug 2026 (DKNews, Sep 2026)
  * Domestic per-flight average delays of about 14-20 min, SD about 14-23 min (FlightStats, Apr-Jul 2026)
  * "Waiting for the arriving aircraft" named by the airline as a top cause (domino effect)

Re-running this script with the same SEED gives exactly the same file.
After generating clean-looking rows, it adds realistic mess on purpose
(mixed date formats, Russian/English names, text in numeric columns,
sentinel codes, typos, duplicates) so that cleaning is a real step.
"""
import numpy as np
import pandas as pd

SEED = 2026
rng = np.random.default_rng(SEED)

# ---------- network (approximate block times, minutes) ----------
HUBS = ["ALA", "NQZ"]
BLOCK = {
    ("ALA", "NQZ"): 100, ("ALA", "CIT"): 75, ("ALA", "SCO"): 170, ("ALA", "AKX"): 150,
    ("ALA", "URA"): 180, ("ALA", "KGF"): 85, ("ALA", "UKK"): 80,
    ("NQZ", "CIT"): 115, ("NQZ", "SCO"): 165, ("NQZ", "AKX"): 110, ("NQZ", "URA"): 130,
    ("NQZ", "KGF"): 50, ("NQZ", "UKK"): 85,
}
def block(a, b):
    return BLOCK.get((a, b)) or BLOCK[(b, a)]

SPOKES = {"ALA": ["NQZ", "CIT", "SCO", "AKX", "URA", "KGF", "UKK"],
          "NQZ": ["ALA", "CIT", "SCO", "AKX", "URA", "KGF", "UKK"]}

AIRCRAFT = [f"AC{i:02d}" for i in range(1, 9)]          # anonymised tail numbers
BASE = {ac: ("ALA" if i < 5 else "NQZ") for i, ac in enumerate(AIRCRAFT)}
DATES = pd.date_range("2026-01-01", "2026-06-30", freq="D")
AIRPORTS = ["ALA", "NQZ", "CIT", "SCO", "AKX", "URA", "KGF", "UKK"]

# monthly probability of bad weather at an airport on a given day
BAD_WX_P = {1: 0.13, 2: 0.12, 3: 0.08, 4: 0.05, 5: 0.05, 6: 0.06}
WX_TYPES = {1: ["snow_ice", "fog"], 2: ["snow_ice", "fog"], 3: ["snow_ice", "wind", "fog"],
            4: ["wind", "rain"], 5: ["wind", "rain", "thunderstorm"], 6: ["thunderstorm", "wind"]}

rows = []
fid = 0
for d in DATES:
    m = d.month
    # weather per airport for the day
    wx = {}
    for ap in AIRPORTS:
        wx[ap] = rng.choice(WX_TYPES[m]) if rng.random() < BAD_WX_P[m] else "clear"
    for ac in AIRCRAFT:
        n_legs = rng.choice([4, 6], p=[0.45, 0.55])
        base = BASE[ac]
        # out-and-back chain from the base
        legs = []
        for _ in range(n_legs // 2):
            dest = rng.choice(SPOKES[base])
            legs += [(base, dest), (dest, base)]
        first_dep = 6 * 60 + int(rng.integers(0, 121))   # 06:00 - 08:00
        sched_dep = first_dep
        prev_arr_delay = None
        for r, (o, de) in enumerate(legs, start=1):
            bt = block(o, de)
            sched_turn = None if r == 1 else int(rng.choice([30, 40, 50], p=[0.65, 0.20, 0.15]))
            if r > 1:
                sched_dep = prev_sched_arr + sched_turn
            # ---- delay build-up ----
            need_turn = 25 + rng.normal(0, 3)                           # minimum real turnaround
            reactionary = 0.0
            if r > 1:
                slack = sched_turn - need_turn
                reactionary = max(0.0, prev_arr_delay - slack)
            weather_d = 0.0
            if wx[o] != "clear" and rng.random() < 0.6:
                mean = 45 if wx[o] in ("snow_ice", "fog") else 25
                weather_d = rng.exponential(mean)
            ground_d = rng.exponential(20) if rng.random() < 0.06 else 0.0
            atc_d = rng.exponential(16) if rng.random() < 0.06 else 0.0
            first_d = rng.exponential(18) if (r == 1 and rng.random() < 0.15) else 0.0
            noise = rng.uniform(0, 4)
            dep_delay = reactionary + weather_d + ground_d + atc_d + first_d + noise
            arr_delay = dep_delay + rng.normal(-3, 6)
            arr_delay = max(arr_delay, -25)
            parts = {"reactionary": reactionary, "weather": weather_d, "ground_handling": ground_d,
                     "atc_airport": atc_d, "other": first_d}
            cause = "none" if dep_delay <= 5 else max(parts, key=parts.get)
            sched_arr = sched_dep + bt
            fid += 1
            rows.append({
                "flight_id": f"F{fid:06d}",
                "flight_date": d,
                "aircraft_id": ac,
                "origin": o,
                "destination": de,
                "rotation_no": r,
                "sched_dep_time": f"{(sched_dep // 60) % 24:02d}:{sched_dep % 60:02d}",
                "block_time_min": bt,
                "sched_turnaround_min": sched_turn,
                "inbound_delay_min": None if r == 1 else round(prev_arr_delay),
                "weather": wx[o],
                "pax": int(min(180, rng.binomial(180, np.clip(rng.normal(0.88, 0.06), 0.5, 1.0)))),
                "dep_delay_min": round(dep_delay),
                "arr_delay_min": round(arr_delay),
                "delay_cause": cause,
            })
            prev_arr_delay = arr_delay
            prev_sched_arr = sched_arr

df = pd.DataFrame(rows)

# ---------- add realistic mess (this is what "raw" looks like) ----------
n = len(df)
raw = df.copy().astype(object)

# 1) mixed date formats
fmt = rng.choice(["iso", "dot", "slash"], size=n, p=[0.6, 0.25, 0.15])
raw["flight_date"] = [
    d.strftime("%Y-%m-%d") if f == "iso" else d.strftime("%d.%m.%Y") if f == "dot" else f"{d.day}/{d.month}/{d.year}"
    for d, f in zip(df["flight_date"], fmt)
]
# 2) airports: Russian names, lowercase, spaces
RU = {"ALA": "Алматы", "NQZ": "Астана", "CIT": "Шымкент", "SCO": "Актау", "AKX": "Актобе",
      "URA": "Уральск", "KGF": "Караганда", "UKK": "Усть-Каменогорск"}
for col in ["origin", "destination"]:
    k = rng.random(n)
    raw[col] = [RU[v] if x < 0.10 else (v.lower() + " ") if x < 0.15 else v for v, x in zip(df[col], k)]
# 3) aircraft id variants
k = rng.random(n)
raw["aircraft_id"] = [v.lower() if x < 0.05 else v.replace("AC", "AC-") if x < 0.08 else v
                      for v, x in zip(df["aircraft_id"], k)]
# 4) delays as text, missing, sentinel and impossible values
k = rng.random(n)
dd = []
for v, x in zip(df["dep_delay_min"], k):
    if x < 0.05:   dd.append(f"{v} мин")
    elif x < 0.07: dd.append("нет данных")
    elif x < 0.08: dd.append("-999")
    elif x < 0.083: dd.append(str(v * 100 + 7))     # typo: impossible value (> 24 h)
    else:          dd.append(str(v))
raw["dep_delay_min"] = dd
k = rng.random(n)
raw["arr_delay_min"] = ["" if x < 0.02 else str(v) for v, x in zip(df["arr_delay_min"], k)]
# 5) inbound delay missing for some non-first legs (recoverable from previous leg)
k = rng.random(n)
raw["inbound_delay_min"] = [None if (x < 0.03) else v for v, x in zip(df["inbound_delay_min"], k)]
# 6) weather: blanks and Russian labels
k = rng.random(n)
raw["weather"] = ["" if x < 0.03 else ("ясно" if (v == "clear" and x < 0.08) else v)
                  for v, x in zip(df["weather"], k)]
# 7) pax: missing and typos
k = rng.random(n)
raw["pax"] = [None if x < 0.04 else (v * 10 if x < 0.05 else v) for v, x in zip(df["pax"], k)]
# 8) exact duplicate rows (double export)
dup = raw.sample(frac=0.02, random_state=SEED)
raw = pd.concat([raw, dup]).sample(frac=1, random_state=SEED).reset_index(drop=True)

raw.to_csv("data_raw.csv", index=False, encoding="utf-8")
print("rows:", len(raw), "| true on-time share:", round((df["arr_delay_min"] <= 15).mean(), 3),
      "| mean dep delay:", round(df["dep_delay_min"].mean(), 1),
      "| sd:", round(df["dep_delay_min"].std(), 1))
