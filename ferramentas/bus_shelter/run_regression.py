"""Run required regression only while owning the central execution lock."""
from pathlib import Path
import importlib.util
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('_central_lock', 'C:/Projects/regression-automation/automation.py')
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
with module.ProcessLock(Path('C:/Projects/regression-automation/state/execution.lock')) as lock:
    if not lock.acquired:
        print('BLOCKED: central execution lock occupied; no processes stopped.', flush=True)
        sys.exit(2)
    result = subprocess.run([sys.executable, '.regression/run.py'], cwd=ROOT)
    sys.exit(result.returncode)
