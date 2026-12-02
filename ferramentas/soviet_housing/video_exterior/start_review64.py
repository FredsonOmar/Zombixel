"""Reserve one local primary canopy front thickness64 after verified canonical62."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-64';BASE=OUT/'baseline-review62'
OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists(),'Immutable review64 exists'
    report=json.loads((PARENT/'review-62/final-review-62.json').read_text())
    view=json.loads((PARENT/'review-62/final/manifest-reference62.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h,rel
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-62/final-review-62.json',PARENT/'review-62/final/manifest.json',PARENT/'review-62/final/manifest-reference62.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.exists();stop_hash=sha(stop)
    for src in files:assert src.is_file(),src
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Onlymaincanopyupperfronttop3.47to3.38, undersidefront3.29/back3.02fixed. Backtop3.13fixed; frontthickness.18to.09, fasciaheight.18to.09 center3.385to3.34 keepsbottom3.295; bothslopingedgeendsfront-.09backfixed. Fourcomponents. Canopyfootprint/underside/supports/fixture/lowwing/door/camera/light/groundunchanged62. DifferenceboundedX6.559..9.131Y3.019..3.486Z4.049..6.091. MaterialPBRfields/33imagesexact62; onlydescriptiveextrasofexistingpaint61updatedtoexplicitactual4triangleusersfrom62, historicalscopepreserved. No realthickness/structuralclaim orbrightbandresolution.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False,'STOP_sha256':stop_hash}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');assert sha(stop)==stop_hash
    print('CLAIM64_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
