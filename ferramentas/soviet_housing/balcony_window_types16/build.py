"""Local append-only raw balcony window variants; no publication or engine import."""
from pathlib import Path
import copy, hashlib, importlib.util, json, math, struct, sys
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
QA=ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py'
spec=importlib.util.spec_from_file_location('section_reader', QA)
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
REMOVE={3,4,5,7,8,20,21,22,23,24,25}

def glb(doc,blob):
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode(); text+=b' '*(-len(text)%4)
    blob=bytes(blob)+b'\0'*(-len(blob)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob

def variant(source,binary,kind):
    d=copy.deepcopy(source); blob=bytearray(binary)
    scene=d['scenes'][d.get('scene',0)]; assert REMOVE.issubset(scene['nodes'])
    scene['nodes']=[n for n in scene['nodes'] if n not in REMOVE]
    existing={n.get('name') for n in d['nodes']}; parts=[]
    def append(data,typ,index=False,animation=False):
        a=np.asarray(data,dtype='<u4' if index else '<f4'); blob.extend(b'\0'*(-len(blob)%4))
        view={'buffer':0,'byteOffset':len(blob),'byteLength':a.nbytes}
        if not animation:view['target']=34963 if index else 34962
        vi=len(d['bufferViews']);d['bufferViews'].append(view);blob.extend(a.tobytes())
        ac={'bufferView':vi,'componentType':5125 if index else 5126,'count':len(a),'type':typ}
        if typ in ('VEC3','SCALAR') and not index: ac.update(min=np.atleast_1d(a.min(axis=0)).tolist(),max=np.atleast_1d(a.max(axis=0)).tolist())
        ai=len(d['accessors']);d['accessors'].append(ac);return ai
    def node(name,**kw):
        assert name not in existing,name
        existing.add(name);i=len(d['nodes']);d['nodes'].append(dict(name=name,**kw));return i
    def box(name,bounds,mat,parent,pivot,longaxis):
        x0,y0,z0,x1,y1,z1=bounds; assert min(x1-x0,y1-y0,z1-z0)>0
        faces=[([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],(1,0,0)), ([(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(x0,y0,z0)],(-1,0,0)), ([(x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)],(0,1,0)), ([(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],(0,-1,0)), ([(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z1)],(0,0,1)), ([(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],(0,0,-1))]
        pos=[];norm=[];tan=[];uv=[];idx=[]
        for points,n in faces:
            xyz=np.array(points,dtype=float); normal=np.array(n,dtype=float)
            normalaxis=int(np.argmax(np.abs(normal))); axes=[i for i in range(3) if i!=normalaxis]
            vaxis=longaxis if longaxis in axes else axes[1]; uaxis=next(i for i in axes if i!=vaxis)
            # Atlas's lower-right wood tile, V longitudinal, consistent with source.
            uvface=np.column_stack((.502+(xyz[:,uaxis]-xyz[:,uaxis].min())/max(np.ptp(xyz[:,uaxis]),1e-9)*.245,.999-(xyz[:,vaxis]-xyz[:,vaxis].min())/max(np.ptp(xyz[:,vaxis]),1e-9)*.498))
            tangent=np.eye(3)[uaxis]; bitangent=-np.eye(3)[vaxis]; w=1. if np.dot(np.cross(normal,tangent),bitangent)>0 else -1.
            base=len(pos); pos.extend(xyz-np.array(pivot)); norm.extend([normal]*4);tan.extend([list(tangent)+[w]]*4);uv.extend(uvface);idx.extend([base,base+1,base+2,base,base+2,base+3])
        prim={'attributes':{'POSITION':append(pos,'VEC3'),'NORMAL':append(norm,'VEC3'),'TANGENT':append(tan,'VEC4'),'TEXCOORD_0':append(uv,'VEC2')},'indices':append(idx,'SCALAR',True),'material':mat}
        mi=len(d['meshes']);d['meshes'].append({'name':name+'Mesh','primitives':[prim]}); ni=node(name,mesh=mi);d['nodes'][parent].setdefault('children',[]).append(ni)
        parts.append({'name':name,'bounds':list(bounds),'material':d['materials'][mat]['name'],'triangles':12})
    def leaf(name,x0,x1,z0,z1,pivot=(0,0,0)):
        kwargs={} if pivot==(0,0,0) else {'translation':list(pivot)}
        parent=node(name,**kwargs);scene['nodes'].append(parent); y0=.906;y1=2.494;w=.035
        box(name+'LeftBar',(x0,y0,z0,x0+w,y1,z1),4,parent,pivot,1)
        box(name+'RightBar',(x1-w,y0,z0,x1,y1,z1),4,parent,pivot,1)
        box(name+'BottomBar',(x0+w,y0,z0,x1-w,y0+w,z1),4,parent,pivot,0)
        box(name+'TopBar',(x0+w,y1-w,z0,x1-w,y1,z1),4,parent,pivot,0)
        mid=(z0+z1)/2
        box(name+'Glass',(x0+w,y0+w,mid-.003,x1-w,y1-w,mid+.003),3,parent,pivot,1)
        return parent
    if kind=='slide':
        leaf('Win16FixedLeft',-1.068,-.520,5.304,5.332);leaf('Win16FixedRight',.520,1.068,5.304,5.332)
        left=leaf('Win16SlideLeft',-.548,0,5.364,5.392);right=leaf('Win16SlideRight',0,.548,5.364,5.392)
        track=node('Win16TrackAssembly');scene['nodes'].append(track)
        for label,y0,y1 in [('Bottom',.900,.904),('Top',2.496,2.500)]:
            for t,z in [('Inner',5.305),('Outer',5.365)]:box('Win16Track'+label+t,(-1.068,y0,z,1.068,y1,z+.007),5,track,(0,0,0),0)
        targets=[(left,[[0,0,0],[-.520,0,0]]),(right,[[0,0,0],[.520,0,0]])];path='translation';animname='BalconySlideOpen'
    else:
        # A 4mm central mechanical seam prevents finite leaf thickness from
        # interpenetrating during the first degrees of opposite outward swings.
        left=leaf('Win16OutLeft',-1.064,-.002,5.332,5.360,(-1.064,0,5.360));right=leaf('Win16OutRight',.002,1.064,5.332,5.360,(1.064,0,5.360))
        s=math.sqrt(.5);targets=[(left,[[0,0,0,1],[0,-s,0,s]]),(right,[[0,0,0,1],[0,s,0,s]])];path='rotation';animname='BalconyOutwardOpen'
    time=append([0,1],'SCALAR',animation=True); samplers=[];channels=[]
    for ni,values in targets:
        ai=append(values,'VEC3' if path=='translation' else 'VEC4',animation=True);samplers.append({'input':time,'output':ai,'interpolation':'LINEAR'});channels.append({'sampler':len(samplers)-1,'target':{'node':ni,'path':path}})
    d.setdefault('animations',[]).append({'name':animname,'samplers':samplers,'channels':channels})
    blob.extend(b'\0'*(-len(blob)%4));d['buffers'][0]['byteLength']=len(blob)
    return glb(d,blob),parts,animname

def main():
    if len(sys.argv)!=2:raise SystemExit('usage: build.py <fresh raw-a or raw-b>')
    target=Path(sys.argv[1]).resolve()
    if target not in [(UNIT/'corrected-a').resolve(),(UNIT/'corrected-b').resolve()] or target.exists():raise RuntimeError('output must be fresh owned corrected-a or corrected-b')
    claim=json.loads((UNIT/'claim.json').read_text(encoding='utf-8'))
    if (claim['owner'],claim['unit'])!=('soviet-housing-conversation-video-exterior','balcony-window-types16'):raise RuntimeError('invalid owner or unit')
    for p,h in claim['protected'].items():
        if q.sha(p)!=h:raise RuntimeError('protected hash mismatch: '+p)
    if q.sha(claim['source_variant'])!=claim['source_sha256']:raise RuntimeError('source hash mismatch')
    source,binary=q.read(claim['source_variant']); expected=['front_glass_0','front_glass_1','front_glass_2','front_mullion_1','front_mullion_2']
    assert [source['nodes'][i]['name'] for i in sorted(REMOVE)][:5]==expected
    outputs=[]
    for kind in ('slide','outward'):
        data,parts,animation=variant(source,binary,kind);outputs.append((kind,data,parts,animation))
    target.mkdir()
    for kind,data,parts,animation in outputs:
        path=target/('glazed_slide4.glb' if kind=='slide' else 'glazed_outward2.glb')
        with path.open('xb') as f:f.write(data)
        _,_,_,tris,images=q.resource_check(path)
        print(json.dumps({'path':str(path),'sha256':q.sha(path),'active_triangles':len(tris),'new_triangles':sum(p['triangles'] for p in parts),'embedded_images':len(images),'animation':animation,'parts':parts}),flush=True)
    print('BUILD_OK',flush=True)
if __name__=='__main__':main()
