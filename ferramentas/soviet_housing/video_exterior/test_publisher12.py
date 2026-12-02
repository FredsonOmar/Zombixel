"""Publisher must reject empty/incomplete recipe receipts before canonical writes."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('publish12_gate',Path(__file__).with_name('publish_review12.py'))
pub=importlib.util.module_from_spec(spec);spec.loader.exec_module(pub)

class RecipeGate12(unittest.TestCase):
    def check_rejected(self,remove):
        original=json.loads
        def load(text,*args,**kwargs):
            data=original(text,*args,**kwargs)
            if isinstance(data,dict) and data.get('fresh_process') and 'source_hashes' in data:
                data['source_hashes']=dict(data['source_hashes'])
                if remove is None:data['source_hashes'].clear()
                else:data['source_hashes'].pop(remove)
            return data
        with patch.object(pub.json,'loads',load):
            with self.assertRaisesRegex(AssertionError,'Incomplete reconstruction recipe receipt'):
                pub.verify()

    def test_empty_recipe_rejected(self):
        self.check_rejected(None)

    def test_missing_builder_rejected(self):
        self.check_rejected('ferramentas/soviet_housing/video_exterior/build.py')

if __name__=='__main__':unittest.main(verbosity=2)
