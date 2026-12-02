"""Focused catalog infrastructure checks; no gameplay or resident service."""
from __future__ import annotations
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRATCH = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')
tempfile.tempdir = str(SCRATCH)
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import open_asset_catalog as catalog
import asset_preview_server as preview

CHILD = r'''
import json, os, sys, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
import open_asset_catalog as c
import asset_preview_server as preview
root=Path(sys.argv[2])
def capture(self):
    with (root/'captures.log').open('a') as f: f.write(str(os.getpid())+'\n')
    time.sleep(1)
    return True
page="<b>PRÉVIA AO VIVO · atualização automática</b>\nasync function poll(){}\n"
(root/('ready-'+str(os.getpid()))).touch()
while not (root/'go').exists(): time.sleep(.02)
with patch.object(preview.PreviewState,'capture_scene',capture), patch.object(preview,'make_page',return_value=page), patch.object(c,'validate_standalone',return_value={}):
    print(json.dumps(c.update_catalog(False,root)))
'''

class IntegrityTests(unittest.TestCase):
    def project(self, root):
        for name in ('assets','cenas','codigo','ferramentas','tools'):
            (root/name).mkdir()
        (root/'project.godot').write_text('cfg')

    def seed_pair(self, root):
        output=root/'Catalogo visual.html'
        state=root/'output/asset_catalog_open/build-state.json'
        state.parent.mkdir(parents=True)
        output.write_bytes(b'OLD HTML')
        state.write_bytes(b'{"fingerprint":"old","generation":"old"}')
        return output,state

    def test_checkpoint_write_failure_restores_exact_old_pair(self):
        with tempfile.TemporaryDirectory(prefix='catalog-write-') as tmp:
            root=Path(tmp); self.project(root)
            output,state=self.seed_pair(root)
            old=(output.read_bytes(),state.read_bytes())
            original=catalog.atomic_write
            failed=False
            def fail_once(path,data):
                nonlocal failed
                if path==state and not failed:
                    failed=True
                    raise OSError('checkpoint write blocked')
                return original(path,data)
            with patch.object(preview.PreviewState,'capture_scene',return_value=True), patch.object(preview,'make_page',return_value='<b>new</b>\nasync function poll(){}\n'), patch.object(catalog,'atomic_write',fail_once), patch.object(catalog,'validate_standalone',return_value={}):
                with self.assertRaisesRegex(OSError,'checkpoint write blocked'):
                    catalog.update_catalog(False,root)
            self.assertEqual((output.read_bytes(),state.read_bytes()),old,'publication must recover the old HTML AND checkpoint')

    def test_killed_publisher_recovers_old_pair_on_next_open(self):
        for boundary in ('Catalogo visual.html','build-state.json'):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory(prefix='catalog-kill-') as tmp:
                root=Path(tmp); self.project(root)
                output,state=self.seed_pair(root)
                old=(output.read_bytes(),state.read_bytes())
                code=r'''
import sys,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,sys.argv[1])
import open_asset_catalog as c
import asset_preview_server as p
write=c.atomic_write
def kill(path,data):
    write(path,data)
    if path.name==sys.argv[3]: os._exit(91)
with patch.object(p.PreviewState,'capture_scene',return_value=True),patch.object(p,'make_page',return_value='<b>new</b>\nasync function poll(){}\n'),patch.object(c,'atomic_write',kill),patch.object(c,'validate_standalone',return_value={}):
    c.update_catalog(False,Path(sys.argv[2]))
'''
                result=subprocess.run([sys.executable,'-c',code,str(TOOLS),str(root),boundary],capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,91,result.stderr)
                with patch.object(preview.PreviewState,'capture_scene',return_value=False):
                    with self.assertRaises(RuntimeError): catalog.update_catalog(False,root)
                self.assertEqual((output.read_bytes(),state.read_bytes()),old,'startup must roll back an interrupted pair before attempting another build')

    def test_incomplete_generated_html_cannot_advance_checkpoint(self):
        with tempfile.TemporaryDirectory(prefix='catalog-invalid-') as tmp:
            root=Path(tmp); self.project(root)
            output,state=self.seed_pair(root)
            old=(output.read_bytes(),state.read_bytes())
            with patch.object(preview.PreviewState,'capture_scene',return_value=True),patch.object(preview,'make_page',return_value='<html>zero models</html>\nasync function poll(){}\n'):
                with self.assertRaisesRegex(ValueError,'[Ii]nventário|[Mm]odelo'):
                    catalog.update_catalog(False,root)
            self.assertEqual((output.read_bytes(),state.read_bytes()),old)

    def test_tampered_html_is_not_an_unchanged_cache_hit(self):
        with tempfile.TemporaryDirectory(prefix='catalog-tampered-') as tmp:
            root=Path(tmp); self.project(root)
            output,state=self.seed_pair(root)
            state.write_text(json.dumps({'schema':2,'fingerprint':catalog.fingerprint(root),'html_sha256':hashlib.sha256(b'untampered').hexdigest()}))
            with patch.object(preview.PreviewState,'capture_scene',return_value=False):
                with self.assertRaises(RuntimeError): catalog.update_catalog(False,root)

    def test_sources_changing_during_capture_cannot_publish_mixed_generation(self):
        with tempfile.TemporaryDirectory(prefix='catalog-churn-') as tmp:
            root=Path(tmp); self.project(root)
            output,state=self.seed_pair(root)
            old=(output.read_bytes(),state.read_bytes())
            def capture(_state):
                (root/'assets/new.png').write_bytes(b'changed while engine was working')
                return True
            with patch.object(preview.PreviewState,'capture_scene',capture),patch.object(preview,'make_page',return_value='<b>new</b>\nasync function poll(){}\n'),patch.object(catalog,'validate_standalone',return_value={}):
                with self.assertRaisesRegex(RuntimeError,'[Aa]ltera|[Mm]ud'):
                    catalog.update_catalog(False,root)
            self.assertEqual((output.read_bytes(),state.read_bytes()),old)

    def test_incomplete_runtime_export_stops_before_graphical_capture(self):
        with tempfile.TemporaryDirectory(prefix='catalog-preflight-') as tmp:
            root=Path(tmp); self.project(root)
            # Supply actual capture entry inputs before fault-injecting the
            # missing export. An invalid source projection must fail earlier.
            for name in ('asset_preview_capture.gd','asset_preview_campaign.gd','export_preview_models.gd'):
                (root/'ferramentas'/name).write_text('extends SceneTree\n',encoding='utf-8')
            (root/'tools/importar_bloco_residencial.gd').write_text('@tool\nextends EditorScenePostImport\n',encoding='utf-8')
            state=preview.PreviewState(root/'output/asset_catalog_open',sys.executable,root)
            success=subprocess.CompletedProcess([],0,stdout='exporter exited normally',stderr='')
            with patch.object(preview.subprocess,'run',return_value=success) as engine:
                self.assertFalse(state.capture_scene())
            self.assertEqual(engine.call_count,2,'missing GLBs must abort after import/export, before graphical capture')
            self.assertIn('sedan.glb',state.capture_status)

    def test_contract_includes_catalog_tooling_separate_from_gameplay(self):
        contract=json.loads((TOOLS.parent/'.regression/project.json').read_text(encoding='utf-8'))
        self.assertTrue(any(step['command']==['{python}','-m','unittest','discover','-s','ferramentas','-p','test*catalog*.py','-v'] and step.get('required') and step['kind']=='test' for step in contract['steps']),'central contract does not execute focused catalog checks')

    def test_concurrent_open_builds_once_and_rechecks_cache_after_lock(self):
        with tempfile.TemporaryDirectory(prefix='catalog-lock-') as tmp:
            root=Path(tmp); self.project(root)
            processes=[subprocess.Popen([sys.executable,'-c',CHILD,str(TOOLS),str(root)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8') for _ in range(2)]
            deadline=time.monotonic()+20
            while len(list(root.glob('ready-*')))<2 and time.monotonic()<deadline: time.sleep(.02)
            self.assertEqual(len(list(root.glob('ready-*'))),2)
            (root/'go').touch()
            results=[]
            for p in processes:
                out,err=p.communicate(timeout=40)
                self.assertEqual(p.returncode,0,err)
                results.append(json.loads(out))
            self.assertEqual(len((root/'captures.log').read_text().splitlines()),1,'both OS processes captured instead of rechecking inside a project lock')
            self.assertEqual(sorted(x['rebuilt'] for x in results),[False,True])

if __name__ == '__main__':
    unittest.main(verbosity=2)
