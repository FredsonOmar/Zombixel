"""Read-only source annotation identifying the requested material close-up."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'references/commercial_office_tower/revision-10-direction/8ff99f8c_Gemini_Generated_Image117.jpeg'
OUT=ROOT/'output/commercial-office-tower/reference-finish-clarification'

def main():
    before=hashlib.sha256(SOURCE.read_bytes()).hexdigest();original=Image.open(SOURCE).convert('RGB');original.load()
    OUT.mkdir(exist_ok=False)
    image=Image.new('RGB',(1860,1110),'#edf1f3');draw=ImageDraw.Draw(image)
    title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',30)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    draw.text((22,18),'É esta parte cinza que preciso ver de perto',font=title,fill='#233d48')
    draw.text((22,61),'1  Pilar vertical       2  Friso horizontal entre pavimentos',font=font,fill='#233d48')
    image.paste(original,(20,120))
    orange='#ed6b22';cyan='#007da8'
    pillar=[(617,591),(633,591),(633,750),(617,750)]
    trim=[(530,688),(614,667),(614,684),(530,706)]
    def outline(points,color,offset=(0,0),scale=1,width=4):
        q=[(round(offset[0]+x*scale),round(offset[1]+y*scale)) for x,y in points]
        draw.line(q+[q[0]],fill=color,width=width,joint='curve')
    outline(pillar,orange,(20,120));outline(trim,cyan,(20,120))
    draw.line([(717,736),(650,761)],fill=orange,width=4)
    draw.line([(450,821),(558,815)],fill=cyan,width=4)
    def badge(x,y,label,color):
        draw.ellipse((x-21,y-21,x+21,y+21),fill=color,outline='white',width=2)
        bbox=draw.textbbox((0,0),label,font=font);draw.text((x-(bbox[2]-bbox[0])/2,y-16),label,font=font,fill='white')
    badge(717,736,'1',orange);badge(450,821,'2',cyan)
    crop=(480,575,670,795);zoom=original.crop(crop).resize((570,660),Image.Resampling.NEAREST)
    image.paste(zoom,(1250,175))
    def local(points):return [(x-crop[0],y-crop[1]) for x,y in points]
    outline(local(pillar),orange,(1250,175),3,6);outline(local(trim),cyan,(1250,175),3,6)
    badge(1785,370,'1',orange);badge(1365,600,'2',cyan)
    draw.text((1250,126),'Detalhe localizado na referência',font=font,fill='#233d48')
    draw.text((1250,865),'Ampliação apenas para localizar a área.',font=small,fill='#465e69')
    draw.text((1250,897),'Ela não recupera detalhes do original.',font=small,fill='#465e69')
    draw.text((1250,946),'Quero confirmar o acabamento cinza:',font=small,fill='#233d48')
    draw.text((1250,978),'superfície lisa, grão e marcas visíveis.',font=small,fill='#233d48')
    draw.text((22,1050),'Não é o vidro, a marquise nem a faixa de grelhas excluída. Modelo 3D inalterado.',font=font,fill='#233d48')
    target=OUT/'Area para close - pilares e frisos.png';image.save(target);Image.open(target).load()
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==before
    (OUT/'annotation.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':before,'output':str(target),'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'source_region':crop,'markers':{'1':pillar,'2':trim},'purpose':'locate requested close-up, not material evidence or model correction'},ensure_ascii=False,indent=2),encoding='utf8')
    print(target)
if __name__=='__main__':main()
