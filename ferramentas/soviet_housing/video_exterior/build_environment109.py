"""109 real bounded plaster side rims, continuous front/bevel/return deformation."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment109'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def replacement(attrs,nominal,split):
    knots=np.asarray(nominal['knots_y_recession_x']);left=np.mean(attrs['POSITION'][:,0])<7.5;band=nominal['left_x_band'] if left else nominal['right_x_band'];polys=[[{k:v[j].astype(float).copy() for k,v in attrs.items()} for j in range(3)]]
    planes=[(1,float(np.float32(y))) for y in knots[:,0]]+[(0,float(np.float32(x))) for x in band]+[(2,float(np.float32(nominal[k]))) for k in ('back_of_effect_z','full_effect_z')]
    for axis,p in planes:polys=[part for poly in polys for part in split(poly,axis,p)]
    triangles=[];before_area=0
    for poly in polys:
        for j in range(1,len(poly)-1):
            corners=[copy.deepcopy(poly[i]) for i in (0,j,j+1)];original=np.array([v['POSITION'] for v in corners]);cross=np.cross(original[1]-original[0],original[2]-original[0]);area=np.linalg.norm(cross)
            if area<1e-11:continue
            before_area+=area/2
            for v in corners:
                p=v['POSITION'];depth=np.clip((p[2]-float(np.float32(nominal['back_of_effect_z'])))/(float(np.float32(nominal['full_effect_z']))-float(np.float32(nominal['back_of_effect_z']))),0,1);width=np.clip((p[0]-float(np.float32(band[0])))/(float(np.float32(band[1]))-float(np.float32(band[0]))),0,1);width=width if left else 1-width;amount=np.interp(p[1],knots[:,0],knots[:,1],left=0,right=0)*depth*width;p[0]+=amount*(-1 if left else nominal['right_scale']);v['POSITION']=p.astype(np.float32).astype(float)
            p=np.array([v['POSITION'] for v in corners]);n=np.cross(p[1]-p[0],p[2]-p[0]);length=np.linalg.norm(n)
            if length<1e-11:continue
            n/=length;uv=np.array([v['TEXCOORD_0'] for v in corners]).astype(np.float32).astype(float);du=uv[1:]-uv[0];e=p[1:]-p[0];det=du[0,0]*du[1,1]-du[0,1]*du[1,0];assert abs(det)>1e-15
            tangent=(e[0]*du[1,1]-e[1]*du[0,1])/det;bt=(e[1]*du[0,0]-e[0]*du[1,0])/det;tangent-=n*np.dot(n,tangent);tangent/=np.linalg.norm(tangent);w=1 if np.dot(np.cross(n,tangent),bt)>=0 else -1
            for v in corners:v['NORMAL']=n;v['TANGENT']=np.r_[tangent,w]
            triangles.append(corners)
    p=np.asarray(attrs['POSITION'],float);expected=np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))/2;assert abs(before_area-expected)<1e-7,(before_area,expected)
    return triangles


def main():
    target=Path(os.environ.get('ENVIRONMENT109_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment109 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for k in ('source_delivery','accepted_window','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');rd=load('build_door86.py')['accessor'];encode=load('build_inward95.py')['encode'];split=load('build_environment105.py')['split'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;ledger=[]
        for mi,pi,selected in c['nominal']['mesh_primitive_faces']:
            p=old['meshes'][mi]['primitives'][pi];ix=rd(old,original,p['indices']).reshape(-1,3);attrs={k:rd(old,original,index) for k,index in p['attributes'].items()};values={k:[] for k in attrs};pieces=0
            for face,indices in enumerate(ix):
                if face in selected:
                    t=replacement({k:v[indices] for k,v in attrs.items()},c['nominal'],split);pieces+=len(t)
                    for triangle in t:
                        for vertex in triangle:
                            for k in values:values[k].append(vertex[k])
                else:
                    for k in values:values[k].extend(attrs[k][indices])
            q=copy.deepcopy(p);q['attributes']={}
            for k,v in values.items():q['attributes'][k],blob=h['append'](doc,blob,np.array(v),old['accessors'][p['attributes'][k]]['type'])
            q['indices'],blob=h['append'](doc,blob,np.arange(len(values['POSITION']),dtype='<u4'),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q;ledger.append({'mesh':mi,'primitive':pi,'removed_source_faces':selected,'added_triangles':pieces,'old_triangles':len(ix),'new_triangles':len(values['POSITION'])//3})
        doc['nodes'][0]['extras']['environment109']={'scope':c['scope'],'geometry_ledger':ledger,'max_left_recession_artistic':.0049,'max_right_recession_artistic':.004165,'historical_scope_metadata_retained':True,'visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob),ledger))
    target.mkdir()
    for case,name,data,ledger in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT109_MODEL',case,p,sha(p),json.dumps(ledger),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
