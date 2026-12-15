"""Re-evaluate published ORCA rows against the original external MuJoCo input bundle."""

from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
import hashlib
import json
import numpy as np
import mujoco as mj

D = Path(__file__).resolve().parent
ARM = np.r_[0:7, 24:31]
HAND = np.r_[7:24, 31:48]
RATED = np.tile([20.0, 20.0, 9.0, 9.0, 3.0, 3.0, 3.0], 2)


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def events(stroke):
    found = []
    for key, values in enumerate(stroke.T, 21):
        on = values >= 0.90
        lifted = values < 0.20
        decisions = np.flatnonzero(on | lifted)
        hits = on[decisions]
        flips = decisions[np.diff(hits, prepend=False)]
        for j in range(0, len(flips), 2):
            end = int(flips[j + 1]) + 1 if j + 1 < len(flips) else None
            found.append((int(flips[j]) + 1, key, end))
    return found


def rescore(actual, notes):
    unused = actual.copy()
    matched, missing = [], []
    groups = defaultdict(list)
    counts = Counter(t for t, _, _ in notes)
    for start, key, duration in sorted(notes):
        same = [a for a in unused if a[1] == key and abs(a[0] - start) < 400]
        if not same:
            missing.append((start, key))
            continue
        hit = min(same, key=lambda a: abs(a[0] - start))
        unused.remove(hit)
        on, _, off = hit
        matched.append(
            [
                start,
                key,
                on,
                off,
                on - start,
                None if off is None else off - start - duration,
            ]
        )
        groups[start].append(on)
    gaps = [
        max(times) - min(times)
        for t, times in groups.items()
        if len(times) == counts[t] and len(times) > 1
    ]
    held = sum(r[3] is None for r in matched)
    on = max((abs(r[4]) for r in matched), default=0)
    off = max((abs(r[5]) for r in matched if r[5] is not None), default=0)
    gap = max(gaps, default=0)
    ok = (
        not missing
        and not unused
        and not held
        and on <= 50
        and off <= 100
        and gap <= 20
    )
    row = dict(
        planned=len(notes),
        matched=len(matched),
        missing=len(missing),
        extra=len(unused),
        held=held,
        on_ms=on if matched else None,
        off_ms=off if matched else None,
        gap_ms=gap if gaps else None,
        pass_all=ok,
    )
    return row, dict(checks=matched, missing=missing, extras=unused)


def build(case, offset=None):
    m = mj.MjModel.from_xml_path(str(SOURCE / "scene.xml"))
    require(
        (m.nq, m.nu, m.opt.timestep) == (136, 48, 0.001),
        "unexpected dimensions or time step",
    )
    require(
        not np.any(m.body_gravcomp) and np.allclose(m.opt.gravity, [0, 0, -9.81]),
        "gravity",
    )
    require(
        np.array_equal(m.actuator_trnid[:, 0], np.arange(48))
        and np.all(m.actuator_trntype == mj.mjtTrn.mjTRN_JOINT),
        "non-joint or key actuator",
    )
    require(
        np.all(m.actuator_forcelimited[ARM]) and np.all(m.actuator_ctrllimited),
        "limits disabled",
    )
    require(
        all(m.joint(i + 27).name == f"key_{i}" for i in range(21, 109)), "key order"
    )
    m.actuator_forcerange[ARM] = np.column_stack((-RATED, RATED))
    if offset is not None:
        offset = np.asarray(offset, dtype=float)
        require(
            case == "twinkle" and np.array_equal(offset, [0, 94, 0]),
            "unexpected keyboard shift",
        )
        require(np.isfinite(offset).all(), "invalid keyboard shift")
        m.body_pos[m.body("piano").id] += offset * 0.001
    mj.mj_setConst(m, mj.MjData(m))
    d = mj.MjData(m)
    d.qpos[:48] = np.tile(
        json.loads((SOURCE / "controller.json").read_text())["rest"], 2
    )
    mj.mj_forward(m, d)
    return m, d


