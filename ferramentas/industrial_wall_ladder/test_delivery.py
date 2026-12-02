"""Pre-publication guard and adapter tests. Fixtures are not ladder validation."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/industrial-wall-ladder/viewer'

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

p = module('ladder_publisher', HERE / 'publish.py')
v = module('ladder_viewer', HERE / 'review.py')

class Guards(unittest.TestCase):
    def test_foreign_owner_rejected_before_any_model_access(self):
        with patch.object(p, 'load', return_value={'asset_id': 'industrial_wall_ladder', 'owner': 'foreign'}), patch.object(p, 'sha', side_effect=AssertionError('model access')):
            with self.assertRaisesRegex(ValueError, 'owner mismatch'):
                p.validate(*([Path('missing')] * 6))

    def test_empty_and_missing_helper_rejected_before_hash(self):
        good = {dep: 'a' * 64 for dep in p.BUILD_DEPS}
        with patch.object(p, 'sha', side_effect=AssertionError('hash access')):
            with self.assertRaisesRegex(ValueError, 'mandatory dependency missing'):
                p.verify_deps({}, p.BUILD_DEPS)
            without_helper = {k: val for k, val in good.items() if k != 'ferramentas/workshop_service_batch/build.py'}
            with self.assertRaisesRegex(ValueError, 'mandatory dependency missing'):
                p.verify_deps(without_helper, p.BUILD_DEPS)

    def test_valid_real_recipe_and_alias_conflict(self):
        deps = {x: p.sha(ROOT / x) for x in p.BUILD_DEPS}
        p.verify_deps(deps, p.BUILD_DEPS)
        deps[str(ROOT / p.BUILD_DEPS[0])] = 'f' * 64
        with self.assertRaisesRegex(ValueError, 'conflicting dependency aliases'):
            p.normalize(deps, p.BUILD_DEPS)

    def test_missing_canonical_fails_closed(self):
        with tempfile.TemporaryDirectory(dir=OUT) as folder, patch.object(v, 'ASSETS', Path(folder)):
            with self.assertRaisesRegex(ValueError, 'Expected exactly one canonical GLB'):
                v.prepare()

    def test_adapter_actual_ui_with_foreign_fixture_not_ladder(self):
        fixture = ROOT / 'assets/environment_3d/industrial_u_guard/defensa_u.glb'
        sidecar = fixture.with_suffix('.asset.json')
        with tempfile.TemporaryDirectory(dir=OUT) as folder:
            d = Path(folder)
            shutil.copyfile(fixture, d / 'escada_vertical.glb')
            shutil.copyfile(sidecar, d / 'escada_vertical.asset.json')
            with patch.object(v, 'ASSETS', d), patch.object(v, 'OUT', d):
                routes, meta = v.prepare()
            runtime = routes['/ui/viewer.js'][0]
            self.assertIn(b'n.receiveShadow=true', runtime)
            self.assertIn(b'key.shadow.camera.far=lightDistance+radius*3', runtime)
            self.assertIn(b'fitDistance=radius/Math.sin', runtime)
            self.assertIn(b'Escada vertical', routes['/'][0])
            self.assertEqual(routes['/asset.glb'][0], fixture.read_bytes())
            self.assertEqual(meta['sha256'], p.sha(fixture))

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    unittest.main(verbosity=2)
