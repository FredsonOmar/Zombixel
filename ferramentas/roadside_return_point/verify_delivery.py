"""Reconcile final model, PBR sources, geometry, renders and real-launcher evidence."""
import hashlib,json
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/roadside-return-point'
MODEL=ROOT/'assets/environment_3d/roadside_return_point/ponto_retorno.glb'


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    h=digest(MODEL);meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    audit=json.loads((OUT/'audit.json').read_text());geom=json.loads((OUT/'geometry-validation.json').read_text());renders=json.loads((OUT/'render-manifest.json').read_text());browser=json.loads((OUT/'viewer/browser-validation.json').read_text());repeat=json.loads((OUT/'determinism.json').read_text())
    claim=json.loads((ROOT/'ferramentas/roadside_return_point/ownership.json').read_text())
    assert claim['asset_id']=='roadside_return_point' and claim['owner']=='hospital-corridors-doors-sequence'
    assert meta['sha256']==audit['sha256']==geom['model_sha256']==renders['model_sha256']==h
    assert repeat['first_sha256']==repeat['second_sha256']==h
    assert audit['status']=='PASS' and audit['errors']==audit['warnings']==[] and geom['status']=='PASS'
    assert {x['view'] for x in renders['images']}=={'hero','front','detail','construction'} and len(renders['images'])==4
    for image in renders['images']:
        p=ROOT/image['file'];assert digest(p)==image['sha256'];im=Image.open(p);im.load()
    for source in meta['sources']:assert digest(ROOT/source['path'])==source['sha256']
    assert browser['orbit'] and browser['zoom'] and browser['complete_model_framing'] and browser['render_errors']==[]
    assert {r['mode'] for r in browser['results']}=={'close','crash','unchanged-reopen'}
    for r in browser['results']:
        assert r['sha256']['roadside_return_point']==h and r['browser_closed'] and r['listener_closed'] and r['supervisor_closed']
    baseline=json.loads((ROOT/'output/roadside-return-point-parent/baseline.json').read_text())
    changes=[p for p,v in baseline.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=v]
    report={'status':'PASS: resource, sampled geometry, render and browser checks','model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,'meshes':meta['meshes'],'triangles':meta['triangles'],'embedded_images':meta['embedded_images'],'dimensions_y_up_m':meta['dimensions_y_up_m'],'support_objects':len(geom['support_footprints']),'support_samples':sum(len(x) for x in geom['support_footprints'].values()),'channel_samples':len(geom['channel_samples']),'access_samples':len(geom['access_samples']),'negative_controls':geom['controls'],'render_views':[x['view'] for x in renders['images']],'baseline_changes_preexisting_to_correction':changes,'regression':'Attempt under execution.lock timed out at tool boundary; 20261105T112254.152138Z has no summary; no gameplay pass claimed','pending':['Godot visual/import acceptance; complete central regression','Human aesthetic approval','Collision, navigation, respawn, LOD and gameplay integration','Principal visual catalog republication']}
    (OUT/'delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
