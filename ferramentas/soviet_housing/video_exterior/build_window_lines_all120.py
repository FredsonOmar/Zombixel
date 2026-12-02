"""Extend accepted jamb-extension repair, preserving all other source assemblies."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-lines-all120'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('WINDOW_LINES_ALL120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or not target.is_relative_to(OUT.resolve()) or target==OUT.resolve():raise RuntimeError('Fresh owned allwindow output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha(c['source_approval'])==c['source_approval_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,digest in c['preserved_documents'].items():assert sha(p)==digest
    helper=runpy.run_path(str(T/'build_bulb81.py'));v=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];clip=runpy.run_path(str(T/'build_window_lines120.py'))['clip'];old,blob=helper['read'](c['source_model']);doc=copy.deepcopy(old);mi=c['target_mesh'];p=old['meshes'][mi]['primitives'][0];assert p['material']==c['material'];attrs={k:v(old,blob,ai) for k,ai in p['attributes'].items()};ix=v(old,blob,p['indices']).astype(int).reshape(-1,3);tri=attrs['POSITION'][ix];norm=attrs['NORMAL'][ix];keys=list(attrs);offset={};n=0
    for k in keys:offset[k]=(n,n+attrs[k].shape[1]);n+=attrs[k].shape[1]
    records=np.concatenate([attrs[k][ix] for k in keys],axis=2).astype(float);selected={};apertures={o['id']:o for o in c['openings']}
    for o in c['openings']:
        s=o['side'];a,b=np.asarray(o['storey'],np.float32)
        for side,edge in enumerate(o['edges']):
            mask=(abs(tri[:,:,0]-edge).max(axis=1)<.0032)&(np.ptp(tri[:,:,0],axis=1)<.0032)&((tri[:,:,2]*s>=4.4968).all(axis=1))&((tri[:,:,2]*s<=4.5001).all(axis=1))&((norm[:,:,2]*s>.5).all(axis=1))&(tri[:,:,1].min(axis=1)>=a-2e-6)&(tri[:,:,1].max(axis=1)<=b+2e-6)
            ids=np.flatnonzero(mask);assert len(ids)>0,(o['id'],side)
            for ti in ids:
                assert int(ti) not in selected;selected[int(ti)]=(o,side)
    assert len(selected)==c['source_target_triangles'];frontfaces={s:np.flatnonzero((abs(tri[:,:,2]*s-4.5)<1e-6).all(axis=1)&(norm[:,:,2]*s>.9999).all(axis=1)) for s in (-1,1)}
    def walluv(o,side,points,upper):
        s=o['side'];edge=o['edges'][side];qx=edge+(.02 if side==0 else -.02);start,end=o['storey'];bottom,top=o['opening'];qy=np.clip(float(points[:,1].mean()),top+.01,end-.01) if upper else np.clip(float(points[:,1].mean()),start+.01,bottom-.01);pool=frontfaces[s];tt=tri[pool];mask=(tt[:,:,0].min(axis=1)<=qx)&(tt[:,:,0].max(axis=1)>=qx)&(tt[:,:,1].min(axis=1)<=qy)&(tt[:,:,1].max(axis=1)>=qy);found=None
        for ti in pool[mask]:
            a=np.column_stack((tri[ti,:,:2].astype(float),np.ones(3)))
            if abs(np.linalg.det(a))<1e-12:continue
            inv=np.linalg.inv(a);bary=np.array([qx,qy,1.])@inv
            if min(bary)>=-2e-5:found=int(ti);break
        if found is None:raise RuntimeError('No verified adjacent flatwallface '+repr((o['id'],qx,qy,s)))
        bary=np.column_stack((points[:,:2].astype(float),np.ones(3)))@inv
        return {k:(bary@array[ix[found]]).astype('<f4') for k,array in attrs.items() if k.startswith('TEXCOORD_')},found
    keep=[];changes=[];fragments=[]
    for ti,row in enumerate(records):
        if ti not in selected:keep.append(row.astype('<f4'));continue
        o,side=selected[ti];low,high=np.asarray(o['opening'],np.float32).astype(float);a,b=float(row[:,1].min()),float(row[:,1].max());cuts=[a,*[cut for cut in [low,high] if a<cut<b],b]
        for lo,hi in zip(cuts,cuts[1:]):
            if hi-lo<1e-10:continue
            poly=clip(clip([q.copy() for q in row],lo,True),hi,False)
            if len(poly)<3:continue
            outside=(lo+hi)/2<low or (lo+hi)/2>high
            for j in range(1,len(poly)-1):
                piece=np.asarray([poly[0],poly[j],poly[j+1]],dtype='<f4');xyz=piece[:,:3];area=np.linalg.norm(np.cross(xyz[1].astype(float)-xyz[0],xyz[2].astype(float)-xyz[0]))
                if area<1e-12:continue
                if not outside:keep.append(piece);continue
                corrected=xyz.copy();corrected[:,2]=np.float32(o['side']*4.5);oriented=np.cross(corrected[1].astype(float)-corrected[0],corrected[2].astype(float)-corrected[0])[2]*o['side']
                if oriented<=1e-12:raise RuntimeError('Degenerate or reversed corrected bevel')
                uvs,wallti=walluv(o,side,corrected,(lo+hi)/2>high);normal,tangent=frames(corrected,uvs['TEXCOORD_0']);new={'POSITION':corrected,'NORMAL':normal,'TANGENT':tangent,**uvs};piece=np.concatenate([new[k] for k in keys],axis=1).astype('<f4');keep.append(piece);fragments.append((o['id'],side,ti));changes.append({'source_triangle':ti,'aperture':o['id'],'side':side,'positions_before':xyz.tolist(),'positions_after':corrected.tolist(),'adjacent_wall_triangle':wallti})
    assert len({x[0] for x in fragments})==c['target_aperture_count'];packed=np.concatenate(keep,axis=0);newp=copy.deepcopy(p);newp['attributes']={}
    for k in keys:
        start,end=offset[k];newp['attributes'][k],blob=helper['append'](doc,blob,packed[:,start:end],old['accessors'][p['attributes'][k]]['type'])
    newp['indices'],blob=helper['append'](doc,blob,np.arange(len(packed),dtype='<u4'),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][0]=newp;doc['nodes'][0]['extras']['window_lines_all120']={'scope':c['scope'],'source_sha256':c['source_sha256'],'claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__),'human_appearance_approval':False};target.mkdir();path=target/'bloco_baixo_video_envelhecido_janelas_corrigidas.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_model':c['source_model'],'source_sha256':c['source_sha256'],'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'target_apertures':len(apertures),'changed_source_triangles':len({x[2] for x in fragments}),'changed_wall_fragments':len(changes),'changed_mesh':mi,'changed_primitive':0,'triangles':sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']),'per_aperture':{oid:{'fragments':sum(x[0]==oid for x in fragments),'sides':sorted(set(x[1] for x in fragments if x[0]==oid))} for oid in apertures},'changed_details':changes,'engine_integration':False,'human_appearance_approval':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('ALLWINDOW_LINES_BUILT',report['target_apertures'],report['changed_source_triangles'],report['changed_wall_fragments'],report['triangles'],report['sha256'],flush=True)


if __name__=='__main__':main()
