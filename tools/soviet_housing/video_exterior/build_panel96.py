"""Local96 cabinet front layout; closed/inward95 door assemblies untouched.
Analytical materials and cosmetic boxes, not a reconstruction of device internals.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/intercom-panel96'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def boxes():
    # Independent QA does not read this construction table.
    p=[]
    def box(name,lo,hi,role):p.append((name,lo,hi,role))
    box('body',(5.36,1.50,4.495),(6.00,2.58,4.730),'brown')
    box('left_rim',(5.36,1.50,4.730),(5.384,2.58,4.770),'brown')
    box('right_rim',(5.976,1.50,4.730),(6.00,2.58,4.770),'brown')
    box('top_rim',(5.384,2.556,4.730),(5.976,2.58,4.770),'brown')
    box('bottom_rim',(5.384,1.50,4.730),(5.976,1.524,4.770),'brown')
    box('front',(5.384,1.524,4.730),(5.976,2.556,4.742),'brown')
    box('lower_plate',(5.384,1.86,4.742),(5.976,2.20,4.754),'plate')
    box('bottom_divider',(5.384,1.836,4.742),(5.976,1.86,4.762),'brown')
    box('middle_divider',(5.384,2.20,4.742),(5.976,2.222,4.762),'brown')
    box('top_left_meter',(5.396,2.39,4.742),(5.58,2.548,4.760),'plate')
    box('meter_display',(5.438,2.434,4.760),(5.54,2.51,4.768),'dark')
    box('top_right_strip',(5.594,2.486,4.742),(5.976,2.548,4.757),'plate')
    box('middle_right_plate',(5.594,2.245,4.742),(5.976,2.382,4.756),'plate')
    box('middle_right_label',(5.619,2.282,4.756),(5.776,2.348,4.761),'paper')
    box('dark_middle_module',(5.433,2.28,4.742),(5.541,2.351,4.769),'dark')
    box('dark_middle_lower_lip',(5.42,2.264,4.742),(5.552,2.284,4.785),'dark')
    box('lower_paper',(5.407,1.908,4.754),(5.592,2.166,4.760),'paper')
    box('paper_header',(5.431,2.135,4.760),(5.565,2.139,4.761),'ink')
    for j in range(8):
        y=1.93+j*.023
        box('paper_line%02d'%j,(5.431,y,4.760),(5.565-(j%3)*.018,y+.002,4.761),'ink')
    box('keypad_face',(5.619,1.937,4.754),(5.772,2.105,4.766),'dark')
    box('keypad_display',(5.637,2.075,4.766),(5.751,2.092,4.769),'screen')
    for row in range(4):
        for col in range(3):
            x,y=5.64+col*.044,1.955+row*.027
            box('key%d%d'%(row,col),(x,y,4.766),(x+.015,y+.013,4.771),'plate')
    box('lower_small_indicator',(5.685,2.143,4.754),(5.697,2.155,4.762),'dark')
    return p


def cube(lo,hi):
    x,y,z=lo;X,Y,Z=hi
    v=np.array(((x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)),dtype=float)
    faces=((0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(0,1,5,4),(3,7,6,2))
    return [v[[f[0],f[i],f[i+1]]] for f in faces for i in (1,2)]


def main():
    target=Path(os.environ.get('PANEL96_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned96 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','previous_delivery','top_approval','door_closure','canonical_receipt'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,dig in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==dig
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='panel96buffers')
    rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='panel96reader')['accessor']
    encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')),run_name='panel96encoder')['encode']
    output=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;removed=0;vacant=[]
        for mi,m in enumerate(old['meshes']):
            for pi,p in enumerate(m['primitives']):
                ps=rd(old,original,p['attributes']['POSITION']);ix=rd(old,original,p['indices']).reshape(-1,3);t=ps[ix]
                mask=((t[:,:,0]>=5.49)&(t[:,:,0]<=5.93)&(t[:,:,1]>=1.34)&(t[:,:,1]<=2.55)&(t[:,:,2]>=4.49)&(t[:,:,2]<=4.81)).all(axis=1)
                if not mask.any():continue
                removed+=int(mask.sum())
                if mask.all():vacant.append((mi,pi))
                else:doc['meshes'][mi]['primitives'][pi]['indices'],blob=h['append'](doc,blob,ix[~mask].ravel(),'SCALAR','<u4',34963)
        assert removed==392 and vacant==[(50,0)]
        ids={}
        for name,color,rough,metal in (('brown',(.245,.105,.032),.91,0),('plate',(.43,.46,.43),.81,.12),('paper',(.73,.73,.65),.98,0),('ink',(.29,.30,.27),1,0),('screen',(.018,.047,.028),.76,0)):
            ids[name]=len(doc['materials']);doc['materials'].append({'name':'panel96_'+name,'pbrMetallicRoughness':{'baseColorFactor':list(color)+[1],'roughnessFactor':rough,'metallicFactor':metal},'extras':{'scope':'Locallyauthored analytical cabinetfinish from visiblephoto; approximate colour, not a material scan or realdeviceidentity.'}})
        ids['dark']=next(i for i,m in enumerate(doc['materials']) if m['name']=='recess_shadow')
        for i,(name,lo,hi,role) in enumerate(boxes()):
            name='primary_panel96_'+name;reuse=50 if i==0 else None;blob=h['add_mesh'](doc,blob,name,cube(lo,hi),ids[role],reuse_mesh=reuse)
            node=next(n for n in doc['nodes'] if n.get('mesh')==(50 if reuse is not None else len(doc['meshes'])-1));node['extras']={'scope':'Visible cosmetic cabinet96; no internals or operability inferred.'}
        doc['nodes'][0]['extras']['panel96']={'scope':c['scope'],'removed_triangles':removed,'parts':len(boxes()),'new_triangles':len(boxes())*12,'supersedes':'14primary_notice/primary_intercom componentdescriptions retainedashistory; notice58texture stayspackedbutnolongerusedbythiscabinet.'}
        output.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in output:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('PANEL96_MODEL',case,p,sha(p),'parts',len(boxes()),'new_triangles',len(boxes())*12,flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
