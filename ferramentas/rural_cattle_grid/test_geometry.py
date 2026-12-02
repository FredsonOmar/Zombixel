"""Actual cattle-grid pit, bar supports, approaches and corresponding mutations."""
from pathlib import Path
import sys,json,importlib.util
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('grid_geometry',ROOT/'ferramentas/court_followon_sequence/geometry.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)

def tests(o):
    r={};r['all_components_closed_outward']=all(g.closed(t) for t in o.values())
    r['pit_walls_rest_on_floor']=all(g.contact(o.get(name+' '+str(sign)),o.get('Recessed pit floor')) for name in ('Pit side wall','Pit end wall') for sign in (-1,1))
    r['two_ledges_attached_to_end_walls']=all(g.contact(o.get('Bearing ledge '+str(sign)),o.get('Pit end wall '+str(sign))) for sign in (-1,1))
    beams=['Longitudinal bearing beam '+str(i) for i in range(3)];bars=['Transverse grid bar %02d'%i for i in range(13)]
    r['three_beams_on_both_ledges']=all(g.contact(o.get(name),o.get('Bearing ledge '+str(sign))) for name in beams for sign in (-1,1))
    r['13_bars_on_all_three_beams']=all(g.contact(o.get(bar),o.get(beam)) for bar in bars for beam in beams)
    t=g.alltri(o);gaps=[]
    for i in range(1,11):
        for x in (-1.8,-.9,.9,1.8):
            z=1.02-(i+.5)*.17;hits=g.heights(t,x,z);gaps.append(bool(np.any(abs(hits+.55)<2e-5)) and not np.any((hits>-.54)&(hits<.28)))
    r['40_open_full_scene_rays_to_pit_bottom_between_beams']=all(gaps)
    r['13_bar_top_surface_hits']=all(abs(max(g.heights(o[name],.9,1.02-i*.17))-.25)<2e-5 for i,name in enumerate(bars) if name in o) and all(name in o for name in bars)
    r['both_approaches_contact_end_wall']=all(g.contact(o.get('Approach '+str(sign)),o.get('Pit end wall '+str(sign))) for sign in (-1,1))
    slopes=[]
    for sign in (-1,1):
        a=o.get('Approach '+str(sign))
        if a is None:slopes.append(False);continue
        h=[max(g.heights(a,0,-sign*z)) for z in (1.55,2.0,2.5)];slopes.append(h[0]>h[1]>h[2] and abs(max(g.heights(a,0,-sign*1.50))-.25)<2e-5 and abs(min(g.heights(a,0,-sign*1.50))+.75)<2e-5)
    r['two_solid_approach_slope_profiles']=all(slopes)
    return {k:bool(v) for k,v in r.items()}

def main():
    model=Path(sys.argv[1]);out=Path(sys.argv[2]);objects,audit=g.collect(model);base=tests(objects);controls={}
    for label,key,mutate in [
      ('bar_removed','13_bars_on_all_three_beams',lambda o:o.pop('Transverse grid bar 06')),
      ('bar_lifted','13_bars_on_all_three_beams',lambda o:o.__setitem__('Transverse grid bar 06',o['Transverse grid bar 06']+np.array([0,.06,0]))),
      ('beam_removed','three_beams_on_both_ledges',lambda o:o.pop('Longitudinal bearing beam 1')),
      ('beam_lifted','three_beams_on_both_ledges',lambda o:o.__setitem__('Longitudinal bearing beam 1',o['Longitudinal bearing beam 1']+np.array([0,.10,0]))),
      ('ledge_removed','two_ledges_attached_to_end_walls',lambda o:o.pop('Bearing ledge 1')),
      ('wall_lifted','pit_walls_rest_on_floor',lambda o:o.__setitem__('Pit side wall 1',o['Pit side wall 1']+np.array([0,.06,0]))),
      ('pit_floor_removed','40_open_full_scene_rays_to_pit_bottom_between_beams',lambda o:o.pop('Recessed pit floor')),
      ('gap_capped','40_open_full_scene_rays_to_pit_bottom_between_beams',lambda o:o.__setitem__('synthetic_cap',o['Transverse grid bar 06']+np.array([0,0,.085]))),
      ('approach_raised','both_approaches_contact_end_wall',lambda o:o.__setitem__('Approach 1',o['Approach 1']+np.array([0,1.10,0]))),
      ('approach_removed','both_approaches_contact_end_wall',lambda o:o.pop('Approach 1'))]:
        mutated=dict(objects);mutate(mutated);controls[label]=not tests(mutated)[key]
    report={'passed':all(base.values()) and all(controls.values()),'sha256':g.sha(model),'model':str(model),'checks':base,'negative_controls_detected':controls,'scope':'Finite exported Y-up triangle contact/height/ray samples. End bearing ledges and beam strips outside the declared open ray windows; not collision/vehicle/load certification.'}
    out.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
