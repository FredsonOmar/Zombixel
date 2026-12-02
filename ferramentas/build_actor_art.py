"""Original chunky survival actors: hand-authored pixel poses, not warped idle PNGs.
Pillow builds consistent directional animation atlases at native pixel resolution.
"""
from pathlib import Path
import json
import math
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / 'assets' / 'actors'
ROOT.mkdir(parents=True, exist_ok=True)
W,H = 40,48
DIRECTIONS = ['south','east','north','west']
STATES = [('idle',4,4,True),('walk',8,12,True),('attack',6,20,False),('hurt',3,14,False)]
INK = '#25302c'

def polygon(d, points, color):
    d.polygon(points, fill=color, outline=INK)

def pose(kind, direction, state, frame):
    im = Image.new('RGBA',(W,H))
    d = ImageDraw.Draw(im)
    zombie = kind == 'infected'
    side = direction in ['east','west']
    back = direction == 'north'
    stride = math.sin(frame*math.pi/4) if state == 'walk' else 0
    bob = -1 if (state=='walk' and frame in (1,2,5,6)) or (state=='idle' and frame==2) else 0
    thrust = [0,-2,3,3,1,0][frame] if state=='attack' else (-2 if state=='hurt' and frame<2 else 0)
    ox = thrust if side else 0
    oy = bob + (1 if zombie else 0)
    skin = '#a2aa7c' if zombie else '#d4ad7d'
    light = '#c4c59a' if zombie else '#edc693'
    skinshade = '#707b5b' if zombie else '#b38059'
    jacket = '#62694e' if zombie else '#4d707b'
    jacketlight = '#818163' if zombie else '#75909a'
    pants = '#494b40' if zombie else '#424c4b'
    # Legs have alternating hip/knee/boot poses. Foot contact remains on y44.
    for index,(hip,phase) in enumerate([(16,stride),(23,-stride)]):
        spread = round(phase*4)
        lift = round(max(0,-phase)*3)
        footx = hip + spread if side else hip + round(phase*1.5)
        polygon(d,[(hip-2,33),(hip+3,33),(footx+3,40-lift),(footx+3,43-lift),(footx-3,43-lift),(footx-2,39-lift)],pants)
        d.line((hip,35,footx,40-lift),fill='#747467' if zombie else '#64706a')
        d.rectangle((footx-3,42-lift,footx+4,44-lift),fill=INK)
        d.line((footx-1,42-lift,footx+3,42-lift),fill='#8d8871' if zombie else '#87877a')
    # Far arm behind torso; exposed hands move with the step.
    far = round(stride*2)
    if zombie:
        polygon(d,[(11+ox,26+oy),(8+ox,27+oy),(7+ox,33+far),(10+ox,35+far),(13+ox,31+oy)],jacket)
        d.rectangle((6+ox,32+far,10+ox,36+far),fill=skin)
    else:
        polygon(d,[(12+ox,26+oy),(9+ox,27+oy),(8+ox,33+far),(12+ox,34+far),(14+ox,29+oy)],jacket)
        d.rectangle((9+ox,32+far,12+ox,35+far),fill=skinshade)
    # Compact body, bright seam and backpack instead of tall realistic torso.
    polygon(d,[(12+ox,24+oy),(26+ox,24+oy),(29+ox,34+oy),(24+ox,37),(12+ox,36),(10+ox,30+oy)],jacket)
    d.line((14+ox,27+oy,14+ox,33+oy),fill=jacketlight,width=2)
    d.line((21+ox,27+oy,21+ox,34+oy),fill='#354f54' if not zombie else '#464d3c')
    d.rectangle((14+ox,35,25+ox,36),fill='#6e6247')
    d.point((20+ox,35),fill='#c6b88b')
    if back or side:
        bx = 12+ox if back else 8+ox
        polygon(d,[(bx,26+oy),(bx+9,25+oy),(bx+11,34+oy),(bx+1,35+oy)],'#697153' if not zombie else '#565d43')
        d.line((bx+2,28+oy,bx+7,28+oy),fill='#a1a079' if not zombie else '#777953')
        d.rectangle((bx+3,31+oy,bx+7,33+oy),fill='#4d5a40')
    elif not zombie:
        d.line((12+ox,26+oy,14+ox,33+oy),fill='#aba37b',width=2)
        d.line((25+ox,26+oy,24+ox,33+oy),fill='#aba37b')
    if zombie:
        for x in [13,18,25]:d.line((x+ox,34,x+ox+1,37),fill='#303c2d')
        d.rectangle((20+ox,28+oy,23+ox,30+oy),fill='#795543')
    # Near arm changes elbow and hand pose during windup / strike / recoil.
    near = -round(stride*2)
    if state=='attack':
        hx,hy = [(28,27),(27,17),(34,25),(34,31),(29,33),(27,33)][frame]
    elif zombie:
        hx,hy = (31,29+near) if side else (29,32+near)
    else:
        hx,hy = 28,34+near
    hx+=ox
    polygon(d,[(25+ox,26+oy),(29+ox,27+oy),(hx+2,hy-2),(hx+1,hy+2),(hx-2,hy+1),(24+ox,30+oy)],jacket)
    d.rectangle((hx-1,hy-1,hx+2,hy+2),fill=skin)
    d.line((hx,hy-1,hx+1,hy-1),fill=light)
    # Oversized, expressive head; original design, no game art is sampled.
    headx = 20+ox+(1 if side else 0)
    top = 7+oy
    polygon(d,[(headx-8,top),(headx+7,top),(headx+10,top+4),(headx+10,top+14),(headx+6,top+18),(headx-7,top+17),(headx-10,top+13),(headx-10,top+4)],skinshade)
    d.rectangle((headx-8,top+4,headx+8,top+12),fill=skin)
    d.rectangle((headx-6,top+10,headx+7,top+15),fill=skin)
    d.line((headx-7,top+4,headx+4,top+4),fill=light)
    if back:
        d.rectangle((headx-8,top+3,headx+8,top+12),fill='#58634b' if zombie else '#875834')
        d.rectangle((headx-6,top+13,headx+6,top+15),fill=skinshade)
    else:
        eyes = [headx+5] if side else [headx-4,headx+4]
        for eye in eyes:
            d.rectangle((eye-1,top+8,eye+1,top+10),fill=INK)
            d.point((eye,top+8),fill='#d2d4b0' if zombie else '#f3e1b5')
            d.line((eye-2,top+6,eye+1,top+6),fill='#5d6950' if zombie else '#84583b')
        d.point((headx+8 if side else headx+1,top+12),fill=light)
        if zombie:
            d.rectangle((headx-3 if not side else headx+3,top+14,headx+5 if not side else headx+8,top+16),fill='#374338')
            for x in ([headx-2,headx+1,headx+4] if not side else [headx+4,headx+7]):d.point((x,top+14),fill='#c5c3a3')
            d.rectangle((headx-7,top+10,headx-5,top+12),fill='#757653')
        else:
            d.line((headx-2 if not side else headx+3,top+15,headx+4 if not side else headx+7,top+15),fill='#825e41')
            d.point((headx+4,top+14),fill=light)
    if zombie:
        # Ragged hair and exposed scalp. Clearly not a recolor of the survivor.
        d.polygon([(headx-10,top+6),(headx-9,top),(headx-4,top),(headx-3,top-2),(headx+1,top),(headx+6,top-1),(headx+9,top+3),(headx+6,top+5),(headx+2,top+3),(headx-3,top+4),(headx-5,top+7)],fill='#55634c')
        d.line((headx-7,top+1,headx-3,top+1),fill='#7b8762')
    else:
        # Orange cap with broad brim and a worn label.
        polygon(d,[(headx-9,top+4),(headx-8,top),(headx-4,top-2),(headx+5,top-2),(headx+9,top+1),(headx+9,top+5)],'#bb7d43')
        d.line((headx-6,top-1,headx+4,top-1),fill='#dda95a')
        d.rectangle((headx-8,top+4,headx+9,top+6),fill='#815737')
        if not back:
            d.rectangle((headx+(4 if side else -5),top+5,headx+14 if side else headx+7,top+7),fill=INK)
            d.line((headx+(5 if side else -4),top+5,headx+13 if side else headx+6,top+5),fill='#cc9852')
            d.rectangle((headx-1,top+1,headx+2,top+3),fill='#cfb572')
    if direction=='west':im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

