"""Original soft grime derivative of the hash-verified existing floor albedo.
No photos downloaded. Keep source image and its provenance unchanged.
"""
from pathlib import Path
import hashlib,json,random
from PIL import Image,ImageDraw,ImageFilter,ImageChops
R=Path(__file__).resolve().parents[4]
T=R/'assets/environment_3d/structure_completion_batch/architecture/surfaces'
p=json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
a=next(a for a in p['assets'] if a['asset_id']=='concrete_floor_worn_001')
src=R/a['maps']['diffuse']['path'];digest=hashlib.sha256(src.read_bytes()).hexdigest();assert digest==a['maps']['diffuse']['sha256']
im=Image.open(src).convert('RGB');im.load();w,h=im.size
mask=Image.new('L',im.size,0);draw=ImageDraw.Draw(mask);randomizer=random.Random(83117)
# Broad, sparse, overlapping deposits; no geometric dots or repeated grid.
for i in range(19):
 x=randomizer.uniform(0,w);y=randomizer.uniform(0,h);rx=randomizer.uniform(.025,.15)*w;ry=randomizer.uniform(.015,.09)*h
 draw.ellipse((x-rx,y-ry,x+rx,y+ry),fill=randomizer.randint(18,75))
mask=mask.filter(ImageFilter.GaussianBlur(w*.018))
# Material-consistent mineral grime, visibly soft instead of black decal edges.
tint=Image.new('RGB',im.size,(80,72,53));result=Image.composite(tint,im,mask)
out=T/'hospital_floor_dirty_albedo.png';result.save(out)
record={'source':str(src.relative_to(R)),'source_sha256':digest,'output':str(out.relative_to(R)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'method':'deterministic Pillow blurred mineral discoloration, seed83117; authored derivative, not scan','source_license_record':'assets/residential_quality/PROVENANCE.json'}
(T/'hospital_floor_dirty_albedo.provenance.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print(out)
