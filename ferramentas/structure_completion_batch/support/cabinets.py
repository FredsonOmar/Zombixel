"""Original static hospital support props, authored locally in Mixar/bpy.
Run: mixar.exe -b --python ferramentas/structure_completion_batch/support/cabinets.py
Blender coordinates: Z-up, front -Y; GLB export Y-up, front +Z.
"""
from pathlib import Path
import json, math

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'assets/environment_3d/structure_completion_batch/support'
OWNER = 'hospital-entrance-nursing-treatment-sequence'


def main():
    import bpy
    from mathutils import Vector
    claim = json.loads((ROOT/'ferramentas/structure_completion_batch/ownership.json').read_text(encoding='utf8'))
    manifest = json.loads((ROOT/'ferramentas/structure_completion_batch/manifest.json').read_text(encoding='utf8'))
    assert claim['owner'] == OWNER and manifest['owner'] == OWNER
    expected = {'cleaning_cabinet':['closed','open'], 'wall_extinguisher':['present','empty_bracket'], 'staff_locker':['closed']}
    assert all(next(i for i in manifest['items'] if i['id']==k)['states']==v for k,v in expected.items())
    OUT.mkdir(parents=True, exist_ok=True)

    def mat(name, color, metal=0, rough=.65):
        m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color=(*color,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
        return m
    enamel=mat('Warm grey painted metal',(.50,.55,.52),.45)
    dark=mat('Dark hardware',(.055,.068,.067),.35)
    steel=mat('Steel',(.40,.44,.44),.72,.35)
    interior=mat('Cabinet interior',(.34,.39,.36),.32)
    red=mat('Extinguisher red',(.58,.025,.018),.35,.38)
    label=mat('Unmarked label',(.78,.78,.70),0,.8)
    blue=mat('Cleaning bucket blue',(.055,.18,.27),.05,.48)
    mop=mat('Mop fibers',(.57,.55,.47),0,.9)
    wood=mat('Mop shaft',(.36,.25,.14),0,.75)

    def box(name,loc,size,material,bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
        o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.data.materials.append(material)
        if bevel:
            m=o.modifiers.new('edge radius','BEVEL'); m.width=min(bevel,min(size)*.3); m.segments=2
            bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=m.name)
        return o
    def rod(name,a,b,r,material,vertices=16,r2=None):
        a,b=Vector(a),Vector(b); v=b-a
        if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=v.length,location=(a+b)/2)
        else: bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r,radius2=r2,depth=v.length,location=(a+b)/2)
        o=bpy.context.object; o.name=name; o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); o.data.materials.append(material); return o
    def shell(width,depth,height):
        t=.025
        box('Back panel',(0,depth/2-t/2,height/2),(width,t,height),interior)
        for x in (-width/2+t/2,width/2-t/2): box('Cabinet side',(x,0,height/2),(t,depth,height),enamel,.003)
        for z in (t/2,height-t/2): box('Cabinet top or base',(0,0,z),(width-2*t,depth,t),enamel,.003)
    def cleaning(opened):
        w,d,h=.9,.52,1.85; shell(w,d,h)
        box('Shelf above cleaning supplies',(0,0,1.46),(w-.05,d-.045,.025),interior)
        if opened:
            # Each door is rotated around its outer front hinge, leaving a genuine opening.
            for s in (-1,1):
                angle=s*math.radians(105); hinge=Vector((s*w/2,-d/2,0)); inward=Vector((-s,0,0))
                direction=Vector((math.cos(angle)*inward.x,math.sin(angle)*inward.x,0))
                center=hinge+direction*(w/4); door=box('Open hinged door', (center.x,center.y,h/2), (w/2-.008,.025,h-.035),enamel,.004)
                door.rotation_euler.z=math.atan2(direction.y,direction.x)
                tip=hinge+direction*(w/2-.065)
                box('Open door grip',(tip.x,tip.y,1.03),(.028,.04,.11),dark,.005)
            # Hollow tapered bucket: bottom plus open ring wall built as a mesh.
            n=32; verts=[]; faces=[]; cx,cy=-.20,-.015
            for z,r in ((.025,.13),(.30,.16),(.30,.145),(.045,.115)):
                for i in range(n):
                    a=math.tau*i/n; verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
            for j in range(3):
                for i in range(n): faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
            # Close both sides of the bucket floor, leaving the mouth open.
            faces.append(tuple(reversed(range(n))))
            faces.append(tuple(range(3*n,4*n)))
            mesh=bpy.data.meshes.new('Hollow bucket mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
            ob=bpy.data.objects.new('Open bucket',mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(blue)
            # Bucket bail visible above the rim.
            points=[(cx+.16*math.cos(math.pi*i/12),cy,.27+.15*math.sin(math.pi*i/12)) for i in range(13)]
            for a,b in zip(points,points[1:]): rod('Bucket bail',a,b,.006,steel,10)
            rod('Mop handle',(.16,.02,.20),(.27,.08,1.39),.018,wood)
            for i in range(9):
                a=math.tau*i/9
                rod('Mop strands',(.16,.02,.20),(.16+.10*math.cos(a),.02+.10*math.sin(a),.030),.015,mop,10)
        else:
            for s in (-1,1):
                box('Closed door',(s*w/4,-d/2-.016,h/2),(w/2-.012,.028,h-.035),enamel,.004)
                box('Door grip',(s*.065,-d/2-.04,1.03),(.035,.025,.12),dark,.005)
                for z in (.20,1.65): rod('Door hinge',(s*(w/2-.012),-d/2-.032,z-.04),(s*(w/2-.012),-d/2-.032,z+.04),.012,steel,12)
    def extinguisher(present):
        # Origin at mounting plate bottom, back of plate at Y=0, front -Y.
        box('Wall mounting plate',(0,-.012,.35),(.16,.024,.70),dark,.006)
        for z in (.07,.63): rod('Mount bolt',(0,-.027,z),(0,-.045,z),.012,steel,12)
        box('Bracket bottom shelf',(0,-.115,.07),(.22,.21,.025),steel,.005)
        for s in (-1,1):
            box('Bracket side support',(s*.10,-.105,.135),(.025,.19,.13),steel,.005)
            box('Bracket retaining arm',(s*.088,-.08,.42),(.022,.14,.025),steel,.004)
        if present:
            rod('Cylinder body',(0,-.13,.095),(0,-.13,.58),.095,red,32)
            rod('Cylinder shoulder',(0,-.13,.58),(0,-.13,.64),.095,red,32,.035)
            rod('Neck',(0,-.13,.64),(0,-.13,.69),.027,steel)
            box('Valve',(0,-.13,.70),(.10,.055,.035),steel,.005)
            box('Squeeze lever',(0,-.13,.735),(.16,.025,.014),dark,.003)
            box('Carry handle',(0,-.13,.765),(.13,.025,.014),steel,.003)
            box('Blank label',(0,-.226,.37),(.12,.004,.15),label)
            for a,b in zip([( .05,-.13,.70),(.13,-.13,.66),(.14,-.13,.48)],[(.13,-.13,.66),(.14,-.13,.48),(.105,-.13,.43)]): rod('Hose',a,b,.009,dark,12)
    def locker():
        w,d,h=.9,.50,1.82; shell(w,d,h)
        box('Locker center divider',(0,0,h/2),(.025,d,h-.05),enamel)
        for s in (-1,1):
            x=s*w/4
            # Build around the ventilation apertures, rather than painting black
            # rectangles onto an otherwise solid door. The gaps pass through it.
            door_w=w/2-.016; slit_w=.22; slit_h=.009
            bottom,top=.02,h-.02
            vents=(.25,.30,.35,1.47,1.52,1.57)
            edge=(door_w-slit_w)/2
            for side in (-1,1):
                box('Locker door stile',(x+side*(slit_w/2+edge/2),-d/2-.016,h/2),(edge,.028,top-bottom),enamel)
            last=bottom
            for z in vents:
                low,high=z-slit_h/2,z+slit_h/2
                box('Locker door vent rail',(x,-d/2-.016,(last+low)/2),(slit_w,.028,low-last),enamel)
                last=high
            box('Locker door upper rail',(x,-d/2-.016,(last+top)/2),(slit_w,.028,top-last),enamel)
            box('Locker recessed latch',(x+s*.14,-d/2-.036,1.0),(.047,.014,.11),dark,.003)
            box('Blank nameplate',(x,-d/2-.034,1.69),(.16,.009,.045),steel,.002)
        for x in (-.36,.36): box('Locker foot',(x,0,-.035),(.09,.38,.07),dark,.004)
    def correct_exported_handedness(path):
        # The actual GLB is checked against its UV derivatives first. Only a
        # uniformly reversed primitive is corrected; mixed or invalid bases fail.
        import struct
        b=bytearray(path.read_bytes()); length=struct.unpack_from('<I',b,12)[0]
        g=json.loads(b[20:20+length]); base=20+length+8
        def accessor(i):
            a=g['accessors'][i]; view=g['bufferViews'][a['bufferView']]
            fmt={5126:'f',5125:'I',5123:'H',5121:'B'}[a['componentType']]
            count={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
            size=struct.calcsize('<'+fmt*count); stride=view.get('byteStride',size)
            start=base+view.get('byteOffset',0)+a.get('byteOffset',0)
            return [struct.unpack_from('<'+fmt*count,b,start+j*stride) for j in range(a['count'])],start,stride
        for mesh in g['meshes']:
            for primitive in mesh['primitives']:
                a=primitive['attributes']; pos,_,_=accessor(a['POSITION']); uv,_,_=accessor(a['TEXCOORD_0'])
                normals,_,_=accessor(a['NORMAL']); tangents,start,stride=accessor(a['TANGENT']); indices,_,_=accessor(primitive['indices'])
                indices=[v[0] for v in indices]; signs=set()
                for k in range(0,len(indices),3):
                    ids=indices[k:k+3]; p=[Vector(pos[i]) for i in ids]; u=[Vector(uv[i]) for i in ids]
                    e1,e2=p[1]-p[0],p[2]-p[0]; d1,d2=u[1]-u[0],u[2]-u[0]; det=d1.x*d2.y-d1.y*d2.x
                    if abs(det)<1e-12 or e1.cross(e2).length<1e-12: raise ValueError('Degenerate geometry or UV in '+str(path))
                    tangent=((e1*d2.y-e2*d1.y)/det).normalized(); bitangent=((-e1*d2.x+e2*d1.x)/det).normalized()
                    for i in ids:
                        n=Vector(normals[i]); t=Vector(tangents[i][:3]); w=tangents[i][3]
                        if abs(n.length-1)>1e-3 or abs(t.length-1)>1e-3 or abs(n.dot(t))>1e-3 or tangent.dot(t)<.999:
                            raise ValueError('Invalid tangent direction in '+str(path))
                        hand=n.cross(t).dot(bitangent)*w
                        if abs(hand)<.999: raise ValueError('Invalid handedness in '+str(path))
                        signs.add(1 if hand>0 else -1)
                if signs=={-1}:
                    for i,t in enumerate(tangents): struct.pack_into('<f',b,start+i*stride+12,-t[3])
                elif signs!={1}: raise ValueError('Mixed handedness in '+str(path))
        path.write_bytes(b)
    def finish(name):
        meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
        # Triangulate first, then map each triangle to its own orthonormal local basis.
        # This makes all UV determinants nonzero, even on curved/rotated faces.
        for o in meshes:
            bpy.context.view_layer.objects.active=o
            mod=o.modifiers.new('Triangulate before UV', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier=mod.name)
            uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
            for face in o.data.polygons:
                ls=list(face.loop_indices); p=[o.data.vertices[o.data.loops[i].vertex_index].co.copy() for i in ls]
                axis=(p[1]-p[0]).normalized(); n=(p[1]-p[0]).cross(p[2]-p[0]).normalized(); other=n.cross(axis)
                for i,pt in zip(ls,p): uv.data[i].uv=((pt-p[0]).dot(axis),(pt-p[0]).dot(other))
        bpy.ops.object.select_all(action='SELECT')
        path=OUT/(name+'.glb')
        bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_tangents=True,export_apply=True)
        correct_exported_handedness(path)
        print('BUILT',name,'meshes',len(meshes),'triangles',sum(len(o.data.polygons) for o in meshes),flush=True)
    # The completed support group owns all five cabinet/extinguisher exports.
    for family in expected:
        states=expected[family]
        for state in states:
            bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
            if family=='cleaning_cabinet': cleaning(state=='open')
            elif family=='wall_extinguisher': extinguisher(state=='present')
            else: locker()
            finish(family+'_'+state)

if __name__=='__main__': main()
