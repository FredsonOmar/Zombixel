"""Hash-bound before/after crops of real same-camera jamb-line renders."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-lines-all120';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=OUT/'comparacao-janelas.png';receipt=OUT/'board.json';assert not target.exists() and not receipt.exists();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21);crop=(400,120,880,990);w,h=crop[2]-crop[0],crop[3]-crop[1];gap=20;title=60;footer=48;canvas=Image.new('RGB',(w*2+gap,h+title+footer),(241,239,233));draw=ImageDraw.Draw(canvas);inputs=[]
    for i,case in enumerate(['before','after']):
        m=json.loads((OUT/case/'capture-frente_comum/manifest.json').read_text());assert sha(m['render'])==m['render_sha256']
        with Image.open(m['render']) as im:im.load();assert im.size==(1280,1100);canvas.paste(im.crop(crop).convert('RGB'),(i*(w+gap),title))
        label='Antes — prolongamentos' if i==0 else 'Depois — parede contínua';draw.text((i*(w+gap)+12,14),label,font=font,fill=(30,31,29));inputs.append({'case':case,'source':m['render'],'sha256':m['render_sha256'],'crop':list(crop),'scale':1})
    draw.text((12,h+title+12),'Mesma janela, câmera, iluminação e acabamento.',font=small,fill=(45,45,40));canvas.save(target);meta={'image':str(target),'sha256':sha(target),'dimensions':list(canvas.size),'builder_sha256':sha(__file__),'inputs':inputs}
    with receipt.open('x',encoding='utf-8') as f:json.dump(meta,f,ensure_ascii=False,indent=2)
    print('WINDOW_COMPARISON_READY',target,canvas.size)


if __name__=='__main__':main()
