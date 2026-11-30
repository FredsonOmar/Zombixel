"""Publish verified16 variants while reusing the exact old5 and shell15."""
from pathlib import Path
import hashlib,json,os
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    c=json.loads((UNIT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,h in c['protected'].items():assert sha(p)==h,p
    for rel in ['native/native-windows.json','native-clips.json','doors/door-validation.json']:assert json.loads((UNIT/rel).read_text())['passed']
    log=(UNIT/'corrected-resource-GREEN.log').read_text();assert 'WINDOW16_RESOURCE_GREEN' in log and 'Traceback' not in log
    final=UNIT/'final';assert not final.exists();final.mkdir();models={}
    for name,record in c['old_models'].items():
        p=final/(name+'.glb');os.link(record['path'],p);assert sha(p)==record['sha256'];models[name]={'path':str(p),'sha256':sha(p),'unchanged_previous':True}
    for name in ['glazed_slide4','glazed_outward2']:
        source=UNIT/'corrected-a'/(name+'.glb');assert sha(source)==sha(UNIT/'corrected-b'/(name+'.glb'))==sha(UNIT/'inspecao'/(name+'.glb'))
        p=final/(name+'.glb');os.link(source,p);models[name]={'path':str(p),'sha256':sha(p),'unchanged_previous':False}
    assert len(models)==8
    with (final/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'models':models,'seven_balcony_types':True,'main_model_unchanged':True,'human_approval':False,'campaign_integration':False},f,indent=2)
    (UNIT/'launcher15.vbs').write_bytes((ROOT/'Ver secao simetrica.vbs').read_bytes())
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
    board=Image.new('RGB',(1240,1360),(237,236,232));d=ImageDraw.Draw(board);inputs=[]
    for row,(id,title) in enumerate([(5,'4 folhas — 2 fixas e 2 de correr'),(6,'2 folhas — abertura para fora')]):
        y=row*680;d.text((14,y+8),title,font=font,fill=(25,25,25))
        for col,(state,label) in enumerate([('fechada','Fechada'),('aberta','Aberta')]):
            path=UNIT/'presentation'/('%d-%s.png'%(id,state));x=col*620+10
            with Image.open(path) as image:image.load();tile=ImageOps.contain(image.convert('RGB'),(600,600),Image.Resampling.LANCZOS)
            board.paste(tile,(x,y+70));d.text((x,y+43),label,font=small,fill=(35,35,35));inputs.append({'path':str(path),'sha256':sha(path)})
    board.save(UNIT/'novas-janelas-sacadas.png')
    # Keep functional test captures visible separately from clean presentation.
    files=sorted((UNIT/'doors').glob('*.png'));sheet=Image.new('RGB',(1000,1060),(237,236,232));draw=ImageDraw.Draw(sheet)
    for i,path in enumerate(files):
        with Image.open(path) as image:image.load();tile=ImageOps.contain(image.convert('RGB'),(490,490))
        x=i%2*500;y=i//2*530;draw.text((x+5,y+5),path.stem,font=small,fill=(25,25,25));sheet.paste(tile,(x+5,y+32))
    sheet.save(UNIT/'verificacao-portas.png')
    with (UNIT/'board.json').open('x',encoding='utf-8') as f:json.dump({'board':str(UNIT/'novas-janelas-sacadas.png'),'sha256':sha(UNIT/'novas-janelas-sacadas.png'),'inputs':inputs,'no_repainting':True,'UI_hidden_only_in_presentation':True},f,indent=2)
    print('WINDOW16_PUBLISHED',json.dumps({k:v['sha256'] for k,v in models.items()}))
if __name__=='__main__':main()
