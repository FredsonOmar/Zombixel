"""Surface-only refinements from the user's rear photo; arbitrary game units."""
import math
import struct
from build_ak47_classic import profile, box, tube, ccw, triangulate


def compact_model(model):
    """Drop replaced/unreachable mesh buffers before saving the derivative."""
    doc=model.doc
    used=sorted({n['mesh'] for n in doc['nodes'] if 'mesh' in n})
    remap={old:new for new,old in enumerate(used)}
    doc['meshes']=[doc['meshes'][i] for i in used]
    for n in doc['nodes']:
        if 'mesh' in n:n['mesh']=remap[n['mesh']]
    accessed=set()
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            accessed.update(p['attributes'].values())
            accessed.add(p['indices'])
    for clip in doc.get('animations',[]):
        for s in clip['samplers']:accessed.update((s['input'],s['output']))
    used=sorted(accessed);remap={old:new for new,old in enumerate(used)}
    doc['accessors']=[doc['accessors'][i] for i in used]
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            p['attributes']={k:remap[v] for k,v in p['attributes'].items()}
            p['indices']=remap[p['indices']]
    for clip in doc.get('animations',[]):
        for s in clip['samplers']:
            s['input']=remap[s['input']];s['output']=remap[s['output']]
    used=sorted({a['bufferView'] for a in doc['accessors']}|{i['bufferView'] for i in doc.get('images',[])})
    remap={old:new for new,old in enumerate(used)}
    data=bytearray();views=[]
    for i in used:
        v=dict(doc['bufferViews'][i]);offset=v.get('byteOffset',0)
        while len(data)%4:data.append(0)
        v['byteOffset']=len(data)
        data.extend(model.data[offset:offset+v['byteLength']]);views.append(v)
    for a in doc['accessors']:a['bufferView']=remap[a['bufferView']]
    for image in doc.get('images',[]):image['bufferView']=remap[image['bufferView']]
    doc['bufferViews']=views;model.data=data
    model.triangles=sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])


