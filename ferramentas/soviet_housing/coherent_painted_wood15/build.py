"""Local finish15: exact retained triangles, mapped painted-wood style13."""
from pathlib import Path
import copy,hashlib,importlib.util,json,os,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);assert s is not None and s.loader is not None
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=load('wood15_resources',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
w=load('wood15_append',ROOT/'ferramentas/soviet_housing/canopy_wings08/build.py')
glb=load('wood15_glb',ROOT/'ferramentas/soviet_housing/balcony_variants06/build.py').glb

def active(d):
    todo=list(d['scenes'][d.get('scene',0)]['nodes']);seen=set()
    while todo:
        i=todo.pop();assert i not in seen;seen.add(i);todo.extend(d['nodes'][i].get('children',[]))
    return sorted(seen)

def build(name,record,claim,target):
    source=Path(record['path']);assert q.sha(source)==record['sha256'];old,binary=q.read(source)
    selected=[]
    for ni in active(old):
        n=old['nodes'][ni]
        if 'mesh' not in n:continue
        for pi,p in enumerate(old['meshes'][n['mesh']]['primitives']):
            role=old['materials'][p['material']]['name']
            yes=(name=='secao_simetrica' and role=='primary_window_white_frames' and 'sill' not in n['name']) or (name.startswith('glazed_') and role=='frame')
            if yes:selected.append((ni,pi))
    assert len(selected)==claim['targets'][name]['selected_count']
    path=target/(name+'.glb')
    if not selected:
        os.link(source,path)
        return {'sha256':q.sha(path),'selected_primitives':0,'unchanged':True,'source_sha256':record['sha256']}
    d=copy.deepcopy(old);blob=bytearray(binary)
    style,stylebin=q.read(claim['style_model']);stylemat=next(m for m in style['materials'] if m['name']=='door13_painted_wood')
    if name=='secao_simetrica':
        color=stylemat['pbrMetallicRoughness']['baseColorTexture']['index'];normal=stylemat['normalTexture']['index'];orm=stylemat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']
        assert d['textures']==style['textures']
    else:
        ids=[]
        for key in ['basecolor','normal','orm']:
            raw=(Path(claim['style_root'])/'textures'/(key+'.png')).read_bytes()
            blob.extend(b'\0'*(-len(blob)%4));vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(raw)});blob.extend(raw)
            ii=len(d.setdefault('images',[]));d['images'].append({'name':'wood15_style13_'+key,'mimeType':'image/png','bufferView':vi});ti=len(d.setdefault('textures',[]));d['textures'].append({'source':ii});ids.append(ti)
        color,normal,orm=ids
    materials=[]
    for bevel in [False,True]:
        mat=copy.deepcopy(stylemat);mat['name']='coherent15_painted_wood'+('_small_bevel' if bevel else '')
        mat['pbrMetallicRoughness']['baseColorTexture']['index']=color;mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']=orm
        mat['extras']={'scope':'User-selected window and glazed-balcony frames; painted-wood artistic override, not verified historical material. Excludes sills,panels,guards,glass and existing doors.','style_source':'door13_painted_wood','narrow_bevel_normal_disabled':bevel}
        if bevel:mat.pop('normalTexture')
        else:mat['normalTexture']['index']=normal
        materials.append(len(d['materials']));d['materials'].append(mat)
    selected_set=set(selected);changed=[];triangle_count=0
    for ni in active(old):
        node=old['nodes'][ni]
        if 'mesh' not in node or not any(i==ni for i,_ in selected):continue
        mesh=copy.deepcopy(old['meshes'][node['mesh']]);output=[]
        for pi,p in enumerate(mesh['primitives']):
            if (ni,pi) not in selected_set:output.append(p);continue
            attrs={k:q.values(old,binary,ai) for k,ai in p['attributes'].items()};indices=q.values(old,binary,p['indices']).reshape(-1).astype(int)
            lo=attrs['POSITION'].min(0).astype(float);hi=attrs['POSITION'].max(0).astype(float);long_axis=int(np.argmax(hi-lo));slot=6 if long_axis==1 else 7;col,row=slot%4,slot//4
            groups={False:[],True:[]}
            for tri in indices.reshape(-1,3):
                xyz=attrs['POSITION'][tri].astype(float);nn=attrs['NORMAL'][tri].astype(float)
                face=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]);face/=np.linalg.norm(face);axis=int(np.argmax(abs(face)));plane=[a for a in range(3) if a!=axis]
                along=long_axis if long_axis in plane else max(plane,key=lambda a:hi[a]-lo[a]);across=next(a for a in plane if a!=along)
                uu=(xyz[:,across]-lo[across])/max(hi[across]-lo[across],1e-12);vv=(hi[along]-xyz[:,along])/max(hi[along]-lo[along],1e-12)
                uv=np.column_stack([(col+(2+uu*251)/256)/4,(row+(2+vv*1019)/1024)/2]).astype('<f4').astype(float)
                e1,e2=xyz[1]-xyz[0],xyz[2]-xyz[0];a,b=uv[1]-uv[0],uv[2]-uv[0];det=a[0]*b[1]-a[1]*b[0];assert abs(det)>1e-16,(node['name'],det)
                tv=(e1*b[1]-e2*a[1])/det;bv=(e2*a[0]-e1*b[0])/det;tangents=[]
                for n in nn:
                    t=tv-n*np.dot(n,tv);t/=np.linalg.norm(t);tangents.append([*t,1. if np.dot(np.cross(n,t),bv)>0 else -1.])
                record_attrs={k:values[tri] for k,values in attrs.items()};record_attrs['TEXCOORD_0']=uv;record_attrs['TANGENT']=np.asarray(tangents)
                bevel=bool(np.max(abs(face))<.9999)
                groups[bevel].append(record_attrs);triangle_count+=1
            for bevel,triangles in groups.items():
                if not triangles:continue
                new=copy.deepcopy(p);new['material']=materials[int(bevel)];new['attributes']={}
                for key in triangles[0]:
                    values=np.concatenate([t[key] for t in triangles]);kind={2:'VEC2',3:'VEC3',4:'VEC4'}[values.shape[1]];new['attributes'][key]=w.append(d,blob,values,kind)
                new['indices']=w.append(d,blob,np.arange(len(triangles)*3),'SCALAR',True);output.append(new)
            changed.append({'node':node['name'],'primitive':pi,'grain_axis':long_axis,'slot':slot})
        mesh['primitives']=output;d['nodes'][ni]['mesh']=len(d['meshes']);d['meshes'].append(mesh)
    blob.extend(b'\0'*(-len(blob)%4));d['buffers'][0]['byteLength']=len(blob)
    with path.open('xb') as f:f.write(glb(d,blob))
    q.resource_check(path)
    return {'sha256':q.sha(path),'source_sha256':record['sha256'],'selected_primitives':len(selected),'selected_triangles':triangle_count,'changed':changed,'new_images':len(d.get('images',[]))-len(old.get('images',[])),'unrelated_source_definitions_and_binary_prefix_exact':True}

def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target not in [(UNIT/n).resolve() for n in ['candidate','repeat']]:raise RuntimeError('Fresh owned candidate/repeat required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior' and claim['unit']=='coherent-painted-wood15'
    for p,h in claim['protected'].items():assert q.sha(p)==h,p
    assert q.sha(claim['style_model'])==claim['style_sha256']
    target.mkdir();report={}
    for name,record in claim['sources'].items():report[name]=build(name,record,claim,target)
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'models':report,'appearance_approval':False,'geometry_changed':False,'scope':claim['scope']},f,indent=2)
    print('COHERENT15_BUILT',json.dumps({n:{k:r[k] for k in ['sha256','selected_primitives']} for n,r in report.items()}))
if __name__=='__main__':main()
