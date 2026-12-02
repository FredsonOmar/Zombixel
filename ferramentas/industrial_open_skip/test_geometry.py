"""Open cavity, closed bottom and surrounding rim on the actual export."""
import sys
import numpy as np
import geometry_common as c

def inspect(nodes):
    by_name=dict(nodes);errors=[];samples=[];rim_samples=[]
    shell=by_name.get('one_piece_tapered_open_shell');rim=by_name.get('continuous_mitred_top_rim')
    if shell is None or rim is None:return {'passed':False,'errors':['missing cavity shell or rim'],'checks':{}}
    all_faces=np.concatenate([f for n,f in nodes]);floor_hits=c.heights(shell,0,0)
    if len(floor_hits)<2:return {'passed':False,'errors':['missing closed bottom'],'checks':{}}
    floor=float(max(floor_hits));underside=float(min(floor_hits));rim_top=float(rim[:,:,2].max());depth=rim_top-floor
    if depth<1.0 or floor-underside<.06:errors.append('insufficient cavity depth or bottom thickness')
    # Bounds of inner floor footprint are taken from its actual horizontal top.
    horizontal=shell[np.max(np.abs(shell[:,:,2]-floor),axis=1)<1e-5]
    if not len(horizontal):return {'passed':False,'errors':['no horizontal floor surface'],'checks':{}}
    lo=horizontal.min(axis=(0,1));hi=horizontal.max(axis=(0,1))
    for x in np.linspace(lo[0]+.15,hi[0]-.15,5):
        for y in np.linspace(lo[1]+.12,hi[1]-.12,5):
            values=c.heights(all_faces,x,y);below=values[values<=rim_top+.1];top=float(max(below)) if len(below) else None
            samples.append({'origin':[float(x),float(y),rim_top+.1],'direction':[0,0,-1],'length':rim_top+.1-underside+.01,'top_hit_z':top,'expected_floor_z':floor})
            if top is None or abs(top-floor)>1e-5:errors.append('cavity covered or bottom missing at '+str((float(x),float(y))))
    rlo=rim.min(axis=(0,1));rhi=rim.max(axis=(0,1))
    for x,y in ((0,rlo[1]+.04),(0,rhi[1]-.04),(rlo[0]+.04,0),(rhi[0]-.04,0)):
        values=c.heights(all_faces,x,y);top=float(max(values)) if len(values) else None
        rim_samples.append({'xy':[float(x),float(y)],'z':top})
        if top is None or abs(top-rim_top)>1e-5:errors.append('surrounding rim absent')
    return {'passed':not errors,'errors':errors,'checks':{'cavity_rays':samples,'rim_rays':rim_samples,'floor_z':floor,'bottom_z':underside,'rim_top_z':rim_top,'depth_m':depth,'floor_footprint_min':lo.tolist(),'floor_footprint_max':hi.tolist()}}

def run(nodes):
    result=inspect(nodes)
    cap=np.array([[[-1.5,-.7,1.4],[1.5,-.7,1.4],[1.5,.7,1.4]],[[-1.5,-.7,1.4],[1.5,.7,1.4],[-1.5,.7,1.4]]])
    blocked=inspect(nodes+[('synthetic_cover',cap)])
    hits=sum(r['top_hit_z'] is not None and abs(r['top_hit_z']-r['expected_floor_z'])>1e-5 for r in blocked['checks']['cavity_rays'])
    result['checks']['cap_control_hits']=hits
    if blocked['passed'] or hits!=25:result['errors'].append('cavity cover control failed')
    result['passed']=not result['errors'];result['limitations']=['25 finite vertical cavity/bottom rays and four surrounding rim rays, complete assembly as blocker. Inner sample region derived from exported floor; no fluid/volume capacity or watertightness certification.','Dry static cosmetic prop, not functional lifting/transport equipment, collision, engine or gameplay evidence.']
    return result
if __name__=='__main__':sys.exit(c.cli(run))
