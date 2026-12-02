"""Fresh review10 build after output/owner correction; leave worker evidence intact."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-10'
DEST = OUT / 'parent-rebuild10'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    if DEST.exists():
        raise RuntimeError('Refusing to overwrite fresh rebuild directory')
    snapshot = json.loads((OUT / 'baseline-review09/snapshot.json').read_text())
    protected = json.loads((OUT.parent / 'protected-before.json').read_text())
    inputs = list((ROOT / 'ferramentas/soviet_housing/video_exterior').glob('*.py'))
    inputs.extend(ROOT / 'ferramentas/soviet_housing' / name for name in ('build.py', 'materials.py', 'rooftop.py', 'finishes.py') if (ROOT / 'ferramentas/soviet_housing' / name).exists())
    inputs.append(ROOT / 'ferramentas/build_ak47_classic.py')
    observed = {str(ROOT / rel): sha(ROOT / rel) for rel in snapshot}
    observed.update({path: sha(path) for path in protected})
    observed.update({str(path): sha(path) for path in inputs})
    candidates = sorted((OUT / 'candidate').glob('*.glb'))
    assert len(candidates) == 2
    before = {p.name: sha(p) for p in candidates}
    env = os.environ.copy()
    env['HOUSING10_OUT'] = str(DEST)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    proc = subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('build.py'))], cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (OUT / 'parent-rebuild10.log').write_text('exit_code: ' + str(proc.returncode) + '\n' + proc.stdout + '\n' + proc.stderr, encoding='utf-8')
    if proc.returncode:
        raise RuntimeError('Fresh build failed; inspect parent-rebuild10.log')
    models = []
    for p in candidates:
        now = sha(p)
        rebuilt = sha(DEST / p.name)
        assert before[p.name] == now == rebuilt, p.name
        models.append({'candidate': str(p), 'rebuilt': str(DEST / p.name), 'sha256': now})
    for path, expected in observed.items():
        assert sha(path) == expected, path
    for entry in snapshot.values():
        assert sha(entry['snapshot']) == entry['sha256']
    assert all(sha(path) == value for path, value in protected.items())
    report = {'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'exit_code': proc.returncode, 'fresh_process': True, 'identical': True, 'models': models, 'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs}, 'observed_unchanged': observed, 'snapshot_count': len(snapshot), 'protected_count': len(protected), 'scope': 'Output routing and current ownership guard changed; generated GLBs remain byte-identical to inspected worker exports.', 'limitations': ['One fresh local rebuild; not a certification or Godot runtime test.', 'Pre/post hashes do not prove absence of transient writes.']}
    target = OUT / 'parent-determinism10.json'
    if target.exists():
        raise RuntimeError('Immutable parent rebuild receipt already exists')
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'receipt': str(target), 'models': models, 'identical': True, 'snapshot_count': len(snapshot), 'protected_count': len(protected)}, indent=2))

if __name__ == '__main__':
    main()
