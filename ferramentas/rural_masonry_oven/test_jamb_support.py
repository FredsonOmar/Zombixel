"""Check both exported jamb undersides against actual slab triangles, in glTF space."""
import json, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from audit_glb import Audit
from audit_geometry import triangles,ray_hit

def main():
 p=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'assets/environment_3d/rural_masonry_oven/forno_alvenaria.glb'
 a=Audit(p);a.parse();parts=triangles(a)
 jambs=[(n,t) for n,t in parts if n.startswith('boca_ombreira')]
 slab=np.concatenate([t for n,t in parts if n.startswith('laje_suporte')]);assert len(jambs)==2
 samples=[]
 for name,tri in jambs:
  coords=tri.reshape(-1,3);lo=coords.min(axis=0);hi=coords.max(axis=0)
  for fx in (.2,.5,.8):
   for z in (.70,.85,1.0,1.12):
    x=lo[0]+fx*(hi[0]-lo[0]);origin=[float(x),1.10,z]
    j=ray_hit(tri,origin,[0,-1,0],.3);s=ray_hit(slab,origin,[0,-1,0],.3)
    assert j is not None and s is not None,(name,origin,j,s)
    gap=s-j;samples.append({'jamb':name,'x':float(x),'z':z,'gap':float(gap),'pass':abs(gap)<.0001})
 result={'model':str(p),'sha256':a.stats['sha256'],'tolerance':.0001,'samples':samples,'status':'PASS' if all(s['pass'] for s in samples) else 'FAIL','limitations':'24 finite samples on slab-covered footprint; front 0.01 overhang not independently supported; not structural certification.'}
 print(json.dumps(result,indent=2));return 0 if result['status']=='PASS' else 1
if __name__=='__main__':sys.exit(main())
