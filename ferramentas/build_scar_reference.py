"""Photo-guided original cosmetic game artwork; no functional internals.

Leveled silhouette from user's image_3bfd30.png; game-scale surface geometry.
Video observations: magazine presentation/insertion at ~0-5s, raising to aim
at ~5-7s, small repeated recoil at ~7-16s. Other clips are authored additions.
"""
from __future__ import annotations
import base64
import gzip
import hashlib
import json
import math
import random
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from build_ak47_classic import GLB, profile, tube, box, unit
from build_m9_reference import bezier
from build_m9_animations import node, pivot, track, quat, preview_copy
from build_over_under_reference import soften

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'output/scar-reference'
DEST = ROOT/'assets/weapons'
PREVIEW = ROOT/'docs/main/previews'
DURATIONS = {'idle':3.0, 'fire':1.2, 'reload':3.6, 'rack':1.4,
             'inspect':4.0, 'equip':1.8, 'fold_stock':3.6}
TEXTURE_SIZE = 96

def p(x,y,z=0):
    return ((x-412)/600,(360-y)/600,z)

def shape(m,name,points,depth,mat,parent,bevel=.002,z=0):
    return profile(m,name,[p(x,y)[:2] for x,y in points],depth,mat,bevel,z,parent)

def plate(m,name,x,y,w,h,depth,mat,parent,z=0,b=.001):
    a=p(x,y,z)
    return box(m,name,*a,w/600,h/600,depth,mat,b,parent)

def rod(m,name,a,b,r,mat,parent,sides=32,inner=0):
    n=tube(m,name,p(*a),p(*b),r/600,mat,sides,inner/600,parent)
    soften(m,n,flat_x_caps=True)
    return n

def screw(m,name,x,y,z,mat,dark,parent,r=2.8):
    sign=1 if z>0 else -1
    rod(m,name+'_recess',(x,y,z-sign*.001),(x,y,z),r+1,dark,parent)
    rod(m,name+'_head',(x,y,z),(x,y,z+sign*.0014),r,mat,parent,24)
    plate(m,name+'_slot',x,y,r*1.3,.8,.0005,dark,parent,z+sign*.0018,.00015)

def band(m,name,points,width,depth,mat,parent,z=0):
    a,b=[],[]
    for i,(x,y) in enumerate(points):
        prev,nxt=points[max(0,i-1)],points[min(len(points)-1,i+1)]
        dx,dy=nxt[0]-prev[0],nxt[1]-prev[1]
        length=math.hypot(dx,dy)
        nx,ny=-dy/length*width/2,dx/length*width/2
        a.append((x+nx,y+ny));b.append((x-nx,y-ny))
    return shape(m,name,a+b[::-1],depth,mat,parent,min(.0008,width/2400),z)

def capsule(x,y,w,h):
    pts=[]
    for cx,start in ((x+w/2-h/2,-90),(x-w/2+h/2,90)):
        for i in range(13):
            a=math.radians(start+i*15)
            pts.append((cx+math.cos(a)*h/2,y+math.sin(a)*h/2))
    return pts

def slot(m,name,x,y,w,h,z,parent,edge,dark):
    # Stepped rim plus lower dark floor, with genuine visible side-wall depth.
    shape(m,name+'_edge',capsule(x,y,w,h),.0028,edge,parent,.0006,z)
    shape(m,name+'_floor',capsule(x,y,w-2,h-2),.0007,dark,parent,.0002,z+(1 if z>0 else -1)*.0017)

