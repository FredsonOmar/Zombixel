"""One-unit checked staging recipe. Never publishes a raw or corrected build."""
from pathlib import Path
import sys,json,hashlib,importlib.util,subprocess,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-generator-enclosure'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def claim():
    value=json.loads((HERE/'ownership.json').read_text(encoding='utf8'));assert value['asset_id']=='industrial_generator_enclosure' and value['owner']=='hospital-corridors-doors-court-continuous-sequence' and value['status'] in ('reserved','delivered');return value

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    claim();run=sys.argv[1];assert run.startswith('run') and run[3:].isdigit();folder=OUT/run;folder.mkdir(exist_ok=False,parents=True);raw=folder/'gerador_carenado.glb';candidate=folder/'gerador_carenado_corrected.glb'
    with (folder/'build.log').open('w',encoding='utf8') as log:subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','-t','4','--factory-startup','--python-exit-code','5','--python',str(HERE/'build.py'),'--',str(raw)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
    repair=load('rack_tangent_correction',ROOT/'ferramentas/roadside_return_point/tangent_correction.py');audit=repair.module.RoadAudit(raw).run();(folder/'raw-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8');shutil.copyfile(raw,candidate);repair.correct(candidate,folder/'correction.json');audit=repair.module.RoadAudit(candidate).run();(folder/'final-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf8');assert audit['status']=='PASS' and not audit['errors'] and not audit['warnings']
    result={'passed':True,'sha256':sha(candidate),'builder_sha256':sha(HERE/'build.py'),'pipeline_sha256':sha(Path(__file__)),'tangent_helper_sha256':sha(ROOT/'ferramentas/roadside_return_point/tangent_correction.py'),'audit_helper_sha256':sha(ROOT/'ferramentas/roadside_return_point/audit.py'),'geometry_observer_sha256':sha(ROOT/'ferramentas/court_followon_sequence/geometry.py'),'geometry_script_sha256':sha(HERE/'test_geometry.py')}
    subprocess.run([sys.executable,'-B',str(HERE/'test_geometry.py'),str(candidate),str(folder/'geometry.json')],cwd=ROOT,check=True,timeout=120)
    report=json.loads((folder/'geometry.json').read_text());assert report['passed'] and report['sha256']==result['sha256'];(folder/'recipe.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result))

if __name__=='__main__':main()
