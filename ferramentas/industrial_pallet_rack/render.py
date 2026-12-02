"""Configure the existing reimport renderer without modifying its source."""
from pathlib import Path
import sys,hashlib,json
ROOT=Path(__file__).resolve().parents[2]
TEMPLATE=ROOT/'ferramentas/court_followon_sequence/render.py'

def main():
    source=TEMPLATE.read_text(encoding='utf8')
    anchor="        v=Vector(direction).normalized();cam.location=target+v*span*3;"
    assert source.count(anchor)==1
    detail="""        if name=='detail' and asset=='industrial_pallet_rack':
            chosen=[o for o in objects if o.name in ['Shelf beam 1 1','Deck support 1 2','Deck panel 1 1','Upright 1 1']]
            # Inspect one actual deck-to-crossmember-to-beam joint, not the entire rack.
            target=Vector((.80,0,1.58))
            viewpoints=[target+Vector((x,y,z)) for x in (-.70,.70) for y in (-.60,.60) for z in (-.30,.30)]
            direction=(.2,-1.5,-.6)
"""
    executed=source.replace(anchor,detail+anchor)
    camera_anchor="        image=out/(name+'.png');"
    assert executed.count(camera_anchor)==1
    executed=executed.replace(camera_anchor,"        if name=='detail' and asset=='industrial_pallet_rack':cam.location=target+v*2.0\n"+camera_anchor)
    namespace={'__name__':'rack_reimport_renderer','__file__':str(Path(__file__))};exec(compile(executed,str(TEMPLATE),'exec'),namespace);namespace['main']()
    out=Path(sys.argv[sys.argv.index('--')+2]);manifest=out/'render-manifest.json';report=json.loads(manifest.read_text());report['template_path']=TEMPLATE.relative_to(ROOT).as_posix();report['template_sha256']=hashlib.sha256(TEMPLATE.read_bytes()).hexdigest();report['configured_source_sha256']=hashlib.sha256(executed.encode('utf8')).hexdigest();manifest.write_text(json.dumps(report,indent=2),encoding='utf8')

if __name__=='__main__':main()
