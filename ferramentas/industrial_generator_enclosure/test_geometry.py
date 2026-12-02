"""Component seating, verified-box interference and real recessed grille rays."""
from pathlib import Path
import sys,json,importlib.util,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('generator_triangles',ROOT/'ferramentas/court_followon_sequence/geometry.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
TOL=2e-5


def expected():
    names={'Base tray','Housing side -1','Housing side 1','Closed rear end','Grille rail lower','Grille rail upper','Grille jamb -1','Grille jamb 1','Recessed radiator back','Supported roof','Cosmetic exhaust base','Cosmetic closed exhaust','Cosmetic exhaust cap','Ground skid -1','Ground skid 1'}
    names.update('Grille horizontal rib %02d'%i for i in range(11))
    for i in range(3):names.update(['Closed service panel '+str(i),'Service handle '+str(i)]+['Handle mount %d %d'%(i,j) for j in range(2)])
    return names


def pairs():
    pairs=[('Base tray','Ground skid '+str(s)) for s in (-1,1)]
    for name in ['Housing side -1','Housing side 1','Closed rear end','Grille rail lower']:pairs.append((name,'Base tray'))
    for name in ['Housing side -1','Housing side 1','Closed rear end','Grille rail upper']:pairs.append(('Supported roof',name))
    for sign in (-1,1):
        for label in ('lower','upper'):pairs.append(('Grille jamb '+str(sign),'Grille rail '+label))
        pairs += [('Closed rear end','Housing side '+str(sign)),('Grille rail lower','Housing side '+str(sign)),('Grille rail upper','Housing side '+str(sign))]
        for i in range(11):pairs.append(('Grille horizontal rib %02d'%i,'Grille jamb '+str(sign)))
        pairs.append(('Recessed radiator back','Grille jamb '+str(sign)))
    pairs += [('Recessed radiator back','Grille rail lower'),('Recessed radiator back','Grille rail upper')]
    for i in range(3):
        pairs.append(('Closed service panel '+str(i),'Housing side -1'))
        for j in range(2):pairs += [('Handle mount %d %d'%(i,j),'Closed service panel '+str(i)),('Service handle '+str(i),'Handle mount %d %d'%(i,j))]
    pairs += [('Cosmetic exhaust base','Supported roof'),('Cosmetic closed exhaust','Cosmetic exhaust base'),('Cosmetic exhaust cap','Cosmetic closed exhaust')]
    return pairs


def box_contact(a,b):
    if a is None or b is None:return False
    if not is_box(a) or not is_box(b):return False
    lo,hi=g.bounds(a);low,high=g.bounds(b)
    separation=np.maximum(low-hi,lo-high)
    # Filled verified axis-aligned solids may have a sub-FLOAT gap on authored contact faces.
    return bool(np.all(separation<=TOL) and np.any(abs(separation)<=TOL))


def contacts(o):return all(box_contact(o.get(a),o.get(b)) for a,b in pairs())


def is_box(t):
    if not g.closed(t):return False
    points=np.unique(np.round(t.reshape(-1,3),6),axis=0);levels=[np.unique(points[:,i]) for i in range(3)]
    if len(points)!=8 or any(len(v)!=2 for v in levels):return False
    corners=np.array(list(itertools.product(*levels)));assert corners.shape==(8,3)
    if set(map(tuple,points))!=set(map(tuple,corners)):return False
    normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
    return bool(np.all(np.max(abs(normals),axis=1)>1-1e-7))


def overlap(a,b):
    low,high=g.bounds(a);lo,hi=g.bounds(b);return bool(np.all(np.minimum(high,hi)-np.maximum(low,lo)>TOL))


def seated(o):
    if not all(k in o for k in ['Base tray','Ground skid -1','Ground skid 1','Supported roof','Housing side -1','Housing side 1','Closed rear end','Grille rail upper','Cosmetic exhaust base','Cosmetic closed exhaust','Cosmetic exhaust cap']):return False
    def vertical(a,b):return abs(g.bounds(o[a])[0][1]-g.bounds(o[b])[1][1])<TOL
    return all(vertical('Base tray','Ground skid '+str(s)) for s in (-1,1)) and all(vertical('Supported roof',k) for k in ['Housing side -1','Housing side 1','Closed rear end','Grille rail upper']) and vertical('Cosmetic exhaust base','Supported roof') and vertical('Cosmetic closed exhaust','Cosmetic exhaust base') and vertical('Cosmetic exhaust cap','Cosmetic closed exhaust')


def openings(o):
    t=g.alltri(o);clear=[]
    for i in range(10):
        height=.45+i*.10
        for depth in (-.30,0,.30):
            h=g.ray(t,[-1.8,height,depth],[1,0,0]);clear.append(len(h)>0 and abs(h[0]-.21)<TOL)
    return all(clear)


def solid_ribs(o):
    t=g.alltri(o);checks=[]
    for i in range(11):
        h=g.ray(t,[-1.8,.40+i*.10,0],[1,0,0]);checks.append(len(h)>0 and abs(h[0]-.10)<TOL)
    return all(checks)


def main():
    path=Path(sys.argv[1]);reportpath=Path(sys.argv[2]);o,audit=g.collect(path);interferences=[(a,b) for a,b in itertools.combinations(o,2) if overlap(o[a],o[b])]
    checks={'exact_promised_component_set':set(o)==expected(),'each_mesh_closed_positive_box':all(is_box(t) for t in o.values()),'two_skids_at_absolute_ground':all(k in o and abs(g.bounds(o[k])[0][1])<TOL for k in ['Ground skid -1','Ground skid 1']),'all_specific_attachment_contacts':contacts(o),'base_roof_exhaust_seated_without_gap_or_penetration':seated(o),'all_verified_box_pairs_no_positive_volume':not interferences,'30_full_assembly_grille_gap_rays_to_recessed_back':openings(o),'11_full_assembly_rib_hits':solid_ribs(o)}
    controls={}
    for label,name,shift in [('skid_removed','Ground skid -1',None),('roof_lifted','Supported roof',[0,.03,0]),('roof_buried','Supported roof',[0,-.03,0]),('exhaust_lifted','Cosmetic closed exhaust',[0,.03,0]),('jamb_removed','Grille jamb 1',None),('rib_detached','Grille horizontal rib 05',[0,0,.10]),('handle_mount_removed','Handle mount 1 1',None),('handle_detached','Service handle 1',[0,0,.04]),('service_panel_detached','Closed service panel 2',[0,0,.04])]:
        mutant=dict(o)
        if shift is None:mutant.pop(name)
        else:mutant[name]=mutant[name]+np.array(shift)
        controls[label]=not contacts(mutant) or not seated(mutant)
    # A copied actual backing plane moved outward blocks the same grille rays.
    mutant=dict(o);mutant['synthetic grille cover']=o['Recessed radiator back']+np.array([-.12,0,0]);controls['grille_capped']=not openings(mutant)
    mutant=dict(o);mutant.pop('Recessed radiator back');controls['recess_back_removed']=not openings(mutant)
    mutant=dict(o);mutant.pop('Grille horizontal rib 05');controls['rib_removed']=not solid_ribs(mutant)
    controls['duplicated_verified_box']=overlap(o['Supported roof'],o['Supported roof']);controls['disjoint_box_rejected']=not overlap(o['Supported roof'],o['Supported roof']+np.array([5,0,0]));controls['touching_box_not_volume']=not overlap(o['Supported roof'],o['Supported roof']+np.array([0,.10,0]));controls['not_box_rejected']=not is_box(o['Supported roof'][:-1]);controls['inverted_box_rejected']=not is_box(o['Supported roof'][:,::-1,:])
    checks={k:bool(v) for k,v in checks.items()};controls={k:bool(v) for k,v in controls.items()}
    report={'passed':all(checks.values()) and all(controls.values()),'model':str(path),'sha256':g.sha(path),'checks':checks,'negative_controls_detected':controls,'contact_relations':len(pairs()),'component_count':len(o),'pair_count':len(list(itertools.combinations(o,2))),'positive_volume_pairs':interferences,'tolerance_m':TOL,'scope':'Verified axis-aligned filled boxes, finite transformed-triangle support/contact and30recess/11rib rays; not cooling, power, exhaust flow, engineering or gameplay validation.'}
    reportpath.parent.mkdir(parents=True,exist_ok=True);reportpath.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
