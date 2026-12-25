"""Generate a ground-aligned stepped-box emergency cabinet, in metres (+Z front).
No external dependencies. The hinge is a real glTF animation channel.
"""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/emergency_supply_cabinet/armario_emergencia.glb"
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
red=mat("Faded_red_enamel","87372e",.76,.35)
edge=mat("Edge_enamel","ae5140",.62,.32)
dark=mat("Oxidised_steel","343b3a",.77,.65)
inside=mat("Interior_paint","b39e83",.83,.15)
white=mat("Ivory_marking","ded6bc",.87,0)
black=mat("Rubber","222726",.95,0)
olive=mat("Supply_case","66765a",.84,0)
rust=mat("Oxide","644336",.95,.1)
shadow_red=mat("Dark_enamel","6c302b",.82,.22)
steel=mat("Exposed_steel","747873",.68,.65)
cardboard=mat("Cardboard","9b805b",.96,0)
label=mat("Weathered_paper","bcb49b",.96,0)
def node(name,parent,translation=(0,0,0),**kwargs):
    i=len(doc["nodes"]);doc["nodes"].append({"name":name,"translation":list(translation),**kwargs})
    doc["nodes"][parent].setdefault("children",[]).append(i)
    return i
def box(name,c,s,m,parent=0):
    assert all(x>0 for x in s)
    return node(name,parent,c,scale=list(s),mesh=m)
# Body is genuinely hollow; 0.94 m x 0.45 m footprint, 1.54 m tall.
for x in (-.38,.38):
    for z in (-.15,.15):
        box(f"Foot_{x}_{z}",(x,.06,z),(.12,.12,.12),dark)
box("Lower_plinth",(0,.15,0),(.90,.10,.414),dark)
box("Floor",(0,.22,0),(.88,.055,.416),red)
box("Back",(0,.855,-.195),(.88,1.24,.04),red)
for x in (-.435,.435):
    box(f"Side_{x}",(x,.855,0),(.05,1.24,.42),red)
    box(f"Front_jamb_{x}",(x,.855,.213),(.05,1.24,.026),edge)
box("Top",(0,1.50,0),(.94,.08,.45),edge)
box("Upper_header",(0,1.452,.205),(.82,.035,.03),red)
# Folded steel side seams and lower reinforcement, nested into the shell.
for side in (-1,1):
    for z in (-.155,.155):
        box(f"Side_seam_{side}_{z}",(side*.461,.855,z),(.014,1.18,.027),shadow_red)
    box(f"Side_kick_{side}",(side*.462,.32,0),(.016,.11,.34),shadow_red)
    for z in (-.105,.105):
        box(f"Side_rivet_{side}_{z}",(side*.471,.32,z),(.006,.024,.024),steel)
for x in (-.36,.36):
    box(f"Top_fastener_{x}",(x,1.541,-.14),(.026,.008,.026),steel)
    box(f"Plinth_fastener_{x}",(x,.15,.208),(.025,.025,.008),steel)
for y in (.58,1.02):
    box(f"Shelf_{y}",(0,y,-.014),(.82,.035,.36),inside)
    box(f"Shelf_lip_{y}",(0,y+.014,.163),(.82,.035,.025),dark)
# Contents sit on shelf surfaces, with recessed visual details.
box("Medical_case",(-.20,.702,-.04),(.32,.209,.25),olive)
box("Medical_case_latch",(-.20,.725,.091),(.055,.05,.024),dark)
box("Medical_case_lid",(-.20,.796,-.04),(.326,.026,.256),shadow_red)
box("Medical_case_label",(-.20,.745,.087),(.11,.035,.006),label)
box("Bandage_box",(.20,.665,-.05),(.22,.135,.20),cardboard)
box("Bandage_label",(.20,.665,.051),(.154,.072,.006),label)
box("Bandage_mark_v",(.20,.665,.055),(.018,.048,.004),shadow_red)
box("Bandage_mark_h_left",(.181,.665,.055),(.020,.018,.004),shadow_red)
box("Bandage_mark_h_right",(.219,.665,.055),(.020,.018,.004),shadow_red)
box("Supply_crate",(.11,1.145,-.04),(.34,.215,.25),cardboard)
box("Supply_crate_lid",(.11,1.247,-.04),(.346,.024,.256),inside)
box("Supply_crate_label",(.11,1.15,.087),(.125,.052,.007),label)
for k in range(3):
    box(f"Crate_label_line_{k}",(.11,1.134+k*.014,.091),(.08,.005,.004),dark)
