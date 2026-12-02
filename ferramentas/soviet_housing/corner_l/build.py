"""Original scripted L-shaped exterior; run: python -B ferramentas/soviet_housing/corner_l/build.py.
Dimensions are design proposals in metres, not a measured building. No interiors.
"""
import sys
import json
import hashlib
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'ferramentas/soviet_housing'), str(ROOT / 'ferramentas')]
from build_ak47_classic import GLB, box, unit, cross, sub
from materials import add_surface, painted_albedo, tinted_scan, rgb
from geometry import solid_plan, pipe, dish

OUT = ROOT / 'assets/environment_3d/soviet_housing'
FLOOR, BASE, H = 2.7, .55, 14.05
# Clockwise exterior contour: the two body rectangles touch, but never overlap.
PLAN = [(0,0),(30,0),(30,9),(9,9),(9,27),(0,27)]
CONTOUR = PLAN+[PLAN[0]]

def assert_owned(config=None):
    root=ROOT/('output/soviet-housing-corner-asymmetric' if config else 'output/soviet-housing-corner')
    claim=json.loads((root/'production-claim.json').read_text(encoding='utf-8'))
    if claim['owner']!=('soviet-housing-conversation-corner-asymmetric' if config else 'soviet-housing-conversation-corner-l'):raise RuntimeError('Production claim changed')
    for name,digest in json.loads((root/'protected-before.json').read_text()).items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Previous asset changed: '+name)

