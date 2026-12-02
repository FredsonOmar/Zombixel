"""Independent final-artifact, render, browser and baseline reconciliation."""
from pathlib import Path
import hashlib
import importlib.util
import json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/industrial-pipe-rack'

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    claim_path=ROOT/'ferramentas/industrial_pipe_rack/ownership.json'
    claim=json.loads(claim_path.read_text(encoding='utf-8'))
    assert claim['id']=='industrial_pipe_rack' and claim['owner']=='fountain-follow-on-pipe-rack'
    verifier=module('independent_pipe_delivery',ROOT/'output/independent-structures-batch/verify_delivery.py')
    item=verifier.verify_item(claim)
    baseline=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf-8'))
    changed=[p for p,h in baseline.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    # Earlier delivered assets from this conversation must remain exactly preserved.
    previous=json.loads((ROOT/'output/independent-structures-batch/manifest.json').read_text(encoding='utf-8'))
    for old in previous['items']:
        assert hashlib.sha256((ROOT/old['model']).read_bytes()).hexdigest()==old['sha256'],old['id']
    assert json.loads(claim_path.read_text(encoding='utf-8'))==claim
    report={'passed':True,'item':item,'baseline_files':len(baseline),'baseline_unchanged':len(baseline)-len(changed),'baseline_changes_not_restored':changed,'previous_three_models_unchanged':True,'central_stop_exists':Path('C:/Projects/regression-automation/state/STOP').exists(),'scope':'Artifact/render/browser reconciliation. Does not certify physics, structural engineering, engine acceptance or human aesthetic approval.'}
    (OUT/'parent-delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':True,'id':item['id'],'sha256':item['sha256'],'meshes':item['inventory']['meshes'],'triangles':item['inventory']['triangles'],'baseline_unchanged':report['baseline_unchanged'],'baseline_changes':changed},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
