"""Preserve the inspected but visually rejected first22 finish before repair."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-22';DEST=OUT/'partial-speckled'
assert not DEST.exists()
assert not (OUT/'final-review-22.json').exists()
files=[p for p in OUT.iterdir() if p.is_file() and p.suffix in ('.jpg','.log')]
files.extend(OUT/n for n in ('boards22.json','determinism-final22.json'))
source=list(Path(__file__).parent.glob('*22.py'))
for p in files+source:assert p.is_file(),p
DEST.mkdir()
receipt={}
for p in files+source:
    relative=p.relative_to(ROOT);target=DEST/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    a=hashlib.sha256(p.read_bytes()).hexdigest();assert hashlib.sha256(target.read_bytes()).hexdigest()==a
    receipt[relative.as_posix()]=a
for name in ('candidate','final','determinism-rebuild-final22'):
    src=OUT/name;assert src.is_dir()
    for p in src.rglob('*'):
        if p.is_file():receipt[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    shutil.move(str(src),str(DEST/name))
for rel,h in receipt.items():
    p=ROOT/rel
    archived=DEST/rel if (DEST/rel).exists() else DEST/p.relative_to(OUT)
    assert hashlib.sha256(archived.read_bytes()).hexdigest()==h
(DEST/'preservation.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('PRESERVED_SPECKLED22',len(receipt))
