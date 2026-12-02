"""Original local script-authored neighborhood shop, exterior only.
Run from project root: python ferramentas/neighborhood_shop/build.py
No photograph reconstruction. Dimensions are artistic choices in metres.
"""
from pathlib import Path
import sys, json, hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
from build_ak47_classic import GLB, box, unit, cross, sub
from soviet_housing.materials import add_surface, tinted_scan, rgb, source_records

OUT=ROOT/'assets/environment_3d/neighborhood_shop'
OUT.mkdir(parents=True,exist_ok=True)
m=GLB(); m.doc['nodes'][0]['name']='Neighborhood_shop_exterior'
m.doc['asset']['copyright']='Original geometry; contains CC0 Poly Haven texture derivatives, see provenance'
plaster=add_surface(m,'warm_mineral_render','white_plaster_02',albedo=tinted_scan('white_plaster_02',(175,162,139),.8),normal_strength=.35,roughness_floor=.8)
concrete=add_surface(m,'foundation_concrete','concrete_floor_worn_001',albedo=tinted_scan('concrete_floor_worn_001',(123,120,111),1),normal_strength=.45,roughness_floor=.8)
roof=add_surface(m,'roof_membrane','asphalt_03',albedo=tinted_scan('asphalt_03',(70,69,65),.6),normal_strength=.3,roughness_floor=.85)
def mat(n,c,rough=.8,metal=0): return m.material(n,rgb(c),metal,rough)
steel=mat('painted_steel','575d57',.7,.35); frame=mat('dark_storefront_frames','393f3b',.62,.25)
glass=mat('opaque_reflective_glazing','475553',.23,.12); dark=mat('recess_shadow','1f2523',.9)
trim=mat('light_coping','b0aa99',.85); slat=mat('shutter_galvanized','85887e',.7,.4)
awning=mat('awning_fabric','716b59',.95)
groups={}; original=m.mesh
m.mesh=lambda name,faces,material,parent=0: groups.setdefault(material,[]).extend(faces)
def b(name,x,y,z,sx,sy,sz,ma):
    box(m,name,x,y,z,sx,sy,sz,ma,bevel=.002)
