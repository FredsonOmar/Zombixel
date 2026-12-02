"""137 intermediate angular relief on three raised faces, not photo-derived texture.
All units, amplitudes and seed placement are artistic, not physical reconstruction.
"""
import numpy as np


def coordinates(xy,row):
    cx,cy=row['center'];rx,ry=row['radii'];x=xy[:,0]-cx;y=xy[:,1]-cy;s,c=np.sin(row['angle']),np.cos(row['angle']);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry;distance=np.full(len(x),-100.)
    for a,den in zip(row['phases'],row['denominators']):distance=np.maximum(distance,(u*np.cos(a)+v*np.sin(a))/den)
    return u,v,distance


def evaluate(xyz,records,c):
    xy=xyz[:,:2].astype(float);rng=np.random.default_rng(c['seed']);field=np.zeros(len(xy));receipt=[]
    for index in c['coarse_record_indices']:
        row=records[index];u,v,distance=coordinates(xy,row);a,b,cc,d=row['tilt'];cap=np.maximum(np.minimum(.74+a*u+b*v,.80+cc*u+d*v),0);top=4.5+row['height']*cap
        # Restrict to where this cap dominates the actual previous height field.
        dominant=abs(xyz[:,2]-top)<c['dominance_height_tolerance'];gate=np.clip((c['cap_end_distance']-distance)/c['cap_fade_distance'],0,1)*dominant
        local=np.zeros(len(xy));centers=[];rx,ry=row['radii'];cos,sin=np.cos(row['angle']),np.sin(row['angle']);cx,cy=row['center']
        for vv in np.arange(-.6,.61,c['normalized_spacing']):
            for uu in np.arange(-.6,.61,c['normalized_spacing']):
                cu,cv=np.asarray([uu,vv])+rng.uniform(-.055,.055,2)
                cd=max((cu*np.cos(a)+cv*np.sin(a))/den for a,den in zip(row['phases'],row['denominators']))
                if cd>.62:continue
                center=[float(cx+cos*cu*rx-sin*cv*ry),float(cy+sin*cu*rx+cos*cv*ry)]
                radii=rng.uniform(*c['grain_radii'],2);height=float(rng.uniform(*c['grain_heights']));angle=float(rng.uniform(0,2*np.pi));extent=max(radii)*1.6;mask=(abs(xy[:,0]-center[0])<extent)&(abs(xy[:,1]-center[1])<extent)
                phases=np.linspace(0,2*np.pi,5,endpoint=False)+rng.uniform(-.25,.25,5);denoms=rng.uniform(.72,1.1,5);tilt=rng.uniform(-.15,.15,4)
                grain={'center':center,'radii':radii.tolist(),'height':height,'angle':angle,'phases':phases.tolist(),'denominators':denoms.tolist(),'tilt':tilt.tolist()};centers.append(grain)
                if not np.any(mask):continue
                xx=xy[mask,0]-center[0];yy=xy[mask,1]-center[1];s,co=np.sin(angle),np.cos(angle);gu=(xx*co+yy*s)/radii[0];gv=(-xx*s+yy*co)/radii[1];dist=np.full(len(xx),-100.)
                for phase,den in zip(phases,denoms):dist=np.maximum(dist,(gu*np.cos(phase)+gv*np.sin(phase))/den)
                ceiling=np.maximum(np.minimum(.64+tilt[0]*gu+tilt[1]*gv,.74+tilt[2]*gu+tilt[3]*gv),0);shape=ceiling*np.clip((1-dist)*3.5,0,1)
                local[mask]=np.maximum(local[mask],height*shape)
        field=np.maximum(field,local*gate);receipt.append({'source_record':index,'grains':centers,'generated_grain_count':len(centers),'cap_end_distance':c['cap_end_distance'],'cap_fade_distance':c['cap_fade_distance']})
    return field,receipt
