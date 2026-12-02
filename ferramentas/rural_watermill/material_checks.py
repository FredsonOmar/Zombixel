"""Read-only decoded material/source identity for the static watermill GLB."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result

def inspect(doc, pictures, sources):
    records = []
    expected = {(s['asset_id'], s['role']): s for s in sources}
    used = set()
    def image_for(slot):
        assert slot.get('texCoord', 0) == 0
        texture = doc['textures'][slot['index']]
        return pictures[texture['source']]
    for material in doc['materials']:
        ident = material.get('name')
        if ident not in {key[0] for key in expected}:
            assert ident == 'blank dark iron', 'Unexpected material: ' + str(ident)
            continue
        pbr = material['pbrMetallicRoughness']
        checks = {}
        for role, slot in [('diffuse', pbr['baseColorTexture']), ('normal_opengl', material['normalTexture']),
                           ('roughness', pbr['metallicRoughnessTexture'])]:
            source = expected[(ident, role)]; path = ROOT / source['path']
            assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']
            with Image.open(path) as decoded:
                decoded.load()
                original = np.asarray(decoded.convert('L' if role == 'roughness' else 'RGB'))
            embedded = image_for(slot)
            if role == 'roughness':
                actual = embedded[:, :, 1]
                # core-glTF multiplies the B channel by metallicFactor; a white
                # unused channel is valid when that scalar is explicitly zero.
                checks['zero_effective_metallicity'] = bool(np.all(embedded[:, :, 2].astype(float) * pbr.get('metallicFactor', 1) == 0))
            else:
                actual = embedded[:, :, :3]
            checks[role + '_decoded_pixels_match'] = bool(original.shape == actual.shape and np.array_equal(original, actual))
            used.add((ident, role))
        checks['untinted_base'] = pbr.get('baseColorFactor', [1, 1, 1, 1]) == [1, 1, 1, 1]
        checks['roughness_factor'] = pbr.get('roughnessFactor', 1) == 1
        checks['normal_strength'] = abs(material['normalTexture'].get('scale', 1) - .22) < 1e-6
        records.append({'material': ident, 'checks': checks, 'passed': all(checks.values())})
    return {'passed': len(records) == 4 and used == set(expected) and all(r['passed'] for r in records),
            'materials': records, 'source_maps_consumed': len(used),
            'scope': 'Decoded base/normal RGB and packed roughness G pixels; metallic B and factors. Not appearance or license clearance.'}

def check(path):
    resource = load_module('watermill_material_resource', ROOT / 'ferramentas/forest_lookout_tower/validate.py')
    audit = resource.Audit(path.read_bytes())
    pictures = []
    for image in audit.doc['images']:
        _, payload = audit.view(image['bufferView'])
        with Image.open(io.BytesIO(payload)) as decoded:
            decoded.load(); pictures.append(np.asarray(decoded.convert('RGB')))
    sources = json.loads((ROOT / 'output/rural-watermill/sources.json').read_text(encoding='utf8'))
    result = inspect(audit.doc, pictures, sources)
    changed = copy.deepcopy(audit.doc)
    first = next(m for m in changed['materials'] if 'normalTexture' in m)
    first['normalTexture']['index'] = first['pbrMetallicRoughness']['baseColorTexture']['index']
    wrong_texture = inspect(changed, pictures, sources)
    changed = copy.deepcopy(audit.doc)
    first = next(m for m in changed['materials'] if 'normalTexture' in m)
    first['pbrMetallicRoughness']['roughnessFactor'] = .2
    wrong_factor = inspect(changed, pictures, sources)
    result['negative_controls'] = {'wrong_normal_texture_rejected': not wrong_texture['passed'],
                                   'wrong_roughness_factor_rejected': not wrong_factor['passed']}
    result['passed'] = result['passed'] and all(result['negative_controls'].values())
    result['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path); parser.add_argument('report', type=Path)
    args = parser.parse_args(); result = check(args.model)
    args.report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
