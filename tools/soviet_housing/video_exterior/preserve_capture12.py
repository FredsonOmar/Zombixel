"""Preserve interrupted render evidence before bounded metadata-complete recaptures."""
from pathlib import Path
import hashlib
import json
import shutil
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-12'
archive=OUT/'partial-capture-timeout'
assert not archive.exists()
archive.mkdir()
paths=[OUT/'final/manifest.json',OUT/'capture-video_envelhecido-remaining.log']
paths.extend(OUT/'final'/('video_envelhecido_'+view+'.png') for view in ('full','roof','entrada','sacadas'))
report={}
for path in paths:
    target=archive/path.name;shutil.copy2(path,target)
    h=hashlib.sha256(path.read_bytes()).hexdigest();assert hashlib.sha256(target.read_bytes()).hexdigest()==h
    report[str(path)]={'preserved':str(target),'sha256':h}
(archive/'preserved.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('PRESERVED',len(paths),'interrupted capture files; canonical GLBs unchanged')
