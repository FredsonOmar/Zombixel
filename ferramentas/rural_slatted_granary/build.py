"""Original offline slatted granary; metres, Z-up, analytic matte materials."""
import bpy, bmesh, json, sys
from pathlib import Path
ROOT=Path('C:/Projects/jogo godot 2').resolve()
CLAIM=ROOT/'ferramentas/rural_slatted_granary/ownership.json'
OUT=ROOT/'output/rural-slatted-granary'
def guard():
 d=json.loads(CLAIM.read_text(encoding='utf8'))
 assert d['id']=='rural_slatted_granary' and d['owner']=='fountain-follow-on-slatted-granary'
 assert not OUT.is_symlink() and OUT.resolve().parent==(ROOT/'output').resolve()
guard()
name=sys.argv[sys.argv.index('--')+1];assert name in ('granary_a.glb','granary_b.glb')
target=OUT/name;assert not target.is_symlink() and target.resolve().parent==OUT.resolve()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.9
 return m
wood=mat('Madeira terrosa',(.26,.145,.075));dark=mat('Madeira escura',(.17,.085,.04));stone=mat('Mineral',(.34,.33,.30));roof=mat('Cobertura cinza',(.23,.24,.23))
def box(name,center,size,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
def prism(name,x0,x1,profile,material):
 n=len(profile);vs=[(x,y,z) for x in (x0,x1) for y,z in profile]
 fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(material);return o
for sx,x in (('L',-1.25),('R',1.25)):
 for sy,y in (('B',-.8),('F',.8)):
  tag=sx+'_'+sy
  box('base_'+tag,(x,y,.105),(.36,.36,.21),stone)
  box('pier_'+tag,(x,y,.36),(.20,.20,.30),dark)
for sy,y in (('B',-.8),('F',.8)):box('beam_'+sy,(0,y,.57),(2.9,.20,.12),dark)
box('floor',(0,0,.68),(2.9,1.95,.10),wood)
for sx,x in (('L',-1.35),('R',1.35)):
 for sy,y in (('B',-.875),('F',.875)):box('post_'+sx+'_'+sy,(x,y,1.67),(.20,.20,1.88),dark)
for sy,y in (('B',-.875),('F',.875)):
 box('eave_'+sy,(0,y,2.67),(2.9,.20,.12),dark)
 lo,hi=sorted((y-.10,y+.10))
 prism('eave_wedge_'+sy,-1.45,1.45,[(lo,2.73),(hi,2.73),(hi,3.23-abs(hi)*.5/1.12),(lo,3.23-abs(lo)*.5/1.12)],dark)
for sx,x in (('L',-1.35),('R',1.35)):
 box('side_rail_'+sx,(x,0,2.67),(.20,1.55,.12),dark)
 box('ridge_post_'+sx,(x,0,2.88),(.16,.16,.30),dark)
prism('ridge_beam',-1.45,1.45,[(-.08,3.03),(.08,3.03),(.08,3.23-.08*.5/1.12),(0,3.23),(-.08,3.23-.08*.5/1.12)],dark)
for sy,y in (('B',-.945),('F',.945)):
 for i in range(17):
  x=-1.18+i*2.36/16
  if sy=='F' and abs(x)<.46:continue
  box('wall_slat_'+sy+'_%02d'%i,(x,y,1.67),(.09,.06,1.88),wood)
for sx,x in (('L',-1.42),('R',1.42)):
 for i in range(11):box('side_slat_'+sx+'_%02d'%i,(x,-.70+i*.14,1.67),(.06,.09,1.88),wood)
for i in range(7):box('door_slat_%02d'%i,(-.36+i*.12,.945,1.53),(.09,.06,1.60),dark)
for i,z in enumerate((.78,2.28)):box('door_rail_'+str(i),(0,.89,z),(.84,.05,.10),wood)
for sx,x in (('L',-.48),('R',.48)):box('door_jamb_'+sx,(x,.92,1.67),(.12,.11,1.88),dark)
box('door_header',(0,.945,2.47),(.84,.06,.28),dark)
for sy,s in (('B',-1),('F',1)):
 y0,y1=sorted((0,s*1.12));z=lambda y:3.23-abs(y)*.5/1.12
 prism('roof_'+sy,-1.60,1.60,[(y0,z(y0)),(y1,z(y1)),(y1,z(y1)+.08),(y0,z(y0)+.08)],roof)
guard();bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_animations=False)
print('EXPORTED',target)