def build(aged, config=None):
    if config not in (None, 'asymmetric'): raise ValueError('Unsupported variant')
    assert_owned(config)
    PLAN = [(0,0),(42,0),(42,9),(9,9),(9,18),(0,18)] if config else globals()['PLAN']
    CONTOUR = PLAN+[PLAN[0]]
    m = GLB()
    m.doc['nodes'][0]['name'] = 'L_low_housing_exterior'
    plaster = add_surface(m, 'aged_mineral_render' if aged else 'preserved_mineral_render', 'white_plaster_02', albedo=painted_albedo(aged), normal_strength=.48, roughness_floor=.82)
    concrete = add_surface(m, 'exposed_concrete', 'concrete_floor_worn_001', albedo=tinted_scan('concrete_floor_worn_001', (127,123,113) if aged else (140,135,124), 1.7), normal_strength=.6, roughness_floor=.85)
    membrane = add_surface(m, 'roof_membrane', 'asphalt_03', albedo=tinted_scan('asphalt_03', (65,64,58) if aged else (73,72,65), .5), normal_strength=.22, roughness=.99, roughness_floor=.82)
    frame = add_surface(m, 'painted_frames', 'white_plaster_02', albedo=tinted_scan('white_plaster_02', (180,173,159) if aged else (198,190,176), .28), normal_strength=.08, roughness=.90, roughness_floor=.76)
    steel = m.material('galvanized_steel', rgb('66665d'), 0, .78)
    dark = m.material('recess_shadow', rgb('161d1a'), 0, .95)
    glass = m.material('window_glazing', rgb('4b514e'), 0, .2)
    m.doc['materials'][glass]['pbrMetallicRoughness']['baseColorFactor'][3]=.5
    m.doc['materials'][glass]['alphaMode']='BLEND'
    door = m.material('entrance_door', rgb('68695b'), 0, .86)
    panel=add_surface(m,'balcony_mineral_panels','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(140,136,123) if aged else (157,150,135),1.1),normal_strength=.22,roughness=.96,roughness_floor=.82)
    housings=add_surface(m,'roof_service_render','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(132,129,119) if aged else (145,141,130),1.1),normal_strength=.4,roughness_floor=.85)
    # Dedicated groups permit real closure/junction tests, not just material totals.
    structural=m.material('roof_edge_metal',rgb('66665d'),0,.86)
    groups = {}
    original = m.mesh
    def collect(name, faces, material, parent=0): groups.setdefault(material, []).extend(faces)
    m.mesh = collect
    def b(name,x,y,z,sx,sy,sz,mat):
        assert min(sx,sy,sz)>0, (name,sx,sy,sz)
        box(m,name,x,y,z,sx,sy,sz,mat,bevel=min(.003,min(sx,sy,sz)*.35))
    # One continuous concave shell, not two intersecting complete buildings.
    solid_plan(m,'foundation',PLAN,0,.55,concrete)
    solid_plan(m,'roof_structural_deck',PLAN,H,H+.20,concrete)
    solid_plan(m,'roof_membrane',PLAN,H+.20,H+.226,membrane)
    wall_intervals=[];opening_records=[];balcony_records=[]
    # Exterior edges only: no parapet across the seam between roof arms.
    for i, ((x0,z0),(x1,z1)) in enumerate(zip(CONTOUR,CONTOUR[1:])):
        dx,dz=x1-x0,z1-z0
        length=abs(dx)+abs(dz); ux,uz=dx/length,dz/length
        # Contour is CCW in plan; right-hand normal points outside.
        nx,nz=uz,-ux
        horizontal=bool(dx)
        def part(name,t,y,offset,width,height,depth,mat):
            x=x0+ux*t+nx*offset; z=z0+uz*t+nz*offset
            b(name,x,y,z,width if horizontal else depth,height,depth if horizontal else width,mat)
        # Horizontal faces own convex corners; vertical faces butt against them.
        # At the concave return, extend the vertical strip to close the wall join.
        prev=PLAN[(i-1)%len(PLAN)];following=PLAN[(i+2)%len(PLAN)]
        turn_start=(x0-prev[0])*dz-(z0-prev[1])*dx
        turn_end=dx*(following[1]-z1)-dz*(following[0]-x1)
        wall_start=0 if horizontal else (.36 if turn_start>0 else -.36)
        wall_end=length if horizontal else (length-.36 if turn_end>0 else length+.36)
        parapet_start=0 if horizontal else (.20 if turn_start>0 else -.20)
        parapet_end=length if horizontal else (length-.20 if turn_end>0 else length+.20)
        wall_intervals.append({'edge':i,'start':wall_start,'end':wall_end,'direction':[ux,uz],'normal':[nx,nz]})
        part('perimeter_parapet',(parapet_start+parapet_end)/2,H+.37,-.10,parapet_end-parapet_start,.30,.20,concrete)
        # Same-depth butt joins avoid coplanar crossing coping slabs at corners.
        part('perimeter_coping',(parapet_start+parapet_end)/2,H+.535,-.10,parapet_end-parapet_start,.03,.20,structural)
        balcony_bays=({0:(1,5,8,12),2:(2,5,8),3:(1,),5:(1,4)} if config else {0:(1,5,8),2:(2,5),3:(1,4),5:(2,6)}).get(i,())
        def wall_piece(name,start,end,y,h):
            start=max(start,wall_start);end=min(end,wall_end)
            if end>start:part(name,(start+end)/2,y,-.18,end-start,h,.36,plaster)
        for bay in range(round(length/3)):
            t=bay*3+1.5
            for f in range(5):
                y=BASE+f*FLOOR
                entrance = f==0 and (((i,bay) in ((2,1),(3,0),(0,3),(0,10))) if config else ((i==2 and bay==1) or (i==3 and bay==3) or (i==0 and bay==3)))
                balcony=bay in balcony_bays
                ww=2.34 if balcony else 1.35
                low=.10 if entrance else (.28 if balcony else .75)
                high=2.45 if entrance else (2.48 if balcony else 2.12)
                pier=(3-ww)/2
                wall_piece('wall_pier',t-1.5,t-ww/2,y+FLOOR/2,FLOOR)
                wall_piece('wall_pier',t+ww/2,t+1.5,y+FLOOR/2,FLOOR)
                wall_piece('sill_wall',t-ww/2,t+ww/2,y+low/2,low)
                wall_piece('lintel_wall',t-ww/2,t+ww/2,y+(high+FLOOR)/2,FLOOR-high)
                opening_records.append({'edge':i,'bay':bay,'floor':f,'width':ww,'low':y+low,'high':y+high,'entrance':entrance,'balcony':balcony})
                part('recess',t,y+(high+low)/2,-.34,ww,high-low,.025,dark)
                part('door' if entrance else 'window_glazing',t,y+(high+low)/2,-.30,ww-.10,high-low-.10,.035,door if entrance else glass)
                for side in (-1,1):
                    part('vertical_frame',t+side*(ww/2-.04),y+(high+low)/2,-.245,.065,high-low,.09,frame)
                for yy in (y+low+.04,y+high-.04):
                    part('horizontal_frame',t,yy,-.245,ww,.065,.09,frame)
                if entrance:
                    part('entrance_step',t,y+.08,.26,ww+.35,.16,.52,concrete)
                    # Brackets are in contact with the lintel and the canopy.
                    part('canopy',t,y+2.53,.34,ww+.42,.12,.68,concrete)
                    for side in (-1,1):
                        part('canopy_bracket',t+side*.54,y+2.35,.12,.09,.30,.25,steel)
                elif balcony:
                    front=1.20;back=-.05;depth=front-back
                    part('balcony_slab',t,y+.20,.575,ww+.14,.16,depth,concrete)
                    panel_h=.72
                    part('balcony_front_panel',t,y+.28+panel_h/2,front,ww,panel_h,.08,panel)
                    for side in (-1,1):part('balcony_side_panel',t+side*(ww/2-.04),y+.28+panel_h/2,.575,.08,panel_h,depth,panel)
                    part('balcony_rail',t,y+1.02,front,ww+.08,.055,.08,frame)
                    part('balcony_back_door',t+.67,y+1.36,-.285,.66,2.08,.05,door)
                    part('balcony_back_door_glass',t+.67,y+1.70,-.245,.47,1.10,.018,glass)
                    part('balcony_door_handle',t+.89,y+1.25,-.205,.035,.16,.04,steel)
                    enclosed=(i+bay+f)%3!=0
                    if enclosed:
                        base=y+1.05;top=y+2.67
                        part('balcony_front_glass',t,(base+top)/2,front-.02,ww-.08,top-base,.018,glass)
                        for side in (-1,1):
                            part('balcony_corner_post',t+side*ww/2,(base+top)/2,front,.06,top-base,.07,frame)
                            part('balcony_side_glass',t+side*(ww/2-.035),(base+top)/2,.575,.018,top-base,depth-.10,glass)
                            part('balcony_side_header',t+side*(ww/2-.03),top,.575,.06,.06,depth,frame)
                        count=3+(bay+f)%2
                        for j in range(1,count):part('balcony_sash',t-ww/2+j*ww/count,(base+top)/2,front+.015,.045,top-base,.055,frame)
                        part('balcony_header',t,top,front,ww,.07,.08,frame)
                        part('balcony_upper_filler',t,y+2.73,front,ww,.13,.075,frame)
                    else:
                        for j in range(7):part('balcony_baluster',t-ww*.45+j*ww*.15,y+1.20,front,.028,.38,.035,steel)
                        part('balcony_handrail',t,y+1.40,front,ww+.08,.045,.075,steel)
                        for side in (-1,1):part('balcony_side_handrail',t+side*ww/2,y+1.40,.575,.045,.045,depth,steel)
                    if f==4:
                        part('balcony_cap',t,y+2.98,.575,ww+.18,.15,depth+.10,concrete)
                    balcony_records.append({'edge':i,'bay':bay,'floor':f,'enclosed':enclosed,'projection':front,'width':ww})
                else:
                    part('window_mullion',t,y+(low+high)/2,-.225,.055,high-low,.07,frame)
                    part('window_sill',t,y+low,-.09,ww+.14,.07,.30,frame)
    # Roof equipment sits on the continuous membrane, never over the courtyard.
    for x,z in (((5,4.5),(20,4.5),(4.5,12)) if config else ((5,4.5),(20,4.5),(4.5,19))):
        b('vent_plinth',x,H+.29,z,1,.13,.90,concrete)
        b('vent_shaft',x,H+.66,z,.75,.65,.60,concrete)
        b('vent_opening',x,H+1.015,z,.66,.06,.50,dark)
        for sign in (-1,1):
            b('vent_cap_support',x+sign*.30,H+1.05,z,.05,.16,.45,steel)
        b('vent_cap',x,H+1.15,z,1,.07,.85,steel)
    deck=H+.226
    for x,z in ((12,4.5),(4.5,15)):
        b('access_plinth',x,deck+.08,z,2.65,.16,2.3,housings)
        b('service_housing',x,deck+.79,z,2.4,1.42,2.05,housings)
        b('service_cap',x,deck+1.55,z,2.65,.10,2.3,membrane)
        b('service_door',x+.4,deck+.78,z+1.047,.72,1.22,.045,steel)
        b('service_pull',x+.63,deck+.78,z+1.09,.025,.17,.05,frame)
        for yy in (.62,.76,.90):b('service_louvre',x-.64,deck+yy,z+1.05,.35,.035,.025,dark)
    for x,z in (((35,4.5),(6.5,15)) if config else ((25,4.5),(4.5,23))):
        b('round_vent_base',x,deck+.07,z,.42,.14,.42,steel)
        pipe(m,'round_vent',(x,deck+.10,z),(x,deck+.70,z),.11,steel)
        pipe(m,'round_vent_cowl',(x,deck+.73,z),(x,deck+.78,z),.22,steel)
    for a,c in ((((2,deck+.18,6.8),(38,deck+.18,6.8)),((2.5,deck+.18,10),(2.5,deck+.18,16))) if config else (((2,deck+.18,6.8),(26,deck+.18,6.8)),((2.5,deck+.18,10),(2.5,deck+.18,24)))):
        pipe(m,'roof_conduit',a,c,.04,steel)
        for k in range(7):
            factor=k/6;x=a[0]+(c[0]-a[0])*factor;z=a[2]+(c[2]-a[2])*factor
            b('conduit_support',x,deck+.08,z,.20,.16,.20,housings)
    dish(m,b,'roof_dish_1',22,deck,2.3,frame,steel)
    dish(m,b,'roof_dish_2',3,deck,16 if config else 22.5,frame,steel)
    m.mesh=original
    for mat,faces in groups.items():
        node=original(m.doc['materials'][mat]['name'],faces,mat)
        primitive=m.doc['meshes'][m.doc['nodes'][node]['mesh']]['primitives'][0]
        uvs=[]; tangents=[]
        tile=1.15 if mat==plaster else (3.0 if mat in (concrete,membrane,housings) else 1.0)
        for face in faces:
            normal=unit(cross(sub(face[1],face[0]),sub(face[2],face[0])))
            if abs(normal[2])>.45:
                uv=[(p[0]/tile,p[1]/tile) for p in face]; tangent=(1,0,0); bitangent=(0,1,0)
            elif abs(normal[1])>.45:
                uv=[(p[0]/tile,p[2]/tile) for p in face]; tangent=(1,0,0); bitangent=(0,0,1)
            else:
                uv=[(p[2]/tile,p[1]/tile) for p in face]; tangent=(0,0,1); bitangent=(0,1,0)
            if config:
                e1=sub(face[1],face[0]); e2=sub(face[2],face[0])
                du1,dv1=uv[1][0]-uv[0][0],uv[1][1]-uv[0][1]
                du2,dv2=uv[2][0]-uv[0][0],uv[2][1]-uv[0][1]
                det=du1*dv2-du2*dv1
                if abs(det)<1e-12: raise ValueError('Degenerate face UV')
                tangent=tuple((dv2*e1[j]-dv1*e2[j])/det for j in range(3))
                bitangent=tuple((-du2*e1[j]+du1*e2[j])/det for j in range(3))
            sign=1 if sum(a*b for a,b in zip(cross(normal,tangent),bitangent))>=0 else -1
            dot=sum(a*b for a,b in zip(normal,tangent))
            tangent=unit(tuple(tangent[i]-normal[i]*dot for i in range(3)))
            uvs.extend(uv); tangents.extend([(*tangent,sign)]*len(face))
        primitive['attributes']['TEXCOORD_0']=m.accessor(uvs,'VEC2',2)
        primitive['attributes']['TANGENT']=m.accessor(tangents,'VEC4',4)
    m.doc['asset']['copyright']='Original scripted geometry; project Poly Haven CC0 PBR maps and painted-albedo derivative'
    m.doc['nodes'][0]['extras']={'floors':5,'floor_height':FLOOR,'module':3,'window_width':1.35,'arm_depth':9,'footprint_rectangles':[[0,0,42 if config else 30,9],[0,9,9,18 if config else 27]],'plan':PLAN,'wall_intervals':wall_intervals,'openings':opening_records,'balconies':balcony_records,'roof_service_housings':2,'roof_dishes':2,'interiors':False,'dimensions':'artistic proposal; not surveyed'}
    path=OUT / ('bloco_baixo_esquina_l_'+('assimetrico_' if config else '')+('envelhecido' if aged else 'conservado')+'.glb')
    OUT.mkdir(parents=True,exist_ok=True)
    assert_owned(config)
    m.save(path)
    assert_owned(config)
    print(path, 'triangles',m.triangles)
    return path

if __name__ == '__main__':
    build(False)
    build(True)
