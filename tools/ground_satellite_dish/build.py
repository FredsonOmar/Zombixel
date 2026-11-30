"""Original static communications dish, not an RF/mechanical specification."""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parents[2]

def main():
    import bpy,bmesh
    from mathutils import Vector,Matrix
    claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'));assert claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['asset_id']=='ground_satellite_dish' and claim['status'] in ('reserved','delivered')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve();assert (ROOT/'output/ground-satellite-dish').resolve() in dest.parents and dest.suffix=='.glb';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    def material(name,color,rough=.65,metal=0):
        m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
    concrete=material('Mineral base',(.34,.36,.34),.9);white=material('Dish powder coat',(.66,.68,.65),.54,.25);steel=material('Support coated steel',(.12,.17,.16),.55,.7);dark=material('Feed housing',(.16,.18,.17),.64,.25)
    def box(name,p,d,m):
        bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);return o
    def bar(name,a,b,r,m,vertices=16):
        a,b=Vector(a),Vector(b);v=b-a;bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=v.length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(m);return o
    def mesh(name,verts,faces,m):
        data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update();o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.data.materials.append(m)
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0;bm.to_mesh(data);bm.free();return o
    box('Concrete pad',(0,0,0),(2.0,2.0,.24),concrete);box('Pedestal footplate',(0,0,.17),(.58,.58,.10),steel);bar('Pedestal post',(0,0,.21),(0,0,2.06),.15,steel)
    box('Yoke crossbeam',(0,.12,1.97),(1.10,.38,.18),steel)
    for side in (-1,1):box('Yoke arm '+str(side),(side*.43,.20,2.12),(.14,.24,.38),steel)
    bar('Mount axle',(-.56,.12,2.22),(.56,.12,2.22),.09,steel)
    rotation=Matrix.Rotation(math.radians(55),3,'X');center=Vector((0,0,2.30));world=lambda x:tuple(center+rotation@Vector(x));normal=rotation@Vector((0,0,1))
    bar('Rear hub',world((0,0,-.28)),world((0,0,-.025)),.21,steel)
    # Two corresponding radial skins and a real rim, solid center, no collapsed centre quads.
    seg=64;rings=8;verts=[]
    for offset in (0,-.07):
        verts.append(world((0,0,offset)))
        for j in range(1,rings+1):
            r=1.6*j/rings
            for i in range(seg):
                angle=2*math.pi*i/seg;verts.append(world((r*math.cos(angle),r*math.sin(angle),r*r/5.6+offset)))
    layer=1+rings*seg;faces=[]
    for base in (0,layer):
        for i in range(seg):faces.append((base,base+1+i,base+1+(i+1)%seg))
        for j in range(rings-1):
            a=base+1+j*seg;b=a+seg
            for i in range(seg):k=(i+1)%seg;faces.append((a+i,b+i,b+k,a+k))
    rim=1+(rings-1)*seg
    for i in range(seg):k=(i+1)%seg;faces.append((rim+i,rim+k,layer+rim+k,layer+rim+i))
    mesh('Dish closed parabolic shell',verts,faces,white)
    # Radial rear stiffeners follow the back curvature and connect the hub to the rim.
    for rib in range(8):
        angle=2*math.pi*rib/8
        for j in range(6):
            a=.16+j*.235;b=a+.235;pa=(a*math.cos(angle),a*math.sin(angle),a*a/5.6-.065);pb=(b*math.cos(angle),b*math.sin(angle),b*b/5.6-.065);bar('Rear rib %d.%d'%(rib,j),world(pa),world(pb),.035,steel,12)
    focus=world((0,0,1.15));bar('Feed head',world((0,0,1.05)),world((0,0,1.32)),.12,dark)
    for i in range(3):
        angle=2*math.pi*i/3+math.pi/2;r=1.52
        bar('Feed arm '+str(i),world((r*math.cos(angle),r*math.sin(angle),r*r/5.6+.01)),focus,.032,steel,12)
    for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
        bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=mod.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for poly in o.data.polygons:
            n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
            for li in poly.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)

if __name__=='__main__':main()
