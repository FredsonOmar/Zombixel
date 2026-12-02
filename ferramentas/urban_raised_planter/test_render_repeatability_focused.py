"""Isolated guard tests; no candidate or delivery render is manufactured."""
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'output/urban-raised-planter'
spec = importlib.util.spec_from_file_location('repeat', HERE/'verify_repeatability.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

class Guards(unittest.TestCase):
    def test_recipe_omission_and_tamper(self):
        with tempfile.TemporaryDirectory(dir=OUT) as d:
            p = Path(d)
            (p/'recipe').write_bytes(b'a')
            (p/'helper').write_bytes(b'b')
            meta = {'recipe_hashes': {'recipe': hashlib.sha256(b'a').hexdigest()},
                    'dependency_hashes': {'helper': hashlib.sha256(b'b').hexdigest()}}
            with patch.object(r, 'HERE', p), patch.object(r, 'ROOT', p), patch.object(r, 'RECIPE', {'recipe'}), patch.object(r, 'DEPENDENCIES', {'helper'}):
                r.check_hashes(meta)
                with self.assertRaises(ValueError): r.check_hashes({**meta, 'recipe_hashes': {}})
                with self.assertRaises(ValueError): r.check_hashes({**meta, 'dependency_hashes': {}})
                (p/'helper').write_bytes(b'changed')
                with self.assertRaises(ValueError): r.check_hashes(meta)
    def test_path_escape(self):
        with self.assertRaises(ValueError): r.owned(ROOT/'outside.json')
    def test_renderer_rejects_failed_qa_before_import_or_render(self):
        with tempfile.TemporaryDirectory(dir=OUT) as d:
            p = Path(d)
            model = p/'fixture.glb'
            model.write_bytes(b'not a real model')
            qa = p/'qa.json'
            qa.write_text(json.dumps({'passed': False, 'sha256': hashlib.sha256(model.read_bytes()).hexdigest()}))
            dest = p/'renders'
            command = ['C:/Program Files/Mixar/mixar.exe', '-b', '--factory-startup', '--python-exit-code', '5', '--python', str(HERE/'render.py'), '--', '--glb', str(model), '--qa', str(qa), '--renders', str(dest)]
            run = subprocess.run(command, capture_output=True, text=True, timeout=90)
            self.assertNotEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn('QA must pass', run.stdout + run.stderr)
            self.assertFalse(dest.exists())

if __name__ == '__main__': unittest.main()
