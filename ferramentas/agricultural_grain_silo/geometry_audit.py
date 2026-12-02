import bpy, bmesh, json, hashlib
from pathlib import Path
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2'); P=R/'assets/environment_3d/agricultural_grain_silo/silo_agricola.glb'; O=R/'output/agricultural-grain-silo/audit/geometry_glb.json'
assert json.loads((R/'ferramentas/agricultural_grain_silo/ownership.json').read_text())['owner']=='walled_gateway_laboratory_sequence'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(P)); bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']; bounds={}
for o in objects:
 pts=[o.matrix_world @ v.co for v in o.data.vertices]; bounds[o.name]=[[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
def obj(prefix):
 a=[o for o in objects if o.name.startswith(prefix)]; assert len(a)==1,(prefix,[x.name for x in a]); return a[0]
def topology(o):
 bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.00001); bm.normal_update(); out={'vertices_welded':len(bm.verts),'edges_not_two_faces':sum(len(e.link_faces)!=2 for e in bm.edges),'non_contiguous_edges':sum(not e.is_contiguous for e in bm.edges),'signed_volume_m3':bm.calc_volume(signed=True)}; bm.free(); return out
b={o.name:topology(o) for o in [obj('Corpo corrugado'),obj('Cobertura conica')]}
allpts=[o.matrix_world @ v.co for o in objects for v in o.data.vertices]; limits=[[min(p[i] for p in allpts) for i in range(3)],[max(p[i] for p in allpts) for i in range(3)]]
# Bounds are conservative evidence, not exact triangle contact.
def overlap(a,c): return [min(a[1][i],c[1][i])-max(a[0][i],c[0][i]) for i in range(3)]
body=bounds[obj('Corpo corrugado').name]; roof=bounds[obj('Cobertura conica').name]; foundation=bounds[obj('Fundacao').name]; platform=bounds[obj('Plataforma').name]
contacts={'body_foundation_aabb_overlap_m':overlap(body,foundation),'body_roof_aabb_overlap_m':overlap(body,roof),'body_platform_aabb_overlap_m':overlap(body,platform),'ladder_bracket_aabb_overlaps_m':{o.name:overlap(body,bounds[o.name]) for o in objects if o.name.startswith('Apoio escada')}}
out={'glb_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'coordinates':'Mixar GLB reimport, world transforms applied, Z up, meters','bounds_min_max':limits,'topology':b,'aabb_contacts_conservative_not_triangle_intersection':contacts,'object_bounds':bounds}
assert json.loads((R/'ferramentas/agricultural_grain_silo/ownership.json').read_text())['owner']=='walled_gateway_laboratory_sequence'
O.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf8'); print(json.dumps({'bounds':limits,'topology':b,'contacts':contacts},indent=2))

# Triangle-level ray checks on the reimported artifact, not AABB contact claims.
from mathutils.bvhtree import BVHTree
import math
def tree(o):
 vertices=[o.matrix_world@v.co for v in o.data.vertices]
 return BVHTree.FromPolygons(vertices,[tuple(p.vertices) for p in o.data.polygons],all_triangles=True)
bodytree=tree(obj('Corpo corrugado')); rooftree=tree(obj('Cobertura conica'))
checks=[]
def check(name,condition,details=None):
 checks.append({'name':name,'passed':bool(condition),'details':details})
 print(('PASS ' if condition else 'FAIL ')+name)
bracket_results=[]
for o in objects:
 if o.name.startswith(('Apoio escada','Ligacao plataforma corpo','Suporte diagonal plataforma')):
  # Their cylinder axis is local Z, including rotated diagonal braces.
  zs=[v.co.z for v in o.data.vertices]
  a=o.matrix_world@Vector((0,0,min(zs))); c=o.matrix_world@Vector((0,0,max(zs)))
  direction=c-a; distance=direction.length
  hit=bodytree.ray_cast(a,direction.normalized(),distance)
  bracket_results.append({'name':o.name,'intersects_body_surface':hit[0] is not None})
check('Every ladder/platform bracket axis crosses actual body triangles',len(bracket_results)==12 and all(x['intersects_body_surface'] for x in bracket_results),bracket_results)
top=body[1][2]; rim=[]
for i in range(192):
 angle=2*math.pi*i/192; x=2.675*math.cos(angle); y=2.675*math.sin(angle)
 hit=rooftree.ray_cast(Vector((x,y,9)),Vector((0,0,-1)),4)
 rim.append(hit[0] is not None and hit[0].z>=top-1e-5 and roof[0][2]<top)
check('Roof overlaps shell top at 192 circumferential samples',all(rim),{'samples':len(rim),'passed':sum(rim)})
zlevels={}
for v in obj('Corpo corrugado').data.vertices:
 p=obj('Corpo corrugado').matrix_world@v.co
 zlevels.setdefault(round(p.z,5),[]).append(math.hypot(p.x,p.y))
radii=[sum(values)/len(values) for z,values in sorted(zlevels.items())]
check('Corrugation is real radial geometry',len(radii)>=121 and max(radii)-min(radii)>.10,{'levels':len(radii),'radial_range':max(radii)-min(radii)})
check('Main shell and cone closed/outward after positional weld',all(x['edges_not_two_faces']==0 and x['non_contiguous_edges']==0 and x['signed_volume_m3']>0 for x in b.values()))
check('Base and body meet vertically',abs(body[0][2]-foundation[1][2])<1e-5)
check('Upper inspection hatch below eave and above platform',bounds[obj('Acesso superior fechado').name][1][2]<top and bounds[obj('Acesso superior fechado').name][0][2]>platform[1][2])
check('Roof has twelve panel seams and shell has 96 joint bolts',sum(o.name.startswith('Junta radial cobertura') for o in objects)==12 and sum(o.name.startswith('Parafuso junta') for o in objects)==96)
out['triangle_contact_checks']=checks
out['status']='PASS' if all(c['passed'] for c in checks) else 'FAIL'
out['limitations']=['Finite roof samples are not exhaustive contact proof; no self-intersection or structural certification.','Bracket-axis crossings verify attachment penetration, not load-bearing engineering.']
O.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf8')
if out['status']!='PASS':raise SystemExit(1)
