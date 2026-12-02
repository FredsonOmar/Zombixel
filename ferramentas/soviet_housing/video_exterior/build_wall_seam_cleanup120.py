"""Remove decorative joint strips and non-aperture wall bevel seam artifacts."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/wall-seam-cleanup120';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('WALL_SEAM120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned wallseam output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha(c['source_delivery'])==c['source_delivery_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256'];h=runpy.run_path(str(T/'build_bulb81.py'));v=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];old,blob=h['read'](c['source_model']);doc=copy.deepcopy(old);changed=0
    for row in c['repair_plan']:
        mi,pi=row['mesh'],row['primitive'];p=old['meshes'][mi]['primitives'][pi];assert p['material']==row['material'];ix=v(old,blob,p['indices']).astype(int).reshape(-1,3);attrs={k:v(old,blob,a)[ix].copy() for k,a in p['attributes'].items()}
        for rawsign,ids in row['flatten_triangle_ids_by_sign'].items():
            s=int(rawsign);idx=np.asarray(ids,int);xyz=attrs['POSITION'][idx].copy();assert (abs(xyz[:,:,2]*s-4.5)<.00321).all();xyz[:,:,2]=s*4.5;attrs['POSITION'][idx]=xyz;attrs['NORMAL'][idx]=np.array([0,0,s]);attrs['TANGENT'][idx]=np.array([1,0,0,s]);x=xyz[:,:,0].astype(float);y=xyz[:,:,1].astype(float);attrs['TEXCOORD_0'][idx]=np.stack((x/2,y/2),axis=2);attrs['TEXCOORD_1'][idx]=np.stack(((x+27)/72,(16.1-y)/16.1),axis=2)
            if 'TEXCOORD_2' in attrs:attrs['TEXCOORD_2'][idx]=np.stack(((x-6)/3,(5.95-y)/2.7),axis=2)
            changed+=len(idx)
        q=copy.deepcopy(p);q['attributes']={}
        for key,data in attrs.items():q['attributes'][key],blob=h['append'](doc,blob,data.reshape(-1,data.shape[-1]),old['accessors'][p['attributes'][key]]['type'])
        q['indices'],blob=h['append'](doc,blob,np.arange(len(ix)*3,dtype='<u4'),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q
    drops=set(c['removed_meshes']);removed=sum(old['accessors'][p['indices']]['count']//3 for mi in drops for p in old['meshes'][mi]['primitives']);mapping={i:i-sum(j<i for j in drops) for i in range(len(old['meshes'])) if i not in drops};doc['meshes']=[m for i,m in enumerate(doc['meshes']) if i not in drops];detached=[]
    for ni,node in enumerate(doc['nodes']):
        if 'mesh' not in node:continue
        if node['mesh'] in drops:node.pop('mesh');detached.append(ni)
        else:node['mesh']=mapping[node['mesh']]
    assert removed==c['removed_triangles'] and changed==c['flattened_triangles'];assert len(detached)==len(drops);doc['nodes'][0]['extras']['wall_seam_cleanup120']={'scope':c['scope'],'source_sha256':c['source_sha256'],'removed_joint_meshes':c['removed_mesh_names'],'nonaperture_bevel_triangles_flattened':changed,'claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__),'appearance_approval':False};total=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']);assert total==c['candidate_triangles'];target.mkdir();path=target/'bloco_baixo_video_envelhecido_sem_linhas_fachada.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_sha256':c['source_sha256'],'triangles':total,'meshes':len(doc['meshes']),'removed_joint_triangles':removed,'flattened_wall_triangles':changed,'old_to_new_mesh_indices':mapping,'detached_nodes':detached,'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'engine_integration':False,'appearance_approval':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('WALL_SEAM_CLEANUP_BUILT',removed,changed,total,report['sha256'],flush=True)


if __name__=='__main__':main()
