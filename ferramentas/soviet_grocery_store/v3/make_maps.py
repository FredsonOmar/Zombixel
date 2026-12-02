"""Locally author plaster/concrete/glazing maps; no photos or downloads used."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DEST=ROOT/'output/soviet-grocery-store/v3-reference-study/maps'

def noise(rng,shape,grid):
    small=rng.random(grid,dtype=np.float32)
    return np.asarray(Image.fromarray(small).resize((shape[1],shape[0]),Image.Resampling.BICUBIC),dtype=np.float32)

def surface(name,base,seed,peeling):
    shape=(1024,2048); h,w=shape
    rng=np.random.default_rng(seed)
    broad=noise(rng,shape,(9,20))-.5
    medium=noise(rng,shape,(60,120))-.5
    grit=rng.random(shape,dtype=np.float32)-.5
    flakes=noise(rng,shape,(85,170))*.5+noise(rng,shape,(230,460))*.27+noise(rng,shape,(16,32))*.23
    threshold=np.quantile(flakes,1-peeling)
    exposed=np.clip((flakes-threshold)*70,0,1)
    tone=broad*34+medium*20+grit*14
    rgb=np.asarray(base,dtype=np.float32)[None,None,:]+tone[:,:,None]
    substrate=np.array((175,167,145) if name=='red' else (132,127,111))
    rgb=rgb*(1-exposed[:,:,None])+substrate[None,None,:]*exposed[:,:,None]
    # Mineral grime rises from ground; vertical streaks stay subtle, not cloudy paint.
    yy=np.arange(h,dtype=np.float32)[:,None]/h
    rising=np.clip((yy-.72)/.28,0,1)*(noise(rng,shape,(3,120))*.8+.2)
    streak=np.clip(noise(rng,shape,(8,240))-.46,0,.4)*28
    rgb-=rising[:,:,None]*25+streak[:,:,None]
    canvas=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    cracks=Image.new('L',(w,h)); draw=ImageDraw.Draw(cracks)
    for _ in range(33 if name!='concrete' else 45):
        x=float(rng.uniform(0,w)); y=float(rng.uniform(0,h)); pts=[(x,y)]
        for _ in range(int(rng.integers(4,18))):
            x+=float(rng.uniform(-10,10));y+=float(rng.uniform(5,16));pts.append((x,y))
        draw.line(pts,fill=int(rng.integers(40,110)),width=1)
    rgb=np.asarray(canvas,dtype=np.float32)-np.asarray(cracks,dtype=np.float32)[:,:,None]*.38
    rgb=np.uint8(np.clip(rgb,0,255))
    relief=grit*.08+medium*.13+broad*.03-exposed*.12-np.asarray(cracks)/255*.08
    gy,gx=np.gradient(relief)
    normal=np.dstack((-gx*3.0,gy*3.0,np.ones(shape,dtype=np.float32)))
    normal/=np.linalg.norm(normal,axis=2)[:,:,None]
    Image.fromarray(rgb).save(DEST/(name+'-base.png'))
    Image.fromarray(np.uint8(np.clip(normal*.5+.5,0,1)*255)).save(DEST/(name+'-normal.png'))
    rough=np.clip(.86+medium*.14+exposed*.06,0,1)
    Image.fromarray(np.uint8(rough*255)).save(DEST/(name+'-roughness.png'))


def glazing():
    rng=np.random.default_rng(2029)
    image=Image.new('RGB',(768,1024),(45,49,43)); d=ImageDraw.Draw(image)
    # Bounded cosmetic shelf colours observed through opaque dusty glazing.
    # This is a 2D glazing treatment, not a modeled or usable shop interior.
    for shelf in (410,620,830):
        for x in range(25,750,43):
            height=int(rng.integers(42,100)); col=(int(rng.integers(62,111)),int(rng.integers(52,94)),int(rng.integers(28,66)))
            d.rounded_rectangle((x,shelf-height,x+25,shelf-10),radius=6,fill=col)
            d.rectangle((x+8,shelf-height-9,x+17,shelf-height+5),fill=(91,86,66))
        d.rectangle((10,shelf,758,shelf+12),fill=(76,72,57))
    image=image.filter(ImageFilter.GaussianBlur(2.3))
    a=np.asarray(image,dtype=np.float32)
    h,w=a.shape[:2]
    haze=noise(rng,(h,w),(12,10))*.4+.6
    a=a*.73+np.array((115,121,115))[None,None,:]*.27
    a-=noise(rng,(h,w),(100,80))[:,:,None]*6
    a=a*haze[:,:,None]
    Image.fromarray(np.uint8(np.clip(a,0,255))).save(DEST/'glazing-base.png')


def main():
    DEST.mkdir(parents=True,exist_ok=False)
    surface('cream',(188,179,159),2026,.10)
    surface('red',(153,74,55),2027,.23)
    surface('concrete',(130,128,113),2028,.13)
    glazing()
    inventory=[]
    for p in sorted(DEST.glob('*.png')):
        with Image.open(p) as image:
            image.load(); dimensions=image.size
        inventory.append({'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'dimensions':dimensions})
    (DEST/'provenance.json').write_text(json.dumps({'method':'Original deterministic NumPy/Pillow authored textures; no downloaded material or reference-photo projection.','category':'Texturas','items':inventory},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'maps':len(inventory),'destination':str(DEST)}))

if __name__=='__main__': main()
