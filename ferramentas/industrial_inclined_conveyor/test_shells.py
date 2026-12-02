"""Closure, belt endpoint continuity, and scoped pair-intersection audit.
Actual canonical/staged triangles, no bpy. Explicit static mating overlaps are
reported, not confused with zero-intersection certification of the mechanism.
"""
import collections,itertools,sys,types
import numpy as np
import test_geometry as g
import test_joints as joints

def shell(faces):
    edges=collections.Counter()
    for face in faces:
        points=[tuple(p) for p in np.round(face,5)]
        for a,b in zip(points,points[1:]+points[:1]):edges[(a,b)]+=1
    bad=sum(count!=1 or edges[(b,a)]!=1 for (a,b),count in edges.items())
    volume=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
    return bad,volume

def run(nodes):
    errors=[];shells=[]
    for name,faces in nodes:
        bad,volume=shell(faces);shells.append({'node':name,'bad_directed_edges':bad,'signed_volume':volume})
        if bad or volume<=1e-8:errors.append('open/reversed mesh: '+name)
    byname=dict(nodes);seams=[];normal=np.array([-.25,0,1.])/np.sqrt(1+.25**2)
    for end,x in [('Low',-3.),('High',3.)]:
        center=np.array([x,0,1.7+(x+3)*.25])
        for belt,sign in [('Belt_Top',1),('Belt_Return',-1)]:
            for width in (-.50,0,.50):
                point=center+normal*(sign*.39)+np.array([0,width,0])
                distances=[joints.point_faces_distance(point,byname[name]) for name in (belt,'Belt_End_'+end)]
                seams.append({'end':end,'belt':belt,'y':width,'distances_m':distances})
                if max(distances)>1e-5:errors.append('belt seam detached: '+end+' '+belt)
    # Only convex components use SAT. Ends are curved nonconvex wraps; checked
    # above for closure and at twelve actual seam points, not claimed convex.
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:sat=g.REF.load('conveyor_pair_observer',g.ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py')
    finally:
        if old is None:del sys.modules['test_geometry']
        else:sys.modules['test_geometry']=old
    convex=[(n,f) for n,f in nodes if not n.startswith('Belt_End_')]
    pairs=sat.inspect(convex)
    # Each permitted overlap must be a named mating relation in the independently
    # exercised contact graph, not a broad whole-category exemption.
    graph=joints.inspect(nodes)
    allowed={frozenset((r['a'],r['b'])) for r in graph['joints']}
    unexpected=[p for p in pairs['positive_volume_pairs'] if frozenset(p) not in allowed]
    if unexpected:errors.append('unexpected positive-volume intersections')
    if pairs['same_facing_coplanar_overlaps']:errors.append('same-facing coplanar overlaps')
    first=nodes[0][1];removed=shell(first[:-1]);reversed_shell=shell(first[:,::-1])
    controls={'removed_triangle':removed[0]>0,'reversed_winding':reversed_shell[1]<0,'duplicate_piece':sat.positive_volume(first,first)}
    if not all(controls.values()):errors.append('shell controls failed')
    return {'passed':not errors,'errors':errors,'shells':shells,'belt_seams':seams,'pairwise_convex_scope':pairs,'allowed_named_mating_pairs':[sorted(p) for p in sorted(allowed,key=lambda p:sorted(p))],'unexpected_volume_pairs':unexpected,'negative_controls':controls,'limitations':['Curved belt end wraps are not convex: closure and twelve seam samples, not general self-intersection certification.','Named shaft/drum/bearing/brace contacts can intersect intentionally; all reported.','Convex SAT checks 44 other solids only; no physical operation/structural safety claim.']}

if __name__=='__main__':sys.exit(g.cli(run))
