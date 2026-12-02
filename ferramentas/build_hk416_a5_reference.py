"""HK416 A5 photo-specific exterior study, explicitly authored locally.

Run: python -B ferramentas/build_hk416_a5_reference.py
Photo coordinates below refer to the supplied 1270 x 507 inspection view.
They are arbitrary ART units, not manufacturing dimensions. Only the pictured
11in A5 is studied; the gameplay barrel variant has not been selected.
No generators/services, imported meshes, branding, photo textures or internals.
The original local helper modules are imported read-only; their build() is NOT run.
"""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from build_ak47_classic import GLB,profile,box,tube,unit,sub,cross,ccw
from build_fabarm_stf12_reference import rounded,smooth_surface
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'assets/weapons'
REF=Path('C:/Users/Freds/Downloads/Referencias-3D/Armas/Heckler-Koch-HK416-A5')
IMAGE=REF/'HK416-A5-11in-oficial.png'
SCALE=500.0

def xyz(x,y,z=0):return ((x-635)/SCALE,(250-y)/SCALE,z/SCALE)

def shape(m,name,points,width,mat,bevel=2,z=0,parent=0):
    # Small rounded concave corners must not be over-offset into self intersections.
    bevel=min(bevel,width*.40,min(math.dist(a,b) for a,b in zip(points,points[1:]+points[:1]))*.40)
    return profile(m,name,[xyz(x,y)[:2] for x,y in points],width/SCALE,mat,bevel/SCALE,z/SCALE,parent)

def block(m,name,x,y,z,sx,sy,sz,mat,bevel=1,parent=0):
    bevel=min(bevel,min(sx,sy,sz)*.4)
    return box(m,name,*xyz(x,y,z),sx/SCALE,sy/SCALE,sz/SCALE,mat,bevel/SCALE,parent)

def cyl(m,name,a,b,r,mat,sides=48,inner=0,parent=0):
    return tube(m,name,xyz(*a),xyz(*b),r/SCALE,mat,sides,inner/SCALE,parent)

def loft(m,name,rows,mat,parent,axis='x',exp=.65,n=48):
    """Rounded superellipse shell: rows (longitudinal,center,halfspan,halfdepth)."""
    rings=[]
    for coord,center,span,depth in rows:
        ring=[]
        for i in range(n):
            a=math.tau*i/n;c=math.cos(a);s=math.sin(a)
            h=span*math.copysign(abs(c)**exp,c);z=depth*math.copysign(abs(s)**exp,s)
            ring.append(xyz(coord,center-h,z) if axis=='x' else xyz(center+h,coord,z))
        rings.append(ring)
    faces=[]
    for a,b in zip(rings,rings[1:]):
        for i in range(n):
            j=(i+1)%n
            faces.append([a[i],a[j],b[j],b[i]])
    smooth_surface(m,name,faces,mat,parent)
    # Fan each convex cap about its actual center (no nearly collinear fan slivers).
    faces=[]
    for end,ring in enumerate((rings[0],rings[-1])):
        center=tuple(sum(p[k] for p in ring)/n for k in range(3))
        for i in range(n):
            f=[center,ring[i],ring[(i+1)%n]]
            faces.append(f[::-1] if end==0 else f)
    m.mesh(name+'_caps',faces,mat,parent)

