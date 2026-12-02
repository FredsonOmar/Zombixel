"""No-write builder routing and exact own-stem preservation checks."""
from pathlib import Path
import importlib.util,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
class BeforeGeneration(RuntimeError):pass
class Builder(unittest.TestCase):
    def module(self):
        path=HERE/'build.py';self.assertTrue(path.is_file(),'Owned producer not implemented')
        s=importlib.util.spec_from_file_location('pump_routing',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    def test_fresh_own_target_reaches_identity_guard(self):
        b=self.module()
        with tempfile.TemporaryDirectory(dir='C:/Users/Freds/AppData/Local/hermes/cache/scratch') as d:
            stage=Path(d)
            with patch.object(b,'ROOT',stage.parent),patch.object(b,'STAGING',stage),patch.object(b,'guard',side_effect=BeforeGeneration),patch.object(b.sys,'argv',['build.py','--output',str(stage/'raw-a.glb')]):
                with self.assertRaises(BeforeGeneration):b.main()
    def test_every_reserved_stem_suffix_blocks(self):
        b=self.module()
        for suffix in ('.glb','.build.json','.checkpoint.json','.audit.json','.notes.txt'):
            with tempfile.TemporaryDirectory(dir='C:/Users/Freds/AppData/Local/hermes/cache/scratch') as d:
                stage=Path(d);p=stage/('raw-a'+suffix);p.write_bytes(b'preserved')
                with patch.object(b,'ROOT',stage.parent),patch.object(b,'STAGING',stage),patch.object(b,'guard',side_effect=AssertionError('No identity access before collision')),patch.object(b.sys,'argv',['build.py','--output',str(stage/'raw-a.glb')]):
                    with self.assertRaises(FileExistsError):b.main()
                self.assertEqual(p.read_bytes(),b'preserved')
    def test_other_stem_does_not_block(self):
        b=self.module()
        with tempfile.TemporaryDirectory(dir='C:/Users/Freds/AppData/Local/hermes/cache/scratch') as d:
            stage=Path(d);(stage/'historical.notes.txt').write_text('preserve')
            self.assertFalse(b.evidence_exists(stage/'raw-a.glb'))
    def test_output_outside_own_stage_blocks_before_guard(self):
        b=self.module()
        with patch.object(b,'guard',side_effect=AssertionError('Guard must not run')),patch.object(b.sys,'argv',['build.py','--output',str(HERE/'escape.glb')]):
            with self.assertRaises(ValueError):b.main()
if __name__=='__main__':unittest.main(verbosity=2)
