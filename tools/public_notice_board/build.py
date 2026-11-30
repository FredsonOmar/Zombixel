"""Independently executable Mixar producer; nine closed boxes, staging only."""
from pathlib import Path
import json, sys
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT/'output/public-notice-board/staging').resolve()
OWNER = 'water-tower-footbridge-continuous-structures'

def claim():
    a, p = [json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
    if (a.get('asset_id') != 'public_notice_board' or p.get('asset_id') != a.get('asset_id') or a.get('owner') != OWNER or p.get('owner') != OWNER or not a.get('token') or p.get('claim_token') != a.get('token') or a.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def target_path(path):
    p = Path(path).resolve()
    if p == STAGING or not p.is_relative_to(STAGING):
        raise ValueError('target must be a child of public notice board staging')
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
    for x, side in [(-.72,'L'),(.72,'R')]:
        parts.append((f'Pad_{side}',(x-.13,-.25,0),(x+.13,.25,.12),'pad'))
        parts.append((f'Post_{side}',(x-.06,-.06,.12),(x+.06,.06,.80),'frame'))
    parts += [('Bottom',(-.78,-.06,.80),(.78,.06,.88),'frame'), ('Left',(-.78,-.06,.88),(-.66,.06,2.02),'frame'), ('Right',(.66,-.06,.88),(.78,.06,2.02),'frame'), ('Top',(-.78,-.06,2.02),(.78,.06,2.10),'frame'), ('Panel',(-.66,-.025,.88),(.66,.025,2.02),'panel')]
    supports=[['Pad_L','Post_L'],['Pad_R','Post_R'],['Post_L','Bottom'],['Post_R','Bottom'],['Bottom','Left'],['Bottom','Right'],['Left','Top'],['Right','Top'],['Bottom','Panel'],['Left','Panel'],['Right','Panel'],['Panel','Top']]
    inventory={'units':'metres','authoring_axes':'Z up','export_axes':'glTF Y up','artistic_not_safety_spec':True,'parts':[{'name':n,'min_xyz':lo,'max_xyz':hi,'material':m} for n,lo,hi,m in parts],'supports':supports}
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def material(name,color,metal,rough):
        m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
        return m
    mats={'frame':material('Muted dark green frame',(.065,.12,.075),.30,.62), 'pad':material('Mineral pads',(.38,.39,.35),0,.90), 'panel':material('Warm neutral cork',(.53,.35,.20),0,.90)}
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
