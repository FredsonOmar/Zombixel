"""101 correctsfirstwindow as2overlappingslidingplanes, staticclosedonly."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sash_profiles(n,profile):
    parts=[];bottom,top=n['sash_y'];w=n['vertical_width'];h=n['horizontal_width']
    for side in ('left','right'):
        x,X=n[side+'_x'];dz=0 if side=='left' else n['right_z_offset'];back,step,front=[z+dz for z in n['rear_z']]
        def poly(start,width,flip=False):
            points=[(0,back),(.55*width,back),(.55*width,step),(width,step),(width,front),(0,front)]
            return [(start+(width-u if flip else u),z) for u,z in points]
        parts.extend([(side+'_left',profile(poly(x,w),bottom,top)),(side+'_right',profile(poly(X-w,w,True),bottom,top)),(side+'_bottom',profile(poly(bottom,h),x+w,X-w,vertical=False)),(side+'_top',profile(poly(top-h,h,True),x+w,X-w,vertical=False))])
    return parts


def seals(cube):
    result=[]
    for x,X,z in ((6.982,7.352,4.161),(7.382,8.020,4.225)):
        y,Y,w=4.100,5.350,.006
        for lo,hi in (((x,y,z),(x+w,Y,z+.004)),((X-w,y,z),(X,Y,z+.004)),((x+w,y,z),(X-w,y+w,z+.004)),((x+w,Y-w,z),(X-w,Y,z+.004))):result+=cube(lo,hi)
    return result


def main():
    target=Path(os.environ.get('SLIDE101_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned101 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','reference_provenance','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,dig in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==dig
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='slide101buffer');rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')),run_name='slide101reader')['accessor'];tx=runpy.run_path(str(Path(__file__).with_name('build_fit91.py')),run_name='slide101tx')['transform'];profile=runpy.run_path(str(Path(__file__).with_name('build_frame94.py')),run_name='slide101profiles')['profile'];cube=runpy.run_path(str(Path(__file__).with_name('build_panel96.py')),run_name='slide101cube')['cube'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')),run_name='slide101encode')['encode'];n=c['nominal'];parts=sash_profiles(n,profile);gaskets=seals(cube);assert len(parts)==8 and len(gaskets)==96;outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;p=old['meshes'][37]['primitives'][0];assert old['materials'][p['material']]['name']=='primary_window_white_frames';ix=rd(old,original,p['indices']).reshape(-1,3);ps=rd(old,original,p['attributes']['POSITION']);t=ps[ix];selected=((t[:,:,0]>7.3374)&(t[:,:,0]<7.3826)&(t[:,:,1]>4.0849)&(t[:,:,1]<5.3651)&(t[:,:,2]>4.1549)&(t[:,:,2]<4.2451)).all(axis=1);assert np.flatnonzero(selected).tolist()==list(range(700,728));doc['meshes'][37]['primitives'][0]['indices'],blob=h['append'](doc,blob,ix[~selected].ravel(),'SCALAR','<u4',34963)
        white=p['material'];dark=next(i for i,m in enumerate(old['materials']) if m['name']=='recess_shadow')
        for index,(name,geometry) in enumerate(parts):
            mi=n['reused_mesh_slots'][index];assert old['meshes'][mi]['name']=='first_window99_'+name
            blob=h['add_mesh'](doc,blob,'first_window101_'+name,geometry,white,reuse_mesh=mi);node=next(v for v in doc['nodes'] if v.get('mesh')==mi);node['extras']={'scope':'Oneclosedslidingsash101profile, parallelplanes andcentralstileoverlap; artisticcrosssection, nofunctionalhardware.'}
        material=next(i for i,m in enumerate(old['materials']) if m['name']=='first_window98_right_glazing');slots=[(mi,pi,p) for mi,m in enumerate(old['meshes']) for pi,p in enumerate(m['primitives']) if p['material']==material];assert len(slots)==1;mi,pi,p=slots[0];positions=rd(old,original,p['attributes']['POSITION'])[rd(old,original,p['indices']).ravel()];left,right=positions[:,0].min(),positions[:,0].max();scale=(8.02-7.384)/float(right-left);matrix=np.diag((scale,1.,1.));offset=np.array((7.384-scale*float(left),0,.064));q,blob=tx(doc,blob,old,original,p,rd,h['append'],matrix,offset);doc['meshes'][mi]['primitives'][pi]=q
        blob=h['add_mesh'](doc,blob,'first_window101_visible_seals',gaskets,dark);doc['nodes'][-1]['extras']={'scope':'8thinvisibleblackglassedgegaskets, no rails/hiddenmechanism.'}
        doc['nodes'][0]['extras']['sliding_window101']={'scope':c['scope'],'fixedcentralmullion_removed_triangles':28,'coplanar99_profiles_replaced':8,'sash_profiles':8,'sash_triangles':160,'visible_seal_triangles':96,'sash_z_separation':.064,'central_x_overlap':.050,'configuration':'Staticclosedappearance, rightforward/leftrear artisticinterpretation ofclearreference; nofunctionaltravelanimation.'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('SLIDE101_MODEL',case,p,sha(p),'centralmullion_removed',28,'sashprofiles',8,'sealtriangles',96,flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
