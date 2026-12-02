"""Actual exported wash-bay supports and clear regions, with mutation controls."""
from pathlib import Path
import sys,json,importlib.util
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('sequence_geometry',ROOT/'ferramentas/court_followon_sequence/geometry.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)

def tests(o):
    r={};t=g.alltri(o)
    r['all_components_closed_outward']=all(g.closed(v) for v in o.values())
    gap=[]
    for i in range(60):
        for x in (-.12,0,.12):
            h=g.heights(t,x,3.78-(i+.5)*.126);gap.append(bool(np.any(abs(h+.17)<2e-5)) and not np.any((h>-.165)&(h<.05)))
    r['180_open_grate_rays_to_recessed_bottom']=all(gap)
    r['six_inward_slope_profiles']=all(all(np.diff([max(g.heights(t,sign*x,z)) for x in (.4,1.2,2.2)])>0) for sign in (-1,1) for z in (-2.5,1.5,3.3))
    r['walls_coping_feet_uprights_crosshead']=all(g.contact(o.get(a),o.get(b)) for sign in (-1,1) for a,b in [('Sloped slab '+str(sign),'Splash wall '+str(sign)),('Splash wall '+str(sign),'Coping '+str(sign)),('Coping '+str(sign),'Upright foot '+str(sign)),('Upright foot '+str(sign),'Upright '+str(sign)),('Upright '+str(sign),'Crosshead')])
    rails=sorted(k for k in o if k.startswith('Drain longitudinal rail'));bars=sorted(k for k in o if k.startswith('Drain transverse bar'))
    r['two_rails_supported_by_actual_slab']=len(rails)==2 and all(any(g.contact(o[k],o.get('Sloped slab '+str(sign))) for sign in (-1,1)) for k in rails)
    r['61_bars_reach_both_rails']=len(bars)==61 and all(g.contact(o[k],o[rail]) for k in bars for rail in rails)
    chain=['Crosshead','Fixed hose boom','Hanger']+['Hose %02d'%i for i in range(11)]
    r['boom_hanger_and_all_hose_segments_connected']=all(g.contact(o.get(a),o.get(b)) for a,b in zip(chain,chain[1:]))
    # Declared 2.0 m-high open corridor at ends, and full length side corridors to either side of hanging hose.
    rays=[]
    for x in (-1.6,-.8,.8,1.6):
        for y in (.35,.8,1.4,1.9):
            hit=g.ray(t,[x,y,-4.1],[0,0,1]);rays.append(not np.any(hit<8.2))
    r['16_longitudinal_clearance_rays_away_from_hose']=all(rays)
    return r

def main():
    model=Path(sys.argv[1]);out=Path(sys.argv[2]);objects,audit=g.collect(model);result=tests(objects);controls={}
    for label,key,mutate in [
        ('missing_rail','two_rails_supported_by_actual_slab',lambda o:o.pop('Drain longitudinal rail')),
        ('rail_lifted_into_air','two_rails_supported_by_actual_slab',lambda o:o.__setitem__('Drain longitudinal rail',o['Drain longitudinal rail']+np.array([0,.20,0]))),
        ('bar_removed','61_bars_reach_both_rails',lambda o:o.pop('Drain transverse bar 30')),
        ('bar_lifted','61_bars_reach_both_rails',lambda o:o.__setitem__('Drain transverse bar 30',o['Drain transverse bar 30']+np.array([0,.08,0]))),
        ('upright_lifted','walls_coping_feet_uprights_crosshead',lambda o:o.__setitem__('Upright 1',o['Upright 1']+np.array([0,.08,0]))),
        ('foot_removed','walls_coping_feet_uprights_crosshead',lambda o:o.pop('Upright foot 1')),
        ('hose_severed','boom_hanger_and_all_hose_segments_connected',lambda o:o.pop('Hose 05')),
        ('boom_detached','boom_hanger_and_all_hose_segments_connected',lambda o:o.__setitem__('Fixed hose boom',o['Fixed hose boom']+np.array([0,.10,0]))),
        ('floor_removed','180_open_grate_rays_to_recessed_bottom',lambda o:o.pop('Channel recessed bottom')),
        ('gap_capped','180_open_grate_rays_to_recessed_bottom',lambda o:o.__setitem__('synthetic_gap_cap',o['Drain transverse bar 00']+np.array([0,0,-.063]))),
        ('passage_blocked','16_longitudinal_clearance_rays_away_from_hose',lambda o:o.__setitem__('synthetic_block',o['Splash wall 1']+np.array([-1.02,.5,0])))]:
        mutated=dict(objects);mutate(mutated);controls[label]=not tests(mutated)[key]
    report={'passed':all(result.values()) and all(controls.values()),'model':str(model),'sha256':g.sha(model),'checks':result,'negative_controls_detected':controls,'geometry_tolerance_m':2e-5,'scope':'Transformed actual GLB triangles; finite rays/contact graph not functional drainage, collision or structural certification.'}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
