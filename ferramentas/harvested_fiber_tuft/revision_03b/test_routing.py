"""Fresh own revision stems are allowed, preserved evidence is not."""
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import build
class BeforeGeneration(RuntimeError):pass
class Routing(unittest.TestCase):
    def test_explicit_fresh_stem_reaches_guard(self):
        with tempfile.TemporaryDirectory(dir='C:/Users/Freds/AppData/Local/hermes/cache/scratch') as d:
            stage=Path(d)
            with patch.object(build,'ROOT',stage.parent),patch.object(build,'STAGING',stage),patch.object(build,'guard',side_effect=BeforeGeneration),patch.object(build.sys,'argv',['build.py','--output',str(stage/'raw-build-a.glb')]):
                with self.assertRaises(BeforeGeneration):build.main()
if __name__=='__main__':unittest.main(verbosity=2)
