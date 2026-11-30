"""Publish exact verified15 bytes and honest, unfiltered review boards."""
from pathlib import Path
import json,hashlib,os
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    technical=json.loads((UNIT/'technical.json').read_text());assert technical['passed'] and technical['repeat_identical']
    out=UNIT/'final';assert not out.exists();out.mkdir();models={}
    for name,h in technical['models'].items():
        source=UNIT/'candidate'/(name+'.glb');assert sha(source)==h
        os.link(source,out/(name+'.glb'));models[name]={'path':str(out/(name+'.glb')),'sha256':h}
    with (out/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'models':models,'style_source':'wood13','camera_source':'threshold14','appearance_approval':False,'campaign_integration':False},f,indent=2)
    launcher=ROOT/'Ver secao simetrica.vbs';claim=json.loads((UNIT/'claim.json').read_text());assert sha(launcher)==claim['protected'][str(launcher)]
    (UNIT/'launcher14.vbs').write_bytes(launcher.read_bytes())
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    board=Image.new('RGB',(1040,1160),(236,235,230));draw=ImageDraw.Draw(board);inputs=[]
    pairs=[('Janelas', 'janela-frente',(180,150,825,930)),('Sacadas envidraçadas','sacada-lisa',(65,70,935,940))]
    for row,(title,name,crop) in enumerate(pairs):
        y=10+row*570
        for col,(version,label) in enumerate([('baseline14','Antes'),('candidate15','Madeira pintada — agora')]):
            x=10+col*520;draw.text((x,y),title+' — '+label,font=font,fill=(25,25,25));path=UNIT/version/(name+'.png')
            with Image.open(path) as source:source.load();piece=ImageOps.contain(source.convert('RGB').crop(crop),(500,520),Image.Resampling.LANCZOS)
            board.paste(piece,(x+(500-piece.width)//2,y+34));inputs.append({'path':str(path),'sha256':sha(path),'crop':crop})
    boardpath=UNIT/'caixilhos-antes-depois.png';assert not boardpath.exists();board.save(boardpath)
    sheets={}
    for group in ['generation','doors','shadow-camera']:
        files=sorted((UNIT/group).glob('*.png'));cols=3 if group=='generation' else 2;w=400;h=430;rows=(len(files)+cols-1)//cols
        sheet=Image.new('RGB',(cols*w,rows*h),(236,235,230));d=ImageDraw.Draw(sheet)
        for i,path in enumerate(files):
            with Image.open(path) as im:im.load();piece=ImageOps.contain(im.convert('RGB'),(390,390),Image.Resampling.LANCZOS)
            x=i%cols*w;y=i//cols*h;d.text((x+5,y+5),path.stem,font=small,fill=(20,20,20));sheet.paste(piece,(x+5,y+32))
        target=UNIT/('verificacao-'+group+'.png');sheet.save(target);sheets[group]={'image':str(target),'sha256':sha(target),'sources':{str(p):sha(p) for p in files}}
    with (UNIT/'boards.json').open('x',encoding='utf-8') as f:json.dump({'comparison':{'image':str(boardpath),'sha256':sha(boardpath),'inputs':inputs},'sheets':sheets,'no_repaint_filter_or_relighting':True,'early_candidate_conjunto_is_partial_crop':True,'full_overviews':'generation/mistura-semente-4242.png and shadow-camera/conjunto.png'},f,indent=2)
    print('COHERENT15_PUBLISHED',json.dumps({n:r['sha256'] for n,r in models.items()}))
if __name__=='__main__':main()
