"""Targeted negative controls against the actual exported court triangles."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import candidate_qa as q
import geometry as g

model=Path(sys.argv[1]).resolve(); meshes=g.load_triangles(model); c=q.config(); tol=c['tolerance']; results=[]
def record(name,condition): results.append({'name':name,'detected':bool(condition)})
def moved(name,axis,delta):
    m=meshes[name].copy(); m[:,:,axis]+=delta; return m
for part,base in [('paint_west','slab'),('plate_south','slab'),('plate_north','slab'),('post_south','plate_south'),('post_north','plate_north')]:
    record(part+'_lift',not g.contact(moved(part,1,.02),meshes[base],1,1,tol))
    record(part+'_burial',not g.contact(moved(part,1,-.02),meshes[base],1,1,tol))
    remaining={k:v for k,v in meshes.items() if k!=base}
    record(part+'_support_removed',not (base in remaining and g.contact(remaining[part],remaining[base],1,1,tol)))
for side in ('south','north'):
    sign=-1 if side=='south' else 1
    for height in ('top','bottom'):
        name='attachment_%s_%s'%(side,height)
        record(name+'_post_separated',not g.contact(moved(name,2,-sign*.03),meshes['post_'+side],2,sign,tol))
        record(name+'_net_separated',not g.contact(moved(name,2,sign*.03),meshes['net_'+height],2,-sign,tol))
for j in (0,4,9):
    name='net_vertical_23_%02d'%j
    low='net_bottom' if j==0 else 'net_horizontal_%02d'%j
    high='net_top' if j==9 else 'net_horizontal_%02d'%(j+1)
    record(name+'_lower_separated',not g.contact(moved(name,1,.02),meshes[low],1,1,tol))
    record(name+'_upper_separated',not g.contact(moved(name,1,-.02),meshes[high],1,-1,tol))
record('whole_assembly_floats',abs(g.box_info(moved('slab',1,.1),tol)[0][1])>tol)
for name,tri in [('open_shell',meshes['slab'][:-1]),('duplicate_face',np.concatenate((meshes['slab'],meshes['slab'][:1]))),('reversed_shell',meshes['slab'][:,[0,2,1],:])]:
    try: g.box_info(tri,tol); failed=False
    except ValueError: failed=True
    record(name,failed)
alltri=np.concatenate(list(meshes.values())); p=c['openings'][22*10+4]
record('opening_initially_clear',not g.finite_hit(alltri,p['axis'],p['point'],p['start'],p['end'],tol))
# Move an actual vertical strand into this cell; add it to whole assembly.
strand=meshes['net_vertical_23_04']; center=(strand.min(axis=(0,1))+strand.max(axis=(0,1)))/2
block=strand.copy(); block[:,:,2]+=p['point'][2]-center[2]
record('opening_blocked_by_actual_strand',g.finite_hit(np.concatenate((alltri,block)),0,p['point'],p['start'],p['end'],tol))
p=c['strand_probes'][0]; record('strand_initially_hit',g.finite_hit(alltri,0,p['point'],p['start'],p['end'],tol))
record('finite_segment_does_not_extend',not g.finite_hit(alltri,0,p['point'],.1,.3,tol))
result={'model':str(model),'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'passed':all(x['detected'] for x in results),'checks':results,'note':'Targeted geometric controls on exported triangles; not full validate() runs for each mutation.'}
(q.OUT/'candidate-mutation-report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print('mutations',len(results),'passed',sum(x['detected'] for x in results),'failures',[x['name'] for x in results if not x['detected']]);sys.exit(0 if result['passed'] else 1)
