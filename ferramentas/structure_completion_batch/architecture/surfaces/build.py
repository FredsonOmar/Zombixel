from pathlib import Path
import bpy, json, hashlib, math
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2'); A=R/'assets/environment_3d/structure_completion_batch/architecture/surfaces'; A.mkdir(parents=True,exist_ok=True)
owner=json.loads((R/'ferramentas/structure_completion_batch/ownership.json').read_text()); assert owner['owner']=='hospital-entrance-nursing-treatment-sequence'
manifest=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text()); ids={'hospital_floor_panel':['clean','dirty','cracked'],'hospital_ceiling_panel':['intact','panel_removed'],'hospital_roof_edge':['intact']}; assert all(next(x for x in manifest['items'] if x['id']==k)['states']==v for k,v in ids.items())
prov=json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text()); rec={a['asset_id']:a for a in prov['assets']}; sources={}
def mat(name,col,rough=.8,source=None):
 m=bpy.data.materials.new(name); m.diffuse_color=(*col,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*col,1); bs.inputs['Roughness'].default_value=rough
 if source:
  for role in ('diffuse','normal_opengl','roughness'):
   r=rec[source]['maps'][role]; p=R/r['path']; h=hashlib.sha256(p.read_bytes()).hexdigest(); assert h==r['sha256']; sources[r['path']]=h
   t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(str(p),check_existing=True); t.image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
   if role=='normal_opengl':
    n=m.node_tree.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=.25; m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']); m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
   else: m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color' if role=='diffuse' else 'Roughness'])
 return m
