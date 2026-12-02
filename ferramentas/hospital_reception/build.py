"""Hospital reception: original local Mixar/bpy construction; import has no effects."""
from pathlib import Path
import hashlib, json, math

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/environment_3d/hospital_reception/hospital_reception.glb'

def main():
 import bpy
 from mathutils import Vector
 OUT.parent.mkdir(parents=True, exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 records={a['asset_id']:a for a in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))['assets']}
 sources=[]
 def material(name,color,rough=.7,metal=0,source=None,alpha=1):
  m=bpy.data.materials.new(name); m.diffuse_color=(*color,alpha); m.use_nodes=True
  n=m.node_tree.nodes; links=m.node_tree.links; b=n.get('Principled BSDF')
  b.inputs['Base Color'].default_value=(*color,alpha); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha
  if alpha<1: m.surface_render_method='DITHERED'
  if source:
   for role,slot,space in [('diffuse','Base Color','sRGB'),('normal_opengl',None,'Non-Color'),('roughness','Roughness','Non-Color')]:
    rec=records[source]['maps'][role]; path=ROOT/rec['path']; digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=rec['sha256']: raise ValueError('PBR hash mismatch: '+str(path))
    sources.append({'path':rec['path'],'sha256':digest,'license':'CC0-1.0 Poly Haven','role':role})
    tex=n.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(path),check_existing=True); tex.image.colorspace_settings.name=space
    if slot: links.new(tex.outputs['Color'],b.inputs[slot])
    else:
     normal=n.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value=.35; links.new(tex.outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],b.inputs['Normal'])
  return m
 floor=material('Piso mineral',(1,1,1),source='concrete_floor_worn_001'); wall=material('Reboco',(1,1,1),source='white_plaster_02'); wood=material('Tampo madeira',(1,1,1),source='wood_planks')
 ivory=material('Paineis esmalte',(.55,.59,.57)); trim=material('Metal cinza',(.22,.27,.27),.42,.65); black=material('Polimero preto',(.022,.027,.029),.75); screen=material('Tela desligada',(.012,.016,.018),.42); upholstery=material('Estofado',(.12,.18,.19),.9); glass=material('Vidro translúcido',(.36,.55,.57),.18,0,alpha=.24)
 def box(name,loc,size,mat,bevel=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(mat)
  if bevel:
   mod=o.modifiers.new('Cantos','BEVEL'); mod.width=min(bevel,min(size)*.4); mod.segments=3; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 def cyl(name,loc,r,depth,mat,rotation=None):
  bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=depth,location=loc,rotation=rotation or (0,0,0)); o=bpy.context.object; o.name=name; o.data.materials.append(mat); return o
 def beam(name,a,b,r,mat):
  v=Vector(b)-Vector(a); o=cyl(name,(Vector(a)+Vector(b))/2,r,v.length,mat); o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); return o
 # room: front open, side walls cut short for oblique inspection
 box('Piso 8x6',(0,0,-.1),(8,6,.2),floor)
 box('Parede traseira',(0,2.91,1.5),(8,.18,3),wall)
 for x in (-3.91,3.91):
  box('Parede lateral corte',(x,1.25,1.5),(.18,3.14,3),wall)
  box('Rodape lateral',(x+(.095 if x<0 else -.095),1.25,.09),(.02,3.12,.18),trim)
 box('Rodape traseiro',(0,2.81,.09),(7.8,.02,.18),trim)
 for x in (-3.79,3.79): box('Protecao parede lateral',(x,1.25,.95),(.06,3.10,.14),ivory,.01)
 box('Protecao parede traseira',(0,2.79,.95),(7.58,.06,.14),ivory,.01)
 # L counter, non-overlapping butt-jointed surfaces. Visitor side is -Y.
 box('Balcao frente',(-.35,-.35,.51),(3.3,.16,1.02),ivory,.025)
 box('Balcao retorno',(1.22,.50,.51),(.16,1.54,1.02),ivory,.025)
 box('Tampo principal',(-.35,0,1.055),(3.3,1.10,.07),wood,.012)
 box('Tampo retorno',(1.22,.95,1.055),(.70,.80,.07),wood,.012)
 for x in (-1.45,-.35,.75): box('Painel frontal',(x,-.438,.52),(1.03,.014,.80),trim,.003)
 # separate low accessible desk, open below and approached from front
 box('Atendimento baixo tampo',(-2.50,-.19,.765),(1.0,.72,.07),wood,.012)
 for x in (-2.94,-2.06): box('Atendimento baixo lateral',(x,-.19,.36),(.08,.64,.72),ivory,.01)
 # framed transparent screen on countertop, intentionally transparent rather than an opaque block
 box('Divisoria vidro',(-.35,-.30,1.47),(2.45,.018,.73),glass)
 for x in (-1.59,-.35,.89): box('Divisoria montante',(x,-.30,1.47),(.035,.045,.77),trim,.005)
 for z in (1.085,1.855): box('Divisoria travessa',(-.35,-.30,z),(2.52,.045,.035),trim,.005)
 # chair behind worktop, oriented towards front
 cx,cy=-.35,1.18
 box('Cadeira assento',(cx,cy,.51),(.58,.55,.13),upholstery,.06)
 box('Cadeira encosto',(cx,cy+.25,.88),(.56,.12,.68),upholstery,.05)
 cyl('Cadeira coluna',(cx,cy,.30),.045,.38,trim)
 for i in range(5):
  a=2*math.pi*i/5; ex=cx+.34*math.cos(a); ey=cy+.34*math.sin(a)
  beam('Cadeira raio',(cx,cy,.16),(ex,ey,.11),.025,trim); cyl('Rodizio',(ex,ey,.065),.065,.045,black,(math.pi/2,0,a))
 for dx in (-.34,.34):
  beam('Suporte braco',(cx+dx,cy,.50),(cx+dx,cy,.72),.024,trim); box('Apoio braco',(cx+dx,cy-.04,.73),(.09,.35,.055),black,.02)
 # computer sitting behind front partition: no emitted light
 box('Monitor moldura',(-.38,.10,1.34),(.53,.075,.33),black,.018)
 box('Monitor tela apagada',(-.38,.141,1.34),(.48,.008,.27),screen,.003)
 box('Monitor haste',(-.38,.10,1.14),(.055,.055,.13),trim,.008)
 box('Monitor base',(-.38,.10,1.092),(.26,.18,.018),black,.005)
 box('Teclado',(-.38,.40,1.098),(.43,.16,.025),black,.005)
 for row in range(3):
  for col in range(12): box('Tecla',(-.575+col*.035,.35+row*.044,1.114),(.026,.027,.006),ivory,.001)
 box('CPU torre',(.66,1.15,.30),(.22,.44,.60),black,.015)
 # empty document tray, geometrically open at top
 box('Porta documentos base',(-1.28,.10,1.095),(.36,.29,.025),trim,.004)
 for x in (-1.45,-1.11): box('Porta documentos lateral',(x,.10,1.14),(.02,.29,.10),trim,.003)
 box('Porta documentos fundo',(-1.28,.235,1.14),(.32,.02,.10),trim,.003)
 # triangles first, world-axis UV projection avoids thin panel smart-project slivers
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 for o in objs:
  bpy.context.view_layer.objects.active=o; tri=o.modifiers.new('Export triangles','TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=tri.name)
  uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap'); tile=3 if o.active_material==floor else 1.5 if o.active_material==wood else 1
  for poly in o.data.polygons:
   n=(o.matrix_world.to_3x3()@poly.normal).normalized(); axis=max(range(3),key=lambda i:abs(n[i]))
   for li in poly.loop_indices:
    p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
    uv.data[li].uv=((p.x/tile,p.y/tile) if axis==2 else ((p.x/tile,p.z/tile) if axis==1 else (p.y/tile,p.z/tile)))
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]; dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 meta={'label':'Recepção hospitalar','sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'dimensions':{'x_m':dims[0],'y_m':dims[1],'z_m':dims[2],'coordinate_system':'Mixar Z-up; export glTF Y-up; artistic'},'sources':list({s['path']:s for s in sources}.values()),'method':'geometria original por script local Mixar/bpy; UV em escala mundo','scope':'recepcao estatica; sem sala de espera, colisao ou integracao; acessibilidade nao certificada'}
 OUT.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8'); print('META',json.dumps(meta,ensure_ascii=False))

if __name__ == '__main__':
 main()
