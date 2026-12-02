"""99 adds8stepped firstwindow beads, everyold98triangle/material unchanged."""
from pathlib import Path
import hashlib,json,os,runpy
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/window-frame99'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def profiles(c,extrude):
    n=c['nominal'];bottom,top=n['sash_y'];back,step,front=n['profile_back_z'],n['profile_step_z'],n['profile_front_z'];parts=[]
    def poly(start,width,flip=False):
        p=[(0,back),(.45*width,back),(.45*width,step),(width,step),(width,front),(0,front)]
        return [(start+(width-u if flip else u),z) for u,z in p]
    for side,key in (('left','left_sash_x'),('right','right_sash_x')):
        x,X=n[key];w=n['vertical_width'];h=n['horizontal_width']
        parts.extend([(side+'_left',extrude(poly(x,w),bottom,top)),(side+'_right',extrude(poly(X-w,w,True),bottom,top)),(side+'_bottom',extrude(poly(bottom,h),x+w,X-w,vertical=False)),(side+'_top',extrude(poly(top-h,h,True),x+w,X-w,vertical=False))])
    return parts


def main():
    target=Path(os.environ.get('FRAME99_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned99 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('reference','secondary_reference','previous_delivery','top_approval','door_closure','cabinet_closure','canonical_receipt'):assert sha(c[key])==c[key+'_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,digest in json.loads(Path(c['previous_delivery']).read_text())['sources'].items():assert sha(p)==digest
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='frame99buffers');profile=runpy.run_path(str(Path(__file__).with_name('build_frame94.py')),run_name='frame99profile')['profile'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')),run_name='frame99encode')['encode'];parts=profiles(c,profile);assert len(parts)==8 and all(len(t)==20 for name,t in parts);outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=h['read'](row['path']);material=next(i for i,m in enumerate(doc['materials']) if m['name']=='primary_window_white_frames')
        for name,triangles in parts:
            blob=h['add_mesh'](doc,blob,'first_window99_'+name,triangles,material);doc['nodes'][-1]['extras']={'scope':'Firstwindow visibleparallelbeadcontour99 only, artisticstepcrosssection. No newhardware/hiddenassembly.'}
        doc['nodes'][0]['extras']['first_window_frame99']={'scope':c['scope'],'parts':8,'added_triangles':160,'crosssection':'6vertexsteppedprofile with backspineagainstexistingframe, insetfrontbehindoldframefront. No aperture or glass change.'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('FRAME99_MODEL',case,p,sha(p),'addedprofiles',8,'addedtriangles',160,flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
