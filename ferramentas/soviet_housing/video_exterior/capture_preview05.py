"""Review05 staged preview, reusing exactly the review04b camera/light harness."""
from pathlib import Path
helper=Path(__file__).with_name('capture_final04.py')
source=helper.read_text()
source=source.replace("OUT=ROOT/'output/soviet-housing-video-exterior/review-04/final'", "OUT=ROOT/'output/soviet-housing-video-exterior/review-05/preview'",1)
needle="source=CORE.read_text().split(\"if __name__=='__main__':\")[0]"
replacement=needle+"\nsource=source.replace(\"ROOT / 'assets/environment_3d/soviet_housing'\", \"ROOT / 'output/soviet-housing-video-exterior/review-05/candidate'\")"
if source.count(needle)!=1: raise RuntimeError('Unexpected adapter')
source=source.replace(needle,replacement,1)
exec(compile(source,str(helper),'exec'),globals())
