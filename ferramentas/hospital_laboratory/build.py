"""Original cosmetic laboratory, local Mixar script. Artistic dimensions only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/hospital_laboratory/laboratorio_hospitalar.glb'

def main():
 import bpy
 from mathutils import Vector
 claim=json.loads((ROOT/'ferramentas/hospital_laboratory/ownership.json').read_text(encoding='utf-8'))
 assert claim['owner']=='walled_gateway_approved_sequence' and claim['asset_id']=='hospital_laboratory'
 MODEL.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={r['asset_id']:r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}; sources=[]
 def mat(name,col,rough=.65,metal=0,source=None):
  m=bpy.data.materials.new(name); m.diffuse_color=(*col,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*col,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
  if source:
   for role,slot,space in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
    row=records[source]['maps'][role]; p=ROOT/row['path']; h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==row['sha256'],str(p); sources.append({'path':row['path'],'sha256':h,'role':role,'license':'CC0-1.0 per assets/residential_quality/PROVENANCE.json'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name=space
    if slot:m.node_tree.links.new(t.outputs['Color'],bs.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.22; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
  return m
 wall=mat('Mineral plaster',(1,1,1),source='white_plaster_02'); floor=mat('Concrete floor',(1,1,1),source='concrete_floor_worn_001'); enamel=mat('Pale enamel',(.53,.58,.55)); dark=mat('Graphite polymer',(.045,.06,.06)); accent=mat('Muted sage',(.19,.29,.27)); steel=mat('Satin metal',(.36,.40,.39),.36,.7); glass=mat('Opaque pale sample material',(.39,.56,.53),.25); white=mat('Instrument shell',(.72,.74,.70),.48)
 def box(name,loc,dim,material,bevel=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
  if bevel:
   mod=o.modifiers.new('edge','BEVEL'); mod.width=min(bevel,min(dim)*.30); mod.segments=2; bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 def rod(name,a,b,r,material):
  v=Vector(b)-Vector(a); bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2); o=bpy.context.object; o.name=name; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.data.materials.append(material); return o
 box('Floor',(0,0,-.10),(5.6,4.2,.2),floor); box('Back wall',(.075,2.025,1.4),(5.45,.15,2.8),wall); box('Left wall',(-2.725,0,1.4),(.15,4.2,2.8),wall)
 # Workbench and fitted basin are separate original volumes.
 box('Bench plinth',(-.35,1.52,.07),(3.65,.55,.14),dark)
 # Cabinet shell leaves genuine interior clearance below the sink.
 box('Bench cabinet floor',(-.35,1.52,.155),(3.75,.66,.03),enamel)
 box('Bench cabinet back',(-.35,1.835,.495),(3.75,.03,.65),enamel)
 for x in (-2.2125,1.5125):box('Bench cabinet side',(x,1.52,.495),(.025,.66,.65),enamel)
 # One contiguous counter ring: closed underside and hole walls, no seams
 # caused by beveled independent slabs on the same surface.
 outer=[(-2.275,1.10),(1.575,1.10),(1.575,1.88),(-2.275,1.88)]
 inner=[(-1.85,1.245),(-1.11,1.245),(-1.11,1.795),(-1.85,1.795)]
 vertices=[(x,y,z) for z in (.82,.89) for x,y in outer+inner]; faces=[]
 for i in range(4):
  j=(i+1)%4
  faces.extend([(8+i,8+j,12+j,12+i),(4+i,4+j,j,i),(i,j,8+j,8+i),(4+j,4+i,12+i,12+j)])
 mesh=bpy.data.meshes.new('Counter ring mesh'); mesh.from_pydata(vertices,[],faces); mesh.update()
 counter=bpy.data.objects.new('Bench top continuous ring',mesh); bpy.context.collection.objects.link(counter); counter.data.materials.append(steel)
 # Recessed cabinet face frame closes the reveals behind the door edges.
 for left,right in [(-2.20,-2.14),(-1.46,-1.42),(-.74,-.70),(-.02,.02),(.70,.74),(1.42,1.50)]:
  box('Cabinet front stile',((left+right)/2,1.205,.485),(right-left,.03,.63),enamel)
 box('Cabinet top front rail',(-.35,1.205,.81),(3.70,.03,.02),enamel)
 for x in (-1.8,-1.08,-.36,.36,1.08):
  box('Lower cupboard door',(x,1.176,.48),(.68,.028,.64),enamel,.006); rod('Door pull',(x+.24,1.145,.49),(x+.24,1.145,.62),.009,steel)
 # Real cosmetic basin: bottom and four walls below an open rim.
 box('Sink bowl floor',(-1.48,1.52,.66),(.74,.55,.02),steel,.003)
 for x in (-1.84,-1.12):box('Sink bowl side',(x,1.52,.785),(.02,.55,.23),steel,.002)
 for y in (1.255,1.785):box('Sink bowl end',(-1.48,y,.785),(.70,.02,.23),steel,.002)
 rod('Sink drain',(-1.48,1.52,.670),(-1.48,1.52,.673),.032,dark)
 for x in (-1.85,-1.11):box('Sink side rim',(x,1.52,.909),(.04,.55,.026),steel,.004)
 for y in (1.265,1.775):box('Sink edge rim',(-1.48,y,.909),(.72,.04,.026),steel,.004)
 rod('Faucet upright',(-1.48,1.84,.89),(-1.48,1.84,1.19),.025,steel); rod('Faucet spout',(-1.48,1.84,1.19),(-1.48,1.60,1.19),.025,steel); rod('Faucet tip',(-1.48,1.60,1.19),(-1.48,1.60,1.12),.022,steel)
 # Open wall sample compartments, physically attached at rear; simple anonymous bottles.
 for x in (-1.42,-.64,.14):
  box('Sample cupboard back',(x,1.93,1.95),(.675,.04,.735),accent)
  for z in (1.60,1.95,2.30):box('Sample cupboard shelf',(x,1.73,z),(.675,.36,.035),enamel,.003)
  for dx in (-.35,.35):box('Sample cupboard side',(x+dx,1.75,1.95),(.025,.40,.735),enamel,.003)
  for z in (1.7175,2.0675):
   for dx in (-.20,0,.20):
    rod('Unlabelled sample vial',(x+dx,1.69,z-.10),(x+dx,1.69,z+.08),.035,glass); rod('Vial cap',(x+dx,1.69,z+.08),(x+dx,1.69,z+.105),.037,white)
 # Closed freestanding medical refrigerator.
 box('Refrigerator body',(2.02,1.57,.99),(.90,.83,1.98),enamel,.025); box('Refrigerator closed door',(2.02,1.135,1.00),(.84,.055,1.86),white,.012); rod('Refrigerator handle',(2.30,1.087,.91),(2.30,1.087,1.42),.018,steel); box('Refrigerator plinth',(2.02,1.57,.045),(.80,.72,.09),dark)
 # Microscope: base, angled upright, stage, optic tube, eyepiece and objective.
 box('Microscope base',(-.25,1.42,.935),(.40,.31,.09),dark,.014); rod('Microscope arm',(-.38,1.51,.98),(-.34,1.52,1.34),.045,white); box('Microscope stage',(-.24,1.40,1.16),(.30,.22,.035),steel,.004); rod('Microscope optical tube',(-.35,1.52,1.36),(-.15,1.32,1.51),.05,white); rod('Microscope eyepiece',(-.15,1.32,1.51),(-.10,1.27,1.55),.045,dark); rod('Microscope objective',(-.25,1.40,1.34),(-.25,1.40,1.19),.025,steel); rod('Focus knob',(-.41,1.49,1.23),(-.30,1.49,1.23),.045,dark)
 # Closed, compact benchtop centrifuge, no functional interior.
 box('Centrifuge base',(.72,1.44,.995),(.57,.48,.21),white,.035); rod('Centrifuge lid',(.72,1.44,1.105),(.72,1.44,1.14),.20,accent); box('Centrifuge blank controls',(.72,1.185,1.00),(.25,.012,.065),dark,.003)
 for x in (.63,.72,.81):rod('Centrifuge button',(x,1.17,.98),(x,1.15,.98),.012,steel)
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
 for o in meshes:
  bpy.context.view_layer.objects.active=o; mod=o.modifiers.new('triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=(p.x/1.5,p.y/1.5) if axis==2 else ((p.x/1.5,p.z/1.5) if axis==1 else (p.y/1.5,p.z/1.5))
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(MODEL),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(MODEL.with_suffix('.blend')))
 meta={'id':'hospital_laboratory','label':'Laboratório hospitalar','method':'geometria original local Mixar/bpy por script','sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'meshes':len(meshes),'triangles':sum(len(o.data.polygons) for o in meshes),'authored_mesh_objects':len(meshes),'authored_triangles':sum(len(o.data.polygons) for o in meshes),'sources':sources,'scope':'Corte cosmético, dimensões artísticas, sem função médica, certificação ou integração','aesthetic_approval':'pending'}
 MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print('LAB_MODEL',json.dumps({k:v for k,v in meta.items() if k!='sources'}),flush=True)
if __name__=='__main__':main()
