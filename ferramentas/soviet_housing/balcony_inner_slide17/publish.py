"""Publish the inward slider correction, reusing all seven other model files."""
from pathlib import Path
import hashlib,json,os
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    c=json.loads((UNIT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,h in c['protected'].items():assert sha(p)==h,p
    assert sha(UNIT/'candidate/glazed_slide4.glb')==sha(UNIT/'repeat/glazed_slide4.glb')
    for rel in ['native/native-windows.json','native-clips.json','native-depth.json']:assert json.loads((UNIT/rel).read_text())['passed']
    final=UNIT/'final';assert not final.exists();final.mkdir();models={}
    for name,record in c['old_models'].items():
        source=UNIT/'candidate/glazed_slide4.glb' if name=='glazed_slide4' else Path(record['path'])
        os.link(source,final/(name+'.glb'));models[name]={'path':str(final/(name+'.glb')),'sha256':sha(source),'changed':name=='glazed_slide4'}
    assert len(models)==8
    with (final/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'models':models,'balcony_types':7,'only_slider_changed':True,'appearance_approval':False},f,indent=2)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
    board=Image.new('RGB',(1240,700),(237,236,232));d=ImageDraw.Draw(board);inputs=[]
    for i,(name,title) in enumerate([('aberta-fora','Aberta — folhas móveis atrás das fixas'),('detalhe-trilho','Detalhe — trilho pelo lado de dentro')]):
        path=UNIT/'presentation'/(name+'.png')
        with Image.open(path) as im:im.load();piece=ImageOps.contain(im.convert('RGB'),(600,600),Image.Resampling.LANCZOS)
        x=10+i*620;d.text((x,12),title,font=font,fill=(25,25,25));board.paste(piece,(x,54));inputs.append({'path':str(path),'sha256':sha(path)})
    d.text((12,672),'Mesmo caixilho e curso lateral; somente as folhas centrais e seu trilho mudaram de plano.',font=small,fill=(35,35,35))
    board.save(UNIT/'correr-pelo-lado-de-dentro.png')
    with (UNIT/'board.json').open('x',encoding='utf-8') as f:json.dump({'image':str(UNIT/'correr-pelo-lado-de-dentro.png'),'sha256':sha(UNIT/'correr-pelo-lado-de-dentro.png'),'inputs':inputs,'unfiltered_captures_only_resized':True,'obstructed_exploratory_inside_view_not_used':True,'clear_inside_view':'inside-clear/aberta-dentro.png'},f,indent=2)
    print('INNER17_PUBLISHED',models['glazed_slide4']['sha256'])
if __name__=='__main__':main()
