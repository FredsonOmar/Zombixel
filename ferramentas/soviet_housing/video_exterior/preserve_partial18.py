"""Preserve first overly thick canopy18 before its scoped correction."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-18';DEST=OUT/'partial-thick-canopy';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not DEST.exists();assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    files=list((OUT/'candidate').glob('*'))+list((OUT/'final').glob('*'))+[OUT/n for n in ('build.log','test-final.log','reference-aged.log','capture-aged.log')]+[ROOT/'ferramentas/soviet_housing/video_exterior'/n for n in ('build.py','canopy18.py','test_fidelity18.py','capture_final18.py','render_reference18.py')]
    records={}
    for p in sorted(set(files)):
        if not p.is_file():continue
        dest=DEST/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);h=sha(p);shutil.copy2(p,dest);assert sha(dest)==h==sha(p);records[str(p)]={'snapshot':str(dest),'sha256':h}
    (DEST/'snapshot.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    (DEST/'REASON.md').write_text('First canopy18 technically valid but0.335-unit front fascia reads as a thick box. Preserve candidate, source, tests and renders before reducing ONLY canopy rise/edge thickness. Not user appearance approval.\n',encoding='utf-8')
    print('PRESERVED_THICK18',len(records))
if __name__=='__main__':main()
