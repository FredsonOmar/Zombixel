"""Capture review13 serially in batches of at most two views per process."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-13'
APP = Path('C:/Program Files/Mixar/mixar.exe')
VARIANTS = ('video_conservado', 'video_envelhecido')
VIEWS = ('entrada', 'hero_vertical', 'full', 'roof', 'sacadas')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def models(): return {v: OUT/'candidate'/('bloco_baixo_'+v+'.glb') for v in VARIANTS}
def snapshot():
    return {v:(p.stat().st_size,p.stat().st_mtime_ns,sha(p)) for v,p in models().items()}
def main():
    if not APP.is_file(): raise RuntimeError('Mixar not found')
    initial = snapshot()
    time.sleep(3)
    if initial != snapshot() or any(not x[0] for x in initial.values()): raise RuntimeError('Candidates not stable')
    manifest = OUT/'final/manifest.json'
    for variant in VARIANTS:
        for start in range(0, len(VIEWS), 2):
            if snapshot() != initial: raise RuntimeError('Candidate changed; stop')
            known = json.loads(manifest.read_text()) if manifest.exists() else {'records': []}
            for row in known['records']:
                if row['variant'] not in VARIANTS or row['model_sha256'] != initial[row['variant']][2]: raise RuntimeError('Stale manifest model')
                for view in row['renders']:
                    p = Path(view['path'])
                    if p.resolve().parent != (OUT/'final').resolve() or sha(p) != view['sha256']: raise RuntimeError('Invalid manifest image')
            current = {v['view'] for r in known['records'] if r['variant'] == variant for v in r['renders']}
            missing = [v for v in VIEWS[start:start+2] if v not in current]
            if not missing: continue
            env = os.environ.copy(); env['REVIEW03_VARIANT'] = variant; env['REVIEW03_VIEWS'] = ','.join(missing)
            log = OUT/('capture-'+variant+'-'+'-'.join(missing)+'.log')
            with log.open('w',encoding='utf-8') as stream:
                proc = subprocess.run([str(APP),'-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(Path(__file__).with_name('capture_final13.py'))], cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=540)
            if proc.returncode or snapshot() != initial: raise RuntimeError(f'Capture failed or candidate changed: {log} exit {proc.returncode}')
            print('CAPTURED',variant,','.join(missing),flush=True)
    data=json.loads(manifest.read_text())
    if {r['variant'] for r in data['records']} != set(VARIANTS) or any({v['view'] for v in r['renders']} != set(VIEWS) for r in data['records']): raise RuntimeError('Incomplete manifest')
    print('TEN_CAPTURES_RECORDED',flush=True)
if __name__ == '__main__': main()
