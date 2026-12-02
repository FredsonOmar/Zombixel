"""Read-only inspection-ground bounce diagnosis63 preparation; no geometry or producer edits."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-63'
OWNER='soviet-housing-conversation-video-exterior'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if OUT.exists():raise RuntimeError('Immutable diagnosis63 already exists')
    current=json.loads((PARENT/'review-62/final-review-62.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    preserved={r['model']:r['model_sha256'] for r in current['records']}
    preserved.update(current['protected_models'])
    preserved.update({str(ROOT/p):h for p,h in current['source_hashes'].items()})
    for row in current['pixel_review']['images']:preserved[row['path']]=row['sha256']
    for p in (PARENT/'review-62/final-review-62.json',PARENT/'review-62/final/manifest.json',PARENT/'review-62/final/manifest-reference62.json',PARENT/'review-16/camera-fit16-constrained.json',ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png',ROOT/'docs/main/references/soviet-buildings/video-entry-sequence/frame-2800.png',Path('C:/Projects/regression-automation/state/STOP')):
        preserved[str(p)]=sha(p)
    for p,h in preserved.items():assert sha(p)==h,p
    model=next(r['model'] for r in current['records'] if r['variant']=='video_envelhecido')
    scripts={str(Path(__file__).with_name(n)):sha(Path(__file__).with_name(n)) for n in ('prepare_ground63.py','render_ground63.py')}
    claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'canonical_revision':62,'model':model,'model_sha256':sha(model),'scope':'Readonlydiagnostic63: exact62agedGLB/fittedcamera16 andsame sun/sky/exposure/24samples576x1024. Baselinecontrolgroundbasecolor(.13,.125,.11,1), palegroundtrial(.50,.48,.43,1), groundroughness/noise/bumpfixed. Onlyinspectiongroundmaterialbasecolorchanged, no model/camera/light changes. No newGLB/productionmaterial/catalog/runtimechange.','cases':['baseline','pale_ground'],'preserved_hashes':preserved,'scripts':scripts,'limits':['Groundalbedoisaboundedartisticdiagnostic, notmeasuredrealpavementorphotometricrecovery.','Existingambientsky/sun/camerastayfixed. Moregroundreflectiondoesnotestablishreferencecauseortruebuildingmaterial.','Groundisinspectionstageonly, notgameassetornewgroundproduction.','No newGLB/producer, useraestheticapproval/integration/interiors/catalogacceptance. CentralSTOPretained.']}
    OUT.mkdir()
    with (OUT/'production-claim.json').open('x',encoding='utf-8') as f:json.dump(claim,f,indent=2,ensure_ascii=False)
    print('GROUND63_PREPARED',len(preserved),'preserved hashes; no model copies or producer changes')
if __name__=='__main__':main()
