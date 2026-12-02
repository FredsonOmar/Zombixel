"""Reserve lower-right balcony opening study after verified34; onlybay13floor1."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-35';BASE=OUT/'baseline-review34';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    report=json.loads((PARENT/'review-34/final-review-34.json').read_text());view=json.loads((PARENT/'review-34/final-corrected/manifest-reference34.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-34/final-review-34.json',PARENT/'review-34/final-corrected/manifest.json',PARENT/'review-34/final-corrected/manifest-reference34.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Only rightlowestbalcony bay13floor1: white enclosedbox to lowopaqueexistingpanelheight.66 plus upperguardheight.4. Remove fullheightglazing/frames/fillers, retain slab/backdoorwindow/supportgeometry, samefootprintprojection. Existingpaintpanel_3/steelmaterials,all31images/materialdefinitions exact34. Backframes preserved; hiddenoppositeside and numberofguardbars artistic, not surveyed. Otherbalconiesinclbluewhite,geometryoutsideenvelope exact34. No interiors/gameplay.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('CLAIM35_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
