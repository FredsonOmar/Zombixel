"""Reserve localized right-panel broken paint losses after verified publication24."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-25';BASE=OUT/'baseline-review24';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    report=json.loads((PARENT/'review-24/final-review-24.json').read_text());view=json.loads((PARENT/'review-24/final/manifest-reference24.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-24/final-review-24.json',PARENT/'review-24/final/manifest.json',PARENT/'review-24/final/manifest-reference24.json',PARENT/'review-16/final-view16.json',PARENT/'review-16/final/manifest.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Only primary right blue-green entrance panel local UV1 base-color pixels, x_local .93..1.315,y1.18..2.65. Break soft loss boundaries into irregular connected chips with muted undercoat, no photo pixels. Preserve all old geometry, attributes, materials/render factors,30other image payloads, rose plinth24, camera/light. Return faces share inherited atlas coordinates; not recovery of hidden finish or physical relief. No interiors/gameplay.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');assert json.loads((OUT/'production-claim.json').read_text())['owner']==OWNER
    print(json.dumps({'claim':str(OUT/'production-claim.json'),'snapshot_count':len(data),'protected':len(report['protected_models'])},indent=2))
if __name__=='__main__':main()
