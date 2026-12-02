"""Configured explicit GLB reimport capture, existing template read-only."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2];TEMPLATE=ROOT/'ferramentas/court_followon_sequence/render.py'

def main():
    source=TEMPLATE.read_text(encoding='utf8');anchor='        v=Vector(direction).normalized();cam.location=target+v*span*3;';assert source.count(anchor)==1
    detail="""        if name=='detail' and asset=='industrial_cable_reel_stand':
            target=Vector((.60,0,1.4))
            viewpoints=[target+Vector((x,y,z)) for x in (-.60,.60) for y in (-1.05,1.05) for z in (-1.05,1.05)]
            direction=(2,-.7,.8)
"""
    executed=source.replace(anchor,detail+anchor);ns={'__name__':'reel_reimport_renderer','__file__':str(Path(__file__))};exec(compile(executed,str(TEMPLATE),'exec'),ns);ns['main']()
    out=Path(sys.argv[sys.argv.index('--')+2]);path=out/'render-manifest.json';record=json.loads(path.read_text());record['template_path']=TEMPLATE.relative_to(ROOT).as_posix();record['template_sha256']=hashlib.sha256(TEMPLATE.read_bytes()).hexdigest();record['configured_source_sha256']=hashlib.sha256(executed.encode('utf8')).hexdigest();path.write_text(json.dumps(record,indent=2),encoding='utf8')

if __name__=='__main__':main()
