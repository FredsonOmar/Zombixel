"""143 targeted narrow-valley filling; not new grains, colour, or photo heights."""
import numpy as np


def smoothstep(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)


def cap_protection(xy,rows,substrate,c):
    xx,yy=xy[:,:,0].astype(float),xy[:,:,1].astype(float);shape=xx.shape;xaxis=np.linspace(c['tile_bounds'][0],c['tile_bounds'][1],shape[1]);yaxis=np.linspace(c['tile_bounds'][2],c['tile_bounds'][3],shape[0]);grain=np.zeros(shape);distance_winner=np.full(shape,np.inf)
    for row in rows:
        cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*1.6;ix=np.flatnonzero(abs(xaxis-cx)<=extent+.000002);iy=np.flatnonzero(abs(yaxis-cy)<=extent+.000002)
        if not len(ix) or not len(iy):continue
        where=np.ix_(iy,ix);x=xx[where]-cx;y=yy[where]-cy;s,co=np.sin(row['angle']),np.cos(row['angle']);u=(x*co+y*s)/rx;v=(-x*s+y*co)/ry;d=np.full_like(x,-100.)
        for a,den in zip(row['phases'],row['denominators']):d=np.maximum(d,(u*np.cos(a)+v*np.sin(a))/den)
        a,b,cc,dd=row['tilt'];height=row['height']*np.maximum(np.minimum(.74+a*u+b*v,.80+cc*u+dd*v),0)*np.clip((1-d)*5,0,1);old=grain[where];wins=height>old;grain[where]=np.maximum(old,height);prior=distance_winner[where];distance_winner[where]=np.where(wins,d,prior)
    core=1-smoothstep((distance_winner-c['cap_core_distance'])/c['cap_ramp_distance']);exposure=smoothstep((grain-substrate.astype(float))/c['cap_exposure_width']);protection=core*exposure;protected=(distance_winner<=c['cap_core_distance'])&(grain-substrate>=c['cap_exposure_width']);weight=1-protection;weight[protected]=0;return weight,protected,grain


def offsets(radius):return [(y,x) for y in range(-radius,radius+1) for x in range(-radius,radius+1) if x*x+y*y<=radius*radius]


def extrema(field,radius,maximum):
    # Numeric edge replication is a finite stencil boundary condition, not a claim
    # about the unseen wall beyond this isolated sample.
    pad=np.pad(field,radius,mode='edge');n,m=field.shape;stack=np.stack([pad[radius+y:radius+y+n,radius+x:radius+x+m] for y,x in offsets(radius)]);return (np.max if maximum else np.min)(stack,axis=0)


def change(height,weight,c):
    original=height.astype(float);closed=extrema(extrema(original,c['radius_cells'],True),c['radius_cells'],False);assert np.all(closed>=original);delta=(closed-original)*c['fill_gain']*weight;result=(original+delta).astype('<f4');return result,closed
