"""Local script-authored exterior; reference: docs/main/references/soviet-buildings/reference_1.jpg.
Run: python ferramentas/soviet_housing/build.py. Dimensions illustrative, not surveyed."""
import sys, math, random, json, hashlib, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
sys.path.insert(0,str(ROOT/'ferramentas'))
from build_ak47_classic import GLB, box, profile, unit, cross, sub
from materials import add_surface, painted_albedo, rain_streak, rgb, tinted_scan
from rooftop import attach as attach_rooftop
from pitched_roof import attach as attach_pitched_roof
from finishes import aggregate, teal
from macro_fields import uv_wall,uv_door
from joint_finish11 import selected as selected_joint11
from joint_finish32 import band_faces as joint_band11
from reveal_finish15 import is_primary_return
from canopy18 import attach as attach_primary_canopy
from notice19 import attach as attach_primary_notice
from plinth_finish22 import selected as selected_plinth22,paint as plinth_paint22,NEW as PLINTH22_NAME
from plinth_finish24 import paint as plinth_paint24,uv as plinth_uv24
OUT=Path(os.environ.get('HOUSING64_OUT',str(ROOT/'output/soviet-housing-video-exterior/review-64/candidate')))
PRIMARY_LEAF_ANGLE=85.0  # Visual pose proposal, not a surveyed video measurement.

def assert_owned():
    output=ROOT/'output/soviet-housing-video-exterior'
    claim64=json.loads((output/'review-64/production-claim.json').read_text())
    if claim64['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review64 owner changed')
    claim62=json.loads((output/'review-62/production-claim.json').read_text())
    if claim62['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review62 owner changed')
    claim61=json.loads((output/'review-61/production-claim.json').read_text())
    if claim61['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review61 owner changed')
    claim60=json.loads((output/'review-60/production-claim.json').read_text())
    if claim60['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review60 owner changed')
    claim58=json.loads((output/'review-58/production-claim.json').read_text())
    if claim58['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review58 owner changed')
    claim57=json.loads((output/'review-57/production-claim.json').read_text())
    if claim57['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review57 owner changed')
    claim53=json.loads((output/'review-53/production-claim.json').read_text())
    if claim53['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review53 owner changed')
    claim51=json.loads((output/'review-51/production-claim.json').read_text())
    if claim51['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review51 owner changed')
    claim50=json.loads((output/'review-50/production-claim.json').read_text())
    if claim50['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review50 owner changed')
    claim48=json.loads((output/'review-48/production-claim.json').read_text())
    if claim48['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review48 owner changed')
    claim45=json.loads((output/'review-45/production-claim.json').read_text())
    if claim45['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review45 owner changed')
    claim44=json.loads((output/'review-44/production-claim.json').read_text())
    if claim44['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review44 owner changed')
    claim43=json.loads((output/'review-43/production-claim.json').read_text())
    if claim43['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review43 owner changed')
    claim42=json.loads((output/'review-42/production-claim.json').read_text())
    if claim42['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review42 owner changed')
    claim41=json.loads((output/'review-41/production-claim.json').read_text())
    if claim41['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review41 owner changed')
    claim40=json.loads((output/'review-40/production-claim.json').read_text())
    if claim40['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review40 owner changed')
    claim39=json.loads((output/'review-39/production-claim.json').read_text())
    if claim39['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review39 owner changed')
    claim38=json.loads((output/'review-38/production-claim.json').read_text())
    if claim38['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review38 owner changed')
    claim36=json.loads((output/'review-36/production-claim.json').read_text())
    if claim36['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review36 owner changed')
    claim35=json.loads((output/'review-35/production-claim.json').read_text())
    if claim35['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review35 owner changed')
    claim34=json.loads((output/'review-34/production-claim.json').read_text())
    if claim34['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review34 owner changed')
    claim32=json.loads((output/'review-32/production-claim.json').read_text())
    if claim32['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review32 owner changed')
    claim30=json.loads((output/'review-30/production-claim.json').read_text())
    if claim30['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review30 owner changed')
    claim29=json.loads((output/'review-29/production-claim.json').read_text())
    if claim29['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review29 owner changed')
    claim28=json.loads((output/'review-28/production-claim.json').read_text())
    if claim28['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review28 owner changed')
    claim27=json.loads((output/'review-27/production-claim.json').read_text())
    if claim27['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review27 owner changed')
    claim26=json.loads((output/'review-26/production-claim.json').read_text())
    if claim26['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review26 owner changed')
    claim25=json.loads((output/'review-25/production-claim.json').read_text())
    if claim25['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review25 owner changed')
    claim24=json.loads((output/'review-24/production-claim.json').read_text())
    if claim24['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review24 owner changed')
    claim23=json.loads((output/'review-23/production-claim.json').read_text())
    if claim23['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review23 owner changed')
    claim22=json.loads((output/'review-22/production-claim.json').read_text())
    if claim22['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review22 owner changed')
    claim21=json.loads((output/'review-21/production-claim.json').read_text())
    if claim21['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review21 owner changed')
    claim20=json.loads((output/'review-20/production-claim.json').read_text())
    if claim20['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review20 owner changed')
    claim19=json.loads((output/'review-19/production-claim.json').read_text())
    if claim19['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review19 owner changed')
    claim18=json.loads((output/'review-18/production-claim.json').read_text())
    if claim18['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review18 owner changed')
    claim17=json.loads((output/'review-17/production-claim.json').read_text())
    if claim17['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review17 owner changed')
    claim15=json.loads((output/'review-15/production-claim.json').read_text())
    if claim15['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review15 owner changed')
    claim14=json.loads((output/'review-14/production-claim.json').read_text())
    if claim14['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review14 owner changed')
    claim13=json.loads((output/'review-13/production-claim.json').read_text())
    if claim13['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review13 owner changed')
    claim12=json.loads((output/'review-12/production-claim.json').read_text())
    if claim12['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review12 owner changed')
    claim11=json.loads((output/'review-11/production-claim.json').read_text())
    if claim11['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review11 owner changed')
    claim10=json.loads((output/'review-10/production-claim.json').read_text())
    if claim10['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review10 owner changed')
    claim09=json.loads((output/'review-09/production-claim.json').read_text())
    if claim09['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review09 owner changed')
    claim08=json.loads((output/'review-08/production-claim.json').read_text())
    if claim08['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review08 owner changed')
    claim07=json.loads((output/'review-07/production-claim.json').read_text())
    if claim07['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review07 owner changed')
    claim06=json.loads((output/'review-06/production-claim.json').read_text())
    if claim06['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review06 owner changed')
    claim05=json.loads((output/'review-05/production-claim.json').read_text())
    if claim05['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Review05 owner changed')
    claim=json.loads((output/'production-claim.json').read_text())
    if claim['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Owner changed')
    for p,h in json.loads((output/'protected-before.json').read_text()).items():
        if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h:raise RuntimeError('Protected file changed: '+p)

