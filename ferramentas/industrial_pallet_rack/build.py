"""Original empty warehouse rack, staging geometry only; not load engineering."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2]

def main():
    import bpy,bmesh
    claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'));assert claim['asset_id']=='industrial_pallet_rack' and claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['status'] in ('reserved','delivered')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve();assert (ROOT/'output/industrial-pallet-rack').resolve() in dest.parents and dest.suffix=='.glb';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    def material(name,color,rough,metal):
        m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
    frame=material('Coated charcoal teal steel',(.085,.145,.14),.62,.55);orange=material('Restrained oxide orange beams',(.38,.14,.055),.64,.35);shelf=material('Matte galvanized deck',(.34,.38,.37),.66,.72);foot=material('Dark steel footplates',(.11,.13,.12),.64,.75)
    def box(name,p,d,m):
        bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
    for side in (-1,1):
        for depth in (-1,1):
            box('Footplate %d %d'%(side,depth),(side*1.6,depth*.5,.02),(.28,.26,.04),foot)
            box('Upright %d %d'%(side,depth),(side*1.6,depth*.5,1.69),(.12,.12,3.30),frame)
        for z,label in [(.20,'lower'),(3.20,'upper')]:box('Side tie %d %s'%(side,label),(side*1.6,0,z),(.08,.88,.08),frame)
        # Slanted solid prism with horizontal seats; no full rotated boxes crossing ties.
        verts=[(side*1.6+x,y,z) for x in (-.03,.03) for y,z in [(-.44,.24),(-.38,.24),(.44,3.16),(.38,3.16)]]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        mesh=bpy.data.meshes.new('Side brace');mesh.from_pydata(verts,[],faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0;bm.to_mesh(mesh);bm.free();o=bpy.data.objects.new('Side diagonal '+str(side),mesh);bpy.context.collection.objects.link(o);o.data.materials.append(frame)
    for level,z in enumerate((.55,1.60,2.65)):
        for depth in (-1,1):box('Shelf beam %d %d'%(level,depth),(0,depth*.5,z),(3.08,.12,.16),orange)
        for index,x in enumerate((-1.0,0,1.0)):box('Deck support %d %d'%(level,index),(x,0,z+.02),(.08,.88,.12),shelf)
        for side in (-1,1):box('Deck panel %d %d'%(level,side),(side*.7775,0,z+.1025),(1.525,.87,.045),shelf)
    for o in [v for v in bpy.context.scene.objects if v.type=='MESH']:
        bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for poly in o.data.polygons:
            n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
            for li in poly.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)

if __name__=='__main__':main()
