"""Offline ownership and helper receipt controls; never generates geometry."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch
T=Path(__file__).resolve().parent

def load(name):
    spec=importlib.util.spec_from_file_location('pods_guard_'+name,T/(name+'.py'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

class RecipeGuards(unittest.TestCase):
    def test_actual_builder_published_claim(self):
        build=load('build')
        original=Path.read_text
        def mocked(p,*a,**kw):
            data=original(p,*a,**kw)
            if p==T/'ownership.json':
                d=json.loads(data);d['status']='published_for_visual_review_not_engine_integrated';return json.dumps(d)
            return data
        with patch.object(Path,'read_text',mocked):build.claim()
    def test_actual_builder_foreign_and_released_rejected(self):
        build=load('build');original=Path.read_text
        for key,value in [('owner','foreign'),('asset_id','foreign'),('token','foreign'),('status','released')]:
            def mocked(p,*a,**kw):
                data=original(p,*a,**kw)
                if p==T/'ownership.json':
                    d=json.loads(data);d[key]=value;return json.dumps(d)
                return data
            with self.subTest(key=key),patch.object(Path,'read_text',mocked):
                with self.assertRaises(RuntimeError):build.claim()
    def test_used_clipper_required_in_both_hash_sets(self):
        helper='ferramentas/park_drinking_fountain/validate_supports.py'
        for name in ['build_all','verify_repeatability']:
            with self.subTest(module=name):self.assertIn(helper,load(name).DEPENDENCIES)

if __name__=='__main__':unittest.main(verbosity=2)
