"""Reserve localized equipment case finish53 after verified51; fullgeometry fixed."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-53';BASE=OUT/'baseline-review51';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    report=json.loads((PARENT/'review-51/final-review-51.json').read_text());view=json.loads((PARENT/'review-51/final-unlit/manifest-reference51.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-51/final-review-51.json',PARENT/'review-51/final-unlit/manifest.json',PARENT/'review-51/final-unlit/manifest-reference51.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Onlyexisting external_equipment_painted_case material baseColorFactor/roughness: agedRGB217216204/conserved236234224, convertedlinear; roughness.79to.88. Samecaseand37bars, nofunction/brand/materialidentityclaims. Allgeometry/allcornerattributes/componentmetadata exact51; othermaterials32images/textures/samplers exact51. Camera16andoldlightfixed, no52grazinglight. Artisticlightneutralmattefinish tocomparisonwhitecase, notalbedocalibration.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('CLAIM53_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
