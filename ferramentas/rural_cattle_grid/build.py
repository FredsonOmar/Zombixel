"""Original static cattle grid with an open pit; not load-bearing certification."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[2]

def main():
    import bpy,bmesh
    claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'));assert claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['asset_id']=='rural_cattle_grid' and claim['status'] in ('reserved','delivered')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve();assert (ROOT/'output/rural-cattle-grid').resolve() in dest.parents and dest.suffix=='.glb';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    def material(name,color,rough,metal=0):
        m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
    concrete=material('Weathered mineral concrete',(.32,.34,.31),.89);metal=material('Dull galvanized steel',(.26,.29,.28),.58,.75)
    def box(name,p,d,m):
        bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
    box('Recessed pit floor',(0,0,-.65),(5.,3.,.20),concrete)
    for side in (-1,1):
        box('Pit side wall '+str(side),(side*2.28,0,-.15),(.44,3.,.80),concrete)
        box('Pit end wall '+str(side),(0,side*1.30,-.15),(4.12,.40,.80),concrete)
        box('Bearing ledge '+str(side),(0,side*1.02,-.11),(4.12,.18,.12),concrete)
        # True closed approach wedge, constant opening dimensions, no decorative plinth.
        inner=side*1.50;outer=side*2.60
        verts=[(-2.5,inner,-.75),(2.5,inner,-.75),(2.5,outer,-.75),(-2.5,outer,-.75),(-2.5,inner,.25),(2.5,inner,.25),(2.5,outer,.04),(-2.5,outer,.04)]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        me=bpy.data.meshes.new('Approach wedge');me.from_pydata(verts,[],faces);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0;bm.to_mesh(me);bm.free();o=bpy.data.objects.new('Approach '+str(side),me);bpy.context.collection.objects.link(o);o.data.materials.append(concrete)
    for i,x in enumerate((-1.55,0,1.55)):box('Longitudinal bearing beam '+str(i),(x,0,.05),(.16,2.20,.20),metal)
    for i in range(13):box('Transverse grid bar %02d'%i,(0,-1.02+i*.17,.20),(4.12,.07,.10),metal)
    for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
        bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for poly in o.data.polygons:
            n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
            for li in poly.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)

if __name__=='__main__':main()
