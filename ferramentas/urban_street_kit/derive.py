"""Color-calibrated derivatives; preserve original source PBR maps."""
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance
import hashlib, json
R=Path(__file__).resolve().parents[2]; out=R/'assets/environment_3d/urban_street_kit/derived'; out.mkdir(parents=True,exist_ok=True)
records=[]
for name,source,contrast in [('asphalt_gray','asphalt_03/asphalt_03_diff_1k.jpg',.85),('concrete_soft','dirty_concrete/dirty_concrete_diff_1k.jpg',.38)]:
 p=R/'assets/residential_quality/textures'/source; im=Image.open(p).convert('RGB'); im=ImageOps.grayscale(im); im=ImageEnhance.Contrast(im).enhance(contrast); im=im.convert('RGB'); target=out/(name+'.png'); im.save(target)
 records.append({'source':str(p.relative_to(R)).replace('\\','/'),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'derivative':str(target.relative_to(R)).replace('\\','/'),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'operation':f'grayscale, contrast {contrast}; originals preserved'})
(out/'provenance.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
