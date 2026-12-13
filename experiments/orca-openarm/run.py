from pathlib import Path
from collections import deque
import argparse
import hashlib
import json
import numpy as np
import mujoco
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE=Path(__file__).resolve().parent
FINGERS=('thumb','index','middle','ring','pinky')

class STS:
    def __init__(self, specs, q, dt, delay_scale=1.):
        self.dt=dt
        self.vmax=np.array([s['vmax_rad_s'] for s in specs])
        self.acc=np.array([s['accel_rad_s2'] for s in specs])
        self.half=np.array([s['backlash_rad'] for s in specs])/2
        self.delays=np.rint(np.array([s['delay_s'] for s in specs])*delay_scale/dt).astype(int)
        length=int(max(self.delays))+1
        self.buffer=deque([q.copy() for _ in range(length)],maxlen=length)
        self.p=q.copy();self.v=np.zeros(len(q));self.y=q.copy()

    def step(self,cmd):
        self.buffer.appendleft(cmd.copy())
        delayed=np.array([self.buffer[d][i] for i,d in enumerate(self.delays)])
        e=delayed-self.p
        desired=np.sign(e)*np.minimum(self.vmax,np.minimum(np.sqrt(2*self.acc*abs(e)),abs(e)/self.dt))
        self.v+=np.clip(desired-self.v,-self.acc*self.dt,self.acc*self.dt)
        self.p+=self.v*self.dt
        self.y=np.minimum(np.maximum(self.y,self.p-self.half),self.p+self.half)
        return self.y.copy()

