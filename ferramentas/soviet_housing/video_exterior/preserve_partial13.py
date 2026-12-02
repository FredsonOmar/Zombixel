"""Preserve this task's first valid but visually flat patch study before refinement."""
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-13'
DEST=OUT/'partial-flat-patches'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not DEST.exists()
assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
paths=list((OUT/'candidate').glob('*.glb'))+list((OUT/'final').glob('*'))+list(OUT.glob('comparacao13-*.jpg'))
paths += [OUT/'boards13.json',OUT/'test-green.log',OUT/'build.log',ROOT/'ferramentas/soviet_housing/video_exterior/patch_finish13.py']
DEST.mkdir();records={}
for src in paths:
    rel=src.relative_to(ROOT) if src.is_relative_to(ROOT/'ferramentas') else src.relative_to(OUT)
    target=DEST/rel;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,target);assert sha(target)==sha(src)
    records[str(src)]={'preserved':str(target),'sha256':sha(src)}
(DEST/'preserved.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print('PRESERVED_FLAT_PATCH_STUDY',len(records))
