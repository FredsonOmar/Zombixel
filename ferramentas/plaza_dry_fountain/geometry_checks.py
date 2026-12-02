"""Closed-mesh, contact and cavity checks on actual transformed fountain GLB."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import sys
import numpy as np
from validate import load_glb,accessor,instances,vertical_hits
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/plaza_dry_fountain/chafariz_seco.glb'
OUT=ROOT/'output/plaza-dry-fountain'

def surface_below(triangles,points,start,lo,hi):
    samples=[]
    for x,z in points:
        hits=vertical_hits(triangles,x,z,start)
        y=float(hits[0]) if len(hits) else None
        samples.append({'x':x,'z':z,'first_y':y,'passed':y is not None and lo<=y<=hi})
    return {'passed':all(v['passed'] for v in samples),'samples':samples}

def run(path=MODEL):
    doc,blob,raw=load_glb(path);objects=[];closures=[]
    for i,node,matrix in instances(doc):
        chunks=[]
        for p in doc['meshes'][node['mesh']]['primitives']:
            pts=accessor(doc,blob,p['attributes']['POSITION']).astype(float)
            world=(np.c_[pts,np.ones(len(pts))]@matrix.T)[:,:3]
            indices=accessor(doc,blob,p['indices']).ravel().astype(int).reshape(-1,3)
            chunks.append(world[indices])
        tri=np.concatenate(chunks);edges=Counter();orientation=Counter()
        for face in tri:
            v=[tuple(np.round(p,6)) for p in face]
            for a,b in zip(v,v[1:]+v[:1]):
                edges[tuple(sorted((a,b)))]+=1
                orientation[(a,b)]+=1
        closed=all(n==2 for n in edges.values())
        consistent=all(orientation[(a,b)]==orientation[(b,a)] for a,b in orientation)
        volume=float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6)
        closures.append({'name':node['name'],'closed':closed,'consistent_winding':consistent,'signed_volume':volume,'passed':closed and consistent and volume>1e-8})
        objects.append({'name':node['name'],'tri':tri,'bounds':[tri.min(axis=(0,1)),tri.max(axis=(0,1))]})
    def select(prefix):return [o for o in objects if o['name'].startswith(prefix)]
    def triangles(obs):return np.concatenate([o['tri'] for o in obs])
    alltri=triangles(objects)
    # All geometry, not only the basin, must leave both cavity sample regions clear.
    tankpts=[(r*math.cos(2*math.pi*i/16),r*math.sin(2*math.pi*i/16)) for r in (.95,1.20,1.45) for i in range(16)]
    tank=surface_below(alltri,tankpts,.80,.299,.301)
    bowlpts=[(r*math.cos(2*math.pi*i/16),r*math.sin(2*math.pi*i/16)) for r in (.20,.40,.60) for i in range(16)]
    bowl=surface_below(alltri,bowlpts,1.90,1.48,1.70)
    # Verify the exact same observer detects a cover inserted above the cavity.
    cover=np.array([[[-.8,1.80,-.8],[.8,1.80,-.8],[.8,1.80,.8]],[[-.8,1.80,-.8],[.8,1.80,.8],[-.8,1.80,.8]]])
    blocked=surface_below(np.concatenate([alltri,cover]),bowlpts,1.90,1.48,1.70)
    foot=select('Pedestal foot')[0];column=select('Column')[0];bowlob=select('Bowl')[0];base=select('Base slab')[0]
    contacts=[]
    # Bounds establish touching planes; rays check actual supporting surfaces.
    for label,upper,lower,radii,target in [('foot/base',foot,base,[.1,.3],.30),('column/foot',column,foot,[.1,.2,.3],.40),('bowl/column',bowlob,column,[.1,.2],1.35)]:
        points=[(r*math.cos(2*math.pi*i/8),r*math.sin(2*math.pi*i/8)) for r in radii for i in range(8)]
        support=surface_below(lower['tri'],points,target+.005,target-1e-5,target+1e-5)
        bottom=float(upper['bounds'][0][1]);contacts.append({'label':label,'upper_bottom':bottom,'lower_expected_top':target,'support':support,'passed':abs(bottom-target)<1e-5 and support['passed']})
    report={'model_sha256':hashlib.sha256(raw).hexdigest(),'closure_weld_tolerance':1e-6,'closure':closures,'tank_cavity':tank,'bowl_cavity':bowl,'blocked_bowl_negative_control_rejected':not blocked['passed'],'contacts':contacts,'segment_counts':{'masonry':len(select('Tank masonry segment')),'coping':len(select('Coping block'))},'limitations':'Finite rays/point welding and signed volumes are not self-intersection, solid-occupancy, physics or navigation certification'}
    report['passed']=all(x['passed'] for x in closures) and tank['passed'] and bowl['passed'] and not blocked['passed'] and all(x['passed'] for x in contacts) and report['segment_counts']=={'masonry':24,'coping':24}
    return report

if __name__=='__main__':
    report=run();OUT.mkdir(exist_ok=True);(OUT/'geometry-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'closure_failed':[x for x in report['closure'] if not x['passed']],'tank':report['tank_cavity']['passed'],'bowl':report['bowl_cavity']['passed'],'blocked_control_rejected':report['blocked_bowl_negative_control_rejected'],'contacts':[{k:v for k,v in x.items() if k!='support'} for x in report['contacts']],'segments':report['segment_counts']},indent=2))
    raise SystemExit(0 if report['passed'] else 1)
