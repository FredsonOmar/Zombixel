"""One isolated raw revision-03 GLB from the independent nominal contract."""
import argparse, hashlib, importlib.util, json, math, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
HERE=ROOT/'ferramentas/harvested_fiber_tuft'
NOMINAL=HERE/'revision_03b/nominal.json'
STAGING=ROOT/'output/harvested-fiber-tuft/refinement-03b/staging'
CANONICAL=ROOT/'assets/environment_3d/harvested_fiber_tuft/fibras_colhidas.glb'
BASE='9670c20337bb53d1bc29369b7bb3b832bc14b2420b166c4c90204f3f47e32230'
ASSET='harvested_fiber_tuft'; OWNER='fuel-market-urban-industrial-follow-on'
MIXAR=Path('C:/Program Files/Mixar/mixar.exe')

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def evidence_exists(out):
    prefix=(out.stem+'.').casefold()
    return out.exists() or (out.parent.is_dir() and any(p.name.casefold().startswith(prefix) for p in out.parent.iterdir()))
def guard(expected=None, nominal_hash=None):
    c=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    p=json.loads((HERE/'production.json').read_text(encoding='utf8'))
    if c.get('asset_id')!=ASSET or c.get('owner')!=OWNER or not c.get('token') or c.get('status') not in ('reserved','visual_resource_delivered_human_engine_integration_pending'): raise RuntimeError('Invalid ownership')
    if p.get('asset_id')!=ASSET or p.get('owner')!=OWNER or p.get('status') not in ('claimed_production_pending','visual_resource_delivered_human_engine_integration_pending') or p.get('claim')!='ferramentas/harvested_fiber_tuft/ownership.json' or p.get('scope')!=c.get('scope') or p.get('output')!='output/harvested-fiber-tuft': raise RuntimeError('Invalid production')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file(): raise RuntimeError('STOP marker missing')
    state=(c['asset_id'],c['owner'],c['token'],c['scope'],p['claim'],p.get('model'),p['output'])
    if expected is not None and state!=expected: raise RuntimeError('Stable ownership identity changed')
    if digest(CANONICAL)!=BASE: raise RuntimeError('Canonical base changed')
    versioned=ROOT/'assets/environment_3d/harvested_fiber_tuft/revision_02/fibras_colhidas.glb'
    if digest(versioned)!='b6f05da96cb14443efeadd5bbd4689dabcaf1db011093631e0d0ab79dabf0b28': raise RuntimeError('Preserved study02 changed')
    if nominal_hash is not None and digest(NOMINAL)!=nominal_hash: raise RuntimeError('Nominal changed')
    return state

