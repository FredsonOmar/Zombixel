import bpy, bmesh, json, sys
from pathlib import Path
root=Path('C:/Projects/jogo godot 2'); tool=root/'ferramentas/small_two_bay_fire_station'; out=(root/'output/small-two-bay-fire-station/raw-build').resolve()
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=1: raise ValueError('one output required')
target=Path(args[0]).resolve()
if target.parent!=out or target.name not in ('fire_station_a.glb','fire_station_b.glb') or target.exists(): raise ValueError('invalid or occupied output')
claim=json.loads((tool/'ownership.json').read_text(encoding='utf8'))
if claim['id']!='small_two_bay_fire_station' or claim['owner']!='fountain-follow-on-fire-station': raise ValueError('claim mismatch')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,c,r):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=0; p.inputs['Roughness'].default_value=r; return m
mats={'masonry':mat('masonry',(.65,.62,.56),.88),'foundation':mat('foundation',(.24,.25,.24),.92),'roof':mat('roof',(.20,.22,.23),.84),'door':mat('door',(.30,.045,.035),.73),'dark_panel':mat('dark_panel',(.055,.07,.075),.65),'personnel':mat('personnel',(.16,.17,.16),.8)}
def box(name,x0,x1,y0,y1,z0,z1,role):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]; f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(v,[],f); mesh.update(); obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[role])
box('foundation',-4.3,6.7,-2.9,2.9,0,.2,'foundation')
box('hall',-4,4,-2.6,2.6,.2,3.2,'masonry')
box('tower',4,6.4,0,2.6,.2,7.2,'masonry')
box('hall_roof',-4,4,-2.6,2.6,3.2,3.4,'roof')
box('tower_cap',4,6.4,0,2.6,7.2,7.4,'roof')
box('bay_left',-3.35,-.55,-2.68,-2.6,.2,2.75,'door')
box('bay_right',.35,3.15,-2.68,-2.6,.2,2.75,'door')
box('personnel_door',4.72,5.68,-.08,0,.2,2.25,'personnel')
box('tower_panel_lower',4.6,5.8,-.08,0,4.1,4.75,'dark_panel')
box('tower_panel_upper',4.6,5.8,-.08,0,5.45,6.1,'dark_panel')
if target.exists(): raise FileExistsError(target)
res=bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_yup=True)
if 'FINISHED' not in res: raise RuntimeError(str(res))
