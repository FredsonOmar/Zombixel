"""Durable CPU inspection rasterizer of the actual exported HK416 GLB.
Adapted from scratch/fabarm-capture/cpu_render.py, retained here durably.
Run: python -B ferramentas/render_hk416_reference.py
Pillow + stdlib only. Does not run Godot or modify other assets.
Orthographic, back-face culled, z-buffer, interpolated normals, simple studio
lighting; no shadows/AO/PBR parity claim. Not engine/runtime acceptance.
"""
from array import array
import hashlib,json,math,struct,time
from pathlib import Path
from PIL import Image,ImageDraw
from build_ak47_classic import unit,cross,sub
from test_hk416_assets import unpack,accessor
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/hk416-reference'

def dot(a,b):return sum(x*y for x,y in zip(a,b))

def main():
    raw=(ROOT/'assets/weapons/hk416_a5.glb').read_bytes();doc,data=unpack(raw)
    # All authored vertices are global, scene nodes have no transform.
    assert not any(any(k in n for k in ('matrix','translation','rotation','scale')) for n in doc['nodes'])
    meshes=[]
    for m in doc['meshes']:
        p=m['primitives'][0]
        meshes.append((m['name'],accessor(doc,data,p['attributes']['POSITION']),accessor(doc,data,p['attributes']['NORMAL']),[v[0] for v in accessor(doc,data,p['indices'])],doc['materials'][p['material']]['pbrMetallicRoughness']))
    W,H=1600,720;outputs=[];OUT.mkdir(parents=True,exist_ok=True)
    for label,eye in [('side',(0,0,4)),('hero',(-1.4,1.0,4)),('reverse',(0,0,-4))]:
        start=time.monotonic();front=unit(eye);right=unit(cross((0,1,0),front));up=cross(front,right)
        buf=bytearray([238,240,242])*(W*H);depth=array('f',[-1e30])*(W*H)
        key=unit((-.4,.7,1));fill=unit((.3,.3,-1));half=unit(tuple(key[i]+front[i] for i in range(3)));scale=575
        count=0
        for name,pos,norm,indices,mat in meshes:
            projected=[(W/2+dot(v,right)*scale,H/2-dot(v,up)*scale,dot(v,front)) for v in pos]
            base=mat['baseColorFactor'][:3];rough=mat['roughnessFactor'];metal=mat['metallicFactor']
            for k in range(0,len(indices),3):
                ia,ib,ic=indices[k:k+3];a,b,c=projected[ia],projected[ib],projected[ic]
                den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                if den>=-1e-9:continue
                x0=max(0,math.ceil(min(a[0],b[0],c[0])));x1=min(W-1,math.floor(max(a[0],b[0],c[0])))
                y0=max(0,math.ceil(min(a[1],b[1],c[1])));y1=min(H-1,math.floor(max(a[1],b[1],c[1])))
                na,nb,nc=norm[ia],norm[ib],norm[ic]
                du=(b[1]-c[1])/den;dv=(c[1]-a[1])/den
                for y in range(y0,y1+1):
                    u=((b[1]-c[1])*(x0-c[0])+(c[0]-b[0])*(y-c[1]))/den
                    v=((c[1]-a[1])*(x0-c[0])+(a[0]-c[0])*(y-c[1]))/den
                    row=y*W
                    for x in range(x0,x1+1):
                        w=1-u-v
                        if u>=-1e-6 and v>=-1e-6 and w>=-1e-6:
                            z=u*a[2]+v*b[2]+w*c[2];idx=row+x
                            if z>depth[idx]:
                                depth[idx]=z;n=unit(tuple(u*na[i]+v*nb[i]+w*nc[i] for i in range(3)))
                                lighting=.44+.54*max(0,dot(n,key))+.2*max(0,dot(n,fill))
                                spec=max(0,dot(n,half))**(8+50*(1-rough))*(.05+.12*metal)
                                rgb=[max(0,min(255,round((base[i]*lighting+spec)**(1/2.2)*255))) for i in range(3)]
                                offset=idx*3;buf[offset:offset+3]=bytes(rgb)
                        u+=du;v+=dv
                count+=1
        image=Image.frombytes('RGB',(W,H),bytes(buf));draw=ImageDraw.Draw(image)
        draw.text((24,22),'HK416 A5 | PICTURED 11in REFERENCE STUDY | '+label.upper()+' | CPU render of actual GLB',fill=(45,49,54))
        draw.text((24,H-30),'Exterior only - arbitrary art units - hidden side estimated - no runtime/visual acceptance implied',fill=(70,75,80))
        path=OUT/('cpu-'+label+'.png');image.save(path)
        outputs.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'rasterized_triangles':count,'nonbackground_pixels':sum(v>-1e29 for v in depth)})
        print(label,count,round(time.monotonic()-start,2),flush=True)
    report={'renderer':'Durable software z-buffer rasterizer reading actual GLB positions, indices, normals and materials',
            'recipe':'ferramentas/render_hk416_reference.py','recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'glb_sha256':hashlib.sha256(raw).hexdigest(),'views':outputs,'godot_runtime':False,'gameplay':False}
    (OUT/'cpu-render-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
