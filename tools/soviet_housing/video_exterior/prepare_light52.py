"""Read-only model/light diagnosis52 preparation; no geometry or producer edits."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-52'
OWNER='soviet-housing-conversation-video-exterior'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if OUT.exists():raise RuntimeError('Immutable diagnosis52 already exists')
    current=json.loads((PARENT/'review-51/final-review-51.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    preserved={r['model']:r['model_sha256'] for r in current['records']}
    preserved.update(current['protected_models'])
    preserved.update({str(ROOT/p):h for p,h in current['source_hashes'].items()})
    for row in current['pixel_review']['images']:preserved[row['path']]=row['sha256']
    for p in (PARENT/'review-51/final-review-51.json',PARENT/'review-51/final-unlit/manifest.json',PARENT/'review-51/final-unlit/manifest-reference51.json',PARENT/'review-16/camera-fit16-constrained.json',ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png',ROOT/'docs/main/references/soviet-buildings/video-entry-sequence/frame-2800.png',Path('C:/Projects/regression-automation/state/STOP')):
        preserved[str(p)]=sha(p)
    for p,h in preserved.items():assert sha(p)==h,p
    model=next(r['model'] for r in current['records'] if r['variant']=='video_envelhecido')
    scripts={str(Path(__file__).with_name(n)):sha(Path(__file__).with_name(n)) for n in ('prepare_light52.py','render_light52.py')}
    claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canonical_revision':51,'model':model,'model_sha256':sha(model),'scope':'Diagnostic only: same exact51 agedGLB/materials, fittedcamera16, same24samples576x1024/AgX/exposure-.35/sky.25/sunenergy1/angle.20. Baseline control uses original directional sun; grazing trial changes only sun direction tofront4degreesabovehorizon. No material, geometry, source producer, primary catalog, runtime or canonical publication changes.','cases':['baseline','grazing4'],'preserved_hashes':preserved,'scripts':scripts,'limits':['Artificial direction trial, not recovered actualsun/time/weather/geolocation.','Nishita sky still33deg and125degrotated: direction test isolates key sun, not physically matched newenvironment.','Finite sunsize .20radians overlaps horizonneartrial; cannot infer exactsurfacevisibility fromcentralray alone.','A favorable render would not prove that51geometry or materials match reference. Noemission/fill/intensity increase.','No newGLB, visualapproval, integration/interiors/catalogacceptance. CentralSTOPretained.']}
    OUT.mkdir()
    with (OUT/'production-claim.json').open('x',encoding='utf-8') as f:json.dump(claim,f,indent=2,ensure_ascii=False)
    print('LIGHT52_PREPARED',len(preserved),'preserved hashes; no model copies or producer changes')
if __name__=='__main__':main()
