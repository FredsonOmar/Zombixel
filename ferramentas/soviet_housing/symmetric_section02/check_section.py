from pathlib import Path
import sys,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing/khrushchyovka_section01'));import caps
p=Path(sys.argv[1]);doc,blob=caps._read(p.read_bytes()); nodes=doc['nodes']; tris=0;degenerate=0;badnorm=0;badtan=0
for node in nodes:
 mesh=doc['meshes'][node['mesh']]
 for prim in mesh['primitives']:
  idx=caps._array(doc,blob,prim['indices']).reshape(-1,3);pos=caps._array(doc,blob,prim['attributes']['POSITION']);v=pos[idx].astype('f8');area=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1);tris+=len(idx);degenerate+=int((area<1e-10).sum())
  n=caps._array(doc,blob,prim['attributes']['NORMAL']);ln=np.linalg.norm(n,axis=1);badnorm+=int((~np.isfinite(n).all(axis=1)|(abs(ln-1)>1e-3)).sum())
  if 'TANGENT' in prim['attributes']:
   t=caps._array(doc,blob,prim['attributes']['TANGENT']);lt=np.linalg.norm(t[:,:3],axis=1);badtan+=int((~np.isfinite(t).all(axis=1)|(abs(lt-1)>1e-3)).sum())
claim=json.loads((ROOT/'output/soviet-housing-video-exterior/review-65/symmetric-section02/claim.json').read_text());protected={k:hashlib.sha256(Path(k).read_bytes()).hexdigest()==v for k,v in claim['protected'].items()}
names=[n['name'] for n in nodes];expected=[f'balcony_{f}_{x}_slab' for f in range(1,5) for x in (-6,6)];slots=all(x in names for x in expected);entry=all('entry_'+x in names for x in ['primary_entrance_brown_leaf','primary_left_mirrored_door90','primary_door_Uframe94','primary_canopy_top_finish75','primary_panel96_body']);report={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'triangle_instances':tris,'degenerate_triangles':degenerate,'bad_normal_vertices':badnorm,'bad_tangent_vertices':badtan,'balcony_slots_present':slots,'corrected_named_entry_present':entry,'protected_unchanged':all(protected.values()),'protected_failures':[k for k,v in protected.items() if not v]};print(json.dumps(report,indent=2));sys.exit(0 if all([not degenerate,not badnorm,not badtan,slots,entry,all(protected.values())]) else 1)
