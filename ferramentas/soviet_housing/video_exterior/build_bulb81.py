"""Local visible entrance fixture81, appended to exact accepted-roof79 file.
No roof changes, hidden wiring, external generator or measured lamp identity.
"""
from pathlib import Path
import copy,hashlib,json,math,os,struct
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/entrance-bulb81'
SIDES=32
CX,CZ=7.5,4.84
SLOPE=.27/2.01
MOUNT=3.02+SLOPE*(CZ-4.05)-.0005
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(path):
    data=Path(path).read_bytes();assert struct.unpack_from('<III',data)==(0x46546c67,2,len(data))
    size,kind=struct.unpack_from('<II',data,12);assert kind==0x4e4f534a
    n,k=struct.unpack_from('<II',data,20+size);assert k==0x004e4942 and 28+size+n==len(data)
    return json.loads(data[20:20+size]),data[28+size:]


def get(doc,blob,i):
    a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];assert 'byteStride' not in v
    n={'SCALAR':1,'VEC3':3}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
    return np.frombuffer(blob,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],n)


def append(doc,blob,values,kind,dtype='<f4',target=34962):
    values=np.asarray(values,dtype=dtype);blob+=b'\0'*(-len(blob)%4)
    payload=values.tobytes();v=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(payload),'target':target})
    a={'bufferView':v,'componentType':5126 if dtype=='<f4' else 5125,'count':len(values),'type':kind}
    if kind=='VEC3':a.update(min=values.min(axis=0).tolist(),max=values.max(axis=0).tolist())
    index=len(doc['accessors']);doc['accessors'].append(a)
    return index,blob+payload


def lathe(profile,tilt=False):
    rings=[]
    for depth,radius in profile:
        ring=[]
        for j in range(SIDES if radius else 1):
            angle=2*math.pi*j/SIDES;x=CX+radius*math.cos(angle);z=CZ+radius*math.sin(angle)
            y=MOUNT-depth+(SLOPE*(z-CZ) if tilt and depth==0 else 0)
            ring.append(np.array((x,y,z)))
        rings.append(ring)
    triangles=[]
    for a,b in zip(rings,rings[1:]):
        for j in range(SIDES):
            k=(j+1)%SIDES
            if len(a)==1:triangles.append([a[0],b[k],b[j]])
            elif len(b)==1:triangles.append([a[j],a[k],b[0]])
            else:triangles.extend(([a[j],a[k],b[k]],[a[j],b[k],b[j]]))
    return triangles


def add_mesh(doc,blob,name,triangles,material,reuse_mesh=None):
    positions=[];normals=[];tangents=[];uvs=[]
    for tri in triangles:
        a,b,c=[np.asarray(p) for p in tri];u=b-a;u/=np.linalg.norm(u)
        n=np.cross(b-a,c-a);assert np.linalg.norm(n)>1e-10;n/=np.linalg.norm(n);v=np.cross(n,u)
        positions.extend(tri);normals.extend([n]*3);tangents.extend([list(u)+[1]]*3)
        uvs.extend(((0,0),(float(np.linalg.norm(b-a)),0),(float(np.dot(c-a,u)),float(np.dot(c-a,v)))))
    attrs={}
    for key,values,kind in [('POSITION',positions,'VEC3'),('NORMAL',normals,'VEC3'),('TANGENT',tangents,'VEC4'),('TEXCOORD_0',uvs,'VEC2')]:attrs[key],blob=append(doc,blob,values,kind)
    indices,blob=append(doc,blob,np.arange(len(positions),dtype='<u4'),'SCALAR','<u4',34963)
    record={'name':name,'primitives':[{'attributes':attrs,'indices':indices,'material':material}]}
    if reuse_mesh is not None:
        doc['meshes'][reuse_mesh]=record
        nodes=[node for node in doc['nodes'] if node.get('mesh')==reuse_mesh]
        assert len(nodes)==1
        nodes[0]['name']=name
        nodes[0]['extras']={'scope':'Fixture81 bulb reuses vacated old primary diffuser mesh slot; no empty primitive. Previous node role primary_fixture_muted_unlit51 superseded.'}
        return blob
    mesh=len(doc['meshes']);doc['meshes'].append(record)
    node=len(doc['nodes']);doc['nodes'].append({'name':name,'mesh':mesh,'extras':{'scope':'Visible cosmetic fixture81, approximate scale; not technical hardware/wattage reconstruction.'}});doc['nodes'][0]['children'].append(node)
    return blob


