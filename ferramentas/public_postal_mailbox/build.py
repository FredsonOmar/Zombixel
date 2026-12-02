"""Independently executable Mixar producer; nine closed boxes, staging only."""
from pathlib import Path
import json, sys
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT/'output/public-postal-mailbox/staging').resolve()
OWNER = 'water-tower-footbridge-continuous-structures'

def claim():
    a, p = [json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
    if (a.get('asset_id') != 'public_postal_mailbox' or p.get('asset_id') != a.get('asset_id') or a.get('owner') != OWNER or p.get('owner') != OWNER or not a.get('token') or p.get('claim_token') != a.get('token') or a.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def target_path(path):
    p = Path(path).resolve()
    if p == STAGING or not p.is_relative_to(STAGING):
        raise ValueError('target must be a child of public postal mailbox staging')
    return p

def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) != 1: raise ValueError('pass exactly one existing fresh staging directory')
    target = target_path(args[0])
    if not target.is_dir(): raise ValueError('target directory must exist')
    if any((target/n).exists() for n in ('raw.glb','inventory.json')): raise FileExistsError('producer output exists')
    import bpy, bmesh
    parts = [
      ('Pad',(-.325,-.25,0),(.325,.25,.08),'pad'),
      ('Pedestal',(-.13,-.13,.08),(.13,.13,.35),'pad'),
      ('Bottom',(-.32,-.22,.35),(.32,.22,.40),'blue'),
      ('Back',(-.32,.18,.40),(.32,.22,1.30),'blue'),
      ('Left',(-.32,-.22,.40),(-.28,.18,1.30),'blue'),
      ('Right',(.28,-.22,.40),(.32,.18,1.30),'blue'),
      ('Lower',(-.28,-.22,.40),(.28,-.18,1.08),'blue'),
      ('SlotBack',(-.23,-.14,1.08),(.23,-.10,1.20),'dark'),
      ('SlotLeft',(-.28,-.22,1.08),(-.23,-.10,1.20),'blue'),
      ('SlotRight',(.23,-.22,1.08),(.28,-.10,1.20),'blue'),
      ('Upper',(-.28,-.22,1.20),(.28,-.18,1.30),'blue'),
      ('Top',(-.32,-.22,1.30),(.32,.22,1.35),'blue')]
    supports=[['Pad','Pedestal'],['Pedestal','Bottom'],['Bottom','Back'],['Bottom','Left'],['Bottom','Right'],['Bottom','Lower'],['Left','SlotLeft'],['Right','SlotRight'],['SlotLeft','SlotBack'],['SlotRight','SlotBack'],['SlotLeft','Upper'],['SlotRight','Upper'],['Back','Top'],['Left','Top'],['Right','Top'],['Upper','Top']]
    inventory={'units':'metres','authoring_axes':'Z up','export_axes':'glTF Y up','artistic_not_safety_spec':True,'parts':[{'name':n,'min_xyz':lo,'max_xyz':hi,'material':m} for n,lo,hi,m in parts],'supports':supports}
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def material(name,color,metal,rough):
        m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
        return m
    mats={'blue':material('Muted blue metal',(.09,.18,.25),.35,.6), 'pad':material('Mineral pad',(.38,.39,.35),0,.9), 'dark':material('Dark slot recess',(.025,.035,.04),.1,.8)}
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
