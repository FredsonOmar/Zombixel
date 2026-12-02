"""Local original lighthouse. Z-up metres; all faces outward, taper continuous."""
import bpy, sys, math, json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; C=R/'ferramentas/coastal_octagonal_lighthouse/ownership.json'; O=R/'output/coastal-octagonal-lighthouse/raw-build'
claim=json.loads(C.read_text(encoding='utf8')); assert (claim['id'],claim['owner'])==('coastal_octagonal_lighthouse','fountain-follow-on-octagonal-lighthouse')
name=sys.argv[sys.argv.index('--')+1]; assert name in ('lighthouse_a.glb','lighthouse_b.glb')
p=O/name; assert not O.is_symlink() and not p.exists() and not p.is_symlink(); O.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(n,c,r):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
mats={n:material(n,c,r) for n,c,r in [('stone',(.31,.32,.29),.9),('ivory',(.78,.745,.65),.87),('terracotta',(.47,.19,.13),.88),('lantern',(.115,.17,.19),.78),('trim',(.075,.11,.12),.75),('door',(.20,.115,.075),.89)]}
def mesh(n,v,f,mat):
 me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); me.update(); ob=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(ob); me.materials.append(mats[mat])
def ring(r,z): return [(r*math.cos(math.pi/8+i*math.pi/4),r*math.sin(math.pi/8+i*math.pi/4),z) for i in range(8)]
def octa(n,r0,z0,r1,z1,mat):
 v=ring(r0,z0)+ring(r1,z1); f=[tuple(reversed(range(8))),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]; mesh(n,v,f,mat)
def apex(n,r,z,top,mat):
 v=ring(r,z)+[(0,0,top)]; f=[tuple(reversed(range(8)))]+[(i,(i+1)%8,8) for i in range(8)]; mesh(n,v,f,mat)
def prism(n,poly,d,mat):
 if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[1])).dot(Vector(d))<0: poly=list(reversed(poly))
 k=len(poly); v=poly+[tuple(Vector(x)+Vector(d)) for x in poly]; f=[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]; mesh(n,v,f,mat)
# Radius is circumradius. At z=.32 tower r=1.16, at z=5.85 r=.86.
def rad(z): return 1.16-(z-.32)*.30/5.53
octa('plinth',1.4,0,1.4,.32,'stone')
octa('tower_lower',rad(.32),.32,rad(2.65),2.65,'ivory')
octa('tower_band',rad(2.65),2.65,rad(3.75),3.75,'terracotta')
octa('tower_upper',rad(3.75),3.75,rad(5.85),5.85,'ivory')
octa('cornice',1.09,5.85,1.09,6.15,'stone')
octa('lantern_housing',.83,6.15,.83,7.35,'lantern')
apex('pyramidal_roof',.94,7.35,8.0,'terracotta')
# Horizontal inset on each face, extruded along true face normal, no volume overlap.
for i in range(8):
 a=math.pi/8+i*math.pi/4; b=a+math.pi/4; mid=(a+b)/2; normal=(math.cos(mid),math.sin(mid),0)
 x=.83*math.cos(mid)*math.cos(math.pi/8); y=.83*math.sin(mid)*math.cos(math.pi/8); tx=-math.sin(mid); ty=math.cos(mid); w=.035
 poly=[(x-tx*w,y-ty*w,6.23),(x+tx*w,y+ty*w,6.23),(x+tx*w,y+ty*w,7.27),(x-tx*w,y-ty*w,7.27)]
 prism('mullion_%02d'%i,poly,(normal[0]*.035,normal[1]*.035,0),'trim')
# face normal -Y; panel's footprint conforms exactly to tapered surface plane.
c=math.cos(math.pi/8)
def dy(z): return -rad(z)*c
prism('door_panel',[(-.29,dy(.4),.4),(.29,dy(.4),.4),(.29,dy(1.95),1.95),(-.29,dy(1.95),1.95)],(0,-.045,.045*(.30/5.53)*c),'door')
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_apply=True)
assert json.loads(C.read_text(encoding='utf8'))==claim
print('CANDIDATE',p)
