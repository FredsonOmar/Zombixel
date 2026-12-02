"""One bounded regression admission; preserves central STOP and other jobs."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
CENTRAL = Path('C:/Projects/regression-automation')
OUT = ROOT / 'output/continuous-structure-sequence'
sys.path.insert(0, str(CENTRAL))
from automation import ProcessLock


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    record = {'command': 'python .regression/run.py', 'started_at': time.time(), 'status': 'blocked', 'launched': False, 'code': 2}
    try:
        if (CENTRAL / 'state/STOP').exists():
            record['reason'] = 'Central STOP exists; preserved without change'
            return 2
        with ProcessLock(CENTRAL / 'state/execution.lock') as lock:
            if not lock.acquired:
                record['reason'] = 'Central execution lock occupied; no wait or interruption'
                return 2
            # Recheck STOP inside the lock before any engine can be started.
            if (CENTRAL / 'state/STOP').exists():
                record['reason'] = 'Central STOP appeared before launch; preserved'
                return 2
            flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
            with (OUT / 'regression.log').open('w', encoding='utf-8') as log:
                child = subprocess.Popen([sys.executable, str(ROOT / '.regression/run.py')], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
                record.update(launched=True, pid=child.pid)
                try:
                    code = child.wait(timeout=300)
                    record.update(status='passed' if code == 0 else 'failed' if code == 1 else 'blocked', code=code)
                except subprocess.TimeoutExpired:
                    if os.name == 'nt':
                        killed = subprocess.run(['C:/Windows/System32/taskkill.exe', '/PID', str(child.pid), '/T', '/F'], capture_output=True, text=True)
                        record['termination'] = {'code': killed.returncode, 'stdout': killed.stdout, 'stderr': killed.stderr}
                    else:
                        child.terminate()
                    child.wait(timeout=15)
                    record.update(status='incomplete', code=1, reason='Bounded 300-second run expired; no GREEN claim')
            return record['code']
    finally:
        record['ended_at'] = time.time()
        (OUT / 'regression-attempt.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(record, ensure_ascii=False))


if __name__ == '__main__':
    raise SystemExit(main())
