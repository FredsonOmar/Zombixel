"""Actual concave shell/rim closure, convex-cell joints and attachment graph."""
import collections
import sys
import types
import numpy as np
import geometry_common as c

SHELL='one_piece_tapered_open_shell';RIM='continuous_mitred_top_rim'
def helper():
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:return c.load('skip_convex_observer',c.BAYS/'test_joints.py')
    finally:
        if old is None:del sys.modules['test_geometry']
        else:sys.modules['test_geometry']=old

def shell_info(faces):
    edges=collections.Counter()
    for face in faces:
        pts=[tuple(p) for p in np.round(face,5)]
        for a,b in zip(pts,pts[1:]+pts[:1]):edges[(a,b)]+=1
    bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items())
    volume=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
    return bad,volume

def ring(x,y,z):return np.array([[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]])
def solid(vertices):
    vertices=np.array(vertices,float);center=vertices.mean(axis=0);result=[]
    for quad in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        for ids in ((quad[0],quad[1],quad[2]),(quad[0],quad[2],quad[3])):
            face=vertices[list(ids)]
            if np.dot(np.cross(face[1]-face[0],face[2]-face[0]),face.mean(axis=0)-center)<0:face=face[::-1]
            result.append(face)
    return np.array(result)

def rectangular_rings(faces):
    pts=np.unique(np.round(faces.reshape(-1,3),6),axis=0);rings=[]
    for z in sorted(set(pts[:,2])):
        layer=pts[np.abs(pts[:,2]-z)<1e-7]
        # Two concentric rectangles can share a z level.
        pairs=sorted({(abs(p[0]),abs(p[1])) for p in layer},reverse=True)
        for x,y in pairs:
            expected=ring(x,y,z)
            if not all(np.any(np.linalg.norm(layer-p,axis=1)<1e-6) for p in expected):raise ValueError('not rectangular rings')
            rings.append(expected)
    if len(rings)!=4:raise ValueError('unexpected shell/rim ring topology')
    return rings

def decompose(nodes):
    cells=[];records=[]
    for name,faces in nodes:
        if name not in (SHELL,RIM):cells.append((name,faces));continue
        rings=rectangular_rings(faces)
        if name==SHELL:
            outer_bottom,inner_bottom,outer_top,inner_top=rings
            # Partition true outer planes at the exported interior-floor height.
            alpha=(inner_bottom[0,2]-outer_bottom[0,2])/(outer_top[0,2]-outer_bottom[0,2])
            outer_cut=outer_bottom+(outer_top-outer_bottom)*alpha
            parts=[solid(np.concatenate([outer_bottom,outer_cut]))]
            # Partition using the actual inner side planes, not diagonal
            # corner planes: changing aspect ratios makes those diagonals
            # twisted/nonconvex, although the original walls are sound.
            for side in (-1,1):
                layers=[]
                for outer,inner in ((outer_cut,inner_bottom),(outer_top,inner_top)):
                    x=abs(outer[0,0]);a,b=sorted((side*abs(inner[0,1]),side*abs(outer[0,1])));z=outer[0,2]
                    layers.append(np.array([[-x,a,z],[x,a,z],[x,b,z],[-x,b,z]]))
                parts.append(solid(np.concatenate(layers)))
            for side in (-1,1):
                layers=[]
                for outer,inner in ((outer_cut,inner_bottom),(outer_top,inner_top)):
                    a,b=sorted((side*abs(inner[0,0]),side*abs(outer[0,0])));y=abs(inner[0,1]);z=outer[0,2]
                    layers.append(np.array([[a,-y,z],[b,-y,z],[b,y,z],[a,y,z]]))
                parts.append(solid(np.concatenate(layers)))
        else:
            lower_outer,lower_inner,upper_outer,upper_inner=rings
            parts=[]
            for i in range(4):
                j=(i+1)%4
                parts.append(solid([lower_outer[i],lower_outer[j],lower_inner[j],lower_inner[i],upper_outer[i],upper_outer[j],upper_inner[j],upper_inner[i]]))
        original=shell_info(faces)[1];partition=sum(shell_info(p)[1] for p in parts)
        if abs(original-partition)>1e-5:raise ValueError('convex partition volume differs from actual shell '+name)
        records.append({'node':name,'cells':len(parts),'original_volume':original,'partition_volume':partition})
        cells.extend((name+'::cell_'+str(i),p) for i,p in enumerate(parts))
    return cells,records

