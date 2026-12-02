"""Local Mixar GLB authoring: only the two owned staging targets are writable."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2]
CLAIM=ROOT/'ferramentas/community_empty_swimming_pool/ownership.json'
OUT=ROOT/'output/community-empty-swimming-pool'
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import geometry

def target_path(name):
    claim=json.loads(CLAIM.read_text(encoding='utf-8'))
    if claim.get('id')!='community_empty_swimming_pool' or claim.get('owner')!='fountain-follow-on-community-pool': raise RuntimeError('ownership mismatch')
    if name not in ('pool_a.glb','pool_b.glb'): raise ValueError('invalid output name')
    expected=ROOT.resolve()/'output'/'community-empty-swimming-pool'
    if OUT.is_symlink() or OUT.resolve()!=expected: raise RuntimeError('unsafe output directory')
    target=OUT/name
    if target.is_symlink() or target.resolve().parent!=expected: raise RuntimeError('unsafe output target')
    return target

def build(name):
    target=target_path(name)
    if not OUT.is_dir(): raise RuntimeError('output directory must already exist')
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats={}
    for key,color in [('interior',(.43,.56,.58,1)),('coping',(.66,.67,.63,1))]:
        m=bpy.data.materials.new(key);m.diffuse_color=color;m.use_nodes=True
        bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=color;bs.inputs['Roughness'].default_value=.88
        mats[key]=m
    for p in geometry.pieces():
        verts,faces=geometry.box_mesh(p);mesh=bpy.data.meshes.new(p['name']);mesh.from_pydata(verts,[],faces);mesh.update()
        obj=bpy.data.objects.new(p['name'],mesh);bpy.context.scene.collection.objects.link(obj);mesh.materials.append(mats[p['material']])
    target=target_path(name)
    bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_texcoords=False,export_normals=True,export_materials='EXPORT',export_yup=True)
    print('EXPORTED',target)
if __name__=='__main__':
    if '--' not in sys.argv or len(sys.argv[sys.argv.index('--')+1:])!=1: raise SystemExit('expected -- pool_a.glb or pool_b.glb')
    build(sys.argv[-1])
