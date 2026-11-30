from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-04'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((OUT/'final/manifest.json').read_text())
snap=json.loads((OUT/'baseline-review03/snapshot.json').read_text())
old=json.loads((OUT/'baseline-review03/output/soviet-housing-video-exterior/review-03/final/manifest.json').read_text())
assert len(snap)==29
for entry in snap.values():assert sha(entry['snapshot'])==entry['sha256']
assert len(manifest['records'])==2
for rec in manifest['records']:
 assert sha(rec['model'])==rec['model_sha256'] and len(rec['renders'])==5
 for v in rec['renders']:
  assert sha(v['path'])==v['sha256']
  im=Image.open(v['path']);im.load()
 oldrec=next(x for x in old['records'] if x['variant']==rec['variant'])
 for view in rec['renders']:
  prior=next(x for x in oldrec['renders'] if x['view']==view['view'])
  for key in ('camera_xyz','target_xyz','lens_mm'):assert prior[key]==view[key]
aged=next(x for x in manifest['records'] if x['variant']=='video_envelhecido')
new=Path(next(v['path'] for v in aged['renders'] if v['view']=='hero_vertical'))
oldpath=OUT/'baseline-review03/output/soviet-housing-video-exterior/review-03/final/video_envelhecido_hero_vertical.png'
assert sha(oldpath)==next(v['sha256'] for r in old['records'] if r['variant']=='video_envelhecido' for v in r['renders'] if v['view']=='hero_vertical')
ref=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
font=ImageFont.truetype('arial.ttf',25)
def board(left,right,titleleft,titleright,name):
 a=Image.open(left).convert('RGB');b=Image.open(right).convert('RGB');assert a.size==b.size==(576,1024)
 result=Image.new('RGB',(1176,1084),'#ece9e2');d=ImageDraw.Draw(result);d.text((8,8),titleleft,font=font,fill='#161616');d.text((600,8),titleright,font=font,fill='#161616');result.paste(a,(8,48));result.paste(b,(592,48));result.save(OUT/name,quality=95)
board(ref,new,'Referência frame 03','Modelo — revisão 04','frame03-para-04.jpg')
board(oldpath,new,'Modelo revisão 03','Modelo revisão 04 — mesma luz','antes03-depois04.jpg')
report={'created':datetime.datetime.now().isoformat(),'scope':'local scripted facade study, not visual approval or engine integration','models':{r['variant']:r['model_sha256'] for r in manifest['records']},'render_manifest_sha256':sha(OUT/'final/manifest.json'),'source_ref_sha256':sha(ref),'boards':{name:sha(OUT/name) for name in ('frame03-para-04.jpg','antes03-depois04.jpg')},'snapshot_files_verified':len(snap),'views':sum(len(r['renders']) for r in manifest['records']),'test_log_sha256':sha(OUT/'test-fidelity04.log'),'rebuild_log_sha256':sha(OUT/'deterministic-rebuild.log'),'limitations':['repair polygons still read as regular frames','glass remains simplified and reflection lacks fidelity','overall facade and context differ','Godot import, gameplay, optimization and aesthetic approval pending'],'method':'local procedural geometry, no video pixels in materials; existing Poly Haven CC0 resources','reference_rights':'unknown; reference only'}
(OUT/'final-review-04.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
