"""Original exterior, authored in Mixar/bpy. Importing this module has no effects."""
import hashlib, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CLAIM = ROOT/'assets/environment_3d/rural_barn/production-claim.json'
OUT = ROOT/'output/rural-barn/candidate.glb'

def main():
 import bpy
 from mathutils import Vector
 assert json.loads(CLAIM.read_text(encoding='utf8'))['owner']=='neighborhood-shop-sequence'
 OUT.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={x['asset_id']:x for x in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}
 def mat(name,color,source=None,metal=0,rough=.8):
  m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
  b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*color,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
  if source:
   for suffix,role,slot,cs in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
    rec=records[source]['maps'][role]; p=ROOT/rec['path']; assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256'],p
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name=cs
    if slot: m.node_tree.links.new(t.outputs['Color'],b.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.5; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],b.inputs['Normal'])
  return m
 wood=mat('Madeira',(.55,.38,.25),'wood_planks'); concrete=mat('Embasamento',(.5,.5,.5),'concrete_floor_worn_001'); roof=mat('Ardosia',(.35,.35,.35),'roof_slates_02'); dark=mat('Metal fosco',(.09,.1,.095),metal=.5); glass=mat('Vidro fosco',(.12,.18,.17),metal=.1,rough=.4)
 def box(name,loc,size,material,rot=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; o.rotation_euler[1]=rot; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o
 def beam(name,a,b,width,depth,material):
  a,b=Vector(a),Vector(b); d=b-a; o=box(name,(a+b)/2,(width,depth,d.length),material); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o
 box('Fundacao',(0,0,.2),(7.2,10.2,.4),concrete)
 # continuous shell backs individual vertical boards; opaque exterior only
 for y in (-4.94,4.94): box('Parede empena',(0,y,2.12),(7,.12,3.44),wood)
 for x in (-3.44,3.44): box('Parede lateral',(x,0,2.12),(.12,9.76,3.44),wood)
 for y in (-5.015,5.015):
  for i in range(35): box('Tabua frontal',(-3.4+i*.2,y,2.12),(.185,.035,3.44),wood)
 for x in (-3.515,3.515):
  for i in range(50): box('Tabua lateral',(x,-4.9+i*.2,2.12),(.035,.185,3.44),wood)
 for y in (-5.06,5.06):
  for z in (.52,3.68): box('Travessa empena',(0,y,z),(7.05,.1,.14),wood)
 for x in (-3.56,3.56):
  for z in (.52,3.68): box('Travessa lateral',(x,0,z),(.10,10,.14),wood)
 # filled gable prisms, apex under pitched roof
 for yy in (-4.94,4.94):
  verts=[(-3.5,yy-.06,3.84),(3.5,yy-.06,3.84),(0,yy-.06,5.62),(-3.5,yy+.06,3.84),(3.5,yy+.06,3.84),(0,yy+.06,5.62)]
  faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
  mesh=bpy.data.meshes.new('Empena'); mesh.from_pydata(verts,[],faces); mesh.update(); ob=bpy.data.objects.new('Empena preenchida',mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(wood)
  for x in (-3.3,-2.9,-2.5,-2.1,-1.7,-1.3,-.9,-.5,.5,.9,1.3,1.7,2.1,2.5,2.9,3.3):
   h=1.78*(1-abs(x)/3.5); box('Ripa empena',(x,yy+(-.08 if yy<0 else .08),3.84+h/2),(.035,.035,h),wood)
 # closed double doors sitting over opaque shell
 for x in (-.92,.92):
  box('Folha portao',(x,-5.11,1.88),(1.8,.12,2.96),wood)
  for z in (.55,3.21): box('Travessa portao',(x,-5.19,z),(1.78,.07,.13),wood)
  beam('Diagonal portao',(x-.78,-5.20,.62),(x+.78,-5.20,3.10),.14,.07,wood)
  for z in (.85,2.85):
   box('Dobradiça chapa',(x+(-.72 if x<0 else .72),-5.24,z),(.40,.15,.09),dark)
  box('Puxador',(x+(.65 if x<0 else -.65),-5.25,1.75),(.06,.17,.26),dark)
 box('Fecho central',(0,-5.27,1.78),(.45,.21,.08),dark)
 # Posts meet the lintel underside without overlapping coplanar front faces.
 for x in (-1.9,1.9): box('Marco portao',(x,-5.16,1.92),(.14,.26,3.04),wood)
 box('Verga portao',(0,-5.16,3.52),(3.95,.26,.16),wood)
 # gable louver is visually framed over backing, not functional
 box('Ventilacao alta',(0,-5.09,4.47),(1.1,.05,.52),dark)
 for z in (4.27,4.37,4.47,4.57,4.67): box('Palheta ventilacao',(0,-5.13,z),(1.1,.04,.035),wood)
 # small side window, glazed appearance only
 box('Janela lateral',(3.57,-1.25,2.55),(.07,1.15,.95),glass)
 for y in (-1.85,-.65): box('Caixilho lateral',(3.63,y,2.55),(.1,.10,.96),wood)
 for z in (2.02,2.55,3.08): box('Caixilho lateral',(3.63,-1.25,z),(.1,1.1 if z==2.55 else 1.3,.1),wood)
 # two thick roof slabs with overhang and ridge
 rise=1.78; half=3.5; angle=math.atan2(rise,half); length=math.hypot(3.95,3.95*rise/half)
 for s in (-1,1):
  box('Agua telhado',(s*1.975,0,5.62-1.975*rise/half),(length,10.8,.18),roof,s*angle)
  box('Calha',(s*3.93,0,3.60),(.18,10.9,.16),dark)
  box('Condutor',(s*3.55,-4.85,1.96),(.11,.11,3.1),dark)
  box('Ligacao condutor',(s*3.74,-4.85,3.52),(.40,.11,.11),dark)
 box('Cumeeira',(0,0,5.70),(.25,10.9,.15),dark)
 bpy.context.view_layer.update()
 for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for polygon in o.data.polygons:
   normal=(o.matrix_world.to_3x3() @ polygon.normal).normalized()
   for li in polygon.loop_indices:
    p=o.matrix_world @ o.data.vertices[o.data.loops[li].vertex_index].co
    uv.data[li].uv=(p.x/1.5,p.y/1.5) if abs(normal.z)>.6 else ((p.x/1.5,p.z/1.5) if abs(normal.y)>.6 else (p.y/1.5,p.z/1.5))
 bpy.ops.object.select_all(action='SELECT')
 bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 print('CANDIDATE',OUT,hashlib.sha256(OUT.read_bytes()).hexdigest())

if __name__=='__main__': main()
