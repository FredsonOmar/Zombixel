"""134 authored angular fine-grain atlas. No source photograph pixels.
A normal-map finish experiment, not new projected/displaced microgeometry.
"""
import io
import numpy as np
from PIL import Image


def heightfield():
    n=512;rng=np.random.default_rng(134031);field=np.zeros((n,n),float);records=[]
    for role,count,radii,heights in [('fine',9000,(1.2,3.2),(.000012,.000060)),('medium',1200,(3.2,6.),(.000035,.00013)),('pore',1600,(1.,2.7),(.000015,.00008))]:
        for _ in range(count):
            cx,cy=rng.uniform(0,n,2);rx,ry=rng.uniform(*radii,2);amp=rng.uniform(*heights);phi=rng.uniform(0,2*np.pi);extent=int(np.ceil(max(rx,ry)*1.6));ix=np.arange(int(cx)-extent,int(cx)+extent+1);iy=np.arange(int(cy)-extent,int(cy)+extent+1)
            xx,yy=np.meshgrid(ix+.5-cx,iy+.5-cy);s,c=np.sin(phi),np.cos(phi);u=(xx*c+yy*s)/rx;v=(-xx*s+yy*c)/ry
            distance=np.full_like(u,-100.)
            for a in np.linspace(0,2*np.pi,5,endpoint=False)+rng.uniform(-.2,.2,5):distance=np.maximum(distance,(u*np.cos(a)+v*np.sin(a))/rng.uniform(.7,1.1))
            # Short irregular planar upper face, not Gaussian blur or pyramid spike.
            tilt=rng.uniform(-.18,.18,4);cap=np.maximum(0,np.minimum(.65+tilt[0]*u+tilt[1]*v,.77+tilt[2]*u+tilt[3]*v));shape=cap*np.clip((1-distance)*4,0,1);patch=amp*shape;where=np.ix_(iy%n,ix%n)
            if role=='pore':field[where]-=patch
            else:field[where]=np.maximum(field[where],patch)
            records.append({'role':role,'center_px':[float(cx),float(cy)],'radii_px':[float(rx),float(ry)],'height_artistic':float(amp)})
    return field,records


def original_vectors(image_bytes,xx,yy):
    with Image.open(io.BytesIO(image_bytes)) as im:im.load();pixels=np.asarray(im.convert('RGB'),dtype=float)/127.5-1
    h,w=pixels.shape[:2];gx=(xx*.5%1)*w-.5;gy=(yy*.5%1)*h-.5;ix=np.floor(gx).astype(int);iy=np.floor(gy).astype(int);fx=gx-ix;fy=gy-iy
    result=pixels[iy%h,ix%w]*(1-fx)[:,:,None]*(1-fy)[:,:,None]+pixels[iy%h,(ix+1)%w]*fx[:,:,None]*(1-fy)[:,:,None]+pixels[(iy+1)%h,ix%w]*(1-fx)[:,:,None]*fy[:,:,None]+pixels[(iy+1)%h,(ix+1)%w]*fx[:,:,None]*fy[:,:,None]
    result/=np.linalg.norm(result,axis=2)[:,:,None]
    return result


def compose(image_bytes,c):
    field,records=heightfield();n=field.shape[0];x0,x1,y0,y1=c['atlas_bounds'];px=x0+(np.arange(n)+.5)/n*(x1-x0);py=y0+(np.arange(n)+.5)/n*(y1-y0);xx,yy=np.meshgrid(px,py)
    fine=c['finish_bounds'];distance=np.minimum.reduce((xx-fine[0],fine[1]-xx,yy-fine[2],fine[3]-yy));weight=np.clip(distance/c['edge_fade_width'],0,1);field*=weight
    derivative_x=np.gradient(field,axis=1)/((x1-x0)/n);derivative_row=np.gradient(field,axis=0)/((y1-y0)/n)
    old=original_vectors(image_bytes,xx,yy);slope=old[:,:,:2]/np.maximum(old[:,:,2,None],1e-4)
    # PNG rows increase source glTF.V/Y. Mixar's imported UVs use1-V.
    # The known122 positive-hill control needs +dH/drow inG on this import route.
    slope[:,:,0]-=derivative_x;slope[:,:,1]+=derivative_row
    vectors=np.dstack((slope,np.ones_like(field)));vectors/=np.linalg.norm(vectors,axis=2)[:,:,None]
    pixels=np.round((vectors+1)*127.5).clip(0,255).astype(np.uint8);png=io.BytesIO();Image.fromarray(pixels).save(png,format='PNG')
    return png.getvalue(),field.astype('<f4'),records
