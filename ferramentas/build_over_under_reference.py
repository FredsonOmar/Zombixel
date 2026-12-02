"""Photo-guided cosmetic over-under shotgun prop, in arbitrary game units.

Original surface geometry and procedural walnut; no functional internals,
manufacturing specification, gameplay integration or changes to earlier assets.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from build_ak47_classic import GLB, box, cross, profile, sub, tube, unit
from build_m9_reference import bezier

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'assets/weapons'
OUT = ROOT / 'output/over-under-reference'


def point(x, y, z=0):
    return ((x-505)/910, (130-y)/910, z)


def walnut():
    """Longitudinal, warped grain and broad walnut figure, not photo pixels."""
    rng = random.Random(9326)
    image = Image.new('RGB', (512, 256))
    pixels = image.load()
    for y in range(256):
        for x in range(512):
            flow = y + 23*math.sin(x/139+y/91) + 8*math.sin(x/59+y/47)
            figure = math.sin(flow*.043 + 2.7*math.sin(x/122))
            veins = abs(math.sin(flow*.29 + 1.6*math.sin(x/77)))**22
            fine = 1.1*math.sin(flow*2.5) + .8*math.sin(flow*6.4)
            tone = 14*figure - 10*veins + fine + rng.uniform(-1.5, 1.5)
            glow = 5*math.sin(x/110 + y/60)
            pixels[x,y] = tuple(round(max(0,min(255,c+tone*k+glow)))
                                for c,k in ((93,1.0),(53,.66),(30,.42)))
    return image.filter(ImageFilter.GaussianBlur(.3))


def soften(model, node, flat_x_caps=False):
    """Weld normals only, preserving distinct face-corner UVs and positions."""
    primitive = model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    def read(index):
        accessor = model.doc['accessors'][index]
        view = model.doc['bufferViews'][accessor['bufferView']]
        return list(struct.iter_unpack('<fff', model.data[view['byteOffset']:view['byteOffset']+view['byteLength']]))
    positions = read(primitive['attributes']['POSITION'])
    normals = read(primitive['attributes']['NORMAL'])
    summed = {}
    keys = []
    for p,n in zip(positions,normals):
        key = tuple(round(v,7) for v in p)
        if flat_x_caps and abs(n[0]) > .98:
            key += ('cap', round(n[0]))
        keys.append(key)
        acc = summed.setdefault(key,[0.,0.,0.])
        for k in range(3):
            acc[k] += n[k]
    primitive['attributes']['NORMAL'] = model.accessor([unit(summed[key]) for key in keys], 'VEC3', 3)


def loft(model, name, sections, material, parent, exponent=.65, joint_curve=None, open_caps=False,
         joint_lip=False):
    """Rounded continuous volume; sections are reference x/top/bottom/depth."""
    sampled = []
    for i,(a,b) in enumerate(zip(sections,sections[1:])):
        prev = sections[max(i-1,0)]
        nxt = sections[min(i+2,len(sections)-1)]
        span = b[0]-a[0]
        for j in range(max(3,math.ceil(span/12))):
            t=j/max(3,math.ceil(span/12))
            row=[a[0]+span*t]
            for k in (1,2,3):
                m0=(b[k]-prev[k])/(b[0]-prev[0])*span
                m1=(nxt[k]-a[k])/(nxt[0]-a[0])*span
                row.append((2*t**3-3*t*t+1)*a[k]+(t**3-2*t*t+t)*m0+(-2*t**3+3*t*t)*b[k]+(t**3-t*t)*m1)
            sampled.append(row)
    sampled.append(sections[-1])
    rings = []
    for x,top,bottom,depth in sampled:
        cx,cy,_ = point(x,(top+bottom)/2)
        ry = (bottom-top)/1820
        ring=[]
        for i in range(40):
            t=i*math.tau/40
            yy=cy+ry*math.copysign(abs(math.cos(t))**exponent,math.cos(t))
            zz=depth/2*math.copysign(abs(math.sin(t))**exponent,math.sin(t))
            xx=cx
            if joint_curve:
                image_y=130-yy*910
                curve=24*math.sqrt(max(0,1-((image_y-83)/28)**2))
                fade=max(0,min(1,(510-x)/57))**2 if joint_curve=='wood' else 1
                xx+=curve*fade/910
            if joint_lip:
                image_y=130-yy*910
                radius=math.hypot(5,15)+.60
                boundary=452+math.sqrt(max(0,radius*radius-(image_y-95)**2))
                weight=max(0,min(1,(455-x)/11))
                xx=xx*(1-weight)+point(boundary,0)[0]*weight
            ring.append((xx,yy,zz))
        rings.append(ring)
    faces = []
    for a,b in zip(rings,rings[1:]):
        for i in range(40):
            j=(i+1)%40
            faces.append([a[i],a[j],b[j],b[i]])
    if not open_caps:
        faces.extend((rings[0][::-1],rings[-1]))

    node = model.mesh(name,faces,material,parent)
    soften(model,node)
    primitive = model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    xmin,xmax = point(sections[0][0],0)[0],point(sections[-1][0],0)[0]
    ymin=min(p[1] for ring in rings for p in ring)
    ymax=max(p[1] for ring in rings for p in ring)
    uv=[((p[0]-xmin)/(xmax-xmin),(p[1]-ymin)/(ymax-ymin)) for face in faces for p in face]
    primitive['attributes']['TEXCOORD_0']=model.accessor(uv,'VEC2',2)
    return node


def shape(model,name,points,width,material,parent,bevel=.002,z=0):
    return profile(model,name,[point(x,y)[:2] for x,y in points],width,material,bevel,z,parent)


def band(model,name,points,thickness,depth,material,parent):
    left,right=[],[]
    for i,p in enumerate(points):
        a,b=points[max(0,i-1)],points[min(len(points)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        nx,ny=-dy/length*thickness/2,dx/length*thickness/2
        left.append((p[0]+nx,p[1]+ny));right.append((p[0]-nx,p[1]-ny))
    return shape(model,name,left+right[::-1],depth,material,parent,.00055)


def relocate_meshes(model, parent, origin):
    """Move authored positions into a real pivot's local space, preserving UVs."""
    for index in model.doc['nodes'][parent].get('children',[]):
        node=model.doc['nodes'][index]
        if 'mesh' in node:
            primitive=model.doc['meshes'][node['mesh']]['primitives'][0]
            accessor=model.doc['accessors'][primitive['attributes']['POSITION']]
            view=model.doc['bufferViews'][accessor['bufferView']]
            positions=list(struct.iter_unpack('<fff',model.data[view['byteOffset']:view['byteOffset']+view['byteLength']]))
            primitive['attributes']['POSITION']=model.accessor([sub(p,origin) for p in positions],'VEC3',3,bounds=True)
        relocate_meshes(model,index,origin)


