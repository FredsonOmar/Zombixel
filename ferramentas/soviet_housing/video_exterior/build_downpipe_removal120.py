"""Subtract just the identified window-crossing gray pipe and five brackets."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/downpipe-removal120';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('DOWNPIPE_REMOVAL120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned downpipe output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha(c['source_delivery'])==c['source_delivery_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    h=runpy.run_path(str(T/'build_bulb81.py'));v=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];old,blob=h['read'](c['source_model']);doc=copy.deepcopy(old);total=0
    for row in c['removal_plan']:
        mi,pi=row['mesh'],row['primitive'];p=old['meshes'][mi]['primitives'][pi];assert old['meshes'][mi]['name']==row['mesh_name'];assert p['material']==row['material'];ids=v(old,blob,p['indices']).astype('<u4').reshape(-1,3);remove=np.asarray(row['remove_ids'],int);assert len(ids)==row['original_triangle_count'];assert len(remove)==len(np.unique(remove));keep=np.ones(len(ids),bool);keep[remove]=False;assert keep.any();q=copy.deepcopy(p);q['indices'],blob=h['append'](doc,blob,ids[keep].ravel(),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q;total+=len(remove)
    assert total==c['removed_triangles'];doc['nodes'][0]['extras']['downpipe_removal120']={'scope':c['scope'],'removed_historical_component_indices':[t['component_index'] for t in c['targets']],'source_sha256':c['source_sha256'],'claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__),'appearance_approval':False};triangles=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']);assert triangles==c['candidate_triangles'];target.mkdir();path=target/'bloco_baixo_video_envelhecido_sem_tubo_janela.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_sha256':c['source_sha256'],'triangles':triangles,'meshes':len(doc['meshes']),'removed_triangles':total,'removed_pipe_count':1,'removed_bracket_count':5,'other_pipes_retained':3,'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'appearance_approval':False,'engine_integration':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('DOWNPIPE_REMOVAL_BUILT',total,triangles,report['sha256'],flush=True)


if __name__=='__main__':main()
