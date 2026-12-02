"""Original roadside pull-off, generated locally in Mixar. Artistic dimensions."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/roadside_return_point/ponto_retorno.glb'
def main():
 import bpy
 claim=json.loads((ROOT/'ferramentas/roadside_return_point/ownership.json').read_text(encoding='utf-8'))
 assert claim['owner']=='hospital-corridors-doors-sequence' and claim['asset_id']=='roadside_return_point'
 MODEL.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={r['asset_id']:r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}; sources=[]
 def mat(name,source=None,col=(.3,.3,.3),rough=.8,metal=0):
  m=bpy.data.materials.new(name); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*col,1); bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
  if source:
   for role,slot,space in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
    r=records[source]['maps'][role]; p=ROOT/r['path']; h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==r['sha256']; sources.append({'path':r['path'],'sha256':h,'role':role,'source':source,'license':records[source]['license']})
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name=space
    if slot:m.node_tree.links.new(t.outputs['Color'],bs.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.35; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
  return m
 gravel=mat('Cascalho', 'gravel'); concrete=mat('Concreto','concrete_floor_worn_001'); metal=mat('Aco fosco',col=(.20,.22,.20),rough=.62,metal=.55)
 def box(name,loc,dim,material,bevel=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
  if bevel:
   mod=o.modifiers.new('edges','BEVEL'); mod.width=min(bevel,min(dim)*.25); mod.segments=2; bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 # Negative Y is the open road-facing side; no road is included.
 # A closed, irregular shoulder: flat supporting interior, tapered perimeter,
 # and a shallow road-facing approach rather than a rectangular raised plinth.
 rows=[(-2.8,-3.10,-.28),(-1.8,-3.42,0),(-.35,-3.55,0),(1.05,-3.33,0),(2.5,-2.85,0),(2.8,-2.55,-.18)]
 verts=[];faces=[];cols=12
 for y,left,height in rows:
  for j in range(cols+1):
   x=left+(1.85-left)*j/cols
   z=height if j else min(height,-.12)
   verts.append((x,y,z))
 count=len(verts);verts += [(x,y,-.35) for x,y,z in verts]
 for i in range(len(rows)-1):
  for j in range(cols):
   k=i*(cols+1)+j
   faces.append((k,k+1,k+cols+2,k+cols+1))
   faces.append((count+k+cols+1,count+k+cols+2,count+k+1,count+k))
 edge=list(range(cols+1))+[i*(cols+1)+cols for i in range(1,len(rows))]+[(len(rows)-1)*(cols+1)+j for j in range(cols-1,-1,-1)]+[i*(cols+1) for i in range(len(rows)-2,0,-1)]
 for a,b in zip(edge,edge[1:]+edge[:1]):faces.append((b,a,count+a,count+b))
 mesh=bpy.data.meshes.new('Irregular gravel shoulder');mesh.from_pydata(verts,[],faces);mesh.update()
 ob=bpy.data.objects.new('Ground main',mesh);bpy.context.collection.objects.link(ob);ob.data.materials.append(gravel)
 box('Ground outer bank',(2.75,0,-.16),(.5,5.0,.32),gravel)
 # The ditch is a genuine open channel; floor lies below ground surface.
 box('Drain floor',(2.175,0,-.28),(.45,5,.08),concrete)
 box('Drain inner wall',(1.9,0,-.14),(.10,5,.28),concrete)
 box('Drain outer wall',(2.45,0,-.14),(.10,5,.28),concrete)
 # Low partial rear wall, supported at terrain level.
 for i,x in enumerate((-1.91,-.72,.47)):
  box('Retaining %02d'%i,(x,2.29,.19),(1.16,.38,.38),concrete,.012)
 # Short side rail, two posts seated on outer bank, not across access.
 for i,y in enumerate((.25,1.85)):
  box('Rail post %02d'%i,(2.70,y,.39),(.13,.13,.78),metal,.012)
 box('Rail beam',(2.70,1.05,.70),(.12,1.78,.18),metal,.02)
 box('Marker',(1.10,1.78,.32),(.34,.34,.64),concrete,.018)
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
 for o in meshes:
  bpy.context.view_layer.objects.active=o; mod=o.modifiers.new('triangulate','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name); uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=(p.x/1.5,p.y/1.5) if axis==2 else ((p.x/1.5,p.z/1.5) if axis==1 else (p.y/1.5,p.z/1.5))
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(MODEL),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 # This export has a uniform W sign reversal, measured from triangle/UV
 # derivatives. The adapter rejects any other or mixed defect before changing it.
 import importlib.util
 spec=importlib.util.spec_from_file_location('road_tangent_correction',ROOT/'ferramentas/roadside_return_point/tangent_correction.py')
 adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
 adapter.correct(MODEL,ROOT/'output/roadside-return-point/tangent-correction.json')
 meta={'id':'roadside_return_point','label':'Ponto de retorno','method':'Geometria original local por script Mixar/bpy','sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'authored_mesh_objects':len(meshes),'authored_triangles':sum(len(o.data.polygons) for o in meshes),'sources':sources,'dimensions_note':'Dimensões artísticas, não projeto civil','aesthetic_approval':'pending'}
 final_audit=adapter.module.RoadAudit(MODEL).run()
 assert not final_audit['errors'] and not final_audit['warnings']
 meta.update(dimensions_y_up_m=final_audit['geometry_evidence']['bounds']['extent'],triangles=sum(p['triangles'] for p in final_audit['primitives']),meshes=len(final_audit['primitives']),embedded_images=len(final_audit['images']),scope='Visual static roadside clearing; no respawn, collision, navigation, LODs or gameplay integration')
 MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print('ROAD_MODEL',json.dumps(meta,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
