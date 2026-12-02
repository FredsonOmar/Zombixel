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
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/timber-fishing-pier';OWNER='bus-guardhouse-dock-gantry-sequence'


def main():
    import bpy
    import bmesh
    from mathutils import Vector
    claim=json.loads((HERE/'ownership.json').read_text())
    if claim['owner']!=OWNER or claim['asset_id']!='timber_fishing_pier' or claim['status'] not in ('reserved','delivered_pending_visual_review'):raise ValueError('Foreign/released claim')
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    name=args[0] if args else 'round-a'
    if name not in ('round-a','round-b'):raise ValueError('Expected explicit build round')
    model=OUT/name/'pier_madeira.glb';model.parent.mkdir(parents=True,exist_ok=True)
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
    concrete=material('Madeira PBR aproximada',(.44,.46,.43),source='wood_planks')
    metal=material('Ferragens metal analítico',(.12,.15,.15),.72,.58)
    def box(name,loc,size,mat,bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
    # Open approach at y=0; genuine gaps between individually authored boards.
    for i in range(35):box('Tábua passadiço',(0,.1+i*.2,1.18),(2,.192,.08),concrete)
    for i in range(30):box('Tábua plataforma',(-2.9+i*.2,8.2,1.18),(.192,2.4,.08),concrete)
    for x in (-.7,.7):box('Longarina passadiço',(x,3.5,1.025),(.14,7,.22),concrete)
    for y in (.5,2,3.5,5,6.5):
        box('Travessa passadiço',(0,y,.85),(1.66,.18,.18),concrete)
        for x in (-.7,.7):box('Estaca passadiço',(x,y,.38),(.22,.22,.76),concrete)
    for y in (7.3,9.1):box('Longarina plataforma',(0,y,1.025),(6,.14,.22),concrete)
    for x in (-2.7,0,2.7):
        box('Travessa plataforma',(x,8.2,.85),(.18,2.06,.18),concrete)
        for y in (7.3,9.1):box('Estaca plataforma',(x,y,.38),(.22,.22,.76),concrete)
    # Fenders are small fixed end bumpers; low cleats remain cosmetic.
    for x in (-2.6,2.6):
        box('Defensa lateral',(x,9.43,1.03),(.28,.06,.32),metal)
        box('Base cabeço',(x,8.7,1.235),(.32,.15,.03),metal)
        box('Pino cabeço',(x,8.7,1.30),(.08,.08,.10),metal)
        box('Barra cabeço',(x,8.7,1.36),(.35,.08,.06),metal)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
        uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap');tile=1.5 if o.active_material==concrete else 1
        for f in o.data.polygons:
            n=(o.matrix_world.to_3x3()@f.normal).normalized();axis=max(range(3),key=lambda i:abs(n[i]))
            for li in f.loop_indices:
                p=o.matrix_world@o.data.vertices[o.data.loops[li].vertex_index].co
                if o.active_material==concrete:
                    axes=[i for i in range(3) if i!=axis]; axes.sort(key=lambda i:o.dimensions[i],reverse=True)
                    # Sample inside one actual source plank; avoid its baked seams.
                    uv.data[li].uv=(.02+.46*((p[axes[0]]-o.location[axes[0]])/o.dimensions[axes[0]]+.5),.02+.07*((p[axes[1]]-o.location[axes[1]])/o.dimensions[axes[1]]+.5))
                else:uv.data[li].uv=(p.y/tile,p.z/tile) if axis==0 else ((p.x/tile,p.z/tile) if axis==1 else (p.x/tile,p.y/tile))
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
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];meta={'id':'timber_fishing_pier','owner':OWNER,'label':'Píer de madeira em T','sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'meshes':len(objs),'triangles':sum(len(f.vertices)-2 for o in objs for f in o.data.polygons),'materials':len({o.active_material.name for o in objs}),'sources':sources,'method':'geometria original por script local Mixar/bpy','scope':'píer estático; dimensões artísticas, não engenharia; sem água ou gameplay; PBR de madeira reaproveitado como aproximação','visual_approval':False,'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'tangent_basis':{'before':before,'after':after,'corrected_accessors':fixed}}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('TIMBER_PIER',json.dumps({k:meta[k] for k in ('sha256','meshes','triangles','materials')},ensure_ascii=False))


if __name__=='__main__':main()
