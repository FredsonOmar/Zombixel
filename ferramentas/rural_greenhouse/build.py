"""Original static greenhouse, local Mixar/bpy geometry. No scene integration."""
from pathlib import Path
import json,hashlib,math
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'assets/environment_3d/rural_greenhouse/estufa_rural.glb'
def main():
 import bpy
 from mathutils import Vector
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 rec=next(x for x in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets'] if x['asset_id']=='concrete_floor_worn_001')
 sources=[]
 def material(name,col,rough=.5,metal=0,alpha=1,texture=False):
  m=bpy.data.materials.new(name);m.diffuse_color=(*col,alpha);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,alpha);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Alpha'].default_value=alpha
  if alpha<1:m.surface_render_method='DITHERED'
  if texture:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    r=rec['maps'][role]; path=ROOT/r['path']; assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'];sources.append({'role':role,**r,'license':'CC0-1.0','provider':'Poly Haven','source':rec['asset_page']})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.2;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 concrete=material('Concrete foundation',(.6,.6,.58),texture=True); frame=material('Weathered galvanized frame',(.27,.32,.29),.48,.65); trim=material('Dark seals and hardware',(.07,.085,.08),.55,.25); glass=material('Glass translucent',(.57,.74,.73),.19,alpha=.22)
 def box(name,loc,size,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
 def beam(name,a,b,width,mat):
  a=Vector(a);b=Vector(b);o=box(name,(a+b)/2,(width,width,(b-a).length),mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
 def pane(name,verts):
  me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(0,1,2,3)]);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(glass);return o
 # masonry curb, interrupted at front door
 for x in [-2.43,2.43]:box('Foundation side', (x,0,.18),(.14,8,.36),concrete)
 box('Foundation rear',(0,3.93,.18),(4.72,.14,.36),concrete)
 for x in [-1.47,1.47]:box('Foundation front', (x,-3.93,.18),(1.78,.14,.36),concrete)
 # five structural frames eave height 2.4, ridge 3.6
 for y in [-4,-2,0,2,4]:
  for x in [-2.45,2.45]:beam('Portal upright',(x,y,.36),(x,y,2.4),.09,frame);beam('Portal rafter',(x,y,2.4),(0,y,3.6),.09,frame)
  beam('Portal tie',(-2.45,y,2.4),(2.45,y,2.4),.055,frame)
 for x in [-2.45,2.45]:
  for z in [.38,1.4,2.4]:beam('Side horizontal',(x,-4,z),(x,4,z),.045,frame)
  for ya,yb in [(-4,-2),(2,4)]:beam('Diagonal bracing',(x,ya,.4),(x,yb,2.38),.03,frame)
  for y in [-3,-1,1,3]:beam('Side window mullion',(x,y,.38),(x,y,2.4),.035,frame)
  for y in [-3.5,-2.5,-1.5,-.5,.5,1.5,2.5,3.5]:
   for z in [.89,1.9]:pane('Glass side panel',[(x,y-.47,z-.48),(x,y+.47,z-.48),(x,y+.47,z+.48),(x,y-.47,z+.48)])
 # roof glass: sloped from eave to ridge; bay middle + side splits; vent on right at y=1..2
 for sign in [-1,1]:
  for k in range(8):
   y=-4+k
   for j in range(2):
    xa=j*1.225;xb=(j+1)*1.225
    if sign==1 and k==5 and j==0:
     # raised flap hinged at ridge; open lower edge by 14 cm, actual gap
     pane('Glass vent open',[(0,y+.04,3.61),(sign*1.20,y+.04,3.6-1.20*1.2/2.45+.14),(sign*1.20,y+.96,3.6-1.20*1.2/2.45+.14),(0,y+.96,3.61)])
     for yy in [y+.04,y+.96]:beam('Vent sash', (0,yy,3.61),(sign*1.20,yy,3.6-1.20*1.2/2.45+.14),.045,frame)
     beam('Vent free edge',(sign*1.20,y+.04,3.6-1.20*1.2/2.45+.14),(sign*1.20,y+.96,3.6-1.20*1.2/2.45+.14),.045,frame)
     continue
    pane('Glass roof panel',[(sign*(xa+.025),y+.025,3.6-(xa+.025)*1.2/2.45),(sign*(xb-.025),y+.025,3.6-(xb-.025)*1.2/2.45),(sign*(xb-.025),y+.975,3.6-(xb-.025)*1.2/2.45),(sign*(xa+.025),y+.975,3.6-(xa+.025)*1.2/2.45)])
  # The ridge belongs to one roof half: two exact overlapping bars z-fight.
  for x in ([0,sign*1.225,sign*2.45] if sign<0 else [sign*1.225,sign*2.45]):beam('Roof longitudinal glazing bar',(x,-4,3.6-abs(x)*1.2/2.45),(x,4,3.6-abs(x)*1.2/2.45),.04,frame)
  for y in [-3,-1,1,3]:beam('Roof transverse glazing bar',(0,y,3.6),(sign*2.45,y,2.4),.035,frame)
 # end wall glass triangles, glazing and closed front door
 for y in [-4,4]:

  me=bpy.data.meshes.new('Gable glass');me.from_pydata([(-2.4,y,2.43),(2.4,y,2.43),(0,y,3.57)],[],[(0,1,2)]);me.update();o=bpy.data.objects.new('Gable glass',me);bpy.context.collection.objects.link(o);o.data.materials.append(glass)
  for x in [-1.2,1.2]:beam('End mullion',(x,y,.38),(x,y,2.4),.05,frame)
  beam('End transom',(-2.45,y,1.4),(2.45,y,1.4),.04,frame)
  for x in [-1.82,1.82]:
   for z in [.89,1.9]:pane('End glass',[(x-.57,y,z-.48),(x+.57,y,z-.48),(x+.57,y,z+.48),(x-.57,y,z+.48)])
  if y>0:
   for x in [-.6,.6]:
    for z in [.89,1.9]:pane('Rear glass',[(x-.57,y,z-.48),(x+.57,y,z-.48),(x+.57,y,z+.48),(x-.57,y,z+.48)])
  else:
   for x in [-1.18,1.18]:beam('Door jamb',(x,y-.035,.05),(x,y-.035,2.3),.08,frame)
   beam('Door head',(-1.18,y-.035,2.3),(1.18,y-.035,2.3),.08,frame)
   for x in [-1.08,1.08]:beam('Door stile',(x,y-.075,.1),(x,y-.075,2.24),.065,frame)
   for z in [.1,1.15,2.24]:beam('Door rail',(-1.08,y-.075,z),(1.08,y-.075,z),.065,frame)
   for z in [.63,1.69]:pane('Glass door', [(-1.04,y-.078,z-.49),(1.04,y-.078,z-.49),(1.04,y-.078,z+.49),(-1.04,y-.078,z+.49)])
   box('Door handle',(.86,y-.14,1.14),(.055,.08,.25),trim)
   for z in [.32,1.1,2.03]:box('Door hinge',(-1.14,y-.14,z),(.10,.08,.12),trim)
 # gutters represented by three strips forming open channel, downpipes
 for x in [-2.53,2.53]:
  box('Gutter bottom',(x,0,2.31),(.17,8.12,.035),frame)
  for dx in [-.07,.07]:box('Gutter lip',(x+dx,0,2.37),(.035,8.12,.12),frame)
  beam('Downpipe',(x,3.98,2.31),(x,3.98,.12),.065,frame)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bpy.context.view_layer.objects.active=o;o.select_set(True);mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
  o.select_set(False)
 OUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 # This Mixar export was independently measured to invert every handedness sign.
 # Correct only if all exported triangle corners exhibit exactly that failure.
 import sys,struct,importlib.util
 sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'))
 from tangent_check import audit_tangent_basis
 spec=importlib.util.spec_from_file_location('local_gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 audit=module.Audit(OUT);audit.container();audit.make_views();t=audit_tangent_basis(audit)
 if not t['passed']:
  if not (t['checked_corners'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<-.99):raise RuntimeError('Tangent error is not the measured universal handedness inversion: '+str(t))
  raw=bytearray(OUT.read_bytes());jsonlen=struct.unpack_from('<I',raw,12)[0];binstart=12+8+jsonlen+8;seen=set()
  for mesh in audit.doc['meshes']:
   for primitive in mesh['primitives']:
    ai=primitive['attributes']['TANGENT']
    if ai in seen:continue
    seen.add(ai);access=audit.doc['accessors'][ai];view=audit.doc['bufferViews'][access['bufferView']];assert access['componentType']==5126 and access['type']=='VEC4' and 'sparse' not in access
    stride=view.get('byteStride',16);offset=binstart+view.get('byteOffset',0)+access.get('byteOffset',0)
    for i in range(access['count']):
     p=offset+i*stride+12;w=struct.unpack_from('<f',raw,p)[0];struct.pack_into('<f',raw,p,-w)
  OUT.write_bytes(raw);audit=module.Audit(OUT);audit.container();audit.make_views();assert audit_tangent_basis(audit)['passed']
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box];meta={'asset':'estufa_rural','label':'Estufa rural','method':'Original local Mixar/bpy authored geometry','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objs),'mesh_objects':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'bounds_source_xyz':[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)],'units':'metres','sources':sources,'glass':'PBR analytical alpha blended; no opaque shell','scope':'Single static greenhouse; no plants, gameplay, collision, animation or Godot integration'};OUT.with_suffix('.asset.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('RESULT',json.dumps({k:v for k,v in meta.items() if k!='sources'}))
if __name__=='__main__':main()
