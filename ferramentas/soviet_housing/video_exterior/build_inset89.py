"""Right-leaf front inset89; visible shallow rectangle, no hidden construction.
Exact88BIN retained as prefix. Only2front triangles replaced; no material-field changes.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/door-inset89'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rect(bounds,z):
    left,right,bottom,top=bounds
    return [np.array(p,dtype=float) for p in ((left,bottom,z),(right,bottom,z),(right,top,z),(left,top,z))]


def main():
    target=Path(os.environ.get('INSET89_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned89 output required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','top_approval','previous_delivery'):assert sha(claim[key])==claim[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    previous=json.loads(Path(claim['previous_delivery']).read_text())
    for p,h in previous['sources'].items():assert sha(p)==h
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='inset89_buffer_helpers');outputs=[]
    for row in claim['before88_models']:
        assert sha(row['path'])==row['sha256'];old,original=helper['read'](row['path']);doc=copy.deepcopy(old);blob=original
        meshes=[m for m in doc['meshes'] if m['name']=='primary_entrance_brown_leaf'];assert len(meshes)==1 and len(meshes[0]['primitives'])==1
        pr=meshes[0]['primitives'][0];ids=helper['get'](old,original,pr['indices']).reshape(-1,3);ps=helper['get'](old,original,pr['attributes']['POSITION']);tri=ps[ids]
        selected=(abs(tri[:,:,2]-4.295)<1e-6).all(axis=1);assert int(selected.sum())==2
        front=tri[selected].reshape(-1,3);lo=front.min(axis=0);hi=front.max(axis=0);assert np.all(front[:,2]==lo[2])
        pr['indices'],blob=helper['append'](doc,blob,ids[~selected].ravel(),'SCALAR','<u4',34963)
        outer=rect((lo[0],hi[0],lo[1],hi[1]),float(lo[2]));rim=rect(claim['inner_rim'],float(lo[2]));panel=rect(claim['inner_panel'],claim['recess_z']);triangles=[]
        for a,b in ((outer,rim),(rim,panel)):
            for i in range(4):
                j=(i+1)%4;triangles.extend(([a[i],a[j],b[j]],[a[i],b[j],b[i]]))
        triangles.extend(([panel[0],panel[1],panel[2]],[panel[0],panel[2],panel[3]]));assert len(triangles)==18
        positions=[];normals=[];tangents=[];uvs=[]
        for a,b,c in triangles:
            u=b-a;u/=np.linalg.norm(u);n=np.cross(b-a,c-a);assert np.linalg.norm(n)>1e-10;n/=np.linalg.norm(n);v=np.cross(n,u)
            positions.extend((a,b,c));normals.extend([n]*3);tangents.extend([list(u)+[1]]*3)
            uvs.extend(((0,0),(float(np.linalg.norm(b-a)),0),(float(np.dot(c-a,u)),float(np.dot(c-a,v)))))
        attrs={}
        for key,values,kind in [('POSITION',positions,'VEC3'),('NORMAL',normals,'VEC3'),('TANGENT',tangents,'VEC4'),('TEXCOORD_0',uvs,'VEC2')]:attrs[key],blob=helper['append'](doc,blob,values,kind)
        ix,blob=helper['append'](doc,blob,np.arange(len(positions),dtype='<u4'),'SCALAR','<u4',34963)
        mesh=len(doc['meshes']);doc['meshes'].append({'name':'primary_right_leaf_inset89','primitives':[{'attributes':attrs,'indices':ix,'material':pr['material']}]})
        node=len(doc['nodes']);doc['nodes'].append({'name':'primary_right_leaf_inset89','mesh':mesh});doc['nodes'][0]['children'].append(node)
        doc['nodes'][0]['extras']['door_inset89']={'removed_triangles':2,'added_triangles':18,'inner_rim':claim['inner_rim'],'inner_panel':claim['inner_panel'],'recess_z':claim['recess_z'],'scope':claim['scope']}
        doc['buffers'][0]['byteLength']=len(blob);text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob;outputs.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('INSET89_MODEL',p,sha(p),flush=True)
    for row in claim['before88_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
