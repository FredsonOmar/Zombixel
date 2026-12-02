"""Hash-bound real reference/controlled A-B storefront comparisons."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v15-storefront';OUT=BASE/'boards';FONT='C:/Windows/Fonts/segoeui.ttf'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def tile(path,size,crop=None):
 with Image.open(path) as im:im.load();im=im.convert('RGBA');im=im.crop(crop) if crop else im
 scale=min(size[0]/im.width,size[1]/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);out=Image.new('RGB',size,(35,37,38));out.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2),im);return out

def board(filename,title,items,footnote,size):
 width,height=size;pad=18;head=96;cap=36;footer=90;canvas=Image.new('RGB',(len(items)*width+(len(items)+1)*pad,head+cap+height+footer),(244,242,237));d=ImageDraw.Draw(canvas);titlefont=ImageFont.truetype(FONT,29);font=ImageFont.truetype(FONT,22);small=ImageFont.truetype(FONT,18);d.text((pad,10),title,font=titlefont,fill=(30,35,38));d.text((pad,54),'Capturas reais: A/B com mesma câmera e ambiente; referência com perspectiva própria.',font=small,fill=(69,73,77));inputs=[]
 for i,(path,label,crop) in enumerate(items):
  x=pad+i*(width+pad);d.text((x,head),label,font=font,fill=(30,35,38));canvas.paste(tile(path,(width,height),crop),(x,head+cap));inputs.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'label':label,'crop':crop})
 line='';y=head+cap+height+14
 for word in footnote.split():
  trial=(line+' '+word).strip()
  if line and d.textbbox((0,0),trial,font=small)[2]>canvas.width-2*pad:d.text((pad,y),line,font=small,fill=(69,73,77));y+=28;line=word
  else:line=trial
 d.text((pad,y),line,font=small,fill=(69,73,77));path=OUT/filename;canvas.save(path,quality=95,subsampling=0)
 with Image.open(path) as im:im.load()
 return {'board':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'dimensions':list(canvas.size),'inputs':inputs}
if __name__=='__main__':
 if OUT.exists():raise FileExistsError(OUT)
 OUT.mkdir();ref=ROOT/'references/soviet-grocery-store/user-reference.png';before=BASE/'renders-before';after=BASE/'renders-after';records=[]
 records.append(board('vitrines-referencia-antes-depois.jpg','Vitrines — perfis claros e contorno em camadas',[(ref,'Referência',(970,260,1690,660)),(before/'storefront-front.png','Antes — v14',None),(after/'storefront-front.png','Depois — v15',None)],'O mesmo vidro óptico foi preservado. A/B usam ambiente neutro de inspeção; não foi criado conteúdo interno nem aplicada pintura de reflexos.',(610,400)))
 records.append(board('perfis-antes-depois.jpg','Perfil — comparação na mesma câmera e luz',[(before/'frame-close.png','Antes — v14',None),(after/'frame-close.png','Depois — v15',None)],'Perfis antigos apenas receberam cinza claro; adicionados filetes de seção escalonada e capas centrais apoiadas. Dimensões artísticas, não seção mecânica recuperada.',(780,539)))
 records.append(board('conjunto-referencia-antes-depois.jpg','Mercearia — conjunto preservado',[(ref,'Referência original',None),(before/'exterior-context.png','v14 — mesma luz',(45,181,960,611)),(after/'exterior-context.png','v15 — mesma luz',(45,181,960,611))],'A alteração do modelo fica nas três vitrines. Interior branco, letreiro, entrada, pintura externa e exclusão do tubo/luminária preservados.',(610,360)))
 records.append(board('ambiente-diagnostico.jpg','Diagnóstico separado — somente o ambiente mudou',[(BASE/'presentation-test-c/original-world.png','v14 — ambiente antigo',None),(BASE/'presentation-test-c/neutral-overcast-world.png','v14 — céu neutro',None)],'Mesmo modelo v14 nos dois quadros. Esta é uma comparação de apresentação: mudança do céu, sem nova luz interna, alteração do vidro ou remoção de parede.',(780,546)))
 manifest={'model_sha256':sha(BASE/'candidate-a/soviet_grocery_store_v15.glb'),'baseline_sha256':sha(ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.glb'),'boards':records,'human_visual_acceptance':'pending','presentation':'Actual desaturated procedural multiple-scattering sky in renderer only, same before/after. Browser retains its separate existing inspection lighting.'};(OUT/'board-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(manifest,ensure_ascii=False))
