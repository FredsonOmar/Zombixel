"""Generate an articulated municipal waste bin, all box geometry in metres."""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/municipal_waste_bin/contentor_urbano.glb"
doc = {"asset":{"version":"2.0","generator":"Zombixel box prop"},
       "scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"name":"Root","children":[]}],
       "meshes":[],"materials":[],"bufferViews":[],"accessors":[]}
blob = bytearray()
def accessor(values, fmt, kind, component, target=None, bounds=False):
    while len(blob)%4: blob.append(0)
    offset=len(blob)
    flat=[x for v in values for x in v] if isinstance(values[0], (tuple,list)) else values
    blob.extend(struct.pack("<"+fmt*len(flat),*flat))
    view={"buffer":0,"byteOffset":offset,"byteLength":len(blob)-offset}
    if target: view["target"]=target
    vi=len(doc["bufferViews"]);doc["bufferViews"].append(view)
    a={"bufferView":vi,"componentType":component,"count":len(values),"type":kind}
    if bounds:
        rows=values if isinstance(values[0],(tuple,list)) else [(x,) for x in values]
        a["min"]=[min(x) for x in zip(*rows)];a["max"]=[max(x) for x in zip(*rows)]
    i=len(doc["accessors"]);doc["accessors"].append(a);return i

# Flat face normals, independent vertices, outward CCW triangles.
vertices=[]; normals=[]; indices=[]
for n,u,v in [((1,0,0),(0,0,-1),(0,1,0)),((-1,0,0),(0,0,1),(0,1,0)),
               ((0,1,0),(1,0,0),(0,0,-1)),((0,-1,0),(1,0,0),(0,0,1)),
               ((0,0,1),(1,0,0),(0,1,0)),((0,0,-1),(-1,0,0),(0,1,0))]:
    i=len(vertices)
    for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
        vertices.append(tuple((n[j]+a*u[j]+b*v[j])*0.5 for j in range(3)))
        normals.append(n)
    indices.extend([i,i+1,i+2,i,i+2,i+3])
pos=accessor(vertices,"f","VEC3",5126,34962,True)
nor=accessor(normals,"f","VEC3",5126,34962)
idx=accessor(indices,"H","SCALAR",5123,34963)
def linear(x): return x/12.92 if x<=0.04045 else ((x+.055)/1.055)**2.4
def mat(name, color, rough, metal):
    c=[linear(int(color[i:i+2],16)/255) for i in (0,2,4)]
    i=len(doc["materials"])
    doc["materials"].append({"name":name,"pbrMetallicRoughness":{"baseColorFactor":c+[1],"roughnessFactor":rough,"metallicFactor":metal}})
    doc["meshes"].append({"name":name+"_Box","primitives":[{"attributes":{"POSITION":pos,"NORMAL":nor},"indices":idx,"material":i}]})
    return i
def node(name,parent,translation=(0,0,0),**kwargs):
    i=len(doc["nodes"]);doc["nodes"].append({"name":name,"translation":list(translation),**kwargs})
    doc["nodes"][parent].setdefault("children",[]).append(i)
    return i
def box(name,c,s,m,parent=0):
    assert all(x>0 for x in s)
    return node(name,parent,c,scale=list(s),mesh=m)
green=mat("Municipal_green","475848",.86,.25)
rim=mat("Edge_green","687864",.78,.3)
dark=mat("Dark_steel","303b37",.83,.6)
rubber=mat("Rubber","242827",.96,0)
steel=mat("Exposed_steel","888c83",.72,.7)
rust=mat("Rust","704838",.96,.05)
label=mat("Weathered_ivory","c6c2a4",.92,0)
stripe=mat("Warning_ochre","b28b48",.86,0)
black=mat("Label_ink","343b37",.95,0)

# Real scale, 4 independently constructed stepped wheels, no curved meshes.
for x in (-.56,.56):
    for z in (-.31,.31):
        for row,y in enumerate((.04,.12,.20)):
            width=.24 if row==1 else .16
            box(f"Tire_{x}_{z}_{row}",(x,y,z),(.12,.08,width),rubber)
        for side in (-1,1):
            box(f"Hub_{x}_{z}_{side}",(x+side*.064,.12,z),(.014,.092,.09),steel)
        box(f"Caster_yoke_{x}_{z}",(x,.245,z),(.17,.09,.11),dark)
        box(f"Caster_mount_{x}_{z}",(x,.293,z),(.19,.026,.15),steel)
