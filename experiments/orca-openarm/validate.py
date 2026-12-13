from pathlib import Path
import argparse
import json
import numpy as np
from run import run

HERE=Path(__file__).resolve().parent

def validate(model,out,video):
    cfg=json.loads((HERE/'press-config.json').read_text())
    results={}
    for label,kwargs in [('sweep',dict(mode='sweep')),('nominal',{}),('no-contact',dict(no_contact=True)),('no-motion',dict(no_motion=True)),('heavy',dict(extra_mass=.5)),('delay-150pct',dict(delay_scale=1.5))]:
        results[label]=run(model,out/label,video=video and label in ['sweep','nominal'],configuration=cfg if label!='sweep' else None,**({'mode':'press'}|kwargs))
    trace=np.load(out/'sweep/sweep-trace.npz');data=trace['data'];cols=list(trace['columns'])
    specs=json.loads((model/'actuators.json').read_text())
    movement={}
    for j,spec in enumerate(specs):
        t=data[:,0];x=data[:,cols.index(spec['joint'])]
        window=x[(t>=2+j)&(t<3.7+j)]
        movement[spec['joint']]=float(np.ptp(window))
    checks={'finite_and_no_warnings':all(r['finite_state'] and not r['warnings'] for r in results.values()),'all_17_joints_move_over_0.05rad':all(v>.05 for v in movement.values()),'nominal_5_notes_5_releases':results['nominal']['piano_pass'],'no_contact_no_notes':not results['no-contact']['events'],'no_motion_no_notes':not results['no-motion']['events'],'nominal_timing_within_100ms':results['nominal']['timing_pass']}
    summary={'checks':checks,'all_checks_pass':all(checks.values()),'joint_movement_rad':movement,'runs':{k:{field:r.get(field) for field in ['mode','finite_state','warnings','piano_pass','timing_pass','onset_delay_s','ik_position_error_m','ik_orientation_error_deg','arm_peak_tracking_error_deg','arm_peak_actuator_torque_Nm','hand_mass_kg','adapter_mass_kg','events','scene_sha256']} for k,r in results.items()},'criteria':'Frozen before these six recorded runs. Timing<=100ms from command is exploratory project criterion, not manufacturer spec. Tune history retained separately. No RL or physical validation.'}
    (out/'validation.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(checks,indent=2));return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,default=HERE/'build');p.add_argument('--out',type=Path,default=HERE/'runs/validation');p.add_argument('--video',action='store_true');a=p.parse_args();s=validate(a.model,a.out,a.video)
    raise SystemExit(0 if s['all_checks_pass'] else 2)
