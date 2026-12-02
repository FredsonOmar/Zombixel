"""125 continuous plaster height surface replacing only the isolated123overlay.
Artistic local geometry; source photographs are references, never texture pixels.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment125';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def attr(doc,blob,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']];assert 'byteStride' not in v;n={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];return np.frombuffer(blob,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)


def continuous_surface(doc,blob,helper,source):
    support,boundary=source['planar_support'](doc,blob,helper);lo=support.min(axis=(0,1));hi=support.max(axis=(0,1));step=.006;xs=np.linspace(lo[0],hi[0],int(np.ceil((hi[0]-lo[0])/step))+1);ys=np.linspace(lo[1],hi[1],int(np.ceil((hi[1]-lo[1])/step))+1);xx,yy=np.meshgrid(xs,ys);xy=np.column_stack((xx.ravel(),yy.ravel()));inside=np.zeros(len(xy),bool);distance=np.zeros(len(xy));a=support[:,0];e1=support[:,1]-a;e2=support[:,2]-a;det=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];ba=boundary[:,0];bv=boundary[:,1]-ba;bl=np.sum(bv*bv,axis=1)
    for start in range(0,len(xy),1024):
        q=xy[start:start+1024];v=q[:,None,:]-a;u=(v[:,:,0]*e2[:,1]-v[:,:,1]*e2[:,0])/det;w=(e1[:,0]*v[:,:,1]-e1[:,1]*v[:,:,0])/det;inside[start:start+len(q)]=((u>=-1e-8)&(w>=-1e-8)&(u+w<=1+1e-8)).any(axis=1);delta=q[:,None,:]-ba;ratio=np.clip(np.sum(delta*bv,axis=2)/bl,0,1);distance[start:start+len(q)]=np.linalg.norm(delta-ratio[:,:,None]*bv,axis=2).min(axis=1)
    rng=np.random.default_rng(125031)
    def noise(n):
        return np.asarray(Image.fromarray(rng.integers(0,256,(n,n),dtype=np.uint8)).resize((len(xs),len(ys)),Image.Resampling.BILINEAR),dtype=float)/255
    mortar=.00035+.00110*(noise(256)*.60+noise(96)*.40);grain=np.zeros_like(mortar);p=doc['meshes'][138]['primitives'][0];pos=attr(doc,blob,p['attributes']['POSITION']);idx=attr(doc,blob,p['indices']).reshape(-1,3);tri=pos[idx].astype(float);normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);valid=normal[:,2]>1e-12
    # Rasterize the actual upper source123 faces, not a regenerated particle recipe.
    for points in tri[valid]:
        lx=max(0,int(np.searchsorted(xs,points[:,0].min(),side='left')));hx=min(len(xs),int(np.searchsorted(xs,points[:,0].max(),side='right')));ly=max(0,int(np.searchsorted(ys,points[:,1].min(),side='left')));hy=min(len(ys),int(np.searchsorted(ys,points[:,1].max(),side='right')))
        if hx<=lx or hy<=ly:continue
        x=xx[ly:hy,lx:hx]-points[0,0];y=yy[ly:hy,lx:hx]-points[0,1];a1=points[1]-points[0];a2=points[2]-points[0];d=a1[0]*a2[1]-a1[1]*a2[0];u=(x*a2[1]-y*a2[0])/d;v=(a1[0]*y-a1[1]*x)/d;mask=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8);z=points[0,2]+u*a1[2]+v*a2[2]-4.5;view=grain[ly:hy,lx:hx];view[:]=np.maximum(view,np.where(mask,z,0))
    # Smooth union connects raised grains to a nonflat mortar field.
    height=mortar+np.logaddexp(0,(grain-mortar)/.00050)*.00050;fade=np.clip((distance.reshape(xx.shape)-.012)/.025,0,1);height=4.4998+(height+.0002)*fade;keep=inside.reshape(xx.shape);cells=keep[:-1,:-1]&keep[1:,:-1]&keep[:-1,1:]&keep[1:,1:];j,i=np.nonzero(cells);a=j*len(xs)+i;b=a+1;c=a+len(xs);d=c+1;ids=np.stack((a,b,d,a,d,c),axis=1).reshape(-1,3);positions=np.column_stack((xx.ravel(),yy.ravel(),height.ravel())).astype('<f4');faces=positions[ids].astype(float);e1=faces[:,1]-faces[:,0];e2=faces[:,2]-faces[:,0];raw=np.cross(e1,e2);assert np.all(raw[:,2]>0);sums=np.zeros_like(positions,dtype=float)
    for k in range(3):np.add.at(sums,ids[:,k],raw)
    lengths=np.linalg.norm(sums,axis=1);sums[lengths>0]/=lengths[lengths>0,None];ns=sums[ids];uv0=faces[:,:,:2]*.5;d1=uv0[:,1]-uv0[:,0];d2=uv0[:,2]-uv0[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];t=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];bit=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];tan=t[:,None,:]-ns*np.sum(t[:,None,:]*ns,axis=2)[:,:,None];tan/=np.linalg.norm(tan,axis=2)[:,:,None];w=np.where(np.sum(np.cross(ns,tan)*bit[:,None,:],axis=2)>=0,1.,-1.);tangents=np.concatenate((tan,w[:,:,None]),axis=2);positions=faces.reshape(-1,3);normals=ns.reshape(-1,3);tangents=tangents.reshape(-1,4);uv0=uv0.reshape(-1,2);uv2=np.column_stack(((positions[:,0]-6)/3,(5.95-positions[:,1])/2.7));report={'grid_dimensions':[len(xs),len(ys)],'grid_spacing_nominal':step,'source_planar_triangles':len(support),'source_overlay_triangles':len(tri),'source_features':4200,'continuous_triangles':len(faces),'vertices_exported':len(positions),'height_above_wall_min_max':[float(positions[:,2].min()-4.5),float(positions[:,2].max()-4.5)],'outer_edge_fades_below_existing_wall':True,'smooth_vertex_normals_corner_tangents':True,'not_closed_solid':'Open continuous height surface, supported/closed visually by unchanged original wall.'};return positions,normals,tangents,uv0,uv2,report


def main():
    target=Path(os.environ.get('ENVIRONMENT125_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment125 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_inward95.py','build_environment123.py')]};deps={Path(p).resolve():v for p,v in c['recipe_dependencies'].items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p]
    for k in ('source_delivery','accepted_variation','accepted_sill','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));source=runpy.run_path(str(Path(__file__).with_name('build_environment123.py')));encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];cache=None;target.mkdir()
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=helper['read'](row['path']);doc=copy.deepcopy(old);assert len(doc['meshes'])==139 and len(doc['materials'])==77
        if cache is None:cache=continuous_surface(old,blob,helper,source)
        pos,norm,tan,uv0,uv2,report=cache;attrs={}
        for key,values,kind in [('POSITION',pos,'VEC3'),('NORMAL',norm,'VEC3'),('TANGENT',tan,'VEC4'),('TEXCOORD_0',uv0,'VEC2'),('TEXCOORD_2',uv2,'VEC2')]:attrs[key],blob=helper['append'](doc,blob,values,kind)
        attrs['TEXCOORD_1']=attrs['TEXCOORD_0'];idx,blob=helper['append'](doc,blob,np.arange(len(pos),dtype='<u4'),'SCALAR','<u4',34963);mat=copy.deepcopy(doc['materials'][74]);mat['name']='first_window_continuous125_plaster';mat['extras']={'scope':c['scope'],'kind':'Continuous local plaster height surface, not discrete closed shards, artistic approximation'};doc['materials'].append(mat);doc['meshes'][138]={'name':'first_window_continuous125_plaster','primitives':[{'attributes':attrs,'indices':idx,'material':77}]};node=next(n for n in doc['nodes'] if n.get('mesh')==138);node['name']='first_window_continuous125_plaster';node['extras']={'scope':'125 replaces isolated123 overlay with a continuous height surface; original wall and accepted neighbours unchanged'};doc['nodes'][0]['extras']['environment125']={'scope':c['scope'],'geometry':report};folder=target/row['case'];folder.mkdir();p=folder/Path(row['path']).name
        with p.open('xb') as f:f.write(encode(doc,blob))
        (folder/'surface125.json').write_text(json.dumps({'model_sha256':sha(p),**report},indent=2),encoding='utf-8');print('ENVIRONMENT125_MODEL',row['case'],p,sha(p),'TRIANGLES',report['continuous_triangles'],flush=True)


if __name__=='__main__':main()
