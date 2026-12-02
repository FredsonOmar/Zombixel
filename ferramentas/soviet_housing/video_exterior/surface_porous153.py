"""153 lower incorporated relief and geometric pores, connected macro unchanged."""
import numpy as np


def recipes(c):
    rng=np.random.default_rng(c['pore_seed']);x0,x1,y0,y1=c['tile_bounds'];rows=[]
    for _ in range(c['pore_count']):
        radius=float(np.exp(rng.uniform(np.log(c['pore_radius_range'][0]),np.log(c['pore_radius_range'][1]))));count=int(rng.integers(5,9));phase=float(rng.uniform(0,2*np.pi));rows.append({'center':[float(rng.uniform(x0,x1)),float(rng.uniform(y0,y1))],'radii':[radius,float(radius*rng.uniform(.45,1.))],'angle':float(rng.uniform(0,2*np.pi)),'depth':float(rng.uniform(*c['pore_depth_range'])),'phases':(phase+np.arange(count)*2*np.pi/count+rng.uniform(-.10,.10,count)).tolist(),'denominators':rng.uniform(.8,1.15,count).tolist()})
    return rows


def compose(source,substrate,macro,height,rows,c):
    x,y=source[:,:,0].astype(float),source[:,:,1].astype(float);pores=np.zeros_like(x);xaxis=x[0];yaxis=y[:,0]
    for row in rows:
        cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*2;ii=np.flatnonzero(abs(xaxis-cx)<=extent);jj=np.flatnonzero(abs(yaxis-cy)<=extent)
        if not len(ii) or not len(jj):continue
        at=np.ix_(jj,ii);dx=x[at]-cx;dy=y[at]-cy;co,si=np.cos(row['angle']),np.sin(row['angle']);u=(dx*co+dy*si)/rx;v=(-dx*si+dy*co)/ry;distance=np.maximum.reduce([(u*np.cos(a)+v*np.sin(a))/den for a,den in zip(row['phases'],row['denominators'])]);bowl=np.maximum(1-distance*distance,0.)**c['pore_shape_power'];pores[at]=np.maximum(pores[at],row['depth']*bowl)
    x0,x1,y0,y1=c['tile_bounds'];edge=np.minimum.reduce((x-x0,x1-x,y-y0,y1-y));q=np.clip(edge/.0015,0,1);boundary=q*q*(3-2*q);boundary[[0,-1],:]=0;boundary[:,[0,-1]]=0;base=4.5+substrate.astype(float);fine=.45*(height.astype(float)-base);candidate=source.copy();candidate[:,:,2]=(source[:,:,2].astype(float)+boundary*((c['raised_grain_gain']-1)*fine-pores)).astype('<f4');return candidate,pores,fine,boundary
