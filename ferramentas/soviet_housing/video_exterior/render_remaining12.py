"""Run only missing review12 final capture views, serially and with bounded logs."""
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-12'
APP=Path('C:/Program Files/Mixar/mixar.exe')
VIEWS=('full','roof','entrada','sacadas','hero_vertical')

def main():
    assert APP.is_file()
    manifest=OUT/'final/manifest.json'
    known=json.loads(manifest.read_text()) if manifest.exists() else {'records':[]}
    current={r['variant']:{v['view'] for v in r['renders']} for r in known['records']}
    for variant in ('video_conservado','video_envelhecido'):
        missing=[v for v in VIEWS if v not in current.get(variant,set())]
        if not missing:continue
        env=os.environ.copy();env['REVIEW03_VARIANT']=variant;env['REVIEW03_VIEWS']=','.join(missing)
        log=OUT/('capture-'+variant+'-remaining.log')
        with log.open('w',encoding='utf-8') as stream:
            proc=subprocess.run([str(APP),'-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(Path(__file__).with_name('capture_final12.py'))],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=540)
        if proc.returncode:raise RuntimeError(str(log)+' exit '+str(proc.returncode))
        print('CAPTURED',variant,','.join(missing),flush=True)
    final=json.loads(manifest.read_text());assert len(final['records'])==2
    assert all({v['view'] for v in r['renders']}==set(VIEWS) for r in final['records'])
    print('TEN_CAPTURES_RECORDED',flush=True)

if __name__=='__main__':main()
