"""Local script-authored exterior; reference: docs/main/references/soviet-buildings/reference_1.jpg.
Run: python ferramentas/soviet_housing/build.py. Dimensions illustrative, not surveyed."""
import sys, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
from build_ak47_classic import GLB, box, profile, unit, cross, sub
from materials import add_surface, painted_albedo, rain_streak, rgb, tinted_scan
from rooftop import attach as attach_rooftop
from pitched_roof import attach as attach_pitched_roof
OUT=ROOT/'assets/environment_3d/soviet_housing'

def wall_image(aged):
    rng=random.Random(920 if aged else 921); n=512
    im=Image.new('RGB',(n,n)); p=im.load()
    for y in range(n):
        for x in range(n):
            a=rng.gauss(0,4 if aged else 2.0)+3*math.sin(x/37)*math.sin(y/71)
            if aged: a+=6*math.sin(x/55+y/121)+4*math.sin(x/23-y/69)
            p[x,y]=tuple(max(0,min(255,round(c+a))) for c in ((190,127,109) if aged else (206,143,124)))
    if aged:
        d=ImageDraw.Draw(im)
        for i in range(140):
            x=rng.randrange(n); y=rng.randrange(n); length=rng.randrange(5,65)
            d.line((x,y,x+rng.randrange(-2,3),min(n-1,y+length)),fill=(rng.randrange(140,170),rng.randrange(100,120),rng.randrange(85,105)),width=1)
        # Small irregular areas of lost paint reveal neutral underlying plaster.
        # This is original procedural paint, never sampled from the source photo.
        for i in range(105):
            cx,cy=rng.randrange(n),rng.randrange(n)
            rx,ry=rng.uniform(1.2,5.5),rng.uniform(2,12)
            points=[]
            for j in range(11):
                angle=j*math.tau/11; r=rng.uniform(.5,1.15)
                points.append((cx+math.cos(angle)*rx*r,cy+math.sin(angle)*ry*r))
            d.polygon(points,fill=(155,137,119))
            inner=[(cx+(x-cx)*.72,cy+(y-cy)*.72) for x,y in points]
            d.polygon(inner,fill=(194,181,158))
    return im.filter(ImageFilter.GaussianBlur(.4))

