"""Export-based dish cavity, support graph and adverse controls, not RF validation."""
from pathlib import Path
import sys,json,importlib.util,math
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('dish_geometry',ROOT/'ferramentas/court_followon_sequence/geometry.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
angle=math.radians(55);rotation=np.array([[1,0,0],[0,math.cos(angle),-math.sin(angle)],[0,math.sin(angle),math.cos(angle)]])

def local(t):return (t[:,:,[0,2,1]]*np.array([1,-1,1])-np.array([0,0,2.30]))@rotation

def exported(t):
    world=t@rotation.T+np.array([0,0,2.30]);return world[:,:,[0,2,1]]*np.array([1,1,-1])

def tests(o):
    result={};result['all_solid_components_closed_outward']=all(g.closed(v) for v in o.values())
    pairs=[('Concrete pad','Pedestal footplate'),('Pedestal footplate','Pedestal post'),('Pedestal post','Yoke crossbeam'),('Yoke crossbeam','Yoke arm -1'),('Yoke crossbeam','Yoke arm 1'),('Yoke arm -1','Mount axle'),('Yoke arm 1','Mount axle'),('Mount axle','Rear hub'),('Rear hub','Dish closed parabolic shell')]
    result['ground_to_dish_contact_graph']=all(g.contact(o.get(a),o.get(b)) for a,b in pairs)
    result['three_feed_arms_both_endpoints']=all(g.contact(o.get('Feed arm '+str(i)),o.get('Dish closed parabolic shell')) and g.contact(o.get('Feed arm '+str(i)),o.get('Feed head')) for i in range(3))
    ribs=[k for k in o if k.startswith('Rear rib')];result['48_back_ribs_on_shell']=len(ribs)==48 and all(g.contact(o[k],o['Dish closed parabolic shell']) for k in ribs)
    result['eight_radial_ribs_continuous_to_hub']=all(g.contact(o.get('Rear rib %d.%d'%(i,j)),o.get('Rear rib %d.%d'%(i,j+1))) for i in range(8) for j in range(5)) and all(g.contact(o.get('Rear rib %d.0'%i),o.get('Rear hub')) for i in range(8))
    shell=local(o['Dish closed parabolic shell']);depths=[]
    for r in (.4,.8,1.2,1.5):
        hit=g.ray(shell,[r,0,2],[0,0,-1]);z=2-hit;depths.append(float(max(z)) if len(z) else -10)
    result['four_radial_samples_rise_from_center']=all(np.diff(depths)>.05) and max(abs(np.array(depths)-np.array([r*r/5.6 for r in (.4,.8,1.2,1.5)])))<.006
    all_local=local(g.alltri(o));cavity=[];thickness=[]
    for degrees in (30,150,270):
        for r in (.5,.9,1.3):
            theta=math.radians(degrees);x,y=r*math.cos(theta),r*math.sin(theta);z=r*r/5.6
            hits=g.ray(all_local,[x,y,1.0],[0,0,-1]);cavity.append(not np.any(hits<(1.0-z-.02)))
            hits=g.ray(shell,[x,y,1.0],[0,0,-1]);thickness.append(len(hits)>=2 and abs((max(hits)-min(hits))-.07)<2e-5)
    result['nine_full_scene_open_cavity_samples']=all(cavity);result['nine_shell_thickness_samples']=all(thickness)
    supports=local(g.alltri({k:v for k,v in o.items() if k.startswith(('Yoke','Mount','Rear hub','Rear rib'))}))
    result['rear_mount_does_not_pierce_front_surface']=all(not np.any(g.ray(supports,[x,y,.6],[0,0,-1])<.6-(x*x+y*y)/5.6-.002) for x,y in [(0,0),(.43,0),(-.43,0),(.43,.12),(-.43,.12)])
    return {key:bool(value) for key,value in result.items()}

def main():
    model=Path(sys.argv[1]);out=Path(sys.argv[2]);objects,audit=g.collect(model);base=tests(objects);controls={}
    for label,key,mutate in [
      ('missing_footplate','ground_to_dish_contact_graph',lambda o:o.pop('Pedestal footplate')),
      ('raised_pedestal','ground_to_dish_contact_graph',lambda o:o.__setitem__('Pedestal post',o['Pedestal post']+np.array([0,.12,0]))),
      ('missing_yoke_arm','ground_to_dish_contact_graph',lambda o:o.pop('Yoke arm 1')),
      ('feed_arm_detached','three_feed_arms_both_endpoints',lambda o:o.__setitem__('Feed arm 1',o['Feed arm 1']+np.array([0,.4,0]))),
      ('feed_head_missing','three_feed_arms_both_endpoints',lambda o:o.pop('Feed head')),
      ('back_rib_removed','48_back_ribs_on_shell',lambda o:o.pop('Rear rib 0.3')),
      ('shell_inverted','all_solid_components_closed_outward',lambda o:o.__setitem__('Dish closed parabolic shell',o['Dish closed parabolic shell'][:,::-1,:]))]:
        mutated=dict(objects);mutate(mutated);controls[label]=not tests(mutated)[key]
    cap=objects['Concrete pad'].copy();cap[:,:,0]*=1.6;cap[:,:,2]*=1.6;cap[:,:,1]=.8+(cap[:,:,1]*.1)
    # Treat cap's coordinates as local x/y/depth, then map its broad faces onto bowl axis.
    cap=cap[:,:,[0,2,1]];mutated=dict(objects);mutated['synthetic cavity cover']=exported(cap);controls['cavity_capped']=not tests(mutated)['nine_full_scene_open_cavity_samples']
    report={'passed':all(base.values()) and all(controls.values()),'sha256':g.sha(model),'model':str(model),'checks':base,'negative_controls_detected':controls,'scope':'Finite transformed-triangle contact/cavity/closure sampling, not RF, structural, collision or gameplay validation.'}
    out.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
