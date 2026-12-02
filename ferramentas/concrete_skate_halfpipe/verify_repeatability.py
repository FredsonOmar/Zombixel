"""Two serialized fresh-process builds with matching geometry/resource evidence."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import subprocess
import sys

R=Path(__file__).resolve().parents[2];O=R/'output/concrete-skate-halfpipe';T=Path(__file__).resolve().parent

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def main():
    hashes=[]
    for round_index in range(2):
        with (O/f'repeatability-{round_index+1}.log').open('w',encoding='utf-8') as stream:
            subprocess.run([sys.executable,str(T/'build_all.py')],cwd=R,stdout=stream,stderr=subprocess.STDOUT,check=True)
        hashes.append(hashlib.sha256((O/'corrected.glb').read_bytes()).hexdigest())
    assert len(set(hashes))==1,hashes
    build=module('sluice_claim_checks',T/'build.py');claim=json.loads((T/'ownership.json').read_text(encoding='utf-8'))
    for status in ['reserved','delivered','published_for_visual_review_not_engine_integrated']:build.claim_data({**claim,'status':status})
    for key,value in [('owner','foreign'),('asset_id','foreign'),('token','foreign'),('status','released')]:
        try:build.claim_data({**claim,key:value})
        except ValueError:pass
        else:raise AssertionError('Foreign/released claim accepted')
    adapter=module('sluice_correction_tests',T/'audit_export.py')
    raw=(O/'raw.glb').read_bytes();final=(O/'corrected.glb').read_bytes()
    raw_report=json.loads((O/'raw-audit.json').read_text());final_report=json.loads((O/'corrected-audit.json').read_text())
    assert raw_report['status']=='WARN' and raw_report['warnings'] and not raw_report['errors']
    corrected,status=adapter.correct_bytes(raw,raw_report);assert status=='corrected' and corrected==final
    unchanged,status=adapter.correct_bytes(final,final_report);assert status=='already_correct' and unchanged==final
    mixed=copy.deepcopy(raw_report);mixed['primitives'][0]['tangent_basis']['handedness_mismatch_samples']=0
    try:adapter.correct_bytes(raw,mixed)
    except ValueError:pass
    else:raise AssertionError('Mixed handedness accepted')
    mismatch={**raw_report,'sha256':'invalid_hash'}
    try:adapter.correct_bytes(raw,mismatch)
    except ValueError:pass
    else:raise AssertionError('Mismatched report accepted')
    meta=json.loads((O/'candidate.asset.json').read_text())
    report={'status':'PASS','passed':True,'sha256':hashes[0],'model_sha256':hashes[0],'two_fresh_build_hashes':hashes,'recipe_hashes':meta['recipe_hashes'],'dependency_hashes':meta['dependency_hashes'],'verification_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'claim_reserved_published_foreign_released_controls':True,'real_raw_RED_final_GREEN':True,'correction_idempotent':True,'mixed_basis_rejected':True,'mismatched_report_rejected':True}
    (O/'repeatability.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('PASS two fresh builds',hashes[0],'; claim controls; correction RED/GREEN/idempotent/mixed/hash controls')

if __name__=='__main__':main()
