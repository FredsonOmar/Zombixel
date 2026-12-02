"""Finite exported-triangle rack contact, opening and mutation checks."""
from pathlib import Path
import importlib.util,sys,json,itertools
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('rack_observers',ROOT/'ferramentas/court_followon_sequence/geometry.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
TOL=2e-5


def convex_axes(triangles):
    normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]);edges=np.concatenate([triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,1],triangles[:,0]-triangles[:,2]])
    def unitunique(values):
        values=values[np.linalg.norm(values,axis=1)>1e-9];values=values/np.linalg.norm(values,axis=1)[:,None];return np.unique(np.round(values,7),axis=0)
    return unitunique(normals),unitunique(edges)


def penetrating(a,b):
    lo,hi=g.bounds(a);low,high=g.bounds(b)
    if np.any(np.minimum(hi,high)-np.maximum(lo,low)<=TOL):return False
    na,ea=convex_axes(a);nb,eb=convex_axes(b);axes=np.concatenate([na,nb,np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3)]);axes=axes[np.linalg.norm(axes,axis=1)>1e-7];axes/=np.linalg.norm(axes,axis=1)[:,None]
    pa=a.reshape(-1,3)@axes.T;pb=b.reshape(-1,3)@axes.T
    return bool(np.all(np.minimum(pa.max(axis=0),pb.max(axis=0))-np.maximum(pa.min(axis=0),pb.min(axis=0))>TOL))


def expected():
    names=[]
    for side in (-1,1):
        for depth in (-1,1):names+=['Footplate %d %d'%(side,depth),'Upright %d %d'%(side,depth)]
        names+=['Side tie %d %s'%(side,label) for label in ('lower','upper')]+['Side diagonal '+str(side)]
    for level in range(3):names+=['Shelf beam %d %d'%(level,s) for s in (-1,1)]+['Deck support %d %d'%(level,i) for i in range(3)]+['Deck panel %d %d'%(level,s) for s in (-1,1)]
    return set(names)


def relations():
    pairs=[]
    for side in (-1,1):
        for depth in (-1,1):pairs.append(('Footplate %d %d'%(side,depth),'Upright %d %d'%(side,depth)))
        for label in ('lower','upper'):
            for depth in (-1,1):pairs.append(('Side tie %d %s'%(side,label),'Upright %d %d'%(side,depth)))
            pairs.append(('Side diagonal '+str(side),'Side tie %d %s'%(side,label)))
    for level in range(3):
        for depth in (-1,1):
            for side in (-1,1):pairs.append(('Shelf beam %d %d'%(level,depth),'Upright %d %d'%(side,depth)))
            for i in range(3):pairs.append(('Deck support %d %d'%(level,i),'Shelf beam %d %d'%(level,depth)))
        for side,index in [(-1,0),(1,2)]:
            for i in (index,1):pairs.append(('Deck panel %d %d'%(level,side),'Deck support %d %d'%(level,i)))
    return pairs


def contact_graph(o):
    if not all(g.contact(o.get(a),o.get(b)) for a,b in relations()):return False
    for side in (-1,1):
        for depth in (-1,1):
            foot=o['Footplate %d %d'%(side,depth)];post=o['Upright %d %d'%(side,depth)]
            a,b=g.bounds(foot);c,d=g.bounds(post)
            if abs(c[1]-b[1])>TOL or np.any(c[[0,2]]<a[[0,2]]-TOL) or np.any(d[[0,2]]>b[[0,2]]+TOL):return False
    return True


def convex(t):
    points=t.reshape(-1,3);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
    return all(np.max((points-triangle[0])@normal)<=TOL for triangle,normal in zip(t,n))


def open_bays(o):
    triangles=g.alltri(o);records=[]
    for x in (-1.2,-.6,.6,1.2):
        for y in (.30,.95,1.25,1.95,2.30,2.95):
            hits=g.ray(triangles,[x,y,-.8],[0,0,1]);records.append(not np.any(hits<1.6))
    return all(records)


def main():
    path=Path(sys.argv[1]);reportpath=Path(sys.argv[2]);o,audit=g.collect(path)
    overlaps=[(a,b) for a,b in itertools.combinations(o,2) if penetrating(o[a],o[b])]
    feet=[v for k,v in o.items() if k.startswith('Footplate')]
    checks={'exact_promised_components':set(o)==expected(),'all_closed_positive_solids':all(g.closed(t) for t in o.values()),'all_pieces_convex_for_SAT':all(convex(t) for t in o.values()),'all_four_footplates_at_ground':len(feet)==4 and all(abs(g.bounds(t)[0][1])<TOL for t in feet),'all_specific_contact_relations':contact_graph(o),'no_positive_volume_piece_intersection':not overlaps,'24_full_scene_bay_passage_rays':open_bays(o)}
    # Mutation controls target the same specific contact observer, not aggregate bounds.
    controls={}
    mutations=[('footplate_removed','Footplate -1 -1',None),('footplate_lifted','Footplate -1 -1',[0,.10,0]),('upright_lifted','Upright 1 1',[0,.10,0]),('beam_detached','Shelf beam 1 1',[0,0,.15]),('cross_support_removed','Deck support 1 0',None),('deck_panel_lifted','Deck panel 2 1',[0,.08,0]),('side_tie_removed','Side tie -1 upper',None),('diagonal_detached','Side diagonal 1',[.12,0,0])]
    for label,name,shift in mutations:
        mutant=dict(o)
        if shift is None:mutant.pop(name)
        else:mutant[name]=mutant[name]+np.array(shift)
        controls[label]=not contact_graph(mutant)
    mutant=dict(o);block=o['Deck panel 1 1'].copy();block[:,:,1]=1.0+(block[:,:,1]-1.7025)*4;block[:,:,0]-=.1775;mutant['synthetic blocker']=block;controls['bay_obstructed']=not open_bays(mutant)
    controls['duplicate_piece_intersection']=penetrating(o['Shelf beam 0 -1'],o['Shelf beam 0 -1'])
    controls['floating_footplate_ground']=abs(g.bounds(feet[0]+np.array([0,.03,0]))[0][1])>TOL
    controls['inside_out_solid']=not g.closed(o['Deck panel 0 1'][:,::-1,:])
    # Observer controls establish disjoint/contact/interpenetration on actual exported solids.
    beam=o['Shelf beam 0 -1'];_,hi=g.bounds(beam);lo,_=g.bounds(beam);width=hi[0]-lo[0]
    controls['convex_disjoint_rejected']=not penetrating(beam,beam+np.array([width+.1,0,0]));controls['convex_butt_contact_not_overlap']=not penetrating(beam,beam+np.array([width,0,0]));controls['convex_slant_overlap_detected']=penetrating(o['Side diagonal 1'],o['Side diagonal 1']+np.array([.01,0,0]))
    checks={k:bool(v) for k,v in checks.items()};controls={k:bool(v) for k,v in controls.items()}
    report={'passed':all(checks.values()) and all(controls.values()),'model':str(path),'sha256':g.sha(path),'checks':checks,'negative_controls_detected':controls,'contact_relations':len(relations()),'component_count':len(o),'pair_count':len(list(itertools.combinations(o,2))),'positive_volume_pairs':overlaps,'tolerance_m':TOL,'scope':'Finite contacts and24rays; convex SAT valid for authored closed convex boxes/prisms, no load/safety/collision or gameplay certification.'}
    reportpath.parent.mkdir(parents=True,exist_ok=True);reportpath.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
