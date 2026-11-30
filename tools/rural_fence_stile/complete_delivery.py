"""Mark own verified delivery without exposing claim token in diffs/output."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/rural-fence-stile';ID='rural_fence_stile';OWNER='fuel-market-urban-industrial-follow-on'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,data):
    tmp=p.with_name(p.name+'.status-candidate');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,p)
    assert read(p)==data

def main():
    delivery=read(OUT/'delivery.json');model=ROOT/delivery['model'];claim=read(HERE/'ownership.json');production=read(HERE/'production.json')
    assert (claim['asset_id'],claim['owner'])==(ID,OWNER) and (production['asset_id'],production['owner'])==(ID,OWNER)
    assert claim['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and claim.get('token')
    assert delivery['asset_id']==ID and sha(model)==delivery['sha256'] and delivery['preservation']['unchanged_files']==814
    assert delivery['state']=='visual_resource_delivered_human_engine_integration_pending'
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    metadata=read(model.with_suffix('.asset.json'));assert metadata['sha256']==delivery['sha256']
    record='docs/main/RURAL_FENCE_STILE_PRODUCTION.md';evidence='output/rural-fence-stile/delivery.json'
    for data in (production,metadata):
        data.update(status=delivery['state'],sha256=delivery['sha256'],meshes=delivery['meshes'],triangles=delivery['triangles'],delivery=evidence,record=record)
    production.update(preservation='814/816 byte-identical; two foreign Soviet-housing GLBs match review-12, observed only, no restoration/causal attribution',integration='not_authorized')
    job=read(OUT/'parent-active-job.json');job.update(status='parent_validated_delivered',active_job=None,terminal_evidence=evidence,expected_checkpoint='output/rural-fence-stile/staging/checkpoint.json',worker_outcome='Original raw archived; checkpoint routing fixed, tread width/landing rise corrected after RED,26meshes312triangles,32tests,18fullfootprintinterfaces,transformednormals,repeatability/render/launcher verified',parent_remaining=[])
    if 'parent_infrastructure_checks' in job:
        job['parent_infrastructure_checks']['scope']='Historical preparation; current completed artifact/render/browser gates are bound in terminal_evidence'
    assert read(HERE/'ownership.json')==claim
    save(HERE/'production.json',production);save(model.with_suffix('.asset.json'),metadata);save(OUT/'parent-active-job.json',job)
    claim['status']=delivery['state'];save(HERE/'ownership.json',claim)
    print('OWN DELIVERY STATUS VERIFIED',ID,delivery['sha256'],'claim token [REDACTED]')
if __name__=='__main__':main()
