"""Fit only three primary steps between equal blue columns; no column edits."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/stair-column-fit120';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('STAIR_COLUMN_FIT120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned staircolumn output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha(c['source_delivery'])==c['source_delivery_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for group in ['protected_models','protected_documents']:
        for path,digest in c[group].items():assert sha(path)==digest
    h=runpy.run_path(str(T/'build_bulb81.py'));v=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];old,blob=h['read'](c['source_model']);doc=copy.deepcopy(old);groups={};count=0
    for g in c['steps']:groups.setdefault((g['mesh'],g['primitive']),[]).extend(g['triangles'])
    for (mi,pi),ids in groups.items():
        assert len(ids)==len(set(ids));p=old['meshes'][mi]['primitives'][pi];ix=v(old,blob,p['indices']).astype(int).reshape(-1,3);attrs={k:v(old,blob,a)[ix].copy() for k,a in p['attributes'].items()};xyz=attrs['POSITION'][ids].copy();mapped=np.zeros(xyz.shape[:2],bool)
        for source,targetX in c['X_map'].items():
            mask=xyz[:,:,0]==np.float32(float(source));attrs['POSITION'][ids,:,0]=np.where(mask,np.float32(targetX),attrs['POSITION'][ids,:,0]);mapped|=mask
        assert mapped.all();count+=len(ids);q=copy.deepcopy(p);q['attributes']={}
        for key,array in attrs.items():q['attributes'][key],blob=h['append'](doc,blob,array.reshape(-1,array.shape[-1]),old['accessors'][p['attributes'][key]]['type'])
        q['indices'],blob=h['append'](doc,blob,np.arange(len(ix)*3,dtype='<u4'),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q
    assert count==c['changed_step_triangles'];doc['nodes'][0]['extras']['stair_column_fit120']={'scope':c['scope'],'source_sha256':c['source_sha256'],'three_tread_X_bounds':[6.54,8.46],'three_tread_width':1.92,'column_geometries_unchanged':True,'claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__),'appearance_approval':False};total=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']);assert total==c['candidate_triangles'];target.mkdir();path=target/'bloco_baixo_video_envelhecido_escada_ajustada.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_sha256':c['source_sha256'],'triangles':total,'meshes':len(doc['meshes']),'changed_triangles':count,'tread_width_before':2.2,'tread_width_after':1.92,'column_shapes_exact':True,'old_images_materials_and_UVs_exact':True,'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'appearance_approval':False,'engine_integration':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('STAIR_COLUMN_FIT_BUILT',count,total,report['sha256'],flush=True)


if __name__=='__main__':main()
