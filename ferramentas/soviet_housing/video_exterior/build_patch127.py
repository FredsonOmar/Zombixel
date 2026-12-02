"""127 isolated .6-square plaster form study; compare actual125crop vs newgrainfield.
No project-model edits. Artistic sample dimensions, not measured from photo.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment127';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
B=(8.18,8.78,4.38,4.98)


def values(doc,blob,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']];assert 'byteStride' not in v;n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];return np.frombuffer(blob,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)


def field():
    n=401;rng=np.random.default_rng(127031);xs=np.linspace(B[0],B[1],n);ys=np.linspace(B[2],B[3],n);xx,yy=np.meshgrid(xs,ys)
    def noise(size):return np.asarray(Image.fromarray(rng.integers(0,256,(size,size),dtype=np.uint8)).resize((n,n),Image.Resampling.BILINEAR),dtype=float)/255
    base=.00035+.0012*noise(250)+.00025*noise(48);grain=np.zeros_like(base);counts={'fine':1800,'medium':600,'coarse':110};records=[]
    for role,count,radius,amplitude in [('fine',counts['fine'],(.0010,.0028),(.0005,.0018)),('medium',counts['medium'],(.003,.0075),(.0012,.0045)),('coarse',counts['coarse'],(.007,.018),(.003,.009))]:
        for _ in range(count):
            cx=rng.uniform(B[0]-.02,B[1]+.02);cy=rng.uniform(B[2]-.02,B[3]+.02);rx,ry=rng.uniform(*radius,2);height=rng.uniform(*amplitude);angle=rng.uniform(0,2*np.pi);s,c=np.sin(angle),np.cos(angle);extent=max(rx,ry)*1.6;ix=np.flatnonzero((xs>=cx-extent)&(xs<=cx+extent));iy=np.flatnonzero((ys>=cy-extent)&(ys<=cy+extent))
            if not len(ix) or not len(iy):continue
            x=xx[np.ix_(iy,ix)]-cx;y=yy[np.ix_(iy,ix)]-cy;u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry;distance=np.full_like(u,-100)
            for phase in np.linspace(0,2*np.pi,6,endpoint=False)+rng.uniform(-.2,.2,6):distance=np.maximum(distance,(u*np.cos(phase)+v*np.sin(phase))/rng.uniform(.70,1.1))
            tilt=rng.uniform(-.22,.22,4);cap=np.minimum(.74+tilt[0]*u+tilt[1]*v,.80+tilt[2]*u+tilt[3]*v);rim=np.clip((1-distance)*5,0,1);shape=np.maximum(cap,0)*rim;shard=height*shape;where=np.ix_(iy,ix);grain[where]=np.maximum(grain[where],shard);records.append({'role':role,'center':[float(cx),float(cy)],'radii':[float(rx),float(ry)],'height':float(height)})
    # Narrow smooth maximum binds bases without erasing the clipped upper planes.
    h=base+np.logaddexp(0,(grain-base)/.00013)*.00013;return xx,yy,4.5+h,records


def geometry():
    xx,yy,z,records=field();nx=xx.shape[1];j,i=np.indices((xx.shape[0]-1,nx-1));a=j.ravel()*nx+i.ravel();b=a+1;c=a+nx;d=c+1;idx=np.stack((a,b,d,a,d,c),axis=1).reshape(-1,3);pos=np.column_stack((xx.ravel(),yy.ravel(),z.ravel())).astype('<f4');tri=pos[idx].astype(float);raw=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);unit=raw/np.linalg.norm(raw,axis=1)[:,None];incident=np.full((len(pos),8),-1,np.int32);count=np.zeros(len(pos),np.int32)
    for fi,vertices in enumerate(idx):
        for vi in vertices:incident[vi,count[vi]]=fi;count[vi]+=1
    ns=np.zeros((len(idx),3,3),float)
    for corner in range(3):
        for slot in range(8):
            adj=incident[idx[:,corner],slot];valid=adj>=0;safe=np.maximum(adj,0);accept=valid&(np.sum(unit*unit[safe],axis=1)>=np.cos(np.deg2rad(45)));ns[accept,corner]+=raw[safe[accept]]
    ns/=np.linalg.norm(ns,axis=2)[:,:,None];uv=tri[:,:,:2]*.5;e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];d1=uv[:,1]-uv[:,0];d2=uv[:,2]-uv[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];t=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];b=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];tan=t[:,None,:]-ns*np.sum(t[:,None,:]*ns,axis=2)[:,:,None];tan/=np.linalg.norm(tan,axis=2)[:,:,None];w=np.where(np.sum(np.cross(ns,tan)*b[:,None,:],axis=2)>=0,1.,-1.);p=tri.reshape(-1,3);uv=uv.reshape(-1,2);return {'POSITION':p,'NORMAL':ns.reshape(-1,3),'TANGENT':np.concatenate((tan,w[:,:,None]),axis=2).reshape(-1,4),'TEXCOORD_0':uv,'TEXCOORD_1':uv,'TEXCOORD_2':np.column_stack(((p[:,0]-6)/3,(5.95-p[:,1])/2.7))},records


def minimal_document(source,blob,helper):
    mat=copy.deepcopy(source['materials'][77]);texture_ids=sorted({mat['pbrMetallicRoughness']['baseColorTexture']['index'],mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index'],mat['normalTexture']['index']});doc={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'plaster127_isolated_sample','mesh':0}],'meshes':[],'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[],'materials':[mat],'images':[],'textures':[],'samplers':[]};out=b'';mapping={}
    for ti in texture_ids:
        texture=copy.deepcopy(source['textures'][ti]);im=source['images'][texture['source']];v=source['bufferViews'][im['bufferView']];payload=blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];out+=b'\0'*(-len(out)%4);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(out),'byteLength':len(payload)});out+=payload;texture['source']=len(doc['images']);doc['images'].append({'name':im.get('name','source_image'),'mimeType':im['mimeType'],'bufferView':view});sampler=copy.deepcopy(source['samplers'][texture['sampler']]);texture['sampler']=len(doc['samplers']);doc['samplers'].append(sampler);mapping[ti]=len(doc['textures']);doc['textures'].append(texture)
    mat['pbrMetallicRoughness']['baseColorTexture']['index']=mapping[mat['pbrMetallicRoughness']['baseColorTexture']['index']];mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']=mapping[mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']];mat['normalTexture']['index']=mapping[mat['normalTexture']['index']];return doc,out


def main():
    target=Path(os.environ.get('PATCH127_OUT',str(OUT/'samples'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned127output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('baseline_delivery','baseline_model','reference','variation120'):assert sha(c[key])==c[key+'_sha256']
    for p,v in c['recipe_dependencies'].items():assert sha(p)==v
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];old,blob=helper['read'](c['baseline_model']);p=old['meshes'][138]['primitives'][0];idx=values(old,blob,p['indices']).reshape(-1,3);pos=values(old,blob,p['attributes']['POSITION']);tri=pos[idx];keep=((tri[:,:,0]>=B[0])&(tri[:,:,0]<=B[1])&(tri[:,:,1]>=B[2])&(tri[:,:,1]<=B[3])).all(axis=1);assert keep.sum()>1000;current={key:values(old,blob,index)[idx[keep]].reshape(-1,values(old,blob,index).shape[1]) for key,index in p['attributes'].items()};candidate,records=geometry();target.mkdir();rows=[]
    for case,data in [('control125',current),('candidate127',candidate)]:
        doc,out=minimal_document(old,blob,helper);attrs={}
        for key,a in data.items():attrs[key],out=helper['append'](doc,out,a,{2:'VEC2',3:'VEC3',4:'VEC4'}[a.shape[1]])
        index,out=helper['append'](doc,out,np.arange(len(data['POSITION']),dtype='<u4'),'SCALAR','<u4',34963);doc['meshes']=[{'name':case,'primitives':[{'attributes':attrs,'indices':index,'material':0}]}];doc['nodes'][0]['name']=case;path=target/(case+'.glb')
        with path.open('xb') as f:f.write(encode(doc,out))
        rows.append({'case':case,'path':str(path),'sha256':sha(path),'triangles':len(data['POSITION'])//3,'bytes':path.stat().st_size})
    (target/'manifest.json').write_text(json.dumps({'samples':rows,'source_model':c['baseline_model'],'source_sha256':c['baseline_model_sha256'],'patch_bounds_artistic':list(B),'grain_records':records,'generator_sha256':sha(__file__),'source_material_repacked_not_repainted':True,'integrated':False},indent=2),encoding='utf-8');print('PATCH127_BUILT',rows,flush=True)


if __name__=='__main__':main()
