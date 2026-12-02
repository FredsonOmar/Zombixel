"""Candidate-specific exported GLB audit and targeted negative mutations."""
import copy, hashlib, json, sys
from pathlib import Path
import numpy as np
import geometry as g

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/outdoor-volleyball-court'

def config():
    paint=['paint_'+n for n in ('west','east','south','north','center','attack_w','attack_e')]
    posts=['post_south','post_north']; plates=['plate_south','plate_north']
    net=['net_bottom','net_top']+['net_horizontal_%02d'%j for j in range(1,10)]+['net_vertical_%02d_%02d'%(i,j) for i in range(46) for j in range(10)]
    attachments=['attachment_%s_%s'%(side,height) for side in ('south','north') for height in ('bottom','top')]
    supports=[]
    def s(a,b,axis=1,sign=1): supports.append(dict(upper=a,lower=b,axis=axis,sign=sign))
    for n in paint+plates: s(n,'slab')
    for a,b in zip(posts,plates): s(a,b)
    for i in range(46):
        for j in range(10):
            n='net_vertical_%02d_%02d'%(i,j)
            s(n,'net_bottom' if j==0 else 'net_horizontal_%02d'%j)
            s(n,'net_top' if j==9 else 'net_horizontal_%02d'%(j+1),1,-1)
    for side in ('south','north'):
        for height in ('bottom','top'):
            n='attachment_%s_%s'%(side,height)
            s(n,'post_'+side,2,-1 if side=='south' else 1)
            s(n,'net_'+height,2,1 if side=='south' else -1)
    # Segments cross entire assembled net and posts, not only selected mesh.
    def ray(z,y): return dict(axis=0,point=[0,y,z],start=-.3,end=.3)
    openings=[ray(-4.4+i*.2,1.508+j*.096) for i in range(45) for j in range(10)]
    strand=[ray(-4.5+i*.2,1.508+j*.096) for i in (1,12,23,35,44) for j in (0,4,9)]
    return dict(tolerance=.0001,slab='slab',paint=paint,posts=posts,baseplates=plates,net=net,attachments=attachments,supports=supports,openings=openings,strand_probes=strand)

def main():
    model=Path(sys.argv[1]).resolve(); label=sys.argv[2] if len(sys.argv)>2 else 'candidate'
    meshes=g.load_triangles(model); c=config()
    result=g.validate(meshes,c)
    result.update(model=str(model),sha256=hashlib.sha256(model.read_bytes()).hexdigest(),role_counts={k:len(c[k]) for k in ('paint','posts','baseplates','net','attachments')},support_count=len(c['supports']))
    (OUT/(label+'-geometry-report.json')).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print('passed',result['passed'],'errors',len(result['errors']),'first',result['errors'][:8],flush=True)
    return 0 if result['passed'] else 1
if __name__=='__main__': sys.exit(main())
