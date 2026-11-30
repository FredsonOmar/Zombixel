"""Read-only source probes in an isolated Mixar run; not delivery render."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=ROOT/'output/road-concrete-jersey-barrier'
os.environ['ROAD_BARRIER_CLAIM_TOKEN']=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))['token']
sys.argv=['build.py','--','--output',str(OUT/'staging/diagnostic-source-raw.glb')]
source=(HERE/'build.py').read_text(encoding='utf8')
anchor="    uv = obj.data.uv_layers.new(name='UVMap')"
assert source.count(anchor)==1
source=source.replace(anchor,"    print('PRE_UV_NORMALS',[(list(p.normal),p.area) for p in obj.data.polygons[:12]])\n"+anchor)
anchor='    output.parent.mkdir(parents=True, exist_ok=True)'
assert source.count(anchor)==1
source=source.replace(anchor,"""    import collections
    before=[list(p.normal) for p in obj.data.polygons]
    bpy.context.view_layer.update();obj.data.update()
    after=[list(p.normal) for p in obj.data.polygons]
    report={'materials':[m.name if m else None for m in obj.data.materials],'uv_layers':[(layer.name,layer.active_render) for layer in obj.data.uv_layers],'material_indices':dict(collections.Counter(p.material_index for p in obj.data.polygons)),'normals_before_zero':sum(sum(x*x for x in n)<.5 for n in before),'normals_after_zero':sum(sum(x*x for x in n)<.5 for n in after),'normal_changed':sum(a!=b for a,b in zip(before,after)),'polygons':len(before),'uv_first':[[list(obj.data.uv_layers.active.data[i].uv) for i in p.loop_indices] for p in obj.data.polygons[:5]]}
    (ROOT/'output/road-concrete-jersey-barrier/source-diagnostic.json').write_text(json.dumps(report,indent=2),encoding='utf8')
"""+anchor)
exec(compile(source,str(HERE/'build.py'),'exec'),{'__file__':str(HERE/'build.py'),'__name__':'__main__'})
