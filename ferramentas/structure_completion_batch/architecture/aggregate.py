from pathlib import Path
import json,hashlib,sys
from PIL import Image,ImageOps,ImageDraw
R=Path('C:/Projects/jogo godot 2'); O=R/'output/structure-completion-batch/architecture'
manifest=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text())
expected={(x['id'],s) for x in manifest['items'] if x['group']=='architecture' for s in x['states']}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
artifacts=[]
for group in ('facades','partitions','surfaces'):
 report=json.loads((O/group/'report.json').read_text())
 for a in report['assets']:
  if group=='surfaces':
   path=Path(a['path']); ident,state=path.stem.split('__'); stats=a['statistics']; validation={'status':a['status'],'errors':a['errors'],'tangent_basis':a['tangent_basis']}; renders=[r for r in report['renders'] if r['model_sha256']==a['sha256']]
  else:
   path=R/a['glb']; ident=a['id']; state=a['state']; stats=a['statistics']; validation={'status':a['audit_status'],'tangent_triangle_vertices_checked':a['tangent_triangle_vertices_checked'],'tangent_mismatches':a['tangent_mismatches'],'degenerate_uv_triangles':a['degenerate_uv_triangles'],'deterministic':a['deterministic']}; renders=a['renders']
  assert path.exists() and sha(path)==a['sha256'] and validation['status']=='passed'
  rr=[]
  for render in renders:
   p=R/render['path']; assert p.is_file() and sha(p)==render['sha256'] and render['model_sha256']==a['sha256']; im=Image.open(p); im.load(); rr.append({'path':str(p),'sha256':render['sha256'],'view':render['view']})
  assert rr and any(x['view']=='whole' for x in rr)
  artifacts.append({'id':ident,'state':state,'glb':str(path),'sha256':a['sha256'],'meshes':stats['meshes'],'triangles':stats['triangles'],'renders':rr,'validation':validation})
assert len(artifacts)==len(expected) and {(x['id'],x['state']) for x in artifacts}==expected
artifacts.sort(key=lambda a:(a['id'],a['state']))
canvas=Image.new('RGB',(1600,((len(artifacts)+3)//4)*350),'white'); draw=ImageDraw.Draw(canvas)
for i,a in enumerate(artifacts):
 p=next(x['path'] for x in a['renders'] if x['view']=='whole'); im=Image.open(p); im.load(); im=ImageOps.contain(im.convert('RGB'),(390,310)); x=(i%4)*400; y=(i//4)*350; canvas.paste(im,(x+(400-im.width)//2,y+27)); draw.text((x+4,y+5),a['id'].replace('hospital_','')+' / '+a['state'],fill='black')
board=O/'board.png'; canvas.save(board)
result={'status':'produced_with_visual_issues','design_count':len({x[0] for x in expected}),'artifact_count':len(artifacts),'artifacts':artifacts,'board':{'path':str(board),'sha256':sha(board)},'limits':['Dirty floor marks resemble raised debris rather than convincing dirt.','Inner corner fascia shows black end faces.','Glazing transparency not visually confirmed on a populated background.','Apertures not independently ray-tested.','Dimensions artistic; actual hospital fit unmeasured.','No Godot import, runtime integration, aesthetic approval, collisions or LODs.']}
(O/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8'); print('designs',result['design_count'],'artifacts',len(artifacts),'renders',sum(len(a['renders']) for a in artifacts),'board',board,'sha256',sha(board))
