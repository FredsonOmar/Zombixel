from pathlib import Path
import json,hashlib,struct
from PIL import Image,ImageOps,ImageDraw
root=Path(__file__).resolve().parents[3]
out=root/'output/structure-completion-batch/shelter'; manifest=json.loads((root/'ferramentas/structure_completion_batch/manifest.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
arts=[]; tiles=[]
for spec in (x for x in manifest['items'] if x['group']=='shelter'):
 for state in spec['states']:
  id=spec['id']; family='fence' if id=='rural_timber_fence' else ('barricades' if 'barricade' in id else 'furniture')
  if family=='fence':
   rec=json.loads((out/family/(state+'_render.json')).read_text()); audit=json.loads((out/family/(state+'_audit.json')).read_text()); support=json.loads((out/family/(state+'_supports.json')).read_text()); imgs=[(x['file'],x['sha256']) for x in rec['images']]; digest=rec['glb_sha256']; validation={'audit':str((out/family/(state+'_audit.json')).resolve()),'support':str((out/family/(state+'_supports.json')).resolve()),'tangent_uv':audit['tangent_uv'],'grounded_posts':support['all_post_min_z_near_zero'],'limits':support['limitations']}
  else:
   rec=json.loads((out/family/(id+'_'+state+'.json')).read_text()); imgs=[(rec['render'],rec['render_sha256'])]; digest=rec.get('sha256',rec.get('glb_sha256')); validation={'record':str((out/family/(id+'_'+state+'.json')).resolve()),'audit':rec.get('glb_audit',rec.get('audit')),'limits':rec.get('limits',rec.get('limitations',[]))}
  path=root/Path(rec['glb']); assert path.is_file() and sha(path)==digest,(id,state)
  raw=path.read_bytes(); magic,version,length=struct.unpack_from('<4sII',raw); assert magic==b'glTF' and version==2 and length==len(raw)
  n,typ=struct.unpack_from('<I4s',raw,12); assert typ==b'JSON'; doc=json.loads(raw[20:20+n]); meshes=len(doc.get('meshes',[])); triangles=sum(doc['accessors'][pr['indices']]['count']//3 for mesh in doc['meshes'] for pr in mesh['primitives']); renders=[]
  renders_current = not ((id,state) in {('shelter_workbench','abandoned'),('rural_timber_fence','gate_closed')})
  for rel,h in imgs:
   p=root/Path(rel); assert p.is_file() and sha(p)==h; im=Image.open(p); im.load()
   if renders_current: renders.append({'path':str(p.resolve()),'sha256':h,'model_sha256':digest})
  # Never bind stale images to an updated export when the renderer did not rewrite them.
  if not renders_current: validation['render_status']='unverified_stale_image_excluded'; validation['stale_reference_images']=[str((root/Path(rel)).resolve()) for rel,h in imgs]
  im=Image.open((renders[0]['path'] if renders else str(root/Path(imgs[0][0])))).convert('RGB'); im.thumbnail((380,260)); tile=Image.new('RGB',(400,300),'white'); tile.paste(im,((400-im.width)//2,5)); ImageDraw.Draw(tile).text((8,275),id+' / '+state+(' [STALE]' if not renders_current else ''),fill='black'); tiles.append(tile)
  arts.append({'id':id,'state':state,'glb':str(path.resolve()),'sha256':digest,'meshes':meshes,'triangles':triangles,'renders':renders,'validation':validation})
assert len(arts)==sum(len(x['states']) for x in manifest['items'] if x['group']=='shelter')==16
board=Image.new('RGB',(1600,1200),'white')
for i,t in enumerate(tiles):board.paste(t,((i%4)*400,(i//4)*300))
board_path=out/'inspection_board.png'; board.save(board_path)
result={'status':'produced_with_visual_remarks_acceptance_pending','artifacts':arts,'board':{'path':str(board_path.resolve()),'sha256':sha(board_path)},'limitations':['Two renders are stale and excluded: Mixar render call did not rewrite the image during either rebuild.','Furniture uses PBR wood; abandoned workbench wear remains difficult to read in inspected render.','Damaged fence fragments are visibly rectangular; gate geometry after correction measured in fence/gate_geometry.json.','Opening tests are finite samples, not exhaustive clearance.','No Godot import, collision, LOD, runtime integration, or human aesthetic approval.','Deterministic repeat has not been independently demonstrated.'],'counts':{'designs':len({a['id'] for a in arts}),'states':len(arts)}}
(out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('RECONCILED',result['counts'], 'board',sha(board_path))
