"""Standalone, derived-CSV-only check. Run: python3 verify.py

Regroup observations before counting. Only run / 16 / once is primary.
This cannot validate packet extraction, GREASE causality, or publication rights.
"""

import csv
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
PAIRS = ("run", "position", "old_ja4", "new_ja4", "old_count",
         "new_count", "old_flag", "new_flag", "grease", "offered",
         "accepted", "explained")
RUNS = ("run", "batch", "status", "reason", "visits", "connections",
        "old", "new", "out", "entered", "delta_pp", "delta8_pp")
JA4 = re.compile(r"[a-z0-9]+_[0-9a-f]{12}_[0-9a-f]{12}", re.ASCII)
JS = re.compile(r"window\.MS_DATA\s*=\s*(\[.*\]);?\s*", re.DOTALL)


def require(test, message):
    if not test:
        raise ValueError(message)


def load(name, columns):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        require(reader.fieldnames == list(columns), f"{name}: columns")
        rows = list(reader)
    require(all(None not in row and all(v is not None for v in row.values())
                for row in rows), f"{name}: malformed row")
    return rows


def number(value):
    require(value.isascii() and value.isdecimal(), f"invalid integer: {value!r}")
    return int(value)


def inspect(rows, size, threshold):
    window = rows[:size]
    counts = {side: Counter(p[side + "_ja4"] for p in window)
              for side in ("old", "new")}
    decisions = [{side: counts[side][p[side + "_ja4"]] <= threshold
                  for side in ("old", "new")} for p in window]
    before = sum(d["old"] for d in decisions)
    after = sum(d["new"] for d in decisions)
    out = sum(d["old"] and not d["new"] for d in decisions)
    entered = sum(d["new"] and not d["old"] for d in decisions)
    return {"values_old": len(counts["old"]), "values_new": len(counts["new"]),
            "old": before, "new": after, "out": out, "in": entered,
            "changed": out + entered, "stayed": size - out - entered,
            "delta": Decimal(100 * (before - after)) / size,
            "counts": counts, "decisions": decisions}


