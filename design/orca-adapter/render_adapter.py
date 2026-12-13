from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET
import numpy as np
import mujoco
import trimesh
from PIL import Image, ImageDraw, ImageFont

def render(folder):
    files=sorted(folder.glob('0*.stl'))
    report=json.loads((folder/'cad-checks.json').read_text())
    for item,file in zip(report['parts'],files):
        mesh=trimesh.load(file)
        item['mesh_bounds_mm']=mesh.bounds.tolist()
        item['mesh_watertight']=bool(mesh.is_watertight)
    (folder/'cad-checks.json').write_text(json.dumps(report,indent=2))
    frames=[]
    for exploded in [False,True]:
        root=ET.Element('mujoco');ET.SubElement(root,'compiler',angle='radian')
        visual=ET.SubElement(root,'visual');ET.SubElement(visual,'global',offwidth='1000',offheight='760')
        ET.SubElement(visual,'headlight',ambient='.3 .3 .3',diffuse='.4 .4 .4')
        assets=ET.SubElement(root,'asset');world=ET.SubElement(root,'worldbody')
        ET.SubElement(assets,'texture',type='skybox',builtin='gradient',rgb1='.88 .91 .93',rgb2='.88 .91 .93',width='512',height='3072')
        ET.SubElement(world,'light',pos='.1 -.2 .7',dir='-.2 .2 -1',diffuse='.4 .4 .4')
        ET.SubElement(world,'geom',type='plane',size='1 1 .01',pos='0 0 -.006',rgba='.88 .91 .93 1')
        for i,file in enumerate(files):
            ET.SubElement(assets,'mesh',name=f'p{i}',file=str(file.resolve()),scale='.001 .001 .001')
            offset=[0,0,0]
            if exploded:
                if i==1:offset[2]=.035
                if i==2:offset=[0,-.035,.085]
                if i==3:offset=[0,.035,.085]
            color=['.34 .42 .48 1','.06 .55 .60 1','.85 .89 .89 1','.85 .89 .89 1'][i]
            ET.SubElement(world,'geom',type='mesh',mesh=f'p{i}',pos=' '.join(map(str,offset)),rgba=color,contype='0',conaffinity='0')
        m=mujoco.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'));d=mujoco.MjData(m);mujoco.mj_forward(m,d)
        ren=mujoco.Renderer(m,760,1000);cam=mujoco.MjvCamera();cam.lookat[:]=[0,0,.03 if not exploded else .055];cam.distance=.30 if not exploded else .43;cam.azimuth=135;cam.elevation=-33
        ren.update_scene(d,camera=cam);frames.append(Image.fromarray(ren.render()));ren.close()
    canvas=Image.new('RGB',(2000,1000),'#e0e8ed');draw=ImageDraw.Draw(canvas)
    font_path=Path('C:/Windows/Fonts/msyh.ttc')
    font=lambda n:ImageFont.truetype(str(font_path),n) if font_path.exists() else ImageFont.load_default(size=n)
    draw.text((65,28),'OpenArm × ORCA STS｜短转接件与可拆外罩',font=font(42),fill='#153849')
    for i,frame in enumerate(frames):canvas.paste(frame,(1000*i,125))
    draw.text((65,90),'装配外观 · 24 mm 高度',font=font(27),fill='#153849')
    draw.text((1050,90),'拆装层次 · 外罩 / 托板 / 臂侧座',font=font(27),fill='#153849')
    draw.text((65,900),'金属承担载荷；后侧留走线口；外罩分成两片。',font=font(27),fill='#153849')
    draw.text((65,945),'概念 CAD：手侧安装孔、定位面、工具空间与承载尚未验证，请勿直接加工。',font=font(27),fill='#8b4f26')
    canvas.save(folder/'adapter-concept.png')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);a=p.parse_args();render(a.folder)
