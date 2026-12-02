"""Reserve lamp mounting51 after verified50; roof/materials/emission fixed."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-51';BASE=OUT/'baseline-review50';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    report=json.loads((PARENT/'review-50/final-review-50.json').read_text());view=json.loads((PARENT/'review-50/final-corrected/manifest-reference50.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-50/final-review-50.json',PARENT/'review-50/final-corrected/manifest.json',PARENT/'review-50/final-corrected/manifest-reference50.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Primaryexistinglampbaseanddiffuseronly follow50undersideslope usingY+=.27*(Z-4.05)/2.01. Baseoldtop3.0225keepsoriginal.0025roofpenetration; basebottom2.9875. DiffusernominalcenterY2.974to2.975 closesinherited.001gap tobase. Finalactualgeometryandcomponentverticesconsistent. Allothergeometry50fixed, alloldmaterials32images/emission/camera/lightsettings unchanged. Modelmountingrepair notproofofphysicalfixtureidentity inreference; brightnessstillunresolved.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('CLAIM51_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
