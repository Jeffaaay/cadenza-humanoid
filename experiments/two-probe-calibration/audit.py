"""Audit archived scores. --decisions additionally replays the inverse solver, not physics."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METHODS = {"B": ("B",), "BB": ("B0", "B"), "AB": ("A", "B"), "AB30": ("A", "B")}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def load_tables():
    meta = json.loads((ROOT / "record.json").read_text(encoding="utf-8"))
    task = meta["task"]
    events = [[t, k, task["hold_ms"]] for t in task["onsets_ms"] for k in task["keys"]]
    payload = json.dumps(events, separators=(",", ":")).encode("ascii")
    require(hashlib.sha256(payload).hexdigest() == task["sha256"], "task hash")
    tables = {}
    for name, digest in meta["tables_sha256_lf"].items():
        data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(data).hexdigest() == digest, name + " hash")
        tables[name] = list(csv.DictReader(data.decode("utf-8").splitlines()))
    return meta["primary"], tables


def passes(row, gap=20):
    return (int(row["matched"]) == int(row["planned"])
            and not any(int(row[k]) for k in ("missing", "extra", "held"))
            and int(row["on_ms"]) <= 50 and int(row["off_ms"]) <= 100
            and int(row["gap_ms"] or "0") <= gap)


def paired(a, b):
    cells = Counter((passes(a[i]), passes(b[i])) for i in a)
    wins, losses = cells[True, False], cells[False, True]
    n = wins + losses
    tail = sum(math.comb(n, k) for k in range(min(wins, losses) + 1))
    p = min(1.0, 2 * tail / 2 ** n)
    return wins, losses, 100 * (wins - losses) / len(a), p


def audit(primary, rows):
    keys = set()
    for row in rows:
        key = tuple(row[k] for k in ("stage", "task", "case", "spring", "method"))
        require(key not in keys, f"duplicate {key}")
        keys.add(key)
        require(int(row["passed"]) == passes(row), f"label {key}")
    print(f"{len(keys)} records, not independent trials. All archived flags match.")
    n = primary["pairs"]
    fresh = {m: {} for m in METHODS}
    for r in rows:
        if r["stage"] == "fresh":
            require(int(r["planned"]) == int(r["matched"]) == 18 and r["gap_ms"], "notes")
            fresh[r["method"]][int(r["case"])] = r
    for m, cases in fresh.items():
        require(set(cases) == set(range(n)), m + " pairing")
        gaps = sorted(int(r["gap_ms"]) for r in cases.values())
        counts = [sum(passes(r, g) for r in cases.values()) for g in (15, 20, 25)]
        print(f"{m:4} pass at 15/20/25 ms = {counts} of {n}, P95 gap {gaps[math.ceil(.95*n)-1]} ms")
    comparisons = [(primary["arm"], primary["reference"]), ("AB", "BB"), ("AB30", "BB")]
    for i, (m, ref) in enumerate(comparisons):
        w, l, pp, p = paired(fresh[m], fresh[ref])
        print(f"{m} vs {ref}: wins {w}, losses {l}, {pp:+.3f} pp, two-sided exact p={p:.6g}")
        if i == 0:
            require(pp >= primary["min_difference_pp"] and p < primary["exact_p_below"], "screen")
            print("Primary regressions:", [j for j in fresh[m]
                  if not passes(fresh[m][j]) and passes(fresh[ref][j])])
    for i in (12, 19):
        print(f"case {i}, worst gap ms:", {m: fresh[m][i]["gap_ms"] for m in METHODS})
    stress = [r for r in rows if r["stage"] == "stress"]
    for k in ("0.85", "1.15"):
        for m in ("AB", "given_pose_time"):
            subset = [r for r in stress if r["spring"] == k and r["method"] == m]
            print(f"spring {k} {m}: {sum(map(passes, subset))}/{len(subset)}")
    for k in ("1.05", "1.1"):
        accepted = [r for r in rows if r["stage"] == "guard"
                    and r["spring"] == k and r["accept"] == "True"]
        print(f"guard spring {k}: {sum(not passes(r) for r in accepted)} failures among {len(accepted)} accepted")
    witness = [r for r in rows if r["stage"] == "witness"]
    print(f"Witness failures: {sum(not passes(r) for r in witness)}/{len(witness)}")
    for key in ("rms", "middle", "cross", "left", "right"):
        selected = sorted(witness, key=lambda r: (-float(r[key]), int(r["case"])))[:8]
        print(f"  top 8 by {key}: {sum(not passes(r) for r in selected)} failures found")
    return fresh


def decisions(fresh, lookup, probes):
    import numpy as np
    from scipy.interpolate import RegularGridInterpolator

    grid = np.stack(np.meshgrid(np.linspace(-3, 3, 121), np.linspace(-2, 2, 81),
                                indexing="ij"), axis=2).reshape(-1, 2)
    prior = .01 * np.square(grid).sum(1)
    by_point = {(int(r["y"]), int(r["z"]), r["kind"]): r for r in lookup}
    require(len(by_point) == 70, "lookup")
    require(sorted(int(r["case"]) for r in probes) == sorted(fresh["AB"]), "probe case IDs")
    for m, actions in METHODS.items():
        ys, zs = ([-3, -1, 0, 1, 3], [-2, 0, 2]) if m == "AB30" else (range(-3, 4), range(-2, 3))
        table = np.array([[[[[float(by_point[y, z, kind][f"M{k}_{event}"])
                              for event in ("on", "off")] for kind in ("plain", "tri")]
                            for k in (52, 64)] for z in zs] for y in ys])
        predicted = RegularGridInterpolator((list(ys), list(zs)), table)(grid)
        predicted = predicted[:, :, [0 if a == "A" else 1 for a in actions], :]
        for r in probes:
            case = int(r["case"])
            observed = np.array([[[float(r[f"{h}_{a}_{e}"]) for e in ("on", "off")]
                                  for a in actions] for h in ("L", "R")])
            delta = (observed - predicted).reshape(len(grid), 2, -1)
            shift = delta.mean(2)
            idx = np.argmin(np.square(delta - shift[:, :, None]).sum((1, 2)) + prior)
            choice = [*np.round(grid[idx], 3), *np.rint(np.clip(shift[idx], -120, 120))]
            saved = [float(fresh[m][case][k]) for k in ("ay", "az", "al", "ar")]
            require(choice == saved, f"{m} case {case}: {choice} vs {saved}")
        print(f"{m}: {len(probes)} wrist and timing decisions match.")
    diff = np.array([int(passes(fresh["AB"][i])) - int(passes(fresh["B"][i]))
                     for i in sorted(fresh["AB"])])
    rng = np.random.default_rng(51984)
    means = [rng.choice(diff, (1000, len(diff))).mean(axis=1) for _ in range(50)]
    print("Paired bootstrap 95% interval, pp:", np.percentile(np.concatenate(means), [2.5, 97.5]) * 100)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decisions", action="store_true", help="requires NumPy and SciPy")
    args = parser.parse_args()
    design, tables = load_tables()
    results = audit(design, tables["scores.csv"])
    if args.decisions:
        decisions(results, tables["lookup.csv"], tables["probes.csv"])
