"""Build and audit two candidates in a new explicitly selected revision."""
import argparse, hashlib, json, os, platform, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REBUILDS = ROOT / 'output/industrial-cylinder-storage-cage/rebuilds'
DEPS = [HERE / name for name in ('rebuild_verify.py', 'build.py', 'audit.py', 'geometry.py', 'render.py', 'ownership.json')]
DEPS += [ROOT / name for name in ('ferramentas/workshop_service_batch/build.py', 'ferramentas/build_ak47_classic.py', 'ferramentas/workshop_service_batch/audit.py', 'ferramentas/workshop_interior/test_assets.py')]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def snapshot():
    return {path.relative_to(ROOT).as_posix(): sha(path) for path in DEPS}

def destination(value):
    root = REBUILDS.resolve()
    path = Path(value)
    if len(path.parts) == 1 and not path.is_absolute():
        path = root / path
    path = path.absolute()
    if path.parent.resolve() != root or path.name in ('', '.', '..'):
        raise ValueError('Revision must be a direct child of rebuilds')
    if os.path.lexists(path):
        raise FileExistsError('Revision already exists: ' + str(path))
    if not root.is_dir():
        raise FileNotFoundError('Rebuilds directory does not exist: ' + str(root))
    return path

def run(out, label, args):
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    proc = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, env=env)
    for suffix, text in (('stdout', proc.stdout), ('stderr', proc.stderr)):
        with (out / (label + '.' + suffix + '.txt')).open('x', encoding='utf8') as stream:
            stream.write(text)
    return {'argv': args, 'exit_code': proc.returncode, 'stdout': label + '.stdout.txt', 'stderr': label + '.stderr.txt'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision', help='New revision directory directly under rebuilds, or its name')
    args = parser.parse_args()
    try:
        out = destination(args.revision)
        before = snapshot()
        out.mkdir(exist_ok=False)
    except (OSError, ValueError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}))
        return 1
    report = {'runtime': {'python': sys.version, 'executable': sys.executable, 'platform': platform.platform()}, 'revision': str(out), 'snapshots': {'before': before}, 'runs': [], 'model_sha256': [], 'audits': [], 'passed': False}
    try:
        for i in (1, 2):
            model = out / str(i) / 'cage.glb'
            build = run(out, 'build' + str(i), [sys.executable, str(HERE / 'build.py'), str(model)])
            report['runs'].append(build)
            if build['exit_code'] == 0:
                report['model_sha256'].append(sha(model))
                audit = run(out, 'audit' + str(i), [sys.executable, str(HERE / 'audit.py'), str(model)])
                report['runs'].append(audit)
                evidence = model.with_suffix('.audit.json')
                if evidence.is_file():
                    data = json.loads(evidence.read_text(encoding='utf8'))
                    report['audits'].append({'path': str(evidence.relative_to(out)), 'sha256': sha(evidence), 'passed': data.get('passed') is True})
            report['snapshots']['between' if i == 1 else 'after'] = snapshot()
        report['passed'] = (len(report['runs']) == 4 and all(record['exit_code'] == 0 for record in report['runs']) and len(report['audits']) == 2 and all(audit['passed'] for audit in report['audits']) and len(report['model_sha256']) == 2 and len(set(report['model_sha256'])) == 1 and report['snapshots']['before'] == report['snapshots']['between'] == report['snapshots']['after'])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report['error'] = str(exc)
        try:
            report['snapshots']['after_error'] = snapshot()
        except OSError as snapshot_error:
            report['snapshot_error'] = str(snapshot_error)
    text = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    with (out / 'receipt.json').open('x', encoding='utf8') as stream:
        stream.write(text)
    print(text, end='')
    return 0 if report['passed'] else 1

if __name__ == '__main__':
    sys.exit(main())