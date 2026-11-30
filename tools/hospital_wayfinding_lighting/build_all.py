"""Complete reproducible entry: original prints, Mixar export, guarded audit, collection."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from prints import generate

ROOT = Path(__file__).resolve().parents[2]
TOOL = Path(__file__).parent
OUT = ROOT / 'output/hospital-wayfinding-lighting'
ASSETS = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting'


def main():
    rounds = 2 if '--repeatability' in sys.argv else 1
    generate(ASSETS / 'prints')
    mixar = Path('C:/Program Files/Mixar/mixar.exe')
    if not mixar.is_file():
        raise FileNotFoundError(mixar)
    OUT.mkdir(parents=True, exist_ok=True)
    scope = json.loads((TOOL / 'manifest.json').read_text(encoding='utf-8'))
    slugs = [i['id'] + '__' + state for i in scope['items'] for state in i['states']]
    histories = []
    for index in range(rounds):
        log = OUT / ('build-complete-' + str(index + 1) + '.log')
        with log.open('w', encoding='utf-8') as stream:
            result = subprocess.run([str(mixar), '-b', '--factory-startup', '--python-exit-code', '5', '--python', str(TOOL / 'build.py')], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=180)
        if result.returncode:
            raise RuntimeError('Build/export/audit failed; inspect ' + str(log))
        hashes = {s: hashlib.sha256((ASSETS / (s + '.glb')).read_bytes()).hexdigest() for s in slugs}
        histories.append(hashes)
    if rounds == 2:
        record = {'rounds': histories, 'byte_identical': histories[0] == histories[1], 'build_py_sha256': hashlib.sha256((TOOL / 'build.py').read_bytes()).hexdigest(), 'prints_py_sha256': hashlib.sha256((TOOL / 'prints.py').read_bytes()).hexdigest()}
        (OUT / 'determinism.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
        if not record['byte_identical']:
            raise ValueError('Fresh-process rebuild changed an artifact')
    collected = subprocess.run([sys.executable, str(TOOL / 'collect.py')], cwd=ROOT, timeout=90)
    return collected.returncode


if __name__ == '__main__':
    raise SystemExit(main())
