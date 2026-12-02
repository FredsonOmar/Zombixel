"""Original locally generated double meter; staging only, no engine integration."""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=(ROOT/'output/street-double-parking-meter').resolve()
OWNER='water-tower-footbridge-continuous-structures'

def claim():
    a,p=[json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
    if not (a.get('asset_id')=='street_double_parking_meter'==p.get('asset_id') and a.get('owner')==OWNER==p.get('owner') and a.get('token') and a.get('token')==p.get('claim_token') and a.get('status') in ('reserved','published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def main():
    token=claim()
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)!=1: raise ValueError('expected one fresh output directory')
    target=Path(args[0]).resolve()
    if target==OUT or not target.is_relative_to(OUT) or not target.is_dir(): raise ValueError('output must be existing child of owned output')
    if any((target/n).exists() for n in ('raw.glb','inventory.json')): raise FileExistsError('output exists')
    parts=[('Pad',(-.35,-.225,0),(.35,.225,.08),'mineral'),('Post',(-.045,-.045,.08),(.045,.045,1.22),'grey'),('Crosshead',(-.32,-.12,1.22),(.32,.12,1.29),'grey')]
    supports=[['Pad','Post'],['Post','Crosshead']]
    for name,x in [('Left',-.20),('Right',.20)]:
        parts += [(name+'Back',(x-.12,.08,1.29),(x+.12,.12,1.63),'blue'),(name+'Bottom',(x-.12,-.12,1.29),(x+.12,.08,1.36),'blue'),(name+'Top',(x-.12,-.12,1.58),(x+.12,.08,1.63),'blue'),(name+'SideL',(x-.12,-.12,1.36),(x-.10,.08,1.58),'blue'),(name+'SideR',(x+.10,-.12,1.36),(x+.12,.08,1.58),'blue'),(name+'Display',(x-.10,-.075,1.36),(x+.10,.08,1.58),'dark')]
        supports += [['Crosshead',name+'Back'],['Crosshead',name+'Bottom'],[name+'Back',name+'Top'],[name+'Back',name+'SideL'],[name+'Back',name+'SideR'],[name+'Back',name+'Display'],[name+'Bottom',name+'Control']]
    inv={'units':'metres','authoring_axes':'Z up','export_axes':'glTF Y up','artistic_estimate_not_engineering':True,'parts':[{'name':n,'min_xyz':lo,'max_xyz':hi,'material':m,'shape':'box'} for n,lo,hi,m in parts]+[{'name':n+'Control','shape':'16-sided cylinder','center_xyz':[x,-.135,1.325],'radius':.014,'depth':.03,'axis':'Y','material':'grey'} for n,x in [('Left',-.20),('Right',.20)]],'supports':supports,'display':'closed, nonfunctional inset; front y=-0.075 versus bezel y=-0.12'}
    with (target/'inventory.json').open('x',encoding='utf8') as f: json.dump(inv,f,indent=2);f.write('\n')
    import bpy,bmesh,math
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    def mat(name,col,metal,rough):
        m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
        return m
    mats={'mineral':mat('Mineral pad',(.38,.39,.37),0,.9),'grey':mat('Grey metal',(.27,.30,.31),.4,.65),'blue':mat('Muted blue paint',(.11,.20,.25),.35,.6),'dark':mat('Blank dark display',(.025,.035,.04),.1,.8)}
    for n,lo,hi,key in parts:
        bpy.ops.mesh.primitive_cube_add(size=1,location=[(a+b)/2 for a,b in zip(lo,hi)]);o=bpy.context.object;o.name=n;o.dimensions=[b-a for a,b in zip(lo,hi)];bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mats[key])
    for n,x in [('Left',-.20),('Right',.20)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.014,depth=.03,location=(x,-.135,1.325),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name=n+'Control';bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(mats['grey'])
    for o in list(bpy.context.scene.objects):
        if o.type=='MESH':
            bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
    if claim()!=token: raise RuntimeError('ownership changed')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(target/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    if claim()!=token: raise RuntimeError('ownership changed')
if __name__=='__main__':main()
