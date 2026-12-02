"""Reserve the first horizontal timber infill study on the current sliding variant."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
OLD=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not UNIT.exists();assert shutil.disk_usage(ROOT).free>1_500_000_000
    prior=json.loads((OLD/'claim.json').read_text());launcher=ROOT/'Ver secao simetrica.vbs';protected={}
    for p,h in prior['protected'].items():
        if Path(p)==launcher:continue
        assert sha(p)==h,p;protected[p]=h
    models=json.loads((OLD/'final/manifest.json').read_text())['models']
    for p in [launcher,OLD/'delivery.json',OLD/'user-approval.json',*[Path(v['path']) for v in models.values()]]:protected[str(p)]=sha(p)
    UNIT.mkdir()
    references=[]
    for label,path in [('panel','C:/Users/Freds/AppData/Local/hermes/cache/documents/native-inputs/8f7e2f475a20525aee25ddae779c78e6f5eb8071aa3a84657d8644278e22282d/dashboard_20261114_151027_6a1fa301_image_da43ae.png'),('corner','C:/Users/Freds/AppData/Local/hermes/cache/documents/native-inputs/74fd6eea3ebdb8ec41f9c9659ac944006f54a30e5e558e8c294b8ef8a876623e/dashboard_20261114_152254_8def893f_image_e68f90.png')]:
        p=Path(path);target=UNIT/('reference-'+label+'.png');target.write_bytes(p.read_bytes());assert sha(target)==sha(p);references.append({'source':path,'preserved':str(target),'sha256':sha(p)})
    claim={'unit':'balcony-horizontal-panels18','owner':'soviet-housing-conversation-video-exterior','source_variant':models['glazed_slide4']['path'],'source_sha256':models['glazed_slide4']['sha256'],'source_viewer':str(OLD/'inspecao'),'old_models':models,'protected':protected,'references':references,'scope':'First review on glazed_slide4 only: replace three lower white panels by horizontal broad wooden boards, less worn own finish, continuous lower frame meeting existing upper corners and bottom slab datum. Preserve all upper window geometry, approved inner track, animations, shell and other6 balcony variants. No new random variant count or campaign.','appearance_approval':False}
    with (UNIT/'claim.json').open('x',encoding='utf-8') as f:json.dump(claim,f,indent=2,ensure_ascii=False)
    (UNIT/'launcher17.vbs').write_bytes(launcher.read_bytes())
    print('PANELS18_RESERVED')
if __name__=='__main__':main()
