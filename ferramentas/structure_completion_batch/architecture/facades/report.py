from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageOps,ImageDraw
R=Path('C:/Projects/jogo godot 2'); O=R/'output/structure-completion-batch/architecture/facades'; sys.path.insert(0,str(R/'ferramentas/fuel_station')); from validate import Audit
raw=json.loads((O/'audit.json').read_text()); renders=json.loads((O/'renders.json').read_text()); files=[]
for x in raw['assets']:
 p=Path(x['path']); a=Audit(p); a.run(); mats=[{'name':m.get('name'),'alphaMode':m.get('alphaMode','OPAQUE'),'baseColorFactor':m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])} for m in a.doc.get('materials',[])]; rr=[r for r in renders if r['model_sha256']==x['sha256']]
 for r in rr:
  path=R/r['path']; assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']; im=Image.open(path); im.load(); assert im.size==(1000,800)
 files.append({'id':p.stem.split('__')[0],'state':'intact','glb':str(p.relative_to(R)),'sha256':x['sha256'],'second_export':x['second_export_path'],'second_sha256':x['second_sha256'],'deterministic':x['deterministic'],'statistics':x['statistics'],'tangent_triangle_vertices_checked':x['tangent_triangle_vertices_checked'],'tangent_mismatches':x['tangent_mismatches'],'degenerate_uv_triangles':x['degenerate_uv_triangles'],'audit_status':x['status'],'materials':mats,'renders':rr})
assert len(files)==4 and all(x['audit_status']=='passed' and x['deterministic'] and x['tangent_mismatches']==0 for x in files)
report={'schema':1,'scope':'architecture/facades only','authoring':'local scripted Mixar/bpy','asset_count':len(files),'assets':files,'source_maps':json.loads((O/'hospital_facade_blank__sources.json').read_text()),'limits':['Dimensions are artistic proposals; fit with other assets unmeasured.','No Godot import, collision, gameplay, aesthetic approval or formal architectural validation.','Renders isolated against plain background; pane visibility through a populated scene not verified.','Tangent W adjusted only on primitives measured with uniformly opposite handedness; position, UV, normals unchanged.','Geometric aperture clearance has not been independently ray-tested.'],'visual_inspection':'Fresh inner-corner whole render inspected: previous black coping and plinth end faces no longer visible. Imported GLB closed-solid and end-clearance evidence is in inner_geometry.json; this is not a global intersection test. Window looks opaque against the plain background, so transparency is not visually established. Aesthetic approval pending.'}
(O/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
fs=sorted(O.glob('*__whole.png'))+sorted(O.glob('*__opening_detail.png')); canvas=Image.new('RGB',(1200,((len(fs)+1)//2)*510),'white'); draw=ImageDraw.Draw(canvas)
for i,f in enumerate(fs):
 im=Image.open(f); im.load(); canvas.paste(ImageOps.contain(im.convert('RGB'),(590,470)),((i%2)*600,(i//2)*510+25)); draw.text(((i%2)*600+5,(i//2)*510+5),f.stem,fill='black')
canvas.save(O/'contact.png'); report['contact_sheet']={'path':str((O/'contact.png').relative_to(R)),'sha256':hashlib.sha256((O/'contact.png').read_bytes()).hexdigest()}; (O/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8'); print('REPORT',len(files),'render',len(renders))