def refine_plate_tail(model,node,start_x=326):
    """Add local face samples so seating the corners cannot bury a broad face."""
    primitive=model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    def read(index,fmt):
        accessor=model.doc['accessors'][index]
        view=model.doc['bufferViews'][accessor['bufferView']]
        return list(struct.iter_unpack(fmt,model.data[view['byteOffset']:view['byteOffset']+view['byteLength']]))
    points=read(primitive['attributes']['POSITION'],'<fff')
    normals=read(primitive['attributes']['NORMAL'],'<fff')
    uvs=read(primitive['attributes']['TEXCOORD_0'],'<ff')
    vertices=[p+n+uv for p,n,uv in zip(points,normals,uvs)]
    indices=[i[0] for i in read(primitive['indices'],'<I')]
    faces=[[vertices[j] for j in indices[i:i+3]] for i in range(0,len(indices),3)]
    cuts=[(0,point(x,0)[0]) for x in range(start_x,371,4)]+[(1,z) for z in (-.008,0,.008)]
    for axis,cut in cuts:
        divided=[]
        for face in faces:
            if min(v[0] for v in face)>=point(370,0)[0] or not min(v[axis] for v in face)<cut<max(v[axis] for v in face):
                divided.append(face)
                continue
            for sign in (-1,1):
                poly=[]
                for a,b in zip(face,face[1:]+face[:1]):
                    if sign*(a[axis]-cut)>=0:
                        poly.append(a)
                    if (a[axis]-cut)*(b[axis]-cut)<0:
                        t=(cut-a[axis])/(b[axis]-a[axis])
                        poly.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
                for i in range(1,len(poly)-1):
                    divided.append([poly[0],poly[i],poly[i+1]])
        faces=divided
    flat=[v for face in faces for v in face]
    primitive['attributes']['POSITION']=model.accessor([v[:3] for v in flat],'VEC3',3,bounds=True)
    primitive['attributes']['NORMAL']=model.accessor([unit(v[3:6]) for v in flat],'VEC3',3)
    primitive['attributes']['TEXCOORD_0']=model.accessor([v[6:] for v in flat],'VEC2',2)
    primitive['indices']=model.accessor(list(range(len(flat))),'SCALAR',1,5125,34963)
    model.triangles+=len(faces)-len(indices)//3


