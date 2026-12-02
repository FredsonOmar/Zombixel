"""Review10 staging capture using the unchanged review09 adapter and presets."""
from pathlib import Path
import hashlib
adapter = Path(__file__).with_name('capture_final09.py')
source = adapter.read_text(encoding='utf-8')
assert source.count('review-09/final') == 1 and source.count('review-09/candidate') == 1
source = source.replace('review-09/final', 'review-10/final').replace('review-09/candidate', 'review-10/candidate')
exec(compile(source, str(adapter), 'exec'), globals())
manifest['review09_adapter_sha256'] = hashlib.sha256(adapter.read_bytes()).hexdigest()
path.write_text(json.dumps(manifest, indent=2))
