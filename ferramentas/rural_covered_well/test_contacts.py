"""Sample transformed final GLB contacts, not engineering certification.
Run from any directory: python ferramentas/rural_covered_well/test_contacts.py
Writes only output/rural-covered-well/contact-tests.json; exits nonzero on failure.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from audit_glb import Audit
from audit_geometry import triangles, ray_hit

MODEL=ROOT/'assets/environment_3d/rural_covered_well/poco_rural.glb'
OUT=ROOT/'output/rural-covered-well/contact-tests.json'
claim=json.loads((ROOT/'ferramentas/rural_covered_well/ownership.json').read_text())
assert (claim.get('id'),claim.get('owner'),claim.get('token')) == ('rural_covered_well','modular-staircase-waiting-restroom-chapel-sequence','13965359a1f6488abc7c1c89b2ee268a')
a=Audit(MODEL); a.parse(); assert not a.errors, a.errors
parts=dict(triangles(a)); assert len(parts)==len(triangles(a)), 'duplicate node name'
results=[]
def check(name,condition,**details):
 results.append(dict(name=name,passed=bool(condition),**details))
def ray(name,origin,direction,length):
 assert name in parts,name
 return ray_hit(parts[name],origin,direction,length)
def hits(names,origin,direction,length):
 return {n:ray(n,origin,direction,length) for n in names}
# Ground is the y=0 reference plane: no separate ground mesh is present.
for suffix,x in [('',-1.13),('.001',1.13)]:
 foot='sapata'+suffix; post='esteio'+suffix; support='apoio_cobertura'+suffix
# Supports are tested with actual surface pairs, not their AABBs.
 for dx in (-.07,0,.07):
  for dz in (-.08,0,.08):
   origin=[x+dx,.40,dz]; post_d=ray(post,origin,[0,-1,0],.2); foot_d=ray(foot,origin,[0,-1,0],.2)
   # The origin is inside the post: its downward ray finds its bottom face.
   gap=None if post_d is None or foot_d is None else post_d-foot_d
   check('esteio_sapata',gap is not None and abs(gap)<=.001,side=x,origin=origin,measured_gap=gap)
 # Test foot bottom and contact with reference ground at 9 interior points.
 for dx in (-.1,0,.1):
  for dz in (-.13,0,.13):
   d=ray(foot,[x+dx,.05,dz],[0,-1,0],.1)
   y=None if d is None else .05-d
   check('sapata_solo_referencia',y is not None and abs(y)<=.001,side=x,y=y)
 for dx in (-.06,0,.06):
  for dz in (-.06,0,.06):
   o=[x+dx,2.70,dz]; p=ray(post,o,[0,1,0],.1); t=ray('travessa',o,[0,1,0],.2)
   check('esteio_travessa',p is not None and t is not None and abs(p-t)<=.001,side=x,post_distance=p,beam_distance=t)
   o=[x+dx,2.86,dz]; t=ray('travessa',o,[0,1,0],.1); s=ray(support,o,[0,1,0],.1)
   check('travessa_apoio_cobertura',t is not None and s is not None and abs(t-s)<=.001,side=x,beam_distance=t,support_distance=s)
 # Axle/bearing centerline sample: penetration into both actual surfaces,
 # with common interior line and both surfaces enclosing that line.
 bearing='mancal'+suffix
 for yy in (1.70,1.74,1.78):
  for zz in (-.03,0,.03):
   o=[x,yy,zz-0.2]; back=[x,yy,zz+0.2]
   ds=hits([post,bearing,'rolo'],o,[0,0,1],.4)
   rev=hits([post,bearing,'rolo'],back,[0,0,-1],.4)
   overlap=None if any(v is None for v in list(ds.values())+list(rev.values())) else .4-max(ds.values())-max(rev.values())
   check('eixo_mancal_esteio',overlap is not None and overlap>=.001,side=x,y=yy,z=zz,forward=ds,reverse=rev,common_overlap=overlap)
# Rafters follow each slope; at five stations on each, upward rays hit roof
# within 12 cm. Rays originate inside the rafter rather than below other pieces.
for roof,rafter,x,sign in [('agua_telhado','caibro',-1.13,1),('agua_telhado','caibro.001',1.13,1),('agua_telhado.001','caibro.002',-1.13,-1),('agua_telhado.001','caibro.003',1.13,-1)]:
 for z0 in (.12,.30,.50,.70,.88):
  z=sign*z0; y=3.30-.58*z0
  low=[x,y-.15,z]; high=[x,y+.15,z]
  roof_up=ray(roof,low,[0,1,0],.4); rafter_down=ray(rafter,high,[0,-1,0],.4)
  gap=None if roof_up is None or rafter_down is None else (y-.15+roof_up)-(y+.15-rafter_down)
  check('telhado_caibro',gap is not None and gap<=.001,roof=roof,rafter=rafter,z=z,signed_gap=gap,roof_up=roof_up,rafter_down=rafter_down)
# Supports must meet both rafter and roof at the ridge; center rays and offset.
for suffix,x,rafters in [('',-1.13,['caibro','caibro.002']),('.001',1.13,['caibro.001','caibro.003'])]:
 for n in rafters:
  d=ray(n,[x,3.20,0],[0,1,0],.2)
  check('apoio_caibro',d is not None and d<=.10,rafter=n,distance=d)
# Rope: intersect end cap rays through real roll and handle. Gaps <=1 mm;
# rope cylinder overlaps both, rather than relying on AABB proximity.
for n,start,direction,length in [('rolo',[0,1.60,0],[0,1,0],.2),('corda',[0,1.60,0],[0,1,0],.2),('corda',[0,.95,0],[0,-1,0],.15),('alca_balde',[0,.95,0],[0,-1,0],.15),('alca_balde.001',[0,.95,0],[0,-1,0],.15)]:
 d=ray(n,start,direction,length); check('corda_extremos_superficies',d is not None,node=n,distance=d)
roll=ray('rolo',[0,1.60,0],[0,1,0],.2); rope=ray('corda',[0,1.60,0],[0,1,0],.2)
# From inside rope, upward hit on roll must occur before rope's upper cap.
check('corda_conectada_rolo',roll is not None and rope is not None and roll<=rope+.001,roll_distance=roll,rope_cap_distance=rope)
rp=ray('corda',[0,.95,0],[0,-1,0],.15)
for n in ('alca_balde','alca_balde.001'):
 top=ray(n,[0,.95,0],[0,-1,0],.2); bottom=ray(n,[0,.80,0],[0,1,0],.2)
 overlap=None if top is None or bottom is None or rp is None else .95-top-max(.80+bottom,.95-rp)
 check('corda_conectada_alca',overlap is not None and overlap>=.001,node=n,overlap_m=overlap)
for x,n in [(-.22,'alca_balde'),(.22,'alca_balde.001')]:
 names=[n,'balde_aro']; down=hits(names,[x,.95,0],[0,-1,0],.4); up=hits(names,[x,.55,0],[0,1,0],.4)
 overlap=None if any(v is None for v in list(down.values())+list(up.values())) else .4-max(down.values())-max(up.values())
 check('alca_presa_ao_balde',overlap is not None and overlap>=.001,side=x,overlap_m=overlap)
# Check sampled rope path and bucket against masonry triangles, accounting for
# rope radius; segment is through the well opening, with no wall crossings.
blockers=['base_anel','parede_poco','capeamento']
for dx,dz in [(0,0),(.022,0),(-.022,0),(0,.022),(0,-.022)]:
 ds=hits(blockers,[dx,.89,dz],[0,1,0],.77)
 check('corda_sem_cruzar_alvenaria',all(v is None for v in ds.values()),offset=[dx,dz],hits=ds)
# Bucket radial clearance: rays in the horizontal plane from inside bucket,
# hit bucket first, then masonry; this is sampled and not an exact global clearance.
for y in (.36,.50,.69):
 for angle in np.linspace(0,2*np.pi,16,endpoint=False):
  d=[float(np.cos(angle)),0,float(np.sin(angle))]; origin=[0,y,0]
  b=ray('balde_parede',origin,d,1.5); wall=hits(blockers,origin,d,1.5)
  walls=[v for v in wall.values() if v is not None]; w=min(walls) if walls else None
  check('balde_folga_alvenaria',b is not None and w is not None and w-b>=.01,y=y,angle_rad=float(angle),bucket_distance=b,wall_distance=w,clearance=None if b is None or w is None else w-b)
sha=hashlib.sha256(MODEL.read_bytes()).hexdigest()
report={'model':str(MODEL.relative_to(ROOT)),'sha256':sha,'status':'PASS_SAMPLED_ONLY' if all(r['passed'] for r in results) else 'FAIL','counts':{'checks':len(results),'failed':sum(not r['passed'] for r in results)},'tolerances':{'ground_and_face_gap_max_m':.001,'roof_rafter_signed_gap_max_m':.001,'bearing_handle_common_overlap_min_m':.001,'ridge_support_ray_max_m':.10,'roll_rope_gap_max_m':.001,'bucket_masonry_min_clearance_m':.01},'limitations':['GLB active-scene world transformed triangles; finite rays only, no global collision proof.','Ground is an assumed y=0 reference plane, not a ground mesh.','Bearing/roll/post ray co-intersection is sampled, not functional mechanical clearance or joints.','Roof/rafter samples do not establish structural strength, physical load transfer, safety or stability.','No engine import, rendered appearance, gameplay, physics or aesthetic approval tested.'],'checks':results}
OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'sha256':sha,'counts':report['counts'],'failed':[r for r in results if not r['passed']]},indent=2))
sys.exit(0 if report['counts']['failed']==0 else 1)
