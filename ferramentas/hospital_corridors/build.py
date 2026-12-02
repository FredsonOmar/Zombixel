"""Original modular corridors. Run with Mixar -b --python build.py; import is inert."""
from pathlib import Path
import json, hashlib, sys
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/environment_3d/hospital_corridors'
SPECS={'straight':('Corredor reto',('N','S')),'corner':('Corredor em L',('S','E')),'t':('Junção T',('S','E','W')),'cross':('Cruzamento',('N','S','E','W'))}
def main():
 import bpy
 OUT.mkdir(parents=True,exist_ok=True)
 provenance=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
 records={v['asset_id']:v for v in provenance['assets']}
 sources=[]
 def material(name,color,source=None,derived=None):
  m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Roughness'].default_value=.78
  if source:
   for role in ('diffuse','roughness','normal_opengl'):
    record=records[source]['maps'][role]
    if role=='diffuse' and derived: record=next(x for x in provenance['color_derivatives'] if x['path'].endswith(derived))
    p=ROOT/record['path']; digest=hashlib.sha256(p.read_bytes()).hexdigest()
    if digest!=record['sha256']: raise ValueError('provenance hash mismatch '+str(p))
    sources.append({'path':record['path'],'sha256':digest})
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
    if role=='normal_opengl':
     n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.35; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
    else: m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color' if role=='diffuse' else 'Roughness'])
  return m
 def box(name,loc,size,mat):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat); return o
 def union_prisms(name,rectangles,z0,z1,mat):
  # Exact rectangular union: emit only exposed faces, never coincident caps.
  xs=sorted({round(r[i],6) for r in rectangles for i in (0,2)})
  ys=sorted({round(r[i],6) for r in rectangles for i in (1,3)})
  occupied={(i,j) for i in range(len(xs)-1) for j in range(len(ys)-1)
   if any(a<(xs[i]+xs[i+1])/2<c and b<(ys[j]+ys[j+1])/2<d for a,b,c,d in rectangles)}
  vertices=[]; faces=[]; lookup={}
  def face(coords):
   ids=[]
   for co in coords:
    if co not in lookup: lookup[co]=len(vertices); vertices.append(co)
    ids.append(lookup[co])
   faces.append(tuple(ids))
  for i,j in sorted(occupied):
   a,c=xs[i:i+2]; b,d=ys[j:j+2]
   face([(a,b,z1),(c,b,z1),(c,d,z1),(a,d,z1)])
   face([(a,d,z0),(c,d,z0),(c,b,z0),(a,b,z0)])
   if (i-1,j) not in occupied: face([(a,b,z0),(a,b,z1),(a,d,z1),(a,d,z0)])
   if (i+1,j) not in occupied: face([(c,b,z0),(c,d,z0),(c,d,z1),(c,b,z1)])
   if (i,j-1) not in occupied: face([(a,b,z0),(c,b,z0),(c,b,z1),(a,b,z1)])
   if (i,j+1) not in occupied: face([(a,d,z0),(a,d,z1),(c,d,z1),(c,d,z0)])
  mesh=bpy.data.meshes.new(name); mesh.from_pydata(vertices,[],faces); mesh.update()
  obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); obj.data.materials.append(mat)
  return obj
 for key,(label,arms) in SPECS.items():
  bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
  floor=material('Concreto claro PBR',(.7,.7,.7),'concrete_floor_worn_001','concrete_floor_worn_001_pale_calibrated_1k.png')
  wall=material('Pintura hospitalar PBR',(.8,.8,.8),'white_plaster_02','white_plaster_02_paint_calibrated_1k.png')
  rail=material('Proteção cinza quente',(.27,.31,.30)); base=material('Rodapé vinílico',(.18,.22,.22)); lamp=material('Difusor opalino',(.85,.86,.81)); metal=material('Alumínio escovado',(.36,.4,.4))
  cells={(x,y) for x in (-1,0) for y in (-1,0)}
  if 'N' in arms: cells.update((x,1) for x in (-1,0))
  if 'S' in arms: cells.update((x,-2) for x in (-1,0))
  if 'E' in arms: cells.update((1,y) for y in (-1,0))
  if 'W' in arms: cells.update((-2,y) for y in (-1,0))
  union_prisms('Piso contínuo',[(2*x,2*y,2*x+2,2*y+2) for x,y in cells],-.12,0,floor)
  walls=[]; trims={name:[] for name in ('Rodapé','Faixa de proteção')}
  edges=[(1,0,'E'),(-1,0,'W'),(0,1,'N'),(0,-1,'S')]
  for x,y in sorted(cells):
   for dx,dy,d in edges:
    if (x+dx,y+dy) in cells: continue
    boundary=(d=='E' and x==1 or d=='W' and x==-2 or d=='N' and y==1 or d=='S' and y==-2)
    if boundary and d in arms: continue
    if dx: loc=(2*(x+(dx>0)),2*y+1); size=(.18,2)
    else: loc=(2*x+1,2*(y+(dy>0))); size=(2,.18)
    # Wall lies outside walkable polygon.
    cx=loc[0]+dx*.09; cy=loc[1]+dy*.09
    walls.append((cx-size[0]/2,cy-size[1]/2,cx+size[0]/2,cy+size[1]/2))
    # inset fixtures are attached to interior face; stop short of ends
    for z,h,depth,mat,n in [(.09,.18,.035,base,'Rodapé'),(1.05,.12,.045,rail,'Faixa de proteção'),(2.52,.18,.075,lamp,'Luminária')]:
     sx,sy=(depth,2) if dx else (2,depth)
     tx,ty=loc[0]-dx*depth/2,loc[1]-dy*depth/2
     if n in trims: trims[n].append((tx-sx/2,ty-sy/2,tx+sx/2,ty+sy/2))
     else: box(n,(tx,ty,z),(depth,1.64,h) if dx else (1.64,depth,h),mat)
    sx,sy=(.08,1.78) if dx else (1.78,.08)
    box('Aro luminária',(loc[0]-dx*.04,loc[1]-dy*.04,2.405),(sx,sy,.04),metal)
  # Close the small square at every re-entrant wall junction.
  for sx,sy,a,b in [(1,1,'E','N'),(1,-1,'E','S'),(-1,1,'W','N'),(-1,-1,'W','S')]:
   if a in arms and b in arms:
    cx,cy=sx*2.09,sy*2.09; walls.append((cx-.09,cy-.09,cx+.09,cy+.09))
  union_prisms('Paredes contínuas',walls,0,3,wall)
  union_prisms('Rodapé contínuo',trims['Rodapé'],0,.18,base)
  union_prisms('Proteção contínua',trims['Faixa de proteção'],.99,1.11,rail)
  bpy.context.view_layer.update()
  for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
   uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap'); tile=3 if o.active_material==floor else 1
   for p in o.data.polygons:
    normal=(o.matrix_world.to_3x3()@p.normal).normalized()
    for i in p.loop_indices:
     co=o.matrix_world@o.data.vertices[o.data.loops[i].vertex_index].co
     uv.data[i].uv=(co.x/tile,co.y/tile) if abs(normal.z)>.6 else ((co.x/tile,co.z/tile) if abs(normal.y)>.6 else (co.y/tile,co.z/tile))
  target=OUT/('corridor_'+key+'.glb'); bpy.ops.object.select_all(action='SELECT')
  bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
  objects=[o for o in bpy.context.scene.objects if o.type=='MESH']; meta={'label':label,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objects),'arms_authoring_xy':arms,'width_m':4,'height_m':3,'wall_thickness_m':.18,'method':'local Mixar/bpy scripted','sources':list({s['path']:s for s in sources}.values())}
  target.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print('BUILT',target,meta['sha256'],flush=True)
if __name__=='__main__': main()
