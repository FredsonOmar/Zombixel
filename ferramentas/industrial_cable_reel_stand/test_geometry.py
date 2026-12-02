"""Export-based supports, bored drum and open spoke windows for static art."""
from pathlib import Path
import sys,json,importlib.util,math,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('reel_observer',ROOT/'ferramentas/court_followon_sequence/geometry.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
TOL=2e-5


def pairs():
    result=[('Lower transverse tie','Stand runner '+str(s)) for s in (-1,1)]
    for side in (-1,1):
        result += [('Stand runner '+str(side),'Footplate %d %d'%(side,end)) for end in (-1,1)]
        result += [('Bearing pedestal '+str(side),'Stand runner '+str(side)),('Bearing ring '+str(side),'Bearing pedestal '+str(side)),('Continuous axle','Bearing ring '+str(side)),('Continuous axle','Flange bored hub '+str(side)),('Hollow central drum','Flange bored hub '+str(side))]
        for end in (-1,1):result += [('Stand diagonal %d %d'%(side,end),'Stand runner '+str(side)),('Stand diagonal %d %d'%(side,end),'Bearing pedestal '+str(side))]
        for i in range(6):result += [('Flange spoke %d %d'%(side,i),'Flange rim '+str(side)),('Flange spoke %d %d'%(side,i),'Flange bored hub '+str(side))]
    return result


def contacts(o):return all(g.contact(o.get(a),o.get(b)) for a,b in pairs())


def windows(o):
    triangles=g.alltri(o);passed=[]
    # Rays through both flange planes at each between-spoke sector, above/beside stand obstructions.
    for degrees in (30,90,150,210,270,330):
        a=math.radians(degrees)
        for radius in (.47,.66,.78):
            y=1.4+radius*math.cos(a);z=-radius*math.sin(a)
            hits=g.ray(triangles,[-1.3,y,z],[1,0,0]);passed.append(not np.any(hits<2.6))
    return all(passed)


def cavity(o):
    if 'Hollow central drum' not in o:return False
    tris=g.alltri(o);checks=[]
    # Bore radius .24; axle radius .075 is deliberately occupied; test annular clear strip at radial .16.
    for degrees in range(0,360,30):
        a=math.radians(degrees);hits=g.ray(tris,[-.50,1.4+.16*math.cos(a),-.16*math.sin(a)],[1,0,0]);checks.append(not np.any(hits<1.0))
    return all(checks)


def thickness(o):
    if 'Hollow central drum' not in o:return False
    checks=[]
    for x in (-.40,0,.40):
        hits=np.unique(np.round(g.ray(o['Hollow central drum'],[x,2.0,0],[0,-1,0]),7));checks.append(len(hits)>=4 and abs((hits[1]-hits[0])-.04)<TOL)
    return all(checks)


def clip(subject,polygon):
    # Triangle clipping on a positively oriented 2D reference.
    u,v=polygon[1]-polygon[0],polygon[2]-polygon[0]
    if u[0]*v[1]-u[1]*v[0]<0:polygon=polygon[::-1]
    output=list(subject)
    for a,b in zip(polygon,np.roll(polygon,-1,axis=0)):
        old=output;output=[]
        if not old:break
        def signed(p):d=b-a;e=p-a;return d[0]*e[1]-d[1]*e[0]
        last=old[-1];lastdist=signed(last)
        for current in old:
            distance=signed(current)
            if (distance>=-1e-10)!=(lastdist>=-1e-10):output.append(last+(current-last)*(lastdist/(lastdist-distance)))
            if distance>=-1e-10:output.append(current)
            last=current;lastdist=distance
    if len(output)<3:return 0.
    return abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(output,output[1:]+output[:1])))*.5


def coplanar_overlap(a,b):
    low,high=g.bounds(a);lo,hi=g.bounds(b)
    if np.any(np.minimum(high,hi)-np.maximum(low,lo)<-TOL):return False
    na=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);na/=np.linalg.norm(na,axis=1)[:,None];nb=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);nb/=np.linalg.norm(nb,axis=1)[:,None]
    for i,t in enumerate(a):
        candidates=np.where((nb@na[i]>.999999)&(np.max(abs((b-t[0])@na[i]),axis=1)<TOL))[0]
        if len(candidates):
            axis=np.argmax(abs(na[i]));axes=[k for k in range(3) if k!=axis]
            for j in candidates:
                if clip(t[:,axes],b[j][:,axes])>1e-7:return True
    return False


