"""Validate CLI routing and ownership before bpy import or model generation."""
from pathlib import Path
import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch
import build

class BeforeGeneration(RuntimeError):pass

class Routing(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='hose-routing-',dir='C:/Users/Freds/AppData/Local/hermes/cache/scratch')
        self.addCleanup(self.temp.cleanup);self.stage=Path(self.temp.name)
    def call(self,path):
        with patch.object(build,'ROOT',self.stage.parent),patch.object(build,'STAGING',self.stage),patch.object(build.sys,'argv',['build.py','--','--output',str(path)]):build.main()
    def test_missing_output_has_no_default(self):
        with patch.object(build.sys,'argv',['build.py']),contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as e:build.main()
        self.assertEqual(e.exception.code,2);self.assertEqual(list(self.stage.iterdir()),[])
    def test_explicit_fresh_output_ignores_historical_checkpoint(self):
        old=self.stage/'checkpoint.json';old.write_text('historical checkpoint')
        caught=None
        with patch.object(build,'guard',side_effect=BeforeGeneration):
            try:self.call(self.stage/'fresh.glb')
            except Exception as error:caught=error
        self.assertIsInstance(caught,BeforeGeneration,'A historical checkpoint must not block a fresh own target before the guard')
        self.assertEqual(old.read_text(),'historical checkpoint');self.assertEqual([p.name for p in self.stage.iterdir()],['checkpoint.json'])
    def test_outside_and_wrong_extension_rejected_before_guard(self):
        for p in (self.stage.parent/'foreign.glb',self.stage/'foreign.txt',self.stage/'nested'/'foreign.glb'):
            with patch.object(build,'guard') as guard:
                with self.assertRaises(ValueError):self.call(p)
                guard.assert_not_called()
    def test_existing_target_rejected_before_guard(self):
        p=self.stage/'existing.glb';p.write_bytes(b'protected')
        with patch.object(build,'guard') as guard:
            with self.assertRaises(FileExistsError):self.call(p)
            guard.assert_not_called()
        self.assertEqual(p.read_bytes(),b'protected')
    def test_any_same_stem_evidence_rejected_before_guard(self):
        for suffix in ('.build.json','.checkpoint.json','.audit.json','.extra.json','.notes.txt'):
            p=self.stage/('reserved'+suffix);p.write_text('protected')
            with patch.object(build,'guard') as guard:
                with self.assertRaises(FileExistsError):self.call(self.stage/'reserved.glb')
                guard.assert_not_called()
            self.assertEqual(p.read_text(),'protected');p.unlink()
    def test_other_stem_evidence_does_not_block_fresh_target(self):
        p=self.stage/'other.notes.txt';p.write_text('preserved')
        with patch.object(build,'guard',side_effect=BeforeGeneration):
            with self.assertRaises(BeforeGeneration):self.call(self.stage/'fresh.glb')
        self.assertEqual(p.read_text(),'preserved')
    def test_foreign_owner_rejected(self):
        synthetic={'asset_id':build.ASSET,'owner':'foreign','status':'reserved','token':'synthetic','scope':'synthetic','output':'output/harvested-fiber-tuft'}
        with patch.object(build.json,'loads',return_value=synthetic),patch.object(Path,'read_text',return_value='{}'),patch.object(build,'digest',return_value='synthetic-digest'):
            with self.assertRaises(RuntimeError):build.guard()
    def test_claim_identity_change_rejected(self):
        synthetic={'asset_id':build.ASSET,'owner':build.OWNER,'status':'reserved','token':'synthetic','scope':'synthetic','output':'output/harvested-fiber-tuft'}
        prod={'asset_id':build.ASSET,'owner':build.OWNER,'status':'claimed_production_pending','claim':'ferramentas/harvested_fiber_tuft/ownership.json','scope':'synthetic','output':'output/harvested-fiber-tuft'}
        with patch.object(build.json,'loads',side_effect=[synthetic,prod]),patch.object(Path,'read_text',return_value='{}'),patch.object(build,'digest',return_value='synthetic-digest'):
            with self.assertRaises(RuntimeError):build.guard((build.ASSET,build.OWNER,'different-synthetic','reserved','claimed_production_pending'))
    def test_own_delivered_production_can_rebuild_staging(self):
        status='visual_resource_delivered_human_engine_integration_pending'
        claim={'asset_id':build.ASSET,'owner':build.OWNER,'status':status,'token':'synthetic','scope':'synthetic','output':'output/harvested-fiber-tuft'}
        prod={'asset_id':build.ASSET,'owner':build.OWNER,'status':status,'claim':'ferramentas/harvested_fiber_tuft/ownership.json','scope':'synthetic','output':'output/harvested-fiber-tuft'}
        result=None
        with patch.object(build.json,'loads',side_effect=[claim,prod]),patch.object(Path,'read_text',return_value='{}'),patch.object(build,'digest',return_value='synthetic-digest'):
            try:result=build.guard()
            except RuntimeError:pass
        self.assertEqual(result,(build.ASSET,build.OWNER,'synthetic','synthetic','ferramentas/harvested_fiber_tuft/ownership.json',None,'output/harvested-fiber-tuft'))

if __name__=='__main__':unittest.main(verbosity=2)
