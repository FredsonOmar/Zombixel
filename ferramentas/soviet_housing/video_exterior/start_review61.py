"""Reserve one local isolated primary wall-head finish61 after verified canonical60."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PARENT=ROOT/'output/soviet-housing-video-exterior';OUT=PARENT/'review-61';BASE=OUT/'baseline-review60'
OWNER='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    resuming=OUT.exists()
    if resuming:
        assert not (BASE/'snapshot.json').exists() and not (OUT/'candidate').exists(),'Completed review61 exists'
        assert (OUT/'preparation-initial/incident.json').exists()
        assert json.loads((OUT/'production-claim.json').read_text())['owner']==OWNER
    report=json.loads((PARENT/'review-60/final-review-60.json').read_text())
    view=json.loads((PARENT/'review-60/final-refined/manifest-reference60.json').read_text())
    assert json.loads((PARENT/'production-claim.json').read_text())['owner']==OWNER
    for r in report['records']:assert sha(r['model'])==r['model_sha256']
    for p,h in report['protected_models'].items():assert sha(p)==h
    for rel,h in report['source_hashes'].items():assert sha(ROOT/rel)==h,rel
    files=list(Path(__file__).parent.glob('*.py'))+[ROOT/'ferramentas/soviet_housing'/n for n in ('build.py','materials.py','rooftop.py','render.py','pitched_roof.py')]+[ROOT/'ferramentas/build_ak47_classic.py']
    files += [Path(r['model']) for r in report['records']]+[PARENT/'review-60/final-review-60.json',PARENT/'review-60/final-refined/manifest.json',PARENT/'review-60/final-refined/manifest-reference60.json',PARENT/'review-16/camera-fit16-constrained.json']
    files += [Path(v['path']) for r in report['records']+view['records'] for v in r['renders']]
    stop=Path('C:/Projects/regression-automation/state/STOP');assert stop.exists();stop_hash=sha(stop)
    for src in files:assert src.is_file(),src
    OUT.mkdir(exist_ok=resuming);claim={'owner':OWNER,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Only2existingflatfronttrianglesofprimarylintelwallaboveopening receiveanalyticalmattebluegreenfinish. SelectedX6.725..8.275Y2.79..3.25Z4.5, bevelededges/returns/backexcluded. RGB59/103/103agedor63/115/115conserved rough.90metal0noemission/noimages/maps. Preservegeometry/allcornerattributesincludingUV0tile2andUV1wall. Oneaddedmaterial, olddefinitions33imagesexact60. Allothercomponents, doorwaygeometry60/canopy/lamp/camera/lightfixed. Notphysicalmaterialrecoveryorclaimbrightbandresolved.','models':[Path(r['model']).name for r in report['records']],'continuous_refinement_authorized':True,'aesthetic_approval':False,'STOP_sha256':stop_hash}
    if not resuming:(OUT/'production-claim.json').write_text(json.dumps(claim,indent=2),encoding='utf-8')
    else:assert json.loads((OUT/'production-claim.json').read_text())['scope']==claim['scope']
    data={}
    for src in sorted(set(files)):
        rel=src.relative_to(ROOT).as_posix();target=BASE/rel;target.parent.mkdir(parents=True,exist_ok=True);h=sha(src)
        if target.exists():assert sha(target)==h,'Partial snapshot drift: '+rel
        else:shutil.copy2(src,target)
        assert sha(target)==h==sha(src);data[rel]={'snapshot':str(target),'sha256':h}
    (BASE/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8');assert sha(stop)==stop_hash
    print('CLAIM61_OK',len(data),'protected',len(report['protected_models']))
if __name__=='__main__':main()
