"""Original tent, analytic materials; nominal metres, Z-up. No physics claims."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; O=R/'output/campground-canvas-ridge-tent/rev02'; C=R/'ferramentas/campground_canvas_ridge_tent/ownership.json'
claim=json.loads(C.read_text(encoding='utf8'))
assert (claim['id'],claim['owner'])==('campground_canvas_ridge_tent','fountain-follow-on-canvas-ridge-tent')
name=sys.argv[sys.argv.index('--')+1]; assert name in ('tent_a.glb','tent_b.glb')
p=O/name; assert not p.exists() and not p.is_symlink() and not O.is_symlink()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,col,rough):
 m=bpy.data.materials.new(name); m.diffuse_color=(*col,1); m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=0; return m
cloth=mat('warm matte canvas',(.48,.36,.235),.92); wood=mat('dark frame',(.105,.068,.035),.86); floor=mat('dark groundsheet',(.105,.11,.09),.94)
def prism(name,poly,delta,material):
 # polygon is CCW as seen along the extrusion vector
 if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[1])).dot(Vector(delta)) < 0: poly=list(reversed(poly))
 v=[tuple(a) for a in poly]+[tuple(Vector(a)+Vector(delta)) for a in poly]; n=len(poly)
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new(name); me.from_pydata(v,[],faces); me.update(); ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob); me.materials.append(material)
def box(name,a,b,material):
 x,y,z=a; X,Y,Z=b; prism(name,[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)],(0,0,Z-z),material)
def yz(name,x0,x1,profile,material):
 prism(name,[(x0,y,z) for y,z in profile],(x1-x0,0,0),material)
box('groundsheet',(-2,-1.5,0),(2,1.5,.025),floor)
yz('roof_left',-2,2,[(-1.5,.6),(0,2.475),(0,2.5),(-1.5,.625)],cloth)
yz('roof_right',-2,2,[(0,2.475),(1.5,.6),(1.5,.625),(0,2.5)],cloth)
yz('skirt_left',-2,2,[(-1.5,.025),(-1.475,.025),(-1.475,.63125),(-1.5,.6)],cloth)
yz('skirt_right',-2,2,[(1.475,.025),(1.5,.025),(1.5,.6),(1.475,.63125)],cloth)
yz('rear',1.975,2,[(-1.475,.025),(1.475,.025),(1.475,.63125),(0,2.475),(-1.475,.63125)],cloth)
yz('front_left',-2,-1.975,[(-1.475,.025),(-.55,.025),(-.55,1.7875),(-1.475,.63125)],cloth)
yz('front_right',-2,-1.975,[(.55,.025),(1.475,.025),(1.475,.63125),(.55,1.7875)],cloth)
yz('front_header',-2,-1.975,[(-.55,1.6),(.55,1.6),(.55,1.7875),(0,2.475),(-.55,1.7875)],cloth)
for label,x0,x1 in [('front',-1.90,-1.82),('rear',1.82,1.90)]:
 yz('foot_'+label+'_left',x0,x1,[(-1.475,.025),(-1.4,.025),(-1.4,.725),(-1.475,.63125)],wood)
 yz('foot_'+label+'_right',x0,x1,[(1.4,.025),(1.475,.025),(1.475,.63125),(1.4,.725)],wood)
 yz('rafter_'+label+'_left',x0,x1,[(-1.4,.625),(-.04,2.325),(-.04,2.425),(-1.4,.725)],wood)
 yz('rafter_'+label+'_right',x0,x1,[(.04,2.325),(1.4,.625),(1.4,.725),(.04,2.425)],wood)
yz('ridge',-1.90,1.90,[(-.04,2.325),(.04,2.325),(.04,2.425),(0,2.475),(-.04,2.425)],wood)
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_apply=True)
assert json.loads(C.read_text(encoding='utf8'))==claim
print('CANDIDATE',p)
