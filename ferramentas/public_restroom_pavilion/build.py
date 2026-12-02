"""Original public restroom exterior. Local Mixar staging only."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2]
def claim_data(d):
 if (d.get('asset_id'),d.get('owner'),d.get('token'))!=('public_restroom_pavilion','water-tower-footbridge-continuous-structures','5675760cdf17440abd321aaa16b4f591') or d.get('status') not in ('reserved','published_for_visual_review_not_engine_integrated'):raise RuntimeError('ownership mismatch')
def claim():
 claim_data(json.loads((R/'ferramentas/public_restroom_pavilion/ownership.json').read_text()))
def main():
 import bpy,bmesh
 from mathutils import Vector
 claim()
 out=R/'output/public-restroom-pavilion';out.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 records={a['asset_id']:a for a in json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']};sources=[]
 def mat(name,color,metal=0,source=None):
  m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.76
  if source:
   for role,slot in [('diffuse','Base Color'),('normal_opengl',None),('roughness','Roughness')]:
    r=records[source]['maps'][role];path=R/r['path'];h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h!=r['sha256']:raise ValueError('PBR source mismatch')
    sources.append({'path':r['path'],'sha256':h,'role':role,'provider':'Poly Haven','license':'CC0-1.0'})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
    if role!='diffuse':t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],p.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.22;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
  return m
 wall=mat('mineral plaster',(.7,.7,.68),source='white_plaster_02');base=mat('concrete foundation',(.4,.4,.38),source='concrete_floor_worn_001');metal=mat('painted dark metal',(.095,.115,.12),.5);door=mat('door charcoal',(.16,.19,.19),.15);dark=mat('vent backing',(.025,.032,.03));edge=mat('flashing',(.24,.27,.25),.6)
 def box(name,loc,size,ma):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
 def prism(name,x0,x1,y0,y1,z0,zfront,zback,ma):
  v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,zfront),(x1,y0,zfront),(x1,y1,zback),(x0,y1,zback)]
  f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update();o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(ma);return o
 box('ground foundation',(0,0,.1),(5.12,3.50,.2),base)
 # Shell front segmented at two openings. No wall corners overlap: side walls stop at front/back inner faces.
 for name,x,w in [('front left',-2.14,.72),('front center',0,1.40),('front right',2.14,.72)]:box(name,(x,-1.39,1.48),(w,.22,2.56),wall)
 for x in [-1.24,1.24]:
  box('lintel lower %.2f'%x,(x,-1.39,2.305),(1.08,.22,.120),wall)
  box('lintel upper %.2f'%x,(x,-1.39,2.6775),(1.08,.22,.165),wall)
  for s in [-1,1]:box('vent masonry side %.2f %d'%(x,s),(x+s*.445,-1.39,2.48),(.19,.22,.23),wall)
  box('closed recessed door %.2f'%x,(x,-1.245,1.20),(.98,.07,2.0),door)
  box('door header %.2f'%x,(x,-1.292,2.2225),(1.06,.035,.045),metal)
  for s in [-1,1]:box('door jamb %.2f %d'%(x,s),(x+s*.51,-1.292,1.2),(.04,.035,2),metal)
  box('handle %.2f'%x,(x+.33,-1.3125,1.14),(.045,.065,.18),edge)
  # Visible slotted ventilation cassette: rails separated with recessed dark backing.
  box('vent backing %.2f'%x,(x,-1.32,2.48),(.70,.025,.23),dark)
  for z in [2.365,2.425,2.485,2.545,2.595]:box('vent louver %.2f %.3f'%(x,z),(x,-1.55,z),(.695,.065,.026),metal)
  for s in [-1,1]:box('vent frame %.2f %d'%(x,s),(x+s*.36,-1.55,2.48),(.025,.065,.26),metal)
 box('back wall',(0,1.39,1.48),(5,.22,2.56),wall)
 for x in [-2.39,2.39]:box('side wall %.2f'%x,(x,0,1.48),(.22,2.56,2.56),wall)
 # Underside: front 3.05, rear 2.78; wall infills follow the same plane.
 prism('front tapered infill',-2.5,2.5,-1.5,-1.28,2.76,3.05,3.0302,wall)
 prism('back tapered infill',-2.5,2.5,1.28,1.5,2.76,2.7998,2.78,wall)
 for x in [-2.39,2.39]:prism('side tapered infill %.2f'%x,x-.11,x+.11,-1.28,1.28,2.76,3.0302,2.7998,wall)
 # Closed roof sloping toward the back; thickness .16.
 prism('solid roof',-2.68,2.68,-1.68,1.68,2.72,3.2262,2.9238,metal) # replaced below with genuinely parallel bottom
 o=bpy.data.objects['solid roof'];o.data.vertices[0].co.z=3.0662;o.data.vertices[1].co.z=3.0662;o.data.vertices[2].co.z=2.7638;o.data.vertices[3].co.z=2.7638;o.data.update()
 box('gutter floor',(0,1.69,2.73),(5.38,.18,.02),edge)
 box('gutter lip outer',(0,1.77,2.80),(5.38,.02,.12),edge)
 box('gutter lip inner',(0,1.61,2.80),(5.38,.02,.12),edge)
 box('downpipe',(2.43,1.69,1.49),(.10,.10,2.58),metal)
 # Triangulate before UV generation.
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in objs:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    v=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x,v.y) if axis==2 else ((v.x,v.z) if axis==1 else (v.y,v.z)))
 claim();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(out/'raw.glb'),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (out/'source-provenance.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
