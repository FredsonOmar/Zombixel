"""Publish one verified lower-infill study, preserve other variants and receipt."""
from pathlib import Path
import hashlib,json,os
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    c=json.loads((UNIT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,h in c['protected'].items():assert sha(p)==h,p
    for rel in ['native/native-windows.json','native-depth.json','native-clips.json']:assert json.loads((UNIT/rel).read_text())['passed']
    final=UNIT/'final';assert not final.exists();final.mkdir();models={}
    for name,r in c['old_models'].items():
        path=UNIT/'candidate/glazed_slide4.glb' if name=='glazed_slide4' else Path(r['path'])
        if name=='glazed_slide4':assert sha(path)==sha(UNIT/'repeat/glazed_slide4.glb')
        os.link(path,final/(name+'.glb'));models[name]={'path':str(final/(name+'.glb')),'sha256':sha(path),'changed':name=='glazed_slide4'}
    with (final/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'models':models,'first_review_variant':'glazed_slide4','other6_variants_unchanged':True,'variant_count':7,'appearance_approval':False},f,indent=2)
    board=Image.new('RGB',(1240,1350),(237,236,232));d=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18);inputs=[]
    for row,(name,crop) in enumerate([('sacada-fechada',(100,125,875,900)),('quina-esquerda',(150,140,850,840))]):
        for col,(folder,label) in enumerate([('baseline17','Antes — painel liso'),('review','Agora — madeira horizontal')]):
            path=UNIT/folder/(name+'.png');x=10+col*620;y=8+row*670
            with Image.open(path) as im:im.load();piece=ImageOps.contain(im.convert('RGB').crop(crop),(600,600),Image.Resampling.LANCZOS)
            d.text((x,y),label,font=font,fill=(25,25,25));board.paste(piece,(x,y+40));inputs.append({'path':str(path),'sha256':sha(path),'crop':crop})
    d.text((12,1322),'Primeiro exemplar: sacada de 4 folhas. Restante das variantes preservado.',font=small,fill=(30,30,30));board.save(UNIT/'madeira-horizontal-antes-depois.png')
    files=sorted((UNIT/'native').glob('*.png'));sheet=Image.new('RGB',(1500,1060),(237,236,232));draw=ImageDraw.Draw(sheet)
    for i,path in enumerate(files):
        with Image.open(path) as im:im.load();tile=ImageOps.contain(im.convert('RGB'),(490,490))
        x=i%3*500;y=i//3*530;draw.text((x+5,y+5),path.stem,font=small,fill=(25,25,25));sheet.paste(tile,(x+5,y+30))
    sheet.save(UNIT/'verificacao-nativa.png')
    with (UNIT/'board.json').open('x',encoding='utf-8') as f:json.dump({'image':str(UNIT/'madeira-horizontal-antes-depois.png'),'sha256':sha(UNIT/'madeira-horizontal-antes-depois.png'),'inputs':inputs,'same_camera_light_model_except_lower_infill':True,'no_repaint_filters':True},f,indent=2)
    print('PANELS18_PUBLISHED',models['glazed_slide4']['sha256'])
if __name__=='__main__':main()