for x in (-.01,.23):
    box(f"Crate_band_{x}",(x,1.145,.096),(.035,.215,.018),dark)
box("Base_case",(-.15,.37,-.04),(.43,.245,.26),dark)
box("Base_case_label",(-.15,.39,.093),(.16,.065,.008),label)
box("Base_case_lid",(-.15,.482,-.04),(.436,.03,.266),shadow_red)
for x in (-.29,-.01):
    box(f"Base_latch_{x}",(x,.455,.095),(.045,.052,.019),steel)
# Door front closed: pivot at the front-left, all moving pieces are local.
hinge=node("Door_Hinge",0,(-.407,.84,.234))
box("Door_panel",(.407,0,0),(.808,1.185,.045),red,hinge)
# Interior stamped reinforcement ribs and front lower kick panel.
for y in (-.43,.39):
    box(f"Inner_door_brace_{y}",(.407,y,-.023),(.71,.055,.018),shadow_red,hinge)
    for x in (.10,.714):
        box(f"Brace_rivet_{x}_{y}",(x,y,-.033),(.023,.023,.006),steel,hinge)
box("Kick_plate",(.407,-.433,.022),(.63,.125,.009),shadow_red,hinge)
for x in (.12,.694):
    box(f"Kick_rivet_{x}",(x,-.433,.028),(.018,.018,.006),steel,hinge)
box("Inspection_label",(.407,-.225,.023),(.17,.075,.008),label,hinge)
for k in range(3):
    box(f"Inspection_line_{k}",(.407,-.247+k*.018,.028),(.115,.006,.004),dark,hinge)
for x in (.025,.789):
    box(f"Door_fold_{x}",(x,0,.028),(.035,1.15,.012),edge,hinge)
for y in (-.55,.55):
    box(f"Door_fold_{y}",(.407,y,.029),(.72,.035,.014),edge,hinge)
# Ivory cross on a recessed dark badge, built from three adjacent blocks.
box("Sign_plate",(.407,.21,.031),(.30,.30,.016),dark,hinge)
box("Cross_center",(.407,.21,.044),(.065,.215,.012),white,hinge)
for x in (.337,.477):
    box(f"Cross_arm_{x}",(x,.21,.044),(.075,.065,.012),white,hinge)
# U-shaped grip, physical spacers, lock and visible hinge pins.
for y in (-.20,.02):
    box(f"Grip_standoff_{y}",(.70,y,.053),(.045,.045,.055),dark,hinge)
box("Grip_bar",(.70,-.09,.087),(.045,.265,.035),dark,hinge)
box("Lock_plate",(.70,-.28,.035),(.07,.085,.024),edge,hinge)
box("Lock_slot",(.70,-.28,.050),(.018,.035,.009),black,hinge)
for y in (-.40,.40):
    box(f"Hinge_pin_{y}",(0,y,0),(.04,.10,.048),dark,hinge)
    box(f"Hinge_mount_{y}",(-.433,.84+y,.222),(.048,.15,.035),dark)
# Small chipped enamel accents, all inset in front trim rather than floating.
for i,(x,y,w) in enumerate([(.10,-.55,.048),(.19,-.55,.035),(.55,.55,.055),(.66,.55,.026)]):
    box(f"Edge_wear_{i}",(x,y,.037),(w,.015,.004),rust,hinge)
# Small paint losses make a stepped, asymmetric scuff pattern; each is seated
# in the panel rather than floating above it.
for i,(x,y,w,h) in enumerate([(.12,-.35,.032,.012),(.15,-.34,.028,.01),(.18,-.34,.022,.009),(.62,.44,.045,.012),(.65,.43,.019,.009),(.31,-.32,.024,.012)]):
    box(f"Paint_chip_{i}",(x,y,.0235),(w,h,.004),rust,hinge)
# Smooth acceleration and deceleration baked at 30 FPS; still poses remain
# exactly closed and fully open for interaction and inspection.
times=[i/30 for i in range(79)]
def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)
angles=[-105*(smooth((t-.20)/.75) if t<=1.65 else 1-smooth((t-1.65)/.75)) for t in times]
q=[(0,math.sin(math.radians(a)/2),0,math.cos(math.radians(a)/2)) for a in angles]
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
