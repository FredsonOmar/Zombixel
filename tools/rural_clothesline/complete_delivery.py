"""Mark own verified delivery without exposing claim token in diffs/output."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/rural-clothesline';ID='rural_clothesline';OWNER='fuel-market-urban-industrial-follow-on'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,data):
    tmp=p.with_name(p.name+'.status-candidate');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,p)
    assert read(p)==data

def main():
    delivery=read(OUT/'delivery.json');model=ROOT/delivery['model'];claim=read(HERE/'ownership.json');production=read(HERE/'production.json')
    assert (claim['asset_id'],claim['owner'])==(ID,OWNER) and (production['asset_id'],production['owner'])==(ID,OWNER)
    assert claim['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and claim.get('token')
    assert delivery['asset_id']==ID and sha(model)==delivery['sha256'] and delivery['preservation']['unchanged_files']==802
    assert delivery['state']=='visual_resource_delivered_human_engine_integration_pending'
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    metadata=read(model.with_suffix('.asset.json'));assert metadata['sha256']==delivery['sha256']
    record='docs/main/RURAL_CLOTHESLINE_PRODUCTION.md';evidence='output/rural-clothesline/delivery.json'
    for data in (production,metadata):
        data.update(status=delivery['state'],sha256=delivery['sha256'],meshes=delivery['meshes'],triangles=delivery['triangles'],delivery=evidence,record=record)
    production.update(preservation='802/802 byte-identical; no foreign files restored',integration='not_authorized')
    job=read(OUT/'parent-active-job.json');job.update(status='parent_validated_delivered',active_job=None,terminal_evidence=evidence,expected_checkpoint='output/rural-clothesline/staging/checkpoint.json',worker_outcome='Raw checkpoint preserved; parent corrected output-specific checkpoint routing and source UV wrap in fresh u-safe exports, actual312triangles exactly unchanged; uniformWrepair,31tests,fullfootprintcoverage,repeatability/renders/launcher/browser verified',parent_remaining=[])
    job['parent_infrastructure_checks']['scope']='Historical preparation; current completed artifact/render/browser gates are bound in terminal_evidence'
    assert read(HERE/'ownership.json')==claim
    save(HERE/'production.json',production);save(model.with_suffix('.asset.json'),metadata);save(OUT/'parent-active-job.json',job)
    claim['status']=delivery['state'];save(HERE/'ownership.json',claim)
    print('OWN DELIVERY STATUS VERIFIED',ID,delivery['sha256'],'claim token [REDACTED]')
if __name__=='__main__':main()
