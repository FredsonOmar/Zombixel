"""Subtract cosmetic salmon basepaint layers; reveal unchanged existing wall."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/plinth-removal120/full-base';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('PLINTH_REMOVAL120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned plinthremoval output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha(c['source_receipt'])==c['source_receipt_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,digest in c['protected_documents'].items():assert sha(p)==digest
    h=runpy.run_path(str(T/'build_bulb81.py'));values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];old,blob=h['read'](c['source_model']);doc=copy.deepcopy(old);removed=0
    for row in c['removal_plan']:
        mi,pi=row['mesh'],row['primitive'];p=old['meshes'][mi]['primitives'][pi];assert old['meshes'][mi]['name']==row['mesh_name'];assert p['material']==row['material'];ids=values(old,blob,p['indices']).astype('<u4').reshape(-1,3);remove=np.asarray(row['removed_triangle_ids'],int);assert len(ids)==row['original_count'];assert len(np.unique(remove))==len(remove)==row['removed_count'];assert min(remove)>=0 and max(remove)<len(ids);mask=np.ones(len(ids),bool);mask[remove]=False;removed+=len(remove)
        if mi==c['removed_mesh_index']:assert not mask.any();continue
        assert mask.any();q=copy.deepcopy(p);q['indices'],blob=h['append'](doc,blob,ids[mask].ravel(),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q
    # Keep the structural foundation intact, but continue the existing plaster
    # finish to ground instead of leaving its old brown painted band visible.
    original_foundation=old['meshes'][0]['primitives'][0];foundation=doc['meshes'][0]['primitives'][0];positions=values(old,blob,original_foundation['attributes']['POSITION']);normals=values(old,blob,original_foundation['attributes']['NORMAL']);uv0=values(old,blob,original_foundation['attributes']['TEXCOORD_0'])*np.float32(.5);foundation['material']=0;foundation['attributes']['TEXCOORD_0'],blob=h['append'](doc,blob,uv0,'VEC2');side=np.abs(normals[:,0])>.45;u=np.where(side,np.where(positions[:,0]<0,54.,63.)+positions[:,2]+4.5,positions[:,0]+27.)/72.;uv1=np.column_stack((u,(16.1-positions[:,1].astype(float))/16.1)).astype('<f4');foundation['attributes']['TEXCOORD_1'],blob=h['append'](doc,blob,uv1,'VEC2')
    drop=c['removed_mesh_index'];doc['meshes'].pop(drop);detached=[]
    for ni,node in enumerate(doc['nodes']):
        if 'mesh' not in node:continue
        if node['mesh']==drop:node.pop('mesh');detached.append(ni)
        elif node['mesh']>drop:node['mesh']-=1
    assert len(detached)==1;assert removed==c['expected_removed_triangles'];assert len(doc['meshes'])==c['expected_active_mesh_count'];doc['nodes'][0]['extras']['plinth_removal120']={'source_sha256':c['source_sha256'],'scope':c['scope'],'removed_triangle_count':removed,'removed_mesh_name':old['meshes'][drop]['name'],'detached_empty_node':detached[0],'claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__),'appearance_approval':False};total=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']);assert total==c['expected_candidate_triangles'];target.mkdir();path=target/'bloco_baixo_video_envelhecido_sem_faixa.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_model':c['source_model'],'source_sha256':c['source_sha256'],'removed_triangles':removed,'triangles':total,'meshes':len(doc['meshes']),'nodes':len(doc['nodes']),'detached_nodes':detached,'removed_mesh_index':drop,'old_mesh_index_to_new':{str(i):None if i==drop else i if i<drop else i-1 for i in range(len(old['meshes']))},'old_binary_prefix_retained':True,'all_materials_images_preserved':True,'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'engine_integration':False,'appearance_approval':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('PLINTH_REMOVAL_BUILT',removed,total,len(doc['meshes']),report['sha256'],flush=True)


if __name__=='__main__':main()
