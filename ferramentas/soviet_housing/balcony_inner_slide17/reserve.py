"""Reserve slider depth correction only; preserve seven-type library history."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
OLD=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not UNIT.exists();assert shutil.disk_usage(ROOT).free>2_000_000_000
    old=json.loads((OLD/'claim.json').read_text());launcher=ROOT/'Ver secao simetrica.vbs';protected={}
    for p,h in old['protected'].items():
        if Path(p)==launcher:continue
        assert sha(p)==h,p;protected[p]=h
    models=json.loads((OLD/'final/manifest.json').read_text())['models']
    for p in [launcher,OLD/'delivery.json',OLD/'final/manifest.json',*[Path(r['path']) for r in models.values()]]:protected[str(p)]=sha(p)
    source=Path(models['glazed_slide4']['path'])
    claim={'unit':'balcony-inner-slide17','owner':'soviet-housing-conversation-video-exterior','source_variant':str(source),'source_sha256':sha(source),'source_viewer':str(OLD/'inspecao'),'old_models':models,'protected':protected,'scope':'Only move the two sliding centre leaves and their own top/bottom track toward balcony interior. Keep lateral course, fixed outer leaves, materials, meshes, all other seven model files and controls unchanged. Correct embedded translation clip as well as rest pose.','appearance_approval':False,'campaign_integration':False}
    UNIT.mkdir()
    with (UNIT/'claim.json').open('x',encoding='utf-8') as f:json.dump(claim,f,indent=2)
    with (UNIT/'contract.json').open('x',encoding='utf-8') as f:json.dump({'moving_nodes':['Win16SlideLeft','Win16SlideRight'],'track_nodes':['Win16TrackBottomOuter','Win16TrackTopOuter'],'delta_z':-.120,'expected_moving_z':[5.244,5.272],'expected_fixed_z':[5.304,5.332],'lateral_course':[-.520,.520],'poses':91,'artistic_dimensions_not_historical_measurement':True},f,indent=2)
    (UNIT/'launcher16.vbs').write_bytes(launcher.read_bytes())
    print('INNER17_RESERVED')
if __name__=='__main__':main()
