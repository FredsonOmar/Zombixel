"""Original hospital fixtures, authored locally in Mixar; safe to import."""
from pathlib import Path
import json, math, hashlib, sys, subprocess
ROOT=Path(__file__).resolve().parents[2]
TOOLS=Path(__file__).resolve().parent
ASSETS=ROOT/'assets/environment_3d/hospital_wayfinding_lighting'
OUTPUT=ROOT/'output/hospital-wayfinding-lighting'

def main():
 import bpy
 from mathutils import Vector
 ASSETS.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((TOOLS/'manifest.json').read_text(encoding='utf8'))
 def mat(name,color,metal=0,rough=.65,img=None):
  m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*color,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
  if img:
   t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(img),check_existing=True); m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
  return m
 def box(name,loc,size,material,bevel=.004):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
  if bevel:
   mod=o.modifiers.new('Soft edge','BEVEL'); mod.width=min(bevel,min(size)*.4); mod.segments=2; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 def cylinder(name,loc,r,depth,material,rotation=(0,0,0)):
  bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=depth,location=loc,rotation=rotation); o=bpy.context.object;o.name=name;o.data.materials.append(material);return o
 def print_plane(w,h,material):
  mesh=bpy.data.meshes.new('Front print'); mesh.from_pydata([(-w/2,-.023,-h/2),(w/2,-.023,-h/2),(w/2,-.023,h/2),(-w/2,-.023,h/2)],[],[(0,1,2),(0,2,3)]);mesh.update();o=bpy.data.objects.new('Printed face -Y',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(material)
  uv=mesh.uv_layers.new(name='UVMap'); coords=[(0,0),(1,0),(1,1),(0,1)]
  for poly in mesh.polygons:
   for li in poly.loop_indices: uv.data[li].uv=coords[mesh.loops[li].vertex_index]
  return o
 records=[]
 for item in manifest['items']:
  for state in item['states']:
   bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
   id=item['id']; key=id+'__'+state
   frame=mat('Anodized graphite',(.105,.14,.15),.65,.4); body=mat('Warm neutral enamel',(.52,.57,.55),.45,.56); opal=mat('Opal unlit',(.72,.76,.72),0,.52); dark=mat('Fastener',(.055,.07,.07),.7,.4)
   sources=[{'path':'ferramentas/hospital_wayfinding_lighting/build.py','sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'role':'local original scripted geometry'}]
   if id not in ('ceiling_fixture','wall_fixture'):
    w,h=(1.2,.3) if id=='direction_board' else ((.34,.34) if id=='floor_plate' else (.48,.3))
    box('Mount backing',(0,.012,0),(w*.84,.024,h*.72),dark)
    box('Metal rim',(0,0,0),(w,.035,h),frame,.006)
    box('Inset panel',(0,-.019,0),(w-.018,.006,h-.018),body,.001)
    path=ASSETS/'prints'/f'{id}_{state}.png'; image=mat('Original print', (1,1,1),img=path);print_plane(w-.03,h-.03,image)
    for x in (-w*.43,w*.43):
     for z in (-h*.39,h*.39): cylinder('Mount screw',(x,-.020,z),.006,.006,dark,(math.pi/2,0,0))
    sources.append({'path':str(path.relative_to(ROOT)).replace('\\','/'),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'role':'original printed front texture'})
   elif id=='ceiling_fixture':
    box('Ceiling bracket top',(0,0,.025),(1.18,.30,.05),frame,.008)
    box('Recessed reflector',(0,0,-.014),(1.13,.25,.035),body,.006)
    for x in (-.53,.53): box('End cap',(x,0,-.065),(.045,.27,.13),frame,.008)
    for y in (-.07,.07):
     cylinder('Tube holder L',(-.51,y,-.09),.033,.032,dark,(0,math.pi/2,0));cylinder('Tube holder R',(.51,y,-.09),.033,.032,dark,(0,math.pi/2,0))
     if state=='broken_off' and y>0:
      cylinder('Damaged shortened diffuser',(-.14,y,-.09),.024,.70,opal,(0,math.pi/2,0))
     else: cylinder('Unlit tubular diffuser',(0,y,-.09),.029,1.0,opal,(0,math.pi/2,0))
   else:
    box('Wall mounting plate',(0,.018,0),(.38,.035,.20),dark,.006)
    box('Rectangular housing',(0,-.015,0),(.46,.08,.26),frame,.012)
    box('Inner surround',(0,-.06,0),(.42,.025,.22),body,.006)
    if state=='broken_off':
     box('Diffuser retained segment',(-.075,-.078,0),(.25,.016,.18),opal,.004)
     box('Diffuser recessed exposed segment',(.125,-.068,0),(.13,.008,.18),opal,.002)
     box('Break seam',(.048,-.081,0),(.006,.004,.18),dark,.001)
    else: box('Unlit opaline diffuser',(0,-.078,0),(.39,.016,.18),opal,.004)
   objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
   for o in objects:
    bpy.context.view_layer.objects.active=o; tr=o.modifiers.new('Triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tr.name)
    if o.name.startswith('Printed face'): continue
    uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
    for p in o.data.polygons:
     n=(o.matrix_world.to_3x3()@p.normal).normalized();axis=max(range(3),key=lambda k:abs(n[k]))
     for li in p.loop_indices:
      v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
      uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
   bpy.ops.object.select_all(action='SELECT');out=ASSETS/(key+'.glb');bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True,export_tangents=True,export_apply=True)
   pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
   records.append({'id':id,'state':state,'label':item['label'],'path':str(out.relative_to(ROOT)).replace('\\','/'),'dimensions':{'x_m':dims[0],'y_m':dims[1],'z_m':dims[2],'coordinate_system':'autoria Z-up, frente -Y; GLB Y-up'},'sources':sources,'usage':'placa ilustrativa não normativa' if id not in ('wall_fixture','ceiling_fixture') else 'adereço estático apagado, sem emissão ou Light3D'})
 OUTPUT.mkdir(parents=True,exist_ok=True)
 (OUTPUT/'inventory.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 result=subprocess.run(['python',str(TOOLS/'audit_export.py')],cwd=str(ROOT));
 if result.returncode: raise RuntimeError('Export audit failed: '+str(result.returncode))
if __name__=='__main__': main()
