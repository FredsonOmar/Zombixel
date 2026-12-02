"""English-only print correction: preserve mesh and verify embedded pixels."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import prints

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting'
PRIOR = ROOT / 'output/hospital-wayfinding-lighting/prior-ptbr/assets'
SCRATCH = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')
spec = importlib.util.spec_from_file_location('english_glb_audit', ROOT / 'ferramentas/fuel_station/validate.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def read_model(path):
    audit = validator.Audit(path)
    result = audit.run()
    if result['errors'] or result['warnings']:
        raise AssertionError(result)
    return audit


class EnglishSignTests(unittest.TestCase):
    def test_english_labels_and_saved_pngs(self):
        with tempfile.TemporaryDirectory(prefix='english-sign-check-', dir=SCRATCH) as temp:
            with patch.object(prints, '_direction', wraps=prints._direction) as direction, patch.object(prints, '_center', wraps=prints._center) as center:
                files = prints.generate(Path(temp))
            self.assertEqual([c.args[0] for c in direction.call_args_list], ['RECEPTION', 'WARD', 'EXAM ROOMS', 'LABORATORY', 'STAIRS', 'EXIT'])
            centered = [c.args[2] for c in center.call_args_list]
            self.assertEqual(centered, ['FLOOR', '1', 'FLOOR', '2', 'EXIT', 'STAIRS', 'FIRST AID'])
            self.assertEqual(len(files), 11)
            for file in files:
                self.assertEqual(file.read_bytes(), (ASSETS / 'prints' / file.name).read_bytes(), file.name)

    def test_prints_are_embedded_in_actual_glbs(self):
        models = sorted(p for p in ASSETS.glob('*.glb') if 'fixture__' not in p.name)
        self.assertEqual(len(models), 11)
        for model in models:
            audit = read_model(model)
            self.assertEqual(len(audit.doc['images']), 1)
            image = audit.doc['images'][0]
            data = audit.view(image['bufferView'])[0]
            source = ASSETS / 'prints' / (model.stem.replace('__', '_') + '.png')
            with Image.open(io.BytesIO(data)) as embedded, Image.open(source) as expected:
                embedded.load(); expected.load()
                self.assertEqual(embedded.convert('RGB').tobytes(), expected.convert('RGB').tobytes(), model.name)

    def test_geometry_attributes_and_luminaires_preserved(self):
        models = sorted(ASSETS.glob('*.glb'))
        self.assertEqual(len(models), 15)
        for model in models:
            previous = PRIOR / model.name
            if 'fixture__' in model.name:
                self.assertEqual(hashlib.sha256(model.read_bytes()).digest(), hashlib.sha256(previous.read_bytes()).digest(), model.name)
                continue
            current, old = read_model(model), read_model(previous)
            self.assertEqual(current.doc['nodes'], old.doc['nodes'], model.name)
            self.assertEqual(len(current.doc['meshes']), len(old.doc['meshes']))
            for mesh, prior in zip(current.doc['meshes'], old.doc['meshes']):
                self.assertEqual(len(mesh['primitives']), len(prior['primitives']))
                for primitive, old_primitive in zip(mesh['primitives'], prior['primitives']):
                    self.assertEqual(set(primitive['attributes']), set(old_primitive['attributes']))
                    for attribute, index in primitive['attributes'].items():
                        self.assertEqual(current.accessor(index)[1], old.accessor(old_primitive['attributes'][attribute])[1], (model.name, attribute))
                    self.assertEqual(current.accessor(primitive['indices'])[1], old.accessor(old_primitive['indices'])[1])


if __name__ == '__main__':
    unittest.main(verbosity=2)
