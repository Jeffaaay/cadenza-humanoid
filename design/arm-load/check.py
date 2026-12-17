"""Offline checks of recorded moments and outcomes. No MuJoCo or third-party imports."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(name):
    with (HERE / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def check_fairing():
    arms = ("base", "J4_12", "J45M")
    trials = {
        "fast": (0, 2.6, 28, 0.25),
        "mild": (0, 2, 14, 0.5),
        "older": (0, 1, 1, 1),
        "up": (1, 2.6, 28, 0.25),
        "down": (-1, 2.6, 28, 0.25),
        "up2": (2, 2.6, 28, 0.25),
        "down2": (-2, 2.6, 28, 0.25),
    }
    robust = rows("fairing/robust.csv")
    assert Counter((r["test"], r["arm"]) for r in robust) == Counter(
        (test, arm) for test in trials for arm in arms
    ), "incomplete or duplicate fairing conditions"
    for r in robust:
        key = r["test"], r["arm"]
        settings = tuple(float(r[k]) for k in ("z_mm", "speed", "acc", "lat"))
        assert settings == trials[r["test"]], key
        hits, missing, extra, held = (int(r[k]) for k in ("matched", "missing", "extra", "held"))
        assert min(hits, missing, extra, held) >= 0 and hits + missing == int(r["planned"]) == 34, key
        complete = not (missing or extra or held)
        assert not complete or r["gap_ms"], key
        passed = complete and all(
            0 <= int(r[k]) <= limit
            for k, limit in (("on_ms", 50), ("off_ms", 100), ("gap_ms", 20))
        )
        assert r["pass_all"] == str(passed), key
        if r["test"] == "down2":
            assert hits == 34 and int(r["on_ms"]) == 108 and not passed, key

    matched = rows("fairing/matched56.csv")
    assert Counter(r["design"] for r in matched) == Counter(arms), "fairing designs"
    for field in ("plan_sha256", "goal_sha256", "trace_sha256"):
        assert all(len(bytes.fromhex(r[field])) == 32 for r in matched), field
    for field in ("plan_sha256", "goal_sha256"):
        assert len({r[field] for r in matched}) == 1, field
    fast = {r["arm"]: r for r in robust if r["test"] == "fast"}
    for r in matched:
        arm = r["design"]
        assert r["variant"] == "B" and int(r["sigma_ms"]) == 56, arm
        assert int(r["replays"]) == 5 and int(r["finger_verified"]) == 34, arm
        assert r["pass_all"] == r["accepted"] == "True", arm
        assert int(r["nonkey_ms"]) == int(r["limit_ms"]) == 0, arm
        for field in ("planned", "matched", "missing", "extra", "held", "on_ms", "off_ms",
                      "gap_ms", "pass_all", "nonkey_ms", "limit_ms", "top_axis", "util_pct"):
            assert r[field] == fast[arm][field], (arm, field)
        peak = max(float(r[f"J{i}_peak"]) / float(r[f"J{i}_cap"]) for i in range(1, 8))
        assert abs(100 * peak - float(r["util_pct"])) < 0.0001, arm
    traces = {r["design"]: r["trace_sha256"] for r in matched}
    assert traces["base"] == traces["J4_12"] != traces["J45M"], "fairing traces"
    print("3 matched fairing designs and 21 response/height cases verified.")


def check():
    if not __debug__:
        raise ValueError("Run without -O")
    lock = json.loads((HERE / "inputs.json").read_text(encoding="utf8"))
    for name, expected in lock["published_sha256"].items():
        content = (HERE / name).read_bytes()
        if name.endswith(".csv"):
            content = content.replace(b"\r\n", b"\n")
        assert hashlib.sha256(content).hexdigest() == expected, name
    gravity = {}
    for r in rows("gravity.csv"):
        dx, dy, x, y, z, m = (
            float(r[k])
            for k in ("dx_m", "dy_m", "axis_x", "axis_y", "axis_z", "mass_kg")
        )
        assert abs(x * x + y * y + z * z - 1) < 1e-8 and m > 0
        lever = dy * x - dx * y
        assert abs(lever - float(r["lever_m"])) < 1e-9
        moment = 9.81 * m * lever
        assert abs(moment - float(r["hold_nm"])) < 1e-6
        key = r["mode"], r["design"], r["arm"], int(r["joint"])
        assert key not in gravity
        gravity[key] = abs(moment)
    assert len(gravity) == 2 * 31 * 2 * 7

    data = {}
    clean = 0
    for r in rows("orca.csv"):
        key = r["case"], r["mode"], r["design"], int(r["sigma_ms"]), int(r["lag_ms"])
        assert key not in data
        data[key] = r
        assert int(r["matched"]) + int(r["missing"]) == int(r["planned"])
        passes = all(int(r[k]) == 0 for k in ("extra", "held", "missing"))
        passes &= all(
            int(r[k] or 0) <= v
            for k, v in (("on_ms", 50), ("off_ms", 100), ("gap_ms", 20))
        )
        assert passes == (r["pass_all"] == "True"), key
        clean += int(passes and not int(r["nonkey_ms"]))
        mode = "heavy" if r["mode"] == "heavy" else "fast"
        spent = []
        for j in range(1, 8):
            predicted = max(gravity[mode, r["design"], s, j] for s in ("R", "L"))
            assert abs(predicted - float(r[f"J{j}_ready"])) < 1e-6, key
            assert float(r[f"J{j}_peak"]) <= float(r[f"J{j}_cap"]) + 1e-6, key
            spent.append(int(r[f"J{j}_sat_ms"]))
        assert max(spent) <= int(r["limit_ms"]) <= min(2 * sum(spent), int(r["ms"]))
    assert len(data) == 380 and clean == 284
    print(
        f"{len(gravity)} moments verified. {clean}/{len(data)} ORCA rows clear event and non-key checks."
    )

    def lookup(design, sigma=0, mode="fast", lag=0):
        return data["twinkle", mode, design, sigma, lag]

    assert lookup("base")["trace_sha256"] == lookup("J7_9_massless")["trace_sha256"]
    assert {r["matched"] for r in data.values() if r["mode"] == "slow"} <= {"19", "22"}
    for mode in ("fast", "heavy"):
        assert lookup("split300_J45M", 48, mode, 6)["pass_all"] == "True"
        assert lookup("split300_J45M", 48, mode, 8)["pass_all"] == "False"
        for name, sigma in [
            ("base", 0),
            ("J7_9", 0),
            ("base", 48),
            ("J5M", 48),
            ("J45M", 48),
            ("split300_J45M", 48),
        ]:
            r = lookup(name, sigma, mode)
            peak = max(
                float(r[f"J{i}_peak"]) / float(r[f"J{i}_cap"]) for i in range(1, 8)
            )
            print(
                mode,
                name,
                sigma,
                r["matched"],
                "hits",
                r["extra"],
                "extras",
                r["limit_ms"],
                "ms at cap",
                f"{peak:.1%}",
                "max utilization",
            )
    shadow = rows("shadow.csv")
    assert Counter(r["series"] for r in shadow) == {
        "same_pose": 17,
        "tune": 30,
        "thumb": 8,
    }
    triads = [r for r in shadow if r["test"] == "triad"]
    assert len(triads) == 54 and max(int(r["matched"] or 0) for r in triads) == 14
    assert len({r["cmd"] for r in triads if r["series"] == "same_pose"}) == 1
    for r in shadow:
        assert r["pass_all"] != "True"
        if r["stop_ms"]:
            assert not r["matched"] and r["reason"]
        else:
            assert int(r["matched"]) + int(r["missing"]) == int(r["planned"])
    print(
        "55 Shadow rows verified, including",
        sum(bool(r["stop_ms"]) for r in shadow),
        "early stops",
    )
    check_fairing()


if __name__ == "__main__":
    check()