def seat_stock_tail(model,node,source_y=None,seating_height=.0019):
    """Fit the plate and handle tail to the existing wood, not a guessed slope."""
    if not hasattr(model,'_stock_support_triangles'):
        triangles=[]
        for part in model.doc['nodes']:
            if part['name'] not in ('Sculpted_walnut_stock','Stock_neck_dark_join','Contoured_receiver'):
                continue
            primitive=model.doc['meshes'][part['mesh']]['primitives'][0]
            def read(index,fmt):
                accessor=model.doc['accessors'][index]
                view=model.doc['bufferViews'][accessor['bufferView']]
                return list(struct.iter_unpack(fmt,model.data[view['byteOffset']:view['byteOffset']+view['byteLength']]))
            points=read(primitive['attributes']['POSITION'],'<fff')
            indices=[i[0] for i in read(primitive['indices'],'<I')]
            triangles.extend([points[j] for j in indices[i:i+3]] for i in range(0,len(indices),3))
        model._stock_support_triangles=triangles
    primitive=model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    accessor=model.doc['accessors'][primitive['attributes']['POSITION']]
    view=model.doc['bufferViews'][accessor['bufferView']]
    positions=list(struct.iter_unpack('<fff',model.data[view['byteOffset']:view['byteOffset']+view['byteLength']]))
    normal_accessor=model.doc['accessors'][primitive['attributes']['NORMAL']]
    normal_view=model.doc['bufferViews'][normal_accessor['bufferView']]
    normals=list(struct.iter_unpack('<fff',model.data[normal_view['byteOffset']:normal_view['byteOffset']+normal_view['byteLength']]))
    result=[]
    result_normals=[]
    changed=False
    for (x,y,z),normal in zip(positions,normals):
        weight=max(0,min(1,(point(370,0)[0]-x)/(20/910)))
        if weight:
            sample_z=0.0 if model.doc['nodes'][node]['name'].startswith('Top_lever_') else z
            heights=[]
            for a,b,c in model._stock_support_triangles:
                if not min(a[0],b[0],c[0])-1e-7<=x<=max(a[0],b[0],c[0])+1e-7:
                    continue
                den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
                if abs(den)<1e-13:
                    continue
                u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(sample_z-c[2]))/den
                v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(sample_z-c[2]))/den
                if min(u,v,1-u-v)>=-1e-6:
                    gx=((b[2]-c[2])*(a[1]-c[1])+(c[2]-a[2])*(b[1]-c[1]))/den
                    gz=((c[0]-b[0])*(a[1]-c[1])+(a[0]-c[0])*(b[1]-c[1]))/den
                    heights.append((u*a[1]+v*b[1]+(1-u-v)*c[1],gx,gz))
            if not heights:
                raise ValueError(f'Missing tail support for {model.doc["nodes"][node]["name"]} at {(x,z)}')
            previous_center=(point(0,53.8)[1]-max(0,min(1,(point(385,0)[0]-x)/(61/910)))*14/910
                             if source_y is None else point(0,source_y)[1])
            height,gx,gz=max(heights)
            delta=height+seating_height-previous_center
            dx=weight*(gx-(14/61 if source_y is None else 0))
            if weight<1:
                dx-=delta/(20/910)
            dz=weight*gz if sample_z==z else 0.0
            normal=unit((normal[0]-dx*normal[1],normal[1],normal[2]-dz*normal[1]))
            y+=weight*delta
            changed=True
        result.append((x,y,z))
        result_normals.append(normal)
    if changed:
        primitive['attributes']['POSITION']=model.accessor(result,'VEC3',3,bounds=True)
        primitive['attributes']['NORMAL']=model.accessor(result_normals,'VEC3',3)


