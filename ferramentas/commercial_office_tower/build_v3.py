"""Guarded facade/height revision of the retained local tower recipe.
The v2 authoring source stays immutable. Exact anchors are checked before bpy runs.
Run through Mixar: --python build_v3.py -- --out <fresh staging directory>.
"""
from pathlib import Path
import ast,hashlib,json,sys
ROOT=Path('C:/Projects/jogo godot 2')
HERE=ROOT/'ferramentas/commercial_office_tower'

def expanded_source():
    source=HERE/'build_v2.py';raw=source.read_bytes()
    baseline=json.loads((ROOT/'output/commercial-office-tower/revision-03/baseline.json').read_text(encoding='utf8'))
    expected=next(v['sha256'] for k,v in baseline.items() if Path(k).name=='build_v2.py')
    if hashlib.sha256(raw).hexdigest()!=expected:raise RuntimeError('Retained v2 recipe changed')
    text=raw.decode('utf8');tree=ast.parse(text)
    main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    facade=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='facade')
    lines=text.splitlines(keepends=True)
    lines[facade.lineno-1:facade.end_lineno]=['    def facade(b,h,lobby=False):\n','        return facade_v3.facade(b,h,lobby)\n']
    text=''.join(lines)
    replacements=[
      ("OWNER='commercial-tower-20261117-current'", "OWNER='commercial-tower-20261117-current'\nsys.path.insert(0,str(ROOT/'ferramentas/commercial_office_tower'))\nimport facade_v3"),
      ("    mats['Partition']=mats['Wall']", "    facade_v3.materials(mats,bpy)\n    mats['Partition']=mats['Wall']"),
      ("        b.box('Tile',3,8.725,z-.15,18,6.55,.3)","        b.box('Tile',3,8.725,z-.15,18,6.55,.3)\n        facade_v3.extend_floor(b,z)"),
      ("    b.box('Frame',0,-13.1,3.3,10,2.6,.26)\n    for z,w in ((3.45,10.2),(3.12,10.1)):b.box('Steel',0,-13.12,z,w,2.65,.055)\n",''),
      ("    text('BUSINESS CENTER',(0,-14.46,3.38),.35,name='Floor_00_EntranceSign')\n",''),
      ('    for i in range(2,30):','    for i in range(2,10):'),
      ('    for i in range(30):','    for i in range(10):'),
      ('    roofz=110.4;b=Batch();slab(b,roofz)','    roofz=38.4;b=Batch();slab(b,roofz)'),
      ("    for x in (-12,12):b.box('Concrete',x,0,roofz+.55,.22,24,1.1)\n    for y in (-12,12):b.box('Concrete',0,y,roofz+.55,24,.22,1.1)","    facade_v3.roof_edges(b,roofz)"),
      ("'label':'Edifício comercial — 30 pavimentos'","'label':'Edifício comercial — 10 pavimentos, fachada revisada'"),
      ("'floor_count':30","'floor_count':10"),
      ("'floor_elevations':[0]+[6+(i-1)*3.6 for i in range(1,30)]","'floor_elevations':[0]+[6+(i-1)*3.6 for i in range(1,10)]"),
      ("'roof_elevation':110.4","'roof_elevation':38.4"),
      ("    (out/'inventory.json').write_text", "    meta.update({'revision_id':'03','base_model_sha256':'b6800fbbfb2672258751d52b0b1ad387f7e0e788babb09496b27ef0a548b7186','floor_count_interpretation':'10 total: lobby + 9 offices','main_glass_plane_m':12.0,'corner_glass_plane_m':13.2,'corner_projection_m':1.2,'exclusions':['entrance canopy','external business-center lettering','special facade ventilation/grille band'],'revision_reference_provenance':str(ROOT/'references/commercial_office_tower/revision-10-direction/direction.json'),'source_builder':'ferramentas/commercial_office_tower/build_v3.py','facade_source':'ferramentas/commercial_office_tower/facade_v3.py'})\n    (out/'inventory.json').write_text"),
    ]
    for old,new in replacements:
        count=text.count(old)
        if count!=1:raise RuntimeError('Recipe anchor count '+str(count)+': '+repr(old[:90]))
        text=text.replace(old,new,1)
    compile(text,str(HERE/'build_v3.expanded.py'),'exec')
    return text

if __name__=='__main__':
    expanded=expanded_source()
    env={'__name__':'tower_v3_expanded','__file__':str(HERE/'build_v3.py')}
    exec(compile(expanded,str(HERE/'build_v3.expanded.py'),'exec'),env)
    env['main']()
