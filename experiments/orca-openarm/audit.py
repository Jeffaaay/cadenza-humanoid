from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import mujoco
from run import Robot

HERE = Path(__file__).resolve().parent
RATED_TORQUE_NM = np.array([20, 20, 9, 9, 3, 3, 3])


def audit(model, baseline, out):
    spec = json.loads(baseline.read_text())
    scene_hash = hashlib.sha256((model/'scene.xml').read_bytes()).hexdigest()
    if scene_hash != spec['scene_sha256']:
        raise ValueError('Model differs from the recorded baseline; create a new baseline first')
    robot = Robot(model)
    arm, rest, press = [np.array(spec[key]) for key in ['arm_target', 'rest', 'press']]
    robot.initialize(arm, rest)
    contacts, forces, strokes = {}, [], []
    for step in range(round(10/robot.dt)):
        t = step*robot.dt
        command = press if 2 <= t < 8 and (t-2) % 1.2 < .6 else rest
        robot.step(arm, command)
        forces.append(robot.d.actuator_force.copy())
        strokes.append([robot.d.time, robot.d.qpos[robot.kq[60-21]]/robot.kmax[60-21]])
        for index, contact in enumerate(robot.d.contact):
            names = [robot.m.geom(g).name or robot.m.body(robot.m.geom_bodyid[g]).name for g in [contact.geom1, contact.geom2]]
            pair = ' / '.join(sorted(names))
            data = contacts.setdefault(pair, {'steps': 0, 'min_distance_m': float(contact.dist), 'first_s': robot.d.time, 'last_s': robot.d.time, 'max_normal_force_N': 0.})
            data['steps'] += 1
            data['min_distance_m'] = min(data['min_distance_m'], float(contact.dist))
            data['last_s'] = robot.d.time
            force = np.zeros(6)
            mujoco.mj_contactForce(robot.m, robot.d, index, force)
            data['max_normal_force_N'] = max(data['max_normal_force_N'], float(force[0]))
    forces, strokes = np.array(forces), np.array(strokes)
    peak = np.max(abs(forces[:, :7]), axis=0)
    ids = []
    for b in range(robot.m.nbody):
        parent = b
        while parent and parent != robot.m.body('adapter').id:
            parent = robot.m.body_parentid[parent]
        if parent == robot.m.body('adapter').id:
            ids.append(b)
    mass = robot.m.body_mass[ids]
    com = np.average(robot.d.xipos[ids], axis=0, weights=mass)
    joint7 = robot.m.joint('openarm_right_joint7').id
    moment = np.cross(com-robot.d.xanchor[joint7], np.array([0, 0, -9.81*sum(mass)]))
    onset = [event['time_s'] for event in robot.events if event['type'] == 'on']
    delay = [a-b['time_s'] for a, b in zip(onset, spec['planned'])]
    checks = {
        'recorded_events_reproduced': robot.events == spec['events'],
        'onset_within_100ms': len(onset) == 5 and max(abs(v) for v in delay) <= .1,
        'arm_below_rated_torque_in_this_pose': bool(np.all(peak <= RATED_TORQUE_NM)),
        'only_expected_key_contact': set(contacts) == {'key_60 / right_index_ip'},
    }
    result = {
        'scene_sha256': scene_hash, 'checks': checks, 'all_checks_pass': all(checks.values()),
        'events': robot.events, 'onset_delay_s': delay, 'all_contacts': contacts,
        'arm_rated_torque_Nm': RATED_TORQUE_NM.tolist(), 'arm_peak_torque_Nm': peak.tolist(),
        'arm_time_over_rated_s': (np.sum(abs(forces[:, :7]) > RATED_TORQUE_NM, axis=0)*robot.dt).tolist(),
        'hand_time_at_assumed_torque_cap_s': (np.sum(abs(forces[:, 7:]) >= .29999, axis=0)*robot.dt).tolist(),
        'first_press_max_normalized_key_stroke': float(np.max(strokes[(strokes[:, 0] >= 2) & (strokes[:, 0] < 2.6), 1])),
        'J7_initial_hold_mean_Nm': float(np.mean(forces[:round(2/robot.dt), 6])),
        'payload_mass_kg': float(sum(mass)), 'payload_com_world_m': com.tolist(),
        'payload_gravity_moment_J7_Nm': float(np.dot(moment, robot.d.xaxis[joint7])),
        'J7_axis_world': robot.d.xaxis[joint7].tolist(), 'J7_origin_world_m': robot.d.xanchor[joint7].tolist(),
        'torque_source': 'https://docs.openarm.dev/hardware/openarm-2.0/motor/',
        'motor_mapping': 'Pinned shared_right_arm.xml: J1/J2 DM8009, J3/J4 DM4340, J5/J6/J7 DM4310',
        'limits': '10-second model screen; no thermal model, manufacturing validation or actual robot measurement',
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(checks, indent=2))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path, default=HERE/'build')
    parser.add_argument('--baseline', type=Path, default=HERE/'results/nominal.json')
    parser.add_argument('--out', type=Path, default=HERE/'runs/audit.json')
    args = parser.parse_args()
    result = audit(args.model, args.baseline, args.out)
    raise SystemExit(0 if result['all_checks_pass'] else 2)