# Body footprint 8 x 6; shopfront +Z. Built as piers and lintels, not glass laid on a wall.
b('foundation',0,.14,0,8,.28,6,concrete)
b('rear_wall',0,1.78,-2.84,8,3.0,.32,plaster)
b('left_wall',-3.84,1.78,0,.32,3,5.36,plaster)
b('right_wall',3.84,1.78,0,.32,3,5.36,plaster)
for x,w in [(-3.77,.46),(-1.35,.32),(.18,.34),(3.77,.46)]: b('front_pier',x,1.50,2.84,w,2.44,.32,plaster)
b('front_lintel',0,3.02,2.84,8,.60,.32,plaster)
# Display, entrance and shutter recessed in the openings.
b('window_recess',-2.55,1.59,2.62,2.20,2.42,.04,dark)
b('window_glass',-2.55,1.59,2.68,2.04,2.25,.04,glass)
for x in (-3.58,-2.55,-1.52): b('window_mullion',x,1.59,2.73,.055,2.36,.09,frame)
for y in (.41,2.77): b('window_rail',-2.55,y,2.73,2.11,.07,.09,frame)
b('door_shadow',-.59,1.49,2.62,1.18,2.44,.04,dark)
b('door_glass',-.59,1.51,2.68,1.04,2.24,.04,glass)
for x in (-1.12,-.06): b('door_jamb',x,1.51,2.73,.075,2.35,.1,frame)
for y in (.35,2.69,1.05): b('door_rail',-.59,y,2.73,1.1,.08,.10,frame)
b('door_handle',-.23,1.27,2.81,.04,.28,.06,trim)
b('threshold',-.59,.30,2.93,1.24,.08,.6,concrete)
b('shutter_back',1.98,1.56,2.62,3.25,2.43,.06,frame)
for i in range(22): b('shutter_slat',1.98,.43+i*.106,2.69,3.15,.085,.075,slat)
for x in (.36,3.60): b('shutter_track',x,1.56,2.75,.075,2.49,.14,steel)
b('shutter_bottom',1.98,.37,2.74,3.22,.10,.13,steel)
# Narrow canopy, deliberately blank fascia without branding.
b('canopy',-2.02,2.95,3.34,3.68,.09,.8,steel)
b('canopy_fascia',-2.02,2.86,3.72,3.68,.17,.06,awning)
for x in (-3.55,-.48): b('canopy_support',x,2.80,3.31,.045,.07,.76,steel)
# Roof, coping and rooftop utilities.
b('roof_deck',0,3.30,0,8,.16,6,roof)
for x in (-3.9,3.9): b('parapet_side',x,3.52,0,.20,.44,6,plaster); b('coping_side',x,3.75,0,.29,.07,6.12,trim)
for z in (-2.9,2.9): b('parapet_end',0,3.52,z,7.6,.44,.20,plaster); b('coping_end',0,3.75,z,7.51,.07,.29,trim)
b('front_cornice',0,3.27,3.04,8.10,.13,.22,trim)
b('vent_base',1.8,3.47,-.9,.75,.22,.75,concrete)
b('vent_box',1.8,3.79,-.9,.55,.48,.55,steel)
b('vent_cap',1.8,4.06,-.9,.76,.08,.76,slat)
b('service_hatch',-1.6,3.45,-.9,1.0,.12,.85,steel)
for z in (-1.2,-.6): b('hatch_seam',-1.6,3.53,z,1.0,.04,.025,slat)
# Rear utility door and drain, no interior.
b('rear_service_door',1.9,1.43,-3.03,.95,2.28,.06,steel)
for x in (1.39,2.41): b('rear_door_jamb',x,1.43,-3.08,.06,2.37,.08,frame)
b('rear_door_lintel',1.9,2.62,-3.08,1.08,.07,.08,frame)
b('downpipe',-3.40,1.80,-3.10,.09,3.3,.09,steel)
for y in (.5,1.5,2.5): b('downpipe_clamp',-3.40,y,-3.13,.17,.05,.09,slat)
m.mesh=original
for material,faces in groups.items():
    node=original('shop_'+m.doc['materials'][material]['name'],faces,material)
    primitive=m.doc['meshes'][m.doc['nodes'][node]['mesh']]['primitives'][0]
    tangents=[]
    for face in faces:
        normal=unit(cross(sub(face[1],face[0]),sub(face[2],face[0])))
        # Match GLB.mesh's directional UV axes exactly, retaining existing UVs.
        if abs(normal[2])>.45:
            tangent=(1,0,0); bitangent=(0,1,0)
        elif abs(normal[1])>.45:
            tangent=(1,0,0); bitangent=(0,0,1)
        else:
            tangent=(0,0,1); bitangent=(0,1,0)
        dot=sum(a*b for a,b in zip(normal,tangent))
        tangent=unit(tuple(tangent[i]-normal[i]*dot for i in range(3)))
        sign=1 if sum(a*b for a,b in zip(cross(normal,tangent),bitangent))>=0 else -1
        tangents.extend([(*tangent,sign)]*len(face))
    primitive['attributes']['TANGENT']=m.accessor(tangents,'VEC4',4)
path=OUT/'neighborhood_shop.glb'; payload=m.save(path)
sha=hashlib.sha256(payload).hexdigest()
meta={'id':'neighborhood_shop','label':'Loja de bairro — exterior','sha256':sha,'meshes':len(m.doc['meshes']),'triangles':m.triangles,'materials':len(m.doc['materials']),'design':'original composition; not a reference reconstruction'}
(OUT/'neighborhood_shop.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
records=source_records()
provenance={'design':'Original composition; no photo reconstruction. Dimensions are artistic choices.', 'method':'Local Python script and existing GLB/box helper; no external generation.', 'pbr':'Poly Haven CC0 maps from existing project library; imported without modifying source. Diffuse tinted locally; OpenGL normal and roughness packed into glTF G channel; see exact per-map hashes below.', 'source_records':records}
(OUT/'PROVENANCE.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(meta,ensure_ascii=False))
