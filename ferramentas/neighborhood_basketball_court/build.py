"""Original static court. Run in Mixar background with --python build.py -- <output.glb>.
Importing this module does not modify the scene or filesystem.
"""
from pathlib import Path
import hashlib, json, math, struct, sys, zlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/neighborhood-basketball-court'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def png(path):
    # Original procedural painted asphalt, with markings baked in albedo, no coplanar strips.
    w,h=1400,800; rows=[]
    for j in range(h):
        y=(j/(h-1)-.5)*16
        row=bytearray([0])
        for i in range(w):
            x=(i/(w-1)-.5)*28
            q=(i*374761393+j*668265263)&0xffffffff; q=((q^(q>>13))*1274126177)&0xffffffff
            grain=((q^(q>>16))%13)-6
            painted=(abs(abs(x)-12.8)<.035 and abs(y)<7.05 or abs(abs(y)-7)<.035 and abs(x)<12.85 or abs(x)<.035 and abs(y)<7 or abs(math.hypot(x,y)-1.8)<.035 or (abs(abs(x)-9.25)<.035 and abs(y)<2.45) or (abs(abs(y)-2.45)<.035 and 9.25<abs(x)<12.8) or (abs(math.hypot(abs(x)-11.2,y)-5.7)<.035 and abs(x)<11.2))
            col=(179,181,164) if painted else (83,91,86)
            row.extend(max(0,min(255,c+grain)) for c in col)
        rows.append(row)
    def chunk(tag,data): return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows),9))+chunk(b'IEND',b'')
    path.write_bytes(data)

def main():
 import bpy
 from mathutils import Vector
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 if len(args)!=1: raise ValueError('one explicit staging GLB path required')
 dest=Path(args[0]).resolve(); out=OUT.resolve()
 if out not in dest.parents or dest.suffix.lower()!='.glb': raise ValueError('output must be a staging GLB')
 claim=json.loads((ROOT/'ferramentas/neighborhood_basketball_court/ownership.json').read_text(encoding='utf-8'))
 assert claim['owner']=='hospital-corridors-doors-roadside-sequence' and claim['asset_id']=='neighborhood_basketball_court' and claim['status'] in ('reserved','delivered')
 OUT.mkdir(parents=True,exist_ok=True); dest.parent.mkdir(parents=True,exist_ok=True)
 tex=OUT/'court_albedo.png'; png(tex)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={r['asset_id']:r for r in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']}; sources=[]
 def mat(name,col,rough=.8,metal=0,source=None,base=None):
  m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
  if base:
   t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(base),check_existing=True);m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color'])
  if source:
   for role,slot in [('normal_opengl',None),('roughness','Roughness')]:
    r=records[source]['maps'][role];p=ROOT/r['path'];assert sha(p)==r['sha256'];sources.append({'source':source,'role':role,'path':r['path'],'sha256':r['sha256'],'license':records[source]['license']})
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(p),check_existing=True);t.image.colorspace_settings.name='Non-Color'
    if slot:m.node_tree.links.new(t.outputs['Color'],bs.inputs[slot])
    else:
     n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.25;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],bs.inputs['Normal'])
  return m
 floor=mat('Painted worn mineral court',(.3,.3,.3),base=tex,source='concrete_floor_worn_001'); concrete=mat('Support concrete',(.31,.32,.30),source='concrete_floor_worn_001');metal=mat('Weathered painted steel',(.16,.19,.17),.7,.45);rim=mat('Oxide red rim',(.42,.12,.065),.5,.35);board=mat('Opaque pale board',(.67,.68,.61),.78)
 def box(name,loc,dim,material):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
 def bar(name,a,b,r,material,vertices=8):
  a,b=Vector(a),Vector(b);d=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d.length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(material);return o
 box('Court slab',(0,0,-.12),(28,16,.24),floor)
 for s in (-1,1):
  x=s*13.45
  box('Hoop foundation '+str(s),(x,0,.15),(.85,1.0,.30),concrete)
  bar('Hoop upright '+str(s),(x,0,.30),(x,0,3.65),.105,metal,12)
  bar('Hoop cantilever '+str(s),(x,0,3.60),(s*11.85,0,3.60),.085,metal,12)
  bar('Hoop diagonal '+str(s),(x,0,2.45),(s*11.85,0,3.60),.055,metal,8)
  box('Backboard '+str(s),(s*11.8,0,3.35),(.10,1.8,1.05),board)
  # Red metal tube ring is genuine open torus; no net.
  bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=8,location=(s*11.48,0,3.05),major_radius=.23,minor_radius=.018)
  o=bpy.context.object;o.name='Open rim '+str(s);o.data.materials.append(rim)
  bar('Rim bracket '+str(s),(s*11.75,0,3.05),(s*11.68,0,3.05),.04,rim)
  # Backstop fence at both ends, open along both long sides.
  for k in range(7):
   yy=-6.6+k*2.2
   bar('Fence post %s %d'%(s,k),(s*13.75,yy,0),(s*13.75,yy,3),.045,metal)
  for zz in (.2,1.6,3):bar('Fence rail %s %.1f'%(s,zz),(s*13.75,-6.6,zz),(s*13.75,6.6,zz),.025,metal)
  for k in range(53):
   yy=-6.6+k*.254
   bar('Fence vertical %s %d'%(s,k),(s*13.75,yy,.2),(s*13.75,yy,3),.008,metal,6)
  for k in range(1,12):
   zz=.2+k*(2.8/12)
   bar('Fence horizontal %s %d'%(s,k),(s*13.75,-6.6,zz),(s*13.75,6.6,zz),.008,metal,6)
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];bpy.context.view_layer.update()
 for o in meshes:
  bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
    if o.name=='Court slab' and axis==2: uv.data[li].uv=(p.x/28+.5,p.y/16+.5)
    else: uv.data[li].uv=(p.x/1.5,p.y/1.5) if axis==2 else ((p.x/1.5,p.z/1.5) if axis==1 else (p.y/1.5,p.z/1.5))
 bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 (dest.parent/'source-record.json').write_text(json.dumps({'sources':sources,'authored_albedo_sha256':sha(tex),'raw_sha256':sha(dest),'builder_sha256':sha(__file__),'objects':len(meshes),'triangles':sum(len(o.data.polygons) for o in meshes),'net':'omitted'},indent=2),encoding='utf-8')
 print('COURT_EXPORT',dest,sha(dest),flush=True)
if __name__=='__main__':main()
