"""Original scripted exterior. Read-only reuse of project GLB/PBR helpers."""
import sys, json, hashlib, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'ferramentas'),str(ROOT/'ferramentas/soviet_housing')]
from build_ak47_classic import GLB,box,tube,unit,cross
from materials import add_surface,tinted_scan,source_records

OUT=ROOT/'assets/environment_3d/hospital_entrance'
OUT.mkdir(parents=True,exist_ok=True)
class ArchitecturalGLB(GLB):
 def mesh(self,name,faces,material,parent=0):
  node=super().mesh(name,faces,material,parent)
  primitive=self.doc['meshes'][-1]['primitives'][0]
  a=self.doc['accessors'][primitive['attributes']['NORMAL']]
  offset=self.doc['bufferViews'][a['bufferView']]['byteOffset']
  tangents=[]
  # Same planar UV projection as the read-only exporter. Tangent is the
  # direction of increasing U at constant V, including beveled/sloped faces.
  for i in range(a['count']):
   n=struct.unpack_from('<fff',self.data,offset+i*12)
   if abs(n[2])>.45: u,v=(1,0,0),(0,1,0)
   elif abs(n[1])>.45: u,v=(1,0,0),(0,0,1)
   else: u,v=(0,0,1),(0,1,0)
   t=unit(cross(v,n))
   if sum(x*y for x,y in zip(t,u))<0: t=tuple(-x for x in t)
   handed=1 if sum(x*y for x,y in zip(cross(n,t),v))>0 else -1
   tangents.append((*t,handed))
  primitive['attributes']['TANGENT']=self.accessor(tangents,'VEC4',4)
  return node

m=ArchitecturalGLB(); m.doc['nodes'][0]['name']='Hospital_entrance_exterior'; m.doc['asset']['copyright']='Original geometry; embedded project material maps, see provenance.'
plaster=add_surface(m,'Mineral ivory plaster','white_plaster_02',albedo=tinted_scan('white_plaster_02',(174,172,153),.48),normal_strength=.35)
concrete=add_surface(m,'Weathered concrete','concrete_floor_worn_001',normal_strength=.35)
frame=m.material('Dark painted metal',(.105,.135,.14),.58,.55)
glass=m.material('Opaque blue grey glazing',(.10,.19,.21),.28,.28)
trim=m.material('Pale fascia',(.55,.56,.50),.1,.7)
roof=m.material('Roof membrane',(.11,.13,.13),0,.92)
black=m.material('Gutter dark',(.07,.075,.07),.5,.55)
def B(n,x,y,z,sx,sy,sz,mat): box(m,n,x,y,z,sx,sy,sz,mat,bevel=min(.012,sx/8,sy/8,sz/8))
def T(n,a,b,r,mat): tube(m,n,a,b,r,mat,12)
# Y up; front is +Z. Shell front segmented around genuine door/window apertures.
B('foundation',0,.25,0,12,.5,6,concrete)
B('back wall',0,2.45,-2.88,11.52,3.9,.24,plaster)
for x in [-5.88,5.88]: B('side wall',x,2.45,0,.24,3.9,6,plaster)
# Facade openings: windows in left and right bays; entrance in center.
for x,w in [(-5.52,.48),(-2.95,.5),(-1.55,.5),(1.55,.5),(2.95,.5),(5.52,.48)]: B('facade pier',x,2.45,2.88,w,3.9,.24,plaster)
for x in [-2.25,2.25]: B('facade infill pier',x,2.45,2.88,.90,3.9,.24,plaster)
for x in [-4.25,4.25]:
 B('window upper infill',x,3.80,2.88,2.06,.30,.24,plaster)
 B('window sill masonry',x,.90,2.88,2.06,.8,.24,plaster)
 B('window lintel masonry',x,4.18,2.88,2.06,.44,.24,plaster)
 # glazing is behind exterior wall face z=3
 B('recessed glazing',x,2.46,2.80,2.05,2.30,.045,glass)
 for dx in [-1.02,0,1.02]: B('window mullion',x+dx,2.46,2.88,.055,2.4,.10,frame)
 for y in [1.27,2.1,3.65]: B('window transom',x,y,2.88,2.1,.065,.10,frame)
 B('projecting window sill',x,1.24,3.01,2.2,.09,.26,trim)