def transform(before,original):
    doc=copy.deepcopy(before);blob=original;removed=0;vacated=None
    for mesh_index,mesh in enumerate(doc['meshes']):
        for p in mesh['primitives']:
            role=doc['materials'][p['material']]['name']
            if role not in ('galvanized_steel','primary_fixture_muted_unlit51'):continue
            idx=get(before,original,p['indices']).reshape(-1,3);pos=get(before,original,p['attributes']['POSITION']);tri=pos[idx]
            selected=((tri[:,:,0]>7.13)&(tri[:,:,0]<7.87)&(tri[:,:,1]>3.05)&(tri[:,:,1]<3.15)&(tri[:,:,2]>4.75)&(tri[:,:,2]<4.93)).all(axis=1)
            if selected.any():
                assert int(selected.sum())==28
                removed+=int(selected.sum())
                if selected.all():
                    assert vacated is None and len(mesh['primitives'])==1
                    vacated=mesh_index
                else:p['indices'],blob=append(doc,blob,idx[~selected].ravel(),'SCALAR','<u4',34963)
    assert removed==56
    parts=[('primary_lamp81_mount',[(0,0),(0,.085),(.018,.085),(.024,.060),(.024,0)],True,(.11,.105,.09),.82),('primary_lamp81_socket',[(.024,0),(.024,.042),(.055,.034),(.070,.027),(.070,0)],False,(.62,.57,.46),.83),('primary_lamp81_bulb',[(.068,0),(.068,.025),(.100,.028),(.121,.043),(.148,.056),(.172,.055),(.197,.040),(.213,.021),(.218,0)],False,(1,.91,.75),.38)]
    for name,profile,tilt,color,rough in parts:
        mat={'name':name,'pbrMetallicRoughness':{'baseColorFactor':list(color)+[1],'metallicFactor':0,'roughnessFactor':rough},'extras':{'scope':'Analytical local visible fixture81 only; approximate colour/shape, not real hardware identity.'}}
        if name.endswith('_bulb'):
            mat['emissiveFactor']=[1,.72,.38];mat['extensions']={'KHR_materials_emissive_strength':{'emissiveStrength':30}}
            doc.setdefault('extensionsUsed',[])
            if 'KHR_materials_emissive_strength' not in doc['extensionsUsed']:doc['extensionsUsed'].append('KHR_materials_emissive_strength')
        material=len(doc['materials']);doc['materials'].append(mat);triangles=lathe(profile,tilt)
        blob=add_mesh(doc,blob,name,triangles,material,vacated if name.endswith('_bulb') else None)
    # Retain old root construction metadata as history; explicit supersession prevents active-geometry claims.
    doc['nodes'][0]['extras']['fixture81_override']={'superseded_components':['entrance_light_base@x7.5','entrance_light_diffuser@x7.5'],'replacements':[row[0] for row in parts],'scope':'Only primary old fixture faces removed; earlier component descriptions remain historical. Accepted upper canopy79 unchanged.'}
    doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob


def main():
    target=Path(os.environ.get('BULB81_OUT',str(OUT/'candidate-fixed'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned81 target required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    assert sha(claim['top_approval'])==claim['top_approval_sha256']
    output=[]
    for row in claim['before79_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=read(row['path']);output.append((Path(row['path']).name,transform(doc,blob)))
    target.mkdir()
    for name,data in output:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('BULB81_MODEL',p,sha(p),flush=True)
    for row in claim['before79_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
