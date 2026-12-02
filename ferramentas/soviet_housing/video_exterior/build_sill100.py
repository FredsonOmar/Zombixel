"""100 firstwindow sill slope/edge only; preserve99 incl neighborframefaces."""
from pathlib import Path
import hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-sill100'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sill_component(triangles):
    candidate=((triangles[:,:,0]>6.8499)&(triangles[:,:,0]<8.1501)&(triangles[:,:,1]>4.0049)&(triangles[:,:,1]<4.0751)&(triangles[:,:,2]>4.1699)&(triangles[:,:,2]<4.4701)).all(axis=1)
    candidates=list(np.flatnonzero(candidate));assert len(candidates)==30
    selected={i for i in candidates if float(triangles[i,:,2].max())>4.46};vertices={tuple(p) for i in selected for p in triangles[i]}
    while True:
        neighbors={i for i in candidates if any(tuple(p) in vertices for p in triangles[i])}
        if neighbors==selected:break
        selected=neighbors;vertices={tuple(p) for i in selected for p in triangles[i]}
    assert len(selected)==28;mask=np.zeros(len(triangles),dtype=bool);mask[list(selected)]=True;return mask


def main():
    target=Path(os.environ.get('SILL100_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned100 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','secondary_reference','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,dig in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==dig
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='sill100buffers');rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='sill100reader')['accessor'];profile=runpy.run_path(str(Path(__file__).with_name('build_frame94.py')),run_name='sill100profile')['profile'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')),run_name='sill100encode')['encode'];nom=c['nominal'];geometry=profile(nom['profile_yz'],*nom['span_x'],vertical=False);assert len(geometry)==20;outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=h['read'](row['path']);s=c['selection'];pr=doc['meshes'][s['mesh_index']]['primitives'][s['primitive_index']];assert doc['materials'][pr['material']]['name']=='primary_window_white_frames';ps=rd(doc,blob,pr['attributes']['POSITION']);ix=rd(doc,blob,pr['indices']).reshape(-1,3);mask=sill_component(ps[ix]);assert np.flatnonzero(mask).tolist()==list(range(728,756))
        pr['indices'],blob=h['append'](doc,blob,ix[~mask].ravel(),'SCALAR','<u4',34963)
        blob=h['add_mesh'](doc,blob,'first_window_sill100',geometry,pr['material']);doc['nodes'][-1]['extras']={'scope':c['scope'],'construction':'Cosmetic exterior sloped/prismatic sill insideformerbounds; no hiddenfastener/drainagecertification.'};doc['nodes'][0]['extras']['first_window_sill100']={'scope':c['scope'],'removed_triangles':28,'new_triangles':20,'historical_component':'Old flatwindow_sill metadata retainedashistory; primaryfirstwindowonly replaced100.'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('SILL100_MODEL',case,p,sha(p),'removed',28,'added',20,'net',-8,flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
