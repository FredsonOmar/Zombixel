"""Review50 capture via review12 adapter; only 1-2 views per Mixar process."""
import hashlib
import os
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-50'
variant = os.environ.get('REVIEW03_VARIANT', '')
views = os.environ.get('REVIEW03_VIEWS', '').split(',')
if variant not in ('video_conservado', 'video_envelhecido') or not 1 <= len(views) <= 2 or len(set(views)) != len(views) or not set(views) <= {'full', 'roof', 'entrada', 'sacadas', 'hero_vertical'}:
    raise ValueError('Specify one variant and 1-2 distinct REVIEW03_VIEWS')
model = OUT / 'candidate-corrected' / ('bloco_baixo_' + variant + '.glb')
def fingerprint():
    before = model.stat()
    digest = hashlib.sha256(model.read_bytes()).hexdigest()
    after = model.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError('Candidate changed while hashing')
    return (after.st_size, after.st_mtime_ns, digest)
first = fingerprint()
time.sleep(3)
if first != fingerprint() or first[0] == 0:
    raise RuntimeError('Candidate not stable')
adapter = Path(__file__).with_name('capture_final12.py')
source = adapter.read_text(encoding='utf-8')
assert source.count("'review-12/final'") == 1 and source.count("'review-12/candidate'") == 1
source = source.replace("'review-12/final'", "'review-50/final-corrected'").replace("'review-12/candidate'", "'review-50/candidate-corrected'")
exec(compile(source, str(adapter), 'exec'), globals())
if first != fingerprint():
    raise RuntimeError('Candidate changed during capture; discard this evidence')
manifest['review12_adapter_sha256'] = hashlib.sha256(adapter.read_bytes()).hexdigest()
manifest['review50_adapter_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
path.write_text(json.dumps(manifest, indent=2))
