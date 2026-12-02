"""Bounded per-asset staging, auditing and guarded tangent recipe."""
from pathlib import Path
import json,sys,subprocess,shutil
from geometry import module,sha,ROOT


def claim_for(asset):
    assert asset in json.loads((Path(__file__).parent/'manifest.json').read_text(encoding='utf8'))['order']
    claim=json.loads((ROOT/'ferramentas'/asset/'ownership.json').read_text(encoding='utf8'))
    assert claim['asset_id']==asset and claim['owner']=='hospital-corridors-doors-court-continuous-sequence' and claim['status'] in ('reserved','delivered')
    return claim


def main():
    asset,run=sys.argv[1:];claim=claim_for(asset);out=ROOT/claim['output_namespace']/run;out.mkdir(exist_ok=False,parents=True)
    raw=out/claim['filename'];candidate=out/(raw.stem+'_corrected.glb');builder=ROOT/claim['source_namespace']/'build.py'
    with (out/'build.log').open('w',encoding='utf8') as log:subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','-t','4','--factory-startup','--python-exit-code','5','--python',str(builder),'--',str(raw)],cwd=ROOT,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=180)
    repair=module('sequence_tangent_repair',ROOT/'ferramentas/roadside_return_point/tangent_correction.py');audit=repair.module.RoadAudit(raw).run()
    (out/'raw-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8');shutil.copyfile(raw,candidate);correction=repair.correct(candidate,out/'correction.json');audit=repair.module.RoadAudit(candidate).run()
    (out/'final-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8');assert audit['status']=='PASS' and not audit['errors'] and not audit['warnings']
    recipe={'builder_sha256':sha(builder),'pipeline_sha256':sha(Path(__file__)),'correction_dependency_sha256':sha(ROOT/'ferramentas/roadside_return_point/tangent_correction.py'),'raw_sha256':sha(raw),'sha256':sha(candidate),'status':'PASS','candidate':str(candidate)}
    (out/'recipe.json').write_text(json.dumps(recipe,indent=2),encoding='utf8');print(json.dumps(recipe))


if __name__=='__main__':main()
