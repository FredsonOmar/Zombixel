"""Static modular street furniture, stepped box geometry, metres."""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/abandoned_street_furniture/lixeira_praca.glb"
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
# Separate static prop: hollow slatted municipal litter bin with open top.
dark=mat("Faded_iron","424c46",.88,.6)
metal=mat("Worn_green_enamel","586c59",.87,.35)
edge=mat("Exposed_steel","828980",.8,.65)
wood=[mat("Timber_"+str(i),c,.95,0) for i,c in enumerate(("766049","917653","685845"))]
rust=mat("Rust","76503b",.96,.05)
paper=mat("Weathered_label","c1b99e",.96,0)
ink=mat("Label_ink","3b423b",.96,0)
# Square form with stepped corners, open mouth and visible inner liner.
box("Ground_plinth",(0,.045,0),(.49,.09,.49),dark)
box("Bottom",(0,.145,0),(.43,.10,.43),dark)
for x in (-.212,.212):
    box(f"Liner_side_{x}",(x,.48,0),(.028,.65,.40),metal)
for z in (-.212,.212):
    box(f"Liner_end_{z}",(0,.48,z),(.40,.65,.028),metal)
for x in (-.22,.22):
    for z in (-.22,.22):
        box(f"Corner_{x}_{z}",(x,.48,z),(.06,.70,.06),dark)
        box(f"Anchor_{x}_{z}",(x,.094,z),(.025,.012,.025),edge)
for side in (-1,1):
    for i in range(5):
        a=-.16+i*.08
        box(f"Front_slat_{side}_{i}",(a,.47,side*.237),(.061,.57,.026),wood[i%3])
        box(f"Side_slat_{side}_{i}",(side*.237,.47,a),(.026,.57,.061),wood[(i+1)%3])
        for y in (.23,.71):
            box(f"Front_rivet_{side}_{i}_{y}",(a,y,side*.253),(.014,.014,.006),edge)
            box(f"Side_rivet_{side}_{i}_{y}",(side*.253,y,a),(.006,.014,.014),edge)
    for y in (.18,.75,.83):
        box(f"Band_front_{side}_{y}",(0,y,side*.25),(.51,.048,.038),dark)
        box(f"Band_side_{side}_{y}",(side*.25,y,0),(.038,.048,.47),dark)
# Open aperture with four rim strips, no solid cap.
for side in (-1,1):
    box(f"Rim_front_{side}",(0,.86,side*.209),(.51,.045,.084),edge)
    box(f"Rim_side_{side}",(side*.21,.86,0),(.084,.045,.33),edge)
box("Sign_plate",(0,.56,.257),(.20,.11,.012),dark)
box("Sign_paper",(0,.56,.265),(.16,.074,.007),paper)
for i,w in enumerate((.11,.075)):
    box(f"Sign_line_{i}",(0,.577-i*.029,.27),(w,.01,.004),ink)
for i,(x,y,w) in enumerate(((-.16,.19,.03),(.08,.75,.027),(.17,.83,.034))):
    box(f"Rust_{i}",(x,y,.271),(w,.012,.006),rust)
doc["buffers"]=[{"byteLength":len(blob)}]
j=json.dumps(doc,separators=(",",":")).encode("utf8")
j+=b" "*((-len(j))%4);blob+=bytes((-len(blob))%4)
total=12+8+len(j)+8+len(blob)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
print(f"{OUT}: {sum('mesh' in n for n in doc['nodes'])} boxes, {total} bytes")
