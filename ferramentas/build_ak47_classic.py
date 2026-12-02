"""Original cosmetic game mesh: classic well-preserved wood/dark-metal rifle.

No functional internals, manufacturing dimensions or mechanical simulation.
Explicit offline authoring only; does not touch gameplay or character assets.
Python stdlib + project's existing Pillow. Produces an embedded-texture GLB.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import random
import re
import struct

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'assets' / 'weapons'
PREVIEW = ROOT / 'docs' / 'main' / 'previews'


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(v):
    length = math.sqrt(sum(x*x for x in v))
    return tuple(x / length for x in v) if length > 1e-10 else (0, 0, 1)


def png_bytes(image):
    stream = io.BytesIO()
    image.save(stream, format='PNG', optimize=True)
    return stream.getvalue()


def make_wood():
    rng = random.Random(2811)
    im = Image.new('RGB', (512, 256))
    pixels = im.load()
    for y in range(im.height):
        for x in range(im.width):
            flow = y + 3.4*math.sin(x/93) + 1.3*math.sin(x/31+y/45)
            grain = 5*math.sin(flow*1.7) + 3*math.sin(flow*4.9) + 4*math.sin(flow/14)
            warmth = 8*math.sin(x/120+y/55)
            noise = rng.uniform(-1.8, 1.8)
            pixels[x, y] = tuple(max(0,min(255,round(c+grain+noise+w*warmth))) for c,w in ((112,1),(64,.65),(39,.35)))
    draw = ImageDraw.Draw(im)
    for _ in range(70):
        x0, y0 = rng.randrange(512), rng.randrange(256)
        length = rng.randrange(20, 200)
        pts = [(x,y0+round(1.5*math.sin((x-x0)/35))) for x in range(x0,min(512,x0+length))]
        draw.line(pts, fill=rng.choice(('#704426','#5e381f','#875336')), width=1)
    return im.filter(ImageFilter.GaussianBlur(.32))


def make_metal():
    rng = random.Random(734)
    im = Image.new('RGB', (256,256))
    im.putdata([tuple(max(0,min(255,c+rng.randrange(-3,4))) for c in (66,70,74)) for _ in range(256*256)])
    return im


class GLB:
    def __init__(self):
        self.data = bytearray()
        self.doc = {'asset': {'version':'2.0','generator':'Poeira e Abrigo original visual-asset authoring',
                              'copyright':'Original project artwork; no third-party art'},
                    'scene':0, 'scenes':[{'nodes':[0]}],
                    'nodes':[{'name':'AK47_Classic_VisualOnly','children':[]}],
                    'meshes':[], 'materials':[], 'accessors':[], 'bufferViews':[],
                    'images':[], 'textures':[], 'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]}
        self.triangles = 0

    def view(self, data, target=None):
        while len(self.data)%4:
            self.data.append(0)
        index = len(self.doc['bufferViews'])
        record = {'buffer':0,'byteOffset':len(self.data),'byteLength':len(data)}
        if target:
            record['target'] = target
        self.doc['bufferViews'].append(record)
        self.data.extend(data)
        return index

    def texture(self, name, image):
        index = len(self.doc['images'])
        self.doc['images'].append({'name':name,'mimeType':'image/png','bufferView':self.view(png_bytes(image))})
        self.doc['textures'].append({'sampler':0,'source':index})
        return index

    def material(self, name, color, metallic, roughness, texture=None):
        pbr = {'baseColorFactor':[*color,1], 'metallicFactor':metallic,'roughnessFactor':roughness}
        if texture is not None:
            pbr['baseColorTexture'] = {'index':texture}
        self.doc['materials'].append({'name':name,'pbrMetallicRoughness':pbr})
        return len(self.doc['materials'])-1

    def accessor(self, values, kind, dimensions, component=5126, target=34962, bounds=False):
        flat = [v for row in values for v in row] if dimensions>1 else values
        view = self.view(struct.pack('<'+('f' if component==5126 else 'I')*len(flat),*flat), target)
        result = {'bufferView':view,'componentType':component,'count':len(values),'type':kind}
        if bounds:
            result['min'] = [min(row[i] for row in values) for i in range(dimensions)]
            result['max'] = [max(row[i] for row in values) for i in range(dimensions)]
        self.doc['accessors'].append(result)
        return len(self.doc['accessors'])-1

    def mesh(self, name, faces, material, parent=0):
        positions, normals, uvs, indices = [], [], [], []
        for face in faces:
            normal = unit(cross(sub(face[1],face[0]),sub(face[2],face[0])))
            start = len(positions)
            positions.extend(face)
            normals.extend([normal]*len(face))
            for x,y,z in face:
                # Directional triplanar-like UVs, baked on each face.
                if abs(normal[2])>.45:
                    uvs.append((x*2.3, y*3.1))
                elif abs(normal[1])>.45:
                    uvs.append((x*2.3,z*4))
                else:
                    uvs.append((z*4,y*3.1))
            for i in range(1,len(face)-1):
                indices.extend((start,start+i,start+i+1))
        self.triangles += len(indices)//3
        primitive = {'attributes':{'POSITION':self.accessor(positions,'VEC3',3,bounds=True),
                                    'NORMAL':self.accessor(normals,'VEC3',3),
                                    'TEXCOORD_0':self.accessor(uvs,'VEC2',2)},
                     'indices':self.accessor(indices,'SCALAR',1,5125,34963),'material':material}
        mesh_index = len(self.doc['meshes'])
        self.doc['meshes'].append({'name':name,'primitives':[primitive]})
        node_index = len(self.doc['nodes'])
        self.doc['nodes'].append({'name':name,'mesh':mesh_index})
        self.doc['nodes'][parent].setdefault('children',[]).append(node_index)
        return node_index

    def save(self, path):
        self.doc['buffers'] = [{'byteLength':len(self.data)}]
        content = json.dumps(self.doc,separators=(',',':')).encode()
        content += b' '*((-len(content))%4)
        binary = bytes(self.data)+b'\0'*((-len(self.data))%4)
        payload = struct.pack('<III',0x46546c67,2,12+8+len(content)+8+len(binary))
        payload += struct.pack('<II',len(content),0x4e4f534a)+content
        payload += struct.pack('<II',len(binary),0x004e4942)+binary
        path.write_bytes(payload)
        return payload


def ccw(poly):
    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
    return poly if area>0 else poly[::-1]


def triangulate(poly):
    remaining = list(range(len(poly)))
    result = []
    def turn(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    while len(remaining)>3:
        for index in range(len(remaining)):
            ids = [remaining[index-1],remaining[index],remaining[(index+1)%len(remaining)]]
            a,b,c = [poly[i] for i in ids]
            if turn(a,b,c)<1e-10:
                continue
            if any(all(turn(*edge,p)>=-1e-10 for edge in ((a,b),(b,c),(c,a))) for k,p in enumerate(poly) if k in remaining and k not in ids):
                continue
            result.append(ids)
            del remaining[index]
            break
        else:
            raise ValueError('Could not triangulate original profile')
    result.append(remaining)
    return result


def profile(model, name, poly, width, material, bevel=.002, center_z=0, parent=0):
    poly = ccw(list(poly))
    # Offset each profile vertex towards its adjacent inward normals.
    inset = []
    for index,p in enumerate(poly):
        prev,nxt = poly[index-1],poly[(index+1)%len(poly)]
        a,b = unit((p[0]-prev[0],p[1]-prev[1],0)),unit((nxt[0]-p[0],nxt[1]-p[1],0))
        n1,n2 = (-a[1],a[0]),(-b[1],b[0])
        factor = bevel/max(.35,1+n1[0]*n2[0]+n1[1]*n2[1])
        inset.append((p[0]+(n1[0]+n2[0])*factor,p[1]+(n1[1]+n2[1])*factor))
    rings = [[(x,y,center_z+z) for x,y in points] for z,points in
             ((-width/2,inset),(-width/2+bevel,poly),(width/2-bevel,poly),(width/2,inset))]
    faces = []
    for a,b in zip(rings,rings[1:]):
        for i in range(len(poly)):
            j = (i+1)%len(poly)
            faces.append([a[i],a[j],b[j],b[i]])
    for tri in triangulate(inset):
        faces.append([rings[0][i] for i in tri[::-1]])
        faces.append([rings[-1][i] for i in tri])
    return model.mesh(name,faces,material,parent)


def box(model,name,x,y,z,sx,sy,sz,material,bevel=.001,parent=0):
    return profile(model,name,[(x-sx/2,y-sy/2),(x+sx/2,y-sy/2),(x+sx/2,y+sy/2),(x-sx/2,y+sy/2)],sz,material,bevel,z,parent)


def tube(model,name,a,b,radius,material,sides=24,inner=0,parent=0):
    axis = unit(sub(b,a))
    helper = (0,1,0) if abs(axis[1])<.9 else (1,0,0)
    u = unit(cross(axis,helper))
    v = cross(axis,u)
    def ring(center,r):
        return [tuple(center[j]+r*(u[j]*math.cos(i*math.tau/sides)+v[j]*math.sin(i*math.tau/sides)) for j in range(3)) for i in range(sides)]
    ra,rb = ring(a,radius),ring(b,radius)
    faces = []
    for i in range(sides):
        j = (i+1)%sides
        faces.append([ra[i],ra[j],rb[j],rb[i]])
    if inner:
        ia,ib = ring(a,inner),ring(b,inner)
        for i in range(sides):
            j=(i+1)%sides
            faces.extend(([ia[i],ib[i],ib[j],ia[j]],[ra[i],ia[i],ia[j],ra[j]],[rb[i],rb[j],ib[j],ib[i]]))
    else:
        faces.extend((ra[::-1],rb))
    return model.mesh(name,faces,material,parent)


def path_rod(model,name,points,radius,material,parent=0):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        tube(model,f'{name}_{i:02}',a,b,radius,material,10,parent=parent)


def group_modules(model):
    """Semantic visual subtrees, no mechanics or accessory compatibility rules."""
    groups = {}
    for name in ('Stock','Receiver','Grip','Magazine','Handguard','Barrel','Sight'):
        groups[name] = len(model.doc['nodes'])
        model.doc['nodes'].append({'name':name+'Module','children':[],
                                   'extras':{'role':'replaceable_visual_module'}})
    original_children = model.doc['nodes'][0]['children'][:]
    for index in original_children:
        name = model.doc['nodes'][index]['name']
        if name.startswith(('Wood_stock','Stock_')):
            group = 'Stock'
        elif name.startswith(('Wood_pistol_grip','Dark_pistol_grip','Grip_')):
            group = 'Grip'
        elif name.startswith('Magazine'):
            group = 'Magazine'
        elif name.startswith(('Wood_lower_handguard','Wood_upper_handguard','Handguard_','Front_sling')):
            group = 'Handguard'
        elif name.startswith(('Front_sight','Rear_sight','Rear_notch')):
            group = 'Sight'
        elif name.startswith(('Barrel','Gas_','Muzzle','Underbarrel')):
            group = 'Barrel'
        else:
            group = 'Receiver'
        model.doc['nodes'][groups[group]]['children'].append(index)
    model.doc['nodes'][0]['children'] = list(groups.values())


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    PREVIEW.mkdir(parents=True,exist_ok=True)
    model = GLB()
    wood_img = make_wood().resize((256,128),Image.Resampling.LANCZOS)
    metal_img = make_metal().resize((64,64),Image.Resampling.LANCZOS)
    wood = model.material('Walnut_lacquer_well_preserved',(.65,.50,.40),0,.48,model.texture('Original_wood_grain',wood_img))
    steel = model.material('Dark_blued_steel',(.42,.47,.52),.75,.42,model.texture('Original_blued_metal',metal_img))
    satin = model.material('Machined_edges',(.25,.28,.30),.85,.31)
    dark = model.material('Recesses',(.038,.044,.048),.42,.50)
    rubber = model.material('Dark_butt_plate',(.055,.055,.05),0,.65)
    grip_material = model.material('Dark_textured_grip',(.018,.016,.014),0,.66)

    # Large silhouette parts; all cosmetic closed solids, no functional internals.
    # Photo-guided silhouette: sloping wooden stock with a low rear heel,
    # narrower neck, dark curved grip and a broader curved magazine.
    profile(model,'Wood_stock',[(-.514,-.084),(-.535,.061),(-.460,.076),
            (-.305,.102),(-.247,.121),(-.205,.119),(-.205,.063),
            (-.278,.046),(-.395,-.019),(-.497,-.082)],.050,wood,.006)
    profile(model,'Stock_butt_plate',[(-.519,-.086),(-.541,.061),(-.532,.064),(-.509,-.083)],.052,rubber,.0015)
    box(model,'Stock_rear_ferrule',-.207,.087,0,.022,.055,.052,steel)
    profile(model,'Receiver_shell',[(-.205,.049),(.097,.049),(.115,.077),(.109,.139),(-.188,.139),(-.205,.121)],.058,steel,.002)
    # Domed sheet cover made as an elliptical half section, along the length.
    faces=[]
    for i in range(12):
        t0,t1=i*math.pi/12,(i+1)*math.pi/12
        a=(.029*math.cos(t0),.014*math.sin(t0))
        b=(.029*math.cos(t1),.014*math.sin(t1))
        faces.append([(-.193,.137+a[1],a[0]),(.105,.137+a[1],a[0]),(.105,.137+b[1],b[0]),(-.193,.137+b[1],b[0])])
    # These cosmetic cover ends meet the closed receiver shell.
    model.mesh('Rounded_dust_cover',faces,steel)
    box(model,'Receiver_lower_seam',-.045,.052,.0304,.270,.007,.003,satin,.0006)
    box(model,'Receiver_left_seam',-.045,.052,-.0304,.270,.007,.003,steel,.0006)
    box(model,'Dust_cover_edge',-.045,.138,.0303,.275,.003,.002,satin,.0004)
    for side in (-1,1):
        # Pins, rivets and a recessed stamped panel are actual geometry.
        profile(model,f'Stamped_side_panel_{side}',[(-.162,.069),(-.047,.069),(-.04,.099),(-.151,.099)],.0014,dark,.0004,side*.0299)
        for i,(x,y) in enumerate(((-.183,.112),(-.17,.064),(.079,.066),(.08,.119),(-.128,.105))):
            tube(model,f'Cosmetic_rivet_{side}_{i}',(x,y,side*.030),(x,y,side*.0317),.0028,satin,12)
    # Visible nonfunctional lever and charging-handle silhouette.
    profile(model,'Selector_lever',[(-.135,.108),(.024,.101),(.036,.095),(.022,.088),(-.133,.101)],.003,steel,.0007,.033)
    tube(model,'Selector_pivot',(-.135,.104,.032),(-.135,.104,.037),.005,satin,16)
    box(model,'Ejection_dark_inset',.041,.124,.0305,.089,.015,.0014,dark,.0004)
    tube(model,'Charging_handle',(.071,.117,.031),(.071,.117,.048),.004,steel,16)
    box(model,'Charging_tab',.076,.117,.049,.019,.008,.006,satin,.001)
    # Dark grip, independent of wood stock/furniture as in the supplied photo.
    profile(model,'Dark_pistol_grip',[(-.146,.050),(-.094,.047),(-.095,.028),
            (-.111,.016),(-.122,-.015),(-.130,-.055),(-.140,-.080),
            (-.164,-.084),(-.181,-.072),(-.180,-.055),(-.162,.004)],.039,grip_material,.005)
    box(model,'Grip_cap',-.151,-.079,0,.037,.009,.039,dark,.002)
    for side in (-1,1):
        # Bounded embossed grip panels, not photographed/pasted texture art.
        profile(model,f'Grip_textured_panel_{side}',[(-.151,.010),(-.127,.012),
                (-.141,-.059),(-.162,-.064),(-.167,-.053)],.0016,grip_material,.0004,side*.0196)
        for line in range(6):
            yy=-.006-line*.008
            xx=-.143-line*.002
            path_rod(model,f'Grip_checkering_{side}_{line}',[(xx-.010,yy-.005,side*.0208),
                     (xx+.008,yy+.004,side*.0208)],.00055,dark)
    for side in (-1,1):
        tube(model,f'Grip_screw_{side}',(-.132,-.013,side*.018),(-.132,-.013,side*.020),.004,satin,16)
        box(model,f'Grip_screw_slot_{side}',-.132,-.013,side*.0204,.005,.0008,.0006,dark,.0001)
    # Trigger guard: open negative space, not a filled black rectangle.
    path_rod(model,'Trigger_guard',[(-.106,.047,0),(-.107,.007,0),(-.094,-.006,0),(-.038,-.006,0),(-.024,.006,0),(-.019,.048,0)],.0037,steel)
    path_rod(model,'Cosmetic_trigger',[(-.069,.046,0),(-.07,.025,0),(-.079,.012,0)],.0030,satin)
    # Curved steel magazine, its own named scene node for future visual work.
    mag_outline=[]
    for t in (0,.125,.25,.375,.5,.625,.75,.875,1):
        cx=.027+.143*t*t
        cy=.054-.240*t
        mag_outline.append((cx-.041+.004*t,cy))
    for t in (1,.875,.75,.625,.5,.375,.25,.125,0):
        cx=.027+.143*t*t
        cy=.054-.240*t
        mag_outline.append((cx+.041-.004*t,cy))
    mag = profile(model,'Magazine_visual',mag_outline,.045,steel,.002)
    for side in (-1,1):
        for rib in (-.017,0,.017):
            points=[]
            for t in (.12,.22,.32,.42,.52,.62,.72,.82,.94):
                points.append((.027+.143*t*t+rib,.054-.240*t,side*.0232))
            path_rod(model,f'Magazine_pressed_rib_{side}_{rib}',points,.0011,steel,parent=mag)
    profile(model,'Magazine_floorplate',[(.133,-.181),(.207,-.188),(.211,-.197),(.136,-.190)],.051,dark,.001,parent=mag)
    # Separate lower and upper wooden furniture, restrained grain.
    profile(model,'Wood_lower_handguard',[(.109,.061),(.141,.058),(.270,.064),
            (.290,.075),(.293,.087),(.289,.117),(.265,.124),(.132,.120),(.113,.108)],.058,wood,.007)
    profile(model,'Wood_upper_handguard',[(.136,.130),(.269,.130),(.274,.143),
            (.265,.156),(.151,.156),(.136,.149)],.043,wood,.005)
    box(model,'Handguard_rear_band',.12,.095,0,.015,.055,.059,steel,.001)
    box(model,'Handguard_front_band',.285,.094,0,.014,.056,.058,steel,.001)
    for side in (-1,1):
        for i in range(3):
            box(model,f'Handguard_vent_{side}_{i}',.16+i*.032,.119,side*.0213,.019,.004,.002,dark,.0007)
    tube(model,'Barrel',(.283,.104,0),(.51,.104,0),.0092,steel)
    tube(model,'Gas_tube',(.27,.143,0),(.365,.143,0),.0085,steel)
    profile(model,'Gas_block',[(.337,.098),(.356,.098),(.361,.151),(.346,.151)],.032,steel,.001)
    tube(model,'Gas_block_band',(.341,.104,0),(.357,.104,0),.016,steel,24)
    tube(model,'Muzzle_collar',(.485,.104,0),(.514,.104,0),.0135,steel,24,inner=.007)
    tube(model,'Muzzle_rim',(.509,.104,0),(.517,.104,0),.014,satin,24,inner=.007)
    # Barrel bore is a shallow dark visual recess, never a functional channel.
    tube(model,'Muzzle_dark_recess',(.491,.104,0),(.493,.104,0),.0071,dark,24)
    tube(model,'Underbarrel_rod',(.285,.082,0),(.476,.082,0),.0029,satin,12)
    tube(model,'Front_sight_band',(.445,.104,0),(.461,.104,0),.015,steel,24)
    profile(model,'Front_sight_tower',[(.446,.106),(.461,.106),(.461,.164),(.451,.173),(.446,.163)],.014,steel,.001)
    # Open sight hood, ring axis aligned along the visual barrel.
    tube(model,'Front_sight_hood',(.449,.174,0),(.459,.174,0),.014,steel,28,inner=.010)
    box(model,'Front_sight_post',.453,.168,0,.005,.016,.0025,satin,.0004)
    box(model,'Rear_sight_base',.105,.151,0,.047,.014,.033,steel,.001)
    box(model,'Rear_sight_leaf',.091,.162,0,.061,.006,.014,satin,.001)
    for side in (-1,1):
        box(model,f'Rear_notch_ear_{side}',.065,.169,side*.006,.008,.010,.004,steel,.0006)
    # Restrained edge accents only; no rust, branding or excessive scratches.
    box(model,'Stock_sling_mount',-.426,-.010,-.026,.018,.008,.006,steel,.001)
    tube(model,'Front_sling_eye',(.287,.095,-.037),(.293,.095,-.037),.008,steel,16,inner=.004)

    group_modules(model)
    payload = model.save(DEST/'ak47_classic.glb')
    report = {'id':'ak47-classic','label':'AK-47 autoral · referência fotográfica',
              'revision':2,'visual_reference':'User-supplied photo image_d84052.png; visual proportions only. No photo pixels or third-party geometry copied.',
              'file':'assets/weapons/ak47_classic.glb','status':'awaiting_visual_approval',
              'runtime_integrated':False,'appearance':'Downward sloping walnut stock, dark textured grip, broader curved steel magazine, rounded wooden handguard; photo-guided cosmetic silhouette.',
              'purpose':'Cosmetic game mesh only. Original approximate silhouette; not a mechanical or manufacturing model.',
              'recipe':'ferramentas/build_ak47_classic.py','source':'Original authored geometry and procedural textures; no downloaded model or artwork.',
              'license':'Original project artwork; no new third-party source.',
              'meshes':len(model.doc['meshes']),'triangles':model.triangles,'sha256':hashlib.sha256(payload).hexdigest(),
              'separate_visual_nodes':['Wood_stock','Receiver_shell','Wood_lower_handguard','Dark_pistol_grip','Magazine_visual','Barrel','Front_sight_hood'],
              'customization_modules':['StockModule','ReceiverModule','GripModule','MagazineModule','HandguardModule','BarrelModule','SightModule'],
              'textures':'Two original PNG material maps embedded in GLB; not loose standalone images.',
              'not_in_scope':['Character poses','Hand fitting','Reload animation','Inventory icon','Gameplay stats','Functional internals']}
    (DEST/'ak47_classic.asset.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    # Reuse the project's proven offline renderer, replacing only its model JSON.
    template=(ROOT/'ferramentas'/'interactive_model_viewer.template.html').read_text(encoding='utf-8')
    data={'ak47-classic':{'label':report['label'],'description':'Proposta · modelo visual separado · não integrado ao jogo',
                           'gzip':base64.b64encode(gzip.compress(payload,mtime=0)).decode()}}
    page,count=re.subn(r'(<script id="viewer-models" type="application/json">).*?(</script>)',
                       lambda m:m[1]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+m[2],template,count=1,flags=re.S)
    assert count==1
    page=page.replace('#e9eade','#ffffff')
    page=page.replace('current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true}});',
        'current.traverse(n=>{if(n.isMesh){n.castShadow=true;n.receiveShadow=true;if(n.material)n.material.envMapIntensity=.40}});')
    lighting_anchor='renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;'
    assert page.count(lighting_anchor)==1
    page=page.replace(lighting_anchor,lighting_anchor+'''
   const studio=document.createElement('canvas');studio.width=256;studio.height=128;
   const paint=studio.getContext('2d');paint.fillStyle='#b5bbc4';paint.fillRect(0,0,256,128);
   paint.fillStyle='#f6eee3';paint.fillRect(12,5,72,48);paint.fillStyle='#ffffff';paint.fillRect(140,10,64,64);
   paint.fillStyle='#5a616c';paint.fillRect(0,90,256,38);
   const studioTexture=new THREE.CanvasTexture(studio);studioTexture.mapping=THREE.EquirectangularReflectionMapping;studioTexture.colorSpace=THREE.SRGBColorSpace;
   const pmrem=new THREE.PMREMGenerator(renderer);const studioMap=pmrem.fromEquirectangular(studioTexture);
   scene.environment=studioMap.texture;pmrem.dispose();studioTexture.dispose();
''',1)
    page=page.replace('controls.maxPolarAngle=Math.PI-.035','controls.maxPolarAngle=Math.PI/2-.035')
    page=page.replace('controls.minDistance=Math.max(fitDistance*.18,.12)','controls.minDistance=Math.max(radius*1.05,fitDistance*.18,.12)')
    page=page.replace('fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69','fitDistance*.24,targetY+fitDistance*.30,fitDistance*.92')
    page=page.replace('</head>','''<style>
    html,body{margin:0;background:transparent;color:var(--foreground,#26362e);font-family:inherit;min-height:0}
    main{padding:12px;width:min(760px,100%)}.kicker,.intro,.caption,.hint,.model-tabs,.views{display:none!important}
    #model-title{font-family:inherit;font-size:20px;font-weight:600;letter-spacing:0;line-height:1.25;margin:0 0 10px}
    .viewer{width:min(600px,100%);height:auto;min-height:0;aspect-ratio:1;box-sizing:border-box;border:3px solid #111;background:white}
    .review-note{font-size:13px;max-width:580px;color:var(--muted-foreground,#68736a);margin:9px 0 0}
    </style></head>''')
    page=page.replace('</section>','</section><p class="review-note">Madeira marrom e metal escuro · pouco desgaste · sem marcas. Arraste para girar; use a roda para aproximar. Modelo visual em avaliação, ainda não integrado ao jogo.</p>')
    encoded=page.encode('utf-8')
    # The compact widget must not exceed the desktop's conservative cap.
    assert len(encoded)<512*1024, f'Inline preview too large: {len(encoded)}'
    preview_path=PREVIEW/'ak47-classic-review.html'
    preview_path.write_bytes(encoded)
    print(json.dumps({**report,'glb_bytes':len(payload),'preview_bytes':len(encoded),'preview':str(preview_path)},ensure_ascii=False))


if __name__=='__main__':
    build()
