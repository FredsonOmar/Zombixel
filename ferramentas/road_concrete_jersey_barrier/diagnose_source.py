"""Inspect source at export seam without modifying the builder or canonical."""
import bpy,collections,json,os,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=ROOT/'output/road-concrete-jersey-barrier'
claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'));os.environ['ROAD_BARRIER_CLAIM_TOKEN']=claim['token']
original=bpy.ops.export_scene.gltf
class Export:
    def __call__(self,**kwargs):
        obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
        before=[list(p.normal) for p in obj.data.polygons]
        bpy.context.view_layer.update();obj.data.update()
        after=[list(p.normal) for p in obj.data.polygons]
        report={'materials':[m.name for m in obj.data.materials],'material_indices':dict(collections.Counter(p.material_index for p in obj.data.polygons)),'normals_before_zero':sum(sum(x*x for x in n)<.5 for n in before),'normals_after_zero':sum(sum(x*x for x in n)<.5 for n in after),'normal_changed':sum(a!=b for a,b in zip(before,after)),'polygons':len(before),'uvs':[[list(obj.data.uv_layers.active.data[i].uv) for i in p.loop_indices] for p in obj.data.polygons[:5]]}
        (OUT/'source-diagnostic.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        print('SOURCE_DIAGNOSTIC',report)
        return original(**kwargs)
bpy.ops.export_scene.gltf=Export()
sys.argv=['build.py','--','--output',str(OUT/'staging/diagnostic-raw.glb')]
runpy.run_path(str(HERE/'build.py'),run_name='__main__')
