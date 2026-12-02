"""146 native imported geometry readback, no render or source scene edits."""
from pathlib import Path
import json,hashlib,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment146';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    import bpy
    c=json.loads((OUT/'claim.json').read_text());cfg=json.loads((OUT/'connected-trial146.json').read_text())
    for p,v in {**c['frozen_inputs'],**cfg['sources']}.items():assert sha(p)==v,p
    m=json.loads((OUT/'sample/manifest.json').read_text());read=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))['read'];values=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];rows=[]
    for rec in m['samples']:
        assert sha(rec['path'])==rec['sha256'];bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=rec['path']);obj=next(x for x in bpy.context.scene.objects if x.type=='MESH');mesh=obj.data;doc,blob=read(rec['path']);primitive=doc['meshes'][0]['primitives'][0];expected=values(doc,blob,primitive['attributes']['POSITION']);actual=np.array([tuple(obj.matrix_world@v.co) for v in mesh.vertices],dtype='<f4');converted=np.column_stack((expected[:,0],-expected[:,2],expected[:,1])).astype('<f4');sort=lambda a:a[np.lexsort((a[:,2],a[:,1],a[:,0]))];expected_unique=sort(np.unique(converted,axis=0));actual_unique=sort(np.unique(actual,axis=0));assert np.array_equal(expected_unique,actual_unique);assert len(mesh.polygons)==204800;assert len(mesh.loop_triangles)==0 or len(mesh.loop_triangles)==204800
        rows.append({'case':rec['case'],'model_sha256':rec['sha256'],'unique_vertex_positions':len(actual_unique),'unique_world_positions_exact_after_glTF_coordinate_conversion':True,'triangles':len(mesh.polygons),'min_xyz':actual.min(0).astype(float).tolist(),'max_xyz':actual.max(0).astype(float).tolist()})
    target=OUT/'native-geometry-diagnostic146.json';assert not target.exists()
    with target.open('x',encoding='utf-8') as f:json.dump({'adapter_sha256':sha(__file__),'rows':rows,'no_model_or_material_edits':True,'not_pixel_fidelity_or_normals_roundtrip_proof':True},f,indent=2)
    print('146_NATIVE_POSITIONS_EXACT',json.dumps(rows),flush=True)


if __name__=='__main__':main()
