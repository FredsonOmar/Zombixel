"""Archive rejected repairedlintel opacity54; restore only build and headrepair producers.

No canonical model writes; restoration requires exact current-attempt hashes.
"""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-54'
BASE=OUT/'baseline-review53'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    archive=OUT/'rejected-source54';receipt=OUT/'rejected-source54.json'
    if archive.exists() or receipt.exists():raise RuntimeError('Immutable rejected-source archive exists')
    old=json.loads((OUT.parent/'review-53/final-review-53.json').read_text())
    snapshot=json.loads((BASE/'snapshot.json').read_text())
    changed=('ferramentas/soviet_housing/video_exterior/build.py','ferramentas/soviet_housing/video_exterior/head_repair34.py')
    for row in old['records']:assert sha(row['model'])==row['model_sha256']
    for p,h in old['protected_models'].items():assert sha(p)==h
    for rel,h in old['source_hashes'].items():
        if rel not in changed:assert sha(ROOT/rel)==h,rel
    for row in snapshot.values():assert sha(row['snapshot'])==row['sha256']
    files=list(Path(__file__).parent.glob('*.py'))
    files.extend(ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py'))
    files.append(ROOT/'ferramentas/build_ak47_classic.py')
    sources={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=archive/rel
        target.parent.mkdir(parents=True,exist_ok=True);h=sha(src);shutil.copy2(src,target)
        assert sha(target)==h==sha(src);sources[rel]={'path':str(target),'sha256':h}
    data={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'rejected54 recipe, historical not active','sources':sources,'canonical_revision':53,'changed_producers':list(changed),'reason':'Loweringonlyheadrepair34contributionmakesmarkfainterbutdoesnotresolveflatpaintedplateappearance. Differenceinsufficientunderfixedcamera/light, otherunderlyingrepairfieldsandnormalresponseunresolved. No fullrenderbatch/rebuild/publication54.'}
    with receipt.open('x',encoding='utf-8') as f:json.dump(data,f,indent=2)
    for rel in changed:
        assert sha(ROOT/rel)==sources[rel]['sha256'],'Concurrent producer drift'
        prior=snapshot[rel];assert sha(prior['snapshot'])==prior['sha256']==old['source_hashes'][rel]
        shutil.copy2(prior['snapshot'],ROOT/rel)
        assert sha(ROOT/rel)==prior['sha256']
    for rel,h in old['source_hashes'].items():assert sha(ROOT/rel)==h,rel
    assert Path('C:/Projects/regression-automation/state/STOP').exists()
    print('REJECTED54_ARCHIVED_RESTORED53',len(sources),'sourcefiles',len(snapshot),'snapshots')

if __name__=='__main__':main()
