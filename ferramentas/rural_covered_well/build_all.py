"""Build twice in fresh Mixar processes, audit, guarded tangent repair, publish."""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/rural-covered-well';MODEL=ROOT/'assets/environment_3d/rural_covered_well/poco_rural.glb'
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from audit_glb import Audit
from audit_geometry import triangles,ray_hit
import numpy as np

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def owner():
 c=json.loads((ROOT/'ferramentas/rural_covered_well/ownership.json').read_text());assert c['token']=='13965359a1f6488abc7c1c89b2ee268a' and c['owner']=='modular-staircase-waiting-restroom-chapel-sequence'
def correction(raw,candidate):
 a=Audit(raw);a.parse();a.images();a.primitives();t=a.stats['totals'];assert a.errors and all('tangent handedness mismatches UV' in x for x in a.errors);assert t['tangent_samples']==t['tangent_handedness_bad']>0 and all(t[k]==0 for k in ['tangent_direction_bad','degenerate_geometry','degenerate_uv','tangent_bad','normal_bad'])
 data=bytearray(raw.read_bytes());start=28+struct.unpack_from('<I',data,12)[0];ids={p['attributes']['TANGENT'] for m in a.doc['meshes'] for p in m['primitives']};changed=0
 for i in ids:
  ac=a.doc['accessors'][i];v=a.doc['bufferViews'][ac['bufferView']];assert ac['componentType']==5126 and ac['type']=='VEC4'
  for j in range(ac['count']):
   off=start+v.get('byteOffset',0)+ac.get('byteOffset',0)+j*v.get('byteStride',16)+12;w=struct.unpack_from('<f',data,off)[0];assert abs(w)==1;struct.pack_into('<f',data,off,-w);changed+=1
 candidate.write_bytes(data);audit=Audit(candidate).run();assert not audit['errors'],audit['errors'];return {'raw_sha256':sha(raw),'raw_totals':t,'candidate_sha256':sha(candidate),'changed_w':changed}
def main():
 owner();OUT.mkdir(parents=True,exist_ok=True);rounds=[]
 for i in range(2):
  with (OUT/f'build-{i+1}.log').open('w',encoding='utf-8') as f:subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(ROOT/'ferramentas/rural_covered_well/build.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=900)
  rounds.append(correction(OUT/'well_raw.glb',OUT/'well_candidate.glb'))
 assert rounds[0]['candidate_sha256']==rounds[1]['candidate_sha256'];owner();MODEL.parent.mkdir(parents=True,exist_ok=True);MODEL.write_bytes((OUT/'well_candidate.glb').read_bytes())
 a=Audit(MODEL);audit=a.run();assert not audit['errors'];parts=triangles(a);alltri=np.concatenate([t for _,t in parts]);pts=alltri.reshape(-1,3);lo=pts.min(axis=0);hi=pts.max(axis=0)
 # glTF coordinates: source x,y,z -> x,z,-y. Vertical samples below roof/roll, including all geometry as blockers.
 checks=[]
 for x,z in [(.4,0),(-.4,0),(0,.4),(0,-.4)]:
  hit=ray_hit(alltri,[x,1.15,z],[0,-1,0],1.15);checks.append({'name':'poco_abertura_com_bloqueadores','x':x,'z':z,'distance':hit,'pass':hit is not None and hit>.9})
 for x,z in [(.08,.05),(-.08,.05),(0,-.08)]:
  hit=ray_hit(alltri,[x,.67,z],[0,-1,0],.4);checks.append({'name':'balde_abertura_com_bloqueadores','x':x,'z':z,'distance':hit,'pass':hit is not None and .26<hit<.32})
 geometry={'sha256':sha(MODEL),'checks':checks,'status':'PASS' if all(x['pass'] for x in checks) else 'FAIL','limitations':['finite vertical samples only; support/rope contacts not certified']};assert geometry['status']=='PASS',geometry
 sources=json.loads((OUT/'source-records.json').read_text());assert all(sha(ROOT/s['path'])==s['sha256'] for s in sources)
 meta={'id':'rural_covered_well','label':'Poço rural coberto','sha256':sha(MODEL),'meshes':len(a.doc['meshes']),'triangles':audit['stats']['totals']['triangles'],'images':len(audit['stats']['images']),'bounds_gltf_xyz':[lo.tolist(),hi.tolist()],'dimensions_m_gltf_xyz':(hi-lo).tolist(),'sources':sources,'recipe':'ferramentas/rural_covered_well/build_all.py','aesthetic_approval':'pending','method':'script local Mixar/bpy'}
 MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
 for name,data in [('final-audit',audit),('geometry',geometry),('determinism',{'rounds':rounds,'byte_identical':True,'sha256':sha(MODEL)})]:(OUT/(name+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
 print(json.dumps(meta,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
