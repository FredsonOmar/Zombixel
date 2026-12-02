"""Remove exposed pale return extensions, not window frames or saved finishes."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-lines-cleanup120';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def clip(poly,bound,keep_above):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da=a[1]-bound;db=b[1]-bound;ina=da>=0 if keep_above else da<=0;inb=db>=0 if keep_above else db<=0
        if ina:out.append(a)
        if ina!=inb:
            q=a+(b-a)*(da/(da-db));q[1]=bound;out.append(q)
    return out


def main():
    target=Path(os.environ.get('WINDOW_LINES120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned window-line output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];helper=runpy.run_path(str(T/'build_bulb81.py'));values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];old,blob=helper['read'](c['source_model']);doc=copy.deepcopy(old);mi=next(i for i,m in enumerate(old['meshes']) if m['name']==c['target_mesh']);wallmesh=next(m for m in old['meshes'] if m['name']=='exposed_aggregate_facade');walls={}
    for p in wallmesh['primitives']:
        material=p['material'];attrs={k:values(old,blob,ai) for k,ai in p['attributes'].items()};ids=values(old,blob,p['indices']).astype(int).reshape(-1,3);tri=attrs['POSITION'][ids].astype(float);normal=attrs['NORMAL'][ids];keep=(abs(tri[:,:,2]-4.5)<1e-6).all(axis=1)&(normal[:,:,2]>.9999).all(axis=1);walls[material]=(p,attrs,ids,tri,keep)
    normalmat=next(i for i,m in enumerate(old['materials']) if m['name']=='exposed_aggregate_facade');localmat=next(i for i,m in enumerate(old['materials']) if m['name']=='first_window_environment103_fine_stucco')
    def wall_uv(material,side,points):
        p,attrs,ids,tri,keep=walls[material];qx=6.935 if side==0 else 8.065;qy=float(points[:,1].mean());candidates=np.flatnonzero(keep&(tri[:,:,0].min(axis=1)<=qx)&(tri[:,:,0].max(axis=1)>=qx)&(tri[:,:,1].min(axis=1)<=qy+2e-6)&(tri[:,:,1].max(axis=1)>=qy-2e-6));found=None
        for ti in candidates:
            a=np.column_stack((tri[ti,:,:2],np.ones(3)))
            if abs(np.linalg.det(a))<1e-12:continue
            bary=np.array([qx,qy,1.])@np.linalg.inv(a)
            if min(bary)>=-2e-5:found=int(ti);break
        if found is None:raise RuntimeError('No adjacent real wall triangle for '+repr((material,qx,qy)))
        a=np.column_stack((tri[found,:,:2],np.ones(3)));bary=np.column_stack((points[:,:2].astype(float),np.ones(len(points))))@np.linalg.inv(a);uv={k:(bary@arr[ids[found]]).astype('<f4') for k,arr in attrs.items() if k.startswith('TEXCOORD_')};return uv,found
    allcuts=sorted(set(y for band in c['window_bands'] for y in band['storey']+band['window']));newprimitives=[];changes=[];mapped={};source_triangles=0;retained_count=0
    for pi,p in enumerate(old['meshes'][mi]['primitives']):
        keys=list(p['attributes']);attrs={k:values(old,blob,ai) for k,ai in p['attributes'].items()};ids=values(old,blob,p['indices']).astype(int).reshape(-1,3);offset={};n=0
        for key in keys:offset[key]=(n,n+attrs[key].shape[1]);n+=attrs[key].shape[1]
        packed=np.concatenate([attrs[k][ids] for k in keys],axis=2).astype(float);retained=[]
        for ti,row in enumerate(packed):
            pos=row[:,:3];norm=attrs['NORMAL'][ids[ti]];side=int(abs(pos[:,0].mean()-8.08)<abs(pos[:,0].mean()-6.92));edge=c['vertical_edges'][side];eligible=abs(pos[:,0]-edge).max()<c['edge_envelope_halfwidth'] and np.ptp(pos[:,0])<.02 and pos[:,2].min()>=c['front_Z_min'] and pos[:,2].max()<=c['front_Z_max'] and (norm[:,2]>.5).all()
            if not eligible:retained.append(row.astype('<f4'));continue
            low,high=float(pos[:,1].min()),float(pos[:,1].max());cuts=[low,*[v for v in allcuts if low<v<high],high];piece_changes=0
            for lo,hi in zip(cuts,cuts[1:]):
                if hi-lo<1e-10:continue
                poly=clip(clip([v.copy() for v in row],lo,True),hi,False)
                if len(poly)<3:continue
                mid=(lo+hi)/2;band=next((b for b in c['window_bands'] if b['storey'][0]<=mid<=b['storey'][1]),None);outside=band is not None and not (band['window'][0]<=mid<=band['window'][1]);material=localmat if band and band['floor']==1 else normalmat
                for j in range(1,len(poly)-1):
                    piece=np.asarray([poly[0],poly[j],poly[j+1]],dtype='<f4');area=np.linalg.norm(np.cross(piece[1,:3].astype(float)-piece[0,:3],piece[2,:3].astype(float)-piece[0,:3]))
                    if area<1e-12:continue
                    if not outside:retained.append(piece);continue
                    xyz=piece[:,:3].copy();xyz[:,2]=np.float32(c['flat_wall_Z']);xyarea=np.cross(xyz[1].astype(float)-xyz[0],xyz[2].astype(float)-xyz[0])[2]
                    if xyarea<=1e-12:raise RuntimeError('Flattened return triangle would be degenerate or reversed')
                    uv,wallti=wall_uv(material,side,xyz);normal,tangent=frames(xyz,uv['TEXCOORD_0']);new={'POSITION':xyz,'NORMAL':normal,'TANGENT':tangent,**uv};mapped.setdefault(material,[]).append(new);changes.append({'source_primitive':pi,'source_triangle':ti,'floor':band['floor'],'side':side,'height_interval':[lo,hi],'old_positions':piece[:,:3].tolist(),'new_positions':xyz.tolist(),'material':material,'wall_uv_source_triangle':wallti});piece_changes+=1
            if piece_changes:source_triangles+=1
        if not retained:raise RuntimeError('Unexpected empty original return primitive')
        records=np.concatenate(retained,axis=0);q=copy.deepcopy(p);q['attributes']={}
        for key in keys:
            lo,hi=offset[key];q['attributes'][key],blob=helper['append'](doc,blob,records[:,lo:hi],old['accessors'][p['attributes'][key]]['type'])
        q['indices'],blob=helper['append'](doc,blob,np.arange(len(records),dtype='<u4'),'SCALAR','<u4',34963);newprimitives.append(q);retained_count+=len(records)//3
    for material,rows in mapped.items():
        q={'mode':4,'material':material,'attributes':{}}
        for key in rows[0]:
            array=np.concatenate([row[key] for row in rows],axis=0);kind='VEC'+str(array.shape[1]);q['attributes'][key],blob=helper['append'](doc,blob,array,kind)
        count=sum(len(row['POSITION']) for row in rows);q['indices'],blob=helper['append'](doc,blob,np.arange(count,dtype='<u4'),'SCALAR','<u4',34963);newprimitives.append(q)
    assert changes and len(mapped)==2;doc['meshes'][mi]['primitives']=newprimitives;doc['nodes'][0].setdefault('extras',{})['window_line_cleanup120']={'source_model_sha256':c['source_sha256'],'scope':'Only exposed primarywindowreturn frontbevel extensions outside actual windowheights; flatten and adjacentwallfinish, frames/sill unchanged.','claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__)};target.mkdir();path=target/'bloco_baixo_video_envelhecido_sem_linhas.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_model':c['source_model'],'source_sha256':c['source_sha256'],'changed_mesh':mi,'source_affected_triangles':source_triangles,'new_wall_fragments':len(changes),'retained_return_triangles':retained_count,'changed_details':changes,'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'old_BIN_prefix_preserved':True,'new_model_triangles':sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']),'appearance_approved':False,'engine_integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('WINDOW_LINES_CLEANUP_BUILT',path,'sourceaffected',source_triangles,'wallfragments',len(changes),'triangles',report['new_model_triangles'],flush=True)


if __name__=='__main__':main()
