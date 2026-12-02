"""Original exterior rooftop assembly, informed by user-roof-1/2.png.
Dimensions and hidden layout are artistic proposals, not measured engineering.
Flat roof only: the pitched-roof third reference is a separate visual lead.
"""
import copy
import math
from build_ak47_classic import unit, cross, sub


def attach(model, box, height, width, depth, materials):
    def clone(source, name):
        value=copy.deepcopy(model.doc['materials'][source]);value['name']=name
        model.doc['materials'].append(value)
        return len(model.doc['materials'])-1
    render=clone(materials['concrete'],'roof_service_render')
    metal=clone(materials['steel'],'roof_service_metal')
    shell=clone(materials['frame'],'roof_dish_shell')
    dark=clone(materials['dark'],'roof_dark_openings')
    membrane=materials['membrane']
    deck=height+.20
    xscale=width/54

    def b(name,x,y,z,sx,sy,sz,material):
        box('rooftop_'+name,x,y,z,sx,sy,sz,material)

    def pipe(name,a,b,radius,material,segments=12):
        axis=unit(sub(b,a));basis=(0,1,0) if abs(axis[1])<.9 else (1,0,0)
        u=unit(cross(axis,basis));v=cross(axis,u)
        rings=[]
        for origin in (a,b):
            rings.append([tuple(origin[k]+radius*(u[k]*math.cos(i*math.tau/segments)+v[k]*math.sin(i*math.tau/segments)) for k in range(3)) for i in range(segments)])
        # Reconcile winding against each radial direction, independent of axis.
        faces=[]
        for i in range(segments):
            j=(i+1)%segments;face=[rings[0][i],rings[0][j],rings[1][j],rings[1][i]]
            normal=cross(sub(face[1],face[0]),sub(face[2],face[0]))
            radial=sub(rings[0][i],a)
            if sum(x*y for x,y in zip(normal,radial))<0:face.reverse()
            faces.append(face)
        for ring,target in ((rings[0],tuple(-x for x in axis)),(rings[1],axis)):
            face=ring[:];normal=cross(sub(face[1],face[0]),sub(face[2],face[0]))
            if sum(x*y for x,y in zip(normal,target))<0:face.reverse()
            faces.append(face)
        model.mesh(name,faces,material)

    # Bituminous deck and narrow membrane laps replace the unsupported metal-sheet roof.
    b('membrane_deck',0,deck+.013,0,width+.25,.026,depth+.25,membrane)
    for i in range(46 if width==54 else max(1,round(width/1.17))):b('membrane_lap',-width/2+.55+i*1.17,deck+.028,0,.016,.008,depth+.15,membrane)
    for sign in (-1,1):
        b('long_parapet',0,deck+.16,sign*4.66,width+.25,.32,.18,render)
        b('long_coping',0,deck+.335,sign*4.66,width+.40,.045,.28,metal)
        b('end_parapet',sign*(width/2+.04),deck+.16,0,.18,.32,9.25,render)
        b('end_coping',sign*(width/2+.04),deck+.335,0,.28,.045,9.40,metal)

    # Small roof-access/service housings, not an additional apartment floor.
    for original_x in (-16.5,7.5,22.5):
        x=original_x*xscale
        z=-.65;h=1.5;w=3.0;d=2.6
        b('access_plinth',x,deck+.10,z,w+.22,.20,d+.22,render)
        b('access_housing',x,deck+.20+h/2,z,w,h,d,render)
        b('access_cap',x,deck+.20+h+.055,z,w+.25,.11,d+.28,membrane)
        b('access_cap_drip',x,deck+.20+h+.03,z+d/2+.16,w+.28,.08,.055,metal)
        front=z+d/2+.022
        b('service_door',x+.55,deck+.90,front,.82,1.28,.045,metal)
        b('service_door_reveal',x+.55,deck+.90,front+.028,.72,1.16,.012,dark)
        b('service_door_panel',x+.55,deck+.90,front+.04,.68,1.12,.025,metal)
        b('service_door_pull',x+.80,deck+.91,front+.08,.028,.17,.045,shell)
        for yy in (deck+.65,deck+.77,deck+.89,deck+1.01):
            b('housing_louvre',x-.72,yy,front+.01,.48,.035,.045,dark)
        for i in range(4):
            b('access_walk_paver',x,deck+.06,1.12+i*.63,1.02,.06,.55,render)

    # Low rectangular ventilation stacks, visible cap gaps and separate round vents.
    for i,original_x in enumerate((-23,-10,1,13.5,25)):
        x=original_x*xscale
        z=2.60 if i%2==0 else -2.75;h=.58+(i%3)*.12
        b('vent_flashing',x,deck+.065,z,1.10,.13,.90,metal)
        b('vent_shaft',x,deck+.13+h/2,z,.78,h,.60,render)
        b('vent_opening',x,deck+.13+h+.045,z,.66,.09,.48,dark)
        for sign in (-1,1):b('vent_cap_bracket',x+sign*.27,deck+.13+h+.08,z,.04,.16,.46,metal)
        b('vent_cap',x,deck+.13+h+.17,z,1.04,.07,.84,metal)
    for original_x,z in ((-20,-2.65),(-3,2.45),(16,-2.45)):
        x=original_x*xscale
        pipe('round_vent_base',(x,deck,z),(x,deck+.18,z),.22,metal)
        pipe('round_vent_pipe',(x,deck+.15,z),(x,deck+.82,z),.13,metal)
        pipe('round_vent_gap',(x,deck+.78,z),(x,deck+.87,z),.16,dark)
        pipe('round_vent_cowl',(x,deck+.87,z),(x,deck+.92,z),.25,metal)

    # Low supported service conduits on the deck; no floating lines.
    for original_x1,original_x2,z in ((-24,-7,-3.25),(-3,19,1.75)):
        x1,x2=original_x1*xscale,original_x2*xscale
        y=deck+.19
        pipe('service_conduit',(x1,y,z),(x2,y,z),.045,metal)
        for j in range(int((x2-x1)/3)+1):
            x=x1+j*3
            b('conduit_saddle',x,deck+.10,z,.22,.16,.22,render)

    # Shallow two-sided dish shells, mounting poles, arms and small feed units.
    for original_x,z,direction in ((-22,3.35,(.1,.43,.9)),(-5,-3.0,(-.35,.38,-.85)),(12,3.3,(.25,.4,.9))):
        x=original_x*xscale
        axis=unit(direction);u=unit(cross((0,1,0),axis));v=cross(axis,u)
        center=(x,deck+1.02,z);radius=.40;segments=28;rings=4
        b('dish_mounting_pad',x,deck+.08,z,.48,.16,.48,render)
        pipe('dish_mounting_pole',(x,deck+.12,z),(x,deck+.98,z),.038,metal)
        faces=[]
        radial=[]
        for ring in range(1,rings+1):
            r=radius*ring/rings
            radial.append([tuple(center[k]+r*(u[k]*math.cos(i*math.tau/segments)+v[k]*math.sin(i*math.tau/segments))+axis[k]*.13*(r/radius)**2 for k in range(3)) for i in range(segments)])
        for i in range(segments):faces.append([center,radial[0][i],radial[0][(i+1)%segments]])
        for inner,outer in zip(radial,radial[1:]):
            for i in range(segments):
                j=(i+1)%segments;faces.append([inner[i],outer[i],outer[j],inner[j]])
        front=faces[:]
        faces.extend([[tuple(p[k]-axis[k]*.018 for k in range(3)) for p in reversed(face)] for face in front])
        rim=radial[-1]
        for i in range(segments):
            j=(i+1)%segments;rim_a,rim_b=tuple(rim[i][k]-axis[k]*.018 for k in range(3)),tuple(rim[j][k]-axis[k]*.018 for k in range(3))
            faces.append([rim[i],rim_a,rim_b,rim[j]])
        model.mesh('roof_satellite_dish_shell',faces,shell)
        arm_start=tuple(center[k]-v[k]*radius*.80+axis[k]*.10 for k in range(3))
        feed=tuple(center[k]+axis[k]*.42 for k in range(3))
        pipe('dish_feed_arm',arm_start,feed,.012,metal,8)
        b('dish_feed_unit',*feed,.075,.070,.075,metal)

    model.doc['nodes'][0].setdefault('extras',{})['roof_reference_scope']={
        'type':'flat_roof','roof_access_housings':3,'rectangular_vent_stacks':5,
        'round_vents':3,'satellite_dishes':3,'reference_files':['user-roof-1.png','user-roof-2.png'],
        'pitched_reference_not_implemented':'user-roof-3.png','dimensions':'artistic estimates; not surveyed'
    }