def check():
    runs = load("runs.csv", RUNS)
    pairs = load("pairs.csv", PAIRS)
    require(len(runs) == 20 and len(pairs) == 320, "expected 20 runs / 320 pairs")
    by_run = {}
    expected_js = []
    for index, run in enumerate(runs, 1):
        name, batch = f"R{index:02d}", (index - 1) // 5 + 1
        require(run["run"] == name and run["batch"] == str(batch)
                and run["status"] == "valid" and run["reason"] == "",
                f"{name}: run/batch/status")
        require(number(run["visits"]) == 24 and number(run["connections"]) >= 16,
                f"{name}: visits/connections")
        by_run[name] = []
    require(all(p["run"] in by_run for p in pairs), "unknown run in pairs")
    for pair in pairs:
        name = pair["run"]
        position = len(by_run[name]) + 1
        require(number(pair["position"]) == position and position <= 16,
                f"{name}: position/order")
        for side in ("old", "new"):
            require(JA4.fullmatch(pair[side + "_ja4"]) is not None,
                    f"{name}:{position}: unsafe/invalid JA4")
            number(pair[side + "_count"])
            require(pair[side + "_flag"] in ("0", "1"),
                    f"{name}:{position}: flag")
        for field in ("grease", "offered", "accepted", "explained"):
            require(pair[field] in ("0", "1"), f"{name}:{position}: {field}")
        require(pair["accepted"] != "1" or pair["offered"] == "1",
                f"{name}:{position}: PSK")
        require(pair["explained"] != "1" or
                (pair["grease"] == "1" and pair["old_ja4"] != pair["new_ja4"]),
                f"{name}:{position}: explained")
        by_run[name].append(pair)
        expected_js.append({"run": name, "batch": (int(name[1:]) - 1) // 5 + 1,
                            "pos": position, "old": pair["old_ja4"],
                            "new": pair["new_ja4"]})

    metrics = {}
    for run in runs:
        name = run["run"]
        observations = by_run[name]
        require(len(observations) == 16, f"{name}: expected 16 pairs")
        metrics[name] = {(size, t): inspect(observations, size, t)
                         for size in (16, 8) for t in (1, 2, 3)}
        main, small = metrics[name][16, 1], metrics[name][8, 1]
        for position, pair in enumerate(observations):
            for side in ("old", "new"):
                require(number(pair[side + "_count"]) ==
                        main["counts"][side][pair[side + "_ja4"]]
                        and number(pair[side + "_flag"]) ==
                        int(main["decisions"][position][side]),
                        f"{name}:{position + 1}: {side} count/flag mismatch")
        for column, value in (("old", main["old"]), ("new", main["new"]),
                              ("out", main["out"]), ("entered", main["in"])):
            require(number(run[column]) == value, f"{name}: {column} mismatch")
        for column, value in (("delta_pp", main["delta"]),
                              ("delta8_pp", small["delta"])):
            require(Decimal(run[column]) == value, f"{name}: {column} mismatch")

    if (HERE / "data.js").exists():
        match = JS.fullmatch((HERE / "data.js").read_text(encoding="utf-8"))
        require(match is not None and json.loads(match.group(1)) == expected_js,
                "data.js differs from ordered CSV values/schema")
        print("data.js matches the CSVs.")
    print(f"CSV OK: {len(runs)} runs, {len(pairs)} ordered pairs; safe JA4 fields")
    print("Changed fingerprints:", sum(p["old_ja4"] != p["new_ja4"] for p in pairs))
    print("Page visits:", sum(number(r["visits"]) for r in runs))
    print("Connections opened:", sum(number(r["connections"]) for r in runs))
    for size in (16, 8):
        drop = median(m[size, 1]["delta"] for m in metrics.values())
        print(f"Median drop (first {size} per run): {drop.normalize():f} percentage points")
    changed = sum(m[16, 1]["changed"] for m in metrics.values())
    share = Decimal(100 * changed) / len(pairs)
    print(f"Pooled changed decisions: {changed}/{len(pairs)} ({share:.2f}%)")
    for size in (16, 8):
        print(f"\nFirst {size} per run: {'primary' if size == 16 else 'prespecified sensitivity'}"
              " for run / <=1 only. Other settings are exploratory.")
        print("group | <= | units | distinct old/new per unit (min..max) |"
              " reviewed old/new | changed/stayed | out/in")
        for group in ("run", "batch", "all"):
            if size == 8 and group != "run":
                continue
            units = ([[r["run"]] for r in runs] if group == "run" else
                     [[r["run"] for r in runs if r["batch"] == str(b)]
                      for b in range(1, 5)] if group == "batch" else
                     [[r["run"] for r in runs]])
            for t in (1, 2, 3):
                if size == 8 and t != 1:
                    continue
                per_unit = []
                for names in units:
                    combined = [row for name in names for row in by_run[name][:size]]
                    per_unit.append(inspect(combined, len(combined), t))
                def span(key):
                    values = [u[key] for u in per_unit]
                    return f"{min(values)}..{max(values)}"
                def total(key):
                    return sum(u[key] for u in per_unit)
                print(f"{group:5} | {t:2} | {len(units):5} | "
                      f"{span('values_old')}/{span('values_new')} | "
                      f"{total('old')}/{total('new')} | "
                      f"{total('changed')}/{total('stayed')} | "
                      f"{total('out')}/{total('in')}")
        if size == 16:
            positive = sum(metrics[r["run"]][16, 1]["delta"] > 0 for r in runs)
            print(f"Prespecified criterion: {len(runs)} valid >=18; "
                  f"{positive}/20 decreases >=16: {positive >= 16}.")


if __name__ == "__main__":
    try:
        check()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Verification failed: {exc}") from exc
