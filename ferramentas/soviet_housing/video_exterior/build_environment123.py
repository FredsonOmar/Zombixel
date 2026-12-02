"""123 physical aggregate overlay, only on existing flat front plaster74.
Local script-authored artistic dimensions, not a scan or measured construction.
Existing model and all materials/images remain unchanged; one added mesh/material.
"""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment123'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def planar_support(doc,blob,helper):
    p=doc['meshes'][1]['primitives'][1];assert p['material']==74
    pos=helper['get'](doc,blob,p['attributes']['POSITION']);norm=helper['get'](doc,blob,p['attributes']['NORMAL']);ids=helper['get'](doc,blob,p['indices']).reshape(-1,3)
    select=(norm[ids][...,2]>.999999).all(axis=1)&(np.abs(pos[ids][...,2]-4.5)<1e-6).all(axis=1)
    tri=pos[ids[select],:2].astype(float);assert len(tri)>0
    edges=Counter()
    for points in tri:
        for a,b in zip(points,np.roll(points,-1,axis=0)):
            edges[tuple(sorted((tuple(np.round(a,6)),tuple(np.round(b,6)))))]+=1
    boundary=np.asarray([edge for edge,count in edges.items() if count==1]);assert len(boundary)>0
    return tri,boundary


def fragments(tri,boundary,count):
    rng=np.random.default_rng(123031);cross=np.cross(np.column_stack((tri[:,1]-tri[:,0],np.zeros(len(tri)))),np.column_stack((tri[:,2]-tri[:,0],np.zeros(len(tri)))))[:,2];area=np.abs(cross)*.5;cdf=np.cumsum(area)/area.sum();ba=boundary[:,0];vec=boundary[:,1]-ba;length2=np.sum(vec*vec,axis=1);faces=[];ledger=[];tries=0;occupied={};cell=.032
    while len(ledger)<count:
        tries+=1;assert tries<count*30,'Not enough supported footprint area'
        index=int(np.searchsorted(cdf,rng.random()));u,v=rng.random(2)
        if u+v>1:u,v=1-u,1-v
        center=tri[index,0]+u*(tri[index,1]-tri[index,0])+v*(tri[index,2]-tri[index,0]);rx,ry=rng.uniform(.005,.015,2);radius=max(rx,ry);delta=center-ba;q=np.clip(np.sum(delta*vec,axis=1)/length2,0,1);dist=np.linalg.norm(delta-q[:,None]*vec,axis=1)
        if dist.min()<radius+.001:continue
        key=tuple(np.floor(center/cell).astype(int));neighbors=[row for dx in (-1,0,1) for dy in (-1,0,1) for row in occupied.get((key[0]+dx,key[1]+dy),())]
        if any(np.linalg.norm(center-other)<radius+other_radius+.0005 for other,other_radius in neighbors):continue
        occupied.setdefault(key,[]).append((center.copy(),radius))
        n=int(rng.integers(5,8));angles=(np.arange(n)+rng.uniform(-.19,.19,n))*2*np.pi/n;angle=rng.uniform(0,2*np.pi);c,s=np.cos(angle),np.sin(angle);xy=(np.column_stack((np.cos(angles)*rx,np.sin(angles)*ry))*rng.uniform(.70,1,(n,1)))@np.array(((c,s),(-s,c)));topratio=rng.uniform(.72,.92);offset=rng.uniform(-.07,.07,2)*min(rx,ry);height=rng.uniform(.0015,.0055);tilt=rng.uniform(-.22,.22,2);root=np.column_stack((center+xy,np.full(n,4.4995)));topxy=xy*topratio+offset;top=np.column_stack((center+topxy,4.5+height*rng.uniform(.20,.85,n)));topcenter=np.array((*(center+offset),4.5+height*(1+offset[0]/rx*tilt[0]+offset[1]/ry*tilt[1])));basecenter=np.array((*center,4.4995));start=len(faces)
        for j in range(n):
            k=(j+1)%n;faces.extend(([topcenter,top[j],top[k]],[root[j],root[k],top[k]],[root[j],top[k],top[j]],[basecenter,root[k],root[j]]))
        ledger.append({'center':center.tolist(),'radii':[float(rx),float(ry)],'height':float(height),'sides':n,'first_triangle':start,'triangle_count':4*n,'boundary_clearance':float(dist.min()),'support_triangle':index})
    return np.asarray(faces),ledger