def top_plate(model, name, outline, image_y, thickness, material, parent, bevel=.0006):
    """A shaped X/Z face with real thickness, not a side-view silhouette."""
    node=profile(model,name,[(point(x,0)[0],-z) for x,z in outline],thickness,material,bevel,
                 point(0,image_y)[1],parent)
    primitive=model.doc['meshes'][model.doc['nodes'][node]['mesh']]['primitives'][0]
    rear_panel=name=='Top_rear_textured_panel' or name.startswith('Top_rear_panel_rib_')
    if name=='Top_tang_plate':
        refine_plate_tail(model,node)
    elif rear_panel:
        refine_plate_tail(model,node,start_x=308)
    original_positions=None
    for attribute in ('POSITION','NORMAL'):
        accessor=model.doc['accessors'][primitive['attributes'][attribute]]
        view=model.doc['bufferViews'][accessor['bufferView']]
        original=list(struct.iter_unpack('<fff',model.data[view['byteOffset']:view['byteOffset']+view['byteLength']]))
        transformed=[(x,z,-y) for x,y,z in original]
        if name=='Top_tang_plate' or name.startswith('Top_lever_'):
            if attribute=='POSITION':
                original_positions=transformed[:]
                transformed=[(x,y-max(0,min(1,(point(385,0)[0]-x)/(61/910)))*14/910,z)
                             for x,y,z in transformed]
            else:
                transformed=[unit((n[0]-(14/61)*n[1],n[1],n[2])) if p[0]<point(385,0)[0] else n
                             for p,n in zip(original_positions,transformed)]
        primitive['attributes'][attribute]=model.accessor(transformed,'VEC3',3,bounds=attribute=='POSITION')
    if name=='Top_tang_plate' or name.startswith('Top_lever_'):
        seat_stock_tail(model,node)
    elif rear_panel:
        seat_stock_tail(model,node,source_y=image_y,
                        seating_height=.00165 if name=='Top_rear_textured_panel' else .0035)
    return node


def receiver_outline():
    """One flowing outer silhouette; the lower joint is not a glued-on tab."""
    outline=[(370,60),(394,58),(437,59)]
    outline+=bezier(outline[-1],[((443,61),(445,72),(447,80))],12)[1:]
    radius=math.hypot(5,15)
    start=math.atan2(-15,-5)
    end=math.atan2(12,-3)
    outline.extend((452+radius*math.cos(start+(end-start)*i/48),
                    95+radius*math.sin(start+(end-start)*i/48)) for i in range(1,49))
    outline+=bezier(outline[-1],[((418,102),(397,101),(377,101))],12)[1:]
    outline.append((373,94))
    return outline


