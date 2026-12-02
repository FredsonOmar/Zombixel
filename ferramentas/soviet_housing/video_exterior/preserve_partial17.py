"""Preserve the first speckled17 candidate/evidence before bounded refinement."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-17';DEST=OUT/'partial-speckled';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert not DEST.exists();assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    files=list((OUT/'candidate').glob('*'))+list((OUT/'final').glob('*'))+list((OUT/'determinism-rebuild17').glob('*'))
    files += [OUT/n for n in ('build.log','test-final.log','determinism-final17.json','determinism-rebuild17.log','determinism-run.log','reference-aged.log','capture-aged.log')]
    files += [ROOT/'ferramentas/soviet_housing/video_exterior'/n for n in ('build.py','entry_finish17.py','macro_fields.py','render_reference17.py','test_fidelity17.py','capture_final17.py','determinism17.py')]
    records={}
    for p in sorted(set(files)):
        if not p.is_file():continue
        dest=DEST/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);value=sha(p);shutil.copy2(p,dest);assert sha(dest)==value==sha(p);records[str(p)]={'snapshot':str(dest),'sha256':value}
    (DEST/'snapshot.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    # The determinism target must remain fresh. Rename the verified owned tree
    # inside the archive rather than deleting any historical files.
    rebuild=OUT/'determinism-rebuild17';renamed=DEST/'owned-first-rebuild';assert not renamed.exists();shutil.move(str(rebuild),str(renamed))
    (DEST/'REASON.md').write_text('First17 is technically valid but primary right loss reads as one concentrated speckled island. Preserve exact source/model/render/test/recipe before softening contrast and breaking its footprint. Not user approval. Rebuild tree moved here to allow fresh deterministic repeat.\n',encoding='utf-8')
    print('PRESERVED_SPECKLED17',len(records))
if __name__=='__main__':main()
