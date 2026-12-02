import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
for f in ('ownership.json','production.json'):
 d=json.loads((ROOT/'ferramentas/ground_solar_panel_array'/f).read_text(encoding='utf8'))
 if d['id']!='ground_solar_panel_array' or d['owner']!='fountain-follow-on-solar-array': raise RuntimeError('claim mismatch')
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=1: raise RuntimeError('expected output')
out=Path(args[0]).resolve(); allowed=(ROOT/'output/ground-solar-panel-array').resolve()
if out.parent!=allowed or out.name not in ('solar_a.glb','solar_b.glb'): raise RuntimeError('output outside permitted paths')
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,color,metal,rough):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
steel=mat('Galvanized charcoal',(.25,.29,.31),.75,.38); frame=mat('Anodized aluminum',(.38,.43,.46),.8,.29); substrate=mat('Dark panel substrate',(.012,.025,.044),.2,.48); cell=mat('Blue graphite photovoltaic cells',(.025,.085,.16),.35,.26)
def box(name,loc,scale,material,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(rot,0,0)); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(material); return o
angle=math.atan(.4); c=math.cos(angle); s=math.sin(angle)
def panelpoint(x,v,h): return (x,v*c-h*s,1.1+v*s+h*c)
for i in range(4):
 x=(i-1.5)*1.22
 box(f'panel_{i}',panelpoint(x,0,0),(1.116,2.036,.075),substrate,angle)
 for side,xx in [('left',-.574),('right',.574)]: box(f'frame_{i}_{side}',panelpoint(x+xx,0,0),(.032,2.1,.075),frame,angle)
 for side,v in [('bottom',-1.034),('top',1.034)]: box(f'frame_{i}_{side}',panelpoint(x,v,0),(1.116,.032,.075),frame,angle)
 for r in range(6):
  for col in range(4):
   xx=(col-1.5)*.274; v=(r-2.5)*.332
   box(f'cell_{i}_{r}_{col}',panelpoint(x+xx,v,.0385),(.263,.319,.002),cell,angle)
def prism(name,xlo,xhi,ylo,yhi,zbottomlo,zbottomhi,ztoplo,ztophi,material):
 verts=[(xlo,ylo,zbottomlo),(xhi,ylo,zbottomlo),(xhi,yhi,zbottomhi),(xlo,yhi,zbottomhi),
        (xlo,ylo,ztoplo),(xhi,ylo,ztoplo),(xhi,yhi,ztophi),(xlo,yhi,ztophi)]
 faces=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); o=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(o); mesh.materials.append(material); return o
for side,y in [('front',-.62),('back',.62)]:
 z=1.1+.4*y-.0375/c
 bottom=z-.10
 prism('rail_'+side,-2.44,2.44,y-.045,y+.045,bottom,bottom,z-.018,z+.018,steel)
 for i,x in enumerate((-1.8,0,1.8)):
  box(f'base_{i}_{side}',(x,y,.025),(.34,.3,.05),steel)
  top=bottom
  box(f'leg_{i}_{side}',(x,y,(top+.05)/2),(.095,.08,top-.05),steel)
for i,x in enumerate((-1.8,0,1.8)):
 # Vertical endpoint cuts share the legs' inner faces.
 prism(f'brace_{i}',x-.035,x+.035,-.58,.58,.185,.865,.255,.935,steel)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_apply=True,export_yup=True)
print('SAVED',out)
