"""Unfiltered fixed-camera soleira A/B; crop/rescale only."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    target=UNIT/'soleira-antes-depois.png';assert not target.exists()
    pairs=[('Antes — serrilhado',UNIT/'diagnostic/baseline13.png'),('Agora — sombras mantidas',UNIT/'captures/porta-obliqua.png')]
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    crop=(300,600,650,905)
    image=Image.new('RGB',(1090,560),(236,235,230));draw=ImageDraw.Draw(image)
    inputs=[]
    for i,(label,path) in enumerate(pairs):
        with Image.open(path) as source:
            source.load();assert source.size==(1000,1000)
            piece=source.convert('RGB').crop(crop).resize((525,458),Image.Resampling.LANCZOS)
        x=10+i*545
        draw.text((x,12),label,font=font,fill=(30,30,30))
        image.paste(piece,(x,48));inputs.append({'path':str(path),'sha256':sha(path),'crop':crop,'display_size':[525,458]})
    draw.text((10,522),'Mesmo modelo, câmera, materiais e luz. Correção apenas no alcance da câmera de inspeção.',font=small,fill=(40,40,40))
    image.save(target)
    (UNIT/'board.json').write_text(json.dumps({'image':str(target),'sha256':sha(target),'inputs':inputs,'no_repainting_or_filter':True},indent=2),encoding='utf-8')
    # All remaining native door views in one readable inspection sheet.
    paths=sorted((UNIT/'doors').glob('*.png'))
    sheet=Image.new('RGB',(1200,1260),(236,235,230));d=ImageDraw.Draw(sheet)
    for i,path in enumerate(paths):
        with Image.open(path) as source:source.load();piece=source.convert('RGB');piece.thumbnail((590,590))
        x=(i%2)*600;y=(i//2)*630
        sheet.paste(piece,(x,y+30));d.text((x+8,y+5),path.stem,font=small,fill=(20,20,20))
    sheet.save(UNIT/'verificacao-portas.png')
    print('BOARD_READY',target)
if __name__=='__main__':main()
