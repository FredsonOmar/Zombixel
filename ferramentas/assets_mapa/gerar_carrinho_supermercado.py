"""Open basket shopping cart with articulated stepped wheels, in metres."""
import json, math, struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / "assets/3d/mapas/environment_3d/abandoned_shopping_cart/carrinho_supermercado.glb"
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
steel=mat("Weathered_galvanized_steel","858c85",.76,.65)
dark=mat("Chassis_steel","555d59",.8,.6)
rubber=mat("Worn_rubber","303433",.97,0)
red=mat("Faded_red_plastic","994a3b",.9,0)
rust=mat("Oxide","77503b",.97,.05)
paper=mat("Weathered_label","c3bba1",.96,0)
ink=mat("Label_ink","42443e",.96,0)
# +Z is the front; the handle is at -Z. Real dimensions in metres.
# Wheels have a stepped octagonal silhouette and real axle pivots.
wheels=[]
for x in (-.245,.245):
    for z in (-.34,.34):
        box(f"Caster_socket_{x}_{z}",(x,.175,z),(.075,.065,.075),dark)
        suffix=f"{'L' if x<0 else 'R'}_{'Back' if z<0 else 'Front'}"
        fork=node(f"ForkPivot_{suffix}",0,(x,.065,z))
        box(f"Fork_left_{x}_{z}",(-.037,.049,0),(.016,.09,.064),steel,fork)
        box(f"Fork_right_{x}_{z}",(.037,.049,0),(.016,.09,.064),steel,fork)
        w=node(f"Wheel_{suffix}",0,(x,.065,z))
        wheels.append(w)
        # Nonoverlapping rows to avoid coplanar fighting; octagonal outline.
        for i,(y,h,d) in enumerate(((-.0525,.025,.080),(0,.080,.130),(.0525,.025,.080))):
            box(f"Tread_{i}",(0,y,0),(.056,h,d),rubber,w)
        for side in (-1,1):
            box(f"Hub_{side}",(side*.030,0,0),(.012,.055,.055),dark,w)
            box(f"Axle_{side}",(side*.038,0,0),(.008,.025,.025),steel,w)
# Lower frame and secondary luggage rack.
for x in (-.245,.245):
    box(f"Lower_rail_{x}",(x,.22,0),(.035,.038,.78),dark)
for z in (-.365,.365):
    box(f"Crossmember_{z}",(0,.22,z),(.49,.038,.034),dark)
for i in range(5):
    box(f"Rack_bar_{i}",(-.18+i*.09,.24,.04),(.018,.018,.53),steel)
for z in (-.225,.305):
    box(f"Rack_end_{z}",(0,.24,z),(.38,.020,.023),steel)
# Rear uprights are explicitly stepped, with broad support beneath the basket.
for x in (-.245,.245):
    for k in range(7):
        box(f"Rear_upright_{x}_{k}",(x,.269+k*.080,-.32-k*.017),(.043+.001*(k%2),.09,.056),dark)
    box(f"Front_upright_{x}",(x,.358,.32),(.041,.26,.041),dark)
    box(f"Basket_bearer_{x}",(x,.492,0),(.045,.041,.69),dark)
# Wire basket: open top, open mesh walls and bottom. Solid box bars, not textures.
# The wall crossbars sit outward from the vertical bars to prevent z-fighting.
for x in (-.263,.263):
    for z in (-.36,-.24,-.12,0,.12,.24,.36):
        box(f"Side_vertical_{x}_{z}",(x,.714,z),(.017,.42,.017),steel)
    for y in (.515,.60,.69,.78,.88):
        box(f"Side_horizontal_{x}_{y}",(x*1.034,y,0),(.017,.017,.745),steel)
for z in (-.369,.369):
    for x in (-.20,-.10,0,.10,.20):
        box(f"End_vertical_{z}_{x}",(x,.714,z),(.017,.42,.017),steel)
    for y in (.515,.60,.69,.78,.88):
        box(f"End_horizontal_{z}_{y}",(0,y,z*1.027),(.53,.017,.017),steel)
for x in (-.265,.265):
    box(f"Basket_rim_side_{x}",(x,.932,0),(.031,.031,.772),dark)
for z in (-.37,.37):
    box(f"Basket_rim_end_{z}",(0,.932,z),(.50,.031,.031),dark)
for i in range(7):
    box(f"Basket_floor_long_{i}",(-.24+i*.08,.501,0),(.018,.018,.73),steel)
for i in range(7):
    box(f"Basket_floor_cross_{i}",(0,.488,-.33+i*.11),(.53,.018,.018),steel)
# Stepped handle supports, red worn grip and end caps.
for x in (-.265,.265):
    box(f"Handle_post_{x}",(x,.962,-.391),(.036,.12,.036),dark)
    box(f"Handle_elbow_{x}",(x,1.016,-.444),(.036,.036,.12),dark)
box("Handle_core",(0,1.016,-.496),(.55,.036,.036),steel)
box("Handle_grip",(0,1.016,-.496),(.455,.054,.054),red)
for x in (-.24,.24):
    box(f"Handle_cap_{x}",(x,1.016,-.496),(.032,.058,.058),dark)
# Plastic brand plate at the front and small irregular rust marks.
box("Front_plate",(0,.81,.391),(.21,.105,.020),red)
box("Paper_label",(0,.81,.403),(.155,.065,.008),paper)
for i,w in enumerate((.10,.073)):
    box(f"Label_line_{i}",(0,.825-i*.023,.408),(w,.009,.004),ink)
for i,(x,y,z) in enumerate(((.273,.6,.17),(.273,.78,-.18),(-.273,.69,.04))):
    box(f"Oxide_side_{i}",(x,y,z),(.005,.012,.035),rust)
for i,x in enumerate((-.18,.08,.19)):
    box(f"Oxide_front_{i}",(x,.60,.382),(.027,.011,.005),rust)
# Full 360 degree rolling clip. Rotation about the wheel axle X.
# Quaternion continuity is explicit, no shortest-path jump at 180 degrees.
times=[i/30 for i in range(31)]
q=[(math.sin(math.pi*t),0,0,math.cos(math.pi*t)) for t in times]
ti=accessor(times,"f","SCALAR",5126,bounds=True)
qi=accessor(q,"f","VEC4",5126)
doc["animations"]=[{"name":"Girar_rodas","samplers":[{"input":ti,"output":qi,"interpolation":"LINEAR"}],"channels":[{"sampler":0,"target":{"node":w,"path":"rotation"}} for w in wheels]}]
doc["buffers"]=[{"byteLength":len(blob)}]
j=json.dumps(doc,separators=(",",":")).encode("utf8")
j+=b" "*((-len(j))%4);blob+=bytes((-len(blob))%4)
total=12+8+len(j)+8+len(blob)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
print(f"{OUT}: {sum('mesh' in n for n in doc['nodes'])} boxes, {len(doc['animations'])} animation, {total} bytes")
