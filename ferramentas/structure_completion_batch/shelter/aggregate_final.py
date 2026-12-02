"""Final exact shelter inventory; reject missing/stale renders or failed audits."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;O=R/'output/structure-completion-batch/shelter'
sys.path[:0]=[str(R/'ferramentas/fuel_station'),str(T.parent)]
from validate import Audit
from tangent_check import audit_tangent_basis
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 scope=json.loads((T.parent/'manifest.json').read_text());old=json.loads((O/'result.json').read_text());lookup={(a['id'],a['state']):a for a in old['artifacts']}
 repeat=json.loads((O/'determinism.json').read_text());assert repeat['passed'] and repeat['artifacts']==16
 renders=json.loads(max(O.glob('exact_*/manifest.json'),key=lambda p:p.stat().st_mtime).read_text());assert renders['status']=='complete'
 gate=json.loads((O/'fence/gate_geometry.json').read_text());artifacts=[]
 for item in scope['items']:
  if item['group']!='shelter':continue
  for state in item['states']:
   row=lookup[(item['id'],state)];p=Path(row['glb']);digest=sha(p);name=item['id']+'_'+state
   assert all(r['hashes'][name]==digest for r in repeat['rounds'])
   a=Audit(p);audit=a.run();tangents=audit_tangent_basis(a);assert not audit['errors'] and not audit['warnings'] and tangents['passed'],name
   frames=[r for r in renders['renders'] if r['id']==item['id'] and r['state']==state and r['model_sha256']==digest];assert frames,name
   for f in frames:
    assert sha(Path(f['path']))==f['sha256']
    with Image.open(f['path']) as im:im.load()
   validation={'audit':audit,'tangent_basis':tangents,'deterministic_two_fresh_builds':True,'geometry_measurements':'output/structure-completion-batch/shelter/final-geometry.json','visual_review':'Fresh exact-GLB render; parent pixel review separate. Human approval pending.'}
   if item['id']=='rural_timber_fence' and state=='gate_closed':
    assert gate['model_sha256']==digest
    overlap=gate['triangle_overlap_pairs'];assert all(all(v>0 for v in contacts.values()) for contacts in overlap['rail_stile'].values());assert all(any(v>0 for v in contacts.values()) for contacts in overlap['hinge_stile'].values());assert all(any(v>0 for v in contacts.values()) for contacts in overlap['hinge_post'].values())
    validation['gate_geometry']=gate
   artifacts.append({'id':item['id'],'state':state,'glb':str(p),'sha256':digest,'meshes':audit['statistics']['meshes'],'triangles':audit['statistics']['triangles'],'renders':frames,'validation':validation})
 geometry=json.loads((O/'final-geometry.json').read_text());assert geometry['passed']
 assert len(artifacts)==16
 result={'status':'technically_verified','artifacts':artifacts,'limitations':['Finite targeted geometry and static gate only; no structural certification or swept motion','Wood PBR reused; cloth and iron use analytical scalars','Damage silhouettes stylized rather than fracture simulation','Human aesthetic approval pending','Godot import/gameplay/collisions/LOD integration not claimed']}
 (O/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('SHELTER_FINAL',len(artifacts))
if __name__=='__main__':main()
