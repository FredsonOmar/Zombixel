"""Independent final-artifact, render, browser and baseline reconciliation."""
from pathlib import Path
import hashlib
import importlib.util
import json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/rural-watermill'

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    claim_path=ROOT/'ferramentas/rural_watermill/ownership.json'
    claim=json.loads(claim_path.read_text(encoding='utf-8'))
    assert claim['id']=='rural_watermill' and claim['owner']=='fountain-follow-on-watermill'
    verifier=module('independent_cooling_delivery',ROOT/'output/independent-structures-batch/verify_delivery.py')
    item=verifier.verify_item(claim)
    baseline=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf-8'))
    changed=[p for p,h in baseline.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    preservation=[]
    for rel in changed:
        path=ROOT/rel
        current=hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        record={'path':rel,'baseline_sha256':baseline[rel],'current_sha256':current,'attribution':'Observed difference only; writer not established'}
        if rel.startswith('assets/environment_3d/'):
            namespace=Path(rel).parts[2]
            ownership=ROOT/'ferramentas'/namespace/'ownership.json'
            if ownership.is_file():
                foreign=json.loads(ownership.read_text(encoding='utf-8'))
                record['namespace_owner']=foreign.get('owner')
            metadata=path.with_suffix('.asset.json')
            if metadata.is_file():
                declared=json.loads(metadata.read_text(encoding='utf-8')).get('sha256')
                record['current_metadata_sha256']=declared
                record['current_metadata_matches']=declared==current
        preservation.append(record)
    protected_changes=[p for p in changed if p.startswith(('scripts/','scenes/','ferramentas/catalog_ui/')) or p in ('project.godot','ferramentas/review_glock19.py')]
    if protected_changes:
        (OUT/'parent-preservation-blocked.json').write_text(json.dumps({'passed':False,'protected_changes':protected_changes,'observations':preservation},ensure_ascii=False,indent=2),encoding='utf-8')
        raise AssertionError('Protected gameplay/configuration/viewer inputs changed; reconcile without restoring foreign work: '+repr(protected_changes))
    # Earlier delivered assets from this conversation must remain exactly preserved.
    previous=json.loads((ROOT/'output/independent-structures-batch/manifest.json').read_text(encoding='utf-8'))
    for old in previous['items']:
        assert hashlib.sha256((ROOT/old['model']).read_bytes()).hexdigest()==old['sha256'],old['id']
    pipe=ROOT/'assets/environment_3d/industrial_pipe_rack/portico_tubulacoes.glb'
    assert hashlib.sha256(pipe.read_bytes()).hexdigest()=='e43bd34e892c740a8294b0ccb67a9c0927c13ccf8234b445a3b055d1f81de558'
    bicycle=ROOT/'assets/environment_3d/bicycle_parking_shelter/bicicletario_coberto.glb'
    assert hashlib.sha256(bicycle.read_bytes()).hexdigest()=='18c45e4a97b3511e94f29a593f0dcf8279c09e928d3f348e019b81c2d928ee02'
    cooling=ROOT/'assets/environment_3d/industrial_cooling_tower/torre_resfriamento.glb'
    assert hashlib.sha256(cooling.read_bytes()).hexdigest()=='d92405373a62759ac29e6e6381dcad30e46d53347c800d01c3baa19e0ef81683'
    forest=ROOT/'assets/environment_3d/forest_lookout_tower/torre_observacao.glb'
    assert hashlib.sha256(forest.read_bytes()).hexdigest()=='ca76598aef6bc1ebb830ca7785c759ebf3ec6a356f26f6f29a92ce35cfdc0cce'
    mine=ROOT/'assets/environment_3d/timber_mine_entrance/entrada_mina.glb'
    assert hashlib.sha256(mine.read_bytes()).hexdigest()=='5834da251e4133e07b4edffbc5288f2f0831102b5c4c23cff313bb1970a27876'
    assert json.loads(claim_path.read_text(encoding='utf-8'))==claim
    report={'passed':True,'item':item,'baseline_files':len(baseline),'baseline_unchanged':len(baseline)-len(changed),'baseline_changes_not_restored':changed,'preservation_observations':preservation,'protected_gameplay_configuration_viewer_unchanged':True,'previous_eight_models_unchanged':True,'central_stop_exists':Path('C:/Projects/regression-automation/state/STOP').exists(),'scope':'Artifact/render/browser reconciliation. Does not certify physics, structural engineering, engine acceptance or human aesthetic approval.'}
    (OUT/'parent-delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':True,'id':item['id'],'sha256':item['sha256'],'meshes':item['inventory']['meshes'],'triangles':item['inventory']['triangles'],'baseline_unchanged':report['baseline_unchanged'],'baseline_changes':changed},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
