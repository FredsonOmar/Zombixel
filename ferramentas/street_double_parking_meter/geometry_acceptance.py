"""Complete finite acceptance of the double-meter export, separate from authoring."""
import copy,itertools,json,sys
from pathlib import Path
from unittest.mock import patch
import numpy as np

def accept(Q,audit,parts,normals):
    tol=Q.TOL;clip=Q.pods.clipper;B=Q.EXPECTED
    assert min(normals.values())>.9999
    lengths=[];tlengths=[]
    expected={'Mineral pad':([.38,.39,.37,1],0,.9),'Grey metal':([.27,.30,.31,1],.4,.65),'Muted blue paint':([.11,.20,.25,1],.35,.6),'Blank dark display':([.025,.035,.04,1],.1,.8)}
    def materials(doc):
        assignments={}
        for node in doc['nodes']:
            if 'mesh' not in node:continue
            name=node['name'];wanted='Mineral pad' if name=='Pad' else 'Grey metal' if name in ['Post','Crosshead','LeftControl','RightControl'] else 'Blank dark display' if name.endswith('Display') else 'Muted blue paint'
            prims=doc['meshes'][node['mesh']]['primitives'];assert len(prims)==1
            m=doc['materials'][prims[0]['material']];assert m['name']==wanted
            p=m['pbrMetallicRoughness'];c,metal,rough=expected[wanted]
            assert np.allclose(p['baseColorFactor'],c,atol=1e-5,rtol=0) and abs(p['metallicFactor']-metal)<1e-5 and abs(p['roughnessFactor']-rough)<1e-5
            assignments[name]=wanted
        assert len(assignments)==17
        return assignments
    assignments=materials(audit.doc)
    for mesh in audit.doc['meshes']:
        for prim in mesh['primitives']:
            n=np.asarray(audit.accessor(prim['attributes']['NORMAL'])[1],float);t=np.asarray(audit.accessor(prim['attributes']['TANGENT'])[1],float)
            ln=np.linalg.norm(n,axis=1);lt=np.linalg.norm(t[:,:3],axis=1)
            assert np.all(np.isfinite(n)) and np.all(np.isfinite(t)) and np.all(abs(ln-1)<1e-4) and np.all(abs(lt-1)<1e-4)
            lengths.extend(ln.tolist());tlengths.extend(lt.tolist())
    for name,tri in parts.items():
        edges={}
        for face in tri:
            v=[tuple(np.round(x,7)) for x in face]
            for a,b in zip(v,v[1:]+v[:1]):
                key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+(1 if a<b else -1)
        assert all(x==0 for x in edges.values()),(name,'oriented edges')
    def coplanar_boxes(A,D):
        alo,ahi=Q.pods.bounds(A);blo,bhi=Q.pods.bounds(D)
        for axis in range(3):
            keep=[i for i in range(3) if i!=axis];width=np.minimum(ahi[keep],bhi[keep])-np.maximum(alo[keep],blo[keep])
            for end in [0,1]:
                if abs([alo,ahi][end][axis]-[blo,bhi][end][axis])<=tol and np.all(width>tol):return True
        return False
    pair_checks=[]
    for a,b in itertools.combinations(parts,2):
        if not a.endswith('Control') and not b.endswith('Control'):assert not coplanar_boxes(parts[a],parts[b]),(a,b,'coplanar')
        else:assert not clip.same_facing_overlap(parts[a],parts[b]),(a,b,'curved coplanar')
        pair_checks.append([a,b])
    for name in ['Pad','LeftControl']:
        assert clip.same_facing_overlap(parts[name],parts[name])
        assert clip.same_facing_overlap(parts[name],parts[name]+[.002,0,0])
    # Nominal graph is derived from the fixed authored box bounds, not candidate.
    joints=[]
    boxes=[n for n in B if not n.endswith('Control')]
    for a,b in itertools.combinations(boxes,2):
        for axis in range(3):
            keep=[i for i in range(3) if i!=axis]
            width=np.minimum(B[a][1,keep],B[b][1,keep])-np.maximum(B[a][0,keep],B[b][0,keep])
            if np.all(width>tol):
                for sign in [-1,1]:
                    if abs(B[a][1 if sign>0 else 0,axis]-B[b][0 if sign>0 else 1,axis])<1e-12:joints.append((a,b,axis,sign,float(np.prod(width))))
    circle_area=16*.014**2*np.sin(2*np.pi/16)/2
    joints += [(side+'Bottom',side+'Control',2,1,float(circle_area)) for side in ['Left','Right']]
    required={frozenset([a,b]) for a,b in [('Pad','Post'),('Post','Crosshead')]+[(a,side+b) for side in ['Left','Right'] for a,b in [('Crosshead','Back'),('Crosshead','Bottom')]]}
    assert required.issubset({frozenset(j[:2]) for j in joints})
    def face(t,axis,plane,sign):return t[(np.max(abs(t[:,:,axis]-plane),axis=1)<tol)&(Q.pods.normals(t)[:,axis]*sign>.99999)]
    def contact(p,j):
        a,b,axis,sign,area=j
        if a not in p or b not in p:return False
        plane=Q.pods.bounds(p[a])[1 if sign>0 else 0][axis];other=Q.pods.bounds(p[b])[0 if sign>0 else 1][axis]
        if abs(plane-other)>tol:return False
        keep=[i for i in range(3) if i!=axis];fa=face(p[a],axis,plane,sign);fb=face(p[b],axis,other,-sign)
        if not len(fa) or not len(fb):return False
        coverage=sum(clip.projected_overlap(u[:,keep],v[:,keep]) for u in fa for v in fb)
        widths=np.maximum(0,np.minimum(B[a][1,keep],B[b][1,keep])-np.maximum(B[a][0,keep],B[b][0,keep]))
        at=max(1e-10,2*sum(widths)*tol)
        return abs(coverage-area)<=at
    controls=[];interfaces=[];face_removals=[]
    for j in joints:
        a,b,axis,sign,area=j;assert contact(parts,j),(a,b,'coverage')
        interfaces.append({'a':a,'b':b,'axis':axis,'direction':sign,'required_area_m2':area})
        for name in [a,b]:
            assert not contact({n:t for n,t in parts.items() if n!=name},j)
            controls.append([a,b,'removed',name])
        for d in [.002,-.002]:
            delta=np.zeros(3);delta[axis]=sign*d;changed=dict(parts);changed[b]=parts[b]+delta
            assert not contact(changed,j);controls.append([a,b,'normal_offset',d])
        keep=[i for i in range(3) if i!=axis];tangent=keep[0]
        shift=B[a][1,tangent]-B[b][0,tangent]-(min(B[a][1,tangent],B[b][1,tangent])-max(B[a][0,tangent],B[b][0,tangent]))*.25
        changed=dict(parts);d=np.zeros(3);d[tangent]=shift;changed[b]=parts[b]+d
        assert not contact(changed,j);controls.append([a,b,'partial_footprint'])
        # Remove only face triangles demonstrably contributing to nominal contact.
        plane=B[a][1 if sign>0 else 0,axis]
        for name,other,normal in [(a,b,sign),(b,a,-sign)]:
            tri=parts[name];ns=Q.pods.normals(tri);opposite=face(parts[other],axis,plane,-normal)
            indices=np.where((np.max(abs(tri[:,:,axis]-plane),axis=1)<tol)&(ns[:,axis]*normal>.99999))[0]
            for index in indices:
                overlap=sum(clip.projected_overlap(tri[index][:,keep],u[:,keep]) for u in opposite)
                if overlap<=max(1e-8,2*sum(B[name][1,keep]-B[name][0,keep])*tol):continue
                changed=dict(parts);changed[name]=np.delete(tri,index,axis=0)
                assert not contact(changed,j),(a,b,name,index,'missing contacting face accepted')
                face_removals.append([a,b,name,int(index)])
    # Every part must connect to pad through the demonstrated interface graph.
    reached={'Pad'}
    while True:
        updated=reached|{n for a,b,*_ in joints for n in [a,b] if a in reached or b in reached}
        if reached==updated:break
        reached=updated
    assert reached==set(parts)
    def datum(p):return 'Pad' in p and abs(Q.pods.bounds(p['Pad'])[0][1])<=tol
    assert datum(parts) and not datum({n:t+[0,.002,0] for n,t in parts.items()}) and not datum({n:t for n,t in parts.items() if n!='Pad'})
    def hit(p,o,d,L):
        hits=[(float(v),n) for n,t in p.items() for v in Q.pods.roof.ray_hits(t,np.array(o,float),np.array(d,float)) if 1e-8<v<=L]
        return min(hits) if hits else None
    rays=[]
    for side,cx in [('Left',-.2),('Right',.2)]:
        for x,y in itertools.product(np.linspace(cx-.08,cx+.08,5),np.linspace(1.38,1.56,5)):
            o=[float(x),float(y),.3];h=hit(parts,o,[0,0,-1],.5);assert h and h[1]==side+'Display' and abs(.3-h[0]-.075)<tol;rays.append(o)
        assert hit({n:t for n,t in parts.items() if n!=side+'Display'},[cx,1.47,.3],[0,0,-1],.5)[1]!=side+'Display'
        plug=np.array([[[cx-.05,1.42,.13],[cx+.05,1.42,.13],[cx,1.53,.13]]]);assert hit({**parts,'plug':plug},[cx,1.47,.3],[0,0,-1],.5)[1]=='plug'
        for x,y,want in [(cx,1.61,'Top'),(cx,1.32,'Control'),(cx-.11,1.47,'SideL'),(cx+.11,1.47,'SideR')]:
            assert hit(parts,[x,y,.3],[0,0,-1],.5)[1]==side+want
    free=[]
    for x,y in itertools.product([-.2,-.1,.1,.2],[.3,.7,1.1]):free.append([x,y,.3])
    for y in [1.36,1.45,1.55,1.62]:free.append([0,y,.3])
    for o in free:
        assert hit(parts,o,[0,0,-1],.6) is None,o
        x,y,z=o;block=np.array([[[x-.01,y-.01,0],[x+.01,y-.01,0],[x,y+.01,0]]]);assert hit({**parts,'blocker':block},o,[0,0,-1],.6)[1]=='blocker'
    for name in parts:
        changed=dict(parts);changed[name]=parts[name]+[.003,0,0]
        try:Q.check_geometry(changed)
        except AssertionError:controls.append([name,'recipe_offset'])
        else:raise AssertionError('incorrect position accepted')
    for label,mutate in [('slot',lambda d:d['meshes'][0]['primitives'][0].__setitem__('material',(d['meshes'][0]['primitives'][0]['material']+1)%len(d['materials']))),('color',lambda d:d['materials'][0]['pbrMetallicRoughness']['baseColorFactor'].__setitem__(0,.99)),('roughness',lambda d:d['materials'][0]['pbrMetallicRoughness'].__setitem__('roughnessFactor',.01))]:
        doc=copy.deepcopy(audit.doc);mutate(doc)
        try:materials(doc)
        except AssertionError:controls.append(['material',label])
        else:raise AssertionError('incorrect material accepted')
    # Exercise actual pipeline entry with identity reads; stop before all side effects.
    path=Path(Q.__file__).with_name('build_all.py');s=Q.load(path);here=path.parent
    claim,production=[json.loads((here/n).read_text(encoding='utf8')) for n in ['ownership.json','production.json']]
    original=Path.read_text;pipeline=[]
    class Reached(Exception):pass
    for label,a,valid in [('reserved',{**claim,'status':'reserved'},True),('published',{**claim,'status':'published_for_visual_review_not_engine_integrated'},True),('foreign_owner',{**claim,'owner':'foreign'},False),('foreign_token',{**claim,'token':'foreign'},False),('released',{**claim,'status':'released'},False)]:
        effects=[]
        def read(p,*args,**kw):return json.dumps(a) if p==here/'ownership.json' else json.dumps(production) if p==here/'production.json' else original(p,*args,**kw)
        def blocked(*args,**kw):effects.append('mkdir');raise Reached()
        with patch.object(Path,'read_text',read),patch.object(Path,'mkdir',blocked),patch.object(s,'run',side_effect=AssertionError('unexpected subprocess')),patch.object(sys,'argv',['build_all.py','--output',str(s.STAGING/'guard-no-write')]):
            try:s.main()
            except Reached:assert valid and effects==['mkdir']
            except RuntimeError:assert not valid and effects==[]
            else:raise AssertionError('pipeline did not reject mutation')
        pipeline.append({'case':label,'valid':valid,'effects_intercepted':effects})
    return {'interfaces':interfaces,'contact_face_removals':face_removals,'negative_controls':controls,'coplanar_pairs':pair_checks,'material_assignments':assignments,'original_normal_length_range':[min(lengths),max(lengths)],'original_tangent_length_range':[min(tlengths),max(tlengths)],'normal_winding_corners':sum(len(t)*3 for t in parts.values()),'display_first_hit_rays':rays,'free_segments_with_blockers':free,'pad_removed_wholelift_controls':True,'pipeline_lifecycle_cases':pipeline,'limitations':['Finite static segments and fixed artistic recipe only; not safety, electronics, payment, physics, collision or engine acceptance.','Direction-rounded floating point SAT and convex surface checks, not exact arithmetic certification.']}
