"""Reserve one local coherent primary entrance head reduction60 after verified canonical58."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-60';BASE=OUT/'baseline-review58'
OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists(),'Immutable review60 exists'
    report=json.loads((PARENT/'review-58/final-review-58.json').read_text())
    view=json.loads((PARENT/'review-58/final/manifest-reference58.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h,rel
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-58/final-review-58.json',PARENT/'review-58/final/manifest.json',PARENT/'review-58/final/manifest-reference58.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.exists();stop_hash=sha(stop)
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Primaryentrancebay11floor0 openinghigh2.45to2.11: authoralheadreduction. Leafbottom.75/hinge/85degreepose/pull/kickplate/thresholdfixed. Leaf/frame/reveals/backing/soffit/headwalladjusttogether, tealwalljambtopalso-.34withbasefixed. Canopy/exteriorpanels/notices/allotheropenings/camera/light/materials33imagesunchanged58. GeometrydifferenceonlywithinX6.64..8.36/Y.584..3.251/Z3.787..5.528. No realdimensions/interior/functionalclearanceclaim.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False,'STOP_sha256':stop_hash}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');assert sha(stop)==stop_hash
    print('CLAIM60_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
