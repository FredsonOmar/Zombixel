"""Prove the acceptance contract cannot follow a jointly shifted recipe/model."""
from pathlib import Path
import copy,importlib.util,json,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Independence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=load('fiber_contract_q',HERE/'check_geometry.py');cls.nodes,_=cls.q.read_scene(ROOT/'assets/environment_3d/harvested_fiber_tuft/revision_03/fibras_colhidas.glb')
    def test_shared_recipe_cannot_authorize_x_translation(self):
        source=json.loads((HERE/'nominal.json').read_text(encoding='utf8'))
        for part in source['parts']:
            for section in part['sections']:section['center'][0]+=.001
        shifted=[(name,[(mat,f+[.001,0,0]) for mat,f in prim]) for name,prim in self.nodes]
        self.assertTrue(self.q.inspect(shifted,source)['passed'],'Counterexample must actually pass the old recipe-matching gate')
        path=HERE/'parent_contract.py';self.assertTrue(path.exists(),'Separate parent-only acceptance formulas are missing')
        parent=load('fiber_parent_independence',path)
        self.assertFalse(self.q.inspect(shifted,parent.acceptance_spec())['passed'],'Independently fixed reviewed positions must reject jointly shifted recipe/model')
    def test_existing_canonical_matches_parent_formula(self):
        path=HERE/'parent_contract.py';self.assertTrue(path.exists(),'Separate parent-only acceptance formulas are missing')
        parent=load('fiber_parent_current',path);report=self.q.inspect(self.nodes,parent.acceptance_spec())
        self.assertTrue(report['passed'],report['errors']);self.assertEqual(len(report['strands']),64);self.assertEqual(len(report['separation_pairs']),2016)
    def test_parent_formula_has_no_producer_reads(self):
        path=HERE/'parent_contract.py';self.assertTrue(path.exists())
        import ast
        tree=ast.parse(path.read_text(encoding='utf8'))
        forbidden={'open','read_text','read_bytes','make_spec'}
        for node in ast.walk(tree):
            if isinstance(node,ast.Call):
                name=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ''
                self.assertNotIn(name,forbidden,'Parent formula must not read producer arrays or call producer generator')
if __name__=='__main__':unittest.main(verbosity=2)
