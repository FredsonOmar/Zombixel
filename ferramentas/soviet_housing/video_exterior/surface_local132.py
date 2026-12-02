"""Recover127 RNG decisions at its ORIGINAL401grid; evaluate saved planes locally.
Do not change127 resolution before drawing: skipped off-grid grains affect RNG.
No photo pixels. Scalar height is an artistic single-valued relief, not hidden mesh.
"""
import numpy as np
from PIL import Image
B=(8.18,8.78,4.38,4.98)


def recipe():
    rng=np.random.default_rng(127031);xs=np.linspace(B[0],B[1],401);ys=np.linspace(B[2],B[3],401)
    def noise(size):return np.asarray(Image.fromarray(rng.integers(0,256,(size,size),dtype=np.uint8)).resize((401,401),Image.Resampling.BILINEAR),dtype=float)/255
    base=.00035+.0012*noise(250)+.00025*noise(48);records=[]
    for role,count,radius,amplitude in [('fine',1800,(.0010,.0028),(.0005,.0018)),('medium',600,(.003,.0075),(.0012,.0045)),('coarse',110,(.007,.018),(.003,.009))]:
        for _ in range(count):
            cx=rng.uniform(B[0]-.02,B[1]+.02);cy=rng.uniform(B[2]-.02,B[3]+.02);rx,ry=rng.uniform(*radius,2);height=rng.uniform(*amplitude);angle=rng.uniform(0,2*np.pi);extent=max(rx,ry)*1.6
            # Original401skip must happen BEFORE side-plane/cap draws.
            if not np.any(abs(xs-cx)<=extent) or not np.any(abs(ys-cy)<=extent):continue
            phases=np.linspace(0,2*np.pi,6,endpoint=False)+rng.uniform(-.2,.2,6)
            denominators=[float(rng.uniform(.70,1.1)) for _ in phases];tilt=rng.uniform(-.22,.22,4)
            records.append({'role':role,'center':[float(cx),float(cy)],'radii':[float(rx),float(ry)],'height':float(height),'angle':float(angle),'phases':phases.tolist(),'denominators':denominators,'tilt':tilt.tolist()})
    return base,records


def evaluate(xy,base,records,groups129):
    # Bilinear fine substrate remains from the original401 samples. Shard caps/rims
    # are evaluated directly at every new XY, not interpolated from raster heights.
    gx=np.clip((xy[:,0]-B[0])/.0015,0,400);gy=np.clip((xy[:,1]-B[2])/.0015,0,400)
    ix=np.minimum(gx.astype(int),399);iy=np.minimum(gy.astype(int),399);fx=gx-ix;fy=gy-iy
    substrate=(base[iy,ix]*(1-fx)*(1-fy)+base[iy,ix+1]*fx*(1-fy)+base[iy+1,ix]*(1-fx)*fy+base[iy+1,ix+1]*fx*fy)
    grain=np.zeros(len(xy))
    for row in records:
        cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*1.6;mask=(abs(xy[:,0]-cx)<=extent)&(abs(xy[:,1]-cy)<=extent)
        if not np.any(mask):continue
        x=xy[mask,0]-cx;y=xy[mask,1]-cy;s,c=np.sin(row['angle']),np.cos(row['angle']);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry;distance=np.full(len(x),-100.)
        for phase,denom in zip(row['phases'],row['denominators']):distance=np.maximum(distance,(u*np.cos(phase)+v*np.sin(phase))/denom)
        a,b,c,d=row['tilt'];cap=np.minimum(.74+a*u+b*v,.80+c*u+d*v);shape=np.maximum(cap,0)*np.clip((1-distance)*5,0,1)
        grain[mask]=np.maximum(grain[mask],row['height']*shape)
    height=substrate+np.logaddexp(0,(grain-substrate)/.00013)*.00013
    for group in groups129:
        for row in group['lobes']:
            cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*2;mask=(abs(xy[:,0]-cx)<extent)&(abs(xy[:,1]-cy)<extent)
            if not np.any(mask):continue
            x=xy[mask,0]-cx;y=xy[mask,1]-cy;s,c=np.sin(row['orientation']),np.cos(row['orientation']);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry;shape=np.full(len(x),100.)
            for angle,slope,intercept in row['planes']:shape=np.minimum(shape,intercept-slope*(np.cos(angle)*u+np.sin(angle)*v))
            for intercept,a,b in row['inclined_caps']:shape=np.minimum(shape,intercept+a*u+b*v)
            height[mask]=np.maximum(height[mask],np.maximum(shape,0)*row['amplitude'])
    return 4.5+height


def subdivision_weights(n):
    weights=[]
    def w(i,j):return [1-(i+j)/n,i/n,j/n]
    for i in range(n):
        for j in range(n-i):
            weights.append([w(i,j),w(i+1,j),w(i,j+1)])
            if i+j<n-1:weights.append([w(i+1,j),w(i+1,j+1),w(i,j+1)])
    return np.asarray(weights,dtype=float)