def surface(m,name,color,metallic,roughness,grain=1):
    rng=random.Random(224+int(grain*10))
    size=TEXTURE_SIZE
    normal=Image.new('RGB',(size,size)); rough=Image.new('RGB',(size,size))
    n=[];r=[]
    for y in range(size):
        for x in range(size):
            # Restrained micro-surface, not camouflage or baked lighting.
            n.append((128+rng.randint(-grain,grain),128+rng.randint(-grain,grain),255))
            r.append((255,max(0,min(255,round(255*roughness)+rng.randrange(-7,8))),round(255*metallic)))
    normal.putdata(n);rough.putdata(r)
    mat=m.material(name,color,1,1)
    m.doc['materials'][mat]['normalTexture']={'index':m.texture(name+'_micro_normal',normal),'scale':.25}
    m.doc['materials'][mat]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':m.texture(name+'_roughness_metal',rough)}
    return mat

def build_geometry():
    m=GLB();m.doc['nodes'][0]['name']='SCAR_Reference_VisualOnly'
    modules={}
    for name in ('ReceiverModule','StockModule','GripModule','MagazineModule','HandguardModule','BarrelModule','SightsModule','ChargingHandleModule','ControlsModule'):
        i=node(m,name,children=[]);m.doc['nodes'][0]['children'].append(i);modules[name]=i
    rec,stock,grip,mag,hand,barrel,sights,charge,controls=[modules[n] for n in modules]
    tan=surface(m,'FDE_anodized_aluminium',(.32,.295,.205),.62,.43,2)
    poly=surface(m,'Sand_moulded_polymer',(.40,.325,.205),.02,.63,5)
    cheek=surface(m,'Stock_cheek_piece',(.43,.36,.245),.02,.56,4)
    stipple=surface(m,'Sand_grip_stipple',(.32,.265,.16),.0,.74,8)
    edge=m.material('Anodized_edge_highlight',(.48,.45,.355),.62,.37)
    steel=surface(m,'Phosphate_dark_steel',(.055,.061,.065),.78,.38,2)
    black=m.material('Shadowed_recess',(.012,.014,.015),.10,.76)
    railmat=m.material('Dark_accessory_rails',(.035,.039,.039),.65,.43)
    rubber=surface(m,'Rubber_butt_pad',(.022,.025,.024),0,.84,7)
    magsurface=surface(m,'Magazine_sand_finish',(.48,.425,.31),.58,.49,2)
    brass=m.material('Cosmetic_case_brass',(.55,.33,.10),.78,.30)
    # Distinct continuous upper and moulded lower silhouettes.
    shape(m,'Upper_receiver_beveled_shell',[(294,330),(564,330),(570,337),(569,369),(444,370),(432,381),(306,380),(294,371)],.058,tan,rec,.004)
    # Open cosmetic receiving shell: side walls surround the inserted top;
    # there is no solid bottom face for the magazine to pass through.
    shape(m,'Lower_receiver_moulding',[(299,368),(389,368),(389,381),(384,391),(348,389),(337,402),(319,392),(313,385),(299,383)],.052,poly,rec,.003)
    well_outline=[(384,368),(444,368),(438,388),(433,405),(387,411),(384,391)]
    for sign in (-1,1):
        shape(m,f'Magwell_side_{sign}',well_outline,.006,poly,rec,.0008,sign*.023)
    shape(m,'Magwell_upper_bridge',[(384,368),(444,368),(440,380),(385,382)],.046,poly,rec,.001)
    shape(m,'Magwell_rear_wall',[(384,379),(390,379),(390,410),(387,411),(384,391)],.040,poly,rec,.0008)
    shape(m,'Magwell_front_wall',[(429,379),(441,379),(438,388),(433,405),(429,405)],.040,poly,rec,.0008)
    # Continuous top extrusion and full-width machined rail teeth.
    plate(m,'Top_rail_spine',430,328,277,4,.051,steel,rec,b=.0007)
    for i in range(53):
        x=298+i*5.1
        # Cross-section has outward shoulders, a real rail rather than a decal.
        faces=[]
        crosssection=[(-.023,0),(-.029,.003),(-.029,.005),(-.022,.008),(.022,.008),(.029,.005),(.029,.003),(.023,0)]
        rings=[[(p(x+dx,328)[0],p(x,328)[1]+yy,zz) for zz,yy in crosssection] for dx in (-1.55,1.55)]
        for j in range(8):
            k=(j+1)%8;faces.append([rings[0][j],rings[1][j],rings[1][k],rings[0][k]])
        faces.extend([rings[0],rings[1][::-1]])
        m.mesh(f'Top_rail_tooth_{i:02}',faces,steel,rec)
    for sign in (-1,1):
        z=sign*.030
        band(m,f'Upper_receiver_edge_{sign}',[(302,335),(562,335)],1.0,.001,edge,rec,z)
        band(m,f'Lower_receiver_seam_{sign}',[(300,367),(433,367),(442,370)],1.1,.001,black,rec,z)
        slot(m,f'Charging_channel_{sign}',398,357,84,9,z,rec,tan,black)
        slot(m,f'Upper_long_recess_{sign}',433,340,95,5,z,rec,edge,steel)
        for i in range(3):slot(m,f'Handguard_vent_{sign}_{i}',497+i*22,341,17,5,z,hand,edge,black)
        # Lower side rail: bevelled support, then repeated rail sections.
        plate(m,f'Side_rail_base_{sign}',530,362,68,17,.008,railmat,hand,sign*.033,.0014)
        for i in range(13):
            plate(m,f'Side_rail_tooth_{sign}_{i}',500+i*5,361.5,3.2,18,.011,steel,hand,sign*.038,.0008)
        for i,(x,y) in enumerate(((306,354),(351,356),(461,356),(560,341),(438,374),(377,382))):
            screw(m,f'Body_fastener_{sign}_{i}',x,y,sign*.032,steel,black,rec,2.4 if i<4 else 3)
        # Moulded selector and magazine release external relief.
        rod(m,f'Selector_round_{sign}',(339,377,sign*.028),(339,377,sign*.033),5,steel,controls)
        shape(m,f'Selector_paddle_{sign}',[(335,372),(340,373),(348,382),(345,385),(340,383)],.004,steel,controls,.0006,sign*.034)
        slot(m,f'Mag_release_surround_{sign}',377,383,14,11,sign*.030,controls,poly,black)
        rod(m,f'Mag_release_button_{sign}',(377,383,sign*.031),(377,383,sign*.034),3.6,tan,controls)
        for i in range(3):plate(m,f'Release_rib_{sign}_{i}',374.7+i*2.2,383,.7,4,.0005,edge,controls,sign*.035,.0001)
    # A slightly different right-hand ejection surface, not mirrored controls.
    slot(m,'Ejection_port_recess',413,351,48,13,-.031,rec,tan,black)
    plate(m,'Ejection_port_dark_surface',413,351,40,7,.0008,steel,rec,-.033,.0006)
    shape(m,'Shell_deflector',[(440,345),(447,346),(451,358),(444,360),(440,356)],.009,tan,rec,.0015,-.036)
    # Exterior charging tab; independent animated module.
    rod(m,'Charging_handle_stem',(370,356,.029),(370,356,.053),2.4,steel,charge)
    shape(m,'Charging_handle_grasp',[(365,353),(376,353),(379,356),(376,360),(365,360),(362,357)],.009,steel,charge,.0014,.055)
    for i in range(4):plate(m,f'Handle_grip_rib_{i}',365+i*2.4,356.5,.8,5,.001,black,charge,.060,.0001)
    # Stock folding collar and hinge, visibly separate from adjustable stock.
    shape(m,'Stock_hinge_collar',[(278,329),(294,326),(297,381),(281,387),(278,378)],.063,poly,rec,.003)
    rod(m,'Stock_external_hinge',(284,335,-.028),(284,380,-.028),4.8,tan,rec)
    for y in (340,376):rod(m,f'Hinge_band_{y}',(284,y-2,-.028),(284,y+2,-.028),5.7,steel,rec)
    shape(m,'Stock_primary_shell',[(124,345),(194,346),(204,335),(272,331),(280,343),(279,380),(169,381),(152,421),(132,433),(123,432)],.058,poly,stock,.005)
    shape(m,'Stock_cheek_rest',[(197,341),(206,330),(263,328),(277,322),(279,352),(272,370),(202,370),(194,362)],.068,cheek,stock,.004)
    shape(m,'Stock_adjustable_rear',[(121,343),(154,345),(163,376),(151,413),(137,431),(122,433)],.063,poly,stock,.004)
    shape(m,'Stock_rubber_butt_pad',[(110,337),(122,339),(131,434),(118,438),(114,397)],.067,rubber,stock,.003)
    for sign in (-1,1):
        band(m,f'Stock_mould_seam_{sign}',[(165,349),(167,372),(176,377),(269,377)],1,.001,tan,stock,sign*.030)
        slot(m,f'Stock_sling_slot_{sign}',140,345,20,5,sign*.033,stock,poly,black)
        for i in range(9):
            band(m,f'Stock_lower_grip_{sign}_{i}',[(151-i*1.7,391+i*3.3),(158-i*1.7,392+i*3.3)],1.2,.0014,tan,stock,sign*.030)
        screw(m,f'Stock_pin_{sign}',130,385,sign*.033,steel,black,stock,2.1)
        plate(m,f'Stock_adjust_latch_{sign}',267,366,10,12,.004,tan,stock,sign*.037,.001)
    # Sculpted sloping grip; separate inset texture panels.
    gripoutline=[(320,387),(344,389),(343,410),(335,422),(320,454),(308,456),(286,448),(299,427),(312,407)]
    shape(m,'Sculpted_pistol_grip',gripoutline,.046,poly,grip,.005)
    for sign in (-1,1):
        shape(m,f'Grip_stipple_panel_{sign}',[(319,404),(334,405),(331,421),(317,448),(296,443),(308,423)],.002,stipple,grip,.002,sign*.023)
        # Fine embossed diamond bands in the moulded insert.
        for i in range(11):
            yy=413+i*2.8;xx=321-i*1.25
            band(m,f'Grip_texture_{sign}_{i}',[(xx-7,yy),(xx+6,yy+2)],.5,.0006,poly,grip,sign*.0245)
    # Open trigger guard with rounded continuous outline.
    guard=bezier((343,389),[((342,400),(341,409),(349,411)),((360,414),(378,416),(385,409)),((388,404),(386,394),(384,390))],10)
    band(m,'Rounded_open_trigger_guard',guard,3.2,.024,poly,controls)
    trigger=bezier((359,391),[((354,396),(353,403),(358,407)),((360,409),(363,410),(366,408))],10)
    trigger_node=band(m,'Curved_trigger',trigger,2.5,.010,steel,controls)
    # Curved full magazine; its upper portion is hidden at rest, exposed on reload.
    outline=[(391,385),(422,385),(423,411),(428,440),(436,471),(403,478),(398,464),(392,434),(391,413)]
    shape(m,'Magazine_full_curved_shell',outline,.034,magsurface,mag,.002)
    shape(m,'Magazine_floorplate',[(398,475),(438,467),(441,474),(401,483)],.043,tan,mag,.0015)
    for sign in (-1,1):
        for i in range(4):
            xx=396+i*7.1
            line=bezier((xx,416),[((xx+1,433),(xx+5,454),(xx+11,474-i*.5))],14)
            band(m,f'Magazine_pressed_flute_{sign}_{i}',line,1.5,.0010,edge,mag,sign*.0170)
            band(m,f'Magazine_flute_shadow_{sign}_{i}',[(x+1.0,y) for x,y in line],.6,.0005,tan,mag,sign*.0176)
        band(m,f'Magazine_upper_seam_{sign}',[(392,414),(423,410)],.65,.0008,tan,mag,sign*.0172)
    # Exterior front assembly, photo-guided. The sight is supported by this
    # contoured block rather than a floating copy of the rear rail-mounted foot.
    # All geometry is cosmetic: no internal channels or functional mechanism.
    frontfinish=m.material('Front_assembly_olive_brown',(.225,.215,.145),.62,.48)
    shape(m,'Front_contoured_housing',[(567,345),(573,341),(585,342),(590,347),(591,363),(588,368),(570,368),(566,363)],.038,frontfinish,barrel,.002)
    shape(m,'Front_sight_pedestal',[(570,347),(570,336),(573,332),(581,332),(585,337),(585,348)],.028,frontfinish,sights,.0013)
    rod(m,'Front_sight_cross_pin',(576,334,-.018),(576,334,.018),3.3,steel,sights,32)
    shape(m,'Front_sight_upright',[(572,336),(572,321),(574,317),(579,317),(581,322),(580,336)],.013,steel,sights,.0008)
    rod(m,'Front_short_shoulder',(585,360,0),(594,360,0),7.0,frontfinish,barrel,48)
    rod(m,'Front_transition_ring',(591,360,0),(595,360,0),5.6,steel,barrel,48)
    # Upper visible external cap, distinct from the lower barrel connection.
    rod(m,'Front_upper_cap',(583,347,0),(592,347,0),4.3,frontfinish,barrel,32)
    rod(m,'Front_upper_cap_rim',(592,347,0),(595,347,0),4.7,steel,barrel,32)
    for sign in (-1,1):
        shape(m,f'Front_side_land_{sign}',[(570,350),(582,348),(587,351),(587,362),(572,364)],.0015,tan,barrel,.0007,sign*.0195)
        band(m,f'Front_housing_seam_{sign}',[(570,356),(585,354)],.65,.0005,black,barrel,sign*.0205)
        screw(m,f'Front_lower_pin_{sign}',574,362,sign*.0205,steel,black,barrel,1.5)
        rod(m,f'Front_sight_pin_end_{sign}',(576,334,sign*.018),(576,334,sign*.020),2.4,frontfinish,sights,24)
        # Narrow protective ears and central post, not a solid shovel-shaped fin.
        shape(m,f'Front_sight_ear_{sign}',[(573,322),(571.5,300),(573,295),(576,294),(578,298),(579,319),(577,323)],.0035,steel,sights,.0005,sign*.009)
    plate(m,'Front_sight_post',576,309,1.5,18,.0025,steel,sights,b=.00025)
    rod(m,'Front_sight_post_support',(574,319,0),(579,319,0),3.0,steel,sights,24)
    # Cosmetic exposed barrel exterior and nonfunctional shallow dark muzzle.
    rod(m,'Exposed_barrel',(588,360,0),(674,360,0),4.6,steel,barrel,48)
    for x,r in ((665,7),(674,6.6)):
        rod(m,f'Barrel_shoulder_{x}',(x-2,360,0),(x+2,360,0),r,steel,barrel,48)
    rod(m,'Muzzle_outer',(673,360,0),(710,360,0),7.2,steel,barrel,48,inner=4.1)
    rod(m,'Muzzle_shallow_dark_cap',(705,360,0),(706,360,0),4.1,black,barrel,48)
    for sign in (-1,1):
        slot(m,f'Muzzle_side_slot_{sign}',695,360,20,3,sign*.0116,barrel,steel,black)
    # Bottom rail and front mount, with the front sight rising above the handguard.
    plate(m,'Under_rail_spine',512,373,108,5,.037,railmat,hand,b=.0007)
    for i in range(21):plate(m,f'Bottom_rail_tooth_{i}',462+i*5.1,376,3,5,.045,steel,hand,b=.0005)
    for x in (308,):
        plate(m,f'Sight_base_{x}',x,324,24,7,.049,steel,sights,b=.001)
        for sign in (-1,1):
            shape(m,f'Sight_support_{x}_{sign}',[(x-10,325),(x-5,314),(x-4,307),(x+4,307),(x+5,315),(x+11,325)],.009,steel,sights,.001,sign*.017)
        rod(m,'Rear_aperture_ring',(x-1.5,304,0),(x+1.5,304,0),5,steel,sights,36,inner=2.7)
        plate(m,'Rear_sight_stem',x,313,6,12,.009,steel,sights,b=.0006)
    trigger_pivot=pivot(m,'TriggerPivot',[trigger_node],controls,p(359,391))
    stock_pivot=pivot(m,'StockPivot',[stock],0,p(282,355,-.025))
    motion=node(m,'WeaponMotion',children=[0]);m.doc['scenes'][0]['nodes']=[motion]
    casing=node(m,'EjectedCasing',children=[],translation=list(p(413,351,-.045)),scale=[.00001,.00001,.00001])
    m.doc['scenes'][0]['nodes'].append(casing)
    n=tube(m,'Ejected_case_shell',(-.014,0,0),(.013,0,0),.0042,brass,24,parent=casing);soften(m,n,True)
    tube(m,'Ejected_case_rim',(-.016,0,0),(-.013,0,0),.005,brass,24,parent=casing)
    return m,modules,{'motion':motion,'trigger':trigger_pivot,'stock':stock_pivot,'casing':casing}

