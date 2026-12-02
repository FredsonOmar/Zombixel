"""Original raised coop, authored locally via Mixar/bpy. Staging only."""
from pathlib import Path
import hashlib,json,math,struct,sys,importlib.util
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/rural-poultry-coop/candidate.glb'

def main():
 import bpy
 from mathutils import Vector
 own=json.loads((ROOT/'ferramentas/rural_poultry_coop/ownership.json').read_text(encoding='utf8'))
 assert own['owner']=='water-tower-footbridge-continuous-structures'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 rec=next(x for x in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets'] if x['asset_id']=='wood_planks')
 sources=[]
 def material(name,col,rough=.75,metal=0,wood=False):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
  if wood:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    r=rec['maps'][role];path=ROOT/r['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'];sources.append({'role':role,**r,'asset_page':rec['asset_page']})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 wood=material('Natural timber',(.55,.37,.23),wood=True);dark=material('Subdued metal',(.12,.13,.12),.65,.45);concrete=material('Concrete feet',(.38,.37,.34))
 def box(name,loc,size,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
 def beam(name,a,b,w,d,mat):
  a=Vector(a);b=Vector(b);o=box(name,(a+b)/2,(w,d,(b-a).length),mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
 # four ground pads, four timber legs meeting underside of floor
 for x in [-.94,.94]:
  for y in [-.73,.73]:
   box('Concrete pad',(x,y,.075),(.27,.27,.15),concrete);box('Leg',(x,y,.425),(.14,.14,.55),wood)
 for y in [-.73,.73]:box('Floor bearer',(0,y,.68),(2.1,.15,.12),wood)
 for x in [-.94,.94]:box('Longitudinal bearer',(x,0,.68),(.14,1.34,.12),wood)
 box('Floor',(0,0,.765),(2.2,1.8,.10),wood)
 # front wall surrounds a genuinely open access, 0.7 x 0.75 m
 for x in [-.725,.725]:box('Front side wall',(x,-.85,1.255),(.75,.10,.88),wood)
 box('Front above opening',(0,-.85,1.655),(.70,.10,.08),wood)
 box('Rear wall',(0,.85,1.255),(2.2,.10,.88),wood)
 for x in [-1.05,1.05]:box('Side wall',(x,0,1.255),(.10,1.6,.88),wood)
 # gables are solid triangular prisms, roof underside meets their slopes
 for y in [-.85,.85]:
  v=[(-1.1,y-.05,1.695),(1.1,y-.05,1.695),(0,y-.05,2.20),(-1.1,y+.05,1.695),(1.1,y+.05,1.695),(0,y+.05,2.20)]
  me=bpy.data.meshes.new('Gable');me.from_pydata(v,[],[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]);me.update();o=bpy.data.objects.new('Closed gable',me);bpy.context.collection.objects.link(o);o.data.materials.append(wood)
 for s in [-1,1]:
  # slab slopes from ridge to eave with true thickness
  angle=s*math.atan2(.505,1.1);o=box('Pitched roof',(s*.58,0,1.985),(1.28,2.08,.12),wood);o.rotation_euler[1]=angle
 # open leaf hinged left; oriented outwards, not covering aperture
 o=box('Open access door',(-.41,-1.20,1.20),(.08,.70,.75),wood)
 for z in [.96,1.45]:box('Door hinge',(-.38,-.925,z),(.09,.08,.09),dark)
 # ramp to sill, a continuous solid sloping plank plus cleats
 a=Vector((0,-2.22,.0301));b=Vector((0,-.90,.815));length=(b-a).length
 o=box('Ramp deck',(a+b)/2,(.62,length,.07),wood);o.rotation_euler[0]=math.atan2(b.z-a.z,b.y-a.y)
 for i in range(1,8):
  p=a.lerp(b,i/8);p.z+=.045;o=box('Ramp cleat',p,(.61,.055,.035),wood);o.rotation_euler[0]=math.atan2(b.z-a.z,b.y-a.y)
 # projecting closed nesting box attached directly to side
 box('Nesting box bottom',(1.33,.30,.85),(.56,.8,.10),wood)
 for y in [-.075,.675]:box('Nesting box wall',(1.33,y,1.06),(.56,.05,.42),wood)
 box('Nesting box end',(1.585,.30,1.06),(.05,.70,.42),wood)
 box('Nesting box closed lid',(1.33,.30,1.30),(.62,.86,.08),wood)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bpy.context.view_layer.objects.active=o;o.select_set(True);mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
  o.select_set(False)
 OUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 sys.path.insert(0,str(ROOT/'ferramentas/structure_completion_batch'));from tangent_check import audit_tangent_basis
 spec=importlib.util.spec_from_file_location('gltf_audit',ROOT/'ferramentas/soviet_housing/validate.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 audit=m.Audit(OUT);audit.container();audit.make_views();t=audit_tangent_basis(audit)
 if not t['passed']:
  if not (t['checked_corners'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<-.99):raise RuntimeError('Mixed tangent defect: '+str(t))
  raw=bytearray(OUT.read_bytes());jsonlen=struct.unpack_from('<I',raw,12)[0];binstart=12+8+jsonlen+8;seen=set()
  for mesh in audit.doc['meshes']:
   for primitive in mesh['primitives']:
    ai=primitive['attributes']['TANGENT']
    if ai in seen:continue
    seen.add(ai);access=audit.doc['accessors'][ai];view=audit.doc['bufferViews'][access['bufferView']];assert access['componentType']==5126 and access['type']=='VEC4' and 'sparse' not in access
    for i in range(access['count']):
     p=binstart+view.get('byteOffset',0)+access.get('byteOffset',0)+i*view.get('byteStride',16)+12;struct.pack_into('<f',raw,p,-struct.unpack_from('<f',raw,p)[0])
  OUT.write_bytes(raw);audit=m.Audit(OUT);audit.container();audit.make_views();assert audit_tangent_basis(audit)['passed']
 meta={'asset':'rural_poultry_coop','label':'Galinheiro rural','method':'original local Mixar/bpy scripted geometry','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'sources':sources,'status':'staged, not validated or published'}
 (OUT.parent/'candidate.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('BUILD',json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':main()
