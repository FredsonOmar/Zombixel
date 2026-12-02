"""Independent, read-only GLB checks; writes only independent-evidence.json."""
import hashlib, io, json, struct, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2]; O=R/'output/neighborhood-basketball-court'; expected='499dded6222789bf81f8137e41bc1f95d81af911b917e535d2337262e9587363'
def sha(b): return hashlib.sha256(b).hexdigest()
def parse(path):
 b=path.read_bytes(); magic,ver,length=struct.unpack_from('<4sII',b); assert (magic,ver,length)==(b'glTF',2,len(b)); chunks=[]; pos=12
 while pos<len(b):
  n,t=struct.unpack_from('<I4s',b,pos); assert n%4==0 and pos+8+n<=len(b); chunks.append((t,b[pos+8:pos+8+n],pos+8)); pos+=8+n
 assert pos==len(b) and len(chunks)==2 and chunks[0][0]==b'JSON' and chunks[1][0]==b'BIN\0'
 return b,json.loads(chunks[0][1]),chunks[1][1],chunks[1][2]
def run():
 p=O/'run3/court-corrected.glb'; b,g,buf,binbase=parse(p); raw,rg,rbuf,rbase=parse(O/'run3/court.glb'); assert sha(b)==expected
 assert len(buf)>=g['buffers'][0]['byteLength'] and len(buf)-g['buffers'][0]['byteLength']<=3
 component={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}; widths={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
 def acc(i):
  a=g['accessors'][i]; assert 'sparse' not in a and a['componentType'] in component and a['type'] in widths
  v=g['bufferViews'][a['bufferView']]; dt=np.dtype(component[a['componentType']]); n=widths[a['type']]; off=v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',n*dt.itemsize); end=off+(a['count']-1)*stride+n*dt.itemsize if a['count'] else off
  assert v['buffer']==0 and end<=v.get('byteOffset',0)+v['byteLength'] and end<=g['buffers'][0]['byteLength'] and off%dt.itemsize==0
  x=np.ndarray((a['count'],n),dtype=dt,buffer=buf,offset=off,strides=(stride,dt.itemsize)).copy(); assert np.isfinite(x).all(); return x
 stats=dict(primitives=0,triangles=0,vertices=0,corner_samples=0,position_degenerate=0,uv_degenerate=0,index_errors=0,normal_nonunit=0,tangent_nonunit=0,normal_tangent_nonorthogonal=0,handedness_mismatch=0,opposite_tangent=0,invalid_w=0,min_tangent_direction_dot=1.0,min_handedness_dot=1.0,max_abs_n_dot_t=0.0,max_normal_length_error=0.0,max_tangent_length_error=0.0)
 allowed=set()
 for mesh in g['meshes']:
  for pr in mesh['primitives']:
   assert pr.get('mode',4)==4; a=pr['attributes']; assert all(k in a for k in ['POSITION','NORMAL','TANGENT','TEXCOORD_0']); P,N,T,U=(acc(a[k]) for k in ['POSITION','NORMAL','TANGENT','TEXCOORD_0']); assert len(P)==len(N)==len(T)==len(U); ix=acc(pr['indices']).reshape(-1).astype(np.int64) if 'indices' in pr else np.arange(len(P)); assert len(ix)%3==0
   bad=int(np.count_nonzero(ix>=len(P))); stats['index_errors']+=bad; assert not bad
   stats['primitives']+=1; stats['vertices']+=len(P); stats['triangles']+=len(ix)//3
   nl=np.linalg.norm(N,axis=1); tl=np.linalg.norm(T[:,:3],axis=1); ortho=np.abs(np.sum(N*T[:,:3],axis=1)); stats['normal_nonunit']+=int(np.count_nonzero(np.abs(nl-1)>0.02)); stats['tangent_nonunit']+=int(np.count_nonzero(np.abs(tl-1)>0.02)); stats['normal_tangent_nonorthogonal']+=int(np.count_nonzero(ortho>0.02)); stats['invalid_w']+=int(np.count_nonzero(np.abs(np.abs(T[:,3])-1)>1e-6)); stats['max_abs_n_dot_t']=max(stats['max_abs_n_dot_t'],float(ortho.max())); stats['max_normal_length_error']=max(stats['max_normal_length_error'],float(np.max(np.abs(nl-1)))); stats['max_tangent_length_error']=max(stats['max_tangent_length_error'],float(np.max(np.abs(tl-1))))
   tri=ix.reshape(-1,3); e1=P[tri[:,1]]-P[tri[:,0]]; e2=P[tri[:,2]]-P[tri[:,0]]; du=U[tri[:,1]]-U[tri[:,0]]; dv=U[tri[:,2]]-U[tri[:,0]]; det=du[:,0]*dv[:,1]-du[:,1]*dv[:,0]; geo=np.linalg.norm(np.cross(e1,e2),axis=1); gd=geo<=1e-12; ud=np.abs(det)<=1e-12; stats['position_degenerate']+=int(gd.sum());stats['uv_degenerate']+=int(ud.sum()); valid=~(gd|ud); tri=tri[valid]; e1=e1[valid];e2=e2[valid];du=du[valid];dv=dv[valid];det=det[valid]
   if len(tri):
    tangent=(e1*dv[:,1,None]-e2*du[:,1,None])/det[:,None]; bitangent=(-e1*dv[:,0,None]+e2*du[:,0,None])/det[:,None]; tangent/=np.linalg.norm(tangent,axis=1)[:,None];bitangent/=np.linalg.norm(bitangent,axis=1)[:,None]; tv=T[tri,:3]; nv=N[tri]; w=T[tri,3]; td=np.sum(tv*tangent[:,None,:],axis=2); hd=np.sum(np.cross(nv,tv)*bitangent[:,None,:],axis=2)*w; stats['corner_samples']+=td.size;stats['opposite_tangent']+=int((td<0).sum());stats['handedness_mismatch']+=int((hd<=0).sum());stats['min_tangent_direction_dot']=min(stats['min_tangent_direction_dot'],float(td.min()));stats['min_handedness_dot']=min(stats['min_handedness_dot'],float(hd.min()))
   ta=g['accessors'][a['TANGENT']];v=g['bufferViews'][ta['bufferView']]; stride=v.get('byteStride',16); off=binbase+v.get('byteOffset',0)+ta.get('byteOffset',0)
   for i in range(ta['count']): allowed.update(range(off+i*stride+12,off+i*stride+16))
 changes=[i for i,(x,y) in enumerate(zip(raw,b)) if x!=y]; only_w=len(raw)==len(b) and all(i in allowed for i in changes)
 images=[]
 for i,im in enumerate(g.get('images',[])):
  assert 'bufferView' in im; v=g['bufferViews'][im['bufferView']]; data=buf[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]; image=Image.open(io.BytesIO(data)); image.load(); images.append({'index':i,'name':im.get('name'),'mime':im.get('mimeType'),'sha256':sha(data),'size':list(image.size),'mode':image.mode})
 rec=json.loads((O/'run3/source-record.json').read_text()); prov=json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text()); assets={x['asset_id']:x for x in prov['assets']}; sources=[]
 for s in rec['sources']:
  pp=R/s['path']; ref=assets[s['source']]['maps'][s['role']]; actual=sha(pp.read_bytes()); sources.append({**s,'actual_sha256':actual,'matches_record':actual==s['sha256'],'matches_manifest':ref['path']==s['path'] and ref['sha256']==actual,'license_matches_manifest':assets[s['source']]['license']==s['license']})
 reports={}
 for f in ['run3/raw-audit.json','run3/final-audit.json','run4/final-audit.json','geometric-report.json','geometric-staging-initial-report.json','geometric-staging-report.json','render-manifest.json']:
  q=json.loads((O/f).read_text()); checks=q.get('checks',[]); reports[f]={'sha256':sha((O/f).read_bytes()),'model_sha256':q.get('model_sha256',q.get('sha256')),'passed':q.get('passed',q.get('status')),'errors':q.get('errors',[]),'warnings_count':len(q.get('warnings',[])),'checks_count':len(checks),'failed_checks':[x for x in checks if isinstance(x,dict) and (x.get('passed') is False or x.get('status')=='FAIL')], 'limitations':q.get('limitations',[]),'error':q.get('error')}
 sourcesafe=subprocess.run([sys.executable,'-B','-c',"import importlib.util; p=r'"+str(R/'ferramentas/neighborhood_basketball_court/build.py')+"'; s=importlib.util.spec_from_file_location('court_build',p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print('import_ok')"],capture_output=True,text=True,cwd=R)
 result={'scope':'Independent CPU local-coordinate triangle/UV check; no Godot, renderer, physics or gameplay certification. Direction check detects opposite rather than angular deviations. Degeneracy threshold 1e-12, unit/orthogonality tolerance 0.02.','target':str(p),'sha256':sha(b),'container':{'version':2,'size_bytes':len(b),'chunks':['JSON','BIN'],'declared_buffer_bytes':g['buffers'][0]['byteLength'],'meshes':len(g['meshes']),'accessors':len(g['accessors']),'materials':len(g.get('materials',[]))},'statistics':stats,'images':images,'provenance':sources,'authored_albedo':{'expected':rec['authored_albedo_sha256'],'actual':sha((O/'court_albedo.png').read_bytes())},'builder':{'recorded_sha256':rec['builder_sha256'],'actual_sha256':sha((R/'ferramentas/neighborhood_basketball_court/build.py').read_bytes()),'import_returncode':sourcesafe.returncode,'import_stdout':sourcesafe.stdout.strip(),'import_stderr':sourcesafe.stderr.strip(),'qualification':'import executed with bytecode disabled; no scene operations on import; not a monitored filesystem sandbox'},'reproducibility_existing_runs':{'run3_raw':sha(raw),'run4_raw':sha((O/'run4/court.glb').read_bytes()),'run3_final':sha(b),'run4_final':sha((O/'run4/court-corrected.glb').read_bytes()),'same_raw':raw==(O/'run4/court.glb').read_bytes(),'same_final':b==(O/'run4/court-corrected.glb').read_bytes(),'qualification':'comparison of existing independent build outputs, not a fresh rebuild'},'repair_diff':{'changed_bytes':len(changes),'only_tangent_w_bytes':only_w},'reports':reports}
 (O/'independent-evidence.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8'); print(json.dumps({k:result[k] for k in ['statistics','images','repair_diff','reproducibility_existing_runs','builder']},indent=2))
if __name__=='__main__':run()