def reference_closeup(model, modules, steel, receiver_mat, edge, dark):
    """Exterior-only sculpted detail from the two close-up photographs."""
    receiver=modules['ReceiverModule'];barrels=modules['BarrelsModule'];details=modules['DetailsModule']
    satin=model.material('Breech_satin_highlights',(.14,.16,.18),.65,.41)
    # Rounded shoulders leave real negative space without internal mechanisms.
    for label,cy in (('upper',62),('lower',80)):
        node=tube(model,f'Breech_face_{label}_rim',point(450,cy),point(462,cy),.012,
                  satin,64,inner=.0085,parent=barrels)
        soften(model,node,True)
    for sign in (-1,1):
        cheek=[(451,54),(475,54),(479,58),(478,88),(470,96),(454,96),(450,91),
               (450,84),(457,81),(457,73),(450,70)]
        shape(model,f'Breech_outer_cheek_{sign}',cheek,.0045,steel,barrels,.0012,sign*.0123)
        shape(model,f'Breech_side_cutout_{sign}',[(452,71),(459,73),(459,80),(452,82)],
              .0005,dark,barrels,.0001,sign*.0125)
        shape(model,f'Breech_cutout_lower_land_{sign}',[(452,82),(459,80),(461,83),(457,86),(452,86)],
              .0007,satin,barrels,.0001,sign*.0147)
        shape(model,f'Breech_cheek_edge_{sign}',[(456,54),(475,54),(477,56),(458,56)],
              .0007,satin,barrels,.0002,sign*.0145)
    shape(model,'Breech_satin_bridge',[(451,70),(464,70),(466,72),(460,74),(451,73)],
          .021,satin,barrels,.0007)
    # Closed, shallow visual cover below the circular faces. This is exterior
    # artwork only, not a reproduced working mechanism.
    shroud=model.material('Visible_lower_cover_satin',(.18,.19,.20),.55,.42)
    shape(model,'Breech_visible_lower_shroud',[(450,94),(460,94),(464,97),(460,101),
          (451,101),(448,98)],.021,shroud,barrels,.0010)
    # Continuous sculpted exterior around the lower joint, replacing the small
    # disconnected squared heel. These are cosmetic shells, not working parts.
    cheek=receiver_outline()
    for sign in (-1,1):
        shape(model,f'Receiver_joint_cheek_{sign}',cheek,.003,receiver_mat,receiver,.0007,sign*.023)
    # The central floor ends behind the swept visual volume. A full-width nose
    # here used to intersect the moving cover throughout the opening animation.
    loft(model,'Receiver_joint_underside',[(390,97,102,.043),(410,97,103,.045),
         (424,97,104,.045),(429,98,103,.043)],
         steel,receiver,.65)
    collar=model.material('Joint_ferrule_satin',(.025,.030,.041),.69,.38)
    loft(model,'Foreend_joint_ferrule',[(444,65,96,.048),(447,63,98,.046),
         (451,63,99,.044),(455,63,100,.042)],collar,modules['ForeendModule'],.60,
         joint_curve='metal',open_caps=True,joint_lip=True)
    # A closed facing panel: no firing parts or real internal channel.
    shape(model,'Receiver_open_face',[(425,61),(428,62),(428,94),(425,98),(423,97),(423,65)],
          .043,satin,receiver,.0008)
    for sign in (-1,1):
        shape(model,f'Receiver_sculpted_shoulder_{sign}',[(421,56),(438,57),(448,63),(448,87),
              (442,97),(431,99),(436,89),(439,74),(433,63)],.0034,receiver_mat,receiver,.0012,sign*.017)
    outline=[(324,-.007),(329,-.010),(365,-.011),(385,-.014),(410,-.015),
             (425,-.014),(437,-.010),(444,-.006),(447,0),(444,.006),
             (437,.010),(425,.014),(410,.015),(385,.014),(365,.011),(329,.010),(324,.007)]
    top_plate(model,'Top_tang_plate',outline,53.8,.003,steel,receiver,.001)
    recess=[(393+13*math.cos(i*math.tau/48),.0105*math.sin(i*math.tau/48)) for i in range(48)]
    top_plate(model,'Top_lever_recess',recess,52.8,.0012,dark,details,.0004)
    base=[(393+11.5*math.cos(i*math.tau/48),.0092*math.sin(i*math.tau/48)) for i in range(48)]
    top_plate(model,'Top_lever_round_base',base,50.8,.003,steel,details,.0008)
    lever=[(401,.006)]
    lever+=bezier(lever[-1],[((409,.001),(405,-.008),(398,-.009)),
        ((390,-.010),(386,-.007),(384,-.003)),
        ((371,-.002),(354,.003),(342,.009)),
        ((337,.011),(332,.013),(330,.016)),
        ((330,.020),(335,.022),(339,.020)),
        ((352,.013),(369,.008),(384,.007)),
        ((390,.011),(396,.010),(401,.006))],8)[1:-1]
    top_plate(model,'Top_lever_silhouette',lever,48.8,.0038,steel,details,.00065)
    control=[(309,-.006),(320.5,-.006),(322.5,-.004),(322.5,.004),
             (320.5,.006),(309,.006),(307,.004),(307,-.004)]
    top_plate(model,'Top_rear_textured_panel',control,73,.0025,receiver_mat,details,.0006)
    for i in range(7):
        x=310+i*1.65
        top_plate(model,f'Top_rear_panel_rib_{i:02}',[(x,-.0046),(x+.55,-.0046),(x+.55,.0046),(x,.0046)],
                  71.7,.0005,steel,details,.0001)
    for i in range(24):
        x=466+i*1.3
        top_plate(model,f'Breech_top_striation_{i:02}',[(x,-.005),(x+.25,-.005),(x+.25,.005),(x,.005)],
                  47.8,.00025,edge,barrels,.00007)


