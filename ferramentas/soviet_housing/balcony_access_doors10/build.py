"""Local deterministic balcony-access door derivative; fresh claimed outputs only."""
from pathlib import Path
import copy, hashlib, importlib.util, json, math, sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-access-doors10'
sys.path.insert(0, str(ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01'))
import validate_section as q

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec); spec.loader.exec_module(obj)
    return obj
wings = load('door_wings_helper', ROOT/'ferramentas/soviet_housing/canopy_wings08/build.py')
variants = load('door_glb_helper', ROOT/'ferramentas/soviet_housing/balcony_variants06/build.py')

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    if len(sys.argv) != 2: raise SystemExit('usage: build.py <fresh raw-a or raw-b>')
    target = Path(sys.argv[1]).resolve()
    if target not in ((UNIT/'raw-a').resolve(), (UNIT/'raw-b').resolve()) or target.exists():
        raise RuntimeError('fresh raw-a or raw-b in owned namespace required')
    claim = json.loads((UNIT/'claim.json').read_text(encoding='utf-8'))
    if (claim['owner'], claim['unit']) != ('soviet-housing-conversation-video-exterior','balcony-access-doors10'):
        raise RuntimeError('claim mismatch')
    for path, expected in claim['protected'].items():
        if sha(path) != expected: raise RuntimeError('protected hash changed: '+path)
    if sha(claim['source_model']) != claim['source_sha256']: raise RuntimeError('source hash mismatch')
    old, binary = q.read(claim['source_model']); doc=copy.deepcopy(old); blob=bytearray(binary)
    roots = doc['scenes'][doc.get('scene',0)]['nodes']
    names = {i:doc['nodes'][i].get('name','') for i in roots}
    disabled=[]; sill=[]
    for floor in range(1,5):
        for side, num in [('left',1),('right',5)]:
            prefix=f'window_{floor}_{side}_6_'
            window=[i for i,n in names.items() if n.startswith(prefix)]
            assert len(window)==12,(prefix,len(window))
            wall=[i for i,n in names.items() if n==f'wall_front_{floor}_sill_{num}']
            assert len(wall)==1
            disabled.extend(window+wall); sill.append((floor,side,wall[0]))
    assert len(disabled)==104 and len(set(disabled))==104
    doc['scenes'][doc.get('scene',0)]['nodes']=[i for i in roots if i not in set(disabled)]
    roots=doc['scenes'][doc.get('scene',0)]['nodes']
    added=[]
    def box(name, bounds, material, parent=None, uvscale=1.0):
        x0,y0,z0,x1,y1,z1=bounds
        assert min(x1-x0,y1-y0,z1-z0)>0
        faces=[([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],(1,0,0)), ([(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(x0,y0,z0)],(-1,0,0)), ([(x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)],(0,1,0)), ([(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],(0,-1,0)), ([(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z1)],(0,0,1)), ([(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],(0,0,-1))]
        pos=[];norm=[];tan=[];uvs=[];indices=[]
        for vertices, normal in faces:
            start=len(pos); xyz=np.asarray(vertices,dtype=float); pos.extend(vertices);norm.extend([normal]*4)
            axes=(2,1) if normal[0] else ((0,2) if normal[1] else (0,1))
            uv=xyz[:,axes]*uvscale;uvs.extend(uv)
            e1,e2=xyz[1]-xyz[0],xyz[2]-xyz[0];d1,d2=uv[1]-uv[0],uv[2]-uv[0]
            det=d1[0]*d2[1]-d1[1]*d2[0]; t=(e1*d2[1]-e2*d1[1])/det;b=(e2*d1[0]-e1*d2[0])/det
            t/=np.linalg.norm(t); w=1.0 if np.dot(np.cross(normal,t),b)>0 else -1.0
            tan.extend([list(t)+[w]]*4);indices.extend([start,start+1,start+2,start,start+2,start+3])
        ap=lambda a,k,ix=False:wings.append(doc,blob,a,k,ix)
        primitive={'attributes':{'POSITION':ap(pos,'VEC3'),'NORMAL':ap(norm,'VEC3'),'TANGENT':ap(tan,'VEC4'),'TEXCOORD_0':ap(uvs,'VEC2')},'indices':ap(indices,'SCALAR',True),'material':material}
        mi=len(doc['meshes']);doc['meshes'].append({'name':name,'primitives':[primitive]})
        ni=len(doc['nodes']);doc['nodes'].append({'name':name,'mesh':mi}); added.append(name)
        (roots if parent is None else doc['nodes'][parent]['children']).append(ni)
    hinges=[]
    for floor,side,old_i in sill:
        c=-8 if side=='left' else 8; base=.55+2.7*floor; y=base+.18
        oldnode=old['nodes'][old_i]; p=old['meshes'][oldnode['mesh']]['primitives'][0]
        xyz=q.values(old,binary,p['attributes']['POSITION']).astype(float)+np.asarray(oldnode.get('translation',[0,0,0]))
        lo=xyz.min(0); hi=xyz.max(0)
        assert np.allclose([lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]],[c-.58,c+.58,base,base+.79,4.2,4.5],atol=1e-5)
        prefix=f'balcony_door_{floor}_{side}'
        box(prefix+'_lower_wall',(c-.58,base,4.2,c+.58,y,4.5),p['material'],uvscale=.5)
        for label,x0,x1 in [('jamb_left',c-.58,c-.515),('jamb_right',c+.515,c+.58)]:
            box(prefix+'_frame_'+label,(x0,y,4.17,x1,base+2.16,4.53),42)
        box(prefix+'_frame_head',(c-.515,base+2.11,4.17,c+.515,base+2.16,4.53),42)
        box(prefix+'_frame_threshold',(c-.515,y-.018,4.17,c+.515,y,4.53),42)
        hinge=len(doc['nodes']); hinges.append(hinge)
        doc['nodes'].append({'name':f'BalconyDoor_{floor}_{side}','translation':[c-.48,y,4.23],'children':[]})
        roots.append(hinge)
        def leaf(n,b,mat=42):box(prefix+'_leaf_'+n,b,mat,hinge)
        leaf('hinge_stile',(-.01,.015,-.024,.04,1.92,.024));leaf('free_stile',(.93,.015,-.024,.98,1.92,.024))
        leaf('bottom_rail',(.04,.015,-.024,.93,.065,.024));leaf('top_rail',(.04,1.87,-.024,.93,1.92,.024))
        leaf('middle_rail',(.04,.68,-.024,.93,.73,.024))
        leaf('opaque_panel',(.04,.065,-.012,.93,.68,.012))
        leaf('glass',(.04,.73,-.008,.93,1.87,.008),72)
        for label,sgn in [('front',1),('back',-1)]:
            z0,z1=(.024,.055) if sgn==1 else (-.055,-.024)
            leaf('handle_'+label+'_mount',(.945,.96,z0,.965,1.02,z1),4)
            z0,z1=(.045,.065) if sgn==1 else (-.065,-.045)
            leaf('handle_'+label+'_lever',(.85,.99,z0,.965,1.01,z1),4)
    ap=lambda a,k:wings.append(doc,blob,a,k)
    times=ap([0.,1.],'SCALAR'); angle=math.sin(math.pi/4); out=ap([[0,0,0,1],[0,angle,0,angle]],'VEC4')
    anim={'name':'BalconyDoorsOpen','samplers':[{'input':times,'output':out,'interpolation':'LINEAR'}], 'channels':[{'sampler':0,'target':{'node':i,'path':'rotation'}} for i in hinges]}
    doc.setdefault('animations',[]).append(anim)
    blob.extend(b'\0'*(-len(blob)%4));doc['buffers'][0]['byteLength']=len(blob)
    assert bytes(blob).startswith(binary)
    data=variants.glb(doc,blob)
    target.mkdir(); model=target/'shell_doors.glb'
    with model.open('xb') as f:f.write(data)
    # The source validator accepts translation-only transforms; initial identity is implicit.
    d,b,groups,tris,images=q.resource_check(model)
    assert b.startswith(binary)
    assert d['nodes'][:len(old['nodes'])]==old['nodes']
    for key in ('meshes','materials','accessors','bufferViews'):
        assert d[key][:len(old[key])]==old[key],key
    report={'model':str(model),'sha256':sha(model),'source_sha256':claim['source_sha256'],'disabled_active_nodes':[names[i] for i in disabled], 'added_nodes':added, 'hinges':[d['nodes'][i]['name'] for i in hinges], 'hinge_spec':{'translations':'x=center-0.48, y=base+0.18, z=4.23','initial_rotation':[0,0,0,1],'open_rotation':[0,angle,0,angle],'animation':'BalconyDoorsOpen','seconds':[0,1],'direction':'positive Y rotation, inward toward -Z'},'resource_check':{'passed':True,'triangles':len(tris),'groups':len(groups),'images':len(images)},'original_node_and_resource_definitions_preserved':True,'original_binary_prefix_preserved':True,'protected_sha256_verified':len(claim['protected']),'visual_approval':False,'runtime_integration':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,allow_nan=False)
    print('DOORS10_BUILT '+json.dumps({'path':str(model),'sha256':report['sha256'],'disabled':len(disabled),'hinges':len(hinges),'added_parts':len(added),'resource_check':report['resource_check']}))

if __name__=='__main__':main()
