"""134 read-only actual-import coordinate probe; no new render or model writes."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment134'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    import bpy
    m=json.loads((OUT/'sample/manifest.json').read_text());assert sha(m['path'])==m['sha256'];bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=m['path']);obj=next(o for o in bpy.context.scene.objects if o.type=='MESH');mesh=obj.data;mi=next(i for i,x in enumerate(mesh.materials) if x.name=='first_window_granules134_plaster');mat=mesh.materials[mi];node=next(n for n in mat.node_tree.nodes if n.type=='NORMAL_MAP');image=node.inputs['Color'].links[0].from_node;uvnode=image.inputs['Vector'].links[0].from_node;layer=mesh.uv_layers[uvnode.uv_map];polys=[p for p in mesh.polygons if p.material_index==mi];same_error=0.;flip_error=0.;samples=[]
    for poly in polys[::max(1,len(polys)//100)]:
        for loop in poly.loop_indices:
            co=mesh.vertices[mesh.loops[loop].vertex_index].co;actual=list(layer.data[loop].uv);u=(co.x-8.502)/.064;v=(co.z-4.702)/.064;same_error=max(same_error,abs(actual[0]-u),abs(actual[1]-v));flip_error=max(flip_error,abs(actual[0]-u),abs(actual[1]-(1-v)))
            if len(samples)<12:samples.append({'position_blender':list(co),'actual_UV':actual,'source_glTF_UV3_expected':[u,v],'sourceUV_with_Vflip':[u,1-v]})
    report={'model':m['path'],'model_sha256':m['sha256'],'UV_layers':[x.name for x in mesh.uv_layers],'texture_UV_layer':uvnode.uv_map,'normal_UV_layer':node.uv_map,'new_normal_image':image.image.name,'normal_strength':node.inputs['Strength'].default_value,'source_UV_unchanged_V_error_max':same_error,'source_UV_with_1minusV_error_max':flip_error,'sampled_loops':samples,'geometry_unchanged':True}
    p=OUT/'actual-import-UV-probe.json'
    with p.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    assert flip_error<.00002 and same_error>.5
    print('ACTUAL_UV134_PROBED',json.dumps(report),flush=True)


if __name__=='__main__':main()
