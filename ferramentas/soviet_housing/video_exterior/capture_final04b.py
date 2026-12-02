"""Reimport corrected GLBs with exactly the review04 comparison cameras/light."""
from pathlib import Path
import hashlib
helper=Path(__file__).with_name('capture_final04.py')
source=helper.read_text()
old="OUT=ROOT/'output/soviet-housing-video-exterior/review-04/final'"
if source.count(old)!=1:raise RuntimeError('Review04 capture helper changed')
source=source.replace(old,"OUT=ROOT/'output/soviet-housing-video-exterior/review-04/final-parent'",1)
exec(compile(source,str(helper),'exec'),globals())
# Include the reused adapter as well as this entry point in current evidence.
manifest['reused_adapter_sha256']=hashlib.sha256(helper.read_bytes()).hexdigest()
path.write_text(json.dumps(manifest,indent=2))
