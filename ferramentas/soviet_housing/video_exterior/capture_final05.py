"""Review05 candidate inspection; same light/cameras as 04b, no scene substitution."""
from pathlib import Path
import hashlib
helper=Path(__file__).with_name('capture_final04.py')
source=helper.read_text()
a="OUT=ROOT/'output/soviet-housing-video-exterior/review-04/final'"
assert source.count(a)==1
source=source.replace(a,"OUT=ROOT/'output/soviet-housing-video-exterior/review-05/final'",1)
needle='source=CORE.read_text().split("if __name__==\'__main__\':")[0]'
assert source.count(needle)==1
source=source.replace(needle,needle+"\nsource=source.replace(\"ROOT / 'assets/environment_3d/soviet_housing'\", \"ROOT / 'output/soviet-housing-video-exterior/review-05/candidate'\")",1)
exec(compile(source,str(helper),'exec'),globals())
manifest['reused_adapter_sha256']=hashlib.sha256(helper.read_bytes()).hexdigest()
path.write_text(json.dumps(manifest,indent=2))
