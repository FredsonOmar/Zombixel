"""102 equal physical sash/glass widths, closed and retained partial open pose."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/equal-window102'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('EQUAL102_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned equal102 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('previous_delivery','previous_open_delivery'):assert sha(c[key])==c[key+'_sha256']
    assert sha(c['source']['path'])==c['source']['sha256'];assert sha(c['previous_open_model']['path'])==c['previous_open_model']['sha256']
    for p,dig in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(name):return runpy.run_path(str(Path(__file__).with_name(name)))
    h=load('build_bulb81.py');rd=load('build_door86.py')['accessor'];tx=load('build_fit91.py')['transform'];encode=load('build_inward95.py')['encode'];profiles=load('build_slide101.py')['sash_profiles'];profile=load('build_frame94.py')['profile'];cube=load('build_panel96.py')['cube']
    old,original=h['read'](c['source']['path']);doc=copy.deepcopy(old);blob=original;n=c['nominal'];white=next(i for i,m in enumerate(old['materials']) if m['name']=='primary_window_white_frames');dark=next(i for i,m in enumerate(old['materials']) if m['name']=='recess_shadow')
    for name,geometry in profiles(n,profile):
        mi=next(i for i,m in enumerate(old['meshes']) if m['name']=='first_window101_'+name)
        blob=h['add_mesh'](doc,blob,'first_window101_'+name,geometry,white,reuse_mesh=mi)
    glass=[]
    for side in ('left','right'):
        slots=[(mi,pi,p) for mi,m in enumerate(old['meshes']) for pi,p in enumerate(m['primitives']) if old['materials'][p['material']]['name']=='first_window98_'+side+'_glazing'];assert len(slots)==1;mi,pi,p=slots[0];v=rd(old,original,p['attributes']['POSITION'])[rd(old,original,p['indices']).ravel()];lo,hi=n['glass_'+side];scale=(hi-lo)/float(v[:,0].max()-v[:,0].min());matrix=np.diag((scale,1.,1.));offset=np.array((lo-scale*float(v[:,0].min()),0.,0.));q,blob=tx(doc,blob,old,original,p,rd,h['append'],matrix,offset);doc['meshes'][mi]['primitives'][pi]=q;glass.append((side,mi,pi))
    seals=[]
    for x,X,z in ((6.982,7.485,4.161),(7.515,8.018,4.225)):
        y,Y,w=4.100,5.350,.006
        for lo,hi in (((x,y,z),(x+w,Y,z+.004)),((X-w,y,z),(X,Y,z+.004)),((x+w,y,z),(X-w,y+w,z+.004)),((x+w,Y-w,z),(X-w,Y,z+.004))):seals+=cube(lo,hi)
    smi=next(i for i,m in enumerate(old['meshes']) if m['name']=='first_window101_visible_seals');assert len(seals)==96;blob=h['add_mesh'](doc,blob,'first_window101_visible_seals',seals,dark,reuse_mesh=smi)
    # add_mesh's old descriptive extras are not authoritative for this replacement.
    doc['nodes']=copy.deepcopy(old['nodes']);doc['nodes'][0]['extras']['equal_window102']={'scope':c['scope'],'supersedes_unequal101_widths':True,'sash_width':.583,'glass_width':.503,'closed_centre_x':7.5,'sash_depth_separation':.064,'dimensions_artistic':True,'pose':'closed'}
    closed=encode(doc,blob);base=copy.deepcopy(doc);baseblob=blob
    moving=[(mi,pi) for mi,m in enumerate(base['meshes']) for pi,p in enumerate(m['primitives']) if m['name'].startswith('first_window101_left_') or base['materials'][p['material']]['name']=='first_window98_left_glazing'];assert len(moving)==5
    for mi,pi in moving:
        q,blob=tx(doc,blob,base,baseblob,base['meshes'][mi]['primitives'][pi],rd,h['append'],np.eye(3),np.array((.380,0.,0.)));doc['meshes'][mi]['primitives'][pi]=q
    p=base['meshes'][smi]['primitives'][0];ix=rd(base,baseblob,p['indices']).reshape(-1,3);assert len(ix)==96;attrs={}
    for key,index in p['attributes'].items():
        v=rd(base,baseblob,index)[ix.ravel()].copy()
        if key=='POSITION':v[:144,0]=(v[:144,0].astype(float)+.380).astype(np.float32)
        attrs[key],blob=h['append'](doc,blob,v,base['accessors'][index]['type'])
    ixnew,blob=h['append'](doc,blob,np.arange(ix.size,dtype='<u4'),'SCALAR','<u4',34963);q=copy.deepcopy(p);q['attributes']=attrs;q['indices']=ixnew;doc['meshes'][smi]['primitives'][0]=q
    doc['nodes'][0]['extras']['equal_window102'].update(pose='open_inspection',left_leaf_translation_x=.380,backing_retained=True,interior_authored=False)
    opened=encode(doc,blob);target.mkdir()
    for case,data in (('closed',closed),('open',opened)):
        folder=target/case;folder.mkdir();p=folder/'bloco_baixo_video_envelhecido.glb'
        with p.open('xb') as f:f.write(data)
        print('EQUAL102_MODEL',case,p,sha(p),flush=True)
    assert sha(c['source']['path'])==c['source']['sha256']


if __name__=='__main__':main()
