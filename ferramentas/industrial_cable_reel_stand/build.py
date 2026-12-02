"""Original static empty reel on grounded steel trestles; staging only."""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parents[2]

def main():
    import bpy,bmesh
    from mathutils import Vector
    claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'));assert claim['asset_id']=='industrial_cable_reel_stand' and claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['status'] in ('reserved','delivered')
    dest=Path(sys.argv[sys.argv.index('--')+1]).resolve();assert (ROOT/'output/industrial-cable-reel-stand').resolve() in dest.parents and dest.suffix=='.glb';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    def material(name,color,rough=.65,metal=.5):
        m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
    coat=material('Restrained ochre painted spool',(.37,.23,.08),.68,.35);support=material('Dark coated steel frame',(.10,.16,.15),.62,.65);shaftmat=material('Dull machined steel',(.31,.35,.34),.53,.8)
    def mesh(name,verts,faces,mat):
        data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update();bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert bm.calc_volume(signed=True)>0;bm.to_mesh(data);bm.free();o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.data.materials.append(mat);return o
    def box(name,p,d,mat):
        bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
    def ring(name,x1,x2,inner,outer,mat,start=0,count=60):
        # Angular nodes share exactly the same polygonal cylinders at every butt joint.
        angles=[math.radians(start+6*i) for i in range(count+1)];full=count==60
        if full:angles=angles[:-1]
        verts=[(x,r*math.sin(a),1.4+r*math.cos(a)) for x in (x1,x2) for r in (inner,outer) for a in angles];n=len(angles);faces=[]
        for i in range(n if full else n-1):
            j=(i+1)%n
            faces += [(i,j,2*n+j,2*n+i),(n+i,3*n+i,3*n+j,n+j),(i,n+i,n+j,j),(2*n+i,2*n+j,3*n+j,3*n+i)]
        if not full:
            faces += [(0,2*n,3*n,n),(n-1,2*n-1,4*n-1,3*n-1)]
        return mesh(name,verts,faces,mat)
    for side in (-1,1):
        for end in (-1,1):box('Footplate %d %d'%(side,end),(side*.98,end*.65,.025),(.36,.30,.05),support)
        box('Stand runner '+str(side),(side*.98,0,.10),(.22,1.60,.10),support)
        box('Bearing pedestal '+str(side),(side*.98,0,.69),(.22,.22,1.08),support)
        # Solid slanted legs butt against runner and pedestal side, not overlapping full rotated boxes.
        for end in (-1,1):
            profile=[(end*.63,.15),(end*.49,.15),(end*.11,.96),(end*.11,1.10)]
            verts=[(side*.98+x,y,z) for x in (-.06,.06) for y,z in profile]
            mesh('Stand diagonal %d %d'%(side,end),verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],support)
        ring('Bearing ring '+str(side),side*.98-.09,side*.98+.09,.075,.17,shaftmat)
    # Cross tie below the rotating envelope, ends seated on runners.
    box('Lower transverse tie',(0,0,.10),(1.74,.12,.10),support)
    bpy.ops.mesh.primitive_cylinder_add(vertices=60,radius=.075,depth=2.3,location=(0,0,1.4),rotation=(0,math.pi/2,0));o=bpy.context.object;o.name='Continuous axle';bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(shaftmat)
    for side in (-1,1):
        low,high=side*.60-.04,side*.60+.04
        ring('Flange rim '+str(side),low,high,.85,1.0,coat)
        ring('Flange bored hub '+str(side),low,high,.075,.30,coat)
        for i in range(6):ring('Flange spoke %d %d'%(side,i),low,high,.30,.85,coat,start=i*60-6,count=2)
    ring('Hollow central drum',-.56,.56,.24,.28,coat)
    for o in [v for v in bpy.context.scene.objects if v.type=='MESH']:
        bpy.context.view_layer.objects.active=o;tri=o.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for poly in o.data.polygons:
            n=(o.matrix_world.to_3x3()@poly.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
            for li in poly.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x,p.y) if axis==2 else ((p.x,p.z) if axis==1 else (p.y,p.z))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)

if __name__=='__main__':main()