def filtered_goals(m, d, goals, p):
    spec = json.loads((SOURCE / "actuators.json").read_text()) * 2

    def channel(name):
        return np.array([s[name] for s in spec])

    dt = m.opt.timestep
    lat = p.get("lat", 1.0)
    vmax = channel("vmax_rad_s") * p.get("speed", 1.0)
    acceleration = channel("accel_rad_s2") * p.get("acc", 1.0)
    half_slack = channel("backlash_rad") / 2
    lags = np.rint(channel("delay_s") * lat / dt).astype(int)
    extra = p.get("extra_delay", 0)
    require(
        np.all(lags >= 0) and isinstance(extra, int) and extra >= 0, "negative delay"
    )
    require(np.all(vmax > 0) and np.all(acceleration > 0), "invalid servo dynamics")
    bias = d.qfrc_bias[HAND] / m.actuator_gainprm[HAND, 0]
    initial = d.qpos[HAND] + bias
    lower, upper = m.actuator_ctrlrange[HAND].T
    targets = np.clip(goals[:, HAND] + bias, lower, upper)
    arm_ticks = np.maximum(np.arange(len(goals)) - extra, 0)
    ticks = np.arange(len(goals))[:, None] - lags
    delayed = targets[np.maximum(ticks - extra, 0), np.arange(len(HAND))]
    delayed = np.where(ticks < 0, initial, delayed)
    speed = np.zeros(len(HAND))
    pos = initial.copy()
    previous = initial.copy()
    output = np.empty_like(delayed)
    max_vel, max_acc = 0.0, 0.0
    for i, destination in enumerate(delayed):
        residual = destination - pos
        desired = np.sign(residual) * np.minimum(
            np.abs(residual) / dt,
            np.minimum(vmax, np.sqrt(2.0 * acceleration * np.abs(residual))),
        )
        change = np.clip(desired - speed, -acceleration * dt, acceleration * dt)
        speed += change
        pos += speed * dt
        previous = np.clip(previous, pos - half_slack, pos + half_slack)
        output[i] = np.clip(previous, lower, upper)
        max_vel = max(max_vel, float(np.max(abs(speed.reshape(2, 17)[:, 1:]))))
        max_acc = max(max_acc, float(np.max(abs(change.reshape(2, 17)[:, 1:])) / dt))
    settings = dict(
        proxy_speed_multiplier=p.get("speed", 1.0),
        proxy_acc_multiplier=p.get("acc", 1.0),
        proxy_delay_multiplier=lat,
        extra_delay_ms=extra,
        delay_ms=[int(lags.min()), int(lags.max())],
        proxy_finger_velocity_rad_s=max_vel,
        proxy_finger_acc_rad_s2=max_acc,
    )
    return goals[arm_ticks][:, ARM], output, bias, settings


def twinkle_f1(stroke):
    target = np.load(
        FINAL.parent / "twinkle" / "target.npy", allow_pickle=False
    ).astype(bool)
    white = ~np.isin(np.arange(21, 109) % 12, [1, 3, 6, 8, 10])
    angle = np.arctan(np.where(white, 0.010 / 0.15, 0.008 / 0.09))
    active = stroke[1049:8900:50] >= (1.0 - 0.00872665 / angle)
    disagreement = np.flatnonzero(np.any(active != target, axis=1))
    total = active.sum(axis=1) + target.sum(axis=1)
    score = np.divide(
        2.0 * (active & target).sum(axis=1),
        total,
        out=np.ones(len(target)),
        where=total > 0,
    )
    return dict(
        f1=float(score.mean()),
        exact_frames=int((active == target).all(axis=1).sum()),
        frame_mismatch_ms=(1050 + 50 * disagreement).tolist(),
        n_frames=len(target),
        missing_frames=int((~active & target).any(axis=1).sum()),
        extra_frames=int((active & ~target).any(axis=1).sum()),
    )


