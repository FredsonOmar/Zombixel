"""124 lower aggregate perimeter only, preserve123peaks/XY/count/UV/materials.
Procedural scoped artistic shoulder profile, not material measurement.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment124';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_attribute(doc,blob,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']];assert 'byteStride' not in v;n={'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];assert a['componentType']==5126;return np.frombuffer(blob,dtype='<f4',count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)


def transform(doc,blob,ledger,helper):
    p=doc['meshes'][138]['primitives'][0];assert p['material']==76 and doc['meshes'][138]['name']=='first_window_aggregate123_geometry';pos=read_attribute(doc,blob,p['attributes']['POSITION']).astype(float);old=pos.copy();mask=np.zeros(len(pos),bool)
    for fragment in ledger['fragments']:
        start=fragment['first_triangle']*3;stop=start+fragment['triangle_count']*3;peak=pos[start].copy();part=pos[start:stop];perimeter=(part[:,2]>4.50001)&(np.linalg.norm(part[:,:2]-peak[:2],axis=1)>1e-7);part[perimeter,2]=4.5+(part[perimeter,2]-4.5)*.35;mask[start:stop]=perimeter
    assert np.array_equal(pos[:,:2],old[:,:2]) and mask.any();tri=pos.reshape(-1,3,3);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];n=np.cross(e1,e2);assert np.all(np.linalg.norm(n,axis=1)>1e-10);n/=np.linalg.norm(n,axis=1)[:,None];normal=np.repeat(n,3,axis=0);uv=read_attribute(doc,blob,p['attributes']['TEXCOORD_0']).astype(float).reshape(-1,3,2);d1=uv[:,1]-uv[:,0];d2=uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];assert np.all(np.abs(det)>1e-12);t=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];b=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];t-=n*np.sum(n*t,axis=1)[:,None];t/=np.linalg.norm(t,axis=1)[:,None];w=np.where(np.sum(np.cross(n,t)*b,axis=1)>=0,1.,-1.);tangent=np.repeat(np.column_stack((t,w)),3,axis=0)
    for key,values,kind in [('POSITION',pos,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:p['attributes'][key],blob=helper['append'](doc,blob,values,kind)
    doc['nodes'][0]['extras']['environment124']={'scope':'Only123aggregateperimeterZabove4.5reducedto35percentformerheight;peaksXYrootscountUVmaps/materialsunchanged. Normals/tangentsrecomputed. Artisticprofile,notmeasurement.','perimeter_vertex_corners_changed':int(mask.sum()),'perimeter_gain':.35};return blob,int(mask.sum())


def main():
    target=Path(os.environ.get('ENVIRONMENT124_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment124 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_inward95.py')]};deps={Path(p).resolve():v for p,v in c['recipe_dependencies'].items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p]
    for key in ('source_delivery','accepted_variation','accepted_sill','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=helper['read'](row['path']);doc=copy.deepcopy(old);assert len(doc['meshes'])==139 and len(doc['materials'])==77;ledgerpath=Path(row['ledger']);assert sha(ledgerpath)==row['ledger_sha256'];ledger=json.loads(ledgerpath.read_text());blob,changed=transform(doc,blob,ledger,helper);outputs.append((row['case'],Path(row['path']).name,encode(doc,blob),ledger,changed))
    target.mkdir()
    for case,name,data,ledger,changed in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        ledger['model_sha256']=sha(p);ledger['shoulder_gain124']=.35;ledger['changed_perimeter_vertex_corners']=changed;(folder/'aggregate-ledger.json').write_text(json.dumps(ledger,indent=2),encoding='utf-8');print('ENVIRONMENT124_MODEL',case,p,sha(p),'PERIMETER_CORNERS',changed,flush=True)


if __name__=='__main__':main()
