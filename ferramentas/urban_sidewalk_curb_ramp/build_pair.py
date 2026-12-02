"""Fresh owned exports, proven tangent-W repair, resources and byte repeatability."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT/'output/urban-sidewalk-curb-ramp'
STAGE = OUT/'staging'
MIXAR = Path('C:/Program Files/Mixar/mixar.exe')
EXPORTER = Path('C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def write(path,data):
    with path.open('x',encoding='utf8') as stream:
        json.dump(data,stream,indent=2,ensure_ascii=False)
        stream.write('\n')

def main():
    builder=load('fiber_owned_builder',HERE/'build.py')
    identity=builder.guard()
    targets=[STAGE/(prefix+'-'+suffix+'.glb') for suffix in ('a','b') for prefix in ('raw-build','final-pair','idempotent')]
    for target in targets:
        if builder.evidence_exists(target):
            raise FileExistsError('Refusing to overwrite target stem evidence '+str(target))
    for suffix in ('a','b'):
        for target in (STAGE/('build-'+suffix+'.log'),STAGE/('resource-'+suffix+'.json')):
            if target.exists():raise FileExistsError('Receipt destination exists '+str(target))
    if (OUT/'repeatability.json').exists():
        raise FileExistsError('Repeatability evidence already exists')
    repair=load('fiber_guarded_repair',ROOT/'ferramentas/rural_fence_stile/build_all.py')
    resource=load('fiber_parent_resources',HERE/'check_resource.py')
    dependencies=[ROOT/'ferramentas/transfer_hose_prop/build.py',ROOT/'ferramentas/portable_fuel_container/build.py',HERE/'build.py',HERE/'build_pair.py',HERE/'check_resource.py',ROOT/'ferramentas/rural_fence_stile/build_all.py',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py',ROOT/'ferramentas/fuel_station/validate.py',ROOT/'ferramentas/structure_completion_batch/tangent_check.py']
    dependencies += [ROOT/'ferramentas/urban_street_kit/build.py',ROOT/'assets/residential_quality/PROVENANCE.json',ROOT/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json',ROOT/'assets/environment_3d/urban_street_kit/derived/provenance.json']
    dependencies += [ROOT/item['path'] for item in builder.source_records()]
    recipe={str(path.relative_to(ROOT).as_posix()):sha(path) for path in dependencies}
    executable=sha(MIXAR)
    exporter={path.relative_to(EXPORTER).as_posix():sha(path) for path in sorted(EXPORTER.rglob('*.py'))}
    if not exporter:
        raise ValueError('Missing actual glTF exporter sources')
    results=[]
    for suffix in ('a','b'):
        raw=STAGE/('raw-build-'+suffix+'.glb');final=STAGE/('final-pair-'+suffix+'.glb');again=STAGE/('idempotent-'+suffix+'.glb')
        command=[sys.executable,'-B',str(HERE/'build.py'),'--output',str(raw)]
        proc=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        (STAGE/('build-'+suffix+'.log')).write_bytes(proc.stdout)
        if proc.returncode:
            raise RuntimeError('Authoring failed; see own build log '+suffix)
        builder.guard(identity)
        repair.repair(raw,final)
        repair.repair(final,again)
        if sha(final)!=sha(again):
            raise ValueError('Guarded W repair is not idempotent')
        proof=resource.inspect(final)
        write(STAGE/('resource-'+suffix+'.json'),proof)
        if not proof['passed'] or proof['sha256']!=sha(final):
            raise ValueError('Resource gate failed '+json.dumps(proof['additional_errors']))
        source=json.loads(raw.with_suffix('.build.json').read_text(encoding='utf8'))
        for item in source['source_images']:
            if sha(ROOT/item['path'])!=item['sha256']:
                raise ValueError('Source changed')
        results.append({'file':final.relative_to(ROOT).as_posix(),'sha256':sha(final),'sources':source['source_images'],'command':command,'exit_code':proc.returncode,'log_sha256':sha(STAGE/('build-'+suffix+'.log'))})
    if results[0]['sha256']!=results[1]['sha256'] or results[0]['sources']!=results[1]['sources']:
        raise ValueError('Fresh exports differ')
    builder.guard(identity)
    if any(sha(ROOT/file)!=digest for file,digest in recipe.items()) or sha(MIXAR)!=executable or any(sha(EXPORTER/file)!=digest for file,digest in exporter.items()):
        raise ValueError('Recipe changed during build')
    write(OUT/'repeatability.json',{'asset_id':'urban_sidewalk_curb_ramp','identical':True,'sha256':results[1]['sha256'],'files':[row['file'] for row in results],'runs':results,'dependencies':recipe,'sources':results[1]['sources'],'authoring_executable':{'path':str(MIXAR),'sha256':executable},'exporter':{'path':str(EXPORTER),'python_sources':exporter}})
    print('TWO FRESH BUILDS + RESOURCES + IDEMPOTENT GUARDED REPAIR VERIFIED',results[1]['sha256'])

if __name__=='__main__':
    main()
