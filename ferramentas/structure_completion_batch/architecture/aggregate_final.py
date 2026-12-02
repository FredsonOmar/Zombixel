from pathlib import Path
import json,hashlib
from PIL import Image,ImageOps,ImageDraw
R=Path('C:/Projects/jogo godot 2'); O=R/'output/structure-completion-batch/architecture'; A=R/'assets/environment_3d/structure_completion_batch/architecture'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text()); expected={(i['id'],s) for i in manifest['items'] if i['group']=='architecture' for s in i['states']}
first={line.split()[-1].lstrip('*').split('/')[-1]:line.split()[0] for line in (O/'surfaces/export1.sha256').read_text().splitlines() if line.strip()}; finalfirst=(O/'surfaces/final-build1.sha256').read_text().split()[0]
checks=json.loads((O/'opening-checks.json').read_text()); assert len(checks)==4 and all(c['passed'] for c in checks)
artifacts=[]
for group in ('facades','partitions','surfaces'):
 report=json.loads((O/group/'report.json').read_text())
 for a in report['assets']:
  if group=='surfaces':
   p=Path(a['path']); ident,state=p.stem.split('__'); stats=a['statistics']; validation={'audit_status':a['status'],'errors':a['errors'],'tangent_basis':a['tangent_basis']}; renders=[x for x in report['renders'] if x['model_sha256']==a['sha256']]; assert (finalfirst if state=='dirty' else first[p.name])==sha(p); evidence='final-build1.sha256 + final-build2.log' if state=='dirty' else 'export1.sha256 + export2.log (current second export)'
  else:
   p=R/a['glb']; ident=a['id']; state=a['state']; stats=a['statistics']; validation={'audit_status':a['audit_status'],'tangent_triangle_vertices_checked':a['tangent_triangle_vertices_checked'],'tangent_mismatches':a['tangent_mismatches'],'degenerate_uv_triangles':a['degenerate_uv_triangles']}; renders=a['renders']; second=O/group/(ident+'__second.glb'); assert sha(second)==sha(p); evidence=str(second)
  assert sha(p)==a['sha256'] and validation['audit_status']=='passed'; validation['two_build_sha256_match']=True; validation['two_build_evidence']=evidence
  rr=[]
  for r in renders:
   q=R/r['path']; assert sha(q)==r['sha256'] and r['model_sha256']==a['sha256']; Image.open(q).load(); rr.append({'path':str(q),'sha256':sha(q),'model_sha256':sha(p),'view':r['view']})
  assert any(x['view']=='whole' for x in rr)
  artifacts.append({'id':ident,'state':state,'glb':str(p),'sha256':sha(p),'stats':stats,'renders':rr,'validation':validation})
assert len(artifacts)==len(expected)==14 and {(a['id'],a['state']) for a in artifacts}==expected
artifacts.sort(key=lambda a:(a['id'],a['state'])); canvas=Image.new('RGB',(1600,1400),'white'); draw=ImageDraw.Draw(canvas)
for i,a in enumerate(artifacts):
 im=Image.open(next(r['path'] for r in a['renders'] if r['view']=='whole')); im=ImageOps.contain(im.convert('RGB'),(390,310)); x=i%4*400;y=i//4*350;canvas.paste(im,(x+(400-im.width)//2,y+27));draw.text((x+4,y+5),a['id'].replace('hospital_','')+' / '+a['state'],fill='black')
board=O/'board.png';canvas.save(board)
result={'status':'technically_verified','design_count':len({x[0] for x in expected}),'artifact_count':len(artifacts),'artifacts':artifacts,'board':{'path':str(board),'sha256':sha(board)},'validation':{'opening_checks':str(O/'opening-checks.json'),'limitations':['Vãos: raios centrais amostrados e controle sólido, não varredura exaustiva; vidros permanecem nos vãos.','Canto interno: malhas fechadas, volume e folgas locais; não é teste global de interseção.','Sujeira plana ainda exibe marcas de distribuição repetitiva e bordas visíveis; não há aprovação estética.','Transparência de vidro contra cenário povoado não verificada.','Dimensões artísticas; encaixe real, desempenho, colisões e LODs não medidos.','Sem importação no Godot, integração runtime ou aprovação humana.']}}
(O/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('VERIFIED',len(artifacts),sum(len(a['renders']) for a in artifacts),'board',sha(board))