"""Reserve front canopy rise50 after verified48; underside/wing/panels/light fixed."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-50';BASE=OUT/'baseline-review48';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    report=json.loads((PARENT/'review-48/final-review-48.json').read_text());view=json.loads((PARENT/'review-48/final/manifest-reference48.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-48/final-review-48.json',PARENT/'review-48/final/manifest.json',PARENT/'review-48/final/manifest-reference48.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Main canopy front TOP only rises+.27: topY3.20to3.47, backtop3.13fixed and allbottomY3.02fixed. Mainfrontfascia retainsbottom3.025 whiletop3.205to3.475; height.18to.45, center3.115to3.25. Twoedgetrims keepback andfollowfrontrise3.175to3.445/3.215to3.485, consistent+.27. ExtentsX/Z/wing/lowflashing/entrypanels/return/door/notice/camera/light/material32images fixed48. Artisticgeometric hypothesis basedonvisible topedge, not measuredslope/construction. No49paleunderside material.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('CLAIM50_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
