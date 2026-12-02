"""Deterministic static pipe-rack candidate; run with Mixar in background."""
from pathlib import Path
import hashlib, importlib.util, json, math, struct
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/industrial-pipe-rack/candidate.glb'
OWNER = 'fountain-follow-on-pipe-rack'

def claim():
    c = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    if c.get('owner') != OWNER or c.get('id') != 'industrial_pipe_rack':
        raise RuntimeError('Claim changed; refusing write')

def main():
    import bpy, bmesh
    from mathutils import Vector
    claim()
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    def mat(name, color, metallic, roughness):
        m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metallic; p.inputs['Roughness'].default_value=roughness
        return m
    steel=mat('Painted structural steel',(.19,.22,.20),.65,.63)
    concrete=mat('Concrete footings',(.48,.47,.43),0,.9)
    pipes=[mat('Pipe oxide red',(.32,.12,.075),.5,.66),mat('Pipe steel gray',(.27,.30,.30),.7,.5),mat('Pipe muted ochre',(.42,.30,.13),.52,.6)]
    def box(name,loc,size,material):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o
    def cylinder(name,a,b,r,material):
        a,b=Vector(a),Vector(b); bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=(b-a).length,location=(a+b)/2); o=bpy.context.object; o.name=name; o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); o.data.materials.append(material); return o
    # I-section columns, transverse beams: authored as three butt-joined solids.
    for fi,x in enumerate((-2.65,0,2.65),1):
        for si,y in enumerate((-1.3,1.3),1):
            n=f'Frame_{fi}_Column_{si}'
            box(f'Footing_{fi}_{si}',(x,y,.18),(.62,.62,.36),concrete)
            box(n+'_Web',(x,y,1.715),(.10,.22,2.71),steel)
            for side,dx in enumerate((-.095,.095),1): box(n+f'_Flange_{side}',(x+dx,y,1.715),(.09,.32,2.71),steel)
        box(f'Frame_{fi}_Beam_Web',(x,0,3.115),(.10,2.92,.25),steel)
        for side,z in enumerate((2.965,3.265),1): box(f'Frame_{fi}_Beam_Flange_{side}',(x,0,z),(.32,2.92,.05),steel)
    # Each retained seat supports a separate radius-matched curved cradle liner.
    # The liner overlaps the seat and slightly intersects the polygonal pipe,
    # avoiding unsupported decorative geometry and gaps at the contact arc.
    def cradle(name,x,y,z,r):
        steps=8; verts=[]; faces=[]
        for xx in (x-.11,x+.11):
            for radius in (r-.002,r+.045):
                for i in range(steps+1):
                    a=-math.pi/4+i*math.pi/(2*steps)
                    verts.append((xx,y+radius*math.sin(a),z-radius*math.cos(a)))
        n=steps+1
        for i in range(steps):
            faces.extend(((i,i+1,2*n+i+1,2*n+i),
                          (n+i,3*n+i,3*n+i+1,n+i+1),
                          (i,n+i,n+i+1,i+1),
                          (2*n+i,2*n+i+1,3*n+i+1,3*n+i)))
        faces.extend(((0,2*n,3*n,n),(steps,n+steps,3*n+steps,2*n+steps)))
        me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(verts,[],faces); me.update()
        o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.data.materials.append(steel)
    for pi,(y,r) in enumerate(zip((-.78,0,.78),(.23,.17,.12)),1):
        z=3.29+.12+r
        for fi,x in enumerate((-2.65,0,2.65),1):
            box(f'Saddle_{fi}_{pi}_Seat',(x,y,3.35),(.22,.40,.12),steel)
            cradle(f'Saddle_{fi}_{pi}_Curved_Liner',x,y,z,r)
        cylinder(f'Pipe_{pi}_Straight',(-3.2,y,z),(3.2,y,z),r,pipes[pi-1])
        for side,x in enumerate((-2.95,2.95),1): cylinder(f'Pipe_{pi}_Flange_{side}',(x-.07,y,z),(x+.07,y,z),r*1.22,steel)
        # Quarter-turn continuously swept in XZ; caps are closed; begin exactly at straight ends.
        for side,sgn in enumerate((-1,1),1):
            R=.37; sides=32; steps=16; verts=[]; faces=[]
            for i in range(steps+1):
                t=(math.pi/2)*i/steps
                cx=sgn*(3.2+R*math.sin(t)); cz=z-R*(1-math.cos(t))
                for j in range(sides):
                    a=2*math.pi*j/sides
                    verts.append((cx+sgn*math.sin(t)*r*math.cos(a),y+r*math.sin(a),cz+math.cos(t)*r*math.cos(a)))
            for i in range(steps):
                for j in range(sides):
                    a=i*sides+j;b=i*sides+(j+1)%sides;faces.append((a,b,b+sides,a+sides))
            faces.append(tuple(reversed(range(sides))));faces.append(tuple(steps*sides+j for j in range(sides)))
            me=bpy.data.meshes.new(f'ElbowMesh_{pi}_{side}');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(f'Pipe_{pi}_Curved_Elbow_{side}_Closed',me);bpy.context.collection.objects.link(o);o.data.materials.append(pipes[pi-1])
    bpy.context.view_layer.update()
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    for o in objs:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
        for f in o.data.polygons:
            n=(o.matrix_world.to_3x3()@f.normal).normalized(); axis=max(range(3),key=lambda a:abs(n[a]))
            for li in f.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv=(p.y,p.z) if axis==0 else ((p.x,p.z) if axis==1 else (p.x,p.y))
    claim(); OUT.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    spec=importlib.util.spec_from_file_location('_basis',ROOT/'ferramentas/loading_dock/check_tangent_basis.py');basis=importlib.util.module_from_spec(spec);spec.loader.exec_module(basis)
    before=basis.check(OUT)
    if before['wrong_t_direction'] or before['degenerate_uv_triangles']: raise ValueError('Invalid tangent direction or UVs: '+str(before))
    if before['wrong_w_sign']:
        if before['wrong_w_sign']!=before['checked_corner_samples']: raise ValueError('Mixed handedness: '+str(before))
        raw=bytearray(OUT.read_bytes());jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);start=28+jl
        for ai in sorted({p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}):
            a=doc['accessors'][ai];v=doc['bufferViews'][a['bufferView']]
            if a['componentType']!=5126 or a['type']!='VEC4':raise ValueError('Unexpected tangent layout')
            off=start+v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',16)
            for i in range(a['count']):
                at=off+i*stride+12;struct.pack_into('<f',raw,at,-struct.unpack_from('<f',raw,at)[0])
        claim();OUT.write_bytes(raw)
    after=basis.check(OUT)
    if any(after[k] for k in ('wrong_t_direction','wrong_w_sign','degenerate_uv_triangles')):raise ValueError(str(after))
    pts=[o.matrix_world@Vector(p) for o in objs for p in o.bound_box]
    print('PIPE_RACK_RESULT '+json.dumps({'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'mesh_objects':len(objs),'triangles':sum(len(o.data.polygons) for o in objs),'bounds_z_up':[[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]],'names':[o.name for o in objs],'basis_before':before,'basis_after':after}))

if __name__=='__main__':main()
