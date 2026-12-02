"""Original stand-alone covered loading platform. Import-safe Mixar/bpy art."""
from pathlib import Path
import hashlib
import json
import math
import struct
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/loading_dock/plataforma_carga.glb'
OWNER='bus-shelter-guardhouse-sequence'


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    claim=json.loads((Path(__file__).parent/'ownership.json').read_text())
    if claim['owner']!=OWNER or claim['asset_id']!='loading_dock':
        raise ValueError('Production ownership changed')
    MODEL.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    provenance=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
    records={a['asset_id']:a for a in provenance['assets']}
    sources={}

    def material(name,color,metal=0,rough=.75,source=None):
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        mat.diffuse_color=(*color,1)
        shader=mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=(*color,1)
        shader.inputs['Metallic'].default_value=metal
        shader.inputs['Roughness'].default_value=rough
        if source:
            for role,slot in [('diffuse','Base Color'),('roughness','Roughness'),('normal_opengl',None)]:
                rec=records[source]['maps'][role]
                path=ROOT/rec['path']
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                if digest!=rec['sha256']:
                    raise ValueError('Material source changed: '+str(path))
                sources[rec['path']]={'path':rec['path'],'sha256':digest,'role':role,'license':records[source]['license'],'authors':records[source]['authors'],'asset_page':records[source]['asset_page']}
                node=mat.node_tree.nodes.new('ShaderNodeTexImage')
                node.image=bpy.data.images.load(str(path),check_existing=True)
                node.image.colorspace_settings.name='sRGB' if role=='diffuse' else 'Non-Color'
                if slot:
                    mat.node_tree.links.new(node.outputs['Color'],shader.inputs[slot])
                else:
                    normal=mat.node_tree.nodes.new('ShaderNodeNormalMap')
                    normal.inputs['Strength'].default_value=.28
                    mat.node_tree.links.new(node.outputs['Color'],normal.inputs['Color'])
                    mat.node_tree.links.new(normal.outputs['Normal'],shader.inputs['Normal'])
        return mat

    concrete=material('Concreto industrial PBR',(.45,.46,.44),source='concrete_floor_worn_001')
    steel=material('Estrutura aço verde escuro',(.07,.115,.10),.65,.6)
    roof=material('Chapa galvanizada fosca',(.32,.36,.35),.72,.62)
    bolt=material('Fixadores zincados',(.42,.44,.41),.8,.4)
    rubber=material('Defensa de borracha',(.022,.026,.024),0,.91)
    yellow=material('Pintura ocre de borda',(.54,.34,.055),.05,.8)

    def box(name,loc,size,mat,bevel=.008):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
        obj=bpy.context.object
        obj.name=name
        obj.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        obj.data.materials.append(mat)
        # Very long thin trim produces tiny bevel slivers whose UVs collapse
        # at glTF float precision; keep these profiles explicitly square.
        if bevel and max(size)/min(size)<100:
            mod=obj.modifiers.new('Aresta chanfrada discreta','BEVEL')
            mod.width=min(bevel,min(size)*.2)
            mod.segments=2
            bpy.ops.object.modifier_apply(modifier=mod.name)
        return obj

    def beam(name,a,b,width,depth,mat):
        a,b=Vector(a),Vector(b)
        obj=box(name,(a+b)/2,(width,depth,(b-a).length),mat,.003)
        obj.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        return obj

    def rod(name,a,b,radius,mat):
        a,b=Vector(a),Vector(b)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=radius,depth=(b-a).length,location=(a+b)/2)
        obj=bpy.context.object
        obj.name=name
        obj.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        obj.data.materials.append(mat)
        return obj

    # Solid platform: no hidden gap below the floor. Full metre is an art proposal.
    box('Plataforma concreto',(0,0,.5),(8.4,5.2,1),concrete,.025)
    for x in (-2.8,0,2.8):
        box('Defensa carga',(x,-2.685,.59),(.28,.17,.65),rubber,.025)
        for z in (.39,.79):
            rod('Parafuso defensa',(x,-2.79,z),(x,-2.775,z),.025,bolt)
    # Edge paint is thin applied geometry, not a second floating ledge.
    for i in range(16):
        x=-3.95+i*.5
        box('Faixa alerta borda',(x,-2.607,.95),(.28,.014,.09),yellow,.001)
    # Columns and footplates; front edge remains open for vehicle loading.
    for x in (-3.65,3.65):
        for y in (-2.15,2.15):
            top=4.45+.07*y
            box('Coluna estrutural',(x,y,(1+top)/2),(.16,.16,top-1),steel,.008)
            box('Chapa base coluna',(x,y,1.025),(.38,.38,.05),bolt,.006)
            for dx in (-.125,.125):
                for dy in (-.125,.125):
                    rod('Chumbador coluna',(x+dx,y+dy,1.05),(x+dx,y+dy,1.08),.023,bolt)
    # Two longitudinal edge girders; roof is high at rear and low at front.
    for y in (-2.15,2.15):
        box('Viga longitudinal',(0,y,4.41+.07*y),(7.6,.18,.22),steel,.006)
    # Two sloped end trusses, with solid web braces contacting their chords.
    for x in (-3.65,3.65):
        beam('Banzo inferior',(x,-2.35,4.10),(x,2.35,4.10),.09,.09,steel)
        beam('Banzo superior',(x,-2.55,4.49+.07*-2.55),(x,2.55,4.49+.07*2.55),.10,.10,steel)
        points=[-2.15,-1.075,0,1.075,2.15]
        for i,y in enumerate(points):
            top=4.49+.07*y
            beam('Montante treliça',(x,y,4.10),(x,y,top),.055,.055,steel)
            if i<len(points)-1:
                y2=points[i+1]
                a=(x,y,4.10) if i%2==0 else (x,y,top)
                b=(x,y2,4.49+.07*y2) if i%2==0 else (x,y2,4.10)
                beam('Diagonal treliça',a,b,.055,.055,steel)
    # Roof purlins bridge across trusses and support the corrugated sheet.
    for y in (-2.6,-1.3,0,1.3,2.6):
        box('Terça cobertura',(0,y,4.55+.07*y),(8.9,.08,.10),steel,.004)
    # Braces on back and left; do not cross pedestrian staircase or loading front.
    for x in (-3.65,3.65):
        beam('Mão francesa',(x,-2.15,3.67),(x,-1.48,4.38),.07,.07,steel)
        beam('Mão francesa',(x,2.15,3.88),(x,1.48,4.50),.07,.07,steel)
    beam('Contraventamento traseiro',(-3.65,2.15,1.30),(3.65,2.15,4.30),.045,.045,steel)
    beam('Contraventamento traseiro',(-3.65,2.15,4.30),(3.65,2.15,1.30),.045,.045,steel)
    # Closed continuous roof; actual shallow corrugation rather than painted lines.
    verts=[]
    faces=[]
    count=240
    for i in range(count+1):
        x=-4.55+9.1*i/count
        corr=.018*math.cos(i*math.pi/3)
        for y,zoffset in [(-2.9,0),(2.9,0),(-2.9,-.022),(2.9,-.022)]:
            verts.append((x,y,4.63+.07*y+corr+zoffset))
    for i in range(count):
        a,b=4*i,4*(i+1)
        faces.extend([(a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a,a+2,b+2,b),(a+1,b+1,b+3,a+3)])
    faces.extend([(0,1,3,2),(4*count,4*count+2,4*count+3,4*count+1)])
    mesh=bpy.data.meshes.new('Chapa ondulada espessa')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new('Cobertura ondulada',mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(roof)
    # Flashing along the two sloped side edges.
    for x in (-4.55,4.55):
        beam('Rufo lateral',(x,-2.91,4.59+.07*-2.91),(x,2.91,4.59+.07*2.91),.055,.075,roof)
    box('Rufo traseiro',(0,2.91,4.81),(9.13,.04,.12),roof,.004)
    # Gutter open U-section at the low front eave; downpipe outside left edge.
    for y in (-2.95,-3.12):
        box('Parede calha',(0,y,4.38),(9.16,.025,.15),steel,.003)
    box('Fundo calha',(0,-3.035,4.315),(9.16,.17,.025),steel,.003)
    rod('Coletor pluvial',(-4.38,-3.04,4.33),(-4.38,-2.8,4.05),.045,steel)
    rod('Tubo pluvial',(-4.38,-2.8,4.07),(-4.38,-2.8,.19),.045,steel)
    rod('Saída pluvial',(-4.38,-2.8,.19),(-4.38,-3.03,.10),.045,steel)
    # Stair goes down to the right, with six full supporting risers, no floating plates.
    for i in range(6):
        height=(6-i)/6
        box('Degrau maciço', (4.2+.35*(i+.5),0,height/2),(.35,1.30,height),concrete,0)
        box('Friso antiderrapante',(4.2+.35*(i+1)-.04,0,height+.006),(.055,1.20,.012),rubber,.001)
    # Back and left guardrails; right side split to leave the stair entrance clear.
    def railing(name,a,b):
        a,b=Vector(a),Vector(b)
        distance=(b-a).length
        steps=max(1,math.ceil(distance/1.5))
        for i in range(steps+1):
            p=a+(b-a)*i/steps
            rod(name+' poste',(p.x,p.y,1),(p.x,p.y,2.08),.026,steel)
            box(name+' base',(p.x,p.y,1.015),(.14,.14,.03),bolt,.003)
        for z in (1.55,2.08):
            rod(name+' travessa',(a.x,a.y,z),(b.x,b.y,z),.024,steel)
        beam(name+' rodapé',(a.x,a.y,1.1),(b.x,b.y,1.1),.14,.025,steel)
    railing('Guarda traseiro',(-4.05,2.45,0),(4.05,2.45,0))
    railing('Guarda esquerdo',(-4.05,-2.35,0),(-4.05,2.45,0))
    railing('Guarda direito fundo',(4.05,.75,0),(4.05,2.45,0))
    railing('Guarda direito frente',(4.05,-2.35,0),(4.05,-.75,0))
    # Stair handrails connect the platform to full-height posts on lower treads.
    for y in (-.64,.64):
        for x,z in [(4.28,1),(5.30,.50),(6.18,1/6)]:
            rod('Poste corrimão escada',(x,y,z),(x,y,z+.95),.026,steel)
        rod('Corrimão escada',(4.28,y,1.95),(6.18,y,1/6+.95),.028,steel)
        rod('Travessa escada',(4.28,y,1.48),(6.18,y,1/6+.48),.022,steel)
    bpy.context.view_layer.update()
    for obj in [o for o in bpy.context.scene.objects if o.type=='MESH']:
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name='UVMap')
        scale=2.0 if obj.active_material==concrete else 1.0
        for face in obj.data.polygons:
            n=(obj.matrix_world.to_3x3()@face.normal).normalized()
            for index in face.loop_indices:
                p=obj.matrix_world@obj.data.vertices[obj.data.loops[index].vertex_index].co
                uv.data[index].uv=(p.x/scale,p.y/scale) if abs(n.z)>.6 else ((p.x/scale,p.z/scale) if abs(n.y)>.6 else (p.y/scale,p.z/scale))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(MODEL),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    spec=importlib.util.spec_from_file_location('_dock_basis_verify',Path(__file__).parent/'check_tangent_basis.py')
    basis=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(basis)
    original_basis=basis.check(MODEL)
    if original_basis['wrong_t_direction'] or original_basis['degenerate_uv_triangles']:
        raise ValueError('Geometry/UV basis must be repaired before handedness')
    fixed_accessors=0
    if original_basis['wrong_w_sign']:
        if original_basis['wrong_w_sign']!=original_basis['checked_corner_samples']:
            raise ValueError('Mixed handedness error; do not apply a global correction')
        raw=bytearray(MODEL.read_bytes())
        jl=struct.unpack_from('<I',raw,12)[0]
        doc=json.loads(raw[20:20+jl])
        binary_offset=20+jl+8
        tangent_ids={p['attributes']['TANGENT'] for m in doc['meshes'] for p in m['primitives']}
        for ai in sorted(tangent_ids):
            acc=doc['accessors'][ai]
            if acc['componentType']!=5126 or acc['type']!='VEC4':
                raise ValueError('Unexpected tangent packing')
            view=doc['bufferViews'][acc['bufferView']]
            start=binary_offset+view.get('byteOffset',0)+acc.get('byteOffset',0)
            stride=view.get('byteStride',16)
            for index in range(acc['count']):
                offset=start+index*stride+12
                value=struct.unpack_from('<f',raw,offset)[0]
                struct.pack_into('<f',raw,offset,-value)
            fixed_accessors+=1
        MODEL.write_bytes(raw)
    final_basis=basis.check(MODEL)
    if final_basis['wrong_t_direction'] or final_basis['wrong_w_sign'] or final_basis['degenerate_uv_triangles']:
        raise ValueError('Final tangent/UV basis is invalid')
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    points=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box]
    meta={'id':'loading_dock','owner':OWNER,'label':'Plataforma de carga coberta','sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(len(f.vertices)-2 for o in objects for f in o.data.polygons),'bounds_z_up':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'sources':list(sources.values()),'method':'geometria original local por script Mixar/bpy','scope':'exterior visual sem colisão, logística, navegação ou integração','dimensions_note':'metros artísticos propostos; sem certificação estrutural','visual_approval':False}
    meta['tangent_basis']={'before':original_basis,'after':final_basis,'corrected_w_accessors':fixed_accessors}
    MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('LOADING_DOCK_META',json.dumps(meta,ensure_ascii=False))


if __name__=='__main__':
    main()
