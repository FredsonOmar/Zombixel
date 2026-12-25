"""Real Godot on-open integration in a private source copy, never gameplay suites."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import asset_preview_server as preview

ROOT=Path(__file__).resolve().parents[1]
SCRATCH=Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')
GODOT=preview.GODOT_DEFAULT
EVIDENCE=ROOT/'output/validation/catalog-hardening'

def source_hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for name in ('assets','codigo','cenas','dados') for p in (root/name).rglob('*') if p.is_file()}

class EngineIntegrationTests(unittest.TestCase):
    def test_archived_on_open_exports_current_glbs_and_changed_source_rebuilds(self):
        self.assertTrue(GODOT.is_file(),'Godot engine dependency unavailable')
        EVIDENCE.mkdir(parents=True,exist_ok=True)
        temporary=tempfile.TemporaryDirectory(prefix='catalog-engine-',dir=SCRATCH)
        self.addCleanup(temporary.cleanup)
        fixture=Path(temporary.name)
        root=fixture/'project'; root.mkdir()
        for name in ('assets','codigo','cenas','dados','ferramentas','tools'):
            shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','browser-profile','node_modules'))
        shutil.copy2(ROOT/'project.godot',root/'project.godot')
        # capture_scene imports its own actual dependency projection. Importing
        # this inventory/source copy too would unnecessarily import every
        # unrelated authoring GLB/.blend and duplicate the native import gate.
        original=source_hashes(ROOT)
        before=source_hashes(root)
        # A deliberately obsolete template payload must never be the data source.
        template=root/'ferramentas/interactive_model_viewer.template.html'
        text=template.read_text(encoding='utf-8')
        valid_template=text
        text=re.sub(r'(<script id="viewer-models" type="application/json">).*?(</script>)',r'\1{}\2',text,count=1,flags=re.S)
        template.write_text(text,encoding='utf-8')
        def run(label):
            command=[sys.executable,'-c',"import sys,json;sys.path.insert(0,'ferramentas');import open_asset_catalog as c;print(json.dumps(c.update_catalog(False)))"]
            p=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf-8',timeout=300,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
            (EVIDENCE/('engine-'+label+'.log')).write_text(p.stdout+p.stderr,encoding='utf-8')
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            return json.loads(p.stdout.strip().splitlines()[-1])
        result=run('first'); self.assertTrue(result['rebuilt'])
        cache=root/'output/asset_catalog_open'
        page=(root/'Catalogo visual.html').read_text(encoding='utf-8')
        expected=preview.expected_model_ids(root)
        self.assertEqual(page.count('<iframe class="interactive-viewer"'),len(expected),'all current models must be rendered from fresh exports even with an empty old template payload')
        manifest=json.loads((cache/'build-state.json').read_text(encoding='utf-8'))['inventory']
        self.assertEqual({entry['slug'] for entry in manifest['models']},expected)
        self.assertEqual(len(manifest['models']),len(expected))
        self.assertEqual({entry['source'] for entry in manifest['images']},
                         {p.relative_to(root).as_posix() for p in preview.source_images(root)} |
                         {'capture/0','capture/1','capture/2','capture/3'})
        first={entry['slug']:entry['sha256'] for entry in manifest['models']}
        self.assertTrue({'sedan','tree','water-bottle','supply-can'}<=first.keys())
        self.assertEqual(before,source_hashes(root),'engine must not write imports or generated resources to source trees')
        self.assertFalse(run('skip')['rebuilt'])
        source=root/'codigo/mundo/isometric_world_3d.gd'
        text=source.read_text(encoding='utf-8')
        self.assertIn('bottle.height = 0.48',text)
        source.write_text(text.replace('bottle.height = 0.48','bottle.height = 0.76'),encoding='utf-8')
        self.assertTrue(run('changed')['rebuilt'])
        changed=json.loads((cache/'build-state.json').read_text(encoding='utf-8'))['inventory']
        second={entry['slug']:entry['sha256'] for entry in changed['models']}
        self.assertNotEqual(first['water-bottle'],second['water-bottle'],'changed geometry must replace embedded data, not reuse template bytes')
        good=((root/'Catalogo visual.html').read_bytes(),(cache/'build-state.json').read_bytes())
        template.write_text('<html>invalid template</html>',encoding='utf-8')
        command=[sys.executable,'-c',"import sys;sys.path.insert(0,'ferramentas');import open_asset_catalog as c;c.update_catalog(False)"]
        failure=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf-8',timeout=300,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
        (EVIDENCE/'engine-invalid-template.log').write_text(failure.stdout+failure.stderr,encoding='utf-8')
        self.assertNotEqual(failure.returncode,0)
        self.assertEqual(((root/'Catalogo visual.html').read_bytes(),(cache/'build-state.json').read_bytes()),good)
        # Exercise an actually incomplete engine export, not a mocked capture.
        template.write_text(valid_template,encoding='utf-8')
        exporter=root/'ferramentas/export_preview_models.gd'
        exporter_text=exporter.read_text(encoding='utf-8')
        tree_entry='\tmodels.append({"slug": "tree", "label": "Árvore", "source": tree})'
        self.assertIn(tree_entry,exporter_text)
        exporter.write_text(exporter_text.replace(tree_entry,'\t# Fault injection: omit the tree export.'),encoding='utf-8')
        incomplete=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf-8',timeout=300,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
        (EVIDENCE/'engine-incomplete-export.log').write_text(incomplete.stdout+incomplete.stderr,encoding='utf-8')
        self.assertNotEqual(incomplete.returncode,0)
        self.assertIn('tree.glb',incomplete.stdout+incomplete.stderr)
        self.assertEqual(((root/'Catalogo visual.html').read_bytes(),(cache/'build-state.json').read_bytes()),good)
        self.assertEqual(original,source_hashes(ROOT),'real source trees must stay byte-identical')
        (EVIDENCE/'engine-integration.json').write_text(json.dumps({'fixture':str(root),'first':first,'changed':second,'source_preserved':True,'invalid_template_preserved_pair':True,'incomplete_export_preserved_pair':True},indent=2),encoding='utf-8')

    def test_light_on_open_fresh_engine_exports_routes_cache_and_changed_geometry(self):
        import http.client
        import threading
        self.assertTrue(GODOT.is_file(),'Godot engine dependency unavailable')
        EVIDENCE.mkdir(parents=True,exist_ok=True)
        temporary=tempfile.TemporaryDirectory(prefix='catalog-light-engine-',dir=SCRATCH)
        self.addCleanup(temporary.cleanup)
        fixture=Path(temporary.name)
        root=fixture/'project';root.mkdir()
        original=source_hashes(ROOT)
        for name in ('assets','codigo','cenas','dados','ferramentas','tools'):
            shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','browser-profile','node_modules'))
        shutil.copy2(ROOT/'project.godot',root/'project.godot')
        before=source_hashes(root)
        # No root build-state, old GLBs, or archived publisher participates.
        self.assertFalse((root/'output').exists())
        cache=root/'output/asset_catalog_open'
        def run(label):
            command=[sys.executable,'-c',"import sys,json;sys.path.insert(0,'ferramentas');import light_asset_catalog as c;print(json.dumps(c.prepare_catalog()))"]
            result=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf-8',timeout=300,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
            (EVIDENCE/('light-engine-'+label+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            return json.loads(result.stdout.strip().splitlines()[-1])
        first=run('first')
        self.assertTrue(first['rebuilt']);self.assertTrue(first['engine_rebuilt'])
        manifest=first['manifest']['inventory']
        expected=preview.expected_model_ids(root)
        self.assertEqual({item['slug'] for item in manifest['models']},expected)
        self.assertEqual(len(manifest['models']),len(expected))
        expected_sources={p.relative_to(root).as_posix() for p in preview.source_images(root)}
        self.assertEqual({item['source'] for item in manifest['images']},expected_sources | {'capture/0','capture/1','capture/2','capture/3'})
        page=Path(first['path']).read_text(encoding='utf-8')
        import light_asset_catalog as light
        light.validate_light_page(page,manifest)
        routes=light.asset_routes(root,manifest)
        self.assertEqual(before,source_hashes(root),'light preparation must keep source bytes immutable')
        self.assertFalse((cache/'build-state.json').exists(),'production light path must not invoke archived publishing')
        self.assertFalse((root/'Catalogo visual.html').exists(),'prepare must not open/publish the production launcher')
        server=light.create_server(root,page,manifest)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        connection=http.client.HTTPConnection('127.0.0.1',server.server_address[1],timeout=10)
        try:
            connection.request('GET','/?session='+server.session_token)
            response=connection.getresponse()
            self.assertEqual(response.status,200)
            self.assertEqual(response.read(),page.encode('utf-8'))
            headers={'Cookie':response.getheader('Set-Cookie').split(';')[0]}
            for route,path in routes.items():
                connection.request('GET',route,headers=headers)
                response=connection.getresponse();payload=response.read()
                self.assertEqual(response.status,200,route)
                self.assertEqual(payload,path.read_bytes(),route)
            for slug in expected:
                connection.request('GET','/viewer/'+slug,headers=headers)
                response=connection.getresponse();viewer=response.read().decode('utf-8')
                self.assertEqual(response.status,200,slug)
                self.assertIn('/glb/'+slug+'.glb',viewer)
        finally:
            connection.close();server.shutdown();server.server_close();thread.join(3)
        self.assertFalse(thread.is_alive())
        unchanged=run('skip')
        self.assertFalse(unchanged['rebuilt']);self.assertFalse(unchanged['engine_rebuilt'])
        self.assertEqual(first['manifest'],unchanged['manifest'])
        source=root/'codigo/mundo/isometric_world_3d.gd'
        text=source.read_text(encoding='utf-8')
        self.assertIn('bottle.height = 0.48',text)
        source.write_text(text.replace('bottle.height = 0.48','bottle.height = 0.76'),encoding='utf-8')
        changed=run('changed')
        self.assertTrue(changed['rebuilt']);self.assertTrue(changed['engine_rebuilt'])
        hashes=lambda inventory:{item['slug']:item['sha256'] for item in inventory['models']}
        first_hashes=hashes(manifest);changed_hashes=hashes(changed['manifest']['inventory'])
        self.assertEqual(set(changed_hashes),expected)
        self.assertNotEqual(first_hashes['water-bottle'],changed_hashes['water-bottle'],'changed real geometry must not reuse old light exports')
        self.assertTrue(all(path.is_file() for path in routes.values()),'previous generation must remain usable')
        self.assertEqual(original,source_hashes(ROOT),'real source trees must stay byte-identical')
        (EVIDENCE/'light-engine-integration.json').write_text(json.dumps({'fixture':str(root),'model_ids':sorted(expected),'image_sources':sorted(expected_sources),'first':first_hashes,'changed':changed_hashes,'source_preserved':True,'unchanged_reused':True,'all_routes_served':True},indent=2),encoding='utf-8')

if __name__=='__main__': unittest.main(verbosity=2)
