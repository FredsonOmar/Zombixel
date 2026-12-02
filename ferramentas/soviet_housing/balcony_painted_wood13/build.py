"""Material-only door derivative; preserve actual geometry, glass and articulation."""
from pathlib import Path
import copy,importlib.util,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=load('wood13_resource',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
w=load('wood13_append',ROOT/'ferramentas/soviet_housing/canopy_wings08/build.py')
glb=load('wood13_writer',ROOT/'ferramentas/soviet_housing/balcony_variants06/build.py').glb

def slot_for(name):
    if 'panel' in name:return 5
    if 'left_stile' in name:return 0
    if 'right_stile' in name:return 1
    if 'bottom_rail' in name:return 2
    if 'middle_rail' in name:return 3
    if 'top_rail' in name:return 4
    if 'jamb' in name:return 6
    return 7

def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target not in [(UNIT/name).resolve() for name in ['candidate','repeat']]:raise RuntimeError('Fresh owned candidate/repeat required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior' and claim['unit']=='balcony-painted-wood13'
    for path,h in claim['protected'].items():assert q.sha(path)==h,path
    assert q.sha(claim['source_model'])==claim['source_sha256']
    old,binary=q.read(claim['source_model']);doc=copy.deepcopy(old);blob=bytearray(binary)
    textureids={}
    for key in ['basecolor','normal','orm']:
        raw=(UNIT/'textures'/(key+'.png')).read_bytes();blob.extend(b'\0'*(-len(blob)%4));vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(raw)});blob.extend(raw)
        ii=len(doc['images']);doc['images'].append({'name':'wood13_'+key,'mimeType':'image/png','bufferView':vi});ti=len(doc['textures']);doc['textures'].append({'source':ii});textureids[key]=ti
    materials={}
    for role in ['door12_painted_wood','door12_painted_wood_small_bevel']:
        mi=len(doc['materials']);mat={'name':role.replace('door12','door13'),'pbrMetallicRoughness':{'baseColorFactor':[.38,.37,.35,1],'baseColorTexture':{'index':textureids['basecolor']},'metallicFactor':0,'roughnessFactor':1,'metallicRoughnessTexture':{'index':textureids['orm']}},'extras':{'scope':'Door-only pale painted existing wood scan, no oval-chip stamping; source license declared CC0 in project; no user photo used as texture.'}}
        if role=='door12_painted_wood':mat['normalTexture']={'index':textureids['normal'],'scale':.70}
        materials[role]=mi;doc['materials'].append(mat)
    changed=[];visited=set()
    def visit(i):
        assert i not in visited;visited.add(i)
        for child in old['nodes'][i].get('children',[]):visit(child)
    for i in old['scenes'][old.get('scene',0)]['nodes']:visit(i)
    for ni in sorted(visited):
        node=old['nodes'][ni]
        if 'mesh' not in node:continue
        mesh=copy.deepcopy(old['meshes'][node['mesh']]);touched=False
        for p in mesh['primitives']:
            role=old['materials'][p['material']]['name']
            if role not in materials:continue
            assert node['name'].startswith('balcony_door12_')
            attrs=p['attributes'];pos=q.values(old,binary,attrs['POSITION']).astype(float);norm=q.values(old,binary,attrs['NORMAL']).astype(float);indices=q.values(old,binary,p['indices']).reshape(-1).astype(int)
            lo,hi=pos.min(0),pos.max(0);slot=slot_for(node['name']);col,row=slot%4,slot//4;uv=np.zeros((len(pos),2))
            for index,(point,n) in enumerate(zip(pos,norm)):
                axis=int(np.argmax(abs(n)));plane=[i for i in range(3) if i!=axis]
                vertical=1 if any(part in node['name'] for part in ['stile','panel','jamb']) else 0
                if vertical not in plane:vertical=max(plane,key=lambda i:hi[i]-lo[i])
                transverse=next(i for i in plane if i!=vertical)
                across=(point[transverse]-lo[transverse])/max(hi[transverse]-lo[transverse],1e-9);along=(hi[vertical]-point[vertical])/max(hi[vertical]-lo[vertical],1e-9)
                # Texel gutters prevent neighboring role cells bleeding into thin trim.
                uv[index]=[(col+(2+across*251)/256)/4,(row+(2+along*1019)/1024)/2]
            tangent=np.zeros((len(pos),4))
            for tri in indices.reshape(-1,3):
                xyz=pos[tri];tex=uv[tri];e1,e2=xyz[1]-xyz[0],xyz[2]-xyz[0];a,b=tex[1]-tex[0],tex[2]-tex[0];det=a[0]*b[1]-a[1]*b[0];assert abs(det)>1e-15
                tv=(e1*b[1]-e2*a[1])/det;bv=(e2*a[0]-e1*b[0])/det
                for i in tri:
                    n=norm[i];t=tv-n*np.dot(n,tv);t/=np.linalg.norm(t);tangent[i]=[*t,1 if np.dot(np.cross(n,t),bv)>0 else -1]
            p['attributes']['TEXCOORD_0']=w.append(doc,blob,uv,'VEC2');p['attributes']['TANGENT']=w.append(doc,blob,tangent,'VEC4');p['material']=materials[role];touched=True
        if touched:
            doc['nodes'][ni]['mesh']=len(doc['meshes']);doc['meshes'].append(mesh);changed.append(node['name'])
    assert len(changed)==96,len(changed)
    blob.extend(b'\0'*(-len(blob)%4));doc['buffers'][0]['byteLength']=len(blob);data=glb(doc,blob);target.mkdir();path=target/'shell_painted_wood.glb'
    with path.open('xb') as f:f.write(data)
    q.resource_check(path)
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump({'model':str(path),'sha256':q.sha(path),'source_sha256':claim['source_sha256'],'changed_wood_nodes':changed,'position_normal_indices_unchanged':True,'geometry_glass_animation_unchanged':True,'texture_source':'existing wood_planks, not user-photo pixels','appearance_approval':False},f,indent=2)
    print('WOOD13_BUILT',q.sha(path),'wood_nodes',len(changed))
if __name__=='__main__':main()
