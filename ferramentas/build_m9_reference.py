"""Original cosmetic pistol study from the user's silhouette reference.

Arbitrary game units, no functional internals or manufacturing specification.
Does not modify the existing AK, gameplay or character assets.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import math
from pathlib import Path
import re

from PIL import Image, ImageDraw

from build_ak47_classic import GLB, profile, tube, ccw

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'assets/weapons'
OUT = ROOT / 'output/m9-reference'
PREVIEW = ROOT / 'docs/main/previews'


def xy(p):
    return ((p[0] - 580) / 1000, (380 - p[1]) / 1000)


def bezier(start, segments, steps=8):
    result = [start]
    for a, b, end in segments:
        origin = result[-1]
        for i in range(1, steps + 1):
            t = i / steps
            result.append(tuple((1-t)**3*origin[k] + 3*(1-t)**2*t*a[k] + 3*(1-t)*t*t*b[k] + t**3*end[k] for k in (0, 1)))
    return result


def shape(model, name, points, width, material, parent, bevel=.003, z=0):
    return profile(model, name, [xy(p) for p in points], width, material, bevel, z, parent)


def ribbon(model, name, points, thickness, depth, material, parent, z=0):
    """One continuous, smoothly sampled band, not disconnected rod segments."""
    left, right = [], []
    for i, p in enumerate(points):
        a, b = points[max(i-1, 0)], points[min(i+1, len(points)-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy/length * thickness/2, dx/length * thickness/2
        left.append((p[0]+nx, p[1]+ny))
        right.append((p[0]-nx, p[1]-ny))
    return shape(model, name, left+right[::-1], depth, material, parent, bevel=.0012, z=z)


def disk(model, name, point, radius, material, parent, z, depth=.004, inner=0):
    x, y = xy(point)
    return tube(model, name, (x,y,z-depth/2), (x,y,z+depth/2), radius/1000, material, 28, inner/1000, parent)


def panel(model, name, outline, sign, material, parent):
    """Bulged grip panel with three rounded perimeter transitions and proper UVs."""
    points = ccw([xy(p) for p in outline])
    cx = sum(p[0] for p in points)/len(points)
    cy = sum(p[1] for p in points)/len(points)
    # Face has real convex relief; large central field is not a flat decal.
    rings = []
    for scale, height in ((1.0,.056),(.98,.063),(.92,.071),(.73,.077)):
        rings.append([(cx+(x-cx)*scale,cy+(y-cy)*scale,sign*height) for x,y in points])
    faces=[]
    for a,b in zip(rings,rings[1:]):
        for i in range(len(points)):
            j=(i+1)%len(points)
            face=[a[i],a[j],b[j],b[i]]
            # Outline is counterclockwise in the x/y plane.
            faces.append(face if sign>0 else face[::-1])
    # Triangulated convex centre fan follows the domed cross section.
    center=(cx,cy,sign*.080)
    for i in range(len(points)):
        face=[rings[-1][i],rings[-1][(i+1)%len(points)],center]
        faces.append(face if sign>0 else face[::-1])
    node=model.mesh(name,faces,material,parent)
    prim=model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    positions=[p for face in faces for p in face]
    lo=[min(p[k] for p in points) for k in (0,1)]
    hi=[max(p[k] for p in points) for k in (0,1)]
    uv=[((p[0]-lo[0])/(hi[0]-lo[0]),1-(p[1]-lo[1])/(hi[1]-lo[1])) for p in positions]
    prim['attributes']['TEXCOORD_0']=model.accessor(uv,'VEC2',2)
    return node


def checkering():
    im=Image.new('RGB',(256,512),(36,39,37))
    draw=ImageDraw.Draw(im)
    # Original restrained moulded diamond pattern; no logo or photo pixels.
    for y in range(-256,768,10):
        draw.line([(0,y),(256,y+256)],fill=(23,26,24),width=2)
        draw.line([(0,y+2),(256,y+258)],fill=(52,55,51),width=1)
        draw.line([(0,y+256),(256,y)],fill=(22,25,23),width=2)
        draw.line([(0,y+258),(256,y+2)],fill=(48,51,48),width=1)
    return im


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    PREVIEW.mkdir(parents=True,exist_ok=True)
    model=GLB()
    model.doc['nodes'][0]['name']='M9_Reference_VisualOnly'
    modules={}
    for name in ('FrameModule','SlideModule','BarrelModule','GripModule','MagazineModule','ControlsModule','SightsModule'):
        modules[name]=len(model.doc['nodes'])
        model.doc['nodes'].append({'name':name,'children':[],'extras':{'role':'replaceable_visual_module'}})
        model.doc['nodes'][0]['children'].append(modules[name])
    frame=modules['FrameModule']; slide=modules['SlideModule']; barrel=modules['BarrelModule']
    grip=modules['GripModule']; magazine=modules['MagazineModule']; controls=modules['ControlsModule']; sights=modules['SightsModule']
    steel=model.material('Satin_blued_steel',(.075,.087,.093),.72,.38)
    frame_mat=model.material('Dark_anodized_frame',(.045,.055,.058),.58,.47)
    edge=model.material('Machined_control_steel',(.125,.14,.145),.78,.32)
    black=model.material('Deep_recess',(.008,.012,.014),.18,.64)
    polymer=model.material('Black_grip_border',(.021,.027,.023),.05,.68)
    texture=model.texture('Original_moulded_diamond_checkering',checkering())
    diamonds=model.material('Checkered_polymer',(.72,.75,.70),.04,.76,texture)
    screw=model.material('Screw_satin',(.36,.36,.31),.76,.33)
    red=model.material('Small_red_visual_dot',(.53,.039,.019),.12,.42)

    # Main frame is an authored concave silhouette with integrated backstrap.
    points=[(79,181),(888,181),(1008,191)]
    points += bezier(points[-1],[((1035,198),(1044,224),(1071,233)),((1086,241),(1109,232),(1115,249)),((1117,262),(1086,266),(1064,268)),((1030,277),(1022,308),(1031,342)),((1056,440),(1095,571),(1107,639)),((1113,669),(1112,698),(1105,712))],6)[1:]
    points += [(836,712),(833,650)]
    points += bezier(points[-1],[((826,569),(806,482),(786,441)),((775,427),(763,423),(756,416)),((779,394),(782,357),(772,329)),((764,303),(745,286),(716,276))],6)[1:]
    points += [(540,276),(492,276),(445,264),(405,246),(159,246),(153,232),(79,232)]
    shape(model,'Sculpted_frame_and_backstrap',points,.104,frame_mat,frame,.005)
    shape(model,'Dust_cover',[(81,181),(508,181),(506,219),(425,225),(156,232),(81,232)],.110,frame_mat,frame,.004)

    # Open-top slide: two thin profiled side walls and front/rear bridges.
    slide_outline=[(78,86),(151,80),(179,101),(641,104),(658,63),(954,63),(977,82),(1000,117),(1024,177),(1028,189),(157,180),(78,173)]
    for sign in (-1,1):
        shape(model,f'Open_top_slide_side_{sign}',slide_outline,.021,steel,slide,.0035,z=sign*.054)
        # Broad side face stays clean; relief and separate rail define its edges.
        shape(model,f'Slide_lower_machined_land_{sign}',[(169,117),(654,118),(675,174),(169,171)],.003,edge,slide,.001,z=sign*.066)
        serration_band=[(659,114),(849,117),(868,181),(680,177)]
        shape(model,f'Rear_serration_field_{sign}',serration_band,.004,steel,slide,.001,z=sign*.0665)
        for i in range(24):
            x=665+i*7.6
            shape(model,f'Slide_serration_{sign}_{i:02}',[(x,117),(x+2.4,117),(x+20,177),(x+17.6,177)],.0017,black,slide,.0004,z=sign*.069)
    shape(model,'Front_slide_bridge',[(77,86),(151,80),(165,99),(155,173),(78,172)],.102,steel,slide,.005)
    shape(model,'Rear_slide_bridge',[(650,65),(951,65),(973,88),(962,112),(652,108)],.101,steel,slide,.004)
    # Complete the visible shell between its side walls. The original lateral
    # extrusion omitted this rear volume, leaving a deep box-like cavity.
    # These are closed cosmetic surfaces, not a modeled functional mechanism.
    shape(model,'Rear_slide_surface_volume',[(650,108),(962,108),(995,145),(1023,178),(1022,185),(650,180)],.096,steel,slide,.003)
    shape(model,'Recessed_channel_floor',[(157,154),(652,151),(652,181),(157,180)],.093,frame_mat,slide,.002)
    # Short dark end recess only: this is a cosmetic prop, no internal channel.
    a=xy((38,91)); b=xy((936,91))
    tube(model,'Exposed_barrel',(*a,0),(*b,0),.0245,steel,48,parent=barrel)
    a=xy((36,91)); b=xy((76,91))
    tube(model,'Muzzle_lip',(*a,0),(*b,0),.029,edge,48,inner=.017,parent=barrel)
    a=xy((40,91)); b=xy((42,91))
    tube(model,'Shallow_muzzle_dark_cap',(*a,0),(*b,0),.017,black,48,parent=barrel)

    # Single continuous curved guard with an actual open centre.
    guard=bezier((460,267),[
        ((494,288),(506,326),(506,365)),
        ((506,384),(499,400),(514,408)),
        ((570,439),(680,442),(740,419)),
        ((780,403),(786,357),(774,326)),
        ((766,305),(748,285),(720,275))],12)
    ribbon(model,'Continuous_trigger_guard',guard,12,.064,frame_mat,frame)
    trigger=bezier((649,274),[
        ((667,304),(669,337),(651,361)),
        ((639,379),(616,395),(597,400)),
        ((620,374),(637,350),(639,327)),
        ((642,303),(638,287),(635,276))],10)
    shape(model,'Curved_visual_trigger',trigger,.022,edge,controls,.0017)

    # Moulded side panels: rounded outline, broad bulge, separate border.
    panel_outline=[(800,257)]
    panel_outline+=bezier(panel_outline[-1],[((830,248),(893,250),(933,274)),((958,301),(969,363),(990,429)),((1012,500),(1057,607),(1082,649)),((1087,661),(1083,679),(1072,685)),((1012,681),(964,681),(904,692)),((888,670),(877,620),(864,566)),((843,489),(817,402),(800,338)),((794,309),(793,279),(800,257))],8)[1:]
    # image-space path is clockwise, equivalent to counterclockwise model-space.
    for sign in (-1,1):
        shape(model,f'Grip_border_{sign}',panel_outline,.015,polymer,grip,.003,z=sign*.055)
        panel(model,f'Domed_checkered_grip_{sign}',panel_outline,sign,diamonds,grip)
        # Unbranded recessed circular medallion, no manufacturer's emblem.
        disk(model,f'Medallion_border_{sign}',(919,424),43,polymer,grip,sign*.078,.004)
        disk(model,f'Medallion_face_{sign}',(919,424),35,frame_mat,grip,sign*.081,.002)
        for x,y in ((875,272),(974,625)):
            disk(model,f'Grip_screw_recess_{sign}_{y}',(x,y),23,polymer,grip,sign*.078,.003)
            disk(model,f'Grip_screw_{sign}_{y}',(x,y),18,screw,grip,sign*.081,.004)
            ribbon(model,f'Screw_slot_{sign}_{y}',[(x-11,y+10),(x+11,y-10)],3,.001,black,grip,z=sign*.084)

    shape(model,'Magazine_floorplate',[(833,710),(1052,706),(1045,728),(835,737),(830,731)],.109,black,magazine,.003)
    # Side-specific external visual controls, with shallow seams and pivots.
    for sign in (-1,1):
        z=sign*.068
        shape(model,f'Takedown_lever_{sign}',[(515,187),(570,187),(570,215),(560,236),(534,248),(515,244),(511,223)],.013,steel,controls,.002,z=z)
        disk(model,f'Takedown_pivot_{sign}',(521,245),11,edge,controls,z+sign*.008)
        lever=bezier((651,195),[((670,185),(721,190),(778,190)),((791,187),(814,187),(834,190)),((836,204),(810,207),(785,207)),((767,211),(764,229),(746,233)),((716,231),(678,229),(654,232)),((644,226),(640,206),(651,195))],5)
        shape(model,f'Slide_catch_{sign}',lever,.011,frame_mat,controls,.002,z=z)
        disk(model,f'Frame_pin_{sign}',(663,255),11,edge,controls,z)
        disk(model,f'Magazine_release_{sign}',(812,392),20,polymer,controls,sign*.080)
        disk(model,f'Magazine_release_inner_{sign}',(812,392),12,steel,controls,sign*.083)
        disk(model,f'Safety_pivot_{sign}',(940,108),28,edge,controls,sign*.069,.006)
        shape(model,f'Safety_paddle_{sign}',[(908,97),(950,97),(959,105),(957,115),(907,114)],.012,frame_mat,controls,.002,z=sign*.079)
        disk(model,f'Red_safety_dot_{sign}',(919,164),7,red,controls,sign*.070,.002)
        disk(model,f'Rear_slide_pin_{sign}',(868,76),5,screw,controls,sign*.068,.002)
    # Ring-shaped hammer silhouette, visibly open, purely cosmetic.
    disk(model,'Hammer_ring',(1029,95),21,steel,controls,0,.037,inner=10)
    shape(model,'Hammer_spur',[(965,76),(984,80),(1019,84),(1026,107),(1009,123),(989,108)],.036,steel,controls,.002)
    disk(model,'Grip_heel_eye',(1077,722),20,steel,frame,0,.030,inner=12)
    shape(model,'Front_sight',[(79,62),(85,48),(108,35),(128,33),(134,49),(145,53),(146,63)],.022,steel,sights,.002)
    for sign in (-1,1):
        shape(model,f'Rear_sight_ear_{sign}',[(899,66),(907,44),(918,40),(927,44),(936,66)],.012,edge,sights,.002,z=sign*.025)

    payload=model.save(DEST/'m9_reference.glb')
    report={'id':'m9-reference','label':'Pistola · estudo da referência M9',
            'revision':2,
            'surface_reference':'Supplementary external top/rear/front photographs: International Sportsman, Beretta M9 Review, Nathan Thornton; no photo pixels used as textures',
            'status':'awaiting_geometry_visual_approval','runtime_integrated':False,
            'pixel_treatment':'deferred_until_geometry_approval',
            'reference':'User supplied image_f64bdc.png; silhouette and material reference only',
            'source':'Original authored surface geometry and procedural checkering; no photo textures or external mesh',
            'branding':'No copied logos, serial numbers, manufacturer lettering or medallion artwork',
            'purpose':'Cosmetic game prop in arbitrary units; no functional internals or manufacturing specification',
            'recipe':'ferramentas/build_m9_reference.py','geometry_helpers':'ferramentas/build_ak47_classic.py (read-only import)',
            'file':'assets/weapons/m9_reference.glb','meshes':len(model.doc['meshes']),
            'triangles':model.triangles,'modules':list(modules),'sha256':hashlib.sha256(payload).hexdigest(),
            'not_in_scope':['Gameplay','Functional mechanisms','Character poses','Reload animation','Inventory icon','Approved pixel-art style']}
    (DEST/'m9_reference.asset.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

    template=(ROOT/'ferramentas/interactive_model_viewer.template.html').read_text(encoding='utf-8')
    data={'m9-reference':{'label':report['label'],'description':'Modelo 3D em avaliação · sem pixelização · sem gameplay',
                          'gzip':base64.b64encode(gzip.compress(payload,mtime=0)).decode()}}
    page,count=re.subn(r'(<script id="viewer-models" type="application/json">).*?(</script>)',
                      lambda m:m[1]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+m[2],template,count=1,flags=re.S)
    assert count==1
    page=page.replace('#e9eade','#ffffff')
    page=page.replace("antialias:true,alpha:false,powerPreference:'high-performance'", "antialias:true,alpha:false,preserveDrawingBuffer:true,powerPreference:'high-performance'")
    page=page.replace('))*1.48;', '))*1.24;')
    anchor='renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;'
    assert page.count(anchor)==1
    page=page.replace(anchor,anchor+'''
    const studio=document.createElement('canvas');studio.width=512;studio.height=256;
    const paint=studio.getContext('2d');paint.fillStyle='#6a727e';paint.fillRect(0,0,512,256);
    paint.fillStyle='#ffffff';paint.fillRect(15,30,130,140);paint.fillStyle='#e7edf4';paint.fillRect(300,15,120,95);
    paint.fillStyle='#262e39';paint.fillRect(0,195,512,61);
    const tex=new THREE.CanvasTexture(studio);tex.mapping=THREE.EquirectangularReflectionMapping;tex.colorSpace=THREE.SRGBColorSpace;
    const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromEquirectangular(tex).texture;pmrem.dispose();tex.dispose();
    ''',1)
    page=page.replace('current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true}});',
                      'current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true;if(n.material)n.material.envMapIntensity=.65}});')
    page=page.replace('fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69','-fitDistance*.30,targetY+fitDistance*.24,fitDistance*.91')
    page=page.replace('targetY+fitDistance*.18,fitDistance','targetY,fitDistance')
    page=page.replace('controls.minDistance=Math.max(fitDistance*.18,.12)','controls.minDistance=Math.max(radius*1.05,fitDistance*.18,.12)')
    page=page.replace('</head>','''<style>
    html,body{margin:0;background:transparent;color:var(--foreground,#29303b);font-family:inherit;min-height:0}
    main{padding:8px 0;width:min(640px,100%)}.kicker,.intro,.caption,.hint,.model-tabs{display:none!important}
    #model-title{font-family:inherit;font-size:18px;font-weight:600;line-height:1.3;margin:0 0 8px}.viewer{width:min(600px,100%);height:auto;min-height:0;aspect-ratio:1;background:white;border:2px solid #17191b}
    </style></head>''')
    encoded=page.encode('utf-8')
    assert len(encoded)<512*1024,('preview exceeds host cap',len(encoded))
    (PREVIEW/'m9-reference-review.html').write_bytes(encoded)
    print(json.dumps({**report,'glb_bytes':len(payload),'preview_bytes':len(encoded)},ensure_ascii=False))


if __name__=='__main__':
    build()
