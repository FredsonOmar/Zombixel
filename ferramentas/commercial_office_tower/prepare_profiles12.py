"""Local script-authored frame detail; retain native11 and all source geometry."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil
import struct

import numpy as np

ROOT = Path('C:/Projects/jogo godot 2')
OLD = ROOT / 'output/commercial-office-tower/revision-11-reference-finish'
OUT = OLD.parent / 'revision-12-frame-profiles'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def unpack_glb(path):
    raw = path.read_bytes()
    magic, version, total = struct.unpack_from('<4sII', raw)
    assert magic == b'glTF' and version == 2 and total == len(raw)
    length, kind = struct.unpack_from('<II', raw, 12)
    assert kind == 0x4e4f534a
    document = json.loads(raw[20:20+length])
    offset = 20+length
    size, kind = struct.unpack_from('<II', raw, offset)
    assert kind == 0x004e4942 and offset+8+size == len(raw)
    return document, raw[offset+8:offset+8+size]


def accessor(doc, binary, index):
    a = doc['accessors'][index]
    view = doc['bufferViews'][a['bufferView']]
    assert 'sparse' not in a and not a.get('normalized', False)
    dtype = {5126:'<f4', 5123:'<u2', 5125:'<u4'}[a['componentType']]
    components = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4}[a['type']]
    item = np.dtype(dtype).itemsize
    stride = view.get('byteStride', item*components)
    start = view.get('byteOffset',0)+a.get('byteOffset',0)
    assert start+(a['count']-1)*stride+item*components <= len(binary)
    return np.ndarray((a['count'],components), dtype=dtype, buffer=binary, offset=start, strides=(stride,item)).copy()


def face(output, vertices, center):
    points = np.asarray(vertices, dtype=np.float64)
    normal = np.cross(points[1]-points[0],points[2]-points[0])
    normal /= np.linalg.norm(normal)
    if np.dot(normal, points.mean(axis=0)-center) < 0:
        points = points[::-1]
        normal = -normal
    tangent = points[1]-points[0]
    tangent /= np.linalg.norm(tangent)
    bitangent = np.cross(normal,tangent)
    base = len(output['positions'])
    for point in points:
        uv = [float(np.dot(point-points[0],tangent)),float(np.dot(point-points[0],bitangent))]
        output['positions'].append(point.tolist())
        output['normals'].append(normal.tolist())
        output['uv'].append(uv)
        output['tangents'].append([*tangent.tolist(),1.0])
    for i in range(1,len(points)-1):
        output['indices'].extend([base,base+i,base+i+1])


def box_geometry(center, extent, bevel, output):
    h = np.asarray(extent,dtype=float)/2
    c = np.asarray(center,dtype=float)
    r = min(bevel,float(h.min())*0.45)
    if r == 0:
        for axis in range(3):
            j,k = [a for a in range(3) if a!=axis]
            for sign in [-1,1]:
                points=[]
                for sj,sk in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                    p=c.copy();p[axis]+=sign*h[axis];p[j]+=sj*h[j];p[k]+=sk*h[k];points.append(p)
                face(output,points,c)
        return
    for axis in range(3):
        j,k = [a for a in range(3) if a!=axis]
        for sign in [-1,1]:
            points=[]
            for sj,sk in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                p=c.copy();p[axis]+=sign*h[axis];p[j]+=sj*(h[j]-r);p[k]+=sk*(h[k]-r);points.append(p)
            face(output,points,c)
    for axis in range(3):
        j,k = [a for a in range(3) if a!=axis]
        for sj in [-1,1]:
            for sk in [-1,1]:
                points=[]
                for side,at in [(-1,j),(-1,k),(1,k),(1,j)]:
                    p=c.copy();p[axis]+=side*(h[axis]-r)
                    p[j]+=sj*(h[j] if at==j else h[j]-r)
                    p[k]+=sk*(h[k] if at==k else h[k]-r)
                    points.append(p)
                face(output,points,c)
    for sx in [-1,1]:
        for sy in [-1,1]:
            for sz in [-1,1]:
                signs=np.array([sx,sy,sz]);points=[]
                for axis in range(3):
                    p=c+signs*(h-r);p[axis]+=signs[axis]*r;points.append(p)
                face(output,points,c)


def empty_geometry():
    return {k:[] for k in ['positions','normals','uv','tangents','indices']}


def validate_geometry(g):
    p=np.asarray(g['positions'],dtype=np.float64);n=np.asarray(g['normals']);t=np.asarray(g['tangents']);uv=np.asarray(g['uv']);ix=np.asarray(g['indices']).reshape(-1,3)
    assert np.isfinite(p).all() and np.isfinite(n).all() and np.isfinite(t).all() and np.isfinite(uv).all()
    assert ix.min()>=0 and ix.max()<len(p)
    cross=np.cross(p[ix[:,1]]-p[ix[:,0]],p[ix[:,2]]-p[ix[:,0]])
    assert np.all(np.linalg.norm(cross,axis=1)>1e-10)
    assert np.all(np.einsum('ij,ij->i',cross,n[ix[:,0]])>0)
    assert np.all(np.abs(np.einsum('ij,ij->i',n,t[:,:3]))<1e-8)
    return {'vertices':len(p),'triangles':len(ix),'bounds':[p.min(axis=0).tolist(),p.max(axis=0).tolist()]}


def build_profiles(source):
    doc,binary=unpack_glb(source)
    meshes=[];manifest=[]
    for mi,mesh in enumerate(doc['meshes']):
        for primitive in mesh['primitives']:
            material=doc['materials'][primitive['material']].get('name','')
            if material not in ['FacadeMullion','CornerMullion']:continue
            positions=accessor(doc,binary,primitive['attributes']['POSITION']).astype(float)
            indices=accessor(doc,binary,primitive['indices']).reshape(-1)
            assert len(indices)%36==0 and len(positions)%24==0
            triangles=indices.reshape(-1,3)
            ownership=triangles//24
            assert np.all(ownership==ownership[:,0,None])
            assert np.all(np.bincount(ownership[:,0],minlength=len(positions)//24)==12)
            profiled=empty_geometry();seals=empty_geometry();boxes=[]
            for begin in range(0,len(positions),24):
                group=positions[begin:begin+24]
                lo,hi=group.min(axis=0),group.max(axis=0)
                corners=np.unique(group,axis=0)
                assert len(corners)==8
                assert np.all((corners==lo)|(corners==hi))
                own=triangles[ownership[:,0]==begin//24]
                area=np.linalg.norm(np.cross(positions[own[:,1]]-positions[own[:,0]],positions[own[:,2]]-positions[own[:,0]]),axis=1).sum()/2
                size=hi-lo
                assert np.isclose(area,2*(size[0]*size[1]+size[1]*size[2]+size[2]*size[0]),rtol=1e-12,atol=1e-12)
                center=(lo+hi)/2;extent=hi-lo
                assert np.all(extent>0)
                expected_depth=.11 if material=='FacadeMullion' else .09
                axes=[a for a in [0,2] if abs(extent[a]-expected_depth)<2e-5]
                assert len(axes)==1,(mesh['name'],extent,axes)
                radial=axes[0];long_axis=int(np.argmax(extent));cross_axis=next(a for a in range(3) if a not in [radial,long_axis])
                box_geometry(center,extent,.003,profiled)
                gasket_center=center.copy();gasket_center[radial]-=np.sign(center[radial])*expected_depth*.1
                gasket_extent=extent.copy();gasket_extent[radial]=.012;gasket_extent[cross_axis]+=.006
                box_geometry(gasket_center,gasket_extent,0,seals)
                boxes.append({'center':center.tolist(),'size':extent.tolist(),'radial_axis':radial,'bevel_m':.003,'seal_center':gasket_center.tolist(),'seal_size':gasket_extent.tolist()})
            name=('Lobby' if mesh['name'].startswith('Floor_00') else 'Office')+'_'+('Facade' if material=='FacadeMullion' else 'Corner')+'Profile12'
            profile_check=validate_geometry(profiled);seal_check=validate_geometry(seals)
            assert np.allclose(np.asarray(profile_check['bounds']),np.asarray([positions.min(axis=0),positions.max(axis=0)]),atol=1e-12,rtol=0)
            meshes.append({'name':name,'parts':[profiled,seals]})
            manifest.append({'name':name,'original_mesh':mi,'original_mesh_name':mesh['name'],'original_material':material,'box_count':len(boxes),'profiles':profile_check,'seals':seal_check,'triangles':profile_check['triangles']+seal_check['triangles'],'boxes':boxes})
    assert len(meshes)==4 and len({x['name'] for x in meshes})==4
    output={'asset':{'version':'2.0','generator':'Local original script-authored frame profiles12'},'scene':0,'scenes':[{'nodes':list(range(len(meshes)))}],'nodes':[],'meshes':[],'materials':[{'name':'Aluminum_profile12','pbrMetallicRoughness':{'baseColorFactor':[.4,.43,.43,1],'metallicFactor':.55,'roughnessFactor':.54}},{'name':'Recessed_seal12','pbrMetallicRoughness':{'baseColorFactor':[.025,.03,.032,1],'metallicFactor':0,'roughnessFactor':.78}}],'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[]}
    payload=bytearray()
    def add_array(values,kind,component=5126):
        array=np.asarray(values,dtype='<f4' if component==5126 else '<u4')
        while len(payload)%4:payload.append(0)
        offset=len(payload);data=array.tobytes();payload.extend(data)
        view=len(output['bufferViews']);output['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(data)})
        a={'bufferView':view,'componentType':component,'count':len(array),'type':kind}
        if kind=='VEC3' and component==5126:a.update(min=array.min(axis=0).tolist(),max=array.max(axis=0).tolist())
        index=len(output['accessors']);output['accessors'].append(a);return index
    for mesh in meshes:
        primitives=[]
        for mat,g in enumerate(mesh['parts']):
            attributes={key:add_array(g[name],kind) for key,name,kind in [('POSITION','positions','VEC3'),('NORMAL','normals','VEC3'),('TEXCOORD_0','uv','VEC2'),('TANGENT','tangents','VEC4')]}
            primitives.append({'attributes':attributes,'indices':add_array(g['indices'],'SCALAR',5125),'material':mat,'mode':4})
        index=len(output['meshes']);output['meshes'].append({'name':mesh['name'],'primitives':primitives});output['nodes'].append({'name':mesh['name'],'mesh':index})
    output['buffers'][0]['byteLength']=len(payload)
    encoded=json.dumps(output,separators=(',',':')).encode('utf8');encoded+=b' '*((-len(encoded))%4)
    payload+=b'\0'*((-len(payload))%4)
    total=12+8+len(encoded)+8+len(payload)
    raw=struct.pack('<4sII',b'glTF',2,total)+struct.pack('<II',len(encoded),0x4e4f534a)+encoded+struct.pack('<II',len(payload),0x004e4942)+payload
    return raw,manifest


def main():
    pin=json.loads((OLD/'viewer-pin.json').read_text(encoding='utf8'))
    assert all(sha(OLD/'project'/n)==h for n,h in pin['source_files'].items())
    OUT.mkdir(exist_ok=False)
    owner={'owner':'commercial-frame-profiles12-20261118','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'authorization':'continuous local refinement; user continue after delivered11','scope':'Isolated geometric detail of existing frame members, no change to massing/floor count/opening layout, no gameplay or paid service','method':'original local script-authored GLB geometry; no GUI modeling or generation service','design':'3mm chamfered edges and 3mm side-reveal backing seals on measured original frame members. Dimensions artistic, not manufacturer/construction certification. No invented screws or hidden mechanism.'}
    (OUT/'ownership.json').write_text(json.dumps(owner,ensure_ascii=False,indent=2),encoding='utf8')
    project=OUT/'project';project.mkdir()
    protected=json.loads((OLD/'preparation.json').read_text(encoding='utf8'))['protected']
    for n,h in pin['source_files'].items():
        src=OLD/'project'/n;dest=project/n
        if src.suffix in {'.glb','.png'}:os.link(src,dest)
        else:shutil.copy2(src,dest)
        assert sha(dest)==h;protected[str(src)]=h
    for n in ['controller.py','launch.py','parallel-permission.json']:
        shutil.copy2(OLD/n,OUT/n)
    text=(project/'project.godot').read_text(encoding='utf8').replace('acabamento de referencia 11','perfis detalhados 12').replace('commercial-office-inspection11','commercial-office-inspection12')
    (project/'project.godot').write_text(text,encoding='utf8')
    raw,manifest=build_profiles(OLD/'project/model.glb')
    (project/'frame_profiles12.glb').write_bytes(raw)
    profiles={'source_model':str(OLD/'project/model.glb'),'source_model_sha256':pin['source_files']['model.glb'],'profile_model_sha256':sha(project/'frame_profiles12.glb'),'variants':manifest,'unique_boxes':sum(x['box_count'] for x in manifest),'triangles':sum(x['triangles'] for x in manifest),'owner':owner}
    (project/'profile_manifest.json').write_text(json.dumps(profiles,ensure_ascii=False,indent=2),encoding='utf8')
    (OUT/'preparation.json').write_text(json.dumps({'protected':protected,'owner':owner,'profiles_sha256':profiles['profile_model_sha256']},ensure_ascii=False,indent=2),encoding='utf8')
    parsed,binary=unpack_glb(project/'frame_profiles12.glb')
    for a in range(len(parsed['accessors'])):assert np.isfinite(accessor(parsed,binary,a)).all()
    print(json.dumps({'namespace':str(OUT),'variants':len(manifest),'original_frame_members':profiles['unique_boxes'],'new_unique_triangles':profiles['triangles'],'file_bytes':len(raw),'sha256':profiles['profile_model_sha256']},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
