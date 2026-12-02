"""Original semicylindrical metal shelter; Mixar/bpy art, not GUI/CAD.
Safe import. Each fresh build writes a separate staging directory.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import struct
import sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/arched-metal-shelter';OWNER='bus-guardhouse-dock-gantry-sequence'


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    claim=json.loads((HERE/'ownership.json').read_text())
    if claim['owner']!=OWNER or claim['asset_id']!='arched_metal_shelter' or claim['status'] not in ('reserved','delivered_pending_visual_review'):raise ValueError('Foreign/released claim')
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    name=args[0] if args else 'round-a'
    if name not in ('round-a','round-b'):raise ValueError('Expected explicit build round')
    model=OUT/name/'abrigo_metalico_curvo.glb';model.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    records={a['asset_id']:a for a in json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))['assets']};sources=[]
    def material(name,color,metal=0,rough=.7,source=None):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1);s=m.node_tree.nodes.get('Principled BSDF');s.inputs['Base Color'].default_value=(*color,1);s.inputs['Metallic'].default_value=metal;s.inputs['Roughness'].default_value=rough
        if source:
            for role,slot in [('diffuse','Base Color'),('roughness','Roughness'),('normal_opengl',None)]:
                r=records[source]['maps'][role];p=ROOT/r['path'];h=hashlib.sha256(p.read_bytes()).hexdigest()
                if h!=r['sha256']:raise ValueError('PBR source changed')
                sources.append({'path':r['path'],'sha256':h,'role':role,'license':records[source]['license'],'authors':records[source]['authors'],'asset_page':records[source]['asset_page']})
                t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(p),check_existing=True);t.image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
                if slot:m.node_tree.links.new(t.outputs['Color'],s.inputs[slot])
                else:
                    n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.24;m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],s.inputs['Normal'])
        return m
    concrete=material('Concreto fundação PBR',(.44,.46,.43),source='concrete_floor_worn_001')
    metal=material('Chapa pintada azul cinza',(.17,.23,.25),.62,.63)
    trim=material('Reforços grafite',(.055,.08,.085),.7,.6)
    zinc=material('Ferragens zincadas',(.33,.37,.36),.8,.43)
    dark=material('Sombra grelha',(.018,.025,.025),.15,.9)
    glass=material('Vidro fosco fumê',(.11,.18,.19),.1,.25);glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.4
    def box(name,loc,size,mat,bevel=.008):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
        if bevel and max(size)/min(size)<80:
            m=o.modifiers.new('Chanfro físico discreto','BEVEL');m.width=min(bevel,min(size)*.18);m.segments=2;bpy.ops.object.modifier_apply(modifier=m.name)
        return o
    def mesh(name,verts,faces,mat):
        data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update();o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.data.materials.append(mat);return o
    def rod(name,a,b,r,mat):
        a,b=Vector(a),Vector(b);bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=(b-a).length,location=(a+b)/2);o=bpy.context.object;o.name=name;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);return o
    box('Fundação contínua',(0,0,.11),(6.38,10.35,.22),concrete,.02)
    # A thick corrugated semicylinder, with an actual inner surface and end rims.
    na,ny=80,120;verts=[];faces=[]
    def vi(layer,j,i):return layer*(ny+1)*(na+1)+j*(na+1)+i
    for layer in range(2):
        for j in range(ny+1):
            y=-4.96+9.92*j/ny;corr=.013*math.cos(j*math.pi/2)
            for i in range(na+1):
                a=math.pi*i/na;r=3+corr-layer*.045;verts.append((r*math.cos(a),y,.22+r*math.sin(a)))
    for j in range(ny):
        for i in range(na):
            for layer in range(2):faces.append((vi(layer,j,i),vi(layer,j+1,i),vi(layer,j+1,i+1),vi(layer,j,i+1)))
    for j in (0,ny):
        for i in range(na):faces.append((vi(0,j,i),vi(0,j,i+1),vi(1,j,i+1),vi(1,j,i)))
    for i in (0,na):
        for j in range(ny):faces.append((vi(0,j,i),vi(1,j,i),vi(1,j+1,i),vi(0,j+1,i)))
    mesh('Casco curvo ondulado',verts,faces,metal)
    # Separate thick arch strips, slightly penetrating the supported shell.
    def arch(name,y,radial,width):
        vertices=[];faces=[];n=64
        for i in range(n+1):
            a=math.pi*i/n
            for r,yy in [(radial-.045,y-width/2),(radial+.035,y-width/2),(radial-.045,y+width/2),(radial+.035,y+width/2)]:vertices.append((r*math.cos(a),yy,.22+r*math.sin(a)))
        for i in range(n):
            a,b=i*4,(i+1)*4
            faces.extend([(a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a,a+2,b+2,b),(a+1,b+1,b+3,a+3)])
        faces.extend([(0,1,3,2),(4*n,4*n+2,4*n+3,4*n+1)])
        return mesh(name,vertices,faces,trim)
    for y in (-4.96,-3.7,-2.45,-1.2,0,1.2,2.45,3.7,4.96):arch('Arco reforço',y,3.025,.065)
    # End closures follow the actual polygonal arch, split around openings.
    radius=2.955
    def roofheight(x):
        theta=math.acos(max(-1,min(1,x/radius)));i=min(na-1,int(theta/math.pi*na));a0=i*math.pi/na;a1=(i+1)*math.pi/na;x0=radius*math.cos(a0);x1=radius*math.cos(a1);z0=.22+radius*math.sin(a0);z1=.22+radius*math.sin(a1);return z0+(z1-z0)*(x-x0)/(x1-x0)
    def endwall(label,y,hole):
        l,r,z0,z1=hole
        xs=sorted(set([radius*math.cos(i*math.pi/na) for i in range(na+1)]+[l,r]))
        for a,b in zip(xs,xs[1:]):
            za,zb=roofheight(a),roofheight(b)
            intervals=[(.22,z0),(z1,None)] if l<(a+b)/2<r else [(.22,None)]
            for bottom,top in intervals:
                if top is not None and top<=bottom:continue
                ta,tb=(za,zb) if top is None else (min(top,za),min(top,zb))
                if max(ta,tb)-bottom<1e-5:continue
                # End cells taper to zero at one side: use a triangle prism,
                # not an omitted wedge or degenerate four-corner solid.
                profile=[]
                for p in [(a,bottom),(b,bottom),(b,tb),(a,ta)]:
                    if not profile or sum((p[i]-profile[-1][i])**2 for i in (0,1))>1e-12:profile.append(p)
                if sum((profile[-1][i]-profile[0][i])**2 for i in (0,1))<1e-12:profile.pop()
                n=len(profile);v=[(x,yy,z) for yy in (y-.055,y+.055) for x,z in profile]
                f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
                mesh(label,v,f,metal)
    endwall('Fechamento frontal',-4.79,(-1.2,1.2,.22,2.50))
    endwall('Fechamento traseiro',4.79,(-.85,.85,1.15,1.95))
    # Jambs butt into header instead of intersecting each other at the corners.
    for x in (-1.17,1.17):box('Batente portão',(x,-4.855,1.33),(.06,.11,2.22),trim,.003)
    box('Verga portão',(0,-4.855,2.47),(2.4,.11,.06),trim,.003)
    for x in (-.585,.585):
        box('Folha portão',(x,-4.82,1.345),(1.10,.055,2.19),metal,.008)
        for dx in (-.49,.49):box('Perfil folha',(x+dx,-4.865,1.345),(.055,.025,2.08),trim,.003)
        for z in (.33,2.35):box('Travessa folha',(x,-4.865,z),(.925,.025,.055),trim,.003)
        for z in (.38,.72,1.06,1.4,1.74,2.08):box('Nervura folha',(x,-4.86,z),(1.0,.018,.028),zinc,.002)
        for z in (.55,2.12):rod('Dobradiça',(x+(-.55 if x<0 else .55),-4.90,z-.06),(x+(-.55 if x<0 else .55),-4.90,z+.06),.026,zinc)
    for x in (-.10,.10):
        for z in (1.16,1.38):rod('Suporte puxador',(x,-4.88,z),(x,-4.94,z),.016,zinc)
        rod('Puxador',(x,-4.94,1.16),(x,-4.94,1.38),.019,zinc)
    box('Soleira',(0,-4.82,.235),(2.4,.22,.03),zinc,0)
    # Rear opening, glazing and ventilation have different roles and materials.
    for z in (1.175,1.925):box('Travessa janela',(0,4.855,z),(1.7,.08,.05),trim,.002)
    for x in (-.825,.825):box('Montante janela',(x,4.855,1.55),(.05,.08,.70),trim,.002)
    box('Janela traseira',(0,4.815,1.55),(1.60,.014,.70),glass,0)
    for x in (-.4,0,.4):box('Divisão janela',(x,4.86,1.55),(.025,.04,.70),trim,.002)
    box('Rebaixo ventilação',(0,4.86,2.33),(1.05,.025,.25),dark,.004)
    for z in (2.235,2.295,2.355,2.415):box('Lâmina ventilação',(0,4.90,z),(1.02,.08,.025),zinc,.002)
    # Foot anchoring clips at the edge of each arch.
    for y in (-4.8,-3.6,-2.4,-1.2,0,1.2,2.4,3.6,4.8):
        for x in (-3.02,3.02):
            box('Chapa ancoragem',(x,y,.245),(.22,.23,.05),zinc,.004)
            for dy in (-.07,.07):rod('Chumbador',(x+(-.04 if x<0 else .04),y+dy,.27),(x+(-.04 if x<0 else .04),y+dy,.30),.018,zinc)
    # No free-standing stairs or duplicated other-chat modules.
    bpy.context.view_layer.update()
    for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap');tile=2 if o.active_material==concrete else 1
        for f in o.data.polygons:
            n=(o.matrix_world.to_3x3()@f.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
            for li in f.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(p.y/tile,p.z/tile) if axis==0 else ((p.x/tile,p.z/tile) if axis==1 else (p.x/tile,p.y/tile))
    bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    spec=importlib.util.spec_from_file_location('_shelter_basis',ROOT/'ferramentas/loading_dock/check_tangent_basis.py');basis=importlib.util.module_from_spec(spec);spec.loader.exec_module(basis);before=basis.check(model)
    if before['wrong_t_direction'] or before['degenerate_uv_triangles']:raise ValueError('UV/source geometry invalid')
    fixed=0
    if before['wrong_w_sign']:
        if before['wrong_w_sign']!=before['checked_corner_samples']:raise ValueError('Mixed tangent W defect')
        raw=bytearray(model.read_bytes());jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binstart=28+jl
        for ai in sorted({p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}):
            a=doc['accessors'][ai];v=doc['bufferViews'][a['bufferView']]
            if a['componentType']!=5126 or a['type']!='VEC4':raise ValueError('Unsupported tangent packing')
            start=binstart+v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',16)
            for i in range(a['count']):at=start+i*stride+12;value=struct.unpack_from('<f',raw,at)[0];struct.pack_into('<f',raw,at,-value)
            fixed+=1
        model.write_bytes(raw)
    after=basis.check(model)
    if any(after[k] for k in ('wrong_t_direction','wrong_w_sign','degenerate_uv_triangles')):raise ValueError('Final tangent basis invalid')
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];meta={'id':'arched_metal_shelter','owner':OWNER,'label':'Abrigo metálico semicilíndrico','sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(f.vertices)-2 for o in objs for f in o.data.polygons),'materials':len({o.active_material.name for o in objs}),'sources':sources,'method':'geometria original por script local Mixar/bpy','scope':'exterior estático; sem interior explorável, portas animadas ou gameplay','visual_approval':False,'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'tangent_basis':{'before':before,'after':after,'corrected_accessors':fixed}}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('ARCHED_SHELTER',json.dumps({k:meta[k] for k in ('sha256','meshes','triangles','materials')},ensure_ascii=False))


if __name__=='__main__':main()
