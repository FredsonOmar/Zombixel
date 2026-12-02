"""Original static tank, Mixar background build; staging only."""
import bpy, os, json, hashlib, math
from pathlib import Path
R=Path(__file__).resolve().parents[2]
c=json.loads((R/'ferramentas/industrial_horizontal_tank/ownership.json').read_text())
assert (c['asset_id'],c['owner'],c['token'],c['status'])==('industrial_horizontal_tank','fuel-market-continuous-urban-industrial','c60a6aab7fa4462094a1fe02563723e5','reserved')
O=Path(os.environ['TANK_STAGE']).resolve(); assert O.is_relative_to((R/'output/industrial-horizontal-tank').resolve()); O.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
records={x['asset_id']:x for x in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}; rec=records['concrete_floor_worn_001']; sources=[]
con=bpy.data.materials.new('Concrete PBR');con.use_nodes=True
n=con.node_tree.nodes;l=con.node_tree.links;p=n.get('Principled BSDF')
for role,slot,space in [('diffuse','Base Color','sRGB'),('roughness','Roughness','Non-Color'),('normal_opengl',None,'Non-Color')]:
 r=rec['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest();assert h==r['sha256'];t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True);t.image.colorspace_settings.name=space
 if slot:l.new(t.outputs['Color'],p.inputs[slot])
 else:
  nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.3;l.new(t.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
 sources.append({'path':r['path'],'sha256':h,'license':rec['license'],'source':rec['asset_page']})
def mat(name,color,metal,rough):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
steel=mat('Painted steel analytic',(.18,.24,.22),.6,.47); dark=mat('Dark steel analytic',(.095,.11,.105),.7,.4)
def mesh(name,verts,faces,material):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(material);return o
def box(name,loc,size,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
# horizontal X-axis tank: continuous closed loft with elliptical dished ends.
N=64; zc=1.75;rad=1.05
rings=[(-2.65,.012),(-2.62,.25),(-2.53,.52),(-2.40,.78),(-2.25,.95),(-2.10,1), (2.10,1),(2.25,.95),(2.40,.78),(2.53,.52),(2.62,.25),(2.65,.012)]
v=[]
for x,f in rings:
 for j in range(N):
  a=2*math.pi*j/N;v.append((x,rad*f*math.sin(a),zc+rad*f*math.cos(a)))
f=[]
for i in range(len(rings)-1):
 for j in range(N):
  k=(j+1)%N;f.append((i*N+j,(i+1)*N+j,(i+1)*N+k,i*N+k))
f.extend([tuple(range(N)),tuple(reversed(tuple((len(rings)-1)*N+j for j in range(N))))]);mesh('Tank shell curved endcaps',v,f,steel)
# Each saddle top traces exactly the lower 17 edges of the shell polygon.
for x in (-1.35,1.35):
 box('Concrete plinth', (x,0,.19),(.70,1.65,.38),con)
 # top follows shell polygon, bottom at plinth; common cross-section at both ends
 section=[(rad*math.sin(2*math.pi*j/N),zc+rad*math.cos(2*math.pi*j/N)) for j in range(24,41)]
 # construct wedge per segment to avoid concave cap ambiguity
 for j in range(len(section)-1):
  (y1,z1),(y2,z2)=section[j:j+2]; vv=[(xx,y,z) for xx in (x-.27,x+.27) for y,z in [(y1,.38),(y2,.38),(y2,z2),(y1,z1)]]
  mesh('Saddle segment',vv,[tuple(reversed(face)) for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]],dark)
# Cylinders oriented Z, bottom slightly buried to intersect shell; caps remain closed.
def cylinder(name,loc,r,depth,material):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=depth,location=loc);o=bpy.context.object;o.name=name;o.data.materials.append(material);return o
# top hatch and two cosmetic pipe caps. All begin below shell top.
cylinder('Hatch neck',(-.55,0,2.80),.36,.16,dark);cylinder('Hatch flange',(-.55,0,2.915),.43,.07,steel);cylinder('Hatch sealed lid',(-.55,0,2.975),.34,.05,dark)
for x,y in [(1.05,0),(.45,.48)]:
 # lower tip inside shell at each lateral offset
 bottom=zc+math.sqrt(rad*rad-y*y)-.035
 cylinder('Nozzle neck',(x,y,bottom+.12),.13,.24,dark);cylinder('Nozzle closed flange',(x,y,bottom+.27),.20,.06,steel)
for o in [q for q in bpy.context.scene.objects if q.type=='MESH']:
 bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('tri','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name)
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for poly in o.data.polygons:
  nrm=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(nrm[i]))
  for li in poly.loop_indices:
   q=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((q.x,q.y) if axis==2 else ((q.x,q.z) if axis==1 else (q.y,q.z)))
bpy.ops.object.select_all(action='SELECT');bpy.ops.wm.save_as_mainfile(filepath=str(O.with_suffix('.blend')));bpy.ops.export_scene.gltf(filepath=str(O),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
O.with_suffix('.asset.json').write_text(json.dumps({'asset_id':'industrial_horizontal_tank','status':'STAGING UNVALIDATED','method':'original script-authored Mixar geometry','sources':sources,'scope':'static cosmetic artistic approximation; no pressure/fluid functionality, gameplay or engineering certification'},indent=2)+'\n',encoding='utf8')
