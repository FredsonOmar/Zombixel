"""Two fresh study03B exports, derivative-frame correction and hash binding."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/harvested-fiber-tuft/refinement-03b';STAGE=OUT/'staging'
EXPORTER=Path('C:/Program Files/Mixar/5.2/scripts/addons_core/io_scene_gltf2')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def write(p,r):
    with p.open('x',encoding='utf8') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
def main():
    builder=load('fiber02_pair_builder',HERE/'build.py');repair=load('fiber02_pair_repair',HERE/'repair_tangents.py');identity=builder.guard()
    receipt=OUT/'repeatability-frame-v1.json'
    if receipt.exists():raise FileExistsError(receipt)
    for suffix in ('a','b'):
        for prefix in ('repeat-raw-','repeat-final-','repeat-idempotent-'):
            if builder.evidence_exists(STAGE/(prefix+suffix+'.glb')):raise FileExistsError('Pair target reserved')
        if (OUT/('repeat-'+suffix+'.log')).exists():raise FileExistsError('Pair log reserved')
    deps=[HERE/'build.py',HERE/'repair_tangents.py',HERE/'build_pair.py',HERE/'nominal.json',ROOT/'ferramentas/fuel_station/validate.py',ROOT/'ferramentas/structure_completion_batch/tangent_check.py',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py',ROOT/'ferramentas/portable_fuel_container/build.py',ROOT/'ferramentas/transfer_hose_prop/build.py',builder.MIXAR]
    deps+=list(sorted(EXPORTER.rglob('*.py')))
    if len(deps)<20:raise ValueError('Exporter source snapshot absent')
    before={str(p):sha(p) for p in deps};results=[]
    for suffix in ('a','b'):
        raw=STAGE/('repeat-raw-'+suffix+'.glb');final=STAGE/('repeat-final-'+suffix+'.glb');again=STAGE/('repeat-idempotent-'+suffix+'.glb')
        command=[sys.executable,'-B',str(HERE/'build.py'),'--output',str(raw)]
        proc=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        with (OUT/('repeat-'+suffix+'.log')).open('xb') as f:f.write(proc.stdout)
        if proc.returncode:raise RuntimeError('Raw export failed '+suffix)
        corrected=repair.repair(raw,final);repair.repair(final,again)
        if sha(final)!=sha(again):raise ValueError('Frame correction not idempotent')
        if any(sha(p)!=before[str(p)] for p in deps):raise RuntimeError('Dependencies changed within pair')
        builder.guard(identity)
        results.append({'raw':raw.relative_to(ROOT).as_posix(),'raw_sha256':sha(raw),'file':final.relative_to(ROOT).as_posix(),'sha256':sha(final),'command':command,'exit_code':proc.returncode,'log_sha256':sha(OUT/('repeat-'+suffix+'.log')),'repair_sha256':sha(final.with_suffix('.repair.json'))})
    if len({r['sha256'] for r in results})!=1:raise ValueError('Pair bytes differ')
    earlier=STAGE/'frame-fixed-a.glb'
    if sha(earlier)!=results[0]['sha256']:raise ValueError('Rendered initial candidate differs from fresh pair')
    write(receipt,{'asset_id':'harvested_fiber_tuft','revision':'02','passed':True,'identical':True,'sha256':results[0]['sha256'],'runs':results,'snapshots_before_after_equal':True,'dependencies':before,'rendered_earlier_candidate_byte_identical':True,'limits':'Measured two fresh Mixar processes and explicit dependencies, not a universal reproducibility guarantee. Geometry/appearance/browser are separate.'})
    print('TWO FRESH EXPORTS, FRAME CORRECTION, IDEMPOTENCE, SAME RENDERED HASH',results[0]['sha256'])
if __name__=='__main__':main()