# center entrance opening, no full front wall behind doors
B('entrance lintel',0,3.8,2.88,2.6,1.2,.24,plaster)
for x in [-.63,.63]:
 B('door glazed leaf',x,1.65,2.79,1.18,2.3,.07,glass)
 for dx in [-.59,.59]: B('door vertical frame',x+dx,1.65,2.87,.055,2.35,.10,frame)
 for y in [.50,2.78,1.1]: B('door horizontal frame',x,y,2.87,1.18,.065,.10,frame)
 T('door pull',(x+(.37 if x<0 else -.37),1.15,2.96),(x+(.37 if x<0 else -.37),1.78,2.96),.025,trim)
B('entrance transom glazing',0,3.03,2.8,2.55,.42,.05,glass)
B('transom rail',0,2.81,2.89,2.65,.07,.1,frame)
# roof and parapet with visibly separate membrane
B('roof slab',0,4.55,0,12.3,.3,6.3,concrete)
B('roof membrane',0,4.72,0,11.85,.05,5.85,roof)
for x in [-6.0,6.0]: B('side parapet',x,4.9125,0,.25,.425,6.25,plaster)
for z in [-3.,3.]: B('roof parapet',0,4.9125,z,11.75,.425,.25,plaster)
# Entrance canopy with piers, edge and gutter
B('canopy slab',0,3.15,3.85,4.7,.22,2.4,concrete)
B('canopy fascia',0,3.24,5.02,4.75,.28,.14,trim)
for x in [-2.15,2.15]:
 B('canopy support',x,1.68,4.83,.18,2.9,.18,frame)
 T('downpipe',(x,3.22,4.92),(x,.50,4.92),.055,black)
B('canopy gutter',0,3.37,5.03,4.75,.10,.15,black)
# landing and steps left; separate wedge ramp on right
B('front landing',0,.42,3.58,5.0,.16,1.3,concrete)
for i in range(3):
 height=(i+1)*.125
 B('stair tread',-1.25,height/2,5.12-i*.35,2.35,height,.48,concrete)
# ramp prism slopes down towards +Z
x0,x1=.18,2.35; z0,z1=4.15,6.65; y0,y1=.5,.04
faces=[[(x0,0,z0),(x1,0,z0),(x1,0,z1),(x0,0,z1)],[(x0,y0,z0),(x0,y1,z1),(x1,y1,z1),(x1,y0,z0)],[(x0,0,z0),(x0,0,z1),(x0,y1,z1),(x0,y0,z0)],[(x1,0,z1),(x1,0,z0),(x1,y0,z0),(x1,y1,z1)],[(x0,0,z0),(x0,y0,z0),(x1,y0,z0),(x1,0,z0)],[(x0,0,z1),(x1,0,z1),(x1,y1,z1),(x0,y1,z1)]]
m.mesh('sloping access ramp',faces,concrete)
for x in [.24,2.29]:
 T('ramp handrail',(x,1.36,4.15),(x,.90,6.65),.035,frame)
 for t in [0,.5,1]:
  z=z0+(z1-z0)*t; y=y0+(y1-y0)*t
  T('ramp railing post',(x,y,z),(x,y+.86,z),.026,frame)
for x in [-2.40,-.1]:
 T('stair handrail',(x,1.27,4.16),(x,.86,5.35),.035,frame)
 for z,y in [(4.16,.4),(5.35,.0)]: T('stair railing post',(x,y,z),(x,y+.86,z),.025,frame)
# drainage channels and downspouts, seam bands
for x in [-5.65,5.65]: T('building downspout',(x,4.73,3.08),(x,.5,3.08),.06,black)
for z in [-2.2,-1,0,1,2.2]: B('roof seam',0,4.755,z,11.5,.018,.025,black)
path=OUT/'hospital_entrance.glb'; payload=m.save(path)
(OUT/'PROVENANCE.json').write_text(json.dumps({'geometry':'Original scripted geometry; no exact building reconstruction','sources':source_records(),'derivatives':'Tinted plaster albedo; roughness packed green and metalness blue; originals unchanged','sha256':hashlib.sha256(payload).hexdigest(),'scope':'Exterior only; no collision, LOD or runtime integration'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'sha256':hashlib.sha256(payload).hexdigest(),'meshes':len(m.doc['meshes']),'triangles':m.triangles,'bytes':len(payload)}))
