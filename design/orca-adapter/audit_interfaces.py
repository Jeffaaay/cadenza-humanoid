from pathlib import Path
import argparse
import hashlib
import json
import cadquery as cq
import numpy as np
import trimesh
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from cadquery.occ_impl.importers.assembly import _get_name

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assembly_parts(path):
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.SetColorMode(False)
    reader.ReadFile(str(path))
    doc = TDocStd_Document(TCollection_ExtendedString('XmlXCAF'))
    reader.Transfer(doc)
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence()
    tool.GetFreeShapes(free)
    records = []

    def visit(label, parent, names):
        loc = parent*cq.Location(tool.GetLocation_s(label))
        ref = TDF_Label()
        if tool.IsReference_s(label):
            tool.GetReferredShape_s(label, ref)
        else:
            ref = label
        name = _get_name(ref)
        children = TDF_LabelSequence()
        tool.GetComponents_s(ref, children)
        if children.Length():
            for child in children:
                visit(child, loc, names+[name])
        elif 'end-efector' in '/'.join(names):
            records.append({'name': name, 'path': names+[name], 'location': loc, 'shape': cq.Shape.cast(tool.GetShape_s(ref)).moved(loc)})

    for label in free:
        visit(label, cq.Location(), [])
    return records


def audit(arm_step, cage_stl, adapter, out):
    records = assembly_parts(arm_step)
    base = next(r for r in records if r['name'] == 'end-efector_base_4310')
    group = base['path'][:-1]
    members = [dict(r, shape=r['shape'].moved(base['location'].inverse)) for r in records if r['path'][:len(group)] == group]
    bolts = []
    for r in members:
        if r['name'] == 'CBE3-8_simplified':
            center = r['shape'].Center()
            if abs(np.hypot(center.x, center.y)-25) < .01:
                bounds = r['shape'].BoundingBox()
                bolts.append({'name': r['name'], 'xy_mm': [center.x, center.y], 'z_range_mm': [bounds.zmin, bounds.zmax]})
    targets = ['end-efector_base_4310', 'GEAHS1.0-36-6-A-17-QFC24-M3_b_simplified', 'end-efector_shaft_A_4310', 'end-efector_shaft_B_4310', 'DM4310_simplified', 'end-efector_cover_4310']
    parts = [(p.stem, cq.importers.importStep(str(p)).val().translate((0, 0, 7))) for p in sorted(adapter.glob('0*.step'))]
    if len(parts) != 4:
        raise ValueError('Expected four individual adapter STEP files; run make_adapter.py first')
    intersections = []
    for r in members:
        if r['name'] not in targets:
            continue
        for name, shape in parts:
            intersections.append({'adapter_part': name, 'openarm_part': r['name'], 'part_center_mm': r['shape'].Center().toTuple(), 'intersection_mm3': shape.intersect(r['shape']).Volume()})
    motor = next(r['shape'] for r in members if r['name'] == 'DM4310_simplified')
    bores = []
    for face in motor.Faces():
        if face.geomType() == 'CYLINDER':
            cylinder = face._geomAdaptor().Cylinder()
            position, direction = cylinder.Location(), cylinder.Axis().Direction()
            if abs(np.hypot(position.X(), position.Y())-25) < .01 and abs(cylinder.Radius()-1.25) < .001 and abs(direction.Z()) > .99:
                bounds = face.BoundingBox()
                bores.append({'xy_mm': [position.X(), position.Y()], 'diameter_mm': 2*cylinder.Radius(), 'z_range_mm': [bounds.zmin, bounds.zmax]})
    mesh = trimesh.load(cage_stl)
    _, edge_counts = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
    result = {
        'input_sha256': {'openarm_step': sha(arm_step), 'cage_stl': sha(cage_stl), **{p.name: sha(p) for p in sorted(adapter.glob('0*.step'))}},
        'screened_pose': 'Adapter XY aligned to first end-efector_base_4310; adapter bottom at source base Z=7 mm. This is a tested candidate pose, not the previous MuJoCo mount transform.',
        'existing_six_fasteners': bolts, 'motor_nominal_tap_bores': bores,
        'thread_limit': 'CAD bores are 2.5 mm diameter and 5 mm depth; actual threaded engagement and bottom clearance must be verified. Original six fasteners are CBE3-8.',
        'intersections': intersections,
        'checks': {'six_existing_PCD50_fasteners_identified': len(bolts) == 6, 'candidate_clear_of_retained_gripper_parts': all(c['intersection_mm3'] <= .1 for c in intersections), 'upstream_cage_mesh_watertight': bool(mesh.is_watertight)},
        'cage': {'bounds_mm': mesh.bounds.tolist(), 'extents_mm': mesh.extents.tolist(), 'boundary_edges': int(np.sum(edge_counts == 1)), 'nonmanifold_edges': int(np.sum(edge_counts > 2)), 'assembly_transform_verified': False},
        'unresolved': ['STS cage half-to-half and tower transforms', 'hand-side fastening and antirotation datum', 'fastener specification and tool/removal sweep', 'actual mass, center of mass, tendon loading and thermal behavior', 'connector body, strain relief and bend radius', 'stiffness, fatigue and manufactured tolerances'],
        'approved_for_fabrication': False,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result['checks'], indent=2))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--arm-step', type=Path, required=True)
    parser.add_argument('--cage-stl', type=Path, required=True)
    parser.add_argument('--adapter', type=Path, default=HERE/'exports')
    parser.add_argument('--out', type=Path, default=HERE/'runs/interface-audit.json')
    args = parser.parse_args()
    result = audit(args.arm_step, args.cage_stl, args.adapter, args.out)
    raise SystemExit(0 if result['approved_for_fabrication'] else 2)
