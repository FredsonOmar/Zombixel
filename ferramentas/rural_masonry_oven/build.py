"""Original cosmetic oven; import-safe. Build via build_all.py."""
import json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from build import material,cube,prism,wall_with_arch,SOURCES

def owner():
 c=json.loads((ROOT/'ferramentas/rural_masonry_oven/ownership.json').read_text(encoding='utf-8'))
 assert c['asset_id']=='rural_masonry_oven' and c['owner']=='water-tower-footbridge-continuous-structures'

def main():
 import bpy,bmesh
 owner(); bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);SOURCES.clear()
 stone=material('Base concreto mineral',(.5,.48,.45),'concrete_floor_worn_001')
 brick=material('Alvenaria de tijolo',(.55,.33,.24),'brick_wall_006')
 floor=material('Piso refratario',(.51,.44,.36),'concrete_floor_worn_001')
 cube('base_assentada',(0,0,.43),(2.25,2.15,.86),stone)
 cube('laje_suporte',(0,0,.91),(2.4,2.3,.10),stone)
 cube('piso_refratario',(0,0,.98),(1.95,1.95,.06),floor)
 # Vault follows x/z half-circle, extruded y; hollow inner radius, thickness .15.
 # Parallel side walls carry it to the refractory floor.
 for s in (-1,1): cube('apoio_abobada',(s*.84,.10,1.115),(.16,1.62,.21),brick)
 for i in range(32):
  a=i*math.pi/32;b=(i+1)*math.pi/32
  prism('abobada_segmento',[(r*math.cos(t),1.22+r*math.sin(t)) for r,t in [(.76,a),(.76,b),(.92,b),(.92,a)]],-.71,.91,'front',brick)
 # closed rear wall, actual front tunnel remains unobstructed
 prism('fundo_interno',[(-.76,1.01),(.76,1.01),(.76,1.22)]+[(.76*math.cos(math.pi*i/32),1.22+.76*math.sin(math.pi*i/32)) for i in range(1,33)],.80,.91,'front',brick)
 # Infill joins the small mouth to the larger vault without a spurious open crescent.
 # Match the actual polygonal vault inner edge, rather than a circle
 # sampled on a different grid (which leaves gaps at both shoulders).
 arc=sorted((.76*math.cos(math.pi*i/32),1.22+.76*math.sin(math.pi*i/32)) for i in range(33))
 bounds=sorted(set([round(-.76+1.52*i/32,8) for i in range(33)]+[round(x,8) for x,_ in arc]))
 def upper(x):
  for (xa,za),(xb,zb) in zip(arc,arc[1:]):
   if xa-1e-7<=x<=xb+1e-7:return za+(zb-za)*(x-xa)/(xb-xa)
  raise ValueError(x)
 for i,(x0,x1) in enumerate(zip(bounds,bounds[1:])):
  def lower(x):return 1.31+math.sqrt(max(0,.38**2-x*x))
  if (x0+x1)/2 < -.38 or (x0+x1)/2 > .38:
   poly=[(x0,1.01),(x1,1.01),(x1,upper(x1)),(x0,upper(x0))]
  else:
   poly=[(x0,lower(x0)),(x1,lower(x1)),(x1,upper(x1)),(x0,upper(x0))]
  prism('fachada_preenchimento',poly,-.69,-.64,'front',brick)
 # vestibule side jambs and thick arched voussoirs; no occluding panel
 for s in (-1,1): cube('boca_ombreira',(s*.47,-.91,1.135),(.18,.50,.35),brick)
 for i in range(13):
  a=i*math.pi/13;b=(i+1)*math.pi/13
  prism('boca_arco_bloco',[(r*math.cos(t),1.31+r*math.sin(t)) for r,t in [(.38,a),(.38,b),(.56,b),(.56,a)]],-1.16,-.66,'front',brick)
 cube('soleira',(0,-1.04,1.005),(.76,.50,.05),floor)
 # stack sits on top of vault and penetrates shell slightly
 cube('chamine_corpo',(0,.15,2.27),(.36,.40,.54),brick)
 cube('chamine_coroa',(0,.15,2.56),(.49,.53,.08),stone)
 for o in list(bpy.context.scene.objects):
  if o.type!='MESH':continue
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
  uv=o.data.uv_layers.new(name='UVMap')
  for p in o.data.polygons:
   n=(o.matrix_world.to_3x3()@p.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]));axes=[i for i in range(3) if i!=axis]
   for li in p.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(v[axes[0]]/2,v[axes[1]]/2)
 out=ROOT/'output/rural-masonry-oven';out.mkdir(parents=True,exist_ok=True);owner()
 bpy.ops.export_scene.gltf(filepath=str(out/'oven_raw.glb'),export_format='GLB',export_tangents=True)
 (out/'source-records.json').write_text(json.dumps(SOURCES,indent=2),encoding='utf-8')
if __name__=='__main__':main()