metadata={'size':[W,H],'pivot':[20,44],'animations':{}}
for kind in ['survivor','infected']:
    atlas=Image.new('RGBA',(W*8,H*len(STATES)*len(DIRECTIONS)))
    for state_index,(state,count,fps,loop) in enumerate(STATES):
        for direction_index,direction in enumerate(DIRECTIONS):
            row=state_index*4+direction_index
            metadata['animations'][state+'_'+direction]={'row':row,'frames':count,'fps':fps,'loop':loop}
            for frame in range(count):atlas.paste(pose(kind,direction,state,frame),(frame*W,row*H))
    atlas.save(ROOT/(kind+'_atlas.png'))
(ROOT/'animations.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
shadow=Image.new('RGBA',(28,10));ImageDraw.Draw(shadow).ellipse((1,1,26,8),fill=(12,20,16,100));shadow.save(ROOT/'shadow.png')
weapon=Image.new('RGBA',(10,28));d=ImageDraw.Draw(weapon)
d.line((4,26,4,7,6,3,9,3),fill=INK,width=4)
d.line((4,25,4,7,6,3,9,3),fill='#a5aba0',width=2)
d.line((3,24,3,17),fill='#786a4a',width=2)
d.point((6,4),fill='#dedbc3');weapon.save(ROOT/'crowbar.png')
print('Built original survivor + infected:',len(metadata['animations']),'animations each; contact anchor [20,44]')
