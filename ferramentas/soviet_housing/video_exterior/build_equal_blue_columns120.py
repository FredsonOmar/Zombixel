"""Equal primary entrance blue columns, not door leaves; scoped local mesh edit."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];T=Path(__file__).parent;OUT=ROOT/'output/soviet-housing-video-exterior/review-65/equal-blue-columns120';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('EQUAL_BLUE_COLUMNS120_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned bluecolumns output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior';assert sha(c['source_model'])==c['source_sha256'];assert sha(c['source_manifest'])==c['source_manifest_sha256'];assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for group in ['protected_models','protected_documents']:
        for path,digest in c[group].items():assert sha(path)==digest
    h=runpy.run_path(str(T/'build_bulb81.py'));v=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];old,blob=h['read'](c['source_model']);doc=copy.deepcopy(old);targets={};changed=0
    for g in c['groups']:
        if g['side']=='right':targets.setdefault((g['mesh'],g['primitive']),[]).append(g)
    for (mi,pi),groups in targets.items():
        p=old['meshes'][mi]['primitives'][pi];ix=v(old,blob,p['indices']).astype(int).reshape(-1,3);attrs={k:v(old,blob,a)[ix].copy() for k,a in p['attributes'].items()};used=set()
        for g in groups:
            ids=np.asarray(g['triangles'],int);assert not used.intersection(ids);used.update(ids.tolist());xyz=attrs['POSITION'][ids].copy();mapped=np.zeros(xyz.shape[:2],bool)
            for source,new in c['right_X_mapping'][g['kind']].items():
                mask=xyz[:,:,0]==np.float32(float(source));attrs['POSITION'][ids,:,0]=np.where(mask,np.float32(new),attrs['POSITION'][ids,:,0]);mapped|=mask
            assert mapped.all();changed+=len(ids)
        q=copy.deepcopy(p);q['attributes']={}
        for key,array in attrs.items():q['attributes'][key],blob=h['append'](doc,blob,array.reshape(-1,array.shape[-1]),old['accessors'][p['attributes'][key]]['type'])
        q['indices'],blob=h['append'](doc,blob,np.arange(len(ix)*3,dtype='<u4'),'SCALAR','<u4',34963);doc['meshes'][mi]['primitives'][pi]=q
    assert changed==c['expected_changed_triangles'];doc['nodes'][0]['extras']['equal_blue_columns120']={'scope':c['scope'],'source_sha256':c['source_sha256'],'widths_before':[.62,.48],'widths_after':[.62,.62],'door_center_x':7.5,'right_bounds_after':[8.46,9.08],'claim_sha256':sha(OUT/'claim.json'),'builder_sha256':sha(__file__),'historical_components_record':'Original components retained as provenance; corrected geometry specified by current override.','appearance_approval':False};total=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives']);assert total==c['expected_triangles'];target.mkdir();path=target/'bloco_baixo_video_envelhecido_colunas_iguais.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'source_sha256':c['source_sha256'],'triangles':total,'meshes':len(doc['meshes']),'changed_triangles':changed,'left_column_exact':True,'right_columns_mirror_left_geometry':True,'right_wear_UVs_retained':True,'builder_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'appearance_approval':False,'engine_integration':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('EQUAL_BLUE_COLUMNS_BUILT',changed,total,report['sha256'],flush=True)


if __name__=='__main__':main()
