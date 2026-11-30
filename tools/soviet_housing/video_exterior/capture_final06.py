"""Review06 candidate capture, preserving the verified review05 presets."""
from pathlib import Path
adapter=Path(__file__).with_name('capture_final05.py')
source=adapter.read_text()
assert source.count('review-05/final')==1 and source.count('review-05/candidate')==1
source=source.replace('review-05/final','review-06/final').replace('review-05/candidate','review-06/candidate')
exec(compile(source,str(adapter),'exec'),globals())
manifest['review05_adapter_sha256']=hashlib.sha256(adapter.read_bytes()).hexdigest()
path.write_text(json.dumps(manifest,indent=2))
