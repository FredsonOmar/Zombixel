"""Make provisional 04b/05 and reference/05 evidence boards from real pixels."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[3]
out=ROOT/'output/soviet-housing-video-exterior/review-05/preview'
paths=[ROOT/'output/soviet-housing-video-exterior/review-04/final-parent/video_envelhecido_hero_vertical.png',out/'video_envelhecido_hero_vertical.png',ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png']
ims=[]
for p in paths:
 im=Image.open(p).convert('RGB'); im.load(); assert im.size==(576,1024);ims.append(im)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
for name,left,text in [('comparacao04b-05.jpg',ims[0],'04b ANTES | CAMERA/LUZ IGUAIS'),('referencia-05.jpg',ims[2],'QUADRO 03 | PERSPECTIVA NAO CALIBRADA')]:
 board=Image.new('RGB',(1152,1074),'white');d=ImageDraw.Draw(board);d.text((10,10),text,font=font,fill='black');d.text((586,10),'05 CANDIDATO | SEM APROVACAO',font=font,fill='black');board.paste(left,(0,50));board.paste(ims[1],(576,50));board.save(out/name,quality=95)
 print(out/name)
