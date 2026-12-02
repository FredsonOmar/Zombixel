"""Hand-authored exterior game prop, based on the user's G19 Gen5 photos.
No generative service, imported mesh, photo textures or functional internals.
Coordinates are arbitrary art units, not manufacturing dimensions.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import random

from PIL import Image, ImageDraw
from build_ak47_classic import GLB, profile, tube, box, ccw, cross, sub, unit

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'assets/weapons'
OUT = ROOT / 'output/glock19-reference'
REFERENCE = Path('C:/Users/Freds/Downloads/Referencias-3D/Armas/Glock-19-Gen5-PSP-GNR')


def curve(start, segments, steps=8):
    result = [start]
    for a, b, end in segments:
        origin = result[-1]
        for i in range(1, steps + 1):
            t = i / steps
            result.append(tuple((1-t)**3*origin[k]+3*(1-t)**2*t*a[k]+3*(1-t)*t*t*b[k]+t**3*end[k] for k in (0, 1)))
    return result


def smooth_mesh(model, name, faces, material, parent, uvs=None):
    node = model.mesh(name, faces, material, parent)
    normals = {}
    for face in faces:
        normal = cross(sub(face[1], face[0]), sub(face[2], face[0]))
        for p in face:
            key = tuple(round(v, 8) for v in p)
            old = normals.get(key, (0, 0, 0))
            normals[key] = tuple(a+b for a, b in zip(old, normal))
    prim = model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    values = [unit(normals[tuple(round(v, 8) for v in p)]) for face in faces for p in face]
    prim['attributes']['NORMAL'] = model.accessor(values, 'VEC3', 3)
    if uvs is not None:
        prim['attributes']['TEXCOORD_0'] = model.accessor(uvs, 'VEC2', 2)
    return node


def grip_images():
    rng = random.Random(1945)
    color = Image.new('RGB', (512, 512))
    color.putdata([tuple([rng.randrange(48, 55)]*3) for _ in range(512*512)])
    height = Image.new('L', (512, 512), 110)
    hd, cd = ImageDraw.Draw(height), ImageDraw.Draw(color)
    # Original moulded square stippling. Clear neck and heel, no branding.
    for y in range(96, 458, 13):
        for x in range(5, 512, 13):
            hd.rounded_rectangle((x, y, x+6, y+7), radius=1, fill=165)
            hd.rectangle((x+1, y+1, x+5, y+5), fill=190)
            cd.rounded_rectangle((x, y, x+6, y+7), radius=1, fill=(57, 57, 56))
    hp = height.load()
    normal = Image.new('RGB', height.size)
    np = normal.load()
    for y in range(512):
        for x in range(512):
            dx = (hp[(x+1)%512, y] - hp[(x-1)%512, y]) / 170
            dy = (hp[x, (y+1)%512] - hp[x, (y-1)%512]) / 170
            n = unit((-dx, dy, 1))
            np[x, y] = tuple(round((v+1)*127.5) for v in n)
    return color, normal


def build_grip(model, material, parent):
    # Rounded superellipse cross sections form front, back and both sides as
    # one continuous volume. No old M9 geometry or floating grip panels.
    rows = [( .114,.075,.423,.077),(.080,.096,.398,.082),
            (.038,.118,.371,.083),(-.012,.137,.376,.0835),
            (-.075,.153,.399,.084),(-.150,.177,.430,.085),
            (-.240,.204,.469,.086),(-.330,.226,.510,.087),
            (-.382,.229,.523,.089),(-.405,.241,.514,.086)]
    rings = []
    count = 64
    for y, front, back, width in rows:
        ring = []
        for i in range(count):
            a = -math.tau*i/count
            c, s = math.cos(a), math.sin(a)
            x = (front+back)/2 + (back-front)/2*math.copysign(abs(c)**.48, c)
            z = width*math.copysign(abs(s)**.48, s)
            ring.append((x, y, z))
        rings.append(ring)
    faces, uv = [], []
    for r, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(count):
            j = (i+1)%count
            faces.append([a[i], b[i], b[j], a[j]])
            v1 = (rows[0][0]-rows[r][0])/(rows[0][0]-rows[-1][0])
            v2 = (rows[0][0]-rows[r+1][0])/(rows[0][0]-rows[-1][0])
            uv.extend([(i/count,v1),(i/count,v2),((i+1)/count,v2),((i+1)/count,v1)])
    smooth_mesh(model, 'Rounded_stippled_grip', faces, material, parent, uv)
    model.mesh('Grip_closed_endcaps', [rings[0], rings[-1][::-1]], material, parent)


def build_slide(model, metal, recess, parent):
    # Actual alternating depth on both side faces, rather than painted stripes.
    w, bottom, top, bevel = .074, .158, .316, .016
    section = ccw([(bottom,-w+bevel),(bottom,w-bevel),(bottom+bevel,w),
                   (top-bevel,w),(top,w-bevel),(top,-w+bevel),
                   (top-bevel,-w),(bottom+bevel,-w)])
    grooves = []
    for start, count in ((-.437, 9), (.232, 8)):
        for i in range(count):
            x = start+i*.0185
            grooves.append((x,x+.0068))
    xs = {-.489,-.470,-.081,.100,.447,.463}
    for a,b in grooves:
        xs.update((a-.0012,a+.0012,b-.0012,b+.0012))
    xs = sorted(xs)
    def ring(x):
        depth = max((min(1,(x-a+.0012)/.0024,(b+.0012-x)/.0024)*.0038 for a,b in grooves if a-.0012 <= x <= b+.0012), default=0)
        end_scale = .92 if x in (xs[0],xs[-1]) else 1
        return [(x,.237+(y-.237)*end_scale,math.copysign((abs(z)-depth)*end_scale,z)) for y,z in section]
    rings = [ring(x) for x in xs]
    faces = []
    for x0,x1,a,b in zip(xs,xs[1:],rings,rings[1:]):
        for i in range(len(section)):
            j = (i+1)%len(section)
            # Upper/right inspection window, filled only by recessed exterior
            # chamber surface below. No internal mechanical reconstruction.
            window = x0>=-.081 and x1<=.100
            if window and (min(section[i][0],section[j][0])>.285 or
                           (section[i][1]<-.05 and section[j][1]<-.05)):
                continue
            faces.append([a[i],a[j],b[j],b[i]])
    faces.extend((rings[0][::-1],rings[-1]))
    model.mesh('Beveled_slide_with_cut_serrations', faces, metal, parent)
    box(model,'Window_lower_bridge',.009,.196,0,.181,.076,.148,metal,.003,parent)
    box(model,'Window_left_shoulder',.009,.307,.061,.181,.018,.026,metal,.003,parent)
    box(model,'Window_shadow',.009,.264,-.029,.181,.083,.081,recess,.003,parent)
    box(model,'Recessed_chamber_surface',.009,.285,-.010,.174,.052,.113,metal,.006,parent)
    # Shallow back plate on rear face; separate but supported by the shell.
    plate = profile(model,'Rear_cover_plate',[(-.051,.176),(.051,.176),(.053,.261),(.041,.283),(-.041,.283),(-.053,.261)],.004,recess,.003,0,parent)
    # profile's x/y -> z/y, its thickness -> x. Preserve outward winding.
    n = model.doc['nodes'][plate]
    n['rotation'] = [0,math.sin(math.pi/4),0,math.cos(math.pi/4)]
    n['translation'] = [.465,0,0]


def build():
    DEST.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    model = GLB()
    model.doc['nodes'][0]['name'] = 'G19_Gen5_VisualOnly'
    groups = {}
    for label in ('Frame','Slide','Grip','Magazine','Controls','Sights','Muzzle'):
        groups[label] = len(model.doc['nodes'])
        model.doc['nodes'].append({'name':label+'Module','children':[]})
        model.doc['nodes'][0]['children'].append(groups[label])
    metal = model.material('Graphite_satin_steel',(.065,.072,.078),.62,.38)
    polymer = model.material('Charcoal_moulded_polymer',(.036,.039,.041),0,.67)
    black = model.material('Recesses',(.008,.010,.012),.04,.68)
    controls = model.material('External_controls',(.045,.050,.054),.35,.48)
    white = model.material('Sight_paint',(.77,.79,.73),0,.52)
    color, normal = grip_images()
    texture = model.texture('Authored_polymer_stipple_basecolor',color)
    normal_texture = model.texture('Authored_polymer_stipple_normal',normal)
    grip_material = model.material('Stippled_polymer',(.80,.84,.85),0,.78,texture)
    model.doc['materials'][grip_material]['normalTexture'] = {'index':normal_texture,'scale':.60}
    frame_points = [(-.481,.152),(.457,.152)]
    frame_points += curve(frame_points[-1],[((.478,.149),(.486,.128),(.473,.112)),
        ((.448,.103),(.413,.110),(.389,.087)),((.365,.064),(.365,.032),(.378,.003))],6)[1:]
    frame_points += [(.158,-.069),(.118,-.044),(.094,.045),(.049,.071),(-.129,.094),(-.274,.097),(-.289,.111),(-.456,.112),(-.478,.126)]
    profile(model,'Sculpted_frame',frame_points,.158,polymer,.006,parent=groups['Frame'])
    profile(model,'Under_slide_seam',[(-.474,.154),(.454,.154),(.454,.159),(-.474,.159)],.148,black,.001,parent=groups['Frame'])
    build_slide(model,metal,black,groups['Slide'])
    build_grip(model,grip_material,groups['Grip'])
    guard = curve((-.164,.101),[((-.187,.080),(-.178,.014),(-.181,-.029)),
        ((-.194,-.057),(-.192,-.063),(-.171,-.063)),
        ((-.102,-.075),(.017,-.084),(.058,-.073)),
        ((.086,-.068),(.096,-.057),(.121,-.055))],10)
    left,right = [],[]
    for i,p in enumerate(guard):
        a,b = guard[max(0,i-1)],guard[min(len(guard)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        left.append((p[0]-dy/length*.012,p[1]+dx/length*.012))
        right.append((p[0]+dy/length*.012,p[1]-dx/length*.012))
    profile(model,'Open_trigger_guard',left+right[::-1],.105,polymer,.004,parent=groups['Frame'])
    trigger=curve((.033,.081),[((.047,.047),(.045,.010),(.008,-.028)),
                              ((-.005,-.038),(-.020,-.039),(-.026,-.028)),
                              ((.001,-.003),(.012,.041),(.010,.077))],8)
    profile(model,'Curved_visual_trigger',trigger,.030,controls,.002,parent=groups['Controls'])
    profile(model,'Central_trigger_insert',[(.013,.073),(.021,.072),(.022,.025),(-.001,-.019),(-.010,-.025),(.006,.023)],.010,black,.001,parent=groups['Controls'])
    profile(model,'Magazine_floorplate',[(.237,-.404),(.494,-.404),(.490,-.435),(.253,-.431),(.239,-.424)],.163,black,.005,parent=groups['Magazine'])
    profile(model,'Flared_grip_heel',[(.230,-.380),(.523,-.380),(.522,-.399),(.497,-.410),(.248,-.409),(.233,-.402)],.180,polymer,.006,parent=groups['Grip'])
    for sign in (-1,1):
        z = sign*.080
        profile(model,f'Slide_stop_{sign}',[(.104,.150),(.123,.154),(.134,.130),(.168,.127),(.171,.108),(.151,.101),(.111,.106)],.012,controls,.002,z,groups['Controls'])
        for j in range(4):
            box(model,f'Stop_rib_{sign}_{j}',.143,.111+j*.0034,sign*.087,.039,.0015,.0014,black,.0004,groups['Controls'])
        profile(model,f'Takedown_tab_{sign}',[(-.075,.136),(-.063,.141),(-.048,.104),(-.060,.100)],.012,controls,.001,z,groups['Controls'])
        tube(model,f'Frame_pin_{sign}',(-.002,.105,sign*.079),(-.002,.105,sign*.082),.010,black,24,parent=groups['Controls'])
        tube(model,f'Grip_pin_{sign}',(.332,.012,sign*.079),(.332,.012,sign*.082),.007,controls,24,parent=groups['Controls'])
        # Under-frame accessory recess, visible exterior only.
        profile(model,f'Dust_cover_rail_{sign}',[(-.455,.118),(-.292,.118),(-.284,.132),(-.451,.132)],.005,black,.001,sign*.080,groups['Frame'])
    profile(model,'Magazine_release_button',[(.116,-.015),(.171,-.003),(.183,-.039),(.128,-.051)],.008,controls,.002,.086,groups['Controls'])
    for i in range(8):
        x=.122+i*.006
        profile(model,f'Release_rib_{i}',[(x,-.014),(x+.002,-.014),(x+.013,-.043),(x+.011,-.043)],.002,black,.0003,.091,groups['Controls'])
    profile(model,'Opposite_release_inset',[(.116,-.015),(.171,-.003),(.183,-.039),(.128,-.051)],.002,polymer,.001,-.084,groups['Controls'])
    # Front recesses stop just behind their rims: this is a decorative prop.
    tube(model,'Muzzle_rim',(-.503,.266,0),(-.489,.266,0),.044,metal,64,inner=.032,parent=groups['Muzzle'])
    tube(model,'Muzzle_dark_shallow_cap',(-.498,.266,0),(-.497,.266,0),.032,black,64,parent=groups['Muzzle'])
    tube(model,'Lower_front_cap_rim',(-.498,.189,0),(-.486,.189,0),.029,black,48,parent=groups['Muzzle'])
    tube(model,'Lower_front_cap',(-.500,.189,0),(-.498,.189,0),.023,controls,48,parent=groups['Muzzle'])
    tube(model,'Lower_front_dimple',(-.501,.189,0),(-.500,.189,0),.006,black,24,parent=groups['Muzzle'])
    profile(model,'Front_sight',[(-.458,.316),(-.452,.343),(-.432,.350),(-.417,.324),(-.417,.316)],.024,controls,.002,parent=groups['Sights'])
    tube(model,'Front_sight_white_dot',(-.419,.335,0),(-.417,.335,0),.006,white,20,parent=groups['Sights'])
    for sign in (-1,1):
        profile(model,f'Rear_sight_ear_{sign}',[(.384,.316),(.395,.348),(.417,.348),(.432,.316)],.025,controls,.002,sign*.028,groups['Sights'])
        box(model,f'Rear_sight_paint_{sign}',.422,.334,sign*.016,.002,.020,.004,white,.0003,groups['Sights'])
    box(model,'Rear_sight_base',.407,.320,0,.045,.012,.076,controls,.001,groups['Sights'])
    box(model,'Rear_sight_paint_bottom',.430,.324,0,.0015,.004,.034,white,.0003,groups['Sights'])
    payload=model.save(DEST/'glock19_gen5.glb')
    refs=[]
    for name in ('01-Frente-direta-muzzle-frame-102.png','02-Traseira-direta-frame-004.png','03-Lateral-frame-002.png','04-Lateral-oposta-frame-027.png'):
        p=REFERENCE/name
        refs.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    report={'id':'glock19-gen5','label':'Glock 19 Gen5 · estudo autoral','revision':1,
        'status':'awaiting_visual_approval','file':'assets/weapons/glock19_gen5.glb',
        'recipe':'ferramentas/build_glock19_reference.py','source':'Local script-authored surface geometry; no AI generation or third-party mesh',
        'reference_images':refs,'units':'arbitrary art units; proportions estimated visually',
        'branding':'No copied trademarks, serials or lettering','runtime_integrated':False,
        'meshes':len(model.doc['meshes']),'triangles':model.triangles,'modules':list(groups),
        'sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload),
        'limitations':['Exterior cosmetic approximation, not functional geometry','No rig, animation, inventory icon or gameplay integration','Appearance awaits user approval']}
    (DEST/'glock19_gen5.asset.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    build()
