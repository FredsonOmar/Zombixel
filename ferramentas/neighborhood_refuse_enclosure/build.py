"""Original roofless refuse enclosure. Run in local Mixar with an allowed output path."""
import bpy
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
claim = json.loads((root / 'ferramentas/neighborhood_refuse_enclosure/ownership.json').read_text(encoding='utf8'))
assert claim['id'] == 'neighborhood_refuse_enclosure' and claim['owner'] == 'fountain-follow-on-refuse-enclosure'
assert '--' in sys.argv and len(sys.argv[sys.argv.index('--') + 1:]) == 1
out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
assert out.parent == root / 'output/neighborhood-refuse-enclosure' and out.name in ('refuse_a.glb', 'refuse_b.glb')

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color, metallic, roughness):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = roughness
    m.diffuse_color = (*color, 1)
    return m

def box(name, bounds, mat):
    x0,x1,y0,y1,z0,z1 = bounds
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = (x1-x0,y1-y0,z1-z0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    return ob

paving = material('Warm grey mineral paving', (.36,.35,.32), 0, .93)
wall = material('Muted warm mineral wall', (.51,.49,.43), 0, .92)
coping = material('Dark stone coping', (.29,.30,.28), 0, .88)
handle = material('Dull graphite handle and feet', (.095,.11,.105), .28, .58)
bin_materials = [
    material('Bin A muted olive', (.22,.27,.20), .12, .72),
    material('Bin B muted blue grey', (.22,.28,.30), .12, .72),
    material('Bin C muted brown grey', (.30,.27,.23), .12, .72),
]
lid_materials = [
    material('Bin A dark olive lid', (.14,.18,.13), .10, .70),
    material('Bin B dark blue grey lid', (.13,.18,.19), .10, .70),
    material('Bin C dark brown grey lid', (.19,.17,.14), .10, .70),
]
# Coordinates in metres, Z up; open front is negative Y. The returns butt
# against the back wall and their copings likewise meet only at end faces.
box('pad_paved_base', (-1.5,1.5,-.8,.8,0,.08), paving)
box('wall_back', (-1.5,1.5,.68,.8,.08,1.22), wall)
box('wall_left_return', (-1.5,-1.32,-.8,.68,.08,1.22), wall)
box('wall_right_return', (1.32,1.5,-.8,.68,.08,1.22), wall)
box('coping_back', (-1.5,1.5,.68,.8,1.22,1.32), coping)
box('coping_left_return', (-1.5,-1.32,-.8,.68,1.22,1.32), coping)
box('coping_right_return', (1.32,1.5,-.8,.68,1.22,1.32), coping)

# Four separate feet rise from the paving to each body. Each lid rests on its
# body; the two mount tops meet the underside of the spanning handle bar.
for i, (label,cx,width,depth,top) in enumerate([
    ('A',-.86,.64,.65,.94), ('B',0,.68,.72,.99), ('C',.86,.62,.68,.91),
]):
    cy = -.12
    x0,x1 = cx-width/2,cx+width/2
    y0,y1 = cy-depth/2,cy+depth/2
    for sx, fx in [('left',x0+.10), ('right',x1-.10)]:
        for sy, fy in [('front',y0+.10), ('back',y1-.10)]:
            box('bin_'+label+'_foot_'+sx+'_'+sy, (fx-.045,fx+.045,fy-.045,fy+.045,.08,.16), handle)
    box('bin_'+label+'_body', (x0,x1,y0,y1,.16,top), bin_materials[i])
    lid_top = top+.07
    box('bin_'+label+'_lid', (x0-.025,x1+.025,y0-.025,y1+.025,top,lid_top), lid_materials[i])
    for side, hx in [('left',cx-.16),('right',cx+.16)]:
        box('bin_'+label+'_handle_mount_'+side, (hx-.025,hx+.025,cy-.025,cy+.025,lid_top,lid_top+.06), handle)
    box('bin_'+label+'_handle_bar', (cx-.185,cx+.185,cy-.025,cy+.025,lid_top+.06,lid_top+.10), handle)

bpy.ops.object.select_all(action='SELECT')
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_apply=True)
print('REFUSE_EXPORTED', out, 'BOUNDS_XYZ', (3.0,1.6,1.32))
