"""Original open-front telephone booth, local analytic geometry. Run in Mixar."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else root/'output/urban-phone-booth/booth_a.glb'
claim=json.loads((root/'ferramentas/urban_phone_booth/ownership.json').read_text(encoding='utf8'))
assert claim['id']=='urban_phone_booth' and claim['owner']=='fountain-follow-on-phone-booth'
out=out.resolve()
assert out.parent==root/'output/urban-phone-booth' and out.name in ('booth_a.glb','booth_b.glb')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,color,metal=0,rough=.5,alpha=1):
 m=bpy.data.materials.new(name); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,alpha); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; p.inputs['Alpha'].default_value=alpha
 m.diffuse_color=(*color,alpha)
 if alpha<1: m.blend_method='BLEND'; m.use_nodes=True
 return m
frame=mat('Muted graphite painted steel',(.12,.19,.20),.55,.4)
trim=mat('Satin warm metal',(.38,.39,.36),.7,.36)
panel=mat('Deep muted teal enamel',(.08,.22,.23),.35,.42)
glass=mat('Translucent blue glass',(.34,.58,.63),0,.22,.32)
dark=mat('Phone dark neutral',(.055,.065,.064),.1,.48)
button=mat('Unmarked neutral buttons',(.58,.61,.57),.15,.5)
def box(name,loc,size,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o
box('base',(0,0,.045),(1.05,1.05,.09),frame)
box('base_inset',(0,0,.092),(.87,.87,.004),trim)
for x,ix in [(-.48,'L'),(.48,'R')]:
 for y,iy in [(-.48,'front'),(.48,'rear')]: box('post_'+ix+'_'+iy,(x,y,1.19),(.09,.09,2.20),frame)
box('roof',(0,0,2.33),(1.05,1.05,.08),frame)
# All frames butt at ends; the middle apertures are genuine independent glass solids.
for x,side in [(-.48,'L'),(.48,'R')]:
 for z,label in [(.44,'lower'),(2.05,'upper')]: box('side_'+side+'_'+label,(x,0,z),(.055,.87,.055),trim)
 box('side_'+side+'_glass',(x,0,1.245),(.012,.87,1.555),glass)
box('rear_lower',(0,.48,.62),(.87,.055,1.06),panel)
box('rear_midrail',(0,.48,1.175),(.87,.055,.05),trim)
box('rear_toprail',(0,.48,2.05),(.87,.055,.055),trim)
box('rear_glass',(0,.48,1.61125),(.87,.012,.8225),glass)
# Front is -Y. Cabinet touches the inside surface of rear panel.
box('phone_cabinet',(0,.39725,.91),(.32,.1105,.40),dark)
box('phone_face',(0,.338,.91),(.29,.008,.37),trim)
box('phone_display_blank',(.055,.332,1.015),(.13,.004,.055),dark)
for row in range(4):
 for col in range(3): box('button_%d_%d'%(row,col),(.015+col*.043,.331,.94-row*.043),(.026,.006,.026),button)
# two brackets connect handset to cabinet; handset rests on them.
for z in (.78,1.04): box('handset_bracket_'+str(z),(-.105,.3205,z),(.035,.027,.028),dark)
box('handset_grip',(-.105,.282,.91),(.045,.045,.215),dark)
for z in (.78,1.04): box('handset_end_'+str(z),(-.105,.282,z),(.068,.05,.045),dark)
# Short draped connected cord as closed beveled tube.
pts=[(-.105,.282,.76),(-.13,.27,.72),(-.15,.27,.65),(-.10,.27,.60),(-.04,.27,.60),(.01,.28,.65),(.05,.30,.71),(.10,.342,.73)]
curve=bpy.data.curves.new('cord_path','CURVE'); curve.dimensions='3D'; curve.resolution_u=12; curve.bevel_depth=.008; curve.bevel_resolution=3; curve.use_fill_caps=True
s=curve.splines.new('POLY'); s.points.add(len(pts)-1)
for p,co in zip(s.points,pts): p.co=(*co,1)
o=bpy.data.objects.new('cord',curve); bpy.context.collection.objects.link(o); o.data.materials.append(dark); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.convert(target='MESH')
bpy.ops.object.select_all(action='SELECT')
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_apply=True)
print('BOOTH_EXPORTED',out)
