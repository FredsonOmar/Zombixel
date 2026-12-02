"""Small real-readback controls, not campaign or aesthetic acceptance."""
from pathlib import Path
import importlib.util,json,os,shutil,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=ROOT/'output/commercial-office-tower/revision-08'
spec=importlib.util.spec_from_file_location('qualified_uv08',HERE/'qualify_uv.py');qualify=importlib.util.module_from_spec(spec);spec.loader.exec_module(qualify)
class UVReadbackControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='commercial-uv08-controls-',dir='C:/CommandDeck/hermes/cache/scratch')
        cls.root=Path(cls.temp.name);(cls.root/'godot-inspection').mkdir();(cls.root/'probe').mkdir()
        os.link(OUT/'godot-inspection/model.glb',cls.root/'godot-inspection/model.glb')
        for p in (OUT/'attempt-04').glob('*-arrays.json'):shutil.copy2(p,cls.root/'probe'/p.name)
        cls.old=qualify.OUT;qualify.OUT=cls.root
    @classmethod
    def tearDownClass(cls):qualify.OUT=cls.old;cls.temp.cleanup()
    def test_actual_readback_green(self):
        result=qualify.qualify('probe');self.assertTrue(result['passed']);self.assertEqual(len(result['meshes']),9)
    def mutate_and_reject(self,edit,reason):
        p=self.root/'probe/Floor_00_FacadePier-arrays.json';original=p.read_bytes();data=json.loads(original);edit(data);p.write_text(json.dumps(data),encoding='utf8')
        try:
            with self.assertRaisesRegex(AssertionError,reason):qualify.qualify('probe')
        finally:p.write_bytes(original)
    def test_wrong_channels_red(self):
        def edit(d):d['uv'],d['uv2']=d['uv2'],d['uv']
        self.mutate_and_reject(edit,'swapped UV mapping not proven')
    def test_missing_position_red(self):
        def edit(d):d['positions'][0][0]+=1.0
        self.mutate_and_reject(edit,'native position outside storage budget')
if __name__=='__main__':unittest.main(verbosity=2)
