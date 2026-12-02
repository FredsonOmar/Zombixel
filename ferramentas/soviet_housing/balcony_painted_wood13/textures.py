"""Local painted-wood atlas derived from existing hash-verified project scan."""
from pathlib import Path
import hashlib,io,json
import numpy as np
from PIL import Image,ImageFilter
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
W,H=256,1024
CROPS=[(95,270,925,370),(120,150,930,245),(90,600,900,700),(100,800,930,905),(100,390,910,475),(105,270,935,370),(100,150,930,245),(95,600,925,700)]

def generate():
    claim=json.loads((UNIT/'claim.json').read_text());maps=claim['wood_provenance']['maps'];source={}
    for role,rec in maps.items():
        path=ROOT/rec['path'];assert hashlib.sha256(path.read_bytes()).hexdigest()==rec['sha256']
        with Image.open(path) as im:im.load();source[role]=im.convert('RGB').copy()
    result={key:Image.new('RGB',(W*4,H*2)) for key in ['basecolor','normal','orm']};stats=[]
    for slot,box in enumerate(CROPS):
        rng=np.random.default_rng(13000+slot)
        def rotated(role):return np.asarray(source[role].crop(box).transpose(Image.Transpose.ROTATE_90).resize((W,H),Image.Resampling.LANCZOS),dtype=np.float64)
        raw=rotated('diffuse');norm=rotated('normal_opengl')/255*2-1;rough=rotated('roughness')[:,:,0]/255
        # Source +Y tangent is up; after90deg CCW rotation, new X=-oldY,newY=oldX.
        norm=np.stack([-norm[:,:,1],norm[:,:,0],norm[:,:,2]],axis=2);norm/=np.linalg.norm(norm,axis=2,keepdims=True)
        lum=raw@np.array([.2126,.7152,.0722]);detail=np.clip((lum-lum.mean())*2.5,-35,30)
        paint=np.array([201.,191.,171.])+detail[:,:,None]*np.array([1.,.96,.86])
        # Edge-connected losses only: no free-floating repeated oval brown stamps.
        def field(a,b):
            im=Image.fromarray(rng.integers(0,256,(b,a),dtype=np.uint8)).resize((W,H),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2))
            return np.asarray(im,dtype=float)/255
        broad=field(4,17);fine=field(39,123);yy,xx=np.mgrid[0:H,0:W];x=xx/(W-1);y=yy/(H-1)
        left_width=.005+.038*np.clip((broad-.43)*3,0,1)+.008*(fine-.5)
        right_width=.005+.021*np.clip((field(3,13)-.47)*3,0,1)+.006*(fine-.5)
        loss=np.maximum(np.clip((left_width-x)*100,0,1),np.clip((x-(1-right_width))*100,0,1))
        loss=np.maximum(loss,np.clip((.008+.025*(broad-.35)-(1-y))*70,0,1))
        # Grain remains visible beneath worn thin opaque paint, not just in holes.
        opacity=.88-.18*np.clip((detail+15)/50,0,1)
        painted=paint*opacity[:,:,None]+raw*(1-opacity[:,:,None]);color=painted*(1-loss[:,:,None])+raw*loss[:,:,None]
        normal=np.stack([norm[:,:,0]*.42,norm[:,:,1]*.42,norm[:,:,2]],axis=2)
        dy,dx=np.gradient(loss);normal[:,:,0]+=dx*.18;normal[:,:,1]-=dy*.18;normal/=np.linalg.norm(normal,axis=2,keepdims=True)
        grain=np.clip(.76+(rough-rough.mean())*.35+detail/900,.58,.9);grain=grain*(1-loss)+np.clip(rough,.55,.85)*loss
        arrays={'basecolor':np.uint8(np.clip(np.rint(color),0,255)),'normal':np.uint8(np.clip(np.rint((normal*.5+.5)*255),0,255)),'orm':np.dstack([np.full((H,W),255,np.uint8),np.uint8(np.rint(grain*255)),np.zeros((H,W),np.uint8)])}
        for key,a in arrays.items():result[key].paste(Image.fromarray(a),(slot%4*W,slot//4*H))
        stats.append({'slot':slot,'source_crop':box,'exposed_fraction':float((loss>.5).mean())})
    payload={}
    for key,im in result.items():
        buf=io.BytesIO();im.save(buf,format='PNG');payload[key]=buf.getvalue()
    return payload,stats

def main():
    out=UNIT/'textures';assert not out.exists();payload,stats=generate();again,_=generate();assert payload==again
    out.mkdir()
    for key,raw in payload.items():
        path=out/(key+'.png')
        with path.open('xb') as file:file.write(raw)
        with Image.open(path) as im:im.load();assert im.size==(1024,2048)
    with (out/'provenance.json').open('x',encoding='utf-8') as file:json.dump({'origin':'Existing project wood_planks scan, photographically sourced grain; derivative pale paint/edge wear authored locally. No download and no user reference pixels.','license':'CC0-1.0 as declared by existing project provenance','author':'Amal Kumar / Poly Haven (source scan); local painted derivative','source_manifest':'assets/residential_quality/PROVENANCE.json','atlas_dimensions':[1024,2048],'roles':['left_stile','right_stile','bottom_rail','middle_rail','top_rail','panel','frame_jamb','frame_header'],'slots':stats,'sha256':{key:hashlib.sha256(raw).hexdigest() for key,raw in payload.items()},'repeat_identical':True},file,indent=2)
    print('PAINTED_WOOD13_TEXTURES',json.dumps(stats))
if __name__=='__main__':main()