def frame(m,name,outer,inner,center,width,mat,parent,z=0,bevel=1):
    """Actual open side-plane frame with bevelled hole; no polygon across hole."""
    outer=ccw([xyz(*p)[:2] for p in outer]);inner=ccw([xyz(*p)[:2] for p in inner]);center=xyz(*center)[:2]
    def inset(poly,amount):
        result=[]
        for i,p in enumerate(poly):
            a=unit((*sub(p,poly[i-1]),0));b=unit((*sub(poly[(i+1)%len(poly)],p),0))
            n1,n2=(-a[1],a[0]),(-b[1],b[0]);f=amount/max(.35,1+n1[0]*n2[0]+n1[1]*n2[1])
            result.append((p[0]+(n1[0]+n2[0])*f,p[1]+(n1[1]+n2[1])*f))
        return result
    oi,ie=inset(outer,bevel/SCALE),inset(inner,-bevel/SCALE)
    angles=sorted({round(math.atan2(p[1]-center[1],p[0]-center[0]),6) for poly in (outer,inner,oi,ie) for p in poly}|{round(math.tau*i/64-math.pi,6) for i in range(64)})
    def ray(poly,a):
        d=(math.cos(a),math.sin(a));hits=[]
        for p,q in zip(poly,poly[1:]+poly[:1]):
            e=sub(q,p);pc=sub(p,center);den=d[0]*e[1]-d[1]*e[0]
            if abs(den)<1e-12:continue
            t=(pc[0]*e[1]-pc[1]*e[0])/den;u=(pc[0]*d[1]-pc[1]*d[0])/den
            if t>0 and -1e-6<=u<=1.000001:hits.append(t)
        if not hits:raise ValueError('Frame contour must be star shaped: '+name)
        t=min(hits);return center[0]+d[0]*t,center[1]+d[1]*t
    rings=[]
    for depth,op,ip in ((z-width/2,oi,ie),(z-width/2+bevel,outer,inner),(z+width/2-bevel,outer,inner),(z+width/2,oi,ie)):
        rings.append(([(*ray(op,a),depth/SCALE) for a in angles],[(*ray(ip,a),depth/SCALE) for a in angles]))
    faces=[];n=len(angles)
    for (oa,ia),(ob,ib) in zip(rings,rings[1:]):
        for i in range(n):
            j=(i+1)%n;faces.extend(([oa[i],oa[j],ob[j],ob[i]],[ia[i],ib[i],ib[j],ia[j]]))
    for k,(o,inn) in enumerate((rings[0],rings[-1])):
        for i in range(n):
            j=(i+1)%n;f=[o[i],o[j],inn[j],inn[i]];faces.append(f[::-1] if k==0 else f)
    smooth_surface(m,name,faces,mat,parent)

def capsule(x,y,w,h):
    # Exact semicircular ends, no duplicate junction vertices.
    r=h/2;result=[]
    for cx,start in ((x+w/2-r,-math.pi/2),(x-w/2+r,math.pi/2)):
        for i in range(13):
            a=start+math.pi*i/12;result.append((cx+r*math.cos(a),y+r*math.sin(a)))
    return result

