"""Reproducible two-run build, measured guarded tangent repair, audit and publish."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/rural-masonry-oven';MODEL=ROOT/'assets/environment_3d/rural_masonry_oven/forno_alvenaria.glb'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'ferramentas/rural_chapel'))
from audit_glb import Audit
from audit_geometry import triangles,ray_hit
import numpy as np

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def owner():
 c=json.loads((ROOT/'ferramentas/rural_masonry_oven/ownership.json').read_text(encoding='utf-8'));assert c['asset_id']=='rural_masonry_oven' and c['owner']=='water-tower-footbridge-continuous-structures'
def correction(raw,candidate):
 a=Audit(raw);a.parse();a.images();a.primitives();t=a.stats['totals']
 if not a.errors:
  candidate.write_bytes(raw.read_bytes());return {'raw_sha256':sha(raw),'raw_totals':t,'candidate_sha256':sha(candidate),'changed_w':0}
 assert all('tangent handedness mismatches UV' in x for x in a.errors),a.errors
 assert t['tangent_samples']==t['tangent_handedness_bad']>0 and all(t[k]==0 for k in ['tangent_direction_bad','degenerate_geometry','degenerate_uv','tangent_bad','normal_bad']),t
 data=bytearray(raw.read_bytes());start=28+struct.unpack_from('<I',data,12)[0];ids={p['attributes']['TANGENT'] for m in a.doc['meshes'] for p in m['primitives']};changed=0
 for i in ids:
  ac=a.doc['accessors'][i];v=a.doc['bufferViews'][ac['bufferView']];assert ac['componentType']==5126 and ac['type']=='VEC4'
  for j in range(ac['count']):
   off=start+v.get('byteOffset',0)+ac.get('byteOffset',0)+j*v.get('byteStride',16)+12;w=struct.unpack_from('<f',data,off)[0];assert abs(w)==1;struct.pack_into('<f',data,off,-w);changed+=1
 candidate.write_bytes(data);audit=Audit(candidate).run();assert not audit['errors'],audit['errors'];return {'raw_sha256':sha(raw),'raw_totals':t,'candidate_sha256':sha(candidate),'changed_w':changed}
def main():
 owner();OUT.mkdir(parents=True,exist_ok=True);rounds=[]
 for i in range(2):
  with (OUT/f'build-{i+1}.log').open('w',encoding='utf-8') as f:subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(ROOT/'ferramentas/rural_masonry_oven/build.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=900)
  rounds.append(correction(OUT/'oven_raw.glb',OUT/'oven_candidate.glb'))
 assert rounds[0]['candidate_sha256']==rounds[1]['candidate_sha256'];owner();MODEL.parent.mkdir(parents=True,exist_ok=True);MODEL.write_bytes((OUT/'oven_candidate.glb').read_bytes())
 a=Audit(MODEL);audit=a.run();assert not audit['errors'];parts=triangles(a);alltri=np.concatenate([t for _,t in parts]);pts=alltri.reshape(-1,3);lo=pts.min(axis=0);hi=pts.max(axis=0)
 checks=[]
 # glTF source x,y,z -> x,z,-y; cast from front towards back, first hit must be rear.
 for x in (-.2,0,.2):
  for y in (1.10,1.25,1.38):
   hit=ray_hit(alltri,[x,y,1.3],[0,0,-1],3); checks.append({'name':'boca_ate_fundo','origin':[x,y,1.3],'distance':hit,'pass':hit is not None and 2.05<hit<2.2})
 # same observer detects artificial front cap
 cap=np.array([[[-.36,1.02,1.17],[.36,1.02,1.17],[.36,1.55,1.17]],[[-.36,1.02,1.17],[.36,1.55,1.17],[-.36,1.55,1.17]]])
 blocked=ray_hit(np.concatenate([alltri,cap]),[0,1.25,1.3],[0,0,-1],3);checks.append({'name':'controle_tampado_rejeitado','distance':blocked,'pass':blocked is not None and blocked<.2})
 # Explicitly sample slab on base and refractory floor on slab.
 for name,node,origin,expected in [('laje_sobre_base','base_assentada',[.5,.91,0],.05),('piso_sobre_laje','laje_suporte',[.5,1.0,0],.04)]:
  hit=ray_hit(np.concatenate([t for n,t in parts if n.startswith(node)]),origin,[0,-1,0],.2)
  checks.append({'name':name,'distance':hit,'pass':hit is not None and abs(hit-expected)<.005})
 # sample supports: dome side walls to slab; chimney down into vault.
 for x in (-.84,.84):
  hit=ray_hit(np.concatenate([t for n,t in parts if n.startswith('laje_suporte')]),[x,1.015,0],[0,-1,0],.2);checks.append({'name':'apoio_abobada','distance':hit,'pass':hit is not None and hit<.06})
 hit=ray_hit(np.concatenate([t for n,t in parts if n.startswith('abobada_segmento')]),[0,2.02,-.15],[0,-1,0],.4);checks.append({'name':'chamine_interseca_abobada','distance':hit,'pass':hit is not None and hit<.3})
 geometry={'sha256':sha(MODEL),'checks':checks,'status':'PASS' if all(x['pass'] for x in checks) else 'FAIL','limitations':['Amostras finitas; sem certificacao fisica ou colisao.']};(OUT/'geometry.json').write_text(json.dumps(geometry,indent=2),encoding='utf-8');assert geometry['status']=='PASS',geometry
 sources=json.loads((OUT/'source-records.json').read_text());assert all(sha(ROOT/s['path'])==s['sha256'] for s in sources)
 meta={'id':'rural_masonry_oven','label':'Forno rural de alvenaria','sha256':sha(MODEL),'meshes':len(a.doc['meshes']),'triangles':audit['stats']['totals']['triangles'],'images':len(audit['stats']['images']),'bounds_gltf_xyz':[lo.tolist(),hi.tolist()],'dimensions_m_gltf_xyz':(hi-lo).tolist(),'sources':sources,'recipe':'ferramentas/rural_masonry_oven/build_all.py','aesthetic_approval':'pending','method':'script local Mixar/bpy'}
 MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
 for name,data in [('final-audit',audit),('determinism',{'rounds':rounds,'byte_identical':True,'sha256':sha(MODEL)})]:(OUT/(name+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
 print(json.dumps(meta,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
