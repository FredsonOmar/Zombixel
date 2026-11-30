"""Independent141position oracle: retain cap-removed background under grain fade.
Reads frozen recipes and exported arrays, not the current transition producer.
"""
from pathlib import Path
import argparse,json,hashlib,runpy,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment141';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('candidate');args=parser.parse_args();candidate=Path(args.candidate);c=json.loads((OUT/'transition-trial141.json').read_text());helpers=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values']
    doc,blob=helpers['read'](c['source_model']);p=doc['meshes'][0]['primitives'][0];old=value(doc,blob,p['attributes']['POSITION']).copy();del blob
    d,b=helpers['read'](candidate);p=d['meshes'][0]['primitives'][0];actual=value(d,b,p['attributes']['POSITION']).copy();del b
    rows=json.loads((candidate.parent/'transition-records141.json').read_text());source=json.loads(Path(c['source140_records']).read_text())['new140'];assert rows['old140']==source;surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));base,records=surface['recipe']();remaining=[row for i,row in enumerate(records) if i not in set(c['removed_coarse_contributors'])];groups=json.loads(Path(c['source129_manifest']).read_text())['compound_cluster_records'];offset=316800*3;xy,inverse=np.unique(old[offset:,:2].astype(float),axis=0,return_inverse=True)
    original=surface['evaluate'](xy,base,records,groups);oldsurface=np.minimum(surface['evaluate'](xy,base,remaining+source,groups),c['absolute_height_ceiling']);newfull=np.minimum(surface['evaluate'](xy,base,remaining+rows['new141'],groups),c['absolute_height_ceiling']);background=np.minimum(surface['evaluate'](xy,base,remaining,groups),c['absolute_height_ceiling'])
    x0,x1,y0,y1=c['old_position_envelope'];distance=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));oldfade=np.clip(distance/c['old_edge_fade_width'],0,1);dx=xy[:,0]-c['support_center'][0];dy=xy[:,1]-c['support_center'][1];theta=np.arctan2(dy,dx);r=c['support_radius']*(1+c['support_waves'][0]*np.sin(3*theta+.7)+c['support_waves'][1]*np.cos(5*theta+1.9));radial=np.clip((r-np.hypot(dx,dy))/c['irregular_fade_width'],0,1);x0,x1,y0,y1=c['position_envelope'];distance=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));boundary=np.clip(distance/c['fine_boundary_fade_width'],0,1);grainfade=radial*boundary
    delta=(background-original)*boundary+(newfull-background)*grainfade-(oldsurface-original)*oldfade;expected=old.copy();expected[offset:,2]+=delta[inverse];mismatch=np.any(expected!=actual,axis=1);maximum=float(np.abs(expected.astype(float)-actual).max());result={'candidate':str(candidate),'candidate_sha256':sha(candidate),'config_sha256':sha(OUT/'transition-trial141.json'),'observer_sha256':sha(__file__),'fine_XY_witnesses':len(xy),'compared_corners':len(actual),'mismatching_corners':int(mismatch.sum()),'max_absolute_position_error':maximum,'background_composition':'Removedcoarseparentfieldretainedwithfineboundaryfade;onlyadditionalclasteffecttakesirregularfade.','passed':not bool(mismatch.any()),'not_physical_reference_validation':True};print(json.dumps(result,indent=2),flush=True);return int(mismatch.any())


if __name__=='__main__':sys.exit(main())
