"""Original static well, Mixar/bpy. Run only through build_all.py."""
import json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from build import material,cube,prism,SOURCES

def main():
 import bpy,bmesh
 from mathutils import Vector
 claim=json.loads((ROOT/'ferramentas/rural_covered_well/ownership.json').read_text());assert claim['token']=='13965359a1f6488abc7c1c89b2ee268a' and claim['owner']=='modular-staircase-waiting-restroom-chapel-sequence'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);SOURCES.clear()
 stone=material('Alvenaria mineral',(.5,.48,.43),'concrete_floor_worn_001');wood=material('Madeira',(.27,.16,.09),'wood_planks');roof=material('Cobertura mineral',(.3,.28,.25),'roof_slates_02');metal=material('Metal escuro',(.12,.12,.11));rope=material('Corda',(.45,.36,.22));bottom=material('Fundo neutro cosmetico',(.19,.18,.16))
 def ring(name,ro,ri,z0,z1,mat,n=48,x=0,y=0):
  vs=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),z) for z,r in [(z0,ro),(z1,ro),(z0,ri),(z1,ri)] for i in range(n)];faces=[]
  for i in range(n):
   j=(i+1)%n;faces.extend([(i,j,n+j,n+i),(2*n+j,2*n+i,3*n+i,3*n+j),(n+i,n+j,3*n+j,3*n+i),(j,i,2*n+i,2*n+j)])
  me=bpy.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(mat);return o
 def cylinder(name,a,b,r,mat,n=20):
  a,b=Vector(a),Vector(b);d=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=d.length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);return o
 def beam(name,a,b,w,mat):
  a,b=Vector(a),Vector(b);o=cube(name,(a+b)/2,(w,w,(b-a).length),mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
 ring('base_anel',1.21,.79,0,.12,stone);ring('parede_poco',1.02,.78,.12,1.04,stone);ring('capeamento',1.09,.75,1.04,1.16,stone)
 cylinder('fundo_rebaixado',(0,0,.11),(0,0,.14),.78,bottom,48)
 for s in (-1,1):
  cube('sapata',(s*1.13,0,.16),(.28,.36,.32),stone);cube('esteio',(s*1.13,0,1.515),(.2,.22,2.39),wood)
  beam('mao_francesa',(s*1.13,0,2.1),(s*.57,0,2.67),.12,wood)
 cube('travessa',(0,0,2.79),(2.46,.24,.16),wood)
 for x in (-1.13,1.13):cube('apoio_cobertura',(x,0,3.085),(.16,.16,.43),wood)
 # slopes along y, supported by transverse rafters at x=posts
 for s in (-1,1):
  # polygon y,z extruded along x
  prism('agua_telhado',[(0,3.30),(s*1.0,2.72),(s*1.0,2.82),(0,3.40)],-1.40,1.40,'side',roof)
  for x in (-1.13,1.13):beam('caibro',(x,0,3.30),(x,s*1.0,2.72),.11,wood)
 cube('cumeeira',(0,0,3.39),(2.85,.14,.12),roof)
 for s in (-1,1):
  cylinder('mancal',(s*1.01,0,1.74),(s*1.25,0,1.74),.095,metal)
 cylinder('rolo',(-1.14,0,1.74),(1.14,0,1.74),.115,wood,32)
 cylinder('eixo_manivela',(1.14,0,1.74),(1.42,0,1.74),.045,metal)
 cylinder('braco_manivela',(1.42,0,1.74),(1.42,0,1.42),.035,metal)
 cylinder('punho_manivela',(1.42,0,1.42),(1.62,0,1.42),.05,wood)
 # bucket lip at .70, rope attached to handle centered under roll
 ring('balde_parede',.24,.205,.35,.70,wood,32);ring('balde_aro',.255,.20,.675,.72,metal,32)
 cylinder('balde_fundo',(0,0,.35),(0,0,.38),.205,wood,32)
 for z in (.41,.62):ring('balde_cinta',.247,.239,z,z+.035,metal,32)
 for s in (-1,1):beam('alca_balde',(s*.22,0,.68),(0,0,.90),.025,metal)
 cylinder('corda',(0,0,.89),(0,0,1.66),.022,rope,16)
 for o in list(bpy.context.scene.objects):
  if o.type!='MESH':continue
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
  uv=o.data.uv_layers.new(name='UVMap')
  for p in o.data.polygons:
   n=(o.matrix_world.to_3x3()@p.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]));axes=[i for i in range(3) if i!=axis]
   for li in p.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(v[axes[0]]/2,v[axes[1]]/2)
 out=ROOT/'output/rural-covered-well';out.mkdir(parents=True,exist_ok=True)
 bpy.ops.export_scene.gltf(filepath=str(out/'well_raw.glb'),export_format='GLB',export_tangents=True)
 (out/'source-records.json').write_text(json.dumps(SOURCES,indent=2),encoding='utf-8')
if __name__=='__main__':main()
