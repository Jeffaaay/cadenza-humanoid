from pathlib import Path
from copy import deepcopy
import argparse
import csv
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
import numpy as np

HERE = Path(__file__).resolve().parent

def add(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: str(v) for k,v in attrs.items()})

def nums(a):
    return ' '.join(f'{x:.10g}' for x in a)

def expand(path):
    root = ET.parse(path).getroot()
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag == 'include':
                index = list(parent).index(child)
                parent.remove(child)
                for n, element in enumerate(list(expand(path.parent / child.get('file')))):
                    parent.insert(index+n, element)
    return root

def assets(source, root, destination, folder, scale=None):
    for e in source:
        if e.get('file'):
            src = root / e.get('file')
            target = destination / 'assets' / folder / e.get('file')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
            e.set('file', target.relative_to(destination).as_posix())
        if scale and e.tag == 'mesh':
            e.set('scale', scale)

def piano(world):
    root = add(world, 'body', name='piano', pos='.66 0 .49')
    white = [n for n in range(21,109) if n % 12 in [0,2,4,5,7,9,11]]
    c = white.index(60)
    cy = -(25.5-c)*.0235
    add(root,'geom',name='piano_case',type='box',pos=f'.02 {cy} -.05',size='.14 .625 .023',rgba='.07 .08 .10 1',contype='2',conaffinity='1')
    keys=[]
    for note in range(21,109):
        w=note in white
        idx=white.index(note) if w else white.index(note-1)+.5
        y=-(idx-c)*.0235
        length=.15 if w else .09
        height=.0225 if w else .018
        top=0 if w else .0125
        angle=np.arctan((.01 if w else .008)/length)
        body=add(root,'body',name=f'key_{note}',pos=f'.075 {y} {top-height/2}')
        add(body,'joint',name=f'key_{note}',type='hinge',axis='0 -1 0',limited='true',range=f'0 {angle}',stiffness='2',springref=str(-np.pi/180),damping='.05',armature='.001',ref='0')
        add(body,'geom',name=f'key_{note}',type='box',pos=f'{-length/2} 0 0',size=f'{length/2} {(.0225 if w else .01)/2} {height/2}',mass='.04' if w else '.02',rgba='.91 .92 .89 1' if w else '.025 .03 .035 1',friction='.8 .005 .0001',contype='2',conaffinity='1',solref='.004 1')
        keys.append({'midi':note,'white':w,'max_angle':float(angle),'strike_point':[.61,y,.49+top]})
    return keys