def main():
    path=Path(sys.argv[1]);out=Path(sys.argv[2]);o,audit=g.collect(path)
    overlaps=[(a,b) for a,b in itertools.combinations(o,2) if coplanar_overlap(o[a],o[b])]
    # Minimum data inventory is exact, preventing missing items from passing vacuously.
    expected={'Continuous axle','Hollow central drum','Lower transverse tie'}
    for side in (-1,1):
        expected.update([name+' '+str(side) for name in ['Stand runner','Bearing pedestal','Bearing ring','Flange rim','Flange bored hub']]);expected.update('Footplate %d %d'%(side,e) for e in (-1,1));expected.update('Stand diagonal %d %d'%(side,e) for e in (-1,1));expected.update('Flange spoke %d %d'%(side,i) for i in range(6))
    checks={'exact_component_inventory':set(o)==expected,'closed_outward_solids':all(g.closed(v) for v in o.values()),'four_footplates_at_absolute_ground':all(abs(g.bounds(o['Footplate %d %d'%(s,e)])[0][1])<TOL for s in (-1,1) for e in (-1,1)),'specific_both_endpoint_contacts':contacts(o),'18_full_scene_spoke_windows':windows(o),'12_axle_excluded_bore_rays':cavity(o),'three_drum_thickness_samples':thickness(o),'no_same_facing_coplanar_area_pairs':not overlaps}
    controls={}
    for label,name,shift in [('missing_bearing','Bearing ring 1',None),('bearing_separated','Bearing ring -1',[0,.08,0]),('missing_hub','Flange bored hub 1',None),('missing_foot','Footplate -1 -1',None),('stand_lifted','Bearing pedestal 1',[0,.15,0]),('spoke_missing','Flange spoke 1 0',None),('spoke_detached','Flange spoke -1 2',[.12,0,0]),('brace_detached','Stand diagonal 1 1',[.30,0,0]),('drum_separated','Hollow central drum',[.12,0,0])]:
        mutant=dict(o)
        if shift is None:mutant.pop(name)
        else:mutant[name]=mutant[name]+np.array(shift)
        controls[label]=not contacts(mutant)
    # An actual transformed runner scaled into a plate caps the defining openings.
    cap=o['Stand runner 1'].copy();cap[:,:,0]=.60+(cap[:,:,0]-.98)*.1;cap[:,:,1]=1.4+(cap[:,:,1]-.1)*18;cap[:,:,2]*=1.3;mutant=dict(o);mutant['synthetic_flange_cap']=cap;controls['window_cap_rejected']=not windows(mutant)
    cap=o['Lower transverse tie'].copy();cap[:,:,0]*=.5;cap[:,:,1]=1.4+(cap[:,:,1]-.1)*5;cap[:,:,2]*=5;mutant=dict(o);mutant['synthetic_bore_fill']=cap;controls['bore_filled_rejected']=not cavity(mutant)
    controls['coplanar_duplicate_rejected']=coplanar_overlap(o['Flange rim 1'],o['Flange rim 1']);controls['inverted_solid_rejected']=not g.closed(o['Flange rim 1'][:,::-1,:])
    checks={k:bool(v) for k,v in checks.items()};controls={k:bool(v) for k,v in controls.items()}
    report={'passed':all(checks.values()) and all(controls.values()),'model':str(path),'sha256':g.sha(path),'checks':checks,'negative_controls_detected':controls,'contact_relations':len(pairs()),'component_count':len(o),'pair_count':len(list(itertools.combinations(o,2))),'same_facing_coplanar_pairs':overlaps,'tolerance_m':TOL,'scope':'Finite exported triangle contacts/rays/closure/coplanar overlaps. Shaft occupies central .075radius intentionally; bore test samples .16radius. Not exhaustive volume intersection, mechanics/load/safety/physics/gameplay certification.'}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
