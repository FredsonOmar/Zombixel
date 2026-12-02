"""Finite full-slice checks complementing the preserved partial hydrant audit."""
import copy,itertools
import numpy as np

# Distinct dimensionless attribute tolerance, used in earlier resource gates;
# do not compare unit-vector magnitude to a length measured in metres.
ATTRIBUTE_LENGTH_TOLERANCE=1e-4

def clipped_polygon(subject,clipper,edge_inset=0.):
    subject=np.asarray(subject,float);clipper=np.asarray(clipper,float)
    signed=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(clipper,np.roll(clipper,-1,axis=0)))
    if signed<0:clipper=clipper[::-1]
    for a,b in zip(clipper,np.roll(clipper,-1,axis=0)):
        if not len(subject):break
        e=b-a;L=np.linalg.norm(e);out=[]
        if L<1e-12:continue
        def distance(p):return (e[0]*(p-a)[1]-e[1]*(p-a)[0])/L-edge_inset
        for p,q in zip(subject,np.roll(subject,-1,axis=0)):
            dp,dq=distance(p),distance(q);ip,iq=dp>=-1e-12,dq>=-1e-12
            if ip:out.append(p)
            if ip!=iq:out.append(p+(q-p)*dp/(dp-dq))
        subject=np.asarray(out)
    return subject

def coplanar(Q,A,B):
    na,nb=Q.pods.normals(A),Q.pods.normals(B);hits=[]
    for i,t in enumerate(A):
        for j in np.where(nb@na[i]>1-1e-8)[0]:
            if np.max(abs((B[j]-t[0])@na[i]))>Q.TOL:continue
            keep=[k for k in range(3) if k!=int(np.argmax(abs(na[i])))];a=t[:,keep];b=B[j][:,keep]
            # Erode both boundaries in positional units. Adjacent shared edges
            # and narrow FLOAT residuals do not become area-wide exceptions.
            x=clipped_polygon(a,b,Q.TOL);x=clipped_polygon(x,a,Q.TOL)
            if len(x)>=3 and Q.clip.projected_overlap(x,x)>1e-14:
                hits.append({'a_triangle':i,'b_triangle':int(j),'projected_inset_area_m2':Q.clip.projected_overlap(x,x)})
    return hits

def nominal_shape(Q,parts):
    expected,_=Q.recipe()
    assert set(parts)==set(expected),'exact semantic inventory'
    for name,nominal in expected.items():
        actual=np.unique(np.round(parts[name].reshape(-1,3),7),axis=0)
        assert len(actual)==len(nominal),(name,'vertex count')
        D=np.linalg.norm(actual[:,None,:]-nominal[None,:,:],axis=2)
        assert np.max(D.min(0))<=Q.TOL and np.max(D.min(1))<=Q.TOL,(name,'independent nominal vertex mismatch')

def material_check(doc):
    contract={'mineral':([.34,.35,.33,1],0.,.9),'red':([.25,.035,.035,1],.65,.58),'dark':([.075,.085,.09,1],.55,.65)}
    assert len(doc['materials'])==3 and not doc.get('images') and not doc.get('textures')
    found={}
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        name=node['name'];want='mineral' if name=='Pad' else 'dark' if name.endswith('Plug') else 'red'
        ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
        mat=doc['materials'][ps[0]['material']];assert mat['name']==want
        p=mat['pbrMetallicRoughness'];color,metal,rough=contract[want]
        assert np.allclose(p['baseColorFactor'],color,atol=1e-5,rtol=0)
        assert abs(p['metallicFactor']-metal)<1e-5 and abs(p['roughnessFactor']-rough)<1e-5
        assert not any('Texture' in k for k in p),name
        found[name]=want
    assert len(found)==10
    return found

def first_hit(Q,parts,origin,direction,length):
    o=np.asarray(origin,float);d=np.asarray(direction,float)
    hits=[(float(distance),n) for n,t in parts.items() for distance in Q.pods.roof.ray_hits(t,o,d) if 1e-8<distance<=length]
    return min(hits) if hits else None

def expect_first(Q,parts,origin,direction,length,name,distance):
    h=first_hit(Q,parts,origin,direction,length)
    return h is not None and h[1]==name and abs(h[0]-distance)<=Q.TOL

