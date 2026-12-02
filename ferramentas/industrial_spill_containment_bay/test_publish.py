"""Read-only negative recipe gates; no canonical writes."""
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('spill_publisher', HERE/'publish.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

class RecipeGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe = json.loads((p.O/'repeatability.json').read_text(encoding='utf8'))['snapshots'][0]

    def test_actual_recipe(self):
        self.assertEqual(len(p.normalized(self.recipe)), len(p.REQUIRED))

    def test_empty_recipe_red(self):
        with self.assertRaisesRegex(p.GateError, 'empty recipe'):
            p.normalized({})

    def test_missing_helper_red(self):
        helper = (p.R/'ferramentas/workshop_service_batch/build.py').resolve()
        recipe = {k:v for k,v in self.recipe.items() if (p.R/Path(k.replace('\\','/'))).resolve() != helper}
        self.assertEqual(len(recipe), len(self.recipe)-1)
        with self.assertRaisesRegex(p.GateError, 'missing required recipe dependency'):
            p.normalized(recipe)

    def test_conflicting_alias_red(self):
        recipe = dict(self.recipe)
        recipe[str((p.R/p.REQUIRED[0]).resolve())] = '0'*64
        with self.assertRaisesRegex(p.GateError, 'conflicting dependency aliases'):
            p.normalized(recipe)

if __name__ == '__main__': unittest.main()
