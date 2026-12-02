"""105 bounded real upper plaster edge, no overlay or accepted window change."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment105'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def split(poly,axis,plane):
    halves=[]
    for sign in (-1,1):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            da=sign*(a['POSITION'][axis]-plane);db=sign*(b['POSITION'][axis]-plane)
            if da>=-1e-10:out.append(a)
            if (da>1e-10 and db< -1e-10) or (da< -1e-10 and db>1e-10):
                f=da/(da-db);v={key:a[key]+f*(b[key]-a[key]) for key in a};v['POSITION'][axis]=plane;out.append(v)
        if len(out)>=3:halves.append(out)
    return halves


def replacement(attrs,nominal):
    knots=np.array(nominal['knots_x_lift_y']);polys=[[{key:value[j].astype(float).copy() for key,value in attrs.items()} for j in range(3)]]
    planes=[(0,float(np.float32(x))) for x in knots[:,0]]+[(1,float(np.float32(nominal['top_of_effect_y'])))]+[(2,float(np.float32(nominal['back_of_effect_z']))),(2,float(np.float32(nominal['full_effect_z'])))]
    for axis,p in planes:
        polys=[part for poly in polys for part in split(poly,axis,p)]
    triangles=[];before_area=0
    for poly in polys:
        for j in range(1,len(poly)-1):
            corners=[copy.deepcopy(poly[i]) for i in (0,j,j+1)];original=np.array([x['POSITION'] for x in corners]);cross=np.cross(original[1]-original[0],original[2]-original[0]);area=np.linalg.norm(cross)
            if area<1e-11:continue
            before_area+=area/2
            for v in corners:
                p=v['POSITION'];depth=np.clip((p[2]-float(np.float32(nominal['back_of_effect_z'])))/(float(np.float32(nominal['full_effect_z']))-float(np.float32(nominal['back_of_effect_z']))),0,1);vertical=np.clip((float(np.float32(nominal['top_of_effect_y']))-p[1])/(float(np.float32(nominal['top_of_effect_y']))-float(np.float32(nominal['front_y']))),0,1);lift=np.interp(p[0],knots[:,0],knots[:,1],left=0,right=0);p[1]+=lift*depth*vertical;v['POSITION']=p.astype(np.float32).astype(float)
            p=np.array([v['POSITION'] for v in corners]);n=np.cross(p[1]-p[0],p[2]-p[0]);length=np.linalg.norm(n)
            if length<1e-11:continue
            n/=length;uv=np.array([v['TEXCOORD_0'] for v in corners]).astype(np.float32).astype(float);du=uv[1:]-uv[0];e=p[1:]-p[0];det=du[0,0]*du[1,1]-du[0,1]*du[1,0];assert abs(det)>1e-15
            tangent=(e[0]*du[1,1]-e[1]*du[0,1])/det;bt=(e[1]*du[0,0]-e[0]*du[1,0])/det;tangent-=n*np.dot(n,tangent);tangent/=np.linalg.norm(tangent);w=1 if np.dot(np.cross(n,tangent),bt)>=0 else -1
            for v in corners:v['NORMAL']=n;v['TANGENT']=np.r_[tangent,w]
            triangles.append(corners)
    expected=np.array(attrs['POSITION'],float);source_area=np.linalg.norm(np.cross(expected[1]-expected[0],expected[2]-expected[0]))/2
    assert abs(before_area-source_area)<1e-7,(before_area,source_area)
    return triangles


def main():
    target=Path(os.environ.get('ENVIRONMENT105_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment105 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('source_delivery','accepted_window','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(name):return runpy.run_path(str(Path(__file__).with_name(name)))
    h=load('build_bulb81.py');rd=load('build_door86.py')['accessor'];encode=load('build_inward95.py')['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;ledger=[]
        for mi,pi,selected in c['nominal']['mesh_primitive_faces']:
            p=old['meshes'][mi]['primitives'][pi];ix=rd(old,original,p['indices']).reshape(-1,3);attrs={key:rd(old,original,index) for key,index in p['attributes'].items()};values={key:[] for key in attrs};pieces=0
            for face,indices in enumerate(ix):
                if face in selected:
                    t=replacement({key:v[indices] for key,v in attrs.items()},c['nominal']);pieces+=len(t)
                    for triangle in t:
                        for vertex in triangle:
                            for key in values:values[key].append(vertex[key])
                else:
                    for key in values:values[key].extend(attrs[key][indices])
            q=copy.deepcopy(p);q['attributes']={}
            for key,v in values.items():q['attributes'][key],blob=h['append'](doc,blob,np.array(v),old['accessors'][p['attributes'][key]]['type'])
            q['indices'],blob=h['append'](doc,blob,np.arange(len(values['POSITION']),dtype='<u4'),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q;ledger.append({'mesh':mi,'primitive':pi,'removed_source_faces':selected,'added_triangles':pieces,'old_triangles':len(ix),'new_triangles':len(values['POSITION'])//3})
        doc['nodes'][0]['extras']['environment105']={'scope':c['scope'],'geometry_ledger':ledger,'maximum_edge_lift_artistic':.0073,'old_scope_metadata_is_historical':True,'visual_approval':'pending','no_added_materials_images':True};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob),ledger))
    target.mkdir()
    for case,name,data,ledger in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT105_MODEL',case,p,sha(p),json.dumps(ledger),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
