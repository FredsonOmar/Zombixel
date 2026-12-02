"""Capture actual review11 staging models with the unchanged review10 cameras/light."""
from pathlib import Path
import hashlib
adapter = Path(__file__).with_name('capture_final10.py')
source = adapter.read_text(encoding='utf-8')
assert source.count("'review-10/final'") == 1
assert source.count("'review-10/candidate'") == 1
source = source.replace("'review-10/final'", "'review-11/final'")
source = source.replace("'review-10/candidate'", "'review-11/candidate'")
exec(compile(source, str(adapter), 'exec'), globals())
manifest['review10_adapter_sha256'] = hashlib.sha256(adapter.read_bytes()).hexdigest()
path.write_text(json.dumps(manifest, indent=2))
