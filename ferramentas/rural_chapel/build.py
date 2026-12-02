"""Original chapel. Import-safe: run with Mixar --python build.py. Z-up source."""
import math, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/rural-chapel'
SOURCES=[]

def material(name, color, source=None):
 import bpy
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=.82
 if source:
  records=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
  record=next(r for r in records['assets'] if r['asset_id']==source)
  for suffix,role,slot,space in [('diff','diffuse','Base Color','sRGB'),('rough','roughness','Roughness','Non-Color'),('nor_gl','normal_opengl',None,'Non-Color')]:
   path=ROOT/'assets/residential_quality/textures'/source/(source+'_'+suffix+'_1k.jpg')
   digest=hashlib.sha256(path.read_bytes()).hexdigest()
   assert digest==record['maps'][role]['sha256'],str(path)
   SOURCES.append({'path':path.relative_to(ROOT).as_posix(),'role':role,'sha256':digest,'license':'CC0-1.0; existing Poly Haven provenance'})
   tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(path),check_existing=True);tex.image.colorspace_settings.name=space
   if slot: m.node_tree.links.new(tex.outputs['Color'],p.inputs[slot])
   else:
    normal=m.node_tree.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.32;m.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color']);m.node_tree.links.new(normal.outputs['Normal'],p.inputs['Normal'])
 return m

def cube(name, loc, size, mat):
 import bpy
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); return o

def prism(name, poly, depth0, depth1, axis, mat):
 import bpy
 # polygon coordinates in facade-local horizontal,z plane
 def point(u,z,d): return (u,d,z) if axis=='front' else (d,u,z)
 vs=[point(u,z,d) for d in (depth0,depth1) for u,z in poly]; n=len(poly)
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(vs,[],faces); mesh.update(); obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mat); return obj

def wall_with_arch(prefix, axis, d0,d1, low, high, z0,ztop, openings, mat):
 # apertures are partitioned into narrow vertical strips; no wall behind the arch
 bounds={low,high}
 for center,r,spring,bottom in openings:
  bounds.update(center-r+2*r*i/16 for i in range(17))
 bounds=sorted(bounds)
 for idx,(a,b) in enumerate(zip(bounds,bounds[1:])):
  mid=(a+b)/2; active=next((x for x in openings if x[0]-x[1]-1e-6<mid<x[0]+x[1]+1e-6),None)
  if not active:
   prism(prefix+f'_solid_{idx}',[(a,z0),(b,z0),(b,ztop),(a,ztop)],d0,d1,axis,mat); continue
  c,r,spring,bottom=active
  if bottom>z0: prism(prefix+f'_under_{idx}',[(a,z0),(b,z0),(b,bottom),(a,bottom)],d0,d1,axis,mat)
  def top(u): return spring+math.sqrt(max(0,r*r-(u-c)**2))
  prism(prefix+f'_over_{idx}',[(a,top(a)),(b,top(b)),(b,ztop),(a,ztop)],d0,d1,axis,mat)

def arch_panel(name,c,r,spring,bottom,d0,d1,axis,mat):
 poly=[(c-r,bottom),(c+r,bottom),(c+r,spring)]
 poly += [(c+r*math.cos(i*math.pi/16),spring+r*math.sin(i*math.pi/16)) for i in range(1,17)]
 prism(name,poly,d0,d1,axis,mat)

