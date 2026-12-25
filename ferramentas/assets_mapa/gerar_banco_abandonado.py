"""Static modular street furniture, stepped box geometry, metres."""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/abandoned_street_furniture/banco_abandonado.glb"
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
# Separate static prop: seat at 0.45 m, damaged but structurally supported.
wood=[mat("Timber_"+str(i),c,.94,0) for i,c in enumerate(("77634b","957e5d","685a48","82725a"))]
end=mat("Splintered_wood","b39a72",.97,0)
metal=mat("Faded_cast_iron","404946",.87,.6)
edge=mat("Worn_iron","69726b",.82,.6)
rust=mat("Rust","76503b",.96,.05)
for x in (-.69,.69):
    box(f"Foot_{x}",(x,.045,0),(.18,.09,.52),metal)
    for z in (-.18,.18):
        box(f"Leg_{x}_{z}",(x,.236,z),(.095,.31,.085),metal)
        box(f"Foot_bolt_{x}_{z}",(x,.095,z),(.035,.014,.035),edge)
    box(f"Seat_support_{x}",(x,.407,0),(.12,.065,.49),metal)
    box(f"Rear_post_{x}",(x,.655,-.205),(.082,.48,.082),metal)
    box(f"Back_support_{x}",(x,.865,-.205),(.11,.09,.095),metal)
    # Stepped armrests, with distinct connection plates.
    for k in range(3):
        box(f"Arm_step_{x}_{k}",(x,.49+k*.055,.17-k*.045),(.075,.065,.085),metal)
    box(f"Armrest_{x}",(x,.635,-.015),(.095,.055,.37),metal)
    box(f"Armrest_wear_{x}",(x,.663,.055),(.05,.006,.12),edge)
# Seat slats separated by real gaps; upper surface at .45 m.
for i,z in enumerate((-.17,-.055,.06,.175)):
    box(f"Seat_slat_{i}",(0,.445,z),(1.72,.052,.095),wood[i])
    for x in (-.69,.69):
        box(f"Seat_screw_{i}_{x}",(x,.472,z),(.018,.006,.018),edge)
    for j,(x,l) in enumerate(((-.39,.22),(.28,.33))):
        box(f"Seat_grain_{i}_{j}",(x,.4715,z+.018),(l,.004,.012),wood[(i+2)%4])
# Back has two full planks and one broken upper slat, with stepped fracture.
for i,y in enumerate((.61,.735)):
    box(f"Back_slat_{i}",(0,y,-.15),(1.72,.095,.055),wood[i+1])
    for x in (-.69,.69):
        box(f"Back_screw_{i}_{x}",(x,y,-.119),(.019,.019,.008),edge)
for name,x,w in (("Left",-.52,.68),("Right",.56,.60)):
    box(f"Broken_back_{name}",(x,.86,-.15),(w,.095,.055),wood[0])
for k,(x,y,w,h) in enumerate(((-.16,.832,.065,.028),(-.19,.866,.04,.034),(.25,.883,.045,.025),(.24,.849,.035,.028))):
    box(f"Splinter_{k}",(x,y,-.15),(w,h,.052),end)
for i,(x,y) in enumerate(((-.69,.19),(.69,.24),(.69,.72))):
    box(f"Rust_{i}",(x,y,.224 if y<.4 else -.162),(.04,.025,.006),rust)
doc["buffers"]=[{"byteLength":len(blob)}]
j=json.dumps(doc,separators=(",",":")).encode("utf8")
j+=b" "*((-len(j))%4);blob+=bytes((-len(blob))%4)
total=12+8+len(j)+8+len(blob)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
print(f"{OUT}: {sum('mesh' in n for n in doc['nodes'])} boxes, {total} bytes")
