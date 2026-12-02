"""Reimport the exported GLB and check measured named geometry, not script constants."""
import bpy, math, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; P=R/'assets/environment_3d/modular_staircase/escadaria_modular.glb'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(P)); bpy.context.view_layer.update()
def objs(prefix): return [o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(prefix)]
def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]; return tuple((min(p[i] for p in pts),max(p[i] for p in pts)) for i in range(3))
def near(a,b,t=.004): assert abs(a-b)<t,(a,b)
for flight in ('inferior','superior'):
 steps=sorted(objs('Piso_'+flight),key=lambda o:o.name); assert len(steps)==8
 for i,o in enumerate(steps):
  b=bounds(o); near(b[2][1],(.2 if flight=='inferior' else 1.8)+.2*i); near(b[1][1]-b[1][0],.32); near(b[0][1]-b[0][0],1.2)
  if i: near(abs((b[1][0]+b[1][1])/2 - sum(bounds(steps[i-1])[1])/2),.32)
 assert len(objs('Poste_'+flight))==10; assert len(objs('Viga_'+flight))==2
 for post in objs('Poste_'+flight):
  b=bounds(post); matches=[bounds(s) for s in steps if abs(sum(bounds(s)[1])/2-sum(b[1])/2)<.01]; assert len(matches)==1; near(b[2][0],matches[0][2][1]-.025)
landing=objs('Patamar'); assert len(landing)==1; near(bounds(landing[0])[2][1],1.6)
assert len(objs('Pilar_apoio'))==4
for o in objs('Pilar_apoio'): near(bounds(o)[2][0],0); assert bounds(o)[2][1]>=bounds(landing[0])[2][0]
assert len(objs('Conexao_corrimao'))==3
print('GEOMETRY PASS: 16 measured treads, uniform rise and run, 20 seated posts, 4 supported columns, 3 rail connectors; no path/collision simulation')