def append_aggregate(doc,blob,triangles,helper):
    pos=triangles.reshape(-1,3);e1=triangles[:,1]-triangles[:,0];e2=triangles[:,2]-triangles[:,0];n=np.cross(e1,e2);assert np.all(np.linalg.norm(n,axis=1)>1e-10);n/=np.linalg.norm(n,axis=1)[:,None];norm=np.repeat(n,3,axis=0)
    uv0=pos[:,:2]*.5;uv2=np.column_stack(((pos[:,0]-6)/3,(5.95-pos[:,1])/2.7));tex=uv0.reshape(-1,3,2);d1=tex[:,1]-tex[:,0];d2=tex[:,2]-tex[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];assert np.all(np.abs(det)>1e-12);t=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];bit=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None];t-=n*np.sum(t*n,axis=1)[:,None];t/=np.linalg.norm(t,axis=1)[:,None];w=np.where(np.sum(np.cross(n,t)*bit,axis=1)>=0,1.,-1.);tangent=np.repeat(np.column_stack((t,w)),3,axis=0)
    attrs={}
    for key,values,kind in [('POSITION',pos,'VEC3'),('NORMAL',norm,'VEC3'),('TANGENT',tangent,'VEC4'),('TEXCOORD_0',uv0,'VEC2'),('TEXCOORD_1',uv0,'VEC2'),('TEXCOORD_2',uv2,'VEC2')]:attrs[key],blob=helper['append'](doc,blob,values,kind)
    idx,blob=helper['append'](doc,blob,np.arange(len(pos),dtype='<u4'),'SCALAR','<u4',34963)
    mat=copy.deepcopy(doc['materials'][74]);mat['name']='first_window_aggregate123_geometry';mat.pop('normalTexture');mat['extras']={'scope':'Added123geometricshardsonfrontplasteronly,samealbedoUV2projectionandroughnessbindings74,nocosmeticnormalonnewchips','source_material74_extras_preserved_as_provenance':copy.deepcopy(doc['materials'][74].get('extras',{})),'kind':'Script-authoredsurfacegeometry,notmeasuredaggregateorstructuralmaterial'};material=len(doc['materials']);doc['materials'].append(mat);mesh=len(doc['meshes']);doc['meshes'].append({'name':'first_window_aggregate123_geometry','primitives':[{'attributes':attrs,'indices':idx,'material':material}]});node=len(doc['nodes']);doc['nodes'].append({'name':'first_window_aggregate123_geometry','mesh':mesh,'extras':{'scope':'Local protruding angular plaster aggregates; artistic dimensions; not structural/collision certification'}});doc['nodes'][0]['children'].append(node)
    return blob


def main():
    target=Path(os.environ.get('ENVIRONMENT123_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment123 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_inward95.py')]};deps={Path(p).resolve():v for p,v in c['recipe_dependencies'].items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p],'Recipe dependency changed'
    for k in ('source_delivery','accepted_variation','accepted_sill','reference'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,blob=helper['read'](row['path']);doc=copy.deepcopy(old);assert len(doc['materials'])==76 and len(doc['images'])==49;tri,boundary=planar_support(old,blob,helper);faces,ledger=fragments(tri,boundary,c['fragment_count']);blob=append_aggregate(doc,blob,faces,helper);doc['nodes'][0]['extras']['environment123']={'scope':c['scope'],'fragment_count':len(ledger),'added_triangles':len(faces),'source_flat_triangles':len(tri),'artistic_dimensions_not_measured':True};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob),ledger,len(faces)))
    target.mkdir()
    for case,name,data,ledger,total in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        (folder/'aggregate-ledger.json').write_text(json.dumps({'model_sha256':sha(p),'fragments':ledger,'added_triangles':total},indent=2),encoding='utf-8');print('ENVIRONMENT123_MODEL',case,p,sha(p),'FRAGMENTS',len(ledger),'ADDED_TRIANGLES',total,flush=True)


if __name__=='__main__':main()