def add_animations(m,modules,rig):
    motion,trigger,stock,casing=[rig[k] for k in ('motion','trigger','stock','casing')]
    magazine=modules['MagazineModule'];charge=modules['ChargingHandleModule']
    origin=list(p(413,351,-.045))
    baseline={(motion,'translation'):[0,0,0],(motion,'rotation'):[0,0,0,1],
              (trigger,'rotation'):[0,0,0,1],(stock,'rotation'):[0,0,0,1],
              (magazine,'translation'):[0,0,0],(magazine,'rotation'):[0,0,0,1],
              (charge,'translation'):[0,0,0],(casing,'translation'):origin,
              (casing,'rotation'):[0,0,0,1],(casing,'scale'):[.00001,.00001,.00001]}
    m.doc['animations']=[]
    for name,duration in DURATIONS.items():
        clip={'name':name,'samplers':[],'channels':[],'extras':{'cosmetic_only':True,'loop':name=='idle'}}
        curves={}
        def c(n,path,t,v,interp='LINEAR'):curves[n,path]=(t,v,interp)
        if name=='idle':
            t=[i*duration/24 for i in range(25)]
            c(motion,'translation',t,[[0,math.sin(i*math.tau/24)*.0018,0] if i not in (0,24) else [0,0,0] for i in range(25)])
        if name=='fire':
            t=[0,.022,.055,.09,.15,.24,duration]
            c(motion,'translation',t,[[0,0,0],[-.013,.002,0],[-.010,.002,0],[-.005,.001,0],[-.001,0,0],[0,0,0],[0,0,0]])
            c(motion,'rotation',t,[quat(2,a) for a in (0,.025,.018,.008,.002,0,0)])
            c(charge,'translation',[0,.025,.055,.11,.16,duration],[[0,0,0],[-.045,0,0],[-.048,0,0],[-.016,0,0],[0,0,0],[0,0,0]])
            c(trigger,'rotation',[0,.025,.09,.18,duration],[quat(2,a) for a in (0,-.18,-.18,0,0)])
            t=[0,.03,.06,.14,.25,.42,.64,.88,1.04,duration]
            offsets=[[0,0,0],[0,0,0],[.008,.026,-.035],[.025,.065,-.10],[.05,.07,-.20],[.08,.02,-.34],[.12,-.12,-.48],[.16,-.38,-.61],[.16,-.38,-.61],[0,0,0]]
            c(casing,'translation',t,[[a+b for a,b in zip(origin,off)] for off in offsets])
            c(casing,'rotation',t,[quat((.3,.8,.5),a) for a in (0,0,.6,1.8,3.2,5,6.8,8,8,0)])
            c(casing,'scale',[0,.03,.031,.87,.88,duration],[[.00001]*3,[.00001]*3,[1,1,1],[1,1,1],[.00001]*3,[.00001]*3],'STEP')
        if name=='reload':
            c(motion,'rotation',[0,.35,.7,2.7,3.15,3.6],[quat(2,a) for a in (0,.21,.24,.24,.10,0)])
            c(magazine,'translation',[0,.3,.7,1.05,1.45,1.8,2.25,2.45,2.55,3.6],[[0,y,0] for y in (0,0,-.13,-.30,-.30,-.18,-.025,0,-.004,0)])
            c(magazine,'rotation',[0,3.6],[[0,0,0,1],[0,0,0,1]])
            c(charge,'translation',[0,2.65,2.93,3.03,3.13,3.6],[[0,0,0],[0,0,0],[-.048,0,0],[-.048,0,0],[0,0,0],[0,0,0]])
        if name=='rack':
            c(charge,'translation',[0,.2,.53,.73,.84,1.4],[[0,0,0],[0,0,0],[-.048,0,0],[-.048,0,0],[0,0,0],[0,0,0]])
        if name=='inspect':
            c(motion,'rotation',[0,.7,1.45,2.3,3.15,4],[quat(0,a) for a in (0,.55,.75,-.65,-.45,0)])
        if name=='equip':
            c(motion,'translation',[0,.15,.35,.75,1.2,1.8],[[0,0,0],[0,-.12,.03],[0,-.16,.04],[0,-.06,.02],[0,0,0],[0,0,0]])
            c(motion,'rotation',[0,.15,.35,.75,1.2,1.8],[quat(2,a) for a in (0,-.25,-.35,-.13,0,0)])
        if name=='fold_stock':
            c(stock,'rotation',[0,.4,1.2,2.2,3.1,3.6],[quat(1,a) for a in (0,0,-2.9,-2.9,0,0)])
        for key,default in baseline.items():
            t,v,interp=curves.get(key,([0,duration],[default,default],'LINEAR'))
            track(m,clip,key[0],key[1],t,v,interp)
        m.doc['animations'].append(clip)

