"""Independent exported-interface checks for the corrected raw entrance."""
from pathlib import Path
import hashlib,io,json,sys
import numpy as np
from PIL import Image,ImageStat
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v8-entrance'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def load(name):
 a=Audit(BASE/name/'entrance.glb');r=a.run()
 if r['errors']:raise RuntimeError(r['errors'])
 return a

def points(a,name):
 n=next(n for n in a.doc['nodes'] if n['name']==name)
 out=[]
 for p in a.doc['meshes'][n['mesh']]['primitives']:
  pos=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel();q=pos[ids][:,[0,2,1]]*np.array([1,-1,1]);out.extend(q)
 return np.array(out)

def cross_offset(a):
 return min(points(a,'V8 Entrance cross rail '+str(i))[:,1].min()-points(a,'V8 Entrance jamb '+str(j))[:,1].min() for i in range(4) for j in range(4))

def paper(a):
 parts=[]
 for n in a.doc['nodes']:
  if 'notice ' in n['name'] and 'abstract' not in n['name']:
   p=points(a,n['name']);parts.append({'node':n['name'],'thickness':float(p[:,1].max()-p[:,1].min()),'rear_to_glass_gap':float(-3.315-p[:,1].max())})
 return parts

def image_mean(a):
 im=next(im for im in a.doc['images'] if 'glazing approximation' in im['name'])
 with Image.open(io.BytesIO(bytes(a.view(im['bufferView'])[0]))) as image:image.load();return ImageStat.Stat(image.convert('RGB')).mean

if __name__=='__main__':
 path=BASE/'interface-checks-final.json'
 if path.exists():raise FileExistsError(path)
 a=load('raw-a');b=load('raw-b');c=load('raw-c');checks={}
 off=cross_offset(c);checks['crossings_not_coplanar_RED_a_GREEN_c']=bool(abs(cross_offset(a))<1e-8 and .0019<off<.0021)
 papers=paper(c);checks['notice_thin_contact_RED_b_GREEN_c']=bool(any(p['rear_to_glass_gap']>.02 for p in paper(b)) and len(papers)==9 and all(.0013<p['thickness']<.0015 and 0<=p['rear_to_glass_gap']<.0002 for p in papers))
 mean=image_mean(c);checks['encoded_glass_signal_RED_a_GREEN_c']=bool(max(image_mean(a))<50 and min(mean)>70 and max(mean)<160)
 pull=points(c,'V8 Entrance left vertical pull');supports=[points(c,'V8 Entrance pull mounting '+str(i)) for i in range(2)]
 checks['finite_pull_support_and_leaf_contact']=bool(all(p[:,1].min()<pull[:,1].max() and p[:,1].max()>-3.402 and p[:,2].min()>pull[:,2].min() and p[:,2].max()<pull[:,2].max() for p in supports))
 left=points(c,'V8 Entrance leaf raised vertical 0');right=points(c,'V8 Entrance leaf raised vertical 1')
 checks['leaf_horizontal_profiles_overlap_actual_vertical_ends']=bool(all(points(c,'V8 Entrance leaf raised horizontal '+str(i))[:,0].min()<=left[:,0].max() and points(c,'V8 Entrance leaf raised horizontal '+str(i))[:,0].max()>=right[:,0].min() for i in range(3)))
 result={'checks':checks,'passed':all(checks.values()),'count':len(checks),'raw_sha256':hashlib.sha256((BASE/'raw-c/entrance.glb').read_bytes()).hexdigest(),'crossbar_front_offset_m':float(off),'notice_parts':papers,'glaze_encoded_RGB_mean':mean,'limits':'Finite axis-aligned attachment/interface samples; not an operable mechanism, exhaustive intersection proof, real glass optics or reference fidelity measurement.'}
 path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
 if not result['passed']:raise SystemExit(1)
