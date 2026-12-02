"""Compare the real reference, current baseline and exterior-finish derivative."""
from pathlib import Path
import hashlib,json,textwrap
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v13-exterior-finish';OUT=BASE/'boards-b'
FONT='C:/Windows/Fonts/segoeui.ttf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def font(n):return ImageFont.truetype(FONT,n)
def fit(path,size,crop=None):
 with Image.open(path) as source:source.load();image=source.convert('RGBA');image=image.crop(crop) if crop else image
 ratio=min(size[0]/image.width,size[1]/image.height);image=image.resize((round(image.width*ratio),round(image.height*ratio)),Image.Resampling.LANCZOS)
 tile=Image.new('RGB',size,(24,27,28));tile.paste(image,((size[0]-image.width)//2,(size[1]-image.height)//2),image);return tile

def draw_wrapped(draw,text,xy,f,width,colour):
 x,y=xy;line=''
 for word in text.split():
  trial=(line+' '+word).strip()
  if line and draw.textbbox((0,0),trial,font=f)[2]>width:
   draw.text((x,y),line,font=f,fill=colour);y+=draw.textbbox((0,0),line,font=f)[3]+8;line=word
  else:line=trial
 if line:draw.text((x,y),line,font=f,fill=colour)

def main():
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir();before=BASE/'renders-before-b-focus';after=BASE/'renders-after-b-focus';ref=ROOT/'references/soviet-grocery-store/user-reference.png';records=[]
 # One union alpha crop on both controls preserves the whole model at equal scale.
 boxes=[]
 for p in (before/'exterior-context.png',after/'exterior-context.png'):
  with Image.open(p) as image:image.load();boxes.append(image.getchannel('A').getbbox())
 crop=(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
 pad=18;tw,th=600,340;header=90;caption=44;footer=92
 board=Image.new('RGB',(3*tw+4*pad,header+caption+th+footer),(243,241,236));d=ImageDraw.Draw(board);d.text((pad,12),'Mercearia — refinamento do acabamento externo',font=font(31),fill=(31,35,38));d.text((pad,55),'A referência tem perspectiva própria; v12 e v13 mantêm a mesma câmera, luz e geometria.',font=font(19),fill=(69,73,76))
 inputs=[(ref,'Referência original',None),(before/'exterior-context.png','Antes — v12',crop),(after/'exterior-context.png','Depois — v13',crop)]
 sources=[]
 for i,(path,label,area) in enumerate(inputs):
  x=pad+i*(tw+pad);d.text((x,header),label,font=font(24),fill=(31,35,38));board.paste(fit(path,(tw,th),area),(x,header+caption));sources.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'label':label,'crop':area})
 draw_wrapped(d,'Menos descascado espalhado nas áreas altas; perdas de pintura mais agrupadas na faixa inferior e junto à entrada. Proposta artística, não simulação física de dano.',(pad,header+caption+th+18),font(19),board.width-2*pad,(69,73,76))
 path=OUT/'exterior-referencia-antes-depois.jpg';board.save(path,quality=95,subsampling=0);records.append({'board':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'inputs':sources})
 tw,th=780,539;header=80;caption=44;footer=78;detail=Image.new('RGB',(2*tw+3*pad,header+caption+th+footer),(243,241,236));d=ImageDraw.Draw(detail);d.text((pad,14),'Entrada e base — mesma câmera e luz',font=font(30),fill=(31,35,38));sources=[]
 for i,(path,label) in enumerate(((before/'base-close.png','Antes — v12'),(after/'base-close.png','Depois — v13'))):
  x=pad+i*(tw+pad);d.text((x,header),label,font=font(24),fill=(31,35,38));detail.paste(fit(path,(tw,th)),(x,header+caption));sources.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'label':label})
 draw_wrapped(d,'Alterado o mapa de cor externo; normal, rugosidade, ferragens, vidro e formato do prédio preservados.',(pad,header+caption+th+16),font(19),detail.width-2*pad,(69,73,76))
 path=OUT/'exterior-base-antes-depois.jpg';detail.save(path,quality=95,subsampling=0);records.append({'board':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'inputs':sources})
 for item in records:
  with Image.open(ROOT/item['board']) as image:image.load();item['dimensions']=list(image.size)
 manifest={'model_sha256':sha(BASE/'candidate-b/soviet_grocery_store_v13.glb'),'before_sha256':sha(ROOT/'output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.glb'),'boards':records,'comparison':'Same native camera/lights/resolution for before/after; reference is unchanged and not perspective matched. Alpha composited on same neutral dark presentation background, no recoloring.'};(OUT/'board-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
if __name__=='__main__':main()