def build(out,state,nominal_hash):
    import bpy
    d=json.loads(NOMINAL.read_text(encoding='utf8'))
    if d['asset_id']!=ASSET or d['revision']!='03B' or d['authoring_base_sha256']!=BASE or len(d['parts'])!=64 or len(d['materials'])!=3 or d['cross_vertices']!=8: raise ValueError('Unexpected nominal identity or inventory')
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats=[]
    for m in d['materials']:
        mat=bpy.data.materials.new(m['name']); mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=m['base_color']; bs.inputs['Metallic'].default_value=m['metallic']; bs.inputs['Roughness'].default_value=m['roughness']; mats.append(mat)
    for part in d['parts']:
        sections=part['sections']
        if len(sections)!=25 or part['material_role'] not in range(3): raise ValueError('Invalid nominal strand')
        verts=[]
        for section in sections:
            x,y,z=section['center']; ry=section['radius_y']; rz=section['radius_z']
            if ry<=0 or rz<=0: raise ValueError('Invalid section radius')
            for j in range(8):
                phi=2*math.pi*j/8; verts.append((x,y+ry*math.cos(phi),z+rz*math.sin(phi)))
        faces=[]
        for k in range(24):
            for j in range(8):
                a=k*8+j; n=k*8+(j+1)%8; b=(k+1)*8+j; c=(k+1)*8+(j+1)%8
                faces.extend(((a,n,c),(a,c,b)))
        for j in range(1,7): faces.extend(((0,j+1,j),(192,192+j,192+j+1)))
        mesh=bpy.data.meshes.new(part['name']); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new(part['name'],mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[part['material_role']])
        uv=mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            points=[mesh.vertices[mesh.loops[li].vertex_index].co for li in face.loop_indices]
            u=(points[1]-points[0]).normalized(); v=face.normal.cross(u).normalized()
            for li,point in zip(face.loop_indices,points): uv.data[li].uv=((point-points[0]).dot(u),(point-points[0]).dot(v))
    guard(state,nominal_hash); STAGING.mkdir(parents=True,exist_ok=True)
    if evidence_exists(out): raise FileExistsError('Same-stem evidence appeared')
    with out.open('xb'): pass
    guard(state,nominal_hash); bpy.ops.object.select_all(action='SELECT')
    import io_scene_gltf2.blender.exp.primitive_extract as extractor
    old=extractor.ROUNDING_DIGIT
    try:
        extractor.ROUNDING_DIGIT=7
        result=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_tangents=True,export_yup=True,export_apply=True)
    finally: extractor.ROUNDING_DIGIT=old
    if 'FINISHED' not in result: raise RuntimeError('GLB export failed')
    guard(state,nominal_hash); print('EXPORT_RESULT',sorted(result),flush=True)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); ap.add_argument('--inner',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=Path(args.output).resolve(); stage=STAGING.resolve()
    if not stage.is_relative_to(ROOT) or out.parent!=stage or out.suffix.lower()!='.glb': raise ValueError('Output must be GLB directly in revision-03 staging')
    if evidence_exists(out): raise FileExistsError('Output or same-stem evidence exists')
    state=guard(); nh=digest(NOMINAL); builder_hash=digest(Path(__file__))
    if args.inner: build(out,state,nh); return
    cmd=[str(MIXAR),'-b','--factory-startup','--python-exit-code','5','--python',str(Path(__file__).resolve()),'--','--output',str(out),'--inner']
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
    guard(state,nh)
    if digest(Path(__file__))!=builder_hash: raise RuntimeError('Builder changed during execution')
    if proc.returncode: raise RuntimeError('Mixar failed with exit '+str(proc.returncode)+'\n'+proc.stdout)
    inspector=load('portable_readonly',ROOT/'ferramentas/portable_fuel_container/build.py'); normal=load('hose_readonly',ROOT/'ferramentas/transfer_hose_prop/build.py')
    report=inspector.inspect(out); report['normal_uv_audit']=normal.normals_audit(out)
    report.update({'asset_id':ASSET,'status':'raw_checkpoint_not_approved','builder_sha256':builder_hash,'nominal_sha256':nh,'canonical_base_sha256_before_after':BASE,'method':'Original local scripted Mixar/bpy geometry using independent nominal profiles; analytical materials; no external services or image sources','source_images':[],'authored_coordinates':'Z-up metres; glTF Y-up','builder_recipe':{'strands':64,'sections_per_strand':25,'cross_vertices':8,'filled_caps':True,'flat_triangles':True,'export_tangents':True,'precision_override':'Process-local io_scene_gltf2.blender.exp.primitive_extract.ROUNDING_DIGIT=7 during export, restored in finally; installed files unchanged'},'subprocess':{'command':cmd,'exit_code':proc.returncode,'combined_stdout_stderr':proc.stdout},'limitations':['Raw unrepaired checkpoint; independent topology, winding, separation, datum, geometry acceptance and visual review pending','No render, Godot, integration, collision, physics, gameplay or animation','Species selection, harvesting, icon and game integration remain pending'],'audit_scope':'GLB local mesh-space flat normals, UV and tangent frame; independent transform-aware validation pending'})
    for suffix in ('.build.json','.checkpoint.json','.audit.json'):
        guard(state,nh)
        with out.with_suffix(suffix).open('x',encoding='utf8') as f: json.dump(report,f,indent=2,allow_nan=False); f.write('\n')
    guard(state,nh)
    print(json.dumps({'sha256':report['sha256'],'triangles':report['triangles'],'meshes':report['meshes'],'primitives':report['primitives'],'images':report['images'],'bounds':report['position_accessor_bounds_gltf_local'],'tangent_audit':report['tangent_audit'],'normal_uv_audit':report['normal_uv_audit']}))
if __name__=='__main__': main()
