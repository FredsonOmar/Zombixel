"""Configured generic EEVEE GLB reimport, no shared renderer writes."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2];TEMPLATE=ROOT/'ferramentas/court_followon_sequence/render.py'

def main():
    source=TEMPLATE.read_text(encoding='utf8');anchor='        v=Vector(direction).normalized();cam.location=target+v*span*3;';assert source.count(anchor)==1
    detail="""        if name=='detail' and asset=='industrial_generator_enclosure':
            target=Vector((-1.63,0,.94))
            viewpoints=[target+Vector((x,y,z)) for x in (-.18,.18) for y in (-.66,.66) for z in (-.69,.69)]
            direction=(-2,-.8,.45)
"""
    executed=source.replace(anchor,detail+anchor);ns={'__name__':'generator_capture','__file__':str(Path(__file__))};exec(compile(executed,str(TEMPLATE),'exec'),ns);ns['main']()
    out=Path(sys.argv[sys.argv.index('--')+2]);manifest=out/'render-manifest.json';report=json.loads(manifest.read_text());report['template_path']=TEMPLATE.relative_to(ROOT).as_posix();report['template_sha256']=hashlib.sha256(TEMPLATE.read_bytes()).hexdigest();report['configured_source_sha256']=hashlib.sha256(executed.encode('utf8')).hexdigest();manifest.write_text(json.dumps(report,indent=2),encoding='utf8')

if __name__=='__main__':main()
