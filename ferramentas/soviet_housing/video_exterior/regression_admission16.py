"""Respect central STOP before attempting the existing regression runner."""
import importlib.util,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-16'
CENTRAL=Path('C:/Projects/regression-automation');STOP=CENTRAL/'state/STOP'

def main():
    target=OUT/'regression-admission16.json';assert not target.exists()
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    record={'command':[sys.executable,'.regression/run.py'],'status':'blocked','launched':False,'code':2,'started_at':time.time()}
    try:
        if STOP.exists():
            record['reason']='Central STOP exists; preserved. Runner not launched; no gameplay/import GREEN claim.'
            return 2
        spec=importlib.util.spec_from_file_location('_central_camera16',CENTRAL/'automation.py');module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        with module.ProcessLock(CENTRAL/'state/execution.lock') as lock:
            if not lock.acquired:
                record['reason']='Central execution lock occupied; no wait, removal or process interruption.';return 2
            if STOP.exists():
                record['reason']='Central STOP appeared before launch; preserved.';return 2
            # Existing runner owns subprocess limits and cleanup; do not replace it.
            with (OUT/'regression16.log').open('w',encoding='utf-8') as log:
                child=subprocess.Popen(record['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                record.update(launched=True,pid=child.pid);code=child.wait()
                record.update(code=code,status='passed' if code==0 else 'failed' if code==1 else 'blocked')
            return code
    finally:
        record.update(ended_at=time.time(),stop_present=STOP.exists())
        target.write_text(json.dumps(record,indent=2),encoding='utf-8');print(json.dumps(record,indent=2))
if __name__=='__main__':raise SystemExit(main())
