"""Independently executable Mixar producer; nine closed boxes, staging only."""
from pathlib import Path
import json, sys
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT/'output/urban-raised-planter/staging').resolve()
OWNER = 'water-tower-footbridge-continuous-structures'

def claim():
    a, p = [json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
    if (a.get('asset_id') != 'urban_raised_planter' or p.get('asset_id') != a.get('asset_id') or a.get('owner') != OWNER or p.get('owner') != OWNER or not a.get('token') or p.get('claim_token') != a.get('token') or a.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def target_path(path):
    p = Path(path).resolve()
    if p == STAGING or not p.is_relative_to(STAGING):
        raise ValueError('target must be a child of urban planter staging')
    return p

def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) != 1: raise ValueError('pass exactly one existing fresh staging directory')
    target = target_path(args[0])
    if not target.is_dir(): raise ValueError('target directory must exist')
    if any((target/n).exists() for n in ('raw.glb','inventory.json')): raise FileExistsError('producer output exists')
    import bpy, bmesh
    parts = []
    for x, xn in [(-.82,'L'),(.82,'R')]:
        for y, yn in [(-.32,'Front'),(.32,'Back')]:
            parts.append((f'Leg_{xn}_{yn}',(x-.06,y-.06,0),(x+.06,y+.06,.50),'legs'))
    parts += [('Bottom',(-.9,-.4,.50),(.9,.4,.55),'basin'), ('Wall_Front',(-.9,-.4,.55),(.9,-.35,.85),'basin'), ('Wall_Back',(-.9,.35,.55),(.9,.4,.85),'basin'), ('Wall_Left',(-.9,-.35,.55),(-.85,.35,.85),'basin'), ('Wall_Right',(.85,-.35,.55),(.9,.35,.85),'basin')]
    inventory = {'units':'metres','authoring_axes':'Z up','export_axes':'glTF Y up', 'artistic_not_safety_spec':True, 'parts':[{'name':n,'min_xyz':lo,'max_xyz':hi,'material':m} for n,lo,hi,m in parts], 'supports':[[n,'Bottom'] for n,_,_,_ in parts[:4]] + [['Bottom', n] for n,_,_,_ in parts[5:]]}
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def material(name,color,metal,rough):
        m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
        return m
    mats={'basin':material('Muted green painted metal',(.19,.29,.21),.35,.58),'legs':material('Dark green metal legs',(.065,.095,.068),.45,.62)}
    for name, lo, hi, key in parts:
        center=[(lo[i]+hi[i])/2 for i in range(3)]; size=[hi[i]-lo[i] for i in range(3)]
        bpy.ops.mesh.primitive_cube_add(size=1, location=center); o=bpy.context.object; o.name=name; o.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mats[key])
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(o.data); bm.free(); o.data.update()
    if claim()!=token: raise RuntimeError('ownership changed')
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inventory,f,indent=2); f.write('\n')
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(target/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if claim()!=token: raise RuntimeError('ownership changed')
if __name__=='__main__': main()