def build(arm, orca, sts, out):
    out.mkdir(parents=True,exist_ok=True)
    root=ET.Element('mujoco',model='OpenArm2_ORCAv1_STS_screen')
    add(root,'compiler',angle='radian',eulerseq='XYZ',autolimits='true')
    add(root,'option',timestep='.001',integrator='implicitfast',cone='elliptic',iterations='60',gravity='0 0 -9.81')
    vis=add(root,'visual');add(vis,'global',offwidth='1280',offheight='720')
    add(vis,'headlight',ambient='.4 .4 .4',diffuse='.7 .7 .7')
    add(root,'statistic',center='.25 0 .55',extent='1.3')
    common=expand(arm/'v2/components/bimanual_common.xml')
    defaults=deepcopy(common.find('default'));root.append(defaults)
    asset=deepcopy(common.find('asset'));assets(asset,arm/'v2/assets',out,'openarm');root.append(asset)
    hand=ET.parse(orca/'v1/models/mjcf/orcahand_right.mjcf').getroot()
    hd=deepcopy(hand.find('default'));hd.set('class','orca')
    hd.remove(hd.find('mesh'))
    hd.find('joint').set('damping','.03')
    hd.find('position').set('kp','8')
    hd.find('position').set('kv','.06')
    hd.find('position').set('forcerange','-.30 .30')
    defaults.append(hd)
    ha=deepcopy(hand.find('asset'));assets(ha,orca/'v1/models/mjcf',out,'orca','0.001 0.001 0.001');asset.extend(ha)
    add(asset,'texture',type='skybox',builtin='gradient',rgb1='.22 .29 .37',rgb2='.06 .09 .14',width='512',height='3072')
    world=add(root,'worldbody');add(world,'light',pos='-.5 -.6 2',dir='.3 .2 -1')
    add(world,'geom',name='floor',type='plane',size='3 3 .1',rgba='.15 .18 .22 1')
    add(world,'geom',name='stand',type='box',pos='0 0 .43',size='.06 .06 .43',rgba='.21 .24 .28 1')
    base=add(world,'body',name='openarm_right_base_link',pos='0 0 .9',childclass='robot')
    base.extend(list(expand(arm/'v2/components/nominal_right_arm.xml')))
    ee=base.find('.//body[@name="openarm_right_ee_base_link"]')
    for e in list(ee):
        if e.tag in ['body','frame']:
            ee.remove(e)
    mount=add(ee,'body',name='adapter',pos='.0205 0 -.125',quat='0 1 0 0')
    add(mount,'geom',name='adapter_flange',type='cylinder',size='.033 .003',pos='0 0 .003',mass='.055',rgba='.05 .55 .61 1')
    add(mount,'geom',name='adapter_carrier',type='box',size='.071 .057 .002',pos='0 0 .020',mass='.175',rgba='.12 .41 .46 1')
    for x in [-.022,.022]:
        for y in [-.022,.022]:
            add(mount,'geom',type='cylinder',size='.004 .006',pos=f'{x} {y} .012',mass='.005',rgba='.5 .55 .58 1')
    hb=deepcopy(hand.find('worldbody/body'));hb.set('pos','-.04034 0 .06975');hb.set('childclass','orca');mount.append(hb)
    hb.remove(hb.find('inertial'))
    for geom in list(hb.findall('geom')):
        hb.remove(geom)
    add(hb,'geom',name='sts_bank_envelope',type='box',pos='.04034 0 .00365',size='.067 .0524 .0493',mass='1.26',rgba='.16 .21 .25 1',contype='1',conaffinity='3')
    add(hb,'geom',name='sts_wrist_neck',type='box',pos='.04034 0 .078',size='.032 .039 .025',mass='.06',rgba='.24 .29 .33 1',contype='1',conaffinity='3')
    for x in [-.065,.065]:
        add(hb,'geom',name=f'sts_bank_trim_{x}',type='box',pos=f'{.04034+x} 0 .00365',size='.002 .046 .045',rgba='.11 .42 .46 1',mass='0',contype='0',conaffinity='0')
    palm=hb.find('.//body[@name="right_palm"]')
    add(palm,'site',name='palm_frame',pos='0 0 0',size='.003',rgba='0 0 0 0')
    for f in ['thumb','index','middle','ring','pinky']:
        body=hb.find(f'.//body[@name="right_{f}_{"dp" if f=="thumb" else "ip"}"]')
        add(body,'site',name=f'{f}_tip',pos='.027 0 0' if f=='thumb' else '0 0 .028',size='.0025',rgba='0 0 0 0')
    actuators=add(root,'actuator')
    for a in expand(arm/'v2/components/actuators/position.xml').find('actuator'):
        if a.get('joint','').startswith('openarm_right_joint'):
            actuators.append(deepcopy(a))
    package=sts/'algorithms/cube_reorientation/params/hand_20261130'
    mapping={j['joint']:j for j in json.loads((package/'joint_mapping/joint_mapping.json').read_text())['joints']}
    response={r['joint']:r for r in csv.DictReader((package/'actuator_response/per_joint_response.csv').open())}
    contract=[]
    for a in hand.find('actuator'):
        a=deepcopy(a);name=a.get('joint');a.set('class','orca')
        lo,hi=map(float,a.get('ctrlrange').split())
        if name in mapping:
            m=mapping[name];r=response[name]
            ends=sorted(m['rad_per_tick']*np.array(m['usable_ticks'])+m['offset_rad'])
            lo=max(lo,ends[0]);hi=min(hi,ends[1]);a.set('ctrlrange',nums([lo,hi]))
            contract.append({'joint':name,'lower':lo,'upper':hi,'delay_s':float(r['dead_time_ms'])/1000,'vmax_rad_s':float(r['peak_speed_rad_s']),'accel_rad_s2':float(r['accel_limit_rad_s2']),'backlash_rad':5*abs(m['rad_per_tick'])})
        else:
            contract.append({'joint':name,'lower':lo,'upper':hi,'delay_s':.08,'vmax_rad_s':2.,'accel_rad_s2':8.,'backlash_rad':.01,'status':'wrist timing assumed, no community calibration'})
        actuators.append(a)
    root.append(deepcopy(hand.find('contact')))
    keys=piano(world)
    ET.indent(root);ET.ElementTree(root).write(out/'scene.xml',encoding='utf-8',xml_declaration=True)
    (out/'keys.json').write_text(json.dumps(keys,indent=2))
    (out/'actuators.json').write_text(json.dumps(contract,indent=2))
    shutil.copy2(HERE/'sources.lock.json',out/'sources.lock.json')
    lic=out/'licenses';lic.mkdir(exist_ok=True)
    for name,folder in [('openarm',arm),('orca',orca),('sts',sts)]:
        for file in folder.glob('LICENSE*'):
            shutil.copy2(file,lic/f'{name}-{file.name}')
    for file in (HERE/'licenses').glob('*'):
        if file.is_file():
            shutil.copy2(file,lic/file.name)
    if (sts/'hardware/LICENSE').is_file():
        shutil.copy2(sts/'hardware/LICENSE',lic/'sts-hardware-LICENSE')
    meta={'right_hand_only':True,'arm_dof':7,'hand_dof':17,'passive_keys':88,'adapter_mass_kg':.25,'adapter_CAD_solid_mass_kg':.2353,'sts_bank_mass_kg':1.32,'bank_envelope_mm':[134,104.8,98.6],'bank_status':'inferred pair of 134x52.4x98.6 mm housings plus wrist neck; individual upstream STLs are not registered assembly CAD','mount_status':'provisional rigid transform; flange features screened from CAD, mating pose and stack unverified','hand_transmission':'upstream joint actuators plus delayed acceleration/speed limited STS setpoint; tendon elasticity/friction not physically resolved','force_limit_Nm':.30,'force_limit_status':'unmeasured community nominal, not rated STS stall torque','mass_status':'unweighed hand estimate; adapter solid CAD mass + fastener allowance; test added 0.5 kg sensitivity','retained_arm_housing':'original wrist/gripper base inertia retained, pinch fingers and camera removed; likely conservative mass','community_timing_discrepancy':'README/per_joint CSV ~80 ms; upstream PPO servo.py uses45 ms; this screen uses per-joint CSV delays','scene_sha256':hashlib.sha256((out/'scene.xml').read_bytes()).hexdigest()}
    (out/'model_contract.json').write_text(json.dumps(meta,indent=2))
    print(json.dumps(meta,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--sources',type=Path,default=HERE.parents[1]/'work/orca-openarm/upstream');p.add_argument('--out',type=Path,default=HERE/'build');p.add_argument('--openarm',type=Path);p.add_argument('--orca',type=Path);p.add_argument('--sts',type=Path)
    a=p.parse_args();build(a.openarm or a.sources/'openarm',a.orca or a.sources/'orca',a.sts or a.sources/'sts',a.out.resolve())
