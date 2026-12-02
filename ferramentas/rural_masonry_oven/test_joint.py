"""Sample transformed exported facade/vault contacts and preserve the open mouth."""
import json, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from audit_glb import Audit
from audit_geometry import triangles,ray_hit

def main():
 path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'assets/environment_3d/rural_masonry_oven/forno_alvenaria.glb'
 a=Audit(path);a.parse();parts=triangles(a)
 fac=np.concatenate([t for n,t in parts if n.startswith('fachada_preenchimento')]);dome=np.concatenate([t for n,t in parts if n.startswith('abobada_segmento')]);alltri=np.concatenate([t for _,t in parts]);samples=[]
 for x in [-.755,-.75,-.74,-.73,-.72,-.70,.70,.72,.73,.74,.75,.755]:
  f=ray_hit(fac,[x,2.3,.67],[0,-1,0],2);d=ray_hit(dome,[x,1.22,.67],[0,1,0],1)
  assert f is not None and d is not None,(x,f,d)
  gap=1.22+d-(2.3-f);samples.append({'x':x,'gap':gap,'pass':abs(gap)<0.0001})
 mouth=[]
 for x in (-.2,0,.2):
  for y in (1.10,1.25,1.38):
   hit=ray_hit(alltri,[x,y,1.3],[0,0,-1],3);mouth.append({'x':x,'y':y,'distance':hit,'pass':hit is not None and 2.05<hit<2.2})
 cap=np.array([[[-.36,1.02,1.17],[.36,1.02,1.17],[.36,1.55,1.17]],[[-.36,1.02,1.17],[.36,1.55,1.17],[-.36,1.55,1.17]]]);blocked=ray_hit(np.concatenate([alltri,cap]),[0,1.25,1.3],[0,0,-1],3)
 result={'model':str(path),'sha256':a.stats['sha256'],'samples':samples,'mouth':mouth,'cap_control':blocked,'status':'PASS' if all(s['pass'] for s in samples+mouth) and blocked is not None and blocked<.2 else 'FAIL','limitations':'Finite samples, transformed triangles, no exhaustive closure or physical certification.'}
 print(json.dumps(result,indent=2));return 0 if result['status']=='PASS' else 1
if __name__=='__main__':sys.exit(main())
