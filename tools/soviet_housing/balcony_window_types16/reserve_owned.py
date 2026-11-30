"""Reserve two additional local window variants, preserving previous assets."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
OLD=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not UNIT.exists()
    assert shutil.disk_usage(ROOT).free>2_000_000_000
    previous=json.loads((OLD/'claim.json').read_text());protected={}
    launcher=ROOT/'Ver secao simetrica.vbs'
    for p,h in previous['protected'].items():
        if Path(p)==launcher:continue
        assert sha(p)==h,p
        protected[p]=h
    for p in [launcher,OLD/'delivery.json',OLD/'final/manifest.json',OLD/'inspecao/inspection_free.gd',*sorted((OLD/'final').glob('*.glb'))]:protected[str(p)]=sha(p)
    source=OLD/'final/glazed_smooth.glb'
    claim={'owner':'soviet-housing-conversation-video-exterior','unit':'balcony-window-types16','source_variant':str(source),'source_sha256':sha(source),'source_viewer':str(OLD/'inspecao'),'old_models':{p.stem:{'path':str(p),'sha256':sha(p)} for p in sorted((OLD/'final').glob('*.glb'))},'protected':protected,'scope':'Add four leaves with fixed sides and sliding centre, and two outward-swing leaves. Preserve previous models, lower panels, side windows and outer perimeter. Local authoring, no paid generation or campaign.','appearance_approval':False}
    UNIT.mkdir()
    with (UNIT/'claim.json').open('x',encoding='utf-8') as f:json.dump(claim,f,indent=2)
    failed=Path(__file__).with_name('reserve.py')
    if failed.exists():failed.rename(UNIT/'failed-reserve-source.txt')
    print('WINDOW16_RESERVED',source)
if __name__=='__main__':main()
