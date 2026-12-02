"""Archive the first21 band with abrupt termination before continuity repair."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-21';D=OUT/'partial-abrupt-band';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not D.exists();assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    files=list((OUT/'candidate').glob('*'))+list((OUT/'final').glob('*'))+[OUT/n for n in ('build.log','test-final.log','reference-aged.log','reference-preserved.log')]+[ROOT/'ferramentas/soviet_housing/video_exterior'/n for n in ('build.py','test_fidelity21.py')]
    rows={}
    for p in files:
        if not p.is_file():continue
        dest=D/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);h=sha(p);shutil.copy2(p,dest);assert sha(dest)==h==sha(p);rows[str(p)]={'snapshot':str(dest),'sha256':h}
    (D/'snapshot.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    for n in ('candidate','final'):shutil.move(str(OUT/n),str(D/('owned-first-'+n)))
    (D/'REASON.md').write_text('First21 technically valid but taller paint ends abruptly at primary-group boundary. Preserve it, extend paint continuity only onto neighboring bay9/13 wall piers and below window sills, not across apertures. Scope supplement records extension, actual measurements still artistic.\n',encoding='utf-8')
    print('PRESERVED_ABRUPT21',len(rows))
if __name__=='__main__':main()