def build(aged,roof_style='flat',bay_count=18):
    if roof_style not in ('flat','duas_aguas','quatro_aguas'):
        raise ValueError('Unknown roof style: '+str(roof_style))
    if bay_count not in (12,18,24) or (bay_count!=18 and roof_style!='flat'):
        raise ValueError('Supported volume counts are 12/18/24; new lengths use flat roofs')
    m=GLB(); m.doc['nodes'][0]['name']='Soviet_low_block_exterior'; groups={}
    def mat(name,c,rough=.8,tex=None): return m.material(name,c,0,rough,tex)
    plaster=add_surface(m,'aged_mineral_render' if aged else 'preserved_mineral_render','white_plaster_02',albedo=painted_albedo(aged),normal_strength=.48,roughness_floor=.82)
    concrete=add_surface(m,'exposed_concrete','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(127,123,113) if aged else (140,135,124),1.7),normal_strength=.60,roughness_floor=.85)
    frame=add_surface(m,'painted_frames','white_plaster_02',albedo=tinted_scan('white_plaster_02',(180,173,159) if aged else (198,190,176),.28),normal_strength=.08,roughness=.90,roughness_floor=.76)
    brown_frame=mat('old_timber_frames',rgb('706652'),.88)
    steel=mat('galvanized_steel',rgb('66665d'),.78)
    dark=mat('recess_shadow',rgb('161d1a'))
    glass=mat('window_glazing',rgb('4b514e'),.18)
    m.doc['materials'][glass]['pbrMetallicRoughness']['baseColorFactor'][3]=.48
    m.doc['materials'][glass]['alphaMode']='BLEND'
    glass_shades=[glass]
    for i,tone in enumerate(('444a46','5b6059','353c37')):
        item=mat('window_glazing_'+str(i),rgb(tone),.18+i*.025)
        m.doc['materials'][item]['pbrMetallicRoughness']['baseColorFactor'][3]=.40+i*.08
        m.doc['materials'][item]['alphaMode']='BLEND'
        glass_shades.append(item)
    curtain=mat('interior_backing_fabric',rgb('a9a18f'),.98)
    joint=mat('panel_joint',rgb('776658' if aged else '826a56'),.96)
    roof=mat('weathered_roof_metal',rgb('66665c' if aged else '757569'),.86)
    membrane=add_surface(m,'roof_membrane','asphalt_03',albedo=tinted_scan('asphalt_03',(65,64,58) if aged else (73,72,65),.5),normal_strength=.22,roughness=.99,roughness_floor=.82) if roof_style=='flat' else None
    pitch_sheet=add_surface(m,'painted_roof_metal','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(76,79,73) if aged else (88,92,85),.50),normal_strength=.08,roughness=.94,roughness_floor=.70) if roof_style!='flat' else None
    door=mat('entrance_door',rgb('68695b'),.86)
    # Restrained warm-gray family: no competing blue/green/yellow balcony blocks.
    panel_tones=((146,142,130),(157,150,135),(130,127,115),(174,168,153),(139,136,123))
    colors=[add_surface(m,'panel_'+str(i),'concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',c,1.15),normal_strength=.22,roughness=.96,roughness_floor=.82) for i,c in enumerate(panel_tones)]
    stain=mat('localized_rain_streaks',(1,1,1),.99,m.texture('rain_streak_mask',rain_streak(aged)))
    m.doc['materials'][stain]['alphaMode']='BLEND'
    chip=mat('exposed_undercoat',rgb('948975'),.97)
    # Consolidate all solids by material, retaining actual authored faces.
    original=m.mesh
    def collect(name,faces,material,parent=0): groups.setdefault(material,[]).extend(faces)
    m.mesh=collect
    def b(name,x,y,z,sx,sy,sz,ma): box(m,name,x,y,z,sx,sy,sz,ma,bevel=.003)
    W=bay_count*3; D=9; bottom=.55; floor=2.7; H=bottom+5*floor
    balcony_bays={12:(0,5,9,11),18:(0,5,9,13,17),24:(0,5,9,13,17,21,23)}[bay_count]
    entrance_bays={12:(3,10),18:(3,11,16),24:(3,11,16,22)}[bay_count]
    b('foundation',0,.275,0,W,.55,D,concrete)

    b('left_blind_gable',-W/2+.18,(H+bottom)/2,0,.36,H-bottom,D,plaster)
    b('right_blind_gable',W/2-.18,(H+bottom)/2,0,.36,H-bottom,D,plaster)
    b('roof',0,H+.10,0,W+.55,.20,D+.65,roof)
    # Sheet laps, fascia, gutters and downpipes give the shallow roof a built edge.
    for sign in (-1,1):
        b('metal_fascia',0,H-.015,sign*4.80,W+.58,.22,.075,roof)
        b('rain_gutter',0,H-.12,sign*4.88,W+.65,.11,.16,steel)
    if roof_style=='flat':
        attach_rooftop(m,b,H,W,D,{'concrete':concrete,'steel':steel,'frame':frame,'dark':dark,'membrane':membrane})
    else:
        attach_pitched_roof(m,b,H,W,D,{'concrete':concrete,'steel':steel,'plaster':plaster,'dark':dark,'roof':pitch_sheet},roof_style)
    for base_x in (-26.65,-10.65,13.35,26.65):
        x=base_x*(W/54)
        b('downpipe',x,H/2,4.67,.085,H-.22,.085,roof)
        for y in (1.0,4.0,7.0,10.0,13.0): b('downpipe_bracket',x,y,4.61,.18,.045,.20,steel)
    # Narrow material seams articulate construction without changing the silhouette.
    for f in range(1,5):
        y=bottom+f*floor
        b('front_floor_joint',0,y,4.506,W-.03,.018,.012,joint)
        for sign in (-1,1):
            b('gable_floor_joint',sign*(W/2+.004),y,0,.012,.018,D-.03,joint)
    for k in range(1,bay_count):
        b('front_vertical_joint',-W/2+k*3,(H+bottom)/2,4.506,.016,H-bottom,.012,joint)
    # Preserve each three-unit facade bay; change quantity, never stretch its openings.
    for bay in range(bay_count):
        x=-W/2+1.5+bay*3; balcony=bay in balcony_bays
        for f in range(5):
            y=bottom+f*floor
            entrance=(bay in entrance_bays and f==0)
            ww=2.34 if balcony else (1.35 if not entrance else 1.55)
            low=.18 if entrance else (.35 if balcony else .75)
            high=2.45 if entrance else (2.46 if balcony else 2.12)
            for xx,sx in ((x-(3+ww)/4,(3-ww)/2),(x+(3+ww)/4,(3-ww)/2)):
                b('wall_pier',xx,y+floor/2,4.32,sx,floor,.36,plaster)
            b('sill_wall',x,y+low/2,4.32,ww,low,.36,plaster)
            b('lintel_wall',x,y+(high+floor)/2,4.32,ww,floor-high,.36,plaster)
            # inset behind plane and surrounding frame, visibly recessed
            b('recess',x,y+(high+low)/2,4.09,ww,high-low,.025,dark)
            if entrance:
                b('entrance_door',x,y+(high+low)/2,4.13,ww-.18,high-low-.10,.05,door)
                for side in (-1,1): b('door_jamb',x+side*(ww/2-.06),y+(low+high)/2,4.24,.08,high-low,.10,steel)
                b('door_lintel',x,y+high-.03,4.24,ww,.08,.10,steel)
                b('entrance_step',x,y+.08,4.8,ww+.35,.16,.66,concrete)
                b('entrance_pull',x+ww*.25,y+1.10,4.21,.025,.28,.08,steel)
                # arched projecting awning built as an extruded curved profile
                pts=[(x-.98,y+2.47),(x+.98,y+2.47)]+[(x+math.cos(t)*.98,y+2.47+math.sin(t)*.24) for t in [i*math.pi/12 for i in range(1,12)]]
                profile(m,'arched_canopy',pts,.95,concrete,.003,4.79)
                continue
            pane=glass_shades[(bay*3+f)%len(glass_shades)]
            b('glass',x,y+(high+low)/2,4.15,ww-.10,high-low-.10,.018,pane)
            z=4.20; thick=.065
            for xx in (x-ww/2+.04,x+ww/2-.04): b('vertical_frame',xx,y+(high+low)/2,z,thick,high-low,.09,frame)
            for yy in (y+low+.04,y+high-.04): b('horizontal_frame',x,yy,z,ww,thick,.09,frame)
            if balcony:
                # Individual projecting slabs, with open or resident-enclosed fronts.
                front=5.68; back=4.48; depth=front-back
                b('balcony_slab',x,y+.26,(front+back)/2,ww+.18,.16,depth,concrete)
                if f==4:
                    b('top_balcony_cap',x,y+2.96,(front+back)/2,ww+.20,.16,depth+.10,concrete)
                    b('top_balcony_flashing',x,y+3.05,(front+back)/2,ww+.26,.035,depth+.15,roof)
                enclosed=(bay+f*2)%5 not in (0,1)
                local_frame=brown_frame if (bay+f)%4==1 else (steel if (bay+f)%4==2 else frame)
                # Door and adjacent window at the rear of the real balcony volume.
                # This shallow closed backing is not a playable room interior.
                b('balcony_back_window_sill',x-.42,y+.68,4.245,1.23,.44,.12,plaster)
                b('balcony_back_window',x-.42,y+1.60,4.27,1.12,1.40,.024,pane)
                b('balcony_back_door',x+.72,y+1.34,4.255,.67,2.05,.06,door)
                b('balcony_back_door_glass',x+.72,y+1.70,4.295,.48,1.10,.024,pane)
                for xx in (x-.99,x+.15,x+.36,x+1.08): b('balcony_back_jamb',xx,y+1.42,4.31,.055,2.25,.065,local_frame)
                b('balcony_back_header',x,y+2.53,4.31,ww,.065,.08,local_frame)
                b('balcony_door_handle',x+.92,y+1.24,4.34,.04,.16,.045,steel)
                panel_h=.66 if enclosed else .73
                panel_y=y+.34+panel_h/2
                b('balcony_front_panel',x,panel_y,front,ww,panel_h,.08,colors[(bay+f*3)%len(colors)] if enclosed else concrete)
                for side in (-1,1):
                    b('balcony_side_panel',x+side*(ww/2-.04),panel_y,(front+back)/2,.08,panel_h,depth,colors[(bay+f*3)%len(colors)] if enclosed else concrete)
                b('balcony_top_rail',x,y+.34+panel_h,front,ww+.08,.06,.09,local_frame)
                if enclosed:
                    z=front-.015; base=y+.34+panel_h; top=y+2.63
                    b('balcony_front_glazing',x,(base+top)/2,z,ww-.09,top-base,.018,pane)
                    for side in (-1,1):
                        b('balcony_side_glazing',x+side*(ww/2-.04),(base+top)/2,(front+back)/2,.018,top-base,depth-.08,pane)
                        b('balcony_corner_post',x+side*ww/2,(base+top)/2,front,.065,top-base,.08,local_frame)
                        b('balcony_side_midpost',x+side*(ww/2-.03),(base+top)/2,(front+back)/2,.06,top-base,.055,local_frame)
                        b('balcony_side_header',x+side*(ww/2-.03),top,(front+back)/2,.065,.07,depth,local_frame)
                        b('balcony_upper_side_filler',x+side*(ww/2-.03),y+2.755,(front+back)/2,.07,.25,depth,local_frame)
                    count=(3,4,5,3,4)[(bay+f)%5]
                    for j in range(1,count):
                        b('balcony_mullion',x-ww/2+j*ww/count,(base+top)/2,front+.025,.045,top-base,.06,local_frame)
                        b('balcony_sash_inset',x-ww/2+j*ww/count+.034,(base+top)/2,front+.045,.018,top-base-.08,.035,local_frame)
                    b('balcony_header',x,top,front,ww,.065,.09,local_frame)
                    b('balcony_upper_filler',x,y+2.755,front,ww,.25,.07,local_frame)
                    if (bay+f)%3==0: b('balcony_crossbar',x,base+(top-base)*.68,front+.025,ww,.045,.06,local_frame)
                else:
                    for j in range(7): b('open_balcony_baluster',x-ww*.45+j*ww*.15,y+1.20,front,.035,.40,.04,frame)
                    b('open_balcony_handrail',x,y+1.40,front,ww+.08,.06,.08,frame)
                    for side in (-1,1):
                        b('open_balcony_side_handrail',x+side*ww/2,y+1.40,(front+back)/2,.06,.06,depth,frame)
                        for z in (back+.10,front-.10): b('open_balcony_side_baluster',x+side*ww/2,y+1.20,z,.035,.40,.04,frame)
                if aged:
                    # Chips belong to vulnerable slab/panel edges, not all-over noise.
                    for j in range(4):
                        xx=x-ww*.42+j*ww*.26
                        m.mesh('balcony_paint_chip',[[(xx,y+.36,front+.045),(xx+.13,y+.36,front+.045),(xx+.09,y+.47,front+.045),(xx+.025,y+.44,front+.045)]],chip)
            else:
                b('window_mullion',x,y+(low+high)/2,4.24,.055,high-low,.08,frame)
                b('window_transom',x-ww/4,y+high-.37,4.245,ww/2,.045,.08,frame)
                b('window_sill',x,y+low,4.32,ww+.14,.07,.30,frame)
                if (bay+f)%3==0:
                    b('curtain_backing',x+.16,y+(low+high)/2,4.11,ww*.48,high-low-.12,.01,curtain)
                if f>0:
                    for sign in (-1,1):
                        xx=x+sign*ww*.44
                        m.mesh('sill_runoff',[[(xx-.09,y+low-.68,4.507),(xx+.09,y+low-.68,4.507),(xx+.09,y+low-.02,4.507),(xx-.09,y+low-.02,4.507)]],stain)
    # Estimated rear facade, constructed around actual recessed window openings.
    for bay in range(bay_count):
        x=-W/2+1.5+bay*3
        for f in range(5):
            y=bottom+f*floor; ww=1.38; low=.75; high=2.12
            for xx in (x-(3+ww)/4,x+(3+ww)/4): b('rear_pier',xx,y+floor/2,-4.32,(3-ww)/2,floor,.36,plaster)
            b('rear_sill_wall',x,y+low/2,-4.32,ww,low,.36,plaster)
            b('rear_lintel',x,y+(high+floor)/2,-4.32,ww,floor-high,.36,plaster)
            b('rear_recess',x,y+(low+high)/2,-4.09,ww,high-low,.025,dark)
            b('rear_glazing',x,y+(low+high)/2,-4.15,ww-.10,high-low-.10,.035,glass)
            for xx in (x-ww/2+.04,x,x+ww/2-.04): b('rear_frame',xx,y+(low+high)/2,-4.20,.055,high-low,.07,frame)
            for yy in (y+low+.04,y+high-.04): b('rear_frame',x,yy,-4.20,ww,.055,.07,frame)
    m.mesh=original
    for material,faces in groups.items():
        node=original(m.doc['materials'][material]['name'],faces,material)
        primitive=m.doc['meshes'][m.doc['nodes'][node]['mesh']]['primitives'][0]
        uvs=[]; tangents=[]
        tile=1.15 if material==plaster else (3.0 if material==concrete or m.doc['materials'][material]['name'] in ('roof_membrane','roof_service_render') else 1.0)
        for face in faces:
            normal=unit(cross(sub(face[1],face[0]),sub(face[2],face[0])))
            if abs(normal[2])>.45:
                uv=[(p[0]/tile,p[1]/tile) for p in face]; tangent=(1,0,0); bitangent=(0,1,0)
            elif abs(normal[1])>.45:
                uv=[(p[0]/tile,p[2]/tile) for p in face]; tangent=(1,0,0); bitangent=(0,0,1)
            else:
                uv=[(p[2]/tile,p[1]/tile) for p in face]; tangent=(0,0,1); bitangent=(0,1,0)
            if material==stain: uv=[(0,1),(1,1),(1,0),(0,0)]
            sign=1 if sum(a*b for a,b in zip(cross(normal,tangent),bitangent))>=0 else -1
            # Gram-Schmidt tangent projection is also valid on the small bevel faces.
            dot=sum(a*b for a,b in zip(normal,tangent))
            tangent=unit(tuple(tangent[i]-normal[i]*dot for i in range(3)))
            uvs.extend(uv);tangents.extend([(*tangent,sign)]*len(face))
        primitive['attributes']['TEXCOORD_0']=m.accessor(uvs,'VEC2',2)
        primitive['attributes']['TANGENT']=m.accessor(tangents,'VEC4',4)
    m.doc['asset']['copyright']='Original scripted geometry; reused project Poly Haven CC0 PBR maps with painted-albedo derivative; building reference photograph not embedded'
    OUT.mkdir(parents=True,exist_ok=True)
    condition='envelhecido' if aged else 'conservado'
    family={12:'compacto_',18:('' if roof_style=='flat' else roof_style+'_'),24:'alongado_'}[bay_count]
    if bay_count!=18:
        m.doc['nodes'][0].setdefault('extras',{})['volume_variation']={'facade_bays':bay_count,'module_width':3,'floors':5,'body_width':W,'body_depth':D,'balcony_bays':list(balcony_bays),'entrance_bays':list(entrance_bays),'design_scope':'original length variation; not an exact measured building'}
    path=OUT/('bloco_baixo_'+family+condition+'.glb')
    m.save(path); print(path, 'triangles',m.triangles)
    return path

if __name__=='__main__':
    build(False);build(True)