def contact(a,b,sat):
    def normals(f):
        n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);return n/np.linalg.norm(n,axis=1)[:,None]
    na,nb=normals(a),normals(b)
    for i,ta in enumerate(a):
        for k,tb in enumerate(b):
            if float(na[i]@nb[k])>-1+1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>sat.EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[v for v in range(3) if v!=drop]
            if sat.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])>sat.AREA_EPS:return True
    return False

def inspect(nodes,sat):
    errors=[];shells=[];contacts=[];ground=[]
    counts={SHELL:1,RIM:1,'grounded_longitudinal_skid_':2,'side_stiffener_':6,'solid_cosmetic_lug_':4}
    if len(nodes)!=14 or len(dict(nodes))!=14:errors.append('unexpected component inventory')
    for prefix,count in counts.items():
        if sum(n.startswith(prefix) for n,f in nodes)!=count:errors.append('wrong count '+prefix)
    for name,f in nodes:
        bad,volume=shell_info(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-9:errors.append('invalid shell '+name)
        if name.startswith('grounded_longitudinal_skid_'):
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in np.linspace(lo[0]+.1,hi[0]-.1,3):
                for y in (lo[1]+.04,hi[1]-.04):
                    values=c.heights(f,x,y);z=float(min(values)) if len(values) else None
                    ground.append({'skid':name,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded '+name)
    relations=[(RIM,SHELL)]+[(n,SHELL) for n,f in nodes if n.startswith(('grounded_longitudinal_skid_','side_stiffener_','solid_cosmetic_lug_'))]
    by_name=dict(nodes)
    for name,other in relations:
        touching=name in by_name and other in by_name and contact(by_name[name],by_name[other],sat)
        contacts.append({'node':name,'support':other,'touching':bool(touching)})
        if not touching:errors.append('disconnected '+name+' -> '+other)
    return {'passed':not errors,'errors':errors,'shells':shells,'contacts':contacts,'ground_samples':ground}

def run(nodes):
    sat=helper();result=inspect(nodes,sat);cells,partition=decompose(nodes);pair=sat.inspect(cells)
    if not pair['passed']:result['errors'].append('interpenetration or same-facing exterior overlap')
    negatives={}
    for key,name,delta,remove in [('missing_skid','grounded_longitudinal_skid_0',None,True),('raised_shell',SHELL,[0,0,.03],False),('raised_rim',RIM,[0,0,.03],False),('detached_stiffener','side_stiffener_1_0',[0,.04,0],False),('detached_lug','solid_cosmetic_lug_1_1.05',[0,.04,0],False)]:
        modified=[(n,f+np.array(delta) if n==name and delta else f) for n,f in nodes if not(remove and n==name)]
        negatives[key]=not inspect(modified,sat)['passed']
    duplicate=sat.inspect(cells+[('synthetic_duplicate',cells[-1][1].copy())])
    negatives['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    if not all(negatives.values()):result['errors'].append('negative observer failed')
    result.update(pairwise=pair,convex_partition=partition,negative_controls=negatives,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,
                  limitations=['Concave shell/rim partition into convex cells from their exported rectangular rings; volume equality checked, internal opposed cell contacts allowed. Not a general arbitrary-mesh self-intersection certificate.','All external pieces/partition pairs checked with convex SAT; finite ground/contact checks are not load/transport, structural, lifting or safety certification.'])
    result['passed']=not result['errors'];return result
if __name__=='__main__':sys.exit(c.cli(run))