def main():
 import bpy,bmesh
 from mathutils import Vector
 SOURCES.clear()
 receipt=json.loads((ROOT/'ferramentas/rural_chapel/ownership.json').read_text()); assert receipt['token']=='8728bdd3a1d241a79b5be78ffe9a6c00'
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 plaster=material('Reboco mineral',(.8,.78,.71),'white_plaster_02'); foundation=material('Embasamento concreto',(.42,.4,.36),'concrete_floor_worn_001'); roof=material('Ardosia existente',(.3,.26,.23),'roof_slates_02'); wood=material('Madeira',(.25,.14,.08),'wood_planks'); metal=material('Metal envelhecido',(.25,.23,.19)); glass=material('Vidro azul escuro simplificado',(.13,.22,.24)); stone=material('Aro mineral',(.55,.52,.46))
 # nave x +/-3, y +/-5; fachada y=-5
 cube('fundacao', (0,0,.22),(6,10,.44),foundation)
 wall_with_arch('fachada','front',-5,-4.72,-3,3,.44,4.25,[(0,1.0,2.56,.44)],plaster)
 cube('parede_fundo',(0,4.86,2.345),(6,.28,3.81),plaster)
 for side in (-1,1):
  wall_with_arch('lateral_'+str(side),'side',side*2.72,side*3,-4.72,4.72,.44,4.25,[(-2.25,.38,2.72,1.43),(2.25,.38,2.72,1.43)],plaster)
  for y in (-2.25,2.25):
   arch_panel('vidro',y,.355,2.72,1.47,side*2.78,side*2.81,'side',glass)
   for dx in (-.42,.42): cube('caixilho_vertical',(side*3.015,y+dx,2.08),(.08,.075,1.38),wood)
   cube('peitoril',(side*3.06,y,1.43),(.26,.95,.12),stone)
   cube('montante_janela',(side*3.03,y,2.1),(.08,.055,1.25),wood)
   for i in range(16):
    a=i*math.pi/16;b=(i+1)*math.pi/16
    prism('caixilho_arco',[(y+r*math.cos(t),2.72+r*math.sin(t)) for r,t in [(.38,a),(.38,b),(.44,b),(.44,a)]],side*2.99,side*3.07,'side',wood)
 arch_panel('porta_dupla',0,.96,2.56,.45,-4.92,-4.86,'front',wood)
 cube('junta_porta',(0,-4.96,1.48),(.035,.05,2.05),metal)
 for x in (-1.08,1.08): cube('portal_pilar',(x,-5.045,1.48),(.17,.15,2.08),stone)
 # ring arch segmented
 for i in range(16):
  a=i*math.pi/16; b=(i+1)*math.pi/16
  prism('portal_arco',[(r*math.cos(t),2.56+r*math.sin(t)) for r,t in [(1,a),(1,b),(1.17,b),(1.17,a)]],-5.08,-4.99,'front',stone)
 cube('soleira',(0,-5.15,.37),(2.35,.42,.14),stone)
 cube('degrau_superior',(0,-5.43,.15),(2.6,.68,.3),foundation)
 cube('degrau_inferior',(0,-5.94,.075),(2.9,.55,.15),foundation)
 # gables close exactly to roof underside z=4.25..5.85
 for y in (-5.0,4.72): prism('empena', [(-3,4.25),(3,4.25),(0,5.85)],y,y+.28,'front',plaster)
 for sign in (-1,1):
  # slab polygon x/z, full roof depth
  prism('agua_telhado',[(0,5.85),(sign*3.4,4.0367),(sign*3.4,4.25),(0,6.0633)],-5.35,5.35,'front',roof)
  cube('calha',(sign*3.42,0,4.04),(.12,10.8,.12),metal)
  cube('tubo_pluvial',(sign*3.42,4.92,2.02),(.1,.1,4.04),metal)
  for z in (.8,2.0,3.3): cube('suporte_pluvial',(sign*3.21,4.92,z),(.48,.07,.07),metal)
 cube('cumeeira',(0,0,6.06),(.18,10.8,.12),roof)
 # single open bell cote, supported on front roof/gable
 for x in (-.55,.55):
  left,right=x-.11,x+.11
  prism('sineira_base',[(left,6.0633-abs(left)*(1.8133/3.4)),(right,6.0633-abs(right)*(1.8133/3.4)),(right,6.0),(left,6.0)],-5.07,-4.73,'front',stone)
  cube('sineira_pilar',(x,-4.9,6.5375),(.22,.34,1.075),plaster)
 cube('sineira_travessa',(0,-4.9,7.08),(1.32,.38,.18),stone)
 for sign in (-1,1): prism('sineira_cobertura',[(0,7.55),(sign*.8,7.12),(sign*.8,7.25),(0,7.68)],-5.14,-4.65,'front',roof)
 for y in (-5.14,-4.77): prism('sineira_empena',[(-.706976744,7.17),(.706976744,7.17),(0,7.55)],y,y+.12,'front',plaster)
 cube('sino_suporte',(0,-4.9,6.92),(.1,.1,.28),metal)
 bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=.31,radius2=.16,depth=.48,location=(0,-4.9,6.59)); bpy.context.object.name='sino_cosmetico'; bpy.context.object.data.materials.append(metal)
 # triangulate and assign nondegenerate per-face UV projection
 for o in list(bpy.context.scene.objects):
  if o.type!='MESH': continue
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
  uv=o.data.uv_layers.new(name='UVMap')
  for p in o.data.polygons:
   n=(o.matrix_world.to_3x3()@p.normal).normalized(); dominant=max(range(3),key=lambda i:abs(n[i])); axes=[i for i in range(3) if i!=dominant]
   for li in p.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co; tile=4 if o.active_material==roof else 2; uv.data[li].uv=(v[axes[0]]/tile,v[axes[1]]/tile)
  o.select_set(False)
 OUT.mkdir(parents=True,exist_ok=True)
 bpy.ops.export_scene.gltf(filepath=str(OUT/'chapel_raw.glb'),export_format='GLB',export_tangents=True)
 (OUT/'source-records.json').write_text(json.dumps(SOURCES,ensure_ascii=False,indent=2),encoding='utf-8')
 print('CHAPEL_RAW',OUT/'chapel_raw.glb')
if __name__=='__main__': main()