# masses kg; torque Nm; only the deltas are applied
J4 = {4: (12, 0)}
J345 = {3: (12, 0.006), 4: (12, 0), 5: (3.5, 0.006)}
J37 = {**J345, 6: (3.5, 0.006), 7: (3.5, 0.006)}
CONFIG = {
    "base": {},
    "mount80": dict(mount=0.080),
    "light250": dict(remove=0.250),
    "shift300": dict(move=0.300),
    "shift500": dict(move=0.500),
    "split300": dict(move=0.300, guide=0.080, mount=0.080),
    "split500": dict(move=0.500, guide=0.080, mount=0.080),
    "J7_9": dict(motors={7: (9, 0.062)}),
    "J4_12": dict(motors=J4),
    "J4_20": dict(motors={4: (20, 0.568)}),
    "J345": dict(motors=J345),
    "J37": dict(motors=J37),
    "split300_J345": dict(move=0.300, guide=0.080, mount=0.080, motors=J345),
    "split500_J345": dict(move=0.500, guide=0.080, mount=0.080, motors=J345),
    "split500_J37": dict(move=0.500, guide=0.080, mount=0.080, motors=J37),
}
M = {5: (5.2, 0.064)}
MK = {3: (12, 0), **M}
MKE = {4: (12, 0), **MK}
rev = {3: (12, 0), 4: (12, 0), 5: (3.5, 0)}
CONFIG.update(
    {
        "J345_same": dict(motors=rev),
        "J5M": dict(motors=M),
        "J35M": dict(motors=MK),
        "J345M": dict(motors=MKE),
        "split300_J35M": dict(move=0.300, guide=0.080, mount=0.080, motors=MK),
        "split300_J345M": dict(move=0.300, guide=0.080, mount=0.080, motors=MKE),
        "split500_J345M": dict(move=0.500, guide=0.080, mount=0.080, motors=MKE),
        "mount80_J345M": dict(mount=0.080, motors=MKE),
        "light250_J345M": dict(remove=0.250, motors=MKE),
        "J7_9_massless": dict(motors={7: (9, 0)}),
        "split300_J345_same": dict(move=0.300, guide=0.080, mount=0.080, motors=rev),
        "split500_J345_same": dict(move=0.500, guide=0.080, mount=0.080, motors=rev),
    }
)
E = {**J4, **M}
extra = {
    "J45M": dict(motors=E),
    "split300_J5M": dict(move=0.300, guide=0.080, mount=0.080, motors=M),
    "split300_J45M": dict(move=0.300, guide=0.080, mount=0.080, motors=E),
    "J5_35": dict(motors={5: (3.5, 0)}),
}
CONFIG.update(extra)


def lump(m, d, b, w, xyz, r):
    if not w:
        return
    a = m.body_mass[b]
    delta = d.xmat[b].reshape(3, 3).T @ (xyz - d.xpos[b]) - m.body_ipos[b]
    R = np.empty(9)
    mj.mju_quat2Mat(R, m.body_iquat[b])
    R = R.reshape(3, 3)
    mat = (
        R @ np.diag(m.body_inertia[b]) @ R.T
        + a * w / (a + w) * ((delta @ delta) * np.eye(3) - np.outer(delta, delta))
        + 0.4 * w * r * r * np.eye(3)
    )
    eig, U = np.linalg.eigh(mat)
    if np.linalg.det(U) < 0:
        U[:, 2] *= -1
    assert min(eig) > 0
    mj.mju_mat2Quat(m.body_iquat[b], np.ascontiguousarray(U.ravel()))
    m.body_inertia[b] = eig
    m.body_ipos[b] += w / (a + w) * delta
    m.body_mass[b] += w


def set_mass(m, b, w):
    assert w > 0
    m.body_inertia[b] *= w / m.body_mass[b]
    m.body_mass[b] = w


