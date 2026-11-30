"""Repair task-owned review12 baseline label; never modify source or snapshot bytes."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-12'
old=OUT/'baseline-review10';new=OUT/'baseline-review11'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
assert old.is_dir() and not new.exists()
data=json.loads((old/'snapshot.json').read_text())
for row in data.values():assert sha(row['snapshot'])==row['sha256']
old.rename(new)
for row in data.values():
    row['snapshot']=str(new/Path(row['snapshot']).relative_to(old))
    assert sha(row['snapshot'])==row['sha256']
(new/'snapshot.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print('BASELINE_LABEL_REPAIRED',len(data),'snapshot payloads verified')