def refine_front(model,ids):
    """Exterior-only front study, with a shallow opaque cosmetic mouth."""
    nodes=model.doc['nodes']; barrel=ids['BarrelModule']
    steel=next(i for i,m in enumerate(model.doc['materials']) if m['name']=='Satin_blued_steel')
    dark=next(i for i,m in enumerate(model.doc['materials']) if m['name']=='Deep_recess')
    for name in ('Exposed_barrel','Muzzle_lip','Shallow_muzzle_dark_cap'):
        nodes[ids[name]].pop('mesh')
        nodes[ids[name]]['name']='Superseded_'+name
    # One continuous diameter: no oversized bright collar or metal disk
    # in front of the dark inset. This is not a modeled internal mechanism.
    tube(model,'Exposed_barrel',(-.534,.289,0),(.356,.289,0),.033,steel,48,inner=.020,parent=barrel)
    faces=[]
    rings=[]
    for x,r in ((-.538,.0315),(-.534,.033)):
        rings.append([(x,.289+r*math.cos(i*math.tau/48),r*math.sin(i*math.tau/48)) for i in range(48)])
    inner=[(-.538,.289+.020*math.cos(i*math.tau/48),.020*math.sin(i*math.tau/48)) for i in range(48)]
    for i in range(48):
        j=(i+1)%48
        faces.append([rings[0][i],rings[0][j],rings[1][j],rings[1][i]])
        faces.append([rings[0][i],inner[i],inner[j],rings[0][j]])
    model.mesh('Muzzle_lip',faces,steel,barrel)
    tube(model,'Shallow_muzzle_dark_cap',(-.516,.289,0),(-.514,.289,0),.020,dark,48,parent=barrel)

    # Trim the old rectangular front portions off the side walls. Keep the
    # rest of their exact authored surfaces, rather than stacking a hood over
    # an opaque block that would still intersect the round barrel.
    for sign in (-1,1):
        name=f'Open_top_slide_side_{sign}'
        old=nodes[ids[name]]
        primitive=model.doc['meshes'][old['mesh']]['primitives'][0]
        def unpack(index,kind,width):
            a=model.doc['accessors'][index]
            view=model.doc['bufferViews'][a['bufferView']]
            offset=view.get('byteOffset',0)+a.get('byteOffset',0)
            return list(struct.iter_unpack('<'+kind*width,model.data[offset:offset+a['count']*width*4]))
        points=unpack(primitive['attributes']['POSITION'],'f',3)
        indices=[p[0] for p in unpack(primitive['indices'],'I',1)]
        faces=[]
        for i in range(0,len(indices),3):
            poly=[points[j] for j in indices[i:i+3]]
            clipped=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                ina,inb=a[0]>=-.421,b[0]>=-.421
                if ina:clipped.append(a)
                if ina!=inb:
                    t=(-.421-a[0])/(b[0]-a[0])
                    clipped.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
            if len(clipped)>=3:
                faces.append(clipped)
        old.pop('mesh');old['name']='Superseded_'+name
        model.mesh(name,faces,primitive['material'],ids['SlideModule'])

    for name in ('Front_slide_bridge','Front_sight'):
        nodes[ids[name]].pop('mesh')
        nodes[ids[name]]['name']='Superseded_'+name
    # Crown, rounded shoulders and a curved rear opening are actual surfaces
    # in the top/transverse plane, not a broad extruded side silhouette.
    outside=[[],[],[]]; inside=[[],[]]
    # Preserve the rounded crown, but use low straight side skirts and a
    # shallow lower bevel. The old elliptical belly exposed a large wedge
    # above the fixed dust cover, especially in an almost lateral view.
    contour=[(.045*math.cos(t),.0645*math.sin(t)) for t in [-math.pi/2+i*math.pi/24 for i in range(25)]]
    contour.extend([(-.080,.0645),(-.087,.0575),(-.087,-.0575),(-.080,-.0645)])
    for dy,z in contour:
        t=math.atan2(z,dy);c,s=math.cos(t),math.sin(t)
        rear_x=-.415-.035*(max(dy,0)/.045)**2
        for ring,x,scale in zip(outside,(-.503,-.498,rear_x),(.96,1,1)):
            ring.append((x,.289+dy*scale,z*scale))
        inside[0].append((-.503,.289+.0355*c,.0355*s))
        inside[1].append((rear_x,.289+.0355*c,.0355*s))
    faces=[]
    for a,b in zip(outside,outside[1:]):
        for i in range(len(contour)):
            j=(i+1)%len(contour);faces.append([a[i],a[j],b[j],b[i]])
    for i in range(len(contour)):
        j=(i+1)%len(contour)
        faces.extend(([outside[0][i],inside[0][i],inside[0][j],outside[0][j]],
                      [inside[0][i],inside[1][i],inside[1][j],inside[0][j]],
                      [outside[-1][i],outside[-1][j],inside[-1][j],inside[-1][i]]))
    model.mesh('Front_slide_bridge',faces,steel,ids['SlideModule'])
    box(model,'Front_sight_seated_base',-.476,.334,0,.044,.006,.027,steel,.001,parent=ids['SightsModule'])
    profile(model,'Front_sight',[(-.494,.333),(-.490,.348),(-.480,.359),(-.464,.359),(-.458,.351),(-.454,.344),(-.454,.333)],.015,steel,.001,parent=ids['SightsModule'])


