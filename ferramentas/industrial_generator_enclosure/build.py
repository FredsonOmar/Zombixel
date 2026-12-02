"""Original cosmetic enclosed generator, not electrical/mechanical design."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[2]

def main():
    import bpy
    record=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'));assert record['asset_id']=='industrial_generator_enclosure' and record['owner']=='hospital-corridors-doors-court-continuous-sequence' and record['status'] in ('reserved','delivered')
    path=Path(sys.argv[sys.argv.index('--')+1]).resolve();assert (ROOT/'output/industrial-generator-enclosure').resolve() in path.parents and path.suffix=='.glb';path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    def mat(name,color,rough,metal):
        m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
    housing=mat('Sober olive-grey coated metal',(.21,.26,.22),.66,.35);panel=mat('Service panel coating',(.26,.31,.26),.63,.35);steel=mat('Dark coated structural steel',(.08,.105,.09),.66,.7);recess=mat('Recessed radiator backing',(.025,.035,.03),.91,.15);handle=mat('Dull handle metal',(.16,.19,.17),.62,.75)
    def box(name,p,d,m):
        bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
    for side in (-1,1):box('Ground skid '+str(side),(0,side*.43,.06),(3.6,.16,.12),steel)
    box('Base tray',(0,0,.20),(3.4,1.3,.16),steel)
    for side in (-1,1):box('Housing side '+str(side),(0,side*.62,.94),(3.12,.06,1.32),housing)
    box('Closed rear end',(1.63,0,.94),(.14,1.18,1.32),housing)
    for z,label in [(.31,'lower'),(1.57,'upper')]:box('Grille rail '+label,(-1.63,0,z),(.14,1.18,.06),steel)
    for side in (-1,1):box('Grille jamb '+str(side),(-1.63,side*.55,.94),(.14,.08,1.20),steel)
    box('Recessed radiator back',(-1.575,0,.94),(.03,1.02,1.20),recess)
    for i in range(11):box('Grille horizontal rib %02d'%i,(-1.665,0,.40+i*.10),(.07,1.02,.035),steel)
    for i,x in enumerate((-1.02,0,1.02)):
        box('Closed service panel '+str(i),(x,-.66,.93),(.96,.02,1.06),panel)
        for j,z in enumerate((.88,.98)):box('Handle mount %d %d'%(i,j),(x+.30,-.685,z),(.06,.03,.035),handle)
        box('Service handle '+str(i),(x+.30,-.71,.93),(.025,.02,.135),handle)
    box('Supported roof',(0,0,1.65),(3.5,1.4,.10),housing)
    box('Cosmetic exhaust base',(.95,.18,1.74),(.25,.25,.08),steel)
    box('Cosmetic closed exhaust',(.95,.18,1.94),(.14,.14,.32),steel)
    box('Cosmetic exhaust cap',(.95,.18,2.135),(.30,.30,.07),steel)
    for o in [v for v in bpy.context.scene.objects if v.type=='MESH']:
        bpy.context.view_layer.objects.active=o;modifier=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=modifier.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for poly in o.data.polygons:
            normal=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(normal[i]))
            for li in poly.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)

if __name__=='__main__':main()
