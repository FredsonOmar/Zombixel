"""144 rounded/curved profiles at unchanged142 grain positions, not143 closing."""
from pathlib import Path
import runpy
import numpy as np


def profile(u,v,row,c):
    planes=np.array([(u*np.cos(a)+v*np.sin(a))/den for a,den in zip(row['phases'],row['denominators'])]);k=c['support_rounding_k'];distance=np.logaddexp.reduce(planes*k,axis=0)/k-np.log(len(planes))/k
    a,b,cc,d=row['tilt'];A=.74+a*u+b*v;B=.80+cc*u+d*v;k=c['cap_soft_k'];center=.74+np.logaddexp(-k*.74,-k*.80)/k;cap=-np.logaddexp(-k*A,-k*B)/k+center-c['cap_curvature']*(u*u+v*v);ramp=np.clip((1-distance)/c['shoulder_width'],0,1);ramp=ramp*ramp*(3-2*ramp);return np.maximum(cap,0)*ramp


def field(xy,rows,c):
    xx,yy=xy[:,:,0].astype(float),xy[:,:,1].astype(float);n,m=xx.shape;x0,x1,y0,y1=c['tile_bounds'];xs=np.linspace(x0,x1,m);ys=np.linspace(y0,y1,n);grain=np.zeros_like(xx)
    for row in rows:
        cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*2.;ix=np.flatnonzero(abs(xs-cx)<=extent+.000002);iy=np.flatnonzero(abs(ys-cy)<=extent+.000002)
        if not len(ix) or not len(iy):continue
        where=np.ix_(iy,ix);x=xx[where]-cx;y=yy[where]-cy;co,si=np.cos(row['angle']),np.sin(row['angle']);u=(x*co+y*si)/rx;v=(-x*si+y*co)/ry;grain[where]=np.maximum(grain[where],row['height']*profile(u,v,row,c))
    base,_=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')))['recipe']();gx=np.clip((xx-8.18)/.0015,0,400);gy=np.clip((yy-4.38)/.0015,0,400);ix=np.minimum(gx.astype(int),399);iy=np.minimum(gy.astype(int),399);u,v=gx-ix,gy-iy;substrate=base[iy,ix]*(1-u)*(1-v)+base[iy,ix+1]*u*(1-v)+base[iy+1,ix]*(1-u)*v+base[iy+1,ix+1]*u*v;height=4.5+(substrate+np.logaddexp(0,(grain-substrate)/.00013)*.00013);return height.astype('<f4'),grain.astype('<f4'),substrate.astype('<f4')