def refine_rear(model,ids):
    """Replace ring-like placeholder with a connected serrated thumb silhouette."""
    nodes=model.doc['nodes'];control=ids['ControlsModule'];sights=ids['SightsModule'];slide=ids['SlideModule']
    steel=next(i for i,m in enumerate(model.doc['materials']) if m['name']=='Satin_blued_steel')
    frame=next(i for i,m in enumerate(model.doc['materials']) if m['name']=='Dark_anodized_frame')
    dark=next(i for i,m in enumerate(model.doc['materials']) if m['name']=='Deep_recess')
    white=model.material('Sight_marker_cream',(.80,.84,.78),0,.68)
    # The former full-width rear core occupied the hammer's entire sweep.
    # Keep a closed front volume and two exterior cheeks; the rear lower
    # centre is an open cosmetic clearance, not a solid intersecting block.
    nodes[ids['Rear_slide_surface_volume']].pop('mesh')
    nodes[ids['Rear_slide_surface_volume']]['name']='Superseded_Rear_slide_surface_volume'
    profile(model,'Rear_slide_surface_volume',[(.070,.272),(.300,.272),(.300,.196),(.070,.200)],.096,steel,.003,parent=slide)
    rear_outline=[(.300,.272),(.382,.272),(.415,.235),(.443,.202),(.442,.195),(.300,.196)]
    for sign in (-1,1):
        profile(model,f'Rear_slide_cheek_{sign}',rear_outline,.018,steel,.001,center_z=sign*.039,parent=slide)
    for name in ('Hammer_ring','Hammer_spur','Rear_sight_ear_-1','Rear_sight_ear_1'):
        nodes[ids[name]].pop('mesh')
        nodes[ids[name]]['name']='Superseded_'+name
    core=profile(model,'Hammer_attachment_stem',[(.392,.193),(.418,.193),(.427,.229),(.457,.242),(.460,.257),(.442,.277),(.423,.266),(.408,.237),(.394,.219)],.038,steel,.003,parent=control)
    pad=profile(model,'Hammer_thumb_pad',[(.425,.238),(.452,.232),(.469,.239),(.474,.250),(.467,.264),(.449,.279),(.438,.280),(.432,.270)],.052,frame,.004,parent=control)
    moving=[core,pad]
    # Shallow transverse raised bands on the rear-facing thumb pad.
    for i in range(7):
        y=.242+i*.005
        surface=[(.239,.469),(.250,.474),(.264,.467),(.279,.449)]
        for (ya,xa),(yb,xb) in zip(surface,surface[1:]):
            if ya<=y<=yb:
                x=xa+(xb-xa)*(y-ya)/(yb-ya)
                break
        band=profile(model,f'Hammer_thumb_ridge_{i:02}',[(x-.001,y-.0007),(x+.0015,y-.0007),(x+.0015,y+.0007),(x-.001,y+.0007)],.043,steel,.0004,parent=control)
        moving.append(band)
    tube(model,'Hammer_attachment_hub',(.405,.205,-.024),(.405,.205,.024),.013,steel,24,parent=control)
    # A joined U-like sight, not two disconnected triangular horns.
    box(model,'Rear_sight_bridge',.334,.316,0,.041,.009,.071,frame,.002,parent=sights)
    for sign in (-1,1):
        profile(model,f'Rear_sight_shoulder_{sign}',[(.319,.317),(.355,.317),(.353,.335),(.347,.340),(.326,.338)],.019,frame,.002,center_z=sign*.025,parent=sights)
        tube(model,f'Rear_sight_dot_{sign}',(.3555,.329,sign*.025),(.3575,.329,sign*.025),.0038,white,16,parent=sights)
    # Replace the flat roof, rather than hiding it under a rounded overlay.
    nodes[ids['Rear_slide_bridge']].pop('mesh')
    nodes[ids['Rear_slide_bridge']]['name']='Superseded_Rear_slide_bridge'
    faces=[]
    stations=[(.069,.046,.312),(.088,.050,.315),(.300,.050,.315),(.363,.046,.312),(.400,.032,.298)]
    rings=[]
    for x,width,height in stations:
        rings.append([(x,height+.012*math.cos(t),width*math.sin(t)) for t in [(-.5+i/12)*math.pi for i in range(13)]])
    for a,b in zip(rings,rings[1:]):
        for i in range(12):
            faces.append([a[i],a[i+1],b[i+1],b[i]])
    faces.extend([rings[0][::-1],rings[-1]])
    model.mesh('Crowned_rear_cover',faces,steel,slide)

    # Trapezoidal rear surface in its actual sloping plane (not a side-profile
    # extrusion). Inset and circular detail are surface artwork, not internals.
    def rear_x(y):
        return .400+(.298-y)*.10
    def rear_plate(name,outline,offset,material):
        outline=ccw(list(outline))
        back=[(rear_x(y)+offset,y,z) for y,z in outline]
        front=[(x+.0015,y+.0008,z) for x,y,z in back]
        faces=[]
        for tri in triangulate(outline):
            faces.extend(([back[i] for i in tri[::-1]],[front[i] for i in tri]))
        for i in range(len(back)):
            j=(i+1)%len(back);faces.append([back[i],back[j],front[j],front[i]])
        return model.mesh(name,faces,material,slide)
    rear_plate('Rear_face_panel_border',[(.298,-.032),(.226,-.027),(.219,-.021),(.246,-.021),(.246,.021),(.219,.021),(.226,.027),(.298,.032)],.0005,steel)
    rear_plate('Rear_face_recess',[(.289,-.025),(.252,-.022),(.249,0),(.252,.022),(.289,.025)],.0025,dark)
    center=(rear_x(.266)+.006,.266,0)
    axis=(1/math.sqrt(1.01),.10/math.sqrt(1.01),0)
    a=tuple(center[i]-.0015*axis[i] for i in range(3))
    b=tuple(center[i]+.0015*axis[i] for i in range(3))
    tube(model,'Rear_face_round_rim',a,b,.0135,frame,32,inner=.0098,parent=slide)
    a=tuple(center[i]-.0008*axis[i] for i in range(3))
    tube(model,'Rear_face_round_inset',a,center,.0099,dark,32,parent=slide)
    return moving
