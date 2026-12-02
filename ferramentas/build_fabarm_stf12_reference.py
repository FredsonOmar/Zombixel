"""Locally authored Fabarm STF/12 Compact F.E. exterior game prop.

Run: python -B ferramentas/build_fabarm_stf12_reference.py
Only writes its own fabarm_stf12.glb and fabarm_stf12.asset.json.
No generative service, imported meshes, copied branding or photo textures.
The source-photo pixel plane is an ART coordinate system, not engineering
measurements. Depth, hidden side and small details are artistic estimates.
Stock is the folding-type skeletal stock shown EXTENDED in the supplied photo.
No moving mechanism, functional internals, manufacturing scale or through bore.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from build_ak47_classic import GLB, profile, tube, box, ccw, cross, sub, unit

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'assets/weapons'
REFERENCE = Path('C:/Users/Freds/Downloads/Referencias-3D/Armas/Fabarm-STF-12-Compact-FE')
IMAGE = REFERENCE / 'STF12-Compact-FE-oficial.png'
SCALE = 500.0


def xyz(x, y, z=0):
    return ((x-780)/SCALE, (240-y)/SCALE, z/SCALE)


def silhouette(model, name, points, width, material, bevel=2, z=0, parent=0):
    return profile(model, name, [xyz(x,y)[:2] for x,y in points], width/SCALE,
                   material, bevel/SCALE, z/SCALE, parent)


def block(model, name, x, y, z, sx, sy, sz, material, bevel=1, parent=0):
    p=xyz(x,y,z)
    return box(model,name,*p,sx/SCALE,sy/SCALE,sz/SCALE,material,bevel/SCALE,parent)


def cylinder(model, name, a, b, radius, material, sides=48, inner=0, parent=0):
    return tube(model,name,xyz(*a),xyz(*b),radius/SCALE,material,sides,inner/SCALE,parent)


def smooth_surface(model, name, faces, material, parent):
    """Area-weighted shared normals; caps are authored separately, not blended."""
    node=model.mesh(name,faces,material,parent)
    summed={}
    for face in faces:
        normal=cross(sub(face[1],face[0]),sub(face[2],face[0]))
        for point in face:
            key=tuple(round(v,9) for v in point)
            old=summed.get(key,(0,0,0))
            summed[key]=tuple(a+b for a,b in zip(old,normal))
    normals=[unit(summed[tuple(round(v,9) for v in point)]) for face in faces for point in face]
    prim=model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    prim['attributes']['NORMAL']=model.accessor(normals,'VEC3',3)
    return node


def loft_x(model,name,rows,material,parent,exponent=.55,count=48):
    """Smooth closed superellipse sections: (photo-x, center-y, half-height, half-depth)."""
    rings=[]
    for x,y,height,depth in rows:
        ring=[]
        for i in range(count):
            a=math.tau*i/count
            c,s=math.cos(a),math.sin(a)
            ring.append(xyz(x,y-height*math.copysign(abs(c)**exponent,c),
                            depth*math.copysign(abs(s)**exponent,s)))
        rings.append(ring)
    faces=[]
    for a,b in zip(rings,rings[1:]):
        for i in range(count):
            j=(i+1)%count
            faces.append([a[i],a[j],b[j],b[i]])
    smooth_surface(model,name,faces,material,parent)
    model.mesh(name+'_endcaps',[rings[0][::-1],rings[-1]],material,parent)


def loft_grip(model,material,parent):
    rows=[(233,516,592,23),(246,520,607,25),(263,526,602,26),
          (282,519,587,26),(300,508,578,25),(325,491,568,25),
          (351,478,556,25),(379,466,548,25),(396,460,552,26),
          (407,463,557,27),(414,478,550,24)]
    count=48; rings=[]
    for y,left,right,width in rows:
        ring=[]
        for i in range(count):
            a=-math.tau*i/count; c,s=math.cos(a),math.sin(a)
            ring.append(xyz((left+right)/2+(right-left)/2*math.copysign(abs(c)**.6,c),
                            y,width*math.copysign(abs(s)**.6,s)))
        rings.append(ring)
    faces=[]
    # Photo y grows downward, hence world-y rings descend; perimeter is clockwise.
    for a,b in zip(rings,rings[1:]):
        for i in range(count):
            j=(i+1)%count
            faces.append([a[i],b[i],b[j],a[j]])
    smooth_surface(model,'Rounded_pistol_grip',faces,material,parent)
    model.mesh('Pistol_grip_endcaps',[rings[0],rings[-1][::-1]],material,parent)


def rounded(points, radius=5, steps=4):
    """Quadratic rounding of a silhouette without changing its topology."""
    result=[]
    for i,p in enumerate(points):
        a,b=points[i-1],points[(i+1)%len(points)]
        da,db=math.dist(a,p),math.dist(b,p)
        r=min(radius,da*.25,db*.25)
        before=tuple(p[k]+(a[k]-p[k])*r/da for k in (0,1))
        after=tuple(p[k]+(b[k]-p[k])*r/db for k in (0,1))
        for j in range(steps+1):
            t=j/steps
            result.append(tuple((1-t)**2*before[k]+2*(1-t)*t*p[k]+t*t*after[k] for k in (0,1)))
    return result


def open_frame(model,name,outer,inner,center,width,material,parent,bevel=2):
    """True open polygonal frame, bevelled inside and out; no hole-covering cap.

    Both contours are star-shaped about center. Radial sampling includes every
    contour vertex angle, keeping hand-authored silhouette corners in the mesh.
    """
    outer=ccw([xyz(*p)[:2] for p in outer]); inner=ccw([xyz(*p)[:2] for p in inner])
    center=xyz(*center)[:2]; bevel/=SCALE; width/=SCALE
    def offset(poly,amount):
        out=[]
        for i,p in enumerate(poly):
            a=unit((*sub(p,poly[i-1]),0)); b=unit((*sub(poly[(i+1)%len(poly)],p),0))
            n1,n2=(-a[1],a[0]),(-b[1],b[0])
            f=amount/max(.35,1+n1[0]*n2[0]+n1[1]*n2[1])
            out.append((p[0]+(n1[0]+n2[0])*f,p[1]+(n1[1]+n2[1])*f))
        return out
    oi,ie=offset(outer,bevel),offset(inner,-bevel)
    # Quantized angle merging avoids effectively coincident radial faces.
    angles=sorted({round(math.atan2(p[1]-center[1],p[0]-center[0]),7) for poly in (outer,inner,oi,ie) for p in poly}
                  | {round(-math.pi+math.tau*i/72,7) for i in range(72)})
    def ray(poly,angle):
        d=(math.cos(angle),math.sin(angle)); hits=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            e=sub(b,a); ac=sub(a,center); den=d[0]*e[1]-d[1]*e[0]
            if abs(den)<1e-12:continue
            t=(ac[0]*e[1]-ac[1]*e[0])/den
            u=(ac[0]*d[1]-ac[1]*d[0])/den
            if t>0 and -.000001<=u<=1.000001:hits.append(t)
        if not hits:raise ValueError('Frame is not star-shaped around its opening')
        t=min(hits)
        return (center[0]+d[0]*t,center[1]+d[1]*t)
    contours=[]
    for z,op,ip in [(-width/2,oi,ie),(-width/2+bevel,outer,inner),
                    (width/2-bevel,outer,inner),(width/2,oi,ie)]:
        contours.append(([( *ray(op,a),z) for a in angles],[( *ray(ip,a),z) for a in angles]))
    faces=[]; count=len(angles)
    for (oa,ia),(ob,ib) in zip(contours,contours[1:]):
        for i in range(count):
            j=(i+1)%count
            faces.extend(([oa[i],oa[j],ob[j],ob[i]],[ia[i],ib[i],ib[j],ia[j]]))
    for k,(outer_ring,inner_ring) in enumerate((contours[0],contours[-1])):
        for i in range(count):
            j=(i+1)%count
            face=[outer_ring[i],outer_ring[j],inner_ring[j],inner_ring[i]]
            faces.append(face[::-1] if k==0 else face)
    # Smooth bevel normals, retaining actual negative space in both side views.
    smooth_surface(model,name,faces,material,parent)


def vented_shroud(model,metal,dark,parent):
    # Thin exterior skin with visible decorative slots and shallow backing.
    xs=[1348,1353,1362,1371,1377,1388,1394,1405,1411,1422,1428,1439,1445,1456,1462]
    holes=[(1371,1377),(1388,1394),(1405,1411),(1422,1428),(1439,1445)]
    n=64; faces=[]
    def point(x,i,r):
        a=math.tau*i/n
        return xyz(x,165-r*math.cos(a),r*math.sin(a))
    for x0,x1 in zip(xs,xs[1:]):
        for i in range(n):
            j=(i+1)%n
            slot=any(x0>=a and x1<=b for a,b in holes) and (8<=i<25 or 39<=i<56)
            if slot:continue
            # Alternating cosmetic front crenellations, no functional bore.
            if x0>=1456 and (i//4)%2==0:continue
            r0=22 if x0==1348 else 24
            r1=22 if x1==1348 else 24
            faces.append([point(x0,i,r0),point(x0,j,r0),point(x1,j,r1),point(x1,i,r1)])
    smooth_surface(model,'Slotted_muzzle_exterior_skin',faces,metal,parent)
    # Returns only at slot borders; backed by a closed dark cosmetic core.
    returns=[]
    for a,b in holes:
        for i0,i1 in ((8,25),(39,56)):
            for i in range(i0,i1):
                returns.extend(([point(a,i,24),point(a,i,20),point(a,i+1,20),point(a,i+1,24)],
                                [point(b,i,24),point(b,i+1,24),point(b,i+1,20),point(b,i,20)]))
            returns.extend(([point(a,i0,24),point(b,i0,24),point(b,i0,20),point(a,i0,20)],
                            [point(a,i1,24),point(a,i1,20),point(b,i1,20),point(b,i1,24)]))
    model.mesh('Shroud_slot_shallow_returns',returns,metal,parent)
    cylinder(model,'Closed_cosmetic_muzzle_core',(1348,165,0),(1455,165,0),20,dark,64,parent=parent)
    cylinder(model,'Front_shallow_muzzle_rim',(1454,165,0),(1456,165,0),22,metal,64,inner=15,parent=parent)
    cylinder(model,'Muzzle_recess_closed_back',(1453,165,0),(1453.5,165,0),15,dark,64,parent=parent)


def build():
    # Fingerprint references before any output; originals are read, never written.
    reference_hash=hashlib.sha256(IMAGE.read_bytes()).hexdigest()
    model=GLB(); model.doc['nodes'][0]['name']='Fabarm_STF12_Compact_FE_VisualOnly'
    groups={}
    for name in ('Stock','Receiver','Grip','TriggerGuard','ForeEnd','BarrelExterior','RailAndSights','Controls'):
        groups[name]=len(model.doc['nodes'])
        model.doc['nodes'].append({'name':name+'Module','children':[]})
        model.doc['nodes'][0]['children'].append(groups[name])
    tan=model.material('Flat_earth_receiver_and_stock',(.29,.247,.190),.12,.58)
    fore=model.material('Earth_moulded_polymer',(.245,.192,.125),0,.7)
    edge=model.material('Earth_raised_moulding',(.275,.219,.150),0,.64)
    metal=model.material('Graphite_exterior_metal',(.044,.047,.049),.64,.37)
    black=model.material('Black_polymer',(.027,.029,.031),.05,.72)
    rubber=model.material('Buttpad_matte_rubber',(.021,.022,.024),0,.92)
    dark=model.material('Cosmetic_recess_dark',(.007,.009,.010),.05,.7)
    grey=model.material('Control_edges',(.075,.080,.084),.62,.4)
    paint=model.material('Sight_marker',(.66,.52,.26),0,.6)

    g=groups['Stock']
    outer=rounded([(143,185),(386,178),(429,169),(471,151),(499,136),(514,138),
                   (515,231),(455,232),(400,246),(155,391),(145,392)],7,4)
    inner=rounded([(181,225),(329,219),(344,226),(343,240),(190,331),(177,320),(176,240)],10,4)
    open_frame(model,'Skeletal_stock_open_frame',outer,inner,(235,265),45,tan,g,3)
    silhouette(model,'Rubber_buttpad',rounded([(108,207),(118,189),(143,185),(154,389),(125,399),(113,390)],6,4),49,rubber,4,parent=g)
    for i in range(14):
        y=215+i*11.3
        silhouette(model,f'Buttpad_edge_texture_{i}',[(108+(y-215)*.028,y),(114+(y-215)*.028,y),(114+(y-215)*.028,y+3),(108+(y-215)*.028,y+3)],47,black,.5,parent=g)
    silhouette(model,'Folding_hinge_housing',[(512,138),(566,138),(591,232),(514,231)],47,black,3,parent=g)
    cylinder(model,'Visible_folding_hinge',(540,150,28),(540,220,28),10,metal,48,parent=g)
    for y in (167,201):
        block(model,'Hinge_external_lug_'+str(y),551,y,27,32,13,15,black,2,g)
    for sign in (-1,1):
        cylinder(model,f'Stock_mount_recess_{sign}',(373,207,sign*22.1),(373,207,sign*23),15,dark,48,parent=g)
        cylinder(model,f'Stock_mount_disc_{sign}',(373,207,sign*23),(373,207,sign*24),11,metal,40,parent=g)
        cylinder(model,f'Stock_mount_center_{sign}',(373,207,sign*24),(373,207,sign*24.8),3,grey,20,parent=g)
        for angle in (0,math.tau/3,math.tau*2/3):
            x=373+7*math.cos(angle); y=207+7*math.sin(angle)
            cylinder(model,f'Stock_mount_notch_{sign}_{angle:.2f}',(x,y,sign*24.2),(x,y,sign*24.9),2.4,dark,16,parent=g)

    g=groups['Receiver']
    silhouette(model,'Bevelled_earth_receiver',[(566,138),(635,130),(892,130),(911,139),(908,236),
                (877,240),(864,232),(753,231),(727,244),(599,235),(590,229)],51,tan,6,parent=g)
    block(model,'Receiver_bottom_seam',746,232,0,246,5,44,dark,1,g)
    # Only the photographed right side receives its visible exterior window.
    window=rounded([(756,139),(856,139),(870,148),(870,166),(859,177),(758,177),(746,167),(746,151)],9,5)
    silhouette(model,'Receiver_window_bevel',window,1.6,metal,.5,25.7,g)
    silhouette(model,'Receiver_shallow_window',rounded([(759,144),(853,144),(864,151),(864,164),(855,172),(760,172),(751,165),(751,153)],7,4),1.5,dark,.4,26.6,g)
    silhouette(model,'Window_exterior_inset_face',rounded([(766,150),(850,150),(862,157),(858,164),(765,166),(754,161)],5,3),.8,metal,.2,27.5,g)
    cylinder(model,'Window_cosmetic_handle',(858,158,28),(858,158,34),5,metal,32,parent=g)
    cylinder(model,'Receiver_round_control',(715,209,24),(715,209,32),10,metal,40,parent=groups['Controls'])
    cylinder(model,'Receiver_control_cap',(715,209,32),(715,209,33),6,grey,32,parent=groups['Controls'])
    for sign in (-1,1):
        for x,y in ((624,206),(892,219),(918,157),(1276,158)):
            cylinder(model,f'External_pin_{sign}_{x}',(x,y,sign*25),(x,y,sign*27),3.4,metal,24,parent=groups['Controls'])
            cylinder(model,f'External_pin_dimple_{sign}_{x}',(x,y,sign*27),(x,y,sign*27.3),1.3,dark,16,parent=groups['Controls'])

    g=groups['Grip']; loft_grip(model,fore,g)
    for sign in (-1,1):
        silhouette(model,f'Grip_panel_recess_{sign}',rounded([(529,294),(566,297),(571,305),(547,370),(536,377),(493,371),(491,365),(517,305)],6,4),1.5,fore,.5,sign*25.5,g)
        for i in range(6):
            y=312+i*11; x=511-i*6
            silhouette(model,f'Grip_moulded_rib_{sign}_{i}',[(x,y),(x+10,y),(x+8,y+4),(x-2,y+4)],2,edge,.7,sign*24.8,g)
    silhouette(model,'Grip_heel_moulding',[(462,397),(549,404),(556,409),(550,414),(469,406)],49,edge,1.5,parent=g)

    g=groups['TriggerGuard']
    outer=rounded([(596,234),(621,235),(684,233),(717,237),(710,249),(696,288),(689,296),(655,291),(616,272),(604,259)],7,4)
    inner=rounded([(620,241),(643,238),(678,240),(694,248),(691,269),(684,284),(659,283),(631,268),(618,254)],7,4)
    open_frame(model,'Open_trigger_guard',outer,inner,(659,263),29,metal,g,1.5)
    silhouette(model,'Curved_cosmetic_trigger',rounded([(635,238),(645,239),(638,248),(632,261),(634,272),(628,267),(626,254)],2,4),8,black,.2,parent=g)
    silhouette(model,'External_trigger_group_seam',[(603,233),(686,233),(681,237),(616,239)],32,black,1,parent=g)

    g=groups['ForeEnd']
    loft_x(model,'Rounded_sculpted_fore_end',[(902,216,30,26),(908,216,35,32),(923,215,36,34),
            (1097,215,36,34),(1114,210,41,35),(1228,212,40,35),(1248,213,39,31),(1261,216,33,26)],fore,g,.42)
    # Individual raised diagonal moulded ribs wrap lower side shoulders.
    for sign in (-1,1):
        silhouette(model,f'Fore_end_inset_panel_{sign}',rounded([(924,185),(1104,184),(1119,192),(1118,209),(926,210)],5,3),2,edge,.8,sign*33.5,g)
        for i in range(15):
            x=947+i*18
            silhouette(model,f'Fore_end_grasp_rib_{sign}_{i}',[(x+13,214),(x+19,214),(x+1,248),(x-5,248)],4,edge,1,sign*32.8,g)
        # Moulded oval and large external circular trim seen in the photo.
        silhouette(model,f'Fore_end_oval_inset_{sign}',rounded([(1142,178),(1172,179),(1181,190),(1175,205),(1143,205),(1132,197),(1131,187)],8,4),1.7,fore,.6,sign*35.2,g)
        silhouette(model,f'Fore_end_control_mount_{sign}',rounded([(1186,168),(1235,168),(1256,179),(1256,207),(1238,217),(1182,212),(1172,204),(1174,181)],7,4),9,black,2,sign*35.7,g)
        cylinder(model,f'Fore_end_round_trim_{sign}',(1218,190,sign*40),(1218,190,sign*43),22,grey,64,parent=g)
        cylinder(model,f'Fore_end_round_trim_inner_{sign}',(1218,190,sign*43),(1218,190,sign*44),18,metal,64,parent=g)
        for angle in (0,math.pi/2,math.pi,math.pi*1.5):
            x=1218+14*math.cos(angle); y=190+14*math.sin(angle)
            cylinder(model,f'Fore_end_trim_pin_{sign}_{angle:.2f}',(x,y,sign*44),(x,y,sign*44.8),2,dark,20,parent=g)
        block(model,f'Fore_end_trim_centerline_{sign}',1218,190,sign*44.6,26,2,1,dark,.3,g)
    silhouette(model,'Fore_end_hand_stop',rounded([(1111,249),(1144,253),(1162,255),(1161,274),(1153,278),(1138,274),(1127,260)],4,4),34,black,2,parent=g)
    block(model,'Fore_end_bottom_rail',1210,259,0,96,8,35,metal,1.5,g)
    for i in range(10):block(model,f'Lower_rail_lug_{i}',1167+i*9,265,0,5,7,39,metal,.7,g)

    g=groups['BarrelExterior']
    cylinder(model,'Visible_barrel_exterior',(901,163,0),(1356,163,0),18,metal,64,parent=g)
    cylinder(model,'Lower_closed_tube',(1241,218,0),(1429,218,0),20,metal,64,parent=g)
    cylinder(model,'Lower_front_rounded_cap',(1426,218,0),(1432,218,0),19,black,64,parent=g)
    for i,(a,b,r) in enumerate(((1256,1270,25),(1271,1285,24),(1291,1312,23),(1317,1336,22))):
        cylinder(model,f'Lower_exterior_collar_{i}',(a,218,0),(b,218,0),r,grey if i==2 else metal,48,parent=g)
    for x in (1274,1280,1318,1322):
        cylinder(model,f'Collar_rim_{x}',(x,218,0),(x+2,218,0),24,black,48,parent=g)
    cylinder(model,'Barrel_shoulder',(1287,163,0),(1304,163,0),21,metal,64,parent=g)
    vented_shroud(model,metal,dark,g)
    # External tan ventilated cover. Slots are shallow cosmetic recesses,
    # not an inferred mechanism behind the single side photograph.
    loft_x(model,'Rounded_upper_cover',[(908,149,15,23),(915,149,18,25),(1274,149,17,25),(1290,149,14,22)],tan,g,.35)
    for sign in (-1,1):
        for i,x in enumerate([936,952,968,984,1000,1224,1240,1256]):
            silhouette(model,f'Upper_cover_vent_recess_{sign}_{i}',rounded([(x+9,139),(x+13,140),(x+3,158),(x-1,157)],1.4,3),1, dark,.25,sign*25.1,g)
    block(model,'Cover_lower_shadow_line',1095,168,0,373,5,43,dark,.6,g)

    g=groups['RailAndSights']
    block(model,'Long_top_rail_spine',955,125,0,625,12,34,metal,1.5,g)
    block(model,'Rail_neck',955,132,0,621,6,24,black,.8,g)
    for i in range(38):
        x=653+i*16
        block(model,f'Top_rail_cross_lug_{i:02}',x,116,0,9,7,39,metal,.9,g)
    block(model,'Rear_sight_pedestal',706,112,0,153,10,43,metal,1.5,g)
    silhouette(model,'Rear_sight_profile',rounded([(692,113),(696,94),(708,80),(723,77),(735,84),(749,94),(779,98),(782,114)],4,3),18,metal,2,parent=g)
    for sign in (-1,1):
        cylinder(model,f'Rear_sight_adjustment_{sign}',(718,98,sign*9),(718,98,sign*13),9,grey,40,parent=g)
        cylinder(model,f'Rear_adjustment_recess_{sign}',(718,98,sign*13),(718,98,sign*14),6,dark,32,parent=g)
        cylinder(model,f'Rear_sight_base_pin_{sign}',(654,115,sign*21),(654,115,sign*24),10,grey,40,parent=g)
        cylinder(model,f'Rear_sight_base_pin_center_{sign}',(654,115,sign*24),(654,115,sign*25),4,black,24,parent=g)
    block(model,'Front_sight_base',1195,116,0,53,8,43,black,1.5,g)
    for sign in (-1,1):
        silhouette(model,f'Front_sight_guard_ear_{sign}',rounded([(1170,115),(1175,95),(1182,92),(1202,92),(1217,107),(1217,118)],3,3),6,metal,1,sign*16,g)
        cylinder(model,f'Front_sight_pin_{sign}',(1190,115,sign*19),(1190,115,sign*20),5,grey,32,parent=g)
    block(model,'Front_sight_center_post',1191,105,0,7,20,5,metal,1,g)
    block(model,'Front_sight_marker',1187,98,0,1,6,4,paint,.3,g)

    DEST.mkdir(parents=True,exist_ok=True)
    payload=model.save(DEST/'fabarm_stf12.glb')
    from asset_preview_server import validate_glb
    validated_meshes=validate_glb(payload)
    if validated_meshes!=len(model.doc['meshes']):raise ValueError('GLB mesh inventory mismatch')
    if hashlib.sha256(IMAGE.read_bytes()).hexdigest()!=reference_hash:raise RuntimeError('Reference changed during authoring')
    report={
        'id':'fabarm-stf12','label':'Fabarm STF/12 Compact F.E. · estudo autoral','revision':1,
        'status':'awaiting_visual_approval','file':'assets/weapons/fabarm_stf12.glb',
        'recipe':'ferramentas/build_fabarm_stf12_reference.py',
        'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'helper':'ferramentas/build_ak47_classic.py',
        'helper_sha256':hashlib.sha256((ROOT/'ferramentas/build_ak47_classic.py').read_bytes()).hexdigest(),
        'source':'Local explicitly authored exterior geometry in Python; no generative AI service or imported mesh',
        'reference_images':[{'path':str(IMAGE),'sha256':reference_hash,'view':'Official single side profile; inspected before authoring'}],
        'source_notes':{'path':str(REFERENCE/'FONTES.txt'),'sha256':hashlib.sha256((REFERENCE/'FONTES.txt').read_bytes()).hexdigest()},
        'units':'Arbitrary art units; silhouette coordinates estimated from reference pixels; depth artist-estimated',
        'branding':'No logos, serial numbers, trademarks, lettering or copied texture pixels',
        'runtime_integrated':False,'stock_pose':'Extended folding-type skeletal stock; unrigged',
        'meshes':len(model.doc['meshes']),'triangles':model.triangles,'modules':list(groups),
        'sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload),
        'validation':{'asset_preview_server.validate_glb':validated_meshes,'reference_unchanged':True},
        'limitations':['Nonfunctional exterior game prop, not a mechanically accurate replica',
                      'Single side reference; hidden side and depth are approximate',
                      'Exact catalog barrel-length variant is not identified by the source photo',
                      'Stock hinge is decorative and extended; no folding animation or rig',
                      'Muzzle and other recesses are shallow and closed; no functional internal geometry',
                      'No gameplay integration, physics, icon, collision, LODs or user visual approval']}
    (DEST/'fabarm_stf12.asset.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
    return report


if __name__=='__main__':
    build()