class Robot:
    def __init__(self,folder,extra_mass=0.,delay_scale=1.,no_contact=False):
        self.folder=folder
        self.m=mujoco.MjModel.from_xml_path(str(folder/'scene.xml'))
        self.d=mujoco.MjData(self.m);self.s=mujoco.MjData(self.m)
        if extra_mass:
            b=self.m.body('right_tower').id
            ratio=(self.m.body_mass[b]+extra_mass)/self.m.body_mass[b]
            self.m.body_mass[b]+=extra_mass;self.m.body_inertia[b]*=ratio
            mujoco.mj_setConst(self.m,self.d)
        if no_contact:
            for i in range(self.m.ngeom):
                if self.m.geom(i).name.startswith('key_'):
                    self.m.geom_contype[i]=0;self.m.geom_conaffinity[i]=0
        self.specs=json.loads((folder/'actuators.json').read_text())
        self.aa=np.arange(7);self.aq=np.array([self.m.joint(f'openarm_right_joint{i}').qposadr[0] for i in range(1,8)])
        self.ha=np.arange(7,24);self.hq=np.array([self.m.joint(s['joint']).qposadr[0] for s in self.specs])
        self.kq=np.array([self.m.joint(f'key_{i}').qposadr[0] for i in range(21,109)])
        self.kmax=np.array([k['max_angle'] for k in json.loads((folder/'keys.json').read_text())])
        self.rest=self.m.qpos0[self.hq].copy()
        self.rest=np.clip(self.rest,self.m.actuator_ctrlrange[self.ha,0],self.m.actuator_ctrlrange[self.ha,1])
        self.home=np.array([.7,.5,0.,1.4,0.,0.,0.])
        self.dt=self.m.opt.timestep;self.delay_scale=delay_scale
        self.servo=STS(self.specs,self.rest,self.dt,delay_scale)
        self.max_arm=np.zeros(7);self.max_hand=np.zeros(17);self.events=[];self.active=np.zeros(88,dtype=bool)
        self.contacts={};self.samples=[];self.max_qvel=0.;self.max_arm_error=0.;self.last_target=None

    def hand_index(self,name):
        return next(i for i,s in enumerate(self.specs) if s['joint']==f'right_{name}')

    def set_hand(self,**joints):
        q=self.rest.copy()
        for name,v in joints.items():q[self.hand_index(name)]=v
        return np.clip(q,self.m.actuator_ctrlrange[self.ha,0],self.m.actuator_ctrlrange[self.ha,1])

    def kinematics(self,aq,hq):
        self.s.qpos[:]=self.m.qpos0
        self.s.qpos[self.aq]=aq;self.s.qpos[self.hq]=hq
        mujoco.mj_forward(self.m,self.s)

    def solve(self,target,hand,tip='index',seed=None):
        R=Rotation.from_euler('y',30,degrees=True).as_matrix()@np.column_stack(([0,-1,0],[0,0,-1],[1,0,0]))
        lo=self.m.actuator_ctrlrange[self.aa,0]+.005;hi=self.m.actuator_ctrlrange[self.aa,1]-.005
        rng=np.random.default_rng(7);best=None
        for attempt in range(16):
            x=np.clip(seed if attempt==0 and seed is not None else self.home if attempt==0 else rng.uniform(lo,hi),lo,hi)
            def residual(q):
                self.kinematics(q,hand)
                pos=self.s.site(f'{tip}_tip').xpos
                r=self.s.body('right_palm').xmat.reshape(3,3)
                return np.r_[6*(pos-target),.5*Rotation.from_matrix(R@r.T).as_rotvec(),.0002*(q-x)]
            fit=least_squares(residual,x,bounds=(lo,hi),max_nfev=140,ftol=1e-9,xtol=1e-9,gtol=1e-9)
            res=residual(fit.x);score=np.linalg.norm(res[:6])
            penetration=max([max(0.,-c.dist-.001) for c in self.s.contact] or [0.])
            score+=100*penetration
            if best is None or score<best[0]:best=(score,fit.x.copy())
            if score<.0005:break
        self.kinematics(best[1],hand)
        self.ik_orientation_error_deg=float(np.rad2deg(Rotation.from_matrix(R@self.s.body('right_palm').xmat.reshape(3,3).T).magnitude()))
        return best[1],float(np.linalg.norm(self.s.site(f'{tip}_tip').xpos-target))

    def initialize(self,arm,hand):
        self.d.qpos[self.aq]=arm;self.d.qpos[self.hq]=hand
        self.servo=STS(self.specs,hand,self.dt,self.delay_scale)
        self.home=arm.copy();self.rest=hand.copy()
        mujoco.mj_forward(self.m,self.d)

    def step(self,arm,hand):
        ff=self.d.qfrc_bias[self.aq]
        ctrl=arm+ff/self.m.actuator_gainprm[self.aa,0]
        self.d.ctrl[self.aa]=np.clip(ctrl,self.m.actuator_ctrlrange[self.aa,0],self.m.actuator_ctrlrange[self.aa,1])
        self.d.ctrl[self.ha]=self.servo.step(hand)
        mujoco.mj_step(self.m,self.d)
        self.max_arm=np.maximum(self.max_arm,abs(self.d.actuator_force[self.aa]))
        self.max_hand=np.maximum(self.max_hand,abs(self.d.actuator_force[self.ha]))
        self.max_qvel=max(self.max_qvel,float(max(abs(self.d.qvel))))
        self.max_arm_error=max(self.max_arm_error,float(max(abs(self.d.qpos[self.aq]-arm))))
        stroke=self.d.qpos[self.kq]/self.kmax
        for i in np.where((stroke>=.9)&~self.active)[0]:
            self.events.append({'time_s':float(self.d.time),'midi':int(i+21),'type':'on'});self.active[i]=True
        for i in np.where((stroke<.2)&self.active)[0]:
            self.events.append({'time_s':float(self.d.time),'midi':int(i+21),'type':'off'});self.active[i]=False
        for contact in self.d.contact:
            names=[]
            for g in [contact.geom1,contact.geom2]:
                n=self.m.geom(g).name
                names.append(n if n else self.m.body(self.m.geom_bodyid[g]).name)
            if 'floor' in names or any(n.startswith('key_') for n in names) or 'sts_bank_envelope' in names:
                name=' / '.join(sorted(names));self.contacts[name]=self.contacts.get(name,0)+1
        if round(self.d.time/self.dt)%10==0:
            self.samples.append(np.r_[self.d.time,self.d.qpos[self.aq],self.d.qpos[self.hq],self.d.ctrl[self.ha],stroke,self.d.actuator_force[self.aa]])

    def report(self):
        return {'time_s':float(self.d.time),'finite_state':bool(np.isfinite(self.d.qpos).all() and np.isfinite(self.d.qvel).all()),'warnings':{mujoco.mjtWarning(i).name:int(w.number) for i,w in enumerate(self.d.warning) if w.number},'arm_peak_actuator_torque_Nm':self.max_arm.tolist(),'arm_peak_tracking_error_deg':float(np.rad2deg(self.max_arm_error)),'hand_peak_joint_actuator_torque_Nm':self.max_hand.tolist(),'max_joint_speed_rad_s':self.max_qvel,'events':self.events,'contacts_steps':self.contacts,'hand_mass_kg':float(self.m.body_subtreemass[self.m.body('right_tower').id]),'adapter_mass_kg':float(self.m.body_mass[self.m.body('adapter').id]),'scene_sha256':hashlib.sha256((self.folder/'scene.xml').read_bytes()).hexdigest()}

def camera(close=False):
    c=mujoco.MjvCamera();c.lookat[:]=[.32,0,.6] if not close else [.61,0,.52]
    c.distance=1.55 if not close else .55;c.azimuth=135;c.elevation=-25 if not close else -35
    return c

