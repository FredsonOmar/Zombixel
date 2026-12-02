"""Supplementary offline checks on the existing mailbox; no build or publication."""
import copy, hashlib, importlib.util, itertools, json, sys
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/public-postal-mailbox'; MODEL=OUT/'corrected.glb'
EXPECTED='2f3a1a8acc8a37df3b515ece0b7e0b90cda65c14e118e85c90e00cd07ea8c848'
DEPS=['ferramentas/public_postal_mailbox/build.py','ferramentas/public_postal_mailbox/build_all.py','ferramentas/public_postal_mailbox/test_geometry.py','ferramentas/public_postal_mailbox/verify_repeatability.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name):
 s=importlib.util.spec_from_file_location('supp_'+name,HERE/(name+'.py')); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
G=load('test_geometry'); P=load('build_all'); V=load('verify_repeatability')
def rejected(fn):
 try: fn()
 except AssertionError: return
 raise AssertionError('mutation accepted')
def datum(parts):
 assert abs(float(G.pods.bounds(parts['Pad'])[0][1]))<G.TOL, 'pad datum'
 assert abs(min(float(G.pods.bounds(t)[0][1]) for t in parts.values()))<G.TOL, 'assembly datum'
def checks():
 assert sha(MODEL)==EXPECTED
 audit=G.pods.road.RoadAudit(MODEL); resources=audit.run(); assert not resources['errors']
 raw,_=G.pods.extract(audit); parts,_=G.match(raw)
 for triangles in parts.values(): G.shower.box_proof(triangles)
 base=G.material_and_tangent(audit)
 class Proxy:
  def __init__(self,doc): self.doc=doc
  def accessor(self,i): return audit.accessor(i)
 def mutation(fn):
  d=copy.deepcopy(audit.doc); fn(d); rejected(lambda:G.material_and_tangent(Proxy(d)))
 node=next(n for n in audit.doc['nodes'] if n.get('name')=='Pad'); mesh=node['mesh']; prim=audit.doc['meshes'][mesh]['primitives'][0]; mat=prim['material']; alt=next(i for i in range(len(audit.doc['materials'])) if i!=mat)
 mutation(lambda d:d['meshes'][mesh]['primitives'][0].__setitem__('material',alt))
 mutation(lambda d:d['materials'][mat]['pbrMetallicRoughness']['baseColorFactor'].__setitem__(0,0.01))
 mutation(lambda d:d['materials'][mat]['pbrMetallicRoughness'].__setitem__('roughnessFactor',0.01))
 controls=[]; noncontact=0
 for a,b,axis,sign in G.JOINTS:
  original=G.interface(parts,a,b,axis,sign); assert original
  keep=[i for i in range(3) if i!=axis]; plane=(G.B[a][1] if sign>0 else G.B[a][0])[axis]
  for name,other,direction in ((a,b,sign),(b,a,-sign)):
   ts=parts[name]; ns=G.pods.normals(ts); ots=parts[other]; ons=G.pods.normals(ots)
   faces=[t for i,t in enumerate(ots) if np.max(abs(t[:,axis]-plane))<=G.TOL and ons[i,axis]*(-direction)>.99999]
   for i,t in enumerate(ts):
    if np.max(abs(t[:,axis]-plane))>G.TOL or ns[i,axis]*direction<=.99999: continue
    overlap=sum(G.clip.projected_overlap(t[:,keep],q[:,keep]) for q in faces)
    changed=dict(parts); changed[name]=np.delete(ts,i,axis=0)
    if overlap>original['area_tolerance_m2']:
     assert G.interface(changed,a,b,axis,sign) is None,(a,b,name,i,overlap)
     controls.append({'joint':a+'/'+b,'part':name,'triangle':i,'overlap_m2':float(overlap)})
    else: noncontact+=1
    rejected(lambda:G.shower.box_proof(changed[name]))
 datum(parts)
 lifted={n:t+np.array([0,.03,0]) for n,t in parts.items()}; rejected(lambda:datum(lifted))
 lifted_pad=dict(parts);lifted_pad['Pad']=parts['Pad']+np.array([0,.03,0]);rejected(lambda:datum(lifted_pad))
 rays=[]
 for x,y in itertools.product((-.25,-.18,.18,.25),(.15,.25,.32)):
  origin=[x,y,.5]; direction=[0,0,-1]; assert G.first_hit(parts,origin,direction,1) is None
  blocker=np.array([[[x-.01,y-.01,.30],[x+.01,y-.01,.30],[x,y+.01,.30]]]); changed=dict(parts);changed['blocker']=blocker
  assert G.first_hit(changed,origin,direction,1)[1]=='blocker';rays.append([x,y])
 meta=json.loads((OUT/'candidate.asset.json').read_text(encoding='utf8')); V.check_hashes(meta)
 recipe_controls=0
 for field, required in [('recipe_hashes',V.RECIPE),('dependency_hashes',V.DEPENDENCIES)]:
  for remove in [None,*sorted(required)]:
   changed=copy.deepcopy(meta);changed[field]={} if remove is None else {k:v for k,v in changed[field].items() if k!=remove}
   try: V.check_hashes(changed)
   except ValueError: recipe_controls+=1
   else: raise AssertionError(('incomplete recipe accepted',field,remove))
 a,p=[json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json','production.json')]
 original_read=Path.read_text; original_mkdir=Path.mkdir
 class Reached(Exception): pass
 pipeline=[]
 def case(label,claim,production,valid):
  reached=[]; target=P.STAGING/'supplement-guard-never-created'
  def read(path,*args,**kw):
   if path==HERE/'ownership.json': return json.dumps(claim)
   if path==HERE/'production.json': return json.dumps(production)
   return original_read(path,*args,**kw)
  def mkdir(path,*args,**kw):
   reached.append('mkdir');raise Reached()
  def run(*args,**kw): reached.append('subprocess');raise Reached()
  with patch.object(Path,'read_text',read),patch.object(Path,'mkdir',mkdir),patch.object(P,'run',run),patch.object(sys,'argv',['build_all.py','--output',str(target)]):
   try:P.main()
   except Reached:
    assert valid and reached==['mkdir'],(label,reached)
   except RuntimeError:
    assert not valid and not reached,(label,reached)
   else:raise AssertionError(('guard did not stop',label))
  pipeline.append({'case':label,'reached':reached})
 for status in ('reserved','published_for_visual_review_not_engine_integrated'):case(status,{**a,'status':status},p,True)
 for key,value in [('owner','foreign'),('token','foreign'),('status','released')]:case(key,{**a,key:value},p,False)
 case('production_foreign_owner',a,{**p,'owner':'foreign'},False);case('production_foreign_token',a,{**p,'claim_token':'foreign'},False)
 assert sha(MODEL)==EXPECTED
 return {'materials_tangent_original_count':base['tangent_count'],'material_mutations':3,'interface_contact_triangle_controls':controls,'noncontact_triangles_not_required_red':noncontact,'absolute_datum_mutations':2,'underbody_free_rays_and_blockers':rays,'recipe_missing_controls':recipe_controls,'pipeline_lifecycle':pipeline,'box_integrity_separate':True,'limitations':['Finite static triangle samples and nominal recipe; not structural safety, physical behavior, collision certification or engine/runtime acceptance.']}
def main():
 import argparse
 global MODEL
 parser=argparse.ArgumentParser()
 parser.add_argument('model',type=Path)
 parser.add_argument('--report',type=Path,required=True)
 args=parser.parse_args()
 MODEL=args.model.resolve();report=args.report.resolve()
 if not MODEL.is_relative_to(OUT.resolve()) or not report.is_relative_to(OUT.resolve()) or report==MODEL:raise ValueError('model/report must be distinct owned staging paths')
 if report.exists(): raise FileExistsError(report)
 result={'passed':False,'sha256':None}
 try:
  result['sha256']=sha(MODEL);result['script_sha256']=sha(__file__);result['test_script_sha256']=sha(HERE/'test_supplement.py');result['dependency_hashes']={x:sha(ROOT/x) for x in DEPS};result.update(checks());result['passed']=True
 except Exception as e:result['error']=repr(e)
 with report.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
 print('PASS' if result['passed'] else 'FAIL',report,result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
