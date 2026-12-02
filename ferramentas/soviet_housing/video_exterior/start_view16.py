"""Freeze a camera-only study; no source model or published recipe is changed."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-16';OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not OUT.exists()
    prior=json.loads((PARENT/'review-15/final-review-15.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    observed={r['model']:r['model_sha256'] for r in prior['records']};observed.update(prior['protected_models'])
    for path,value in observed.items():assert sha(path)==value
    source_paths=list((ROOT/'ferramentas/soviet_housing/video_exterior').glob('*.py'))+[ROOT/'ferramentas/soviet_housing/render.py',PARENT/'review-15/final-review-15.json',PARENT/'review-15/final/manifest.json',PARENT/'review-09/reference-ratios09.json',PARENT/'review-10/flanking-ratios10.json',ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png']
    observed.update({str(p):sha(p) for p in source_paths})
    OUT.mkdir()
    claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Camera-only approximate reference match using existing manually picked window landmarks. Do not alter GLBs, model recipe/materials, geometry or light. Keep controlled review15 captures; new fitted view is separate diagnostic, not calibrated original lens or independent reconstruction proof. No gameplay/interiors/catalog integration.','continuous_refinement_authorized':True,'aesthetic_approval':False,'models_unchanged':True}
    (OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8')
    (OUT/'baseline15-hashes.json').write_text(json.dumps(observed,indent=2),encoding='utf-8')
    # Only copy small immutable receipts; assets and reference pixels reused in place.
    shutil.copy2(PARENT/'review-15/final/manifest.json',OUT/'baseline-render15.json')
    print(json.dumps({'claim':str(OUT/'production-claim.json'),'observed_files':len(observed),'model_count':len(prior['records']),'protected':len(prior['protected_models'])},indent=2))
if __name__=='__main__':main()
