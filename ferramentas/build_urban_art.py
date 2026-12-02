"""Reproducible original pixel textures/props for the urban test block.
Run with Python + Pillow. All coordinates are native sprite pixels, no blur.
"""
from pathlib import Path
import random
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / 'assets' / 'urban'
OUT.mkdir(parents=True, exist_ok=True)
r = random.Random(43)
FONT = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 12)
SMALL = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 8)

def save(im, name):
    im.save(OUT / (name + '.png'))

def grit(im, box, base, n, spread=12):
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = r.randrange(box[0], box[2]), r.randrange(box[1], box[3])
        v = r.randint(-spread, spread)
        c = tuple(max(0, min(255, k + v)) for k in base)
        d.line((x, y, x + r.randrange(1, 4), y), fill=c)

# Asphalt, sidewalk and two distinct building facades share a consistent scale.
im = Image.new('RGB', (1152, 800), '#555452')
d = ImageDraw.Draw(im)
for y in range(800):
    for x in range(1152):
        n = r.choice((-8, -5, -2, 0, 0, 2, 4, 6))
        im.putpixel((x, y), (79+n, 78+n, 73+n))
# Asphalt patches use irregular polygon boundaries, not a repeated dot grid.
for _ in range(160):
    x,y = r.randrange(1152),r.randrange(350,800)
    w,h = r.randrange(10,65),r.randrange(5,24)
    d.polygon([(x-w,y),(x-w//2,y-h),(x+w//2,y-h//2),(x+w,y+3),(x+w//3,y+h),(x-w//2,y+h//2)], fill=r.choice(['#50504b','#53524d','#494a46','#585650']))
grit(im,(0,350,1152,800),(81,80,74),28000,12)
# Fracture network: branching, dark core and a light eroded edge.
for _ in range(340):
    x,y=r.randrange(1152),r.randrange(350,800)
    points=[(x,y)]
    for j in range(r.randrange(3,10)):
        x+=r.randrange(-7,8); y+=r.randrange(2,8); points.append((x,y))
    d.line([(a+1,b) for a,b in points], fill='#68645b')
    d.line(points,fill='#383b37')
    if r.random()<0.6:
        a,b=points[len(points)//2]; d.line((a,b,a-9,b+2,a-14,b+10),fill='#383b37')
# Worn road markings and parking bays.
for x in range(40,1152,110):
    d.rectangle((x,608,x+46,611),fill='#9c9274')
    for _ in range(50):
        px,py=x+r.randrange(47),608+r.randrange(4)
        d.point((px,py),fill='#52524b')
for x in [120,260,400,690,830,970]:
    d.line((x,712,x,785),fill='#827e69',width=2)
# Sidewalk and curb.
d.rectangle((0,318,1151,361),fill='#77756b')
for y in range(320,359,13):
    d.line((0,y,1152,y),fill='#5d6058')
    for x in range((y%2)*14,1152,28): d.line((x,y,x,y+13),fill='#5d6058')
grit(im,(0,318,1152,360),(116,114,103),3200,10)
d.rectangle((0,359,1152,363),fill='#a29a83')
d.line((0,364,1152,364),fill='#353a34',width=3)
# Architectural silhouettes with dimensional windows, mullions and shaded reveals.
for left,right,wall in [(0,630,'#7b7970'),(638,1151,'#6e7169')]:
    d.rectangle((left,0,right,316),fill=wall)
    base=tuple(int(wall[i:i+2],16) for i in (1,3,5))
    grit(im,(left,0,right,317),base,9000,17)
    for y in [54,116,173]:
        d.rectangle((left,y,right,y+3),fill='#494e48')
        d.line((left,y-1,right,y-1),fill='#959183')
    for x in range(left+18,right-32,55):
        d.rectangle((x-3,65,x+39,150),fill='#424842')
        d.rectangle((x,64,x+34,146),fill='#232c2b')
        for wy in range(68,145,25):
            for wx in [x+3,x+19]:
                d.rectangle((wx,wy,wx+11,wy+20),fill=r.choice(['#505954','#59615a','#343e3b','#626a60']))
        d.line((x+16,65,x+16,146),fill='#222c2b',width=2)
        d.line((x-2,149,x+39,149),fill='#a19a88',width=2)
    # Lower storefront glazing.
    for x in range(left+18,right-38,71):
        d.rectangle((x-4,202,x+61,313),fill='#373d36')
        d.rectangle((x,205,x+56,307),fill='#272f2c')
        for wx in range(x+3,x+55,14):
            for wy in range(208,304,17):
                color=r.choice(['#39413a','#42483f','#4b4e43','#505347','#2d3530'])
                d.rectangle((wx,wy,wx+10,wy+13),fill=color)
                if r.random()<.22: d.polygon([(wx,wy),(wx+9,wy),(wx,wy+11)],fill='#1e2825')
        d.line((x+27,204,x+27,308),fill='#151f1b',width=2)
        d.rectangle((x-3,309,x+60,315),fill='#9b9481')
    # Dirty awning with individual ribs and weathered burgundy panels.
    d.rectangle((left+10,178,right-8,204),fill='#343e37')
    d.rectangle((left+12,179,right-11,196),fill='#625d51')
    for x in range(left+14,right-12,5): d.line((x,180,x,196),fill='#817765')
    d.line((left+11,199,right-9,199),fill='#242f29',width=3)
    for _ in range(120):
        x,y=r.randrange(left,right),r.randrange(12,313)
        d.line((x,y,x+r.randrange(2,8),y+1),fill='#4e564c')
# Pharmacy sign and safehouse door are integrated into facade, not a tiny cabin.
d.rectangle((819,153,1088,178),fill='#273b37')
d.rectangle((820,153,1088,155),fill='#a5997b')
d.text((850,158),'FARMACIA  /  SANTA LUZ',font=FONT,fill='#c5b998')
d.rectangle((827,160,837,169),fill='#b5b797');d.rectangle((830,157,834,172),fill='#b5b797')
d.rectangle((944,211,982,315),fill='#182a28')
d.rectangle((948,215,978,309),fill='#354b43')
for y in range(222,282,12): d.line((952,y,975,y),fill='#526353')
d.rectangle((951,286,975,307),fill='#726748')
d.rectangle((971,271,973,278),fill='#c5b878')
d.rectangle((987,268,1015,289),fill='#b8ac83');d.text((990,272),'BASE',font=SMALL,fill='#303d34')
# Air conditioners and exposed pipework.
for x in [93,527,731,1088]:
    d.rectangle((x+5,158,x+26,180),fill='#464b42')
    d.rectangle((x,148,x+22,172),fill='#9b9583')
    d.ellipse((x+3,151,x+19,168),fill='#444d45',outline='#c0b299')
    for yy in range(153,168,3): d.line((x+4,yy,x+18,yy),fill='#6b7061')
    d.line((x+15,173,x+15,191,x+31,191,x+31,306),fill='#333e36',width=3)
    d.line((x+14,174,x+14,190,x+30,190,x+30,306),fill='#878270')
# Scattered environmental story, papers, stains, weeds, drains.
for _ in range(90):
    x,y=r.randrange(25,1120),r.randrange(366,790)
    if r.random()<.5:
        d.polygon([(x,y),(x+5,y-2),(x+7,y+2),(x+1,y+4)],fill=r.choice(['#b1aa91','#8e927c','#a8a58c']))
        d.line((x+1,y,x+4,y),fill='#686e5c')
    else:
        for j in range(4): d.line((x,y,x+r.randrange(-4,5),y-r.randrange(2,9)),fill=r.choice(['#555d42','#70734d','#86825b']))
for x in [210,655,1040]:
    d.rectangle((x,350,x+27,358),fill='#323c36')
    for xx in range(x+2,x+26,4): d.line((xx,352,xx,357),fill='#7d806b')
for x,y in [(440,448),(696,480),(585,606),(304,559),(850,567)]:
    for j in range(20):
        xx,yy=x+r.randrange(-20,21),y+r.randrange(-9,10)
        d.rectangle((xx,yy,xx+r.randrange(2,10),yy+r.randrange(1,4)),fill=r.choice(['#4c302b','#58332d','#60342c']))
save(im,'street')

# Reusable sprite props use their bottom edge as depth-sorting anchor.
for name,paint in [('sedan_blue',(57,81,85)),('sedan_rust',(108,63,46))]:
    car=Image.new('RGBA',(116,67)); c=ImageDraw.Draw(car)
    c.ellipse((3,39,114,66),fill=(15,22,20,100))
    for x in [20,85]: c.rounded_rectangle((x,32,x+14,62),radius=3,fill='#1c2422'); c.rectangle((x+4,54,x+10,58),fill='#60665b')
    c.polygon([(3,27),(12,17),(34,13),(43,3),(78,3),(91,17),(109,22),(113,49),(105,55),(10,55),(3,48)],fill='#202b28')
    c.polygon([(5,27),(15,19),(34,17),(44,6),(77,6),(90,20),(107,24),(110,47),(102,52),(12,52),(5,46)],fill=paint)
    c.polygon([(33,20),(43,7),(48,7),(43,21)],fill='#758b85')
    c.polygon([(46,8),(74,8),(84,21),(44,21)],fill='#455953')
    c.rectangle((43,24,86,40),fill=tuple(min(255,k+15) for k in paint))
    c.polygon([(37,23),(41,24),(41,39),(27,39)],fill='#141f20')
    c.polygon([(45,24),(61,24),(61,39),(45,39)],fill='#1b2929')
    c.polygon([(65,24),(82,24),(88,39),(65,39)],fill='#182626')
    c.line((12,25,30,24),fill='#93a093'); c.line((47,9,72,9),fill='#8c9a8a')
    c.line((8,44,108,44),fill='#253732',width=2)
    c.line((8,49,106,49),fill='#978e77')
    c.rectangle((5,31,9,39),fill='#b39b6d');c.rectangle((107,33,111,39),fill='#a15f42')
    c.rectangle((49,41,54,42),fill='#b4ad93');c.rectangle((74,41,79,42),fill='#b4ad93')
    for _ in range(110):
        x,y=r.randrange(6,108),r.randrange(22,51)
        if 25<y<40 and 28<x<89: continue
        c.line((x,y,x+r.randrange(1,4),y),fill=r.choice(['#7e6047','#333f38','#9b8060']))
    c.line((68,25,72,29,66,33,77,37),fill='#5b6c5f')
    save(car,name)
# Tree with irregular layered clustered crown, not a single green disc.
tree=Image.new('RGBA',(82,115)); t=ImageDraw.Draw(tree)
t.ellipse((10,91,78,113),fill=(10,20,15,95))
t.polygon([(36,105),(40,52),(49,48),(48,103),(54,107)],fill='#302f23')
t.line((42,101,44,48),fill='#80704b',width=3)
t.line((44,74,24,44),fill='#534b31',width=4)
for cx,cy,rad in [(27,56,20),(55,51,22),(42,31,24),(23,28,18),(48,14,14)]:
    t.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),fill='#303c30')
    t.ellipse((cx-rad+2,cy-rad+2,cx+rad-2,cy+rad-5),fill='#48503a')
    for _ in range(80):
        dx,dy=r.randrange(-rad+3,rad-2),r.randrange(-rad+3,rad-2)
        if dx*dx+dy*dy<rad*rad*.75:
            x,y=cx+dx,cy+dy
            t.rectangle((x,y,x+r.randrange(1,4),y+1),fill=r.choice(['#626344','#73704c','#535c3d','#394731']))
save(tree,'tree')
# Small inventory items and environmental props.
for name,col in [('food','#ba9c64'),('water','#6b9699'),('medicine','#aeaf97')]:
    item=Image.new('RGBA',(16,18)); p=ImageDraw.Draw(item)
    p.ellipse((1,12,15,17),fill=(10,20,16,95))
    p.rectangle((4,2,12,14),fill='#202e29');p.rectangle((5,3,11,13),fill=col)
    p.line((5,3,10,3),fill='#d7c9a3');p.rectangle((5,7,11,10),fill='#666d57')
    if name=='medicine': p.line((7,6,7,11),fill='#ded7b4');p.line((5,8,10,8),fill='#ded7b4')
    save(item,name)
for name in ['tire','bin','crate']:
    prop=Image.new('RGBA',(26,32)); p=ImageDraw.Draw(prop)
    p.ellipse((1,22,25,31),fill=(12,22,17,95))
    if name=='tire':
        p.ellipse((3,10,23,29),fill='#252c27',outline='#555e4b',width=2)
        p.ellipse((8,15,18,24),fill='#75745b',outline='#171f1d',width=2)
    elif name=='bin':
        p.rectangle((5,4,22,27),fill='#2c3b32',outline='#19281f')
        for x in range(8,22,4):p.line((x,8,x,25),fill='#4b5c40')
        p.rectangle((3,3,24,7),fill='#5f6c4e',outline='#24342a')
    else:
        p.rectangle((2,9,24,28),fill='#8c7652',outline='#302f24')
        for y in [12,19,25]:p.line((3,y,23,y),fill='#554d35')
        p.line((4,10,22,26),fill='#b39763',width=2)
    save(prop,name)
# Fallback original human animation sheet; generated survivor can replace this.
for kind in ['survivor','infected']:
    sheet=Image.new('RGBA',(32*8,48*4)); s=ImageDraw.Draw(sheet)
    for direction in range(8):
        for frame in range(4):
            x,y=direction*32,frame*48
            step=[-2,0,2,0][frame]; coat='#596559' if kind=='infected' else '#4f6570'
            skin='#979a71' if kind=='infected' else '#c4a273'
            s.ellipse((x+7,y+42,x+26,y+46),fill=(12,22,18,95))
            for leg,off in [(10,step),(18,-step)]:
                s.rectangle((x+leg,y+31,x+leg+5,y+41+off),fill='#303b37')
                s.rectangle((x+leg-1,y+40+off,x+leg+5,y+43+off),fill='#232b27')
            s.polygon([(x+9,y+18),(x+22,y+18),(x+25,y+31),(x+20,y+35),(x+8,y+33)],fill='#25342f')
            s.rectangle((x+10,y+19,x+21,y+31),fill=coat)
            s.line((x+12,y+20,x+12,y+30),fill='#8a8b6a')
            s.rectangle((x+6,y+21+step,x+9,y+30+step),fill=coat)
            s.rectangle((x+22,y+21-step,x+25,y+29-step),fill=coat)
            s.rectangle((x+23,y+28-step,x+26,y+31-step),fill=skin)
            s.rectangle((x+12,y+8,x+21,y+19),fill='#29332a')
            s.rectangle((x+13,y+10,x+20,y+18),fill=skin)
            s.line((x+14,y+12,x+19,y+12),fill='#d4be86')
            s.point((x+18,y+14),fill='#27332b')
            if kind=='survivor':
                s.rectangle((x+11,y+7,x+21,y+11),fill='#b37b47');s.rectangle((x+17,y+11,x+24,y+12),fill='#725139')
                s.line((x+26,y+30-step,x+28,y+20-step),fill='#a8aaa0',width=2)
            else:
                s.rectangle((x+9,y+26,x+13,y+28),fill='#6c4135')
                s.line((x+22,y+19,x+27,y+25),fill=skin,width=3)
    save(sheet,kind+'_fallback')
print('Created', len(list(OUT.glob('*.png'))),'original urban pixel assets in',OUT)