def run(folder,out,mode='sweep',video=False,extra_mass=0.,delay_scale=1.,no_contact=False,configuration=None,no_motion=False):
    out.mkdir(parents=True,exist_ok=True)
    robot=Robot(folder,extra_mass,delay_scale,no_contact)
    cfg=configuration or {}
    rest=robot.set_hand(index_mcp=.2,index_pip=.35)
    if mode=='press':
        rest=robot.set_hand(index_mcp=.25,index_pip=.5,middle_mcp=1.0,middle_pip=1.4,ring_mcp=1.,ring_pip=1.4,pinky_mcp=1.,pinky_pip=1.4,thumb_pip=.5,thumb_dip=.7)
    for name,value in cfg.get('rest',{}).items():rest[robot.hand_index(name)]=value
    target=np.array(cfg.get('target',[.61,0,.60 if mode=='sweep' else .510]))
    arm,error=robot.solve(target,rest)
    robot.initialize(arm,rest)
    renderer=mujoco.Renderer(robot.m,height=720,width=1280) if video else None
    writer=None
    if video:
        import imageio.v2 as imageio
        writer=imageio.get_writer(out/f'{mode}.mp4',fps=30,codec='libx264',quality=8)
    duration=22. if mode=='sweep' else 10.
    press=rest.copy()
    for name,value in cfg.get('press',{'index_mcp':.48,'index_pip':.65}).items():press[robot.hand_index(name)]=value
    planned=[]
    for step in range(round(duration/robot.dt)):
        t=step*robot.dt;cmd=rest.copy()
        if mode=='sweep' and 2<=t<19:
            j=int(t-2);phase=(t-2)%1
            amplitude=min(.20,robot.specs[j]['upper']-rest[j]-.01)
            cmd[j]+=max(0.,amplitude)*np.sin(np.pi*phase)**2
        elif mode=='press' and 2<=t<8:
            phase=(t-2)%1.2
            if phase<.6:cmd=press.copy()
            if abs(phase)<robot.dt/2:planned.append({'time_s':t,'midi':60})
        robot.step(arm,rest if no_motion else cmd)
        if video and step%33==0:
            renderer.update_scene(robot.d,camera=camera(mode=='press'))
            frame=renderer.render()
            from PIL import Image,ImageDraw,ImageFont
            im=Image.fromarray(frame);draw=ImageDraw.Draw(im);draw.rectangle((0,0,1280,58),fill='#102331')
            draw.text((20,15),f'OpenArm 2.0 + ORCA v1 / STS   |   {mode}   {t:4.1f}s   |   estimated housing + mass',fill='white',font=ImageFont.load_default(size=21))
            writer.append_data(np.asarray(im))
            if step==99:
                im.save(out/f'{mode}-preview.png')
    if writer:writer.close();renderer.close()
    result=robot.report();result.update({'mode':mode,'ik_position_error_m':error,'ik_orientation_error_deg':robot.ik_orientation_error_deg,'palm_pitch_deg':30,'initial_target':target.tolist(),'arm_target':arm.tolist(),'rest':rest.tolist(),'press':press.tolist(),'planned':planned,'extra_mass_kg':extra_mass,'delay_scale':delay_scale,'no_contact':no_contact,'piano_success_criterion':'5 C4 onsets, no other key onsets, 5 releases; diagnostic script, no learned policy','evidence_level':'rigid body simulation only'})
    result['piano_pass']=mode=='press' and [e['midi'] for e in result['events'] if e['type']=='on']==[60]*5 and sum(e['type']=='off' for e in result['events'])==5
    result['no_motion']=no_motion
    ons=[e['time_s'] for e in result['events'] if e['type']=='on' and e['midi']==60]
    result['onset_delay_s']=[a-b['time_s'] for a,b in zip(ons,planned)] if len(ons)==len(planned) else None
    result['timing_pass']=bool(result['piano_pass'] and result['onset_delay_s'] and max(abs(t) for t in result['onset_delay_s'])<=.10)
    (out/f'{mode}.json').write_text(json.dumps(result,indent=2))
    columns=['time_s']+[f'arm_q{i+1}' for i in range(7)]+[s['joint'] for s in robot.specs]+['setpoint_'+s['joint'] for s in robot.specs]+[f'key_{i}_stroke' for i in range(21,109)]+[f'arm_tau{i+1}' for i in range(7)]
    np.savez_compressed(out/f'{mode}-trace.npz',data=np.array(robot.samples),columns=columns)
    print(json.dumps({k:result[k] for k in ['mode','finite_state','warnings','ik_position_error_m','hand_mass_kg','arm_peak_tracking_error_deg','arm_peak_actuator_torque_Nm','events','piano_pass']},indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,default=HERE/'build');p.add_argument('--out',type=Path,default=HERE/'runs/nominal');p.add_argument('--mode',choices=['sweep','press'],default='sweep');p.add_argument('--video',action='store_true');p.add_argument('--extra-mass',type=float,default=0.);p.add_argument('--delay-scale',type=float,default=1.);p.add_argument('--no-contact',action='store_true');p.add_argument('--no-motion',action='store_true');p.add_argument('--config',type=Path)
    a=p.parse_args();run(a.model,a.out,a.mode,a.video,a.extra_mass,a.delay_scale,a.no_contact,json.loads(a.config.read_text()) if a.config else None,a.no_motion)
