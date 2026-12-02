"""Reserve one wall-finish refinement, preserving the exact published review12."""
import datetime
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[3]
PARENT=ROOT/'output/soviet-housing-video-exterior'
OUT=PARENT/'review-13'
BASE=OUT/'baseline-review12'
PRIOR=PARENT/'review-12'
OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert not OUT.exists(),'Existing review13 must be reconciled first'
    report=json.loads((PRIOR/'final-review-12.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for row in report['records']:assert sha(row['model'])==row['model_sha256']
    for p,value in report['protected_models'].items():assert sha(p)==value
    sources=list(Path(__file__).parent.glob('*.py'))
    sources += [ROOT/'ferramentas/soviet_housing'/name for name in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]
    sources += [ROOT/'ferramentas/build_ak47_classic.py']
    sources += [Path(row['model']) for row in report['records']]
    sources += [PRIOR/'final-review-12.json',PRIOR/'final/manifest.json']
    sources += [Path(view['path']) for row in report['records'] for view in row['renders']]
    OUT.mkdir()
    claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Primary front wall base-color atlas only: broad asymmetric mineral repair patches at supported central opening headers/one jamb; keep exposed aggregate between repairs. No raised rings, geometry changes, images of the reference used as textures, global palette shift, interiors, generation service or integration. All geometry, all other materials/maps and29other embedded images preserved.','models':[Path(row['model']).name for row in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8')
    snapshot={}
    for src in sorted(set(sources)):
        relative=src.relative_to(ROOT).as_posix();target=BASE/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        expected=sha(src);shutil.copy2(src,target);assert sha(target)==expected==sha(src)
        snapshot[relative]={'snapshot':str(target),'sha256':expected}
    (BASE/'snapshot.json').write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
    assert json.loads((OUT/'production-claim.json').read_text())['owner']==OWNER
    print(json.dumps({'claim':str(OUT/'production-claim.json'),'baseline':str(BASE),'snapshot_count':len(snapshot),'protected':len(report['protected_models'])},indent=2))

if __name__=='__main__':main()