# Hollow shell, seated on the lower chassis.
box("Chassis",(0,.327,0),(1.35,.065,.82),dark)
box("Bottom",(0,.385,0),(1.29,.065,.77),green)
box("Back",(0,.73,-.385),(1.34,.65,.045),green)
box("Front",(0,.73,.385),(1.34,.65,.045),green)
for x in (-.655,.655):
    box(f"Side_{x}",(x,.73,0),(.042,.65,.735),green)
    box(f"Side_rail_{x}",(x,.99,0),(.055,.075,.75),rim)
    for z in (-.24,.24):
        box(f"Side_rib_{x}_{z}",(x*1.04,.73,z),(.025,.47,.045),rim)
    box(f"Fork_pocket_{x}",(x*1.035,.46,0),(.04,.085,.37),dark)
for z in (-.397,.397):
    box(f"Long_rail_{z}",(0,.995,z),(1.40,.08,.065),rim)
    box(f"Lower_rail_{z}",(0,.415,z),(1.36,.07,.055),dark)
for x in (-.48,-.24,0,.24,.48):
    box(f"Front_stiffener_{x}",(x,.705,.415),(.045,.47,.027),rim)
# Front sign and asymmetric abrasion. Keep surface details attached.
box("ID_plate",(0,.815,.432),(.28,.15,.012),dark)
box("ID_paper",(0,.815,.440),(.245,.112,.007),label)
for i,w in enumerate((.18,.12,.16)):
    box(f"ID_line_{i}",(0,.846-i*.029,.445),(w,.011,.004),black)
for x in (-.51,.51):
    box(f"Reflector_{x}",(x,.945,.433),(.17,.045,.012),stripe)
    for dx in (-.055,.055):
        box(f"Reflector_pin_{x}_{dx}",(x+dx,.945,.441),(.012,.012,.006),steel)
for i,(x,y,w) in enumerate(((-.45,.48,.055),(-.39,.49,.035),(.31,.54,.043),(.35,.55,.031),(.51,.74,.026))):
    box(f"Rust_patch_{i}",(x,y,.409),(w,.014,.006),rust)
# Hinged lid, opens upwards around X at the back. No guide/VFX in GLB.
hinge=node("Lid_Hinge",0,(0,1.06,-.413))
box("Lid_panel",(0,.028,.413),(1.42,.056,.88),dark,hinge)
for x in (-.65,.65):
    box(f"Lid_side_{x}",(x,.052,.413),(.058,.035,.85),rim,hinge)
for z in (.09,.35,.62):
    box(f"Lid_rib_{z}",(0,.061,z),(1.24,.035,.065),green,hinge)
box("Lid_front_edge",(0,.02,.855),(1.39,.095,.045),rim,hinge)
for x in (-.24,.24):
    box(f"Handle_standoff_{x}",(x,.067,.777),(.055,.075,.065),dark,hinge)
box("Lid_handle",(0,.107,.777),(.53,.045,.05),steel,hinge)
for x in (-.48,.48):
    box(f"Hinge_mount_{x}",(x,1.014,-.427),(.13,.10,.044),steel)
    box(f"Hinge_leaf_{x}",(x,.022,.025),(.13,.028,.10),steel,hinge)
# 30 FPS smooth opening and closing, hold open for access.
times=[i/30 for i in range(91)]
def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)
angles=[-105*(smooth((t-.2)/.8) if t<=1.8 else 1-smooth((t-1.8)/.8)) for t in times]
q=[(math.sin(math.radians(a)/2),0,0,math.cos(math.radians(a)/2)) for a in angles]
ti=accessor(times,"f","SCALAR",5126,bounds=True)
qi=accessor(q,"f","VEC4",5126)
doc["animations"]=[{"name":"Abrir_e_fechar","samplers":[{"input":ti,"output":qi,"interpolation":"LINEAR"}],"channels":[{"sampler":0,"target":{"node":hinge,"path":"rotation"}}]}]
doc["buffers"]=[{"byteLength":len(blob)}]
j=json.dumps(doc,separators=(",",":")).encode("utf8")
j+=b" "*((-len(j))%4);blob+=bytes((-len(blob))%4)
total=12+8+len(j)+8+len(blob)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
print(f"{OUT}: {sum('mesh' in n for n in doc['nodes'])} boxes, {len(doc['animations'])} animation, {total} bytes")