def compact_buffers(model):
    """Drop superseded normal accessors, without dropping actual mesh data."""
    refs=[]
    for mesh in model.doc['meshes']:
        for primitive in mesh['primitives']:
            refs.extend((primitive['attributes'],key) for key in primitive['attributes'])
            refs.append((primitive,'indices'))
    for clip in model.doc['animations']:
        for sampler in clip['samplers']:
            refs.extend(((sampler,'input'),(sampler,'output')))
    used=sorted({container[key] for container,key in refs})
    mapping={old:new for new,old in enumerate(used)}
    for container,key in refs:container[key]=mapping[container[key]]
    model.doc['accessors']=[model.doc['accessors'][i] for i in used]
    holders=model.doc['accessors']+model.doc['images']
    used_views=sorted({item['bufferView'] for item in holders})
    source=model.data;views=model.doc['bufferViews'];model.data=bytearray();model.doc['bufferViews']=[]
    mapping={}
    for old in used_views:
        view=views[old];start=view.get('byteOffset',0)
        mapping[old]=model.view(source[start:start+view['byteLength']],view.get('target'))
    for item in holders:item['bufferView']=mapping[item['bufferView']]
    return model

def build_viewer(payload):
    # Existing tested offline renderer; model bytes and animation semantics differ.
    page=(PREVIEW/'m9-animation-review.html').read_text(encoding='utf-8')
    data={'scar-reference':{'label':'SCAR · modelo e animações','description':'Modelo autoral pela referência · sem integração ao gameplay','gzip':base64.b64encode(gzip.compress(payload,mtime=0)).decode()}}
    page,count=re.subn(r'(<script id="viewer-models" type="application/json">).*?(</script>)',lambda match:match[1]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+match[2],page,count=1,flags=re.S)
    assert count==1
    page=page.replace('M9_Animated_VisualOnly','SCAR_Reference_VisualOnly')
    page=page.replace('<button data-clip="last_shot">Último disparo</button>','<button data-clip="equip">Empunhar</button>')
    page=page.replace('<button data-clip="casing_eject">Estojo</button>','<button data-clip="fold_stock">Dobrar coronha</button>')
    page=page.replace('>Ferrolho</button>','>Alavanca</button>')
    page=page.replace('barra de tempo para conferir o estojo','barra de tempo para conferir cada movimento')
    page=page.replace('))*1.60;', '))*1.32;')
    page=page.replace('-fitDistance*.30,targetY+fitDistance*.24,fitDistance*.91','-fitDistance*.22,targetY+fitDistance*.23,fitDistance*.96')
    page=page.replace('targetY=height*.20','targetY=height*.46')
    page=page.replace('if(n.material)n.material.envMapIntensity=.65','if(n.material)n.material.envMapIntensity=.85')
    encoded=page.encode('utf-8')
    # This is a downloadable standalone review. Do not embed it in Desktop's
    # 512 KiB inline frame when larger; deliver actual captures alongside it.
    (PREVIEW/'scar-animation-review.html').write_bytes(encoded)
    return len(encoded)