def box(name,loc,sz,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=sz; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
 # Independent per-face planar UVs in metres, stable tangent frame.
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for p in o.data.polygons:
  axis=max(range(3),key=lambda i:abs(p.normal[i])); axes=[i for i in range(3) if i!=axis]
  for li in p.loop_indices:
   v=o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=(v[axes[0]],v[axes[1]])
 return o
def stain(name,x,y,rx,ry,phase,m):
 # Irregular planar discoloration: no thickness, no raised side faces.
 count=24; verts=[(x,y,.04125)]
 for radius in (.35,.7,1.0):
  for j in range(count):
   angle=2*math.pi*j/count; r=radius*(1+.24*math.sin(3*angle+phase)+.13*math.sin(7*angle-phase))
   verts.append((x+rx*r*math.cos(angle),y+ry*r*math.sin(angle),.04125))
 faces=[(0,j+1,(j+1)%count+1) for j in range(count)]
 for ring in range(2):
  for j in range(count):
   a=1+ring*count+j; b=1+ring*count+(j+1)%count; c=b+count; d=a+count; faces.extend([(a,d,c),(a,c,b)])
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); uv=mesh.uv_layers.new(name='UVMap')
 colors=mesh.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
 for loop in mesh.loops:
  vi=loop.vertex_index; alpha=.34 if vi==0 else ([.26,.09,0][(vi-1)//count]); colors.data[loop.index].color=(1,1,1,alpha)
 for p in mesh.polygons:
  for li in p.loop_indices:
   v=mesh.vertices[mesh.loops[li].vertex_index].co; uv.data[li].uv=(v.x,v.y)
 obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); obj.data.materials.append(m)
def crack(a,b,w,m):
 dx=b[0]-a[0]; dy=b[1]-a[1]; o=box('Superficial crack',((a[0]+b[0])/2,(a[1]+b[1])/2,.0421),(math.hypot(dx,dy),w,.001),m); o.rotation_euler.z=math.atan2(dy,dx)
for ident,states in ids.items():
 for state in states:
  bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
  concrete=mat('Concrete PBR',(1,1,1),source='concrete_floor_worn_001'); plaster=mat('Plaster PBR',(1,1,1),source='white_plaster_02'); dark=mat('Joints and superficial wear',(.075,.075,.067)); rail=mat('Painted grid',(.48,.51,.49),.65); dirt=mat('Accumulated dirt',(.018,.015,.011))
  if state=='dirty':
   bs=dirt.node_tree.nodes.get('Principled BSDF'); vc=dirt.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Color'; dirt.node_tree.links.new(vc.outputs['Alpha'],bs.inputs['Alpha']); dirt.surface_render_method='DITHERED'
  if ident=='hospital_floor_panel':
   box('Continuous solid floor substrate',(0,0,0),(1.2,1.2,.08),concrete)
   for x in (-.3,0,.3): box('Floor joint X',(x,0,.0404),(.006,1.19,.0008),dark)
   for y in (-.3,0,.3): box('Floor joint Y',(0,y,.0408),(1.19,.006,.0008),dark)
   if state=='dirty':
    # Discolor the actual surface with a soft authored texture, no decal geometry.
    image=A/'hospital_floor_dirty_albedo.png'; record=json.loads((A/'hospital_floor_dirty_albedo.provenance.json').read_text())
    assert hashlib.sha256(image.read_bytes()).hexdigest()==record['sha256']
    nodes=concrete.node_tree.nodes; links=concrete.node_tree.links; bs=nodes.get('Principled BSDF')
    for edge in list(bs.inputs['Base Color'].links): links.remove(edge)
    tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(image),check_existing=True);links.new(tex.outputs['Color'],bs.inputs['Base Color'])
   if state=='cracked':
    pts=[(-.5,-.27),(-.31,-.19),(-.20,-.22),(-.06,-.08),(.05,-.11),(.19,.04),(.32,.08),(.48,.25)]
    for a,b in zip(pts,pts[1:]): crack(a,b,.006,dark)
    crack((-.06,-.08),(.01,.12),.003,dark); crack((.19,.04),(.25,-.13),.003,dark)
  elif ident=='hospital_ceiling_panel':
   for x in (-.59,0,.59): box('Grid longitudinal',(x,0,0),(.02,1.2,.045),rail)
   for y in (-.59,0,.59):
    for x in (-.295,.295): box('Grid transverse',(x,y,0),(.57,.02,.045),rail)
   for ix,x in enumerate((-.295,.295)):
    for iy,y in enumerate((-.295,.295)):
     if state=='panel_removed' and ix==1 and iy==1: continue
     box('Acoustic ceiling tile',(x,y,.007),(.565,.565,.025),plaster)
  else:
   box('Roof deck',(0,0,0),(1.2,.65,.12),concrete)
   box('Parapet wall',(0,.255,.24),(1.2,.14,.36),plaster)
   box('Flashing cap',(0,.255,.435),(1.2,.18,.03),rail)
  if ident!='hospital_floor_panel' or state!='dirty':
   continue  # Preserve the other established GLBs during this targeted rebuild.
  path=A/(ident+'__'+state+'.glb'); bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_tangents=True,export_yup=True)
  # Exporter UV conversion reverses handedness on this exact geometry; audit.py
  # checks every exported triangle corner against POSITION and TEXCOORD_0.
  import struct
  raw=bytearray(path.read_bytes()); jl=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jl]); binary=20+jl+8
  done=set()
  for mesh in doc['meshes']:
   for prim in mesh['primitives']:
    idx=prim['attributes']['TANGENT']
    if idx in done: continue
    done.add(idx); acc=doc['accessors'][idx]; view=doc['bufferViews'][acc['bufferView']]; assert acc['componentType']==5126 and acc['type']=='VEC4'; start=binary+view.get('byteOffset',0)+acc.get('byteOffset',0); stride=view.get('byteStride',16)
    for i in range(acc['count']):
     off=start+i*stride+12; val=struct.unpack_from('<f',raw,off)[0]; assert abs(val)==1; struct.pack_into('<f',raw,off,-val)
  path.write_bytes(raw)
  print('EXPORTED',path,flush=True)
(A/'sources.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
