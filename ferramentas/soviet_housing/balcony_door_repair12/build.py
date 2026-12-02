"""Door-only repair: actual rebated frame, local painted-wood PBR and clear glazing."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-door-repair12'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
q=load('repair12_resource',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
w=load('repair12_append',ROOT/'ferramentas/soviet_housing/canopy_wings08/build.py')
writeglb=load('repair12_writer',ROOT/'ferramentas/soviet_housing/balcony_variants06/build.py').glb

def triangulate(poly):
    p=np.array(poly,float)
    if sum(p[i,0]*p[(i+1)%len(p),1]-p[(i+1)%len(p),0]*p[i,1] for i in range(len(p)))<0:p=p[::-1]
    pending=list(range(len(p)));tri=[]
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    while len(pending)>3:
        found=False
        for j,i in enumerate(pending):
            a,b,c=pending[j-1],i,pending[(j+1)%len(pending)]
            if cross(p[b]-p[a],p[c]-p[b])<=1e-12:continue
            def inside(k):return all(cross(p[v]-p[u],p[k]-p[u])>=-1e-12 for u,v in [(a,b),(b,c),(c,a)])
            if any(inside(k) for k in pending if k not in (a,b,c)):continue
            tri.append((a,b,c));pending.pop(j);found=True;break
        assert found,'invalid cross section'
    tri.append(tuple(pending));return p,tri


def main():
    target=Path(sys.argv[1]).resolve()
    if target.exists() or target not in [(UNIT/name).resolve() for name in ['validated','validated-repeat']]:raise RuntimeError('Fresh owned validated/validated-repeat required')
    claim=json.loads((UNIT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior' and claim['unit']=='balcony-door-repair12'
    for path,h in claim['protected'].items():assert q.sha(path)==h,path
    assert q.sha(claim['source_model'])==claim['source_sha256']
    old,binary=q.read(claim['source_model']);doc=copy.deepcopy(old);blob=bytearray(binary)
    roots=doc['scenes'][doc.get('scene',0)]['nodes'];source_roots=list(roots)
    def image(name):
        payload=(UNIT/'wood-textures'/name).read_bytes();blob.extend(b'\0'*(-len(blob)%4));vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(payload)});blob.extend(payload)
        ii=len(doc['images']);doc['images'].append({'name':'repair12_'+name,'mimeType':'image/png','bufferView':vi});ti=len(doc['textures']);doc['textures'].append({'source':ii});return ti
    color,normal,orm=[image(name) for name in ['basecolor.png','normal.png','orm.png']]
    wood=len(doc['materials']);doc['materials'].append({'name':'door12_painted_wood','pbrMetallicRoughness':{'baseColorFactor':[.34,.33,.31,1],'baseColorTexture':{'index':color},'metallicFactor':0,'roughnessFactor':1,'metallicRoughnessTexture':{'index':orm}},'normalTexture':{'index':normal,'scale':.65},'extras':{'scope':'Local cream-painted wood with longitudinal fibres, exposed wood and roughness; not photo pixels or exact timber species.'}})
    glass=len(doc['materials']);doc['materials'].append({'name':'door12_clear_glass','alphaMode':'BLEND','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.98,.99,1,.025],'metallicFactor':0,'roughnessFactor':.04},'extras':{'scope':'Door panes only; real-time alpha, no physical transmission or deletion of rear walls.'}})
    molding=len(doc['materials']);mat=copy.deepcopy(doc['materials'][wood]);mat['name']='door12_painted_wood_small_bevel';mat.pop('normalTexture');mat['extras']['scope']='Same local paint/roughness on tiny lower-panel molding; no normal map on sloped narrow bevel to avoid aliasing.';doc['materials'].append(mat)
    def append_mesh(name,positions,indices,normals,material):
        positions=np.asarray(positions,dtype='<f4').astype(float);normals=np.asarray(normals,float)
        lo,hi=positions.min(0),positions.max(0);uv=[]
        for point,n in zip(positions,normals):
            axis=int(np.argmax(abs(n)));plane=[i for i in range(3) if i!=axis];v=max(plane,key=lambda i:hi[i]-lo[i])
            if '_panel' in name and 1 in plane:v=1
            a=next(i for i in plane if i!=v)
            uv.append([(point[a]-lo[a])/.70,(point[v]-lo[v])/1.905])
        uv=np.asarray(uv,dtype='<f4').astype(float);outp=[];outn=[];outt=[];outu=[]
        for tri in np.asarray(indices,int).reshape(-1,3):
            xyz=positions[tri];tex=uv[tri];nn=normals[tri];e1,e2=xyz[1]-xyz[0],xyz[2]-xyz[0];a,b=tex[1]-tex[0],tex[2]-tex[0];det=a[0]*b[1]-a[1]*b[0];assert abs(det)>1e-15
            tv=(e1*b[1]-e2*a[1])/det;bv=(e2*a[0]-e1*b[0])/det
            for i in range(3):
                n=nn[i]/np.linalg.norm(nn[i]);t=tv-n*np.dot(n,tv);t/=np.linalg.norm(t);hand=1. if np.dot(np.cross(n,t),bv)>0 else -1.
                outp.append(xyz[i]);outn.append(n);outt.append([*t,hand]);outu.append(tex[i])
        ap=lambda data,kind,index=False:w.append(doc,blob,data,kind,index)
        primitive={'material':material,'attributes':{'POSITION':ap(outp,'VEC3'),'NORMAL':ap(outn,'VEC3'),'TANGENT':ap(outt,'VEC4'),'TEXCOORD_0':ap(outu,'VEC2')},'indices':ap(np.arange(len(outp)),'SCALAR',True)}
        mi=len(doc['meshes']);doc['meshes'].append({'name':name,'primitives':[primitive]});return mi
    def profile(name,poly,axis,lower,upper):
        ring,cap=triangulate(poly);n=len(ring);points=[]
        for plane in [lower,upper]:
            for a,b in ring:points.append([a,plane,b] if axis==1 else [plane,a,b])
        faces=[]
        for tri in cap:
            faces.append(tri if axis==1 else tuple(reversed(tri)))
            faces.append(tuple(i+n for i in reversed(tri)) if axis==1 else tuple(i+n for i in tri))
        for j in range(n):
            k=(j+1)%n;faces.append((j,j+n,k+n,k) if axis==1 else (j,k,k+n,j+n))
        positions=[];indices=[];normals=[]
        for face in faces:
            xyz=np.asarray([points[i] for i in face]);nrm=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]);nrm/=np.linalg.norm(nrm);start=len(positions);positions.extend(xyz);normals.extend([nrm]*len(xyz))
            for j in range(1,len(face)-1):indices.extend([start,start+j,start+j+1])
        mesh=append_mesh(name,positions,indices,normals,wood);ni=len(doc['nodes']);doc['nodes'].append({'name':name,'mesh':mesh});roots.append(ni)
    removed=[];hinge_map={}
    for i in source_roots:
        node=old['nodes'][i];name=node.get('name','')
        if name.startswith('BalconyDoorPhoto11_') or (name.startswith('balcony_door11_') and '_frame_' in name):removed.append(i)
    assert len(removed)==40
    roots[:]=[i for i in roots if i not in removed]
    for f in range(1,5):
        floor=.55+2.7*f+.18;head=floor+1.98
        for side,cx in [('left',-8.),('right',8.)]:
            stem=f'balcony_door12_{f}_{side}'
            profile(stem+'_frame_jamb_left',[(cx-.42,4.17),(cx-.365,4.17),(cx-.365,4.258),(cx-.345,4.258),(cx-.345,4.53),(cx-.42,4.53)],1,floor,head)
            profile(stem+'_frame_jamb_right',[(cx+.42,4.17),(cx+.42,4.53),(cx+.335,4.53),(cx+.335,4.258),(cx+.365,4.258),(cx+.365,4.17)],1,floor,head)
            profile(stem+'_frame_head',[(floor+1.98,4.17),(floor+1.93,4.17),(floor+1.93,4.258),(floor+1.91,4.258),(floor+1.91,4.53),(floor+1.98,4.53)],0,cx-.365,cx+.365)
            profile(stem+'_frame_threshold',[(floor-.018,4.17),(floor+.003,4.17),(floor+.003,4.258),(floor+.025,4.258),(floor+.025,4.53),(floor+.004,4.53),(floor+.004,4.478),(floor-.018,4.478)],0,cx-.365,cx+.365)
            oi=next(i for i in source_roots if old['nodes'][i]['name']==f'BalconyDoorPhoto11_{f}_{side}');new=copy.deepcopy(old['nodes'][oi]);new['name']=f'BalconyDoorRepair12_{f}_{side}';new['children']=[];ni=len(doc['nodes']);doc['nodes'].append(new);roots.append(ni);hinge_map[oi]=ni
            for ci in old['nodes'][oi]['children']:
                child=copy.deepcopy(old['nodes'][ci]);child['name']=child['name'].replace('balcony_door11_','balcony_door12_');mesh=old['meshes'][child['mesh']];p=mesh['primitives'][0];role=old['materials'][p['material']]['name']
                if role in ['door11_warm_worn_paint','door11_neutral_glazing_approximation']:
                    attr=p['attributes'];positions=q.values(old,binary,attr['POSITION']);ix=q.values(old,binary,p['indices']).reshape(-1).astype(int);normals=q.values(old,binary,attr['NORMAL']);material=molding if '_panel_molding' in child['name'] else (wood if role=='door11_warm_worn_paint' else glass);child['mesh']=append_mesh(child['name'],positions,ix,normals,material)
                child_index=len(doc['nodes']);doc['nodes'].append(child);new['children'].append(child_index)
    for animation in doc['animations']:
        for channel in animation['channels']:channel['target']['node']=hinge_map[channel['target']['node']]
    blob.extend(b'\0'*(-len(blob)%4));doc['buffers'][0]['byteLength']=len(blob);data=writeglb(doc,blob);target.mkdir();path=target/'shell_repaired.glb'
    with path.open('xb') as file:file.write(data)
    q.resource_check(path)
    with (target/'manifest.json').open('x',encoding='utf-8') as file:json.dump({'model':str(path),'sha256':q.sha(path),'source_sha256':claim['source_sha256'],'disabled_roots':removed,'hinge_map':hinge_map,'rebate_front_z':4.258,'only_doors_changed':True,'reference':claim['reference'],'scope':claim['scope'],'appearance_approval':False,'campaign_integration':False},file,indent=2)
    print('REPAIR12_BUILT',q.sha(path))
if __name__=='__main__':main()