def add_animations(model, modules, steel, dark):
    """Six reusable cosmetic clips, authored as standard glTF node animation."""
    nodes=model.doc['nodes']
    hinge=len(nodes)
    origin=point(452,95)
    nodes.append({'name':'BarrelHinge','translation':list(origin),'children':[]})
    nodes[0]['children'].append(hinge)
    for name in ('ForeendModule','BarrelsModule'):
        index=modules[name]
        nodes[0]['children'].remove(index)
        nodes[hinge]['children'].append(index)
        relocate_meshes(model,index,origin)
    # The top lever is a separate externally visible animated detail.
    lever_parts=[i for i,n in enumerate(nodes) if n['name'] in ('Top_lever_silhouette','Top_lever_round_base')]
    for lever in lever_parts:
        nodes[modules['DetailsModule']]['children'].remove(lever)
    lever_pivot=len(nodes)
    lever_origin=point(393,51)
    nodes.append({'name':'TopLeverPivot','translation':list(lever_origin),'children':lever_parts})
    nodes[modules['DetailsModule']]['children'].append(lever_pivot)
    relocate_meshes(model,lever_pivot,lever_origin)
    cartridge_module=len(nodes)
    nodes.append({'name':'CartridgesModule','children':[]})
    nodes[hinge]['children'].append(cartridge_module)
    yellow=model.material('Cosmetic_yellow_cartridge',(.67,.39,.025),0,.47)
    brass=model.material('Cosmetic_brass_head',(.47,.30,.10),.73,.32)
    shells={}
    for kind in ('Spent','Fresh'):
        for position,cy in (('Upper',62),('Lower',80)):
            name=kind+position
            index=len(nodes);shells[name]=index
            nodes.append({'name':name,'children':[],'scale':[1,1,1] if kind=='Spent' else [.0001,.0001,.0001]})
            nodes[cartridge_module]['children'].append(index)
            for suffix,x0,x1,radius,mat in (('body',455,485,.0077,yellow),('head',450.5,455,.0084,brass)):
                node=tube(model,name+'_'+suffix,point(x0,cy),point(x1,cy),radius,mat,32,parent=index)
                soften(model,node,True)
            # Concentric surface artwork only; no markings or functional detail.
            tube(model,name+'_cap',point(450.1,cy),point(450.6,cy),.0084,brass,32,parent=index)
            tube(model,name+'_cap_outer_ring',point(449.9,cy),point(450.2,cy),.0078,brass,48,inner=.0069,parent=index)
            tube(model,name+'_cap_center_ring',point(449.7,cy),point(450.0,cy),.0030,brass,40,inner=.0023,parent=index)
            tube(model,name+'_cap_center',point(449.8,cy),point(450.0,cy),.00225,steel,32,parent=index)
    relocate_meshes(model,cartridge_module,origin)

    def rotation(angle,axis=2):
        q=[0.,0.,0.,math.cos(angle/2)]
        q[axis]=math.sin(angle/2)
        return q
    def eased(keys):
        result=[]
        for a,b in zip(keys,keys[1:]):
            for i in range(8):
                t=i/8;f=t*t*(3-2*t)
                result.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*f))
        return result+[keys[-1]]
    def clip(name, duration, mode):
        animation={'name':name,'channels':[],'samplers':[],'extras':{'scope':'cosmetic prop only','duration_seconds':duration}}
        def track(node,path,keys,step=False):
            times=[float(k[0]) for k in keys]
            outputs=[([max(.0001,v) for v in k[1]] if path=='scale' else k[1]) for k in keys]
            sampler=len(animation['samplers'])
            animation['samplers'].append({'input':model.accessor(times,'SCALAR',1,target=None,bounds=False),
                'output':model.accessor(outputs,'VEC4' if path=='rotation' else 'VEC3',4 if path=='rotation' else 3,target=None),
                'interpolation':'STEP' if step else 'LINEAR'})
            # Animation input bounds are required by glTF.
            model.doc['accessors'][animation['samplers'][-1]['input']].update(min=[times[0]],max=[times[-1]])
            animation['channels'].append({'sampler':sampler,'target':{'node':node,'path':path}})
        def constant(node,path,value):
            track(node,path,[(0,value),(duration,value)])
        full=mode=='full'
        opened=-.86
        angle_keys=([(0,0),(.15,0),(.72,opened),(3.12,opened),(3.68,0),(duration,0)] if full else
                    [(0,0),(duration,opened)] if mode=='open' else
                    [(0,opened),(duration,0)] if mode=='close' else
                    [(0,0),(duration,0)] if mode=='reset' else [(0,opened),(duration,opened)])
        track(hinge,'rotation',[(t,rotation(a)) for t,a in eased(angle_keys)])
        lever_keys=([(0,0),(.15,.30),(.7,.30),(3.65,.30),(3.85,0),(duration,0)] if full else
                    [(0,0),(duration,.30)] if mode=='open' else
                    [(0,.30),(duration,0)] if mode=='close' else [(0,0 if mode=='reset' else .30),(duration,0 if mode=='reset' else .30)])
        track(lever_pivot,'rotation',[(t,rotation(a,1)) for t,a in eased(lever_keys)])
        for j,position in enumerate(('Upper','Lower')):
            spent=shells['Spent'+position];fresh=shells['Fresh'+position]
            zero=[0.,0.,0.];one=[1.,1.,1.]
            if full or mode=='eject':
                start=.85 if full else .05
                end=1.25 if full else duration-.08
                mid=(start+end)/2
                track(spent,'translation',[(0,zero),(start,zero),(mid,[-.095,.055,j*.018]),(end,[-.23,.025,-.05+j*.10]),(duration,[-.23,.025,-.05+j*.10])])
                track(spent,'rotation',[(0,rotation(0)),(start,rotation(0)),(end,rotation(-2.1+j*.6)),(duration,rotation(-2.1+j*.6))])
                track(spent,'scale',[(0,one),(end,one),(end+.015,zero),(duration,zero)],True)
            else:
                constant(spent,'translation',zero);constant(spent,'rotation',rotation(0))
                constant(spent,'scale',one if mode in ('open','reset') else zero)
            if full or mode=='load':
                start=(1.42+j*.72) if full else (.20+j*.72)
                end=start+.52
                off=[-.13,.022,.025 if j==0 else -.025]
                track(fresh,'translation',[(0,off),(start,off),(end-.18,[-.035,0,0]),(end,zero),(duration,zero)])
                track(fresh,'rotation',[(0,rotation(-.12)),(start,rotation(-.12)),(end-.18,rotation(0)),(duration,rotation(0))])
                track(fresh,'scale',[(0,zero),(start-.001,zero),(start,one),(duration,one)],True)
            else:
                constant(fresh,'translation',zero);constant(fresh,'rotation',rotation(0))
                constant(fresh,'scale',one if mode=='close' else zero)
        model.doc.setdefault('animations',[]).append(animation)
    for name,duration,mode in (('Open',.65,'open'),('Eject',.65,'eject'),('Load_Two',2.0,'load'),
                               ('Close',.65,'close'),('Reload_Full',4.15,'full'),('Reset',.1,'reset')):
        clip(name,duration,mode)
    return [{'name':a['name'],'duration':a['extras']['duration_seconds']} for a in model.doc['animations']]


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    model=GLB()
    model.doc['asset']['generator']='Original reference-guided cosmetic prop authoring'
    model.doc['nodes'][0]['name']='OverUnder_Reference_VisualOnly'
    modules={}
    for name in ('StockModule','ReceiverModule','ForeendModule','BarrelsModule','DetailsModule'):
        modules[name]=len(model.doc['nodes'])
        model.doc['nodes'].append({'name':name,'children':[],'extras':{'role':'visual_part_only'}})
        model.doc['nodes'][0]['children'].append(modules[name])
    stock,receiver,foreend,barrels,details=[modules[k] for k in modules]
    wood_image=walnut()
    stock_image=wood_image.copy()
    pixels=stock_image.load()
    mask=Image.new('1',stock_image.size)
    ImageDraw.Draw(mask).polygon([((x-60)/308*512,(191-y)/129*256) for x,y in [(271,94),(321,74),(328,80),(305,104),(284,137),(273,140)]],fill=1)
    for y in range(256):
        for x in range(512):
            if mask.getpixel((x,y)) and ((x+y)%7==0 or (x-y)%7==0):
                pixels[x,y]=tuple(max(0,round(v*.68)) for v in pixels[x,y])
    wood=model.material('Dark_figured_walnut',(.94,.91,.86),0,.43,model.texture('Original_walnut_stock_checkering',stock_image))
    foreend_wood=model.material('Walnut_foreend',(.94,.91,.86),0,.43,model.texture('Original_walnut_foreend',wood_image))
    steel=model.material('Deep_blued_steel',(.055,.060,.073),.77,.29)
    receiver_mat=model.material('Blued_receiver',(.025,.030,.041),.69,.30)
    edge=model.material('Satin_steel_edges',(.19,.20,.23),.82,.27)
    rubber=model.material('Black_recoil_pad',(.019,.018,.018),0,.79)
    dark=model.material('Shallow_cosmetic_recess',(.006,.007,.009),.05,.85)

    loft(model,'Sculpted_walnut_stock',[
        (60,98,189,.033),(65,96,191,.045),(75,95,187,.050),
        (110,92,174,.053),(155,88,157,.050),(200,84,142,.043),
        (234,81,133,.035),(246,80,140,.033),(254,83,144,.032),
        (265,89,146,.031),(275,89,148,.030),(282,86,133,.029),
        (294,81,119,.027),(309,75,110,.027),(328,69,103,.028),
        (347,65,99,.030),(368,62,97,.031)],wood,stock)
    loft(model,'Rounded_black_butt_pad',[(50,99,191,.030),(53,96,194,.040),(59,96,192,.047),(66,97,190,.047)],rubber,stock,.55)
    # Pad and wood meet at the original sloping rear silhouette.
    shape(model,'Stock_neck_dark_join',[(364,61),(374,59),(377,96),(367,98)],.034,receiver_mat,stock,.001)
    # The shaped upper plate replaces the old overlapping flat tang. Keep this
    # support roof below it, avoiding coplanar surfaces and sparkling seams.
    # Rear volume plus two outer walls, not a solid extrusion across the cavity.
    shape(model,'Contoured_receiver',[(370,60),(394,58),(426,59),(428,64),(428,96),
          (425,101),(377,101),(373,94)],.047,receiver_mat,receiver,.0035)
    for sign in (-1,1):
        shape(model,f'Receiver_side_land_{sign}',[(379,63),(423,62),(439,68),(440,92),(383,94)],.0009,receiver_mat,receiver,.0005,sign*.0186)
        a=point(382,94,sign*.0186);b=point(382,94,sign*.0199)
        tube(model,f'Cosmetic_hinge_pin_{sign}',a,b,.0031,edge,24,parent=details)
        shape(model,f'Pin_slot_{sign}',[(380,93),(385,95),(385,95.6),(380,93.6)],.0005,dark,details,.0001,sign*.0201)

    loft(model,'Rounded_walnut_foreend',[(453,65,96,.028),(459,63,98,.036),
        (474,63,99,.041),(510,63,100,.044),(554,63,100,.044),
        (600,63,99,.043),(625,64,98,.039),(639,68,96,.032),
        (646,75,92,.022),(648,81,89,.009)],foreend_wood,foreend,.60,joint_curve='wood')
    # Both long exterior tubes remain separate; only shallow muzzle recesses.
    for name,cy in (('Upper_barrel',62),('Lower_barrel',80)):
        node=tube(model,name,point(453,cy),point(954,cy),.0104,steel,64,parent=barrels)
        soften(model,node,True)
        node=tube(model,name+'_muzzle_rim',point(953,cy),point(958,cy),.0105,steel,64,inner=.0081,parent=barrels)
        soften(model,node,True)
        tube(model,name+'_dark_end',point(953.2,cy),point(953.5,cy),.00815,dark,48,parent=barrels)
        node=tube(model,name+'_breech_rim',point(451,cy),point(455,cy),.0105,steel,48,inner=.0082,parent=barrels)
        soften(model,node,True)
    shape(model,'Fine_interbarrel_join',[(453,70),(956,70),(956,72),(453,72)],.010,steel,barrels,.0004)
    shape(model,'Ventilated_top_rib',[(453,48),(958,48),(958,51),(453,51)],.011,steel,barrels,.0005)
    for i,x in enumerate(range(460,950,36)):
        shape(model,f'Top_rib_bridge_{i:02}',[(x,51),(x+5,51),(x+5,54),(x,54)],.007,steel,barrels,.00035)
    for sign in (-1,1):
        shape(model,f'Upper_rib_edge_{sign}',[(453,48),(957,48),(957,48.7),(453,48.7)],.0005,edge,barrels,.0001,sign*.0055)
    node=tube(model,'Small_front_bead',point(947,46.8,-.0017),point(947,46.8,.0017),.0013,edge,20,parent=barrels)
    soften(model,node)

    guard=bezier((327,104),[((326,119),(335,128),(350,130)),
        ((369,133),(379,123),(375,112)),((374,106),(368,103),(363,102))],10)
    band(model,'Continuous_open_trigger_guard',guard,2.4,.012,steel,details)
    trigger=bezier((349,104),[((345,112),(344,119),(350,124))],14)
    band(model,'Curved_cosmetic_trigger',trigger,2.2,.006,edge,details)
    shape(model,'Slim_trigger_plate',[(325,101),(377,100),(377,104),(326,106)],.017,steel,details,.0008)
    reference_closeup(model,modules,steel,receiver_mat,edge,dark)

    animations=add_animations(model,modules,steel,dark)
    payload=model.save(DEST/'over_under_reference.glb')
    report={'id':'over-under-reference','label':'Espingarda de canos sobrepostos · referência',
        'file':'assets/weapons/over_under_reference.glb','recipe':'ferramentas/build_over_under_reference.py',
        'reference':'User-supplied image_93fc54.png, image_b983b9.png, image_9dd8ad.png, painted image_ed0424.png, image_d7ecfc.png, image_6ec300.png, image_f86ff5.png, image_f1ce28.png and Screen Recording 2026-10-25 034728.mp4; cosmetic exterior only',
        'purpose':'Cosmetic game prop in arbitrary units, not a mechanical/manufacturing model',
        'source':'Original authored geometry and procedural walnut; no copied photo pixels or external mesh',
        'status':'awaiting_visual_approval','runtime_integrated':False,'modules':list(modules),'revision':7,
        'animations':animations,'animation_scope':'Prop and cosmetic cartridges only; no character hands or gameplay',
        'meshes':len(model.doc['meshes']),'triangles':model.triangles,'bytes':len(payload),
        'sha256':hashlib.sha256(payload).hexdigest(),
        'not_in_scope':['Gameplay','Functional internals','Character fitting','Hand animations','Copied branding']}
    (DEST/'over_under_reference.asset.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    build()
