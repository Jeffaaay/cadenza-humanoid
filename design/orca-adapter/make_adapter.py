from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE=Path(__file__).resolve().parent

def plate(width,depth,height,z,radius=7):
    return cq.Workplane('XY').box(width,depth,height,centered=(True,True,False)).edges('|Z').fillet(radius).translate((0,0,z))

def cylinder(radius,height,x=0,y=0,z=0):
    return cq.Workplane('XY').circle(radius).extrude(height).translate((x,y,z))

def build(out):
    out.mkdir(parents=True,exist_ok=True)
    base=cylinder(32,6).cut(cylinder(20.2,6))
    flange=[]
    for degrees in [30,90,150,210,270,330]:
        x=25*math.cos(math.radians(degrees));y=25*math.sin(math.radians(degrees))
        base=base.cut(cylinder(1.7,6,x,y)).cut(cylinder(3.25,3,x,y,3))
        flange.append([round(x,6),round(y,6)])
    posts=[]
    for x in [-20.5,20.5]:
        for y in [-20.5,20.5]:
            base=base.union(cylinder(4.5,12,x,y,6))
            base=base.cut(cylinder(1.65,10,x,y,8))
            posts.append([x,y])
    carrier=plate(142,114,4,18).cut(cylinder(18,4,z=18))
    for x,y in posts:
        carrier=carrier.cut(cylinder(2.25,4,x,y,18)).cut(cylinder(4,2,x,y,20))
    for x in [-55,55]:
        for y in [-34,34]:
            slot=cq.Workplane('XY').center(x,y).slot2D(20,4.5,0).extrude(4).translate((0,0,18))
            carrier=carrier.cut(slot)
    for x in [-65,65]:
        for y in [-45,45]:
            carrier=carrier.cut(cylinder(1.25,4,x,y,18))
    outer=cq.Workplane('XY').circle(34).workplane(offset=16).rect(154,126).loft(combine=True,ruled=True).union(cq.Workplane('XY').box(154,126,6,centered=(True,True,False)).translate((0,0,16)))
    inner=cq.Workplane('XY').circle(32.1).workplane(offset=16).rect(150,122).loft(combine=True,ruled=True).union(cq.Workplane('XY').box(150,122,8,centered=(True,True,False)).translate((0,0,16)))
    shell=outer.cut(inner)
    cap=plate(154,126,2,22,1).cut(plate(124,96,3,21.5,3))
    shell=shell.union(cap)
    for x in [-65,65]:
        for y in [-45,45]:
            shell=shell.cut(cylinder(1.6,4,x,y,21))
    shell=shell.cut(cq.Workplane('XY').box(20,80,12).translate((0,-40,9)))
    front=shell.intersect(cq.Workplane('XY').box(180,90,60).translate((0,-45.25,15)))
    back=shell.intersect(cq.Workplane('XY').box(180,90,60).translate((0,45.25,15)))
    parts=[('01_arm_flange_CONCEPT',base,'aluminium',.0027,'#70838f'),('02_hand_carrier_INTERFACE_PENDING',carrier,'aluminium',.0027,'#23a5ad'),('03_cover_front_FIT_ONLY',front,'printed_shell',.00124,'#f0f0e9'),('04_cover_back_FIT_ONLY',back,'printed_shell',.00124,'#d8e3e4')]
    assembly=cq.Assembly(name='ORCA_STS_OpenArm_CONCEPT')
    metrics=[]
    for name,shape,material,density,color in parts:
        cq.exporters.export(shape,str(out/f'{name}.step'))
        cq.exporters.export(shape,str(out/f'{name}.stl'),tolerance=.15,angularTolerance=.15)
        assembly.add(shape,name=name,color=cq.Color(color))
        bb=shape.val().BoundingBox()
        metrics.append({'part':name,'valid_solid':shape.val().isValid(),'solids':len(shape.solids().vals()),'material_assumption':material,'volume_mm3':shape.val().Volume(),'solid_mass_g':shape.val().Volume()*density,'bounding_box_mm':[bb.xlen,bb.ylen,bb.zlen]})
    assembly.export(str(out/'adapter-assembly-CONCEPT.step'))
    overlap={}
    for i in range(len(parts)):
        for j in range(i+1,len(parts)):
            result=parts[i][1].intersect(parts[j][1])
            overlap[f'{parts[i][0]} / {parts[j][0]}']=sum(s.Volume() for s in result.solids().vals())
    report={'status':'concept only; not released for manufacture','flange_evidence':'six dia3.4 cylindrical holes on PCD50 observed in OpenArm2 end-efector_base_4310 STEP; mating function, thread, depth and handed pose require confirmation','openarm_source_STEP_sha256':'0f97a5fb308d5b09353aa67bbd32d7c08e55dc5629bcbe20c12f71c82ef13c94','flange_hole_xy_mm':flange,'stack_height_mm':24,'carrier_mm':[142,114,4],'carrier_slots':'four 20x4.5 mm slots are proposed adapter features, NOT measured ORCA mounting holes','shell':'two 2 mm nominal lofted half covers, removable M2.5 concept fixings and 20x12 mm rear cable opening','parts':metrics,'total_solid_mass_g':sum(m['solid_mass_g'] for m in metrics),'unknowns':['full assembled STS cage pose and screw-hole coordinates','OpenArm delivered wrist revision, thread engagement and locating surface','cable connector sizes, bend radius, cooling openings','static stiffness, fastener strength, fatigue, printed tolerances','cover removal/tool access with physical cage installed']}
    report['internal_part_overlap_mm3']=overlap
    report['internal_overlap_check_pass']=max(overlap.values())<.01
    (out/'cad-checks.json').write_text(json.dumps(report,indent=2))
    with (out/'adapter-bom.csv').open('w',newline='',encoding='utf-8-sig') as file:
        w=csv.writer(file);w.writerow(['item','qty','material_or_size','status'])
        for name,shape,mat,density,color in parts:w.writerow([name,1,mat,'concept'])
        w.writerows([['Arm mounting screws',6,'M3, length TBD','confirm existing threaded interface'],['Carrier mounting screws',4,'M4, length TBD','new internal adapter interface'],['Cover screws',4,'M2.5, length TBD','new internal adapter interface'],['Hand mounting blocks/fasteners',4,'TBD after cage measurement','not designed'],['Cable strain relief',1,'TBD after connector choice','not designed']])
    plt.rcParams['font.family']=['Microsoft YaHei','DejaVu Sans']
    fig=plt.figure(figsize=(15,7.5),facecolor='#eef2f4')
    for panel,exploded in [(1,False),(2,True)]:
        ax=fig.add_subplot(1,2,panel,projection='3d');ax.set_facecolor('#eef2f4')
        for n,(name,shape,mat,density,color) in enumerate(parts):
            verts,faces=shape.val().tessellate(.35)
            points=np.array([v.toTuple() for v in verts])
            if exploded:
                if n==1:points[:,2]+=30
                if n==2:points[:,1]-=30;points[:,2]+=57
                if n==3:points[:,1]+=30;points[:,2]+=57
            mesh=Poly3DCollection(points[np.array(faces)],facecolors=color,linewidths=0,shade=True,alpha=1.)
            ax.add_collection3d(mesh)
        ax.set(xlim=(-105,105),ylim=(-105,105),zlim=(-8,120))
        ax.set_box_aspect((1,1,.64));ax.view_init(28,-55);ax.set_axis_off()
        ax.set_title('装配外观 · 24 mm 短转接' if not exploded else '拆装顺序 · 外罩 / 托板 / 臂侧座',fontsize=17,pad=10)
    fig.suptitle('OpenArm × ORCA STS｜金属承力，外罩独立拆卸',fontsize=23,x=.5,y=.97)
    fig.text(.055,.09,'① 臂侧：6×Ø3.4，PCD 50（来自 CAD，螺纹待核）\n② 手侧：142×114 托板，滑槽位置为设计提案，需核对电机架',fontsize=12,color='#244352')
    fig.text(.55,.09,'③ 后侧走线开口，半片外罩可单独拆下\n概念 CAD：接口未冻结，未做强度/刚度或实物装配验证',fontsize=12,color='#244352')
    fig.savefig(out/'adapter-concept.png',dpi=140,bbox_inches='tight')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'exports');a=p.parse_args();build(a.out)
