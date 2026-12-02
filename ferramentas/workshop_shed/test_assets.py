"""Audit the built GLB and fully decode embedded images with Pillow.

Run: python ferramentas/workshop_shed/test_assets.py [--compare PATH]
--compare compares bytes against a separately built GLB; it does not rebuild.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / 'assets/environment_3d/workshop_shed/galpao_oficina.glb'
OUT = ROOT / 'output/workshop-shed'
VALIDATOR = ROOT / 'ferramentas/soviet_housing/validate.py'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare', type=Path, help='independently rebuilt GLB to compare byte-for-byte')
    args = parser.parse_args()
    if not GLB.is_file():
        parser.error(f'Build the GLB first: {GLB}')
    try:
        from PIL import Image
    except ImportError:
        parser.error('Pillow is required (python -m pip install Pillow)')
    spec = importlib.util.spec_from_file_location('shed_readonly_audit', VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    audit = module.Audit(GLB)
    result = audit.run()
    images = []
    for i, image in enumerate(audit.doc.get('images', [])):
        try:
            if 'bufferView' in image:
                data = audit.view(image['bufferView'])[0]
                source = 'bufferView'
            elif image.get('uri', '').startswith('data:'):
                data = audit.read_uri(image['uri'])
                source = 'data URI'
            else:
                raise ValueError('image is not embedded')
            with Image.open(io.BytesIO(data)) as decoded:
                decoded.load()
                images.append({'index': i, 'source': source, 'format': decoded.format, 'size': list(decoded.size), 'mode': decoded.mode})
        except Exception as exc:
            result['errors'].append(f'image {i}: Pillow decode failed: {exc}')
    comparison = {'status': 'not tested', 'reason': 'No independently rebuilt GLB supplied; rebuild is not run by this script.'}
    if args.compare:
        try:
            original = hashlib.sha256(GLB.read_bytes()).hexdigest()
            rebuilt = hashlib.sha256(args.compare.read_bytes()).hexdigest()
            comparison = {'status': 'match' if original == rebuilt else 'different', 'original_sha256': original, 'comparison_sha256': rebuilt, 'comparison_path': str(args.compare)}
            if original != rebuilt:
                result['errors'].append('Independent GLB byte comparison differs')
        except OSError as exc:
            result['errors'].append(f'Comparison failed: {exc}')
            comparison = {'status': 'error', 'reason': str(exc)}
    if result['statistics']['meshes'] == 0 or result['statistics']['triangles'] == 0:
        result['errors'].append('No renderable triangles found')
    result['status'] = 'rejected' if result['errors'] else 'warnings' if result['warnings'] else 'passed'
    report = {'validator': 'soviet_housing Audit plus Pillow', 'asset': result, 'decoded_embedded_images': images, 'determinism': comparison, 'limitations': ['Not a full glTF schema or extension validator', 'No engine import or visual verification', 'Byte comparison requires an independently rebuilt GLB']}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'validation.json'
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"{result['status']}: {len(result['errors'])} errors, {len(result['warnings'])} warnings; report: {path}")
    return 1 if result['errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
