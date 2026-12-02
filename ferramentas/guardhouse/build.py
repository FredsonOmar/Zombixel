"""Original guardhouse exterior; script-authored Mixar/bpy, not GUI modeling.
Import-safe. Dimensions are artistic metres, not construction specifications.
"""
from pathlib import Path
import hashlib
import json
import struct
ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT/'assets/environment_3d/guardhouse/guarita.glb'


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    provenance = json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
    records = {entry['asset_id']: entry for entry in provenance['assets']}
    sources = {}
    tint_factors = {}

    def material(name, color, metallic=0, roughness=.75, source=None, tint=None):
        if tint:
            tint_factors[name] = [*tint, 1]
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.diffuse_color = (*color, 1)
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = (*color, 1)
        shader.inputs['Metallic'].default_value = metallic
        shader.inputs['Roughness'].default_value = roughness
        if source:
            for role, slot in [('diffuse','Base Color'),('roughness','Roughness'),('normal_opengl',None)]:
                rec = records[source]['maps'][role]
                path = ROOT/rec['path']
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if digest != rec['sha256']:
                    raise ValueError('PBR hash differs from provenance: '+str(path))
                sources[rec['path']] = {'path': rec['path'], 'sha256': digest, 'role': role, 'license': records[source]['license'], 'asset_page': records[source]['asset_page'], 'authors': records[source]['authors']}
                tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image = bpy.data.images.load(str(path), check_existing=True)
                tex.image.colorspace_settings.name = 'sRGB' if role=='diffuse' else 'Non-Color'
                if role=='normal_opengl':
                    normal = mat.node_tree.nodes.new('ShaderNodeNormalMap')
                    normal.inputs['Strength'].default_value = .23
                    mat.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color'])
                    mat.node_tree.links.new(normal.outputs['Normal'],shader.inputs['Normal'])
                elif role=='diffuse' and tint:
                    multiply = mat.node_tree.nodes.new('ShaderNodeMixRGB')
                    multiply.blend_type = 'MULTIPLY'
                    multiply.inputs[0].default_value = 1
                    multiply.inputs[2].default_value = (*tint,1)
                    mat.node_tree.links.new(tex.outputs['Color'],multiply.inputs[1])
                    mat.node_tree.links.new(multiply.outputs['Color'],shader.inputs[slot])
                else:
                    mat.node_tree.links.new(tex.outputs['Color'],shader.inputs[slot])
        return mat

    concrete = material('Concreto de implantação PBR',(.48,.48,.46),source='concrete_floor_worn_001')
    plaster = material('Reboco pintado marfim gasto',(.62,.61,.55),source='white_plaster_02',tint=(.72,.72,.64))
    lower = material('Pintura inferior verde cinza',(.26,.32,.29),source='white_plaster_02',tint=(.25,.34,.29))
    roof = material('Membrana da cobertura',(.14,.16,.15),source='concrete_floor_worn_001',tint=(.28,.30,.29))
    trim = material('Caixilho metálico grafite',(.07,.095,.09),.65,.55)
    galvanized = material('Aço galvanizado',(.35,.38,.36),.8,.42)
    door = material('Porta de serviço pintada',(.19,.25,.22),.45,.7)
    glass = material('Vidro de observação fumê',(.075,.14,.15),.15,.19)
    glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value = .38
    glass.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value = 1.45
    lamp = material('Difusor de luminária apagada',(.66,.67,.60),0,.46)
    dark = material('Borracha e respiros escuros',(.025,.035,.03),0,.92)

    def box(name, loc, size, mat, bevel=.008):
        if any(v<=0 for v in size):
            raise ValueError('Non-positive size: '+name)
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
        ob = bpy.context.object
        ob.name = name
        ob.dimensions = size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        ob.data.materials.append(mat)
        if bevel:
            mod = ob.modifiers.new('Pequeno chanfro físico','BEVEL')
            mod.width = min(bevel,min(size)*.22)
            mod.segments = 2
            bpy.ops.object.modifier_apply(modifier=mod.name)
        return ob

    def rod(name, start, end, radius, mat):
        a,b = Vector(start),Vector(end)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=radius,depth=(b-a).length,location=(a+b)/2)
        ob = bpy.context.object
        ob.name = name
        ob.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()
        ob.data.materials.append(mat)
        return ob

    box('Fundação elevada',(0,0,.14),(3.85,3.35,.28),concrete,.025)
    # Front/back walls own corners; side walls butt against them without overlap.
    # Patch grids split at every opening and the paint boundary; no face spans a void.
    apertures = []
    def wall(name, axis, coordinate, a, b, opening):
        intervals = [a,b]
        heights = [.28,1.1,3.02]
        if opening:
            l,r,z0,z1 = opening
            intervals += [l,r]
            heights += [z0,z1]
            apertures.append({'wall':name,'axis':axis,'coordinate':coordinate,'span':[l,r],'height':[z0,z1]})
        intervals,heights = sorted(set(intervals)),sorted(set(heights))
        for x0,x1 in zip(intervals,intervals[1:]):
            for z0,z1 in zip(heights,heights[1:]):
                if opening and l<(x0+x1)/2<r and opening[2]<(z0+z1)/2<opening[3]:
                    continue
                loc = ((x0+x1)/2,coordinate,(z0+z1)/2) if axis=='X' else (coordinate,(x0+x1)/2,(z0+z1)/2)
                size = (x1-x0,.18,z1-z0) if axis=='X' else (.18,x1-x0,z1-z0)
                box(name,loc,size,lower if z1<=1.1 else plaster,0)
    window_z = (1.36,2.47)
    wall('Parede frontal','X',-1.46,-1.8,1.8,(-1.38,1.38,*window_z))
    wall('Parede lateral esquerda','Y',-1.71,-1.37,1.37,(-.97,.97,*window_z))
    wall('Parede lateral direita','Y',1.71,-1.37,1.37,(-.97,.97,*window_z))
    wall('Parede traseira','X',1.46,-1.8,1.8,(.38,1.35,.28,2.49))
    # Interior shell surfaces only; no explorable or furnished interior promised.
    box('Forro interior',(0,0,2.985),(3.24,2.74,.07),plaster,0)

    def window(name,axis,coordinate,a,b,sign):
        z0,z1 = window_z
        mid=(a+b)/2
        def piece(label,u,z,length,height,depth,offset,mat):
            loc=(u,coordinate+offset,z) if axis=='X' else (coordinate+offset,u,z)
            size=(length,depth,height) if axis=='X' else (depth,length,height)
            return box(name+' '+label,loc,size,mat,.003)
        # Frames within the genuine wall aperture; glazing recessed from outer face.
        for u in (a+.025,b-.025):
            piece('montante',u,(z0+z1)/2,.05,z1-z0,.09,0,trim)
        for z in (z0+.025,z1-.025):
            piece('travessa',mid,z,b-a-.10,.05,.09,0,trim)
        split=(b-a)/3
        for i in (1,2):
            piece('divisão',a+i*split,(z0+z1)/2,.035,z1-z0-.1,.07,0,trim)
        for i in range(3):
            left=a+i*split+.03
            right=a+(i+1)*split-.03
            piece('vidro', (left+right)/2,(z0+z1)/2,right-left,z1-z0-.1,.014,-sign*.015,glass)
        piece('peitoril',mid,z0-.035,b-a+.16,.07,.31,sign*.025,concrete)
        piece('pingadeira',mid,z1+.045,b-a+.18,.045,.26,sign*.035,trim)
    window('Janela frontal','X',-1.49,-1.38,1.38,-1)
    window('Janela esquerda','Y',-1.74,-.97,.97,-1)
    window('Janela direita','Y',1.74,-.97,.97,1)
    # Door leaf and frame entirely within back aperture.
    for x in (.405,1.325):
        box('Batente porta',(x,1.49,1.385),(.05,.12,2.21),trim,.003)
    box('Verga batente',(.865,1.49,2.465),(.87,.12,.05),trim,.003)
    box('Porta fechada',(.865,1.48,1.375),(.855,.055,2.13),door,.009)
    box('Painel inferior porta',(.865,1.516,.79),(.66,.014,.72),trim,.003)
    box('Vidro superior porta',(.865,1.516,1.91),(.55,.012,.67),glass,0)
    box('Espelho maçaneta',(1.15,1.532,1.35),(.045,.025,.18),galvanized,.004)
    rod('Maçaneta porta',(1.15,1.56,1.36),(.99,1.56,1.36),.017,galvanized)
    for z in (.62,2.18):
        rod('Dobradiça',( .445,1.54,z-.06),(.445,1.54,z+.06),.024,galvanized)
    # Two full supporting risers, not floating tread plates.
    box('Degrau inferior',(.865,1.96,.065),(1.45,.77,.13),concrete,.018)
    box('Degrau superior',(.865,1.79,.205),(1.32,.43,.15),concrete,.015)
    # Large roof overhang and metal fascia give the cabin its separate silhouette.
    box('Laje com beiral',(0,0,3.075),(4.32,3.92,.16),concrete,.018)
    box('Membrana superior',(0,0,3.171),(4.22,3.82,.032),roof,.006)
    for y in (-1.95,1.95):
        box('Rufo frontal traseiro',(0,y,3.105),(4.36,.05,.18),trim,.004)
    for x in (-2.155,2.155):
        box('Rufo lateral',(x,0,3.105),(.05,3.85,.18),trim,.004)
    # Low roof hatch and drain; no invented additional floor or tall rooftop mass.
    box('Base respiro cobertura',(-.95,.72,3.25),(.52,.45,.14),trim)
    box('Chapéu respiro',(-.95,.72,3.36),(.65,.58,.08),galvanized)
    box('Canal escoamento',(-1.94,.48,3.20),(.1,1.75,.04),galvanized,.003)
    rod('Coletor superior',(-1.94,1.34,3.19),(-1.86,1.60,2.94),.036,trim)
    rod('Tubo descida',(-1.86,1.60,2.95),(-1.86,1.60,.34),.036,trim)
    rod('Saída tubo',(-1.86,1.60,.34),(-1.86,1.83,.18),.036,trim)
    for z in (.65,2.35):
        box('Abraçadeira tubo',(-1.86,1.60,z),(.10,.10,.035),galvanized,.004)
        box('Apoio tubo',(-1.81,1.55,z),(.15,.09,.03),trim,.003)
    # Rear service box and louver; no text, logos, invented labels or UI.
    box('Quadro serviço',(-.80,1.58,1.47),(.55,.14,.72),door,.015)
    box('Tampa quadro',(-.80,1.66,1.47),(.49,.025,.65),trim,.005)
    rod('Fecho quadro',(-.62,1.68,1.47),(-.62,1.695,1.47),.022,galvanized)
    box('Fundo grelha',(-.80,1.56,.68),(.63,.035,.31),dark,.005)
    for z in (.57,.64,.71,.78):
        ob=box('Lâmina grelha',(-.80,1.60,z),(.61,.07,.027),door,.003)
        ob.rotation_euler[0]=.20
    # Wall light under the eave, visibly attached to front lintel.
    box('Suporte luminária',(0,-1.57,2.77),(.64,.09,.18),trim,.012)
    box('Difusor luminária',(0,-1.632,2.77),(.52,.045,.11),lamp,.012)
    # A shallow horizontal joint separates lower paint from upper walls.
    for x in (-1.79,1.79):
        box('Perfil encontro pintura lateral',(x,0,1.10),(.024,2.70,.025),trim,.002)
    box('Perfil encontro pintura frontal',(0,-1.557,1.10),(3.6,.024,.025),trim,.002)
    for a,b in [(-1.8,.38),(1.35,1.8)]:
        box('Perfil encontro pintura traseira',((a+b)/2,1.557,1.10),(b-a,.024,.025),trim,.002)

    bpy.context.view_layer.update()
    for ob in [o for o in bpy.context.scene.objects if o.type=='MESH']:
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
        tile=2.0 if ob.active_material==concrete else 1.5
        for face in ob.data.polygons:
            n=(ob.matrix_world.to_3x3()@face.normal).normalized()
            for i in face.loop_indices:
                p=ob.matrix_world@ob.data.vertices[ob.data.loops[i].vertex_index].co
                uv.data[i].uv=(p.x/tile,p.y/tile) if abs(n.z)>.6 else ((p.x/tile,p.z/tile) if abs(n.y)>.6 else (p.y/tile,p.z/tile))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(MODEL),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    # This exporter serializes the image behind MixRGB but drops its tint.
    # Encode that same linear multiplier explicitly in core glTF, preserving
    # every geometry/image byte and reusing the original image resources.
    raw=MODEL.read_bytes()
    json_length=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+json_length])
    for mat in doc['materials']:
        if mat['name'] in tint_factors:
            pbr=mat['pbrMetallicRoughness']
            if pbr.get('baseColorFactor',[1,1,1,1]) != [1,1,1,1]:
                raise ValueError('Exporter tint behavior changed; inspect before multiplying twice')
            pbr['baseColorFactor']=tint_factors[mat['name']]
    encoded=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    encoded+=b' '*((-len(encoded))%4)
    tail=raw[20+json_length:]
    MODEL.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(encoded)+len(tail))+struct.pack('<I4s',len(encoded),b'JSON')+encoded+tail)
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    points=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    meta={'id':'guardhouse','label':'Guarita de vigilância','sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'meshes':len(objects),'triangles':sum(len(f.vertices)-2 for o in objects for f in o.data.polygons),'bounds_z_up':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'sources':list(sources.values()),'apertures':apertures,'method':'geometria original local por script Mixar/bpy','dimensions_note':'metros artísticos propostos, não levantamento real','scope':'exterior estático sem interior explorável, colisões, navegação ou integração','visual_approval':False}
    meta['material_tint_factors']=tint_factors
    MODEL.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('GUARDHOUSE_META',json.dumps(meta,ensure_ascii=False))


if __name__=='__main__':
    main()
