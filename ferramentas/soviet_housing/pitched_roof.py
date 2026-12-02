"""Two original pitched-roof variations; source lead: user-roof-3.png.
These are architectural studies, not reconstructions of a measured specimen.
"""
import copy
from build_ak47_classic import cross, sub


def attach(model, box, height, width, depth, materials, style):
    if style not in ('duas_aguas','quatro_aguas'):
        raise ValueError('Unsupported pitched roof: '+str(style))
    def clone(source,name):
        value=copy.deepcopy(model.doc['materials'][source]);value['name']=name
        model.doc['materials'].append(value)
        return len(model.doc['materials'])-1
    sheet=clone(materials['roof'],'pitched_roof_sheet')
    trim=clone(materials['steel'],'pitched_roof_flashing')
    render=clone(materials['concrete'],'pitched_roof_vent_render')
    dark=clone(materials['dark'],'pitched_roof_openings')
    infill=clone(materials['plaster'],'roof_gable_infill') if style=='duas_aguas' else None
    ex,ez=width/2+.32,depth/2+.36
    eave=height+.22;rise=2.20;ridge=eave+rise
    ridge_x=ex if style=='duas_aguas' else ex-ez

    def roof_y(x,z):
        fraction=max(0,1-abs(z)/ez)
        if style=='quatro_aguas':fraction=min(fraction,max(0,(ex-abs(x))/ez))
        return eave+rise*fraction

    def roof_slab(name,top):
        if cross(sub(top[1],top[0]),sub(top[2],top[0]))[1]<0:top=list(reversed(top))
        bottom=[(x,y-.09,z) for x,y,z in top]
        faces=[top,list(reversed(bottom))]
        for i in range(len(top)):
            j=(i+1)%len(top)
            faces.append([top[i],bottom[i],bottom[j],top[j]])
        model.mesh(name,faces,sheet)

    roof_slab('front_pitch',[(-ridge_x,ridge,0),(ridge_x,ridge,0),(ex,eave,ez),(-ex,eave,ez)])
    roof_slab('rear_pitch',[(-ex,eave,-ez),(ex,eave,-ez),(ridge_x,ridge,0),(-ridge_x,ridge,0)])
    if style=='quatro_aguas':
        roof_slab('left_hip',[(-ridge_x,ridge,0),(-ex,eave,-ez),(-ex,eave,ez)])
        roof_slab('right_hip',[(ridge_x,ridge,0),(ex,eave,ez),(ex,eave,-ez)])
    else:
        # Close both gables in the same mineral render as the main walls.
        for sign in (-1,1):
            x=sign*width/2;z=depth/2;base=height+.20
            top=[(x,base,-z),(x,base,z),(x,roof_y(x,z)-.07,z),(x,ridge-.09,0),(x,roof_y(x,-z)-.07,-z)]
            normal=cross(sub(top[1],top[0]),sub(top[2],top[0]))
            if normal[0]*sign<0:top.reverse()
            back=[(px-sign*.12,py,pz) for px,py,pz in top]
            faces=[top,list(reversed(back))]
            for i in range(len(top)):
                j=(i+1)%len(top);faces.append([top[i],back[i],back[j],top[j]])
            model.mesh('mineral_gable_closure',faces,infill)

    def b(name,x,y,z,sx,sy,sz,material):box('pitched_'+name,x,y,z,sx,sy,sz,material)
    # Narrow sheet laps conform to each sloped plane, including the hip transitions.
    for i in range(67):
        x=-ex+.25+i*.81
        for j in range(20):
            z1=-ez+j*(2*ez/20);z2=-ez+(j+1)*(2*ez/20)
            face=[(x-.010,roof_y(x-.010,z1)+.009,z1),(x+.010,roof_y(x+.010,z1)+.009,z1),(x+.010,roof_y(x+.010,z2)+.009,z2),(x-.010,roof_y(x-.010,z2)+.009,z2)]
            if cross(sub(face[1],face[0]),sub(face[2],face[0]))[1]<0:face.reverse()
            model.mesh('sheet_lap',[face],trim)
    b('ridge_flashing',0,ridge+.035,0,ridge_x*2+.10,.07,.22,trim)
    for side in (-1,1):b('eave_drip',0,eave-.02,side*ez,width+.70,.09,.065,trim)

    for i,x in enumerate((-22,-13,-3,7,17,24)):
        z=1.70 if i%2==0 else -1.60
        corners=[roof_y(x+dx,z+dz) for dx in (-.48,.48) for dz in (-.40,.40)]
        low=min(corners)-.15;top=max(corners)+.62
        flashing=[(x+dx,roof_y(x+dx,z+dz)+.018,z+dz) for dx,dz in ((-.55,-.46),(.55,-.46),(.55,.46),(-.55,.46))]
        if cross(sub(flashing[1],flashing[0]),sub(flashing[2],flashing[0]))[1]<0:flashing.reverse()
        model.mesh('vent_apron',[flashing],trim)
        b('vent_shaft',x,(low+top)/2,z,.75,top-low,.56,render)
        b('vent_opening',x,top+.045,z,.63,.09,.46,dark)
        for side in (-1,1):b('cap_bracket',x+side*.24,top+.08,z,.045,.16,.44,trim)
        b('vent_cap',x,top+.18,z,1.02,.07,.82,trim)

    # Low maintenance hatches sit on the slope, not floating flat on top.
    for x,z in ((-8,2.7),(14,-2.5)):
        sx,sz=1.15,.90
        top=[(x+dx,roof_y(x+dx,z+dz)+.08,z+dz) for dx,dz in ((-sx/2,-sz/2),(sx/2,-sz/2),(sx/2,sz/2),(-sx/2,sz/2))]
        roof_slab('maintenance_hatch',top)
        for side in (-1,1):
            dz=side*sz/2
            line=[(x-sx/2,roof_y(x-sx/2,z+dz)+.09,z+dz-.025),(x+sx/2,roof_y(x+sx/2,z+dz)+.09,z+dz-.025),(x+sx/2,roof_y(x+sx/2,z+dz)+.09,z+dz+.025),(x-sx/2,roof_y(x-sx/2,z+dz)+.09,z+dz+.025)]
            if cross(sub(line[1],line[0]),sub(line[2],line[0]))[1]<0:line.reverse()
            model.mesh('hatch_flashing',[line],trim)
    # Restrained roof antenna detail, not a copied manufacturer product.
    x=5.5;z=.55;bottom=roof_y(x,z)-.10
    b('antenna_mast',x,bottom+.65,z,.035,1.30,.035,trim)
    for y,length in ((bottom+.80,.80),(bottom+1.02,1.02),(bottom+1.20,.65)):
        b('antenna_element',x,y,z,length,.018,.024,trim)

    model.doc['nodes'][0].setdefault('extras',{})['roof_reference_scope']={
        'type':style,'reference_files':['user-roof-3.png'],'vent_stacks':6,'maintenance_hatches':2,
        'roof_planes':2 if style=='duas_aguas' else 4,'ridge_y':ridge,'eave_y':eave,
        'scope':'same five-storey facade; original proposed roof variation, not exact reconstruction',
        'dimensions':'artistic estimates; not surveyed'
    }