def wall_image(aged):
    rng=random.Random(920 if aged else 921); n=512
    im=Image.new('RGB',(n,n)); p=im.load()
    for y in range(n):
        for x in range(n):
            a=rng.gauss(0,4 if aged else 2.0)+3*math.sin(x/37)*math.sin(y/71)
            if aged: a+=6*math.sin(x/55+y/121)+4*math.sin(x/23-y/69)
            p[x,y]=tuple(max(0,min(255,round(c+a))) for c in ((133,124,108) if aged else (158,150,134)))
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
    assert_owned()
    if roof_style!='flat' or bay_count!=18:raise ValueError('Video study revises only the original flat 18-bay low block')
    if roof_style not in ('flat','duas_aguas','quatro_aguas'):
        raise ValueError('Unknown roof style: '+str(roof_style))
    if bay_count not in (12,18,24) or (bay_count!=18 and roof_style!='flat'):
        raise ValueError('Supported volume counts are 12/18/24; new lengths use flat roofs')
    m=GLB(); m.doc['nodes'][0]['name']='Video_reference_low_block_exterior'; groups={}
    def mat(name,c,rough=.8,tex=None): return m.material(name,c,0,rough,tex)
    plaster=aggregate(m,aged)
    concrete=add_surface(m,'exposed_concrete','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(127,123,113) if aged else (140,135,124),1.7),normal_strength=.60,roughness_floor=.85)
    frame=add_surface(m,'painted_frames','white_plaster_02',albedo=tinted_scan('white_plaster_02',(180,173,159) if aged else (198,190,176),.28),normal_strength=.08,roughness=.90,roughness_floor=.76)
    brown_frame=add_surface(m,'old_timber_frames','white_plaster_02',albedo=tinted_scan('white_plaster_02',(86,65,43) if aged else (106,79,50),.5),normal_strength=.04,roughness=.78,roughness_floor=.65)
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
    local_glass=[]
    for i,(tone,opacity,roughness) in enumerate((('101915',.78,.16),('1c231e',.66,.19))):
        item=mat('primary_window_glazing_'+str(i),rgb(tone),roughness)
        m.doc['materials'][item]['pbrMetallicRoughness']['baseColorFactor'][3]=opacity
        m.doc['materials'][item]['alphaMode']='BLEND'
        m.doc['materials'][item]['extras']={'scope':'neutral thin alpha glazing; simplified core glTF, not physical transmission or reconstructed reflections'}
        local_glass.append(item)
    curtain=mat('interior_backing_fabric',rgb('a9a18f'),.98)
    joint=mat('panel_joint',rgb('7e796b' if aged else '918978'),.96)
    roof=mat('weathered_roof_metal',rgb('66665c' if aged else '757569'),.86)
    membrane=add_surface(m,'roof_membrane','asphalt_03',albedo=tinted_scan('asphalt_03',(65,64,58) if aged else (73,72,65),.5),normal_strength=.22,roughness=.99,roughness_floor=.82) if roof_style=='flat' else None
    pitch_sheet=add_surface(m,'painted_roof_metal','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(76,79,73) if aged else (88,92,85),.50),normal_strength=.08,roughness=.94,roughness_floor=.70) if roof_style!='flat' else None
    door=mat('balcony_back_door',rgb('68695b'),.86)
    entrance_metal=teal(m,aged)
    primary_leaf=mat('primary_entrance_brown_leaf',rgb('6f4029' if aged else '7b4930'),.82 if aged else .77)
    m.doc['materials'][primary_leaf]['extras']={'scope':'analytical brown painted finish from visible colour; not verified wood or metal and no photo texture'}
    plinth=add_surface(m,'painted_red_plinth','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(102,70,62) if aged else (123,84,73),1.15),normal_strength=.35,roughness_floor=.83)
    patch=add_surface(m,'local_mortar_repairs','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(123,119,108) if aged else (145,140,128),1.25),normal_strength=.3,roughness_floor=.86)
    old_frame=mat('old_dark_window_frames',rgb('72644f'),.85)
    cloths=[mat('curtain_'+str(i),rgb(c),.98) for i,c in enumerate(('aba291','c6c1af','7e8170','9a8c78'))]
    timber_panel=add_surface(m,'timber_balcony_cladding','white_plaster_02',albedo=tinted_scan('white_plaster_02',(93,72,51) if aged else (119,91,62),.5),normal_strength=.06,roughness_floor=.72)
    # Restrained warm-gray family: no competing blue/green/yellow balcony blocks.
    panel_tones=((146,142,130),(157,150,135),(130,127,115),(174,168,153),(139,136,123))
    colors=[add_surface(m,'panel_'+str(i),'concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',c,1.15),normal_strength=.22,roughness=.96,roughness_floor=.82) for i,c in enumerate(panel_tones)]
    reference_blue=mat('reference_balcony_blue_panels',rgb('3969a3' if aged else '4879b6'),.83 if aged else .76)
    reference_white=mat('reference_balcony_white_cladding',rgb('c3c4bb' if aged else 'd0d1c9'),.88)
    stain=mat('localized_rain_streaks',(1,1,1),.99,m.texture('rain_streak_mask',rain_streak(aged)))
    m.doc['materials'][stain]['alphaMode']='BLEND'
    chip=mat('exposed_undercoat',rgb('948975'),.97)
    lamp=mat('entrance_lamp_warm_diffuser',rgb('fff0c3'),.65)
    m.doc['materials'][lamp]['emissiveFactor']=[3.0,2.49,1.59]
    notice=mat('intercom_weathered_housing',rgb('675339'),.89)
    paper=mat('blank_notice_paper',rgb('bdb79f'),.98)
    equipment=mat('external_equipment_painted_case',rgb('d9d8cc' if aged else 'eceae0'),.88)
    # Consolidate all solids by material, retaining actual authored faces.
    original=m.mesh
    from balcony_rhythm40 import map_y
    vertical_active=False
    def collect(name,faces,material,parent=0):
        if vertical_active:faces=[[(p[0],map_y(p[1]),p[2]) for p in face] for face in faces]
        groups.setdefault(material,[]).extend(faces)
    m.mesh=collect
    components=[]
    # Only the previously existing primary seam strips change. Append materials
    # after all old slots so every other material index remains stable.
    primary_sealants={
        'front_floor_joint':mat('primary_horizontal_panel_sealant',rgb('433e32' if aged else '686051'),.98),
        'front_vertical_joint':mat('primary_vertical_panel_sealant',rgb('514a3c' if aged else '706757'),.98),
    }
    primary_white_frame=mat('primary_window_white_frames',rgb('ededdf' if aged else 'f1f0e8'),.78)
    m.doc['materials'][primary_white_frame]['extras']={'scope':'opaque neutral white analytical painted frame; central bay only, not verified PVC or physical reflectance measurement'}
    def b(name,x,y,z,sx,sy,sz,ma):
        if name in ('entrance_light_base','entrance_light_diffuser') and abs(x-7.5)<1e-8:
            # Repair the inherited fixture mounting after the roof rise50.
            # Preserve the old material/emission; this is not a light-intensity edit.
            from canopy_fit50 import lift
            if name=='entrance_light_diffuser':y=2.975
            collect_before=m.mesh;transformed=[]
            def mounted_light_mesh(label,faces,material,parent=0):
                mapped=[[(p[0],p[1]+lift(p[2]),p[2]) for p in face] for face in faces]
                transformed.extend(mapped)
                return collect_before(label,mapped,material,parent)
            m.mesh=mounted_light_mesh
            try:box(m,name,x,y,z,sx,sy,sz,ma,bevel=min(.003,min(sx,sy,sz)*.35))
            finally:m.mesh=collect_before
            components.append({'name':name,'material':m.doc['materials'][ma]['name'],'vertices':[list(p) for face in transformed for p in face],
                'nominal_center':[x,y,z],'nominal_size':[sx,sy,sz],
                'scope':'primary existing lamp mounting51 follows rising underside50. Actual vertices transformed, nominal box before slope; original material/emission retained. Not recovered identity/lighting of the video fixture.'})
            return
        if name in ('canopy_panel_front','canopy_panel_return','panel_top_rail') and 8<x<9:
            # Keep the left wing/panel low. Only the right primary panel and
            # return follow the main roof's thin rising underside, with base0.
            from canopy_fit50 import support_vertex
            collect_before=m.mesh;transformed=[]
            def support_mesh(label,faces,material,parent=0):
                mapped=[[support_vertex(p,rail=name=='panel_top_rail') for p in face] for face in faces]
                transformed.extend(mapped)
                return collect_before(label,mapped,material,parent)
            m.mesh=support_mesh
            try:box(m,name,x,y,z,sx,sy,sz,ma,bevel=min(.003,min(sx,sy,sz)*.35))
            finally:m.mesh=collect_before
            components.append({'name':name,'material':m.doc['materials'][ma]['name'],'vertices':[list(p) for face in transformed for p in face],
                'nominal_center':[x,y,z],'nominal_size':[sx,sy,sz],
                'scope':'right primary support50: nominal box before deformation; actual vertices follow rising canopy, ground fixed0; rail translated along slope. Artistic fit, not recovered construction.'})
            return
        if selected_joint11(name,x,y,z):
            ma=primary_sealants[name]
            components.append({'name':name,'center':[x,y,z],'size':[sx,sy,sz],'material':m.doc['materials'][ma]['name']})
            m.mesh(name,joint_band11(name,(x,y,z),(sx,sy,sz),aged),ma)
            return
        components.append({'name':name,'center':[x,map_y(y) if vertical_active else y,z],'size':[sx,sy*.9 if vertical_active else sy,sz],'material':m.doc['materials'][ma]['name']})
        bevel=.003 if name.startswith('rooftop_') else min(.003,min(sx,sy,sz)*.35)
        box(m,name,x,y,z,sx,sy,sz,ma,bevel=bevel)
    W=bay_count*3; D=9; bottom=.55; floor=2.7; H=bottom+5*floor
    balcony_bays={12:(0,5,9,11),18:(0,5,9,13,17),24:(0,5,9,13,17,21,23)}[bay_count]
    entrance_bays={12:(3,10),18:(3,11,16),24:(3,11,16,22)}[bay_count]
    b('foundation',0,.275,0,W,.55,D,plinth)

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
        for bay in range(bay_count):
            rng_joint=random.Random(1300+f*43+bay*7)
            joint_x=-W/2+bay*3+1.5; joint_width=2.99
            if bay in (12,13):joint_x-=.625; joint_width+=(-1.25 if bay==12 else 1.25)
            vertical_active=bay==13
            b('front_floor_joint',joint_x,y+(1.25 if bay in (10,12) else 0)+rng_joint.uniform(-.016,.016),4.506,joint_width,rng_joint.uniform(.022,.043),.012,joint)
            vertical_active=False
        for sign in (-1,1):
            b('gable_floor_joint',sign*(W/2+.004),y,0,.012,.018,D-.03,joint)
    for k in range(1,bay_count):
        for f in range(5):
            rng_joint=random.Random(2100+k*37+f*11)
            b('front_vertical_joint',-W/2+k*3+(-1.25 if k==13 else 0)+rng_joint.uniform(-.012,.012),bottom+(f+.5)*floor,4.506,rng_joint.uniform(.022,.040),floor-.015,.012,joint)
    # Local seam repairs, deliberately not a uniform square grid or paint noise.
    for bay,floor_id,side in ((2,1,-1),(6,2,1),(10,3,-1),(14,1,1),(16,4,-1),(7,0,1)):
        xx=-W/2+bay*3+(0 if side<0 else 3)
        yy=bottom+floor_id*floor+.18
        poly=[(xx-.09,yy-.12,4.519),(xx+.12,yy-.08,4.519),(xx+.10,yy+.38,4.519),(xx-.05,yy+.49,4.519),(xx-.13,yy+.22,4.519)]
        m.mesh('mortar_repair_patch',[poly],patch)
    # Paint base above ground: stop at every entrance, never cap its aperture.
    for bay in range(bay_count):
        xx=-W/2+1.5+bay*3
        # Reference-visible painted band is taller in the primary staggered
        # entrance group. This artistic height does not recover real floor level.
        primary_band=bay in (10,11,12)
        band_top=1.85 if primary_band else 1.03
        band_height=band_top-.55
        band_y=(band_top+.55)/2
        if bay==13:
            xx-=1.25
            b('plinth_front',(10.75+15.0)/2,1.20,4.518,4.25,1.30,.025,plinth)
            b('primary_plinth_cap',(10.75+15.0)/2,1.85,4.539,4.25,.035,.020,primary_sealants['front_floor_joint'])
            continue
        if bay in (9,13):
            # Opening-aware continuation avoids a paint step at the neighboring
            # bay edge while retaining its existing clear aperture and sill.
            for side in (-1,1):
                px=xx+side*(3+1.16)/4
                b('plinth_neighbor_pier',px,1.20,4.518,(3-1.16)/2,1.30,.025,plinth)
                b('primary_plinth_cap',px,1.85,4.539,(3-1.16)/2,.035,.020,primary_sealants['front_floor_joint'])
            b('plinth_neighbor_sill',xx,.85,4.518,1.16,.60,.025,plinth)
            continue
        if bay in entrance_bays:
            for side in (-1,1):
                b('plinth_side_of_door',xx+side*1.15,band_y,4.518,.70,band_height,.025,plinth)
                if primary_band:b('primary_plinth_cap',xx+side*1.15,band_top,4.539,.70,.035,.020,primary_sealants['front_floor_joint'])
        else:
            paint_x=xx-.625 if bay==12 else xx; paint_width=1.75 if bay==12 else 3
            b('plinth_front',paint_x,band_y,4.518,paint_width,band_height,.025,plinth)
            if primary_band:b('primary_plinth_cap',paint_x,band_top,4.539,paint_width,.035,.020,primary_sealants['front_floor_joint'])
    for side in (-1,1):b('plinth_gable',side*(W/2+.012),.79,0,.025,.48,D,plinth)
    schedules={0:('open','white','timber','white'),5:('white','open','open','timber'),9:('timber','white','white','open'),13:('low_open','timber','blue_white','white'),17:('open','white','timber','timber')}
    # One exterior equipment case beside the primary entrance, visible in frame03.
    # Static cosmetic envelope only; no functional internals or claimed dimensions.
    ax,ay=4.5,3.62+1.33
    b('external_equipment_case',ax,ay,4.73,.80,.62,.46,equipment)
    b('external_equipment_front_recess',ax,ay,4.968,.68,.50,.018,dark)
    for j in range(37):b('external_equipment_grille',ax-.306+j*.017,ay,4.983,.004,.47,.025,equipment)
    for side in (-1,1):
        b('equipment_wall_bracket',ax+side*.28,3.2625+1.33,4.69,.055,.055,.46,steel)
        b('equipment_bracket_wall_plate',ax+side*.28,3.40+1.33,4.516,.10,.35,.032,steel)
        b('equipment_mounting_foot',ax+side*.28,3.30+1.33,4.75,.09,.02,.22,steel)
    # Front partition41 and topanchored bay13rhythm40 are explicit exceptions;
    # other apertures retain their original spacing and dimensions.
    for bay in range(bay_count):
        x=-W/2+1.5+bay*3
        if bay==13:x-=1.25
        vertical_active=False
        if bay==13:
            b('rhythm40_lower_wall_infill',(10.75+15.0)/2,(.55+map_y(.55))/2,4.32,4.25,map_y(.55)-.55,.36,plaster)
        vertical_active=bay==13
        stagger=bay in (10,12)
        if stagger:
            infill_x=x-.625 if bay==12 else x; infill_width=1.75 if bay==12 else 3
            b('stagger_bottom_infill',infill_x,bottom+1.25/2,4.32,infill_width,1.25,.36,plaster)
            top_start=bottom+1.25+4*floor
            b('stagger_top_infill',infill_x,(top_start+H)/2,4.32,infill_width,H-top_start,.36,plaster)
        for f in range(4 if stagger else 5):
            balcony=bay in balcony_bays and f>0
            y=bottom+f*floor+(1.25 if stagger else 0)
            entrance=(bay in entrance_bays and f==0)
            ww=2.34 if balcony else (1.16 if not entrance else 1.55)
            low=.18 if entrance else (.35 if balcony else .60)
            high=2.45 if entrance else (2.46 if balcony else 2.35)
            # Study60 lowers only the primary head, leaving the sill/base fixed.
            # Downstream leaf/frame/reveals/backing and lintel wall use this same
            # datum; illustrative proportion, not a surveyed clearance.
            if entrance and bay==11:high=2.24
            # Reference ratio study09: shorter openings, same center and width.
            # Topmost inferred window follows the visible lower-column rhythm.
            if bay==11 and f>0:low,high=.79,2.16
            left=-W/2+bay*3; right=left+3
            if bay==12:right-=1.25
            if bay==13:left-=1.25
            if stagger:
                x,ww,height=(4.70,1.45,1.25) if bay==10 else (9.75,.96,1.18)
                low=1.475-height/2; high=1.475+height/2
            for xx,sx in (((left+x-ww/2)/2,x-ww/2-left),((x+ww/2+right)/2,right-x-ww/2)):
                b('wall_pier',xx,y+floor/2,4.32,sx,floor,.36,plaster)
            b('sill_wall',x,y+low/2,4.32,ww,low,.36,plaster)
            b('lintel_wall',x,y+(high+floor)/2,4.32,ww,floor-high,.36,plaster)
            # Nearly flush, broad seam repairs are in the wall atlas. The earlier
            # projecting four-strip window rings read as new ornamental frames.
            # inset behind plane and surrounding frame, visibly recessed
            b('recess',x,y+(high+low)/2,3.80 if entrance else 4.09,ww,high-low,.025,dark)
            if entrance:
                # A shallow, dark vestibule is an exterior backing, not an interior.
                # One static leaf is swung outward from its left hinge; no animation.
                b('vestibule_backing',x,y+(high+low)/2,3.82,ww-.12,high-low-.05,.025,dark)
                for side in (-1,1): b('vestibule_side_reveal',x+side*(ww/2-.025),y+(high+low)/2,4.13,.05,high-low,.64,plaster)
                b('vestibule_soffit',x,y+high-.025,4.13,ww,.05,.64,plaster)
                for side in (-1,1): b('door_jamb',x+side*(ww/2-.06),y+(low+high)/2,4.24,.08,high-low,.10,steel)
                b('door_lintel',x,y+high-.03,4.24,ww,.08,.10,steel)
                hinge=x-ww/2+.12; leaf_width=ww-.24
                # Allow the thick leaf to clear the jamb at the more open pose.
                # A small in-plane hinge correction, not a measured dimension.
                if bay==11:hinge+=.025
                leaf_vertical_offset=-.03 if bay==11 else 0
                angle_degrees=PRIMARY_LEAF_ANGLE if bay==11 else 48
                angle=math.radians(angle_degrees)
                # Build in local coordinates, rotate the authored faces about the hinge.
                def swing(name,cx,cy,cz,sx,sy,sz,material):
                    def rotated(n,faces,ma,parent=0):
                        transformed=[[(hinge+p[0]*math.cos(angle)-p[2]*math.sin(angle),p[1]+leaf_vertical_offset,4.22+p[0]*math.sin(angle)+p[2]*math.cos(angle)) for p in face] for face in faces]
                        collect(n,transformed,ma,parent)
                    m.mesh=rotated
                    try: box(m,name,cx,cy,cz,sx,sy,sz,material,bevel=.002)
                    finally: m.mesh=collect
                    components.append({'name':name,'hinge':[hinge,4.22],'vertical_offset':leaf_vertical_offset,'angle_degrees':angle_degrees,'local_center':[cx,cy,cz],'size':[sx,sy,sz],'material':m.doc['materials'][material]['name']})
                swing('entrance_open_leaf',leaf_width/2,y+(high+low)/2,0,leaf_width,high-low-.10,.05,primary_leaf if bay==11 else entrance_metal)
                swing('entrance_pull',leaf_width-.12,y+1.10,.055,.035,.28,.07,steel)
                swing('door_kick_plate',leaf_width/2,y+.35,.032,leaf_width-.12,.20,.014,steel)
                # Masses reach ground; the upper platform touches the door threshold.
                b('step_lower',x,.09,5.66,ww+.65,.18,.34,concrete)
                b('step_middle',x,.18,5.32,ww+.65,.36,.34,concrete)
                b('step_upper',x,.275,4.98,ww+.65,.55,.34,concrete)
                b('threshold_platform',x,.365,4.485,ww+.65,.73,.65,concrete)
                # Thin-sheet side panels with real depth returns, not solid posts.
                # The hidden mounting arrangement is an exterior art approximation.
                for side in (-1,1):
                    left_reference=bay==11 and side==-1
                    panel_x=6.23 if left_reference else x+side*1.08
                    panel_width=.62 if left_reference else .48
                    return_x=5.95 if left_reference else x+side*1.29
                    b('canopy_panel_front',panel_x,1.51,5.37,panel_width,3.02,.06,entrance_metal)
                    b('canopy_panel_return',return_x,1.51,4.92,.06,3.02,.84,entrance_metal)
                    b('panel_top_rail',panel_x,2.995,5.37,panel_width,.05,.08,steel)
                if bay==11:
                    attach_primary_canopy(m,b,components,concrete,roof)
                else:
                    b('canopy_straight',x,3.075,5.00,3.18,.11,1.90,concrete)
                    b('canopy_fascia',x,3.075,5.97,3.24,.11,.04,roof)
                    for side in (-1,1):b('canopy_side_flashing',x+side*1.61,3.075,5.00,.04,.11,1.90,roof)
                jamb_head_drop=.21 if bay==11 else 0
                for side in (-1,1):b('entrance_teal_jamb',x+side*(ww/2+.045),y+1.31-jamb_head_drop/2,4.31,.14,2.55-jamb_head_drop,.12,entrance_metal)
                if bay==11:
                    attach_primary_notice(b,x-.26,notice,paper,steel,dark,frame)
                else:
                    b('notice_equipment_housing',x-1.53,1.56,4.62,.40,.90,.25,notice)
                    b('notice_blank_sheet',x-1.53,1.65,4.752,.29,.38,.014,paper)
                    b('intercom_backplate',x-1.53,1.15,4.762,.25,.29,.025,steel)
                    b('intercom_face',x-1.53,1.15,4.781,.20,.24,.014,dark)
                    for j in range(4):b('intercom_button',x-1.48,1.08+j*.045,4.795,.028,.023,.014,frame)
                    for j in range(3):b('intercom_speaker_slot',x-1.58,1.21-j*.025,4.795,.06,.008,.014,frame)
                b('blank_entrance_plaque',x+.98,2.34,4.512,.31,.18,.035,frame)
                b('entrance_light_base',x,3.005,4.84,.72,.035,.17,steel)
                b('entrance_light_diffuser',x,2.974,4.84,.65,.025,.16,lamp)
                if aged and bay!=11:
                    for side in (-1,1):
                        for j in range(8):
                            rng_loss=random.Random(908+int(x*2)+side*33+j)
                            px=x+side*1.08+rng_loss.uniform(-.17,.17)
                            py=rng_loss.uniform(.12,.65) if j<5 else rng_loss.uniform(1.3,2.65)
                            b('panel_exposed_paint_loss',px,py,5.405,rng_loss.uniform(.025,.065),rng_loss.uniform(.04,.18),.008,chip)
                if aged and bay!=11:
                    for sx,yy,sy in ((-.42,1.10,.18),(.46,1.82,.28),(-.51,.87,.16),(.55,2.20,.14)):
                        swing('door_edge_paint_loss',sx+leaf_width/2,yy,.034,.08,sy,.012,chip)
                continue
            rng=random.Random(705+bay*157+f*31)
            pane=glass_shades[rng.randrange(len(glass_shades))]
            window_frame=old_frame if (bay,f) in ((2,1),(2,2),(7,3),(12,1),(14,4),(15,0)) else frame
            glass_depth=4.15+((bay*3+f)%3-1)*.014 if bay in (10,11,12) and not balcony else 4.15
            primary=(bay==11 and f in (1,2,3,4))
            local_window=bay in (10,11,12) and not balcony
            reference_left=(bay==10 and f in (0,1,2))
            reference_right=(bay==12 and f in (0,1,2))
            if primary or reference_left or reference_right:window_frame=primary_white_frame
            if primary:
                # Two independently glazed leaves; restrained existing core glTF
                # materials, not image-based or invented outdoor reflections.
                # Reference-led asymmetry; preserve aperture and outer glass limits.
                for side,left,right in ((-1,-.52,-.15),(1,-.13,.52)):
                    b('glass',x+(left+right)/2,y+(high+low)/2,glass_depth,right-left,high-low-.10,.018,local_glass[(f+(side>0))%2])
            else:b('glass',x,y+(high+low)/2,glass_depth,ww-.10,high-low-.10,.018,pane)
            z=4.20; thick=.045 if primary else .065
            if local_window:
                for yy in (y+low+thick/2,y+high-thick/2):b('horizontal_frame',x,yy,z,ww,thick,.09,window_frame)
                for xx in (x-ww/2+thick/2,x+ww/2-thick/2):b('vertical_frame',xx,y+(high+low)/2,z,thick,high-low-2*thick,.09,window_frame)
            else:
                for xx in (x-ww/2+.04,x+ww/2-.04): b('vertical_frame',xx,y+(high+low)/2,z,thick,high-low,.09,window_frame)
                for yy in (y+low+.04,y+high-.04): b('horizontal_frame',x,yy,z,ww,thick,.09,window_frame)
            if balcony:
                # Individual projecting slabs, with open or resident-enclosed fronts.
                front=5.68+({(5,2):.12,(9,3):-.10,(13,1):.10}.get((bay,f),0)); back=4.48
                if bay==13:
                    from balcony_depth38 import front_depth
                    front=front_depth(back,front)
                depth=front-back
                b('balcony_slab',x,y+.26,(front+back)/2,ww+.18,.16,depth,concrete)
                if f==4:
                    b('top_balcony_cap',x,y+2.96,(front+back)/2,ww+.20,.16,depth+.10,concrete)
                    b('top_balcony_flashing',x,y+3.05,(front+back)/2,ww+.26,.035,depth+.15,roof)
                enclosure=schedules[bay][f-1]
                enclosed=enclosure not in ('open','low_open')
                reference_enclosure=enclosure=='blue_white'
                upper_reference_side=bay==13 and f==4
                local_frame=brown_frame if enclosure=='timber' else frame if enclosure in ('white','blue_white','low_open') else steel
                # Door and adjacent window at the rear of the real balcony volume.
                # This shallow closed backing is not a playable room interior.
                b('balcony_back_window_sill',x-.42,y+.68,4.245,1.23,.44,.12,plaster)
                b('balcony_back_window',x-.42,y+1.60,4.27,1.12,1.40,.024,pane)
                b('balcony_back_door',x+.72,y+1.34,4.255,.67,2.05,.06,door)
                b('balcony_back_door_glass',x+.72,y+1.70,4.295,.48,1.10,.024,pane)
                for xx in (x-.99,x+.15,x+.36,x+1.08): b('balcony_back_jamb',xx,y+1.42,4.31,.055,2.25,.065,local_frame)
                b('balcony_back_header',x,y+2.53,4.31,ww,.065,.08,local_frame)
                b('balcony_door_handle',x+.92,y+1.24,4.34,.04,.16,.045,steel)
                panel_h=1.26 if reference_enclosure else .66 if enclosed else .73
                panel_y=y+.34+panel_h/2
                if enclosed:
                    panel_mat=reference_blue if reference_enclosure else timber_panel if enclosure=='timber' else colors[bay%len(colors)]
                    b('balcony_front_panel',x,panel_y,front,ww,panel_h,.08,panel_mat)
                    for side in (-1,1):
                        if not (upper_reference_side and side==-1):
                            b('balcony_side_panel',x+side*(ww/2-.04),panel_y,(front+back)/2,.08,panel_h,depth,panel_mat)
                    b('balcony_top_rail',x,y+.34+panel_h,front,ww+.08,.045,.08,local_frame)
                    if enclosure=='timber':
                        for j in range(18):b('timber_panel_batten',x-ww*.475+j*ww*.95/17,panel_y,front+.049,.021,panel_h-.03,.022,brown_frame)
                if enclosure=='low_open':
                    from balcony_rhythm40 import low_guard as attach_low_balcony
                    attach_low_balcony(b,x,y,front,back,ww,colors[3],steel)
                elif enclosed:
                    z=front-.015; base=y+.34+panel_h; top=y+2.63
                    b('balcony_front_glazing',x,(base+top)/2,z,ww-.09,top-base,.018,pane)
                    for side in (-1,1):
                        if upper_reference_side and side==-1:
                            # Only the visible uppermost side is opaque/ribbed.
                            # Count and relief are artistic, not surveyed sheetwork.
                            side_base=y+.34
                            b('upper_reference_opaque_side44',x-ww/2+.04,(side_base+top)/2,(front+back)/2,.08,top-side_base,depth,reference_white)
                            for j in range(12):
                                b('upper_reference_vertical_rib44',x-ww/2-.007,(side_base+top)/2,back+.04+j*(depth-.08)/11,.014,top-side_base-.08,.018,reference_white)
                        elif reference_enclosure:
                            # The visible white side is opaque sheet cladding in
                            # frame03, not an open railing or a glass side pane.
                            # Its hidden opposite side is an explicit approximation.
                            b('reference_white_side',x+side*(ww/2-.04),(base+top)/2,(front+back)/2,.065,top-base,depth,reference_white)
                        else:b('balcony_side_glazing',x+side*(ww/2-.04),(base+top)/2,(front+back)/2,.018,top-base,depth-.08,pane)
                        b('balcony_corner_post',x+side*ww/2,(base+top)/2,front,.065,top-base,.08,local_frame)
                        # Visible white side reads as continuous cladding in the
                        # reference. Omit only its intermediate cosmetic trim;
                        # the hidden opposite side retains its prior approximation.
                        if not ((reference_enclosure or upper_reference_side) and side==-1):
                            b('balcony_side_midpost',x+side*(ww/2-.03),(base+top)/2,(front+back)/2,.06,top-base,.055,local_frame)
                        b('balcony_side_header',x+side*(ww/2-.03),top,(front+back)/2,.065,.07,depth,local_frame)
                        b('balcony_upper_side_filler',x+side*(ww/2-.03),y+2.755,(front+back)/2,.07,.25,depth,reference_white if reference_enclosure else local_frame)
                    count=4 if enclosure=='timber' else 3+(bay==9)
                    for j in range(1,count):
                        offset=({(5,1):.09,(9,2):-.08,(13,4):.07}.get((bay,f),0) if j==1 else 0)
                        b('balcony_mullion',x-ww/2+j*ww/count+offset,(base+top)/2,front+.025,.045,top-base,.06,local_frame)
                        b('balcony_sash_inset',x-ww/2+j*ww/count+offset+.034,(base+top)/2,front+.045,.018,top-base-.08,.035,local_frame)
                    b('balcony_header',x,top,front,ww,.065,.09,local_frame)
                    b('balcony_upper_filler',x,y+2.755,front,ww,.25,.07,local_frame)
                    if (bay+f)%3==0: b('balcony_crossbar',x,base+(top-base)*.68,front+.025,ww,.045,.06,local_frame)
                else:
                    for j in range(11): b('open_balcony_baluster',x-ww*.45+j*ww*.09,y+.89,front,.022,1.02,.025,steel)
                    b('open_balcony_handrail',x,y+1.40,front,ww+.08,.045,.055,steel)
                    b('open_balcony_lower_rail',x,y+.39,front,ww,.025,.035,steel)
                    for side in (-1,1):
                        b('open_balcony_side_handrail',x+side*ww/2,y+1.40,(front+back)/2,.045,.045,depth,steel)
                        for zz in (back+.10,back+.40,back+.70,front-.10): b('open_balcony_side_baluster',x+side*ww/2,y+.89,zz,.022,1.02,.025,steel)
                if aged and enclosed and not reference_enclosure:
                    # Chips belong to vulnerable slab/panel edges, not all-over noise.
                    for j in range(4):
                        xx=x-ww*.42+j*ww*.26
                        m.mesh('balcony_paint_chip',[[(xx,y+.36,front+.045),(xx+.13,y+.36,front+.045),(xx+.09,y+.47,front+.045),(xx+.025,y+.44,front+.045)]],chip)
            else:
                split=(-.14 if primary else -.18 if bay in (3,7,11,14) else .07 if bay in (2,6,12) else 0)
                if reference_right:split=-.08
                mullion_thickness=.045 if primary else .055
                b('window_mullion',x+split,y+(low+high)/2,z if local_window else 4.24,mullion_thickness,high-low-2*thick if local_window else high-low,.09 if local_window else .08,window_frame)
                draw_transom=rng.random()<.64
                if reference_left or reference_right:draw_transom=True
                if not primary and draw_transom:
                    if local_window:
                        if reference_left and f==1:
                            start=x+split+mullion_thickness/2;end=x+ww/2-thick
                        else:start=x-ww/2+thick;end=x+split-mullion_thickness/2
                        transom_y=y+(low+high)/2+.05 if reference_left or (reference_right and f==0) else y+high-.37
                        b('window_transom',(start+end)/2,transom_y,z,end-start,.045,.09,window_frame)
                    else:b('window_transom',x-ww/4,y+high-.37,4.245,ww/2,.045,.08,window_frame)
                b('window_sill',x,y+low,4.32,ww+.14,.07,.30,window_frame)
                if rng.random()<.68:
                    for side in (-1,1):b('curtain_backing',x+side*ww*.29,y+(low+high)/2,4.11,ww*rng.uniform(.22,.36),high-low-.12,.014,cloths[rng.randrange(len(cloths))])
                if f>0:
                    for sign in (-1,1):
                        xx=x+sign*ww*.44
                        m.mesh('sill_runoff',[[(xx-.09,y+low-.68,4.507),(xx+.09,y+low-.68,4.507),(xx+.09,y+low-.02,4.507),(xx-.09,y+low-.02,4.507)]],stain)
    vertical_active=False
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
    # Reassign only existing internal returns, without adding a front ring or
    # changing triangulation. Hidden pier-face extensions stay inherited.
    mineral_returns=mat('primary_window_mineral_returns',rgb('b5b1a4' if aged else 'c2beb0'),.96)
    m.doc['materials'][mineral_returns]['extras']={'scope':'analytical smooth matte mineral finish on existing central internal jamb/soffit faces; hidden extensions approximate; not a measured material'}
    selected_returns=[face for face in groups[plaster] if is_primary_return(face)]
    if not selected_returns:raise RuntimeError('No central return surfaces selected')
    groups[plaster]=[face for face in groups[plaster] if not is_primary_return(face)]
    groups[mineral_returns]=selected_returns
    # Append only a local finish; all old slots and image payloads remain intact.
    import copy
    from materials import cached_texture
    rose=copy.deepcopy(m.doc['materials'][plinth]);rose['name']=PLINTH22_NAME
    rose['pbrMetallicRoughness']['baseColorTexture']={'index':cached_texture(m,'primary_plinth_rose_albedo',plinth_paint24(aged)),'texCoord':1}
    rose['normalTexture']['scale']=.08
    rose['extras']={'scope':'primary front existing paint-shell faces only; original dusty rose albedo fading, inherited normal/roughness; repeating UV0, not physical color measurement or relief'}
    rose_index=len(m.doc['materials']);m.doc['materials'].append(rose)
    picked=[face for face in groups[plinth] if selected_plinth22(face)]
    if not picked:raise RuntimeError('No local primary plinth faces selected')
    groups[plinth]=[face for face in groups[plinth] if not selected_plinth22(face)]
    groups[rose_index]=picked
    from balcony_spacing41 import attach as attach_balcony_paint,uv as balcony_paint_uv
    balcony_paint_index=attach_balcony_paint(m,groups,components,aged)
    # Split only the existing uppermost slab into a charcoal finish. Keep its
    # actual faces and concrete UV scale; this is not recovered physical color.
    dark_slab45=mat('uppermost_balcony_dark_slab45',rgb('242720' if aged else '2b2e27'),.94)
    m.doc['materials'][dark_slab45]['extras']={'scope':'uppermost bay13 slab only; analytical charcoal approximation to visible dark edge/underside. Unseen top shares finish artistically; no measured material or baked video shadow.'}
    def upper_slab45(face):
        return all(10.98999<=p[0]<=13.51001 and 11.78199<=p[1]<=11.92601 and 4.47999<=p[2]<=5.20001 for p in face)
    selected_slab45=[face for face in groups[concrete] if upper_slab45(face)]
    if not selected_slab45:raise RuntimeError('No uppermost slab faces selected')
    groups[concrete]=[face for face in groups[concrete] if not upper_slab45(face)]
    groups[dark_slab45]=selected_slab45
    for component in components:
        if component['name']=='balcony_slab' and abs(component['center'][0]-12.25)<1e-6 and abs(component['center'][1]-11.854)<1e-6:
            component['material']='uppermost_balcony_dark_slab45'
    # Local daylight appearance hypothesis, not recovery of the video's fixture.
    # Keep the shared old emissive material intact for the other two entrances.
    unlit51=mat('primary_fixture_muted_unlit51',rgb('716e62'),.85)
    m.doc['materials'][unlit51]['extras']={'scope':'primary existing diffuser only; muted matte unlit analytical finish. Fixture identity and real illumination not recovered. Other entrance emission/materials untouched50.'}
    def primary_diffuser51(face):
        return all(7.17499<=p[0]<=7.82501 and 3.04999<=p[1]<=3.11001 and 4.75999<=p[2]<=4.92001 for p in face)
    selected51=[face for face in groups[lamp] if primary_diffuser51(face)]
    if len(selected51)!=16:raise RuntimeError('Expected16 existing beveled diffuser faces51')
    groups[lamp]=[face for face in groups[lamp] if not primary_diffuser51(face)]
    groups[unlit51]=selected51
    for component in components:
        if component['name']=='entrance_light_diffuser' and 'nominal_center' in component:
            component['material']='primary_fixture_muted_unlit51'
            component['scope']='primary existing fixture51 mounted to rising underside50; nominal box before slope, actual transformed vertices. Local muted unlit analytical finish; not identification or lighting recovery from video.'
    # Detail only the existing flat front of the primary lower notice; all old
    # material definitions and image payloads stay available unchanged.
    from notice_detail58 import attach as attach_notice58,uv as notice_uv58
    notice58=attach_notice58(m,groups,components,paper)
    from headwall_finish61 import attach as attach_headwall61
    headwall61=attach_headwall61(m,groups,plaster,aged,rgb)
    from right_pier_finish62 import attach as attach_right_pier62
    attach_right_pier62(groups,plaster,headwall61)
    # Current usage metadata: preserve the historical creation scope, but do not
    # describe the reused slot as exclusive to its original two headwall faces.
    paint_extras=m.doc['materials'][headwall61]['extras']
    paint_extras['origin_scope61']=paint_extras['scope']
    paint_extras['scope']='Analytical blue-green paint on 2 primary headwall front triangles and 2 right primary pier front triangles. Assignment extension62, geometry unchanged by paint; bevels/returns/back excluded, lower pier behind plinth also assigned. Original creation scope preserved as origin_scope61. No material/lighting recovery.'
    m.mesh=original
    for material,faces in groups.items():
        # Independent triangles let each tangent follow its own exported UV derivative.
        faces=[[face[0],face[i],face[i+1]] for face in faces for i in range(1,len(face)-1)]
        node=original(m.doc['materials'][material]['name'],faces,material)
        primitive=m.doc['meshes'][m.doc['nodes'][node]['mesh']]['primitives'][0]
        uvs=[]; tangents=[]
        tile=2.0 if material in (plaster,mineral_returns,headwall61) else (3.0 if material in (concrete,dark_slab45) or m.doc['materials'][material]['name'] in ('roof_membrane','roof_service_render') else 1.0)
        for face in faces:
            normal=unit(cross(sub(face[1],face[0]),sub(face[2],face[0])))
            if abs(normal[2])>.45:
                uv=[(p[0]/tile,p[1]/tile) for p in face]; tangent=(1,0,0); bitangent=(0,1,0)
            elif abs(normal[1])>.45:
                uv=[(p[0]/tile,p[2]/tile) for p in face]; tangent=(1,0,0); bitangent=(0,0,1)
            else:
                uv=[(p[2]/tile,p[1]/tile) for p in face]; tangent=(0,0,1); bitangent=(0,1,0)
            # Compute using the FLOAT precision actually written to the GLB.
            import struct
            f32=lambda n: struct.unpack('<f',struct.pack('<f',n))[0]
            p=[tuple(map(f32,v)) for v in face]
            q=[tuple(map(f32,v)) for v in uv]
            e1,e2=sub(p[1],p[0]),sub(p[2],p[0])
            d1,d2=sub(q[1],q[0]),sub(q[2],q[0])
            det=d1[0]*d2[1]-d1[1]*d2[0]
            if abs(det)<1e-16: raise ValueError('Degenerate exported UV triangle')
            tangent=tuple((e1[i]*d2[1]-e2[i]*d1[1])/det for i in range(3))
            bitangent=tuple((e2[i]*d1[0]-e1[i]*d2[0])/det for i in range(3))
            dot=sum(a*b for a,b in zip(normal,tangent))
            tangent=unit(tuple(tangent[i]-normal[i]*dot for i in range(3)))
            sign=1 if sum(a*b for a,b in zip(cross(normal,tangent),bitangent))>=0 else -1
            uvs.extend(uv);tangents.extend([(*tangent,sign)]*len(face))
        primitive['attributes']['TEXCOORD_0']=m.accessor(uvs,'VEC2',2)
        primitive['attributes']['TANGENT']=m.accessor(tangents,'VEC4',4)
        if material==notice58:
            primitive['attributes']['TEXCOORD_1']=m.accessor([notice_uv58(p) for face in faces for p in face],'VEC2',2)
        if material in (plaster,mineral_returns,headwall61,entrance_metal,rose_index,balcony_paint_index):
            project=uv_wall if material in (plaster,mineral_returns,headwall61) else uv_door
            macro_uv=[]
            for face in faces:
                normal=unit(cross(sub(face[1],face[0]),sub(face[2],face[0])))
                mapped=face
                if material==entrance_metal and all(5.91999<=p[0]<=6.54001 and -.00001<=p[1]<=3.02001 and 4.49999<=p[2]<=5.40001 for p in face):
                    # Retain the left panel's old atlas region, avoiding spill
                    # into the adjacent entrance strip after shifting outward.
                    front=all(p[2]>=5.33999 for p in face)
                    return_cap=all(abs(p[2]-5.34)<1e-5 for p in face) and max(p[0] for p in face)-min(p[0] for p in face)<.06001
                    mapped=[(6.42+(p[0]-6.23)*.48/.62 if front and not return_cap else p[0]+.26,p[1],p[2]) for p in face]
                elif material==entrance_metal and all(8.33999<=p[0]<=8.82001 and -.00001<=p[1]<=3.21001 and 4.49999<=p[2]<=5.40001 for p in face):
                    from canopy_fit50 import support_old_vertex
                    mapped=[support_old_vertex(p) for p in face]
                macro_uv.extend(balcony_paint_uv(p,normal) if material==balcony_paint_index else plinth_uv24(p) if material==rose_index else project(p,normal) for p in mapped)
            primitive['attributes']['TEXCOORD_1']=m.accessor(macro_uv,'VEC2',2)
    m.doc['asset']['copyright']='Original scripted geometry; reused project Poly Haven CC0 PBR maps with painted-albedo derivative; building reference photograph not embedded'
    OUT.mkdir(parents=True,exist_ok=True)
    condition='envelhecido' if aged else 'conservado'
    family='video_'
    if bay_count!=18:
        m.doc['nodes'][0].setdefault('extras',{})['volume_variation']={'facade_bays':bay_count,'module_width':3,'floors':5,'body_width':W,'body_depth':D,'balcony_bays':list(balcony_bays),'entrance_bays':list(entrance_bays),'design_scope':'original length variation; not an exact measured building'}
    path=OUT/('bloco_baixo_'+family+condition+'.glb')
    m.doc['nodes'][0]['extras']={'floors':5,'module_width':3,'facade_bays':18,'body_width':W,'body_depth':D,'scope':'video-informed exterior adaptation; no interiors or measured reconstruction','balcony_schedules':schedules,'components':components,'reference_frames':[3,45]}
    m.doc['nodes'][0]['extras']['primary_entrance_pose_degrees']=PRIMARY_LEAF_ANGLE
    m.doc['nodes'][0]['extras']['primary_entrance_hinge_x_offset']=.025
    m.doc['nodes'][0]['extras']['primary_entrance_vertical_offset']=-.03
    m.doc['nodes'][0]['extras']['right_front_spacing39']={'bay13_center_x':12.7,'shared_front_boundary_x':11.2,'old_bay13_center_x':13.5,'old_boundary_x':12.0,'scope':'front only, horizontal artistic spacing; widths/heights/backZ/depth38 fixed, not measured facade modules'}
    m.doc['nodes'][0]['extras']['right_front_rhythm40']={'anchor_y':14.05,'vertical_scale':.9,'scope':'bay13frontcolumn topanchored; floorpitch2.43instead2.7, lowpanelpremapheight.84. Artisticproportions, no measuredfloor/interiorclearance.'}
    m.doc['nodes'][0]['extras']['right_front_spacing41']={'bay13_center_x':12.25,'shared_front_boundary_x':10.75,'scope':'overrides39horizontalspacing only; rhythm40/depth38 unchanged. Artisticfrontpartition not surveyedmodules.'}
    m.doc['nodes'][0]['extras']['blue_panel_boundary42']={'premap_height':1.26,'final_height':1.134,'final_base_y':9.496,'final_top_y':10.63,'scope':'bluewhiteenclosure only, base/slab/back/headerfixed41. Artisticcolorpanelproportion not measuredmaterialorbuilding.'}
    assert_owned()
    m.save(path); print(path, 'triangles',m.triangles)
    assert_owned()
    return path

if __name__=='__main__':
    build(False);build(True)
