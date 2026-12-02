"""106 actual first sill projection beyond facade, existing rear fit retained."""
from pathlib import Path
import copy,hashlib,json,os,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment106'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT106_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment106 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('source_delivery','accepted_window','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');profile=load('build_frame94.py')['profile'];encode=load('build_inward95.py')['encode'];n=c['nominal'];geometry=profile(n['profile_yz'],*n['span_x'],vertical=False);assert len(geometry)==20;outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;mi=n['mesh_index'];mesh=old['meshes'][mi];assert mesh['name']==n['mesh_name'] and len(mesh['primitives'])==1;p=mesh['primitives'][0];assert old['materials'][p['material']]['name']=='primary_window_white_frames';assert old['accessors'][p['indices']]['count']==60
        blob=h['add_mesh'](doc,blob,mesh['name'],geometry,p['material'],reuse_mesh=mi)
        doc['nodes']=copy.deepcopy(old['nodes']);doc['nodes'][0]['extras']['environment106']={'scope':c['scope'],'changed_mesh':mi,'replaced_triangles':20,'new_triangles':20,'rear_contact_retained':True,'projection_from_facade_artistic':.16,'supersedes_scope100_sill_inside_previous_bounds':True,'historical_scope_metadata_retained':True,'visual_approval':'pending'}
        outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT106_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
