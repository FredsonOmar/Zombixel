"""Publish inspected staging only after matching audits, renders and ownership."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import tempfile
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/plaza-clock-tower'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomic_new_or_same(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError(f'Refusing different canonical revision: {path}')
        return
    fd, temporary = tempfile.mkstemp(prefix=path.name+'.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if Path(temporary).read_bytes() != data:
            raise ValueError('Temporary file verification failed')
        if path.exists():
            raise FileExistsError('Canonical path appeared during publication')
        os.replace(temporary, path)
    finally:
        if Path(temporary).exists():
            Path(temporary).unlink()


def main():
    claim = json.loads((ROOT / 'ferramentas/plaza_clock_tower/ownership.json').read_text(encoding='utf-8'))
    assert (claim['asset_id'], claim['owner']) == ('plaza_clock_tower', 'water-tower-footbridge-continuous-structures')
    candidate = OUT / 'corrected.glb'
    raw = candidate.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    spec = importlib.util.spec_from_file_location('clock_publish_audit', ROOT / 'ferramentas/roadside_return_point/audit.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.RoadAudit(candidate).run()
    assert result['status'] == 'PASS' and not result['errors'] and not result['warnings']
    (OUT / 'publication-audit.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    for name, key in [('roof-check.json', 'model_sha256'), ('geometry-check.json', 'glb_sha256')]:
        report = json.loads((OUT / name).read_text(encoding='utf-8'))
        assert report[key] == digest and report['status'] == 'PASS'
    records = json.loads((OUT / 'renders/renders.json').read_text(encoding='utf-8'))
    assert len(records) == 4 and {entry['view'] for entry in records} == {'geral', 'oposto', 'cobertura', 'mostrador'}
    for entry in records:
        assert entry['glb_sha256'] == digest
        image_path = ROOT / entry['path']
        assert sha(image_path) == entry['sha256']
        with Image.open(image_path) as image:
            image.load()
    meta = json.loads((OUT / 'corrected.asset.json').read_text(encoding='utf-8'))
    assert meta['sha256'] == digest
    assert len(result['geometry_evidence']['instances']) == meta['meshes']
    for source in meta['sources']:
        path = ROOT / source['path']
        assert sha(path) == source['sha256']
    folder = ROOT / 'assets/environment_3d/plaza_clock_tower'
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / 'torre_relogio.glb'
    meta.update(file=target.name, status='published_for_visual_review_not_engine_integrated', bounds_gltf_y_up=result['geometry_evidence']['bounds'])
    atomic_new_or_same(target, raw)
    atomic_new_or_same(target.with_suffix('.asset.json'), (json.dumps(meta, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    assert sha(target) == digest
    normalized = {'model_sha256': digest, 'renderer': 'Mixar Cycles; reimported GLB', 'images': [{key: value for key, value in entry.items() if key != 'glb_sha256'} for entry in records]}
    (OUT / 'render-manifest.json').write_text(json.dumps(normalized, indent=2)+'\n', encoding='utf-8')
    print('PUBLISHED', target, digest, meta['meshes'], meta['triangles'])


if __name__ == '__main__':
    main()
