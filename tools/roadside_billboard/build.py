"""Locally authored blank billboard, Mixar/bpy; -- round-a|round-b."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
OWNER='bus-guardhouse-dock-gantry-continuous'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 import bpy
 claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf-8'))
 if (claim.get('asset_id'),claim.get('owner'))!=('roadside_billboard',OWNER) or claim.get('status') not in ('reserved','delivered_pending_visual_review'):raise ValueError('Invalid or foreign reservation')
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 if len(args)!=1 or args[0] not in ('round-a','round-b'):raise ValueError('Expected round-a or round-b')
 out=ROOT/'output/roadside-billboard'/args[0]/'painel_publicitario.glb';out.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 def mat(name,color,metal,rough):
  m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
 concrete=mat('Concreto analitico',(.43,.44,.41),0,.91);metal=mat('Aco pintado grafite',(.115,.14,.15),.7,.46);panel=mat('Face lisa sem impressao',(.74,.75,.70),.1,.75);bolt=mat('Fixacoes metalicas',(.34,.36,.35),.8,.4)
 def box(name,loc,size,material):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
 for side,x in [('L',-1.9),('R',1.9)]:
  box('Footing_'+side,(x,.35,.225),(.85,.8,.45),concrete);box('Plate_'+side,(x,.35,.49),(.56,.55,.08),metal);box('Post_'+side,(x,.35,2.69),(.22,.22,4.32),metal)
 for n,z in [('top',4.85),('bottom',2.15)]:box('Rail_'+n,(0,.14,z),(6,.2,.16),metal)
 box('Panel',(0,0,3.5),(5.85,.08,2.55),panel)
 for n,x in [('L',-2.5),('Center',0),('R',2.5)]:box('Stiff_'+n,(x,.14,3.5),(.12,.2,2.54),metal)
 for n,x in [('left',-2.96),('right',2.96)]:box('Frame_'+n,(x,.14,3.5),(.08,.2,2.54),metal)
 bolts=[]
 for x in (-1.9,1.9):
  for dx in (-.20,.20):
   for y in (.17,.53):bolts.append(box('bolt',(x+dx,y,.545),(.075,.075,.03),bolt))
 bpy.ops.object.select_all(action='DESELECT')
 for o in bolts:o.select_set(True)
 bpy.context.view_layer.objects.active=bolts[0];bpy.ops.object.join();bpy.context.object.name='Bolts'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True,export_apply=True,export_tangents=False)
 import struct
 raw=out.read_bytes();length=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+length]);objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 meta={'id':'roadside_billboard','owner':OWNER,'label':'Painel publicitário de estrada','sha256':sha(out),'meshes':len(doc['meshes']),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs),'materials':len(doc.get('materials',[])),'sources':[],'recipe_sha256':sha(Path(__file__)),'visual_approval':False,'method':'geometria original local Mixar/bpy; materiais PBR analíticos sem texturas nem normal maps; tangentes não exportadas','scope':'face vazia, estrutura e reforços, dois postes e fundações; sem publicidade, terreno ou gameplay'}
 out.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':main()
