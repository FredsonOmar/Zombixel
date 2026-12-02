"""Original offline louvered shelter candidate. No engine integration."""
import bpy, sys, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/louvered-weather-instrument-shelter'
claim=json.loads((ROOT/'ferramentas/louvered_weather_instrument_shelter/ownership.json').read_text(encoding='utf8'))
assert claim['owner']=='fountain-follow-on-louvered-shelter'
name=sys.argv[sys.argv.index('--')+1]; assert name in ('shelter_a.glb','shelter_b.glb')
assert not OUT.is_symlink() and not (OUT/name).is_symlink()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,col):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=.86
 return m
paint=mat('Painted off-white',(.78,.77,.71));roof=mat('Neutral gray roof',(.25,.27,.27));stone=mat('Mineral bases',(.39,.38,.35))
def mesh(n,v,f,m):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(m)
 return ob
def box(n,x0,x1,y0,y1,z0,z1,m):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 return mesh(n,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
def prism(n,axis,start,end,profile,m):
 # profile is CCW in cross-section (y,z) if x-axis; (z,x) if y-axis
 if axis=='x': v=[(a,p,q) for a in (start,end) for p,q in profile]
 else:v=[(q,a,p) for a in (start,end) for p,q in profile]
 k=len(profile);faces=[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 return mesh(n,v,faces,m)
for x,s in [(-.45,'L'),(.45,'R')]:
 for y,t in [(-.325,'F'),(.325,'B')]:
  box('foot_'+s+t,x-.09,x+.09,y-.09,y+.09,0,.12,stone)
  box('leg_'+s+t,x-.045,x+.045,y-.045,y+.045,.12,.55,paint)
# floor supported by legs; lower rails between legs
for y,t in [(-.325,'F'),(.325,'B')]:box('underrail_'+t,-.405,.405,y-.045,y+.045,.40,.49,paint)
for x,s in [(-.45,'L'),(.45,'R')]:box('underrail_'+s,x-.045,x+.045,-.28,.28,.40,.49,paint)
box('raised_floor',-.495,.495,-.37,.37,.55,.61,paint)
for x,s in [(-.45,'L'),(.45,'R')]:
 for y,t in [(-.325,'F'),(.325,'B')]:box('post_'+s+t,x-.045,x+.045,y-.045,y+.045,.61,1.53,paint)
for y,t in [(-.325,'front_door'),(.325,'back')]:
 box('sill_'+t,-.405,.405,y-.045,y+.045,.61,.68,paint)
 box('upper_'+t,-.405,.405,y-.045,y+.045,1.46,1.53,paint)
 # each blade extends between posts; sloped profile, real gaps
 for i in range(5):
  z=.71+i*.145
  prism(t+'_louver_%02d'%i,'x',-.405,.405,[(y-.042,z),(y+.042,z+.055),(y+.042,z+.082),(y-.042,z+.027)],paint)
for x,s in [(-.45,'left'),(.45,'right')]:
 box('sill_'+s,x-.045,x+.045,-.28,.28,.61,.68,paint)
 box('upper_'+s,x-.045,x+.045,-.28,.28,1.46,1.53,paint)
 for i in range(5):
  z=.71+i*.145
  # profile in z,x
  prism(s+'_louver_%02d'%i,'y',-.28,.28,[(z,x-.042),(z+.027,x-.042),(z+.082,x+.042),(z+.055,x+.042)],paint)
# wedge eave supports flat-bottomed and sloped top, slope descends to front
for x,s in [(-.45,'L'),(.45,'R')]:
 prism('roof_wedge_'+s,'x',x-.045,x+.045,[(-.37,1.53),(.37,1.53),(.37,1.64),(-.37,1.55)],paint)
# sloping single roof, parallel planes matching wedge top; extend eaves
slope=.09/.74
z=lambda y:1.55+(y+.37)*slope
prism('single_slope_roof','x',-.60,.60,[(-.475,z(-.475)),(.475,z(.475)),(.475,z(.475)+.08),(-.475,z(-.475)+.08)],roof)
bpy.ops.export_scene.gltf(filepath=str(OUT/name),export_format='GLB',export_apply=True)
print('CANDIDATE',OUT/name)