def modify(m, d, heavy, remove=0.0, move=0.0, guide=0.0, mount=None, motors=None):
    for s in range(2):
        b0, j0 = 29 * s, 24 * s
        assert "ForeArmStructure" in m.body(b0 + 11).name
        if heavy:
            for b in range(b0 + 11, b0 + 30):
                set_mass(m, b, m.body_mass[b] * 1.764 / 1.30)
        if mount:
            set_mass(m, b0 + 9, mount)
        if remove or move:
            set_mass(m, b0 + 11, m.body_mass[b0 + 11] - move - remove + guide)
        if move:
            p = d.xanchor[j0 + 3]
            v = d.xanchor[j0 + 4] - p
            lump(
                m,
                d,
                b0 + 5,
                move,
                p
                + 0.055 * v / np.linalg.norm(v)
                + np.array([0, (-1 + 2 * s) * 0.065, 0]),
                0.035,
            )
        for k, (limit, dm) in (motors or {}).items():
            j = j0 + k - 1
            m.actuator_forcerange[j] = m.jnt_actfrcrange[j] = [-limit, limit]
            lump(
                m,
                d,
                m.body_parentid[m.jnt_bodyid[j]],
                dm,
                d.xanchor[j],
                0.048 if k <= 4 else 0.027,
            )
    mj.mj_setConst(m, mj.MjData(m))
    mj.mj_forward(m, d)
    snap = []
    for j in ARM:
        b = m.jnt_bodyid[j]
        w = m.body_subtreemass[b]
        r = d.subtree_com[b] - d.xanchor[j]
        arm = np.cross(r, [0.0, 0.0, 1.0]) @ d.xaxis[j]
        assert abs(arm * w * 9.81 - d.qfrc_bias[j]) < 1e-6
        snap.append(
            [
                ("R" if j < 7 else "L"),
                j % 24 + 1,
                w,
                *r,
                *d.xaxis[j],
                arm,
                d.qfrc_bias[j],
            ]
        )
    return snap


def digest(a):
    return hashlib.sha256(a).hexdigest()


