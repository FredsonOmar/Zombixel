"""Two fresh complete builds plus correction negative and idempotence controls."""
from pathlib import Path
import copy,hashlib,importlib.util,json,subprocess,sys
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'output/public-restroom-pavilion'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 hashes=[]
 for i in range(2):
  with (O/('repeatability-%d.log'%i)).open('w',encoding='utf8') as f:subprocess.run([sys.executable,str(T/'build_all.py')],cwd=R,stdout=f,stderr=subprocess.STDOUT,check=True)
  hashes.append(sha(O/'corrected.glb'))
 assert len(set(hashes))==1,hashes
 s=importlib.util.spec_from_file_location('restroom_owner_controls',T/'build.py');owner=importlib.util.module_from_spec(s);s.loader.exec_module(owner)
 claim=json.loads((T/'ownership.json').read_text())
 for status in ['reserved','published_for_visual_review_not_engine_integrated']:owner.claim_data({**claim,'status':status})
 for key,value in [('asset_id','foreign'),('owner','foreign'),('token','foreign'),('status','released')]:
  try:owner.claim_data({**claim,key:value})
  except RuntimeError:pass
  else:raise AssertionError('foreign/released claim accepted')
 s=importlib.util.spec_from_file_location('correction',T/'audit_export.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 raw=(O/'raw.glb').read_bytes();final=(O/'corrected.glb').read_bytes();rr=json.loads((O/'raw-audit.json').read_text());fr=json.loads((O/'corrected-audit.json').read_text())
 assert m.correct_bytes(raw,rr)==(final,'corrected');assert m.correct_bytes(final,fr)==(final,'already_correct')
 mixed=copy.deepcopy(rr);mixed['primitives'][0]['tangent_basis']['handedness_mismatch_samples']=0
 for report in [mixed,{**rr,'sha256':'invalid'}]:
  try:m.correct_bytes(raw,report)
  except ValueError:pass
  else:raise AssertionError('invalid audit accepted')
 meta=json.loads((O/'candidate.asset.json').read_text());report={'status':'PASS','passed':True,'sha256':hashes[0],'two_fresh_build_hashes':hashes,'recipe_hashes':meta['recipe_hashes'],'dependency_hashes':meta['dependency_hashes'],'verification_script_sha256':sha(Path(__file__)),'claim_reserved_published_foreign_released_controls':True,'correction_idempotent':True,'mixed_basis_rejected':True,'mismatched_report_rejected':True}
 (O/'repeatability.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS',hashes)
if __name__=='__main__':main()