def build():
    source_hash=hashlib.sha256(IMAGE.read_bytes()).hexdigest()
    m=GLB();m.doc['nodes'][0]['name']='HK416_A5_Pictured11in_ExteriorStudy'
    groups={}
    for name in ('Stock','Receiver','Handguard','Magazine','Grip','TriggerGuard','BarrelExterior','Sights','Controls'):
        groups[name]=len(m.doc['nodes']);m.doc['nodes'].append({'name':name+'Module','children':[]});m.doc['nodes'][0]['children'].append(groups[name])
    metal=m.material('Graphite_anodized_exterior',(.037,.042,.047),.55,.42)
    edge=m.material('Satin_edge_metal',(.055,.061,.067),.62,.38)
    polymer=m.material('Charcoal_moulded_polymer',(.028,.031,.034),.02,.72)
    gripmat=m.material('Grip_microtexture_matte',(.043,.046,.048),0,.94)
    dark=m.material('Closed_cosmetic_recess',(.009,.012,.015),.08,.76)
    rubber=m.material('Buttpad_rubber',(.018,.021,.024),0,.92)
    rib=m.material('Raised_polymer_mouldings',(.042,.046,.050),.03,.7)

    # Upper receiver: photographed dome and near-continuous flat-top line.
    g=groups['Receiver']
    loft(m,'Rounded_upper_receiver',[(546,137,33,23),(556,137,38,28),(838,137,38,28),(864,141,32,26),(878,146,25,23)],metal,g,exp=.48)
    shape(m,'Lower_receiver_A5_outline',rounded([(553,171),(645,169),(663,180),(844,178),(879,184),(879,210),(850,220),(835,238),(786,237),(779,229),(693,229),(692,282),(676,290),(573,270),(568,255),(568,202),(553,197)],3,3),48,metal,3,parent=g)
    shape(m,'Upper_lower_receiver_join',[(552,165),(852,165),(873,174),(866,189),(661,188),(641,176),(552,183)],45,metal,2,parent=g)
    shape(m,'Flared_magazine_well_front',[(569,190),(640,185),(644,273),(678,282),(672,291),(570,272)],50,edge,2,parent=g)
    shape(m,'Magazine_well_lower_lip',[(568,260),(688,282),(687,292),(569,271)],53,metal,2,parent=g)
    # Rear upper junction and buffer extension are visible, not a generic stock neck.
    cyl(m,'Rear_receiver_end_ring',(873,148,0),(887,148,0),28,metal,parent=g)
    cyl(m,'Receiver_endplate',(883,148,0),(890,148,0),29,dark,parent=g)
    cyl(m,'Exposed_stock_extension',(888,144,0),(957,144,0),21,metal,parent=groups['Stock'])
    for x in (897,902,937):cyl(m,'Extension_collar_'+str(x),(x,144,0),(x+4,144,0),23,edge,parent=groups['Stock'])

    g=groups['Stock']
    loft(m,'Stock_rounded_cheekpiece',[(941,142,18,27),(948,140,23,30),(1228,139,22,30),(1240,143,20,27)],polymer,g,exp=.38)
    outer=rounded([(953,153),(1239,153),(1221,325),(1156,325),(1007,232),(979,232),(970,193)],5,4)
    inner=rounded([(1113,194),(1191,194),(1190,208),(1114,208)],3,4)
    frame(m,'Stock_web_with_real_sling_slot',outer,inner,(1150,201),47,polymer,g,bevel=2)
    shape(m,'Stock_adjustment_latch',rounded([(977,211),(1036,211),(1051,230),(1043,237),(978,234)],3,3),32,dark,2,parent=g)
    shape(m,'Buttpad_contoured_edge',rounded([(1237,118),(1250,120),(1257,139),(1234,324),(1221,327),(1224,299),(1241,143)],3,3),60,rubber,2,parent=g)
    for i in range(14):
        y=135+i*13;x=1248-(y-135)*.115
        block(m,f'Buttpad_wrap_rib_{i}',x,y,0,7,4,61,polymer,.8,g)
    for sign in (-1,1):
        z=sign*24
        inset_outer=rounded([(1023,178),(1215,173),(1197,309),(1162,311)],4,4)
        frame(m,f'Stock_lower_inset_{sign}',inset_outer,inner,(1150,201),1.6,dark,g,z,.25)
        # Distinct swept diagonal ribbed brace visible on photographed stock.
        shape(m,f'Stock_diagonal_brace_{sign}',rounded([(1006,165),(1032,166),(1181,309),(1155,309)],4,4),3,rib,1,sign*25,g)
        for i in range(16):
            x=1017+i*8.6;y=177+i*8.2
            shape(m,f'Stock_brace_grasp_rib_{sign}_{i}',[(x,y),(x+25,y+1),(x+28,y+4),(x+3,y+3)],2,polymer,.4,sign*27,g)
        for i in range(4):
            y=220+i*23;left=1066+i*23;right=1208-i*3
            shape(m,f'Stock_horizontal_moulding_{sign}_{i}',[(left,y),(right,y),(right-1,y+3),(left+3,y+3)],2,rib,.6,sign*25,g)
        for x in (1085,1181):shape(m,f'Stock_shallow_slot_{sign}_{x}',capsule(x,175,30,5),1.2,dark,.4,sign*26,g)
        cyl(m,f'Stock_side_mount_{sign}',(989,203,sign*22),(989,203,sign*26),10,edge,parent=g)
        cyl(m,f'Stock_side_mount_center_{sign}',(989,203,sign*26),(989,203,sign*26.8),5,dark,parent=g)

    # Rounded grip leans backward exactly as in this photo; not the magazine slope.
    g=groups['Grip']
    loft(m,'Rounded_pistol_grip',[(225,821,25,23),(239,820,29,25),(256,825,32,27),(284,839,33,27),(322,854,35,27),(362,867,37,27),(397,879,41,28),(411,878,44,27)],polymer,g,axis='y',exp=.55)
    shape(m,'Grip_heel_cap',rounded([(832,402),(918,400),(924,414),(916,419),(834,418),(829,412)],3,3),56,polymer,2,parent=g)
    for sign in (-1,1):
        panel=rounded([(816,258),(840,268),(861,298),(894,382),(890,392),(859,393),(845,383),(818,299),(811,275)],6,4)
        shape(m,f'Grip_inset_textured_panel_{sign}',panel,2,gripmat,.65,sign*27,g)
        # Fine sculpted stipple dots bounded to the panel, no random texture image.
        for row in range(17):
            y=280+row*6;x=824+row*2.5
            for col in range(4):
                xx=x+col*5
                cyl(m,f'Grip_stipple_{sign}_{row}_{col}',(xx,y,sign*28),(xx,y,sign*28.35),.7,rib,8,parent=g)
        block(m,f'Grip_base_recess_{sign}',871,407,sign*28,19,4,1,dark,.5,g)

    # Curved polymer magazine: widening heel and sloping diagonal panel structure.
    g=groups['Magazine']
    loft(m,'Curved_polymer_magazine',[(276,630,54,23),(294,627,55,25),(329,621,56,25),(365,613,56,25),(403,603,57,25),(439,593,58,25),(467,590,58,25)],polymer,g,axis='y',exp=.30)
    shape(m,'Magazine_sloping_floorplate',rounded([(537,438),(652,467),(650,490),(533,460),(531,453)],2.5,3),56,polymer,2,parent=g)
    # Photo floorplate angle is retained while ribbing follows the curved front.
    for sign in (-1,1):
        z=sign*25
        shape(m,f'Magazine_diagonal_panel_{sign}',rounded([(581,291),(676,303),(667,344),(555,426),(546,419),(561,371)],4,3),1.5,rib,.5,z,g)
        for i in range(3):
            shape(m,f'Magazine_diagonal_moulding_{sign}_{i}',[(548+i*5,415-i*25),(666+i*4,327-i*18),(666+i*4,331-i*18),(547+i*5,420-i*25)],2,polymer,.5,sign*26,g)
        for i in range(10):
            y=302+i*9;x=575-i*1.7
            shape(m,f'Magazine_front_short_rib_{sign}_{i}',[(x,y),(x+21,y+3),(x+22,y+6),(x-1,y+3)],2,rib,.5,sign*26,g)
        shape(m,f'Magazine_lower_recess_{sign}',rounded([(573,424),(611,400),(630,447),(614,456)],4,3),1.8,dark,.4,sign*26,g)
        shape(m,f'Magazine_rear_lower_rib_{sign}',[(641,378),(648,378),(635,454),(629,452)],2,rib,.5,sign*26,g)

    g=groups['TriggerGuard']
    outer=rounded([(690,227),(783,227),(787,249),(781,277),(763,294),(737,304),(713,299),(698,288),(689,272)],7,5)
    inner=rounded([(700,235),(773,235),(778,250),(773,272),(758,286),(738,295),(718,291),(705,281),(698,267)],6,5)
    frame(m,'Open_trigger_guard',outer,inner,(737,264),26,metal,g,bevel=1.2)
    shape(m,'Curved_cosmetic_trigger',rounded([(747,231),(755,235),(760,250),(757,266),(747,281),(743,280),(749,266),(751,253)],2,4),8,edge,.7,parent=g)

    # Photo-specific long vented A5 handguard, two capsule rows and keyhole row.
    g=groups['Handguard']
    loft(m,'Handguard_upper_rounded_spine',[(126,114,12,24),(136,114,14,31),(541,114,14,31),(552,114,12,27)],metal,g,exp=.45)
    loft(m,'Handguard_lower_rounded_spine',[(158,189,9,26),(170,189,11,31),(532,189,11,31),(552,184,8,26)],metal,g,exp=.5)
    # Plane skins are actually perforated, rather than painted holes on a box.
    for sign in (-1,1):
        z=sign*31
        for row,(cy,low,high) in enumerate(((128,118,138),(148,138,159),(172,159,184))):
            for i,cx in enumerate((158,207,264,322,380,438)):
                left=134 if i==0 else (cx+(158,207,264,322,380,438)[i-1])/2
                right=466 if i==5 else (cx+(158,207,264,322,380,438)[i+1])/2
                if row==2 and i==0:continue
                outer=[(left,low),(right,low),(right,high),(left,high)]
                if row==1:
                    hole=rounded([(cx-9,cy-3),(cx-5,cy-3),(cx-3,cy-7),(cx+3,cy-7),(cx+7,cy-3),(cx+7,cy+3),(cx+3,cy+6),(cx-3,cy+6),(cx-5,cy+2),(cx-9,cy+2)],1.2,3)
                else:hole=capsule(cx,cy,33 if i<2 else 40,6)
                frame(m,f'Handguard_open_vent_{sign}_{row}_{i}',outer,hole,(cx,cy),4,metal,g,z,.55)
        shape(m,f'Handguard_rear_solid_cheek_{sign}',[(466,118),(552,118),(552,181),(533,196),(466,184)],4,metal,1,z,g)
        shape(m,f'Handguard_front_swept_cheek_{sign}',[(126,118),(134,118),(134,159),(183,159),(183,184),(160,195),(146,175),(132,150)],4,metal,.8,z,g)
        # Front lower sling-eye negative space is an actual opening.
        frame(m,f'Handguard_sling_eye_{sign}',rounded([(169,160),(214,160),(214,188),(177,188)],3,3),capsule(193,176,26,17),(193,176),5,edge,g,z,.7)
        cyl(m,f'Handguard_rear_external_screw_{sign}',(500,182,sign*30),(500,182,sign*34),5,edge,32,parent=g)
        block(m,f'Handguard_screw_slot_{sign}',500,182,sign*34,6,1.2,1,dark,.2,g)
    block(m,'Lower_rail_spine',350,198,0,380,6,28,metal,1,g)
    for i in range(40):block(m,f'Lower_rail_cross_lug_{i}',166+i*9.4,201,0,5,5,35,metal,.6,g)

    g=groups['BarrelExterior']
    cyl(m,'Short_visible_barrel_exterior',(62,149,0),(146,149,0),13,metal,64,parent=g)
    for x,r in ((76,19),(86,17),(99,16)):
        cyl(m,'Exterior_barrel_shoulder_'+str(x),(x,149,0),(x+7,149,0),r,edge,64,parent=g)
    loft(m,'Rounded_short_muzzle_device',[(16,149,14,14),(19,149,18,18),(61,149,18,18),(68,149,14,14)],metal,g,exp=1,n=64)
    for sign in (-1,1):
        for y in (141,156):shape(m,f'Muzzle_exterior_slot_{sign}_{y}',capsule(40,y,31,5),1,dark,.3,sign*16.9,g)
    cyl(m,'Shallow_muzzle_rim',(15,149,0),(18,149,0),14,edge,64,inner=8,parent=g)
    cyl(m,'Closed_muzzle_recess_back',(18,149,0),(18.5,149,0),8,dark,48,parent=g)

    g=groups['Sights']
    block(m,'Continuous_flat_top_rail',494,100,0,727,11,32,metal,1,g)
    for i in range(77):block(m,f'Top_rail_cross_lug_{i:02}',137+i*9.4,91.5,0,5.7,6,38,metal,.7,g)
    block(m,'Front_sight_base',160,84,0,63,22,40,metal,2,g)
    block(m,'Front_sight_hinge',160,73,0,49,11,34,edge,1.5,g)
    # Photo shows sight blades edge-on. Hood's axis is along barrel, not side-on.
    cyl(m,'Front_sight_open_hood',(156,36,0),(163,36,0),20,metal,48,inner=15,parent=g)
    block(m,'Front_sight_upright',160,57,0,7,24,7,metal,.8,g)
    block(m,'Front_sight_post',160,42,0,5,25,4,edge,.5,g)
    for sign in (-1,1):
        cyl(m,f'Front_sight_pivot_{sign}',(160,85,sign*19),(160,85,sign*23),8,edge,40,parent=g)
        cyl(m,f'Front_sight_pivot_center_{sign}',(160,85,sign*23),(160,85,sign*24),4,dark,32,parent=g)
    block(m,'Rear_sight_long_base',802,85,0,96,18,41,metal,2,g)
    block(m,'Rear_sight_upper_leaf',800,73,0,72,7,32,edge,1,g)
    shape(m,'Rear_sight_upright_blade',rounded([(797,73),(797,32),(800,24),(803,31),(804,73)],1,3),24,metal,1,parent=g)
    cyl(m,'Rear_sight_aperture',(797,36,0),(804,36,0),8,metal,40,inner=3,parent=g)
    for sign in (-1,1):cyl(m,f'Rear_sight_base_knob_{sign}',(765,86,sign*18),(765,86,sign*24),7,edge,32,parent=g)

    g=groups['Controls']
    # Main photographed left face: A5 ambidextrous exterior control shapes.
    for sign in (-1,1):
        for i,(x,y,r) in enumerate(((561,190,6),(655,216,8),(806,210,10),(855,215,3),(756,218,3))):
            cyl(m,f'External_receiver_pin_{sign}_{i}',(x,y,sign*23),(x,y,sign*27),r,edge,32,parent=g)
            cyl(m,f'Pin_inset_{sign}_{i}',(x,y,sign*27),(x,y,sign*27.5),r*.48,dark,24,parent=g)
        shape(m,f'Selector_external_lever_{sign}',rounded([(798,203),(812,203),(829,211),(827,217),(812,215),(801,218)],2,3),5,metal,1,sign*28,g)
        shape(m,f'Raised_bolt_control_web_{sign}',rounded([(670,163),(675,149),(689,144),(717,144),(719,149),(688,151),(682,159),(683,184),(674,184)],2,3),6,edge,1,sign*28,g)
        block(m,f'Bolt_control_paddle_{sign}',697,165,sign*32,25,17,8,metal,2,g)
        for i in range(5):block(m,f'Paddle_grip_line_{sign}_{i}',697,159+i*2.4,sign*36.1,19,.7,.7,edge,.15,g)
        block(m,f'Lower_control_bracket_{sign}',694,210,sign*29,52,7,10,metal,1,g)
        block(m,f'Lower_control_vertical_{sign}',701,191,sign*29,9,39,9,metal,1,g)
        block(m,f'Lower_control_button_{sign}',702,196,sign*35,10,12,5,dark,1,g)
        block(m,f'Rear_exterior_latch_{sign}',861,109,sign*26,35,10,12,metal,1.5,g)
    # Opposite-side surface is an artistic estimate, not evidence of that reference view.
    shape(m,'Reverse_shallow_receiver_panel',rounded([(685,119),(812,119),(825,126),(819,151),(690,151)],4,3),1.5,dark,.5,-28.1,g)
    shape(m,'Reverse_closed_exterior_cover',rounded([(693,126),(814,126),(813,148),(693,148)],2,3),2,metal,.6,-29,g)

    DEST.mkdir(parents=True,exist_ok=True)
    raw=m.save(DEST/'hk416_a5.glb')
    from asset_preview_server import validate_glb
    validated=validate_glb(raw)
    assert validated==len(m.doc['meshes'])
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()==source_hash
    deps=['ferramentas/build_ak47_classic.py','ferramentas/build_fabarm_stf12_reference.py']
    report={'id':'hk416-a5','label':'HK416 A5 · estudo exterior da foto 11in','revision':1,
            'reference_variant':'Pictured A5 11in; gameplay variant undecided',
            'status':'authored_reference_study_not_user_approved','runtime_integrated':False,
            'file':'assets/weapons/hk416_a5.glb','recipe':'ferramentas/build_hk416_a5_reference.py',
            'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'dependencies':[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in deps],
            'reference_images':[{'path':str(IMAGE),'sha256':source_hash,'view':'Single official left side; actually visually inspected before authoring'}],
            'source_notes':{'path':str(REF/'FONTES.txt'),'sha256':hashlib.sha256((REF/'FONTES.txt').read_bytes()).hexdigest()},
            'source':'Manually specified reference silhouette and exterior geometry via local Python mesh authoring; no generative service or imported mesh',
            'units':'Arbitrary art units estimated from image-plane proportions, not manufacturing scale',
            'branding':'No text, logos, marks, serials or copied photo pixels',
            'meshes':len(m.doc['meshes']),'triangles':m.triangles,'modules':list(groups),'bytes':len(raw),
            'sha256':hashlib.sha256(raw).hexdigest(),'validation':{'asset_preview_server.validate_glb':validated,'reference_unchanged':True},
            'limitations':['Nonfunctional exterior visual study only; no mechanism, chamber or through bore',
                           'Hidden side, depth and tiny controls estimated from a single side image',
                           'Pictured 11in is not a final gameplay specification',
                           'No rig, animations, hand fitting, collision, LODs, icon or runtime integration',
                           'CPU diagnostic renders do not constitute engine or user visual acceptance']}
    (DEST/'hk416_a5.asset.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
    return report

if __name__=='__main__':build()