def run(inputs, lag=0, smooth=0):
    case, mode, label = inputs
    folder = FINAL.parent / "stock" if mode == "stock" else FINAL
    record = json.loads((folder / (case + ".json")).read_text())
    notes = record["events"]["plan"]
    p = record["parameters"]
    if mode == "slow":
        p.update(acc=1.0, speed=1.0, lat=1.0)
    g = np.load(folder / (case + ".npz"))["goal"]
    if smooth:
        t = np.arange(-4 * smooth, 4 * smooth + 1)
        win = np.exp(-0.5 * (t / smooth) ** 2)
        for j in ARM:
            g[:, j] = np.convolve(
                np.pad(g[:, j], 4 * smooth, mode="edge"), win / win.sum(), mode="valid"
            )
    if lag:
        finger = np.delete(HAND, [0, 17])
        g[:, finger] = g[np.maximum(np.arange(len(g)) - lag, 0)[:, None], finger]
    m, d = build(case, p.get("offset"))
    snap = modify(m, d, mode == "heavy", **CONFIG[label])
    cap = m.actuator_forcerange[ARM, 1]
    assert np.all(cap <= m.jnt_actfrcrange[ARM, 1])
    arm, hand, bias, physical = filtered_goals(m, d, g, p)
    k = np.full(34, float(p.get("hfb", 3.0)))
    kd = np.full(34, float(p.get("hd", 0.01)))
    k[::17] = p.get("wfb", k[0])
    kd[::17] = p.get("wd", kd[0])
    limits = m.actuator_ctrlrange.T
    x = np.empty((len(g), 88))
    torque = np.empty((len(g), 14))
    applied = np.empty_like(torque)
    vels = np.empty_like(torque)
    u = np.empty(48)
    nc = 0
    key = m.jnt_bodyid[48]
    for i in range(len(g)):
        q, v = d.qpos[:48], d.qvel[:48]
        u[ARM] = (
            arm[i]
            + d.qfrc_bias[ARM] / m.actuator_gainprm[ARM, 0]
            + p.get("fb", 3.5) * (arm[i] - q[ARM])
            - p.get("damp", 0.024) * v[ARM]
        )
        u[HAND] = hand[i] + k * (hand[i] - bias - q[HAND]) - kd * v[HAND]
        np.clip(u, *limits, out=d.ctrl)
        mj.mj_step(m, d)
        x[i] = d.qpos[48:] / m.jnt_range[48:, 1]
        torque[i] = d.actuator_force[ARM]
        applied[i] = d.qfrc_actuator[ARM]
        vels[i] = d.qvel[ARM]
        if d.ncon and np.any((m.geom_bodyid[d.contact.geom] < key).all(axis=1)):
            nc += 1
    assert not np.any(d.warning.number) and np.allclose(
        torque, applied, rtol=0, atol=1e-8
    )
    assert np.all(abs(torque) <= cap + 1e-6)
    sha = digest(x.tobytes() + torque.tobytes())
    if not lag and not smooth and label == "base" and mode in ["fast", "stock"]:
        assert sha == record["row"]["sha"], sha
    row, _ = rescore(events(x), notes)
    sat = abs(torque) >= cap - 1e-6
    result = dict(
        case=case,
        mode=mode,
        design=label,
        **row,
        nonkey_ms=nc,
        ms=len(g),
        limit_ms=int(sat.any(axis=1).sum()),
        f1=round(twinkle_f1(x)["f1"], 6) if case == "twinkle" else "",
    )
    for name, values in [
        ("ready", abs(np.array([z[-1] for z in snap]))),
        ("cap", cap),
        ("peak", abs(torque).max(0)),
        ("rpm", abs(vels).max(0) * 30 / np.pi),
        ("sat_ms", sat.sum(0)),
    ]:
        for i, f in enumerate(values.reshape(2, 7).max(0)):
            result[f"J{i + 1}_{name}"] = (
                round(float(f), 6) if name != "sat_ms" else int(f)
            )
    result.update(
        goal_sha256=digest(g.tobytes()),
        plan_sha256=digest(json.dumps(sorted(notes), separators=(",", ":")).encode()),
        trace_sha256=sha,
    )
    return result, snap


def setup(root):
    global FINAL, SOURCE
    FINAL = root / "piano-loop" / "final"
    SOURCE = root / "orca-fusion" / "raised" / "orca-v2-piano"


def check(row):
    args = row["case"], row["mode"], row["design"]
    actual, _ = run(args, int(row["lag_ms"]), int(row["sigma_ms"]))
    for key, value in actual.items():
        if row[key] != ("" if value is None else str(value)):
            raise ValueError((args, key, row[key], value))
    return args


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "outputs",
        type=Path,
        help="external outputs directory with scene assets and frozen targets",
    )
    parser.add_argument(
        "--all", action="store_true", help="all cases including sensitivity rows"
    )
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    require(__debug__, "Do not disable assertions")
    require(mj.__version__ == "4.1.0", "Use MuJoCo 4.1.0")
    hashes = json.loads((D / "inputs.json").read_text(encoding="utf8"))["orca_inputs"]
    for name, expected in hashes.items():
        require(digest((args.outputs / name).read_bytes()) == expected, name)
    with (D / "orca.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    if not args.all:
        rows = [
            r
            for r in rows
            if r["case"] == "twinkle"
            and r["mode"] == "fast"
            and (r["design"], r["sigma_ms"]) in [("base", "0"), ("split300_J45M", "48")]
            and r["lag_ms"] == "0"
        ]
    require(len(rows) == (380 if args.all else 2), "Unexpected number of cases")
    with ProcessPoolExecutor(
        args.jobs, initializer=setup, initargs=(args.outputs,)
    ) as pool:
        print(len(list(pool.map(check, rows))), "ORCA runs verified")
