"""Publication must reject missing recipe proof before running validators."""
import unittest
from unittest.mock import patch
import publish as p

class Publication(unittest.TestCase):
    def test_replacement_requires_exact_archived_unapproved_own_revision(self):
        self.assertTrue(hasattr(p,'validate_replacement'),'Revision replacement must have an exact archive guard')
        valid={'asset_id':p.ASSET_ID,'sha256':'prior','human_approval':'pending'}
        p.validate_replacement('prior','prior',valid)
        for current,archive,meta in [('foreign','prior',valid),('prior','other',valid),('prior','prior',dict(valid,asset_id='foreign')),('prior','prior',dict(valid,human_approval='accepted'))]:
            with self.assertRaises(ValueError):p.validate_replacement(current,archive,meta)
    def test_empty_dependencies_rejected_before_validator(self):
        repeat={'identical':True,'sha256':'fixture','build_script_sha256':'fixture','pipeline_sha256':'fixture','dependencies':{}}
        with patch.object(p,'claim',return_value={'token':'synthetic-fixture'}),patch.object(p,'sha',return_value='fixture'),patch.object(p,'read',return_value=repeat),patch.object(p.importlib.util,'spec_from_file_location',side_effect=RuntimeError('validator launched before proof')) as validator:
            rejected=False
            try:p.main()
            except ValueError as error:rejected='dependencies' in str(error)
            except RuntimeError:pass
            self.assertFalse(validator.called,'A validator was launched before rejecting missing recipe dependencies')
            self.assertTrue(rejected,'Missing recipe dependencies must be an explicit publication error')

if __name__=='__main__':unittest.main(verbosity=2)
