"""Original pull-up frame, local bpy; dimensions in metres, Z-up authoring."""
import argparse, hashlib, json, sys
from pathlib import Path
import bpy, bmesh
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/outdoor-fitness-pullup-frame/staging').resolve()

def guard():
    a = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    b = json.loads((HERE / 'production.json').read_text(encoding='utf-8'))
    if (a.get('asset_id') != 'outdoor_fitness_pullup_frame' or b.get('asset_id') != a['asset_id']
        or a.get('owner') != 'fuel-market-urban-industrial-follow-on' or b.get('owner') != a['owner']
        or a.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')
        or not isinstance(a.get('token'), str) or not a['token'].strip()):
        raise ValueError('claim guard failed')
    return a['token']

def main():
    token = guard()
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    out = Path(parser.parse_args(sys.argv[sys.argv.index('--')+1:]).output).resolve()
    if not out.is_relative_to(STAGING) or out.suffix.lower() != '.glb':
        raise ValueError('output must be a GLB inside own staging')
    provenance = json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
    rec = next(r for r in provenance['assets'] if r['asset_id'] == 'concrete_floor_worn_001')
    if rec['license'] != 'CC0-1.0': raise ValueError('unexpected concrete license')
    sources = []
    for role in ('diffuse', 'roughness', 'normal_opengl'):
        row = rec['maps'][role]; path = ROOT / row['path']; digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != row['sha256']: raise ValueError('source hash mismatch: ' + row['path'])
        sources.append({'path': row['path'], 'sha256': digest, 'role': role, 'license': rec['license']})
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def material(name, color, metallic, roughness):
        m=bpy.data.materials.new(name); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Metallic'].default_value=metallic; p.inputs['Roughness'].default_value=roughness
        return m
    steel=material('Analytical painted steel',(.075,.12,.13),.65,.46)
    bars=material('Analytical steel bars',(.29,.32,.33),.9,.3)
    concrete=material('Concrete plinths',(.7,.7,.7),0,.8)
    p=concrete.node_tree.nodes.get('Principled BSDF')
    for src in sources:
        n=concrete.node_tree.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(str(ROOT/src['path']),check_existing=True)
        n.image.colorspace_settings.name='sRGB' if src['role']=='diffuse' else 'Non-Color'
        if src['role']=='normal_opengl':
            normal=concrete.node_tree.nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.35
            concrete.node_tree.links.new(n.outputs['Color'],normal.inputs['Color']); concrete.node_tree.links.new(normal.outputs['Normal'],p.inputs['Normal'])
        else:
            concrete.node_tree.links.new(n.outputs['Color'],p.inputs['Base Color' if src['role']=='diffuse' else 'Roughness'])
    def finish(o, mat):
        o.data.materials.append(mat)
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(o.data); bm.free(); o.data.update()
        bpy.context.view_layer.objects.active=o; o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(island_margin=.02); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    def box(name, x, bottom, top, sx, sy, mat):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x,0,(bottom+top)/2)); o=bpy.context.object; o.name=name
        o.dimensions=(sx,sy,top-bottom); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); finish(o,mat)
    xs=(-2.25,-.75,.75,2.25); tops=(1.35,1.95,2.55,2.55)
    for i,(x,top) in enumerate(zip(xs,tops)):
        box('plinth_%d'%i,x,0,.10,.40,.40,concrete)
        box('footplate_%d'%i,x,.10,.124,.22,.22,steel)
        box('post_%d'%i,x,.124,top,.12,.12,steel)
        box('cap_%d'%i,x,top,top+.018,.13,.13,steel)
    for i,z in enumerate((1.2,1.8,2.4)):
        length=xs[i+1]-xs[i]-.12
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.025, depth=length, end_fill_type='NGON', location=((xs[i]+xs[i+1])/2,0,z), rotation=(0,1.5707963267948966,0))
        o=bpy.context.object; o.name='bar_%d'%i
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True); finish(o,bars)
    if guard()!=token: raise RuntimeError('ownership changed before export')
    out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True)
    if guard()!=token: raise RuntimeError('ownership changed after export')
    out.with_suffix('.build.json').write_text(json.dumps({'sources':sources,'method':'original local Mixar/bpy; analytical metals; concrete maps on plinths only'},indent=2),encoding='utf-8')
if __name__=='__main__': main()
