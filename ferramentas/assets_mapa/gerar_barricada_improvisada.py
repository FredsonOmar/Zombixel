"""Static improvised street barricade, built from stepped boxes in metres."""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/improvised_street_barricade/barricada_improvisada.glb"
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
wood=[mat("Timber_"+str(i),c,.94,0) for i,c in enumerate(("72553d","8e7051","62503e","aa8660","795e49"))]
end=mat("Split_end","b49772",.96,0)
steel=mat("Salvaged_steel","586360",.83,.52)
steel_light=mat("Oxidised_zinc","78807a",.87,.44)
rust=mat("Rust","774b36",.96,.04)
rubber=mat("Dark_iron","303636",.88,.5)
concrete=mat("Concrete","8b8980",.97,0)
concrete_dark=mat("Concrete_shadow","696960",.97,0)
ochre=mat("Faded_ochre","af8745",.92,0)
def nail(name,x,y,z):
    box(name,(x,y,z),(.021,.021,.009),steel_light)
# Grounded feet, structural posts and rear outriggers, assembled in metres.
for n,x in enumerate((-1.02,1.02)):
    box(f"Foot_{n}",(x,.075,-.19),(.30,.15,.91),wood[2])
    box(f"Post_{n}",(x,.705,0),(.16,1.31,.16),wood[0])
    box(f"Post_cap_{n}",(x,1.368,0),(.164,.026,.164),end)
    box(f"Rear_foot_{n}",(x,.08,-.69),(.24,.16,.26),wood[1])
    # Rear brace built from interlocking stair steps, not diagonal smooth beams.
    for k in range(10):
        box(f"Rear_brace_{n}_{k}",(x,.16+k*.102,-.69+k*.063),(.125+.002*(k%2),.16,.145),wood[2])
    box(f"Foot_fastener_{n}",(x,.157,-.34),(.05,.015,.05),steel)
# Distinct horizontal planks with unequal lengths and a deliberate viewing gap.
for i,(x,y,w,h) in enumerate(((0,.29,2.52,.23),(-.04,.55,2.43,.20),(.06,.82,2.47,.23),(-.06,1.16,2.38,.20))):
    box(f"Plank_{i}",(x,y,.105),(w,h,.11),wood[i])
    # Exposed staggered ends, inset into the board; visible wood grain strips.
    for j,(dx,dy,l) in enumerate(((-.36,-.036,.27),(.13,.035,.41),(.47,-.025,.17))):
        box(f"Grain_{i}_{j}",(x+dx,y+dy,.161),(l,.012,.006),wood[(i+2)%5])
    for n,px in enumerate((-1.02,1.02)):
        for yy in (-.048,.048):
            nail(f"Nail_{i}_{n}_{yy}",px,y+yy,.163)
# Patchwork metal across the lower right, individual folded corrugations.
box("Sheet_panel",(.48,.53,.174),(.94,.70,.028),steel)
for i in range(9):
    x=.48-.40+i*.10
    box(f"Corrugation_{i}",(x,.53,.194),(.045,.68,.022),steel_light if i%3 else steel)
for y in (.215,.845):
    for x in (.06,.48,.90):
        nail(f"Sheet_bolt_{x}_{y}",x,y,.21)
for i,(x,y,w) in enumerate(((.11,.28,.07),(.20,.27,.045),(.76,.77,.05),(.82,.76,.04),(.42,.23,.07))):
    box(f"Rust_patch_{i}",(x,y,.191),(w,.022,.008),rust)
# Concrete ballast blocks have solid stepped edges and recessed holes.
for n,x in enumerate((-1.02,1.02)):
    z=-.39
    box(f"Ballast_base_{n}",(x,.2025,z),(.40,.105,.28),concrete_dark)
    for side in (-1,1):
        box(f"Ballast_side_{n}_{side}",(x+side*.156,.33,z),(.088,.15,.28),concrete)
    for side in (-1,1):
        box(f"Ballast_end_{n}_{side}",(x,.33,z+side*.102),(.224,.15,.076),concrete)
    box(f"Ballast_web_{n}",(x,.33,z),(.055,.15,.13),concrete)
# Small painted warning board with broad staggered bands, readable isometrically.
box("Warning_board",(-.55,1.16,.172),(.68,.19,.025),rubber)
for i in range(5):
    for j in range(3):
        box(f"Warning_step_{i}_{j}",(-.81+i*.12+j*.035,1.10+j*.06,.188),(.065,.058,.009),ochre)
# Splintered end detail on top left and mismatched repair cleat.
box("Repair_cleat",(-.32,.83,.175),(.105,.45,.055),wood[4])
for y in (.66,.98):
    nail(f"Cleat_nail_{y}",-.32,y,.207)
doc["buffers"]=[{"byteLength":len(blob)}]
j=json.dumps(doc,separators=(",",":")).encode("utf8")
j+=b" "*((-len(j))%4);blob+=bytes((-len(blob))%4)
total=12+8+len(j)+8+len(blob)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
print(f"{OUT}: {sum('mesh' in n for n in doc['nodes'])} boxes, {total} bytes")