def build():
    global TEXTURE_SIZE
    for d in (OUT,DEST,PREVIEW):d.mkdir(parents=True,exist_ok=True)
    m,modules,rig=build_geometry();add_animations(m,modules,rig)
    payload=m.save(DEST/'scar_reference_animated.glb')
    # Preview-only lower-resolution microtextures keep the Desktop byte cap;
    # all geometry, parts and animation tracks remain present in both versions.
    TEXTURE_SIZE=16
    compact_model,compact_modules,compact_rig=build_geometry()
    add_animations(compact_model,compact_modules,compact_rig)
    compact=compact_buffers(preview_copy(compact_model)).save(OUT/'scar-preview.glb')
    TEXTURE_SIZE=96
    size=build_viewer(compact)
    report={'id':'scar-reference-animated','label':'Fuzil areia · referência SCAR',
            'status':'awaiting_visual_approval','runtime_integrated':False,'revision':3,
            'revision_note':'Magazine fitted inside open receiving shell; upper flutes recessed below mouth. Reload follows one axis without inserted rotation. Previous front correction preserved.',
            'file':'assets/weapons/scar_reference_animated.glb','recipe':'ferramentas/build_scar_reference.py',
            'source':'Original authored exterior geometry and procedural PBR micro-surfaces; no downloaded mesh/photo textures',
            'reference_image':'image_3bfd30.png','reference_video':'Screen Recording 2026-10-25 035244.mp4',
            'observed':'Approximate 0-5s magazine handling/insertion; 5-7s shouldering; 7-16s repeated small recoil. Sampled frames, not recovered continuous motion.',
            'authored_additions':['Full removal/reinsertion reload loop','Inspect','Stock folding','Cosmetic casing trajectory'],
            'clips':[{'name':n,'duration':d} for n,d in DURATIONS.items()],
            'meshes':len(m.doc['meshes']),'triangles':m.triangles,'materials':len(m.doc['materials']),
            'sha256':hashlib.sha256(payload).hexdigest(),'glb_bytes':len(payload),'preview_html_bytes':size,
            'preview_inline_compatible':size<512*1024,
            'preview_note':'Same geometry and animation; preview-only microtexture reduction and float quantization. Full asset retains original precision/material textures.',
            'not_in_scope':['Hands/character rig','Gameplay','Audio','Internal functional mechanisms','Manufacturing dimensions'],
            'units':'Arbitrary cosmetic game units; not CAD/manufacturing geometry'}
    (DEST/'scar_reference_animated.asset.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':build()
