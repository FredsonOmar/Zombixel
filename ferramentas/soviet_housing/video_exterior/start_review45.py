"""Reserve charcoal slab finish after verified44; geometry and other materials unchanged."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-45';BASE=OUT/'baseline-review44';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    report=json.loads((PARENT/'review-44/final-review-44.json').read_text());view=json.loads((PARENT/'review-44/final/manifest-reference44.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-44/final-review-44.json',PARENT/'review-44/final/manifest.json',PARENT/'review-44/final/manifest-reference44.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    OUT.mkdir();claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Only uppermostbay13floor4slab: remap its28existingtriangles fromexposed_concrete toappendedanalyticalcharcoalfinish. Allgeometry/cornerattributes includingUV/tangents exact44 aftermaterialroleremap. Alloldmaterials32images/textures/samplers exact44. SlabboundsX10.99..13.51/Y11.782..11.926/Z4.48..5.20. Topfinishunseenapproximation, not actualmaterial/shadowrecovery/structuralproof. Nootherbalcony/frontglass/mainroof/interiors/gameplay.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8');data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target);assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print('CLAIM45_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