def accept(Q,audit,parts,normal_min):
    nominal_shape(Q,parts);assert min(normal_min.values())>1-1e-6
    attributes=[]
    def attribute_ok(value):
        return bool(np.all(np.isfinite(value)) and np.all(abs(np.linalg.norm(value[:,:3],axis=1)-1)<=ATTRIBUTE_LENGTH_TOLERANCE))
    for mesh in audit.doc['meshes']:
        for prim in mesh['primitives']:
            for attr in ['NORMAL','TANGENT']:
                value=np.asarray(audit.accessor(prim['attributes'][attr])[1],float);assert attribute_ok(value),(mesh.get('name'),attr)
                assert not attribute_ok(value*np.array([2.,2.,2.]+([1.] if value.shape[1]==4 else [])))
                bad=value.copy();bad[0,0]=np.nan;assert not attribute_ok(bad)
                attributes.append({'mesh':mesh.get('name'),'attribute':attr,'maximum_length_error':float(np.max(abs(np.linalg.norm(value[:,:3],axis=1)-1))),'unit_length_tolerance_dimensionless':ATTRIBUTE_LENGTH_TOLERANCE})
    assignments=material_check(audit.doc);material_controls=[]
    for mi,mat in enumerate(audit.doc['materials']):
        for field in ['baseColorFactor','roughnessFactor','metallicFactor']:
            doc=copy.deepcopy(audit.doc);p=doc['materials'][mi]['pbrMetallicRoughness']
            if field=='baseColorFactor':p[field]=[.99,.99,.99,1]
            else:p[field]=.99
            try:material_check(doc)
            except AssertionError:material_controls.append([mat['name'],field])
            else:raise AssertionError('material mutation accepted')
    for node in audit.doc['nodes']:
        if 'mesh' not in node:continue
        doc=copy.deepcopy(audit.doc);p=doc['meshes'][node['mesh']]['primitives'][0];p['material']=(p['material']+1)%3
        try:material_check(doc)
        except AssertionError:material_controls.append([node['name'],'consumed_material_slot'])
        else:raise AssertionError('wrong consumed material accepted')
    pairs=[]
    for a,b in itertools.combinations(sorted(parts),2):
        bad=coplanar(Q,parts[a],parts[b]);assert not bad,(a,b,bad[:2]);pairs.append([a,b])
    pair_controls=[]
    for name in ['Pad','HexBarrel','FrontNeck']:
        a=parts[name];assert coplanar(Q,a,a);assert Q.pods.sat(Q.pods.shape(a),Q.pods.shape(a))>Q.TOL
        # Tangential offset on a planar face retains substantial real overlap.
        face=a[0];n=Q.pods.normals(a[:1])[0];v=face[1]-face[0];v/=np.linalg.norm(v)
        shifted=a+v*.005;assert coplanar(Q,a,shifted);assert Q.pods.sat(Q.pods.shape(a),Q.pods.shape(shifted))>Q.TOL
        assert not coplanar(Q,a,a+np.array([5.,5.,5.]))
        pair_controls.extend([[name,'duplicate'],[name,'partial'],[name,'separated']])
    # Every designated interface is mandatory; graph connectivity alone is not
    # substituted for the full fixed-footprint tests in Q.verify().
    _,joints=Q.recipe();reached={'Pad'}
    while True:
        update=reached|{x for a,b,*_ in joints for x in [a,b] if a in reached or b in reached}
        if update==reached:break
        reached=update
    assert reached==set(parts)
    def datum(p):return 'Pad' in p and abs(Q.pods.bounds(p['Pad'])[0][1])<=Q.TOL
    assert datum(parts)
    assert not datum({k:t for k,t in parts.items() if k!='Pad'})
    for sign in [-1,1]:assert not datum({k:t+[0,sign*.002,0] for k,t in parts.items()})
    shape_controls=[]
    for name,t in parts.items():
        center=t.reshape(-1,3).mean(0)
        variants={'offset':t+[.003,0,0],'scale':(t-center)*1.01+center}
        if name!='Pad':
            angle=.13;c,s=np.cos(angle),np.sin(angle);rotation=np.array([[c,0,-s],[0,1,0],[s,0,c]])
            variants['axis_or_polygon_rotation']=(t-center)@rotation.T+center
        for label,changed_tri in variants.items():
            changed={**parts,name:changed_tri}
            try:nominal_shape(Q,changed)
            except AssertionError:shape_controls.append([name,label])
            else:raise AssertionError((name,label,'bad shape accepted'))
    closed_rays=[];ray_controls=[]
    # Actual plug end caps and top cap are closed planar cosmetic surfaces,
    # no openings, fluid passage or hidden pipe model is implied.
    cap_targets=[]
    for label,theta in [('Front',-np.pi/2),('Right',np.pi/6),('Left',5*np.pi/6)]:
        axis=np.array([np.cos(theta),np.sin(theta),0.]);point=axis*(.18*np.cos(np.pi/6)+.165)+[0,0,.65]
        cap_targets.append((label+'Plug',Q.world(point),Q.world(axis),.075))
    cap_targets.append(('ClosedTopCap',Q.world([0,0,1.03]),Q.world([0,0,1]),.13))
    for name,p,n,radius in cap_targets:
        ref=np.array([0.,1.,0.]) if abs(n[1])<.9 else np.array([1.,0.,0.]);u=np.cross(ref,n);u/=np.linalg.norm(u);v=np.cross(n,u)
        for i,j in itertools.product([-.3,0,.3],repeat=2):
            o=p+u*(i*radius)+v*(j*radius)+n*.2
            assert expect_first(Q,parts,o,-n,.25,name,.2),(name,o)
            assert not expect_first(Q,{k:t for k,t in parts.items() if k!=name},o,-n,.25,name,.2)
            closed_rays.append({'piece':name,'origin':o.tolist(),'direction':(-n).tolist(),'distance_m':.2})
            ray_controls.append([name,'removed',i,j])
    free=[]
    # Short vertical segments below the outward portion of each closed nozzle.
    for theta in [-np.pi/2,np.pi/6,5*np.pi/6]:
        n=np.array([np.cos(theta),np.sin(theta),0.]);xy=n*(.18*np.cos(np.pi/6)+.12)
        tangent=np.array([-n[1],n[0],0.])
        for offset in [-.02,0,.02]:
            o=Q.world(xy+tangent*offset+[0,0,.50]);free.append((o,np.array([0.,-1.,0.]),.40))
    # Horizontal outward gaps between the three nozzle directions, full radial
    # segment outside barrel (not a claim of a swept human clearance).
    for theta in [-np.pi/6,np.pi/2,7*np.pi/6]:
        n=Q.world([np.cos(theta),np.sin(theta),0.]);o=Q.world([0,0,.65])+n*.22;free.append((o,n,.18))
    free_receipts=[]
    for o,d,L in free:
        assert first_hit(Q,parts,o,d,L) is None,('blocked declared free segment',o,d)
        ref=np.array([0.,1.,0.]) if abs(d[1])<.9 else np.array([1.,0.,0.]);u=np.cross(ref,d);u/=np.linalg.norm(u);v=np.cross(d,u);p=o+d*(L/2)
        blocker=np.array([[p-u*.02-v*.02,p+u*.02-v*.02,p+v*.04]])
        assert first_hit(Q,{**parts,'synthetic_blocker':blocker},o,d,L)[1]=='synthetic_blocker'
        free_receipts.append({'origin':o.tolist(),'direction':d.tolist(),'length_m':L,'blocker_detected':True})
    return {'all_parts_connected_to_pad':sorted(reached),'coplanar_pairs':pairs,'pair_negative_controls':pair_controls,'attributes_original':attributes,'normal_winding_corners':sum(len(t)*3 for t in parts.values()),'material_assignments':assignments,'material_negative_controls':material_controls,'shape_negative_controls':shape_controls,'closed_end_first_hit_rays':closed_rays,'closed_end_removed_controls':ray_controls,'free_segments':free_receipts,'absolute_pad_removed_lifted_buried_controls':True,'limitations':['Finite static resource geometry only, not hydraulic/mechanical operation, safety, load, engine, collision or human aesthetic acceptance.','Outlets and plugs are closed solids, no pipe openings or functional interiors.','Nominal artistic dimensions are revisable, not engineering specifications.']}
