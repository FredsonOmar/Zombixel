"""Light catalog acceptance: references, allowlist, cache and scoped lifetime."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import asset_preview_server as preview

ROOT=Path(__file__).resolve().parents[1]
SCRATCH=Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')

class LightCatalogTests(unittest.TestCase):
    def fixture(self,root):
        from test_catalog_categories import CategoryTests
        state=CategoryTests().fixture(root)
        (root/'project.godot').write_text('fixture')
        (root/'ferramentas').mkdir()
        for name in ('asset_preview_capture.gd','asset_preview_campaign.gd','export_preview_models.gd'):
            (root/'ferramentas'/name).write_text('fixture')
        return state

    def exported_fixture(self):
        """Fresh isolated exports, never the production root's historical cache."""
        from test_cartography_catalog import CartographyCatalogTests
        import light_asset_catalog as light
        temporary=tempfile.TemporaryDirectory(prefix='catalog-light-',dir=SCRATCH)
        self.addCleanup(temporary.cleanup)
        root=Path(temporary.name)
        state=CartographyCatalogTests().light_fixture(root)
        (root/'project.godot').write_text('fixture')
        manifest=light.inspect_exports(root,state.scene_image.parent,state.inventory)
        state.inventory=manifest
        state.viewer_models={entry['slug']:entry for entry in manifest['models']}
        return root,state,manifest

    def test_godot_resolution_explicit_override_and_path(self):
        import os
        with patch.dict(os.environ,{"ZOMBIXEL_GODOT":"custom-godot.exe"}):
            self.assertEqual(preview.resolve_godot(),Path("custom-godot.exe").resolve())
        with patch.dict(os.environ,{},clear=True), patch.object(preview,"STEAM_GODOT",Path("missing-engine.exe")), patch.object(preview.shutil,"which",return_value="custom-console.exe"):
            self.assertEqual(preview.resolve_godot(),Path("custom-console.exe"))

    @unittest.skipUnless(sys.platform=="win32","WinGet layout is Windows-specific")
    def test_godot_resolution_winget_selects_latest_numeric_version(self):
        import os
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            package=Path(tmp)/"Microsoft/WinGet/Packages/GodotEngine.GodotEngine_fixture"
            package.mkdir(parents=True)
            for version in ("4.9.0","4.10.0","4.7.2"):
                (package/f"Godot_v{version}-stable_win64_console.exe").touch()
            with patch.dict(os.environ,{"LOCALAPPDATA":tmp},clear=True), patch.object(preview,"STEAM_GODOT",Path("missing-engine.exe")), patch.object(preview.shutil,"which",return_value=None):
                self.assertEqual(preview.resolve_godot(),package/"Godot_v4.10.0-stable_win64_console.exe")

    def test_prepare_caches_engine_and_failure_preserves_generation(self):
        import light_asset_catalog as light
        self.assertTrue(hasattr(light,'prepare_catalog'),'light manifest transaction missing')
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root=Path(tmp)
            source=self.fixture(root)
            import shutil,base64,gzip
            def capture(state):
                for path in (source.scene_image,source.model_frames/'campaign-hospital-exterior.png',source.model_frames/'campaign-hospital-corridor.png'):
                    target=state.scene_image if path==source.scene_image else state.model_frames/path.name
                    shutil.copy2(path,target)
                for slug,entry in source.viewer_models.items():
                    (state.model_frames/(slug+'.glb')).write_bytes(gzip.decompress(base64.b64decode(entry['gzip'])))
                state.inventory=source.inventory
                return True
            with patch.object(preview.PreviewState,'capture_scene',capture) as engine:
                first=light.prepare_catalog(root)
                self.assertTrue(first['engine_rebuilt'])
                second=light.prepare_catalog(root)
                self.assertFalse(second['rebuilt'])
                (root/'ferramentas/classifier-note.py').write_text('# UI-only change')
                third=light.prepare_catalog(root)
                self.assertTrue(third['rebuilt'])
                self.assertFalse(third['engine_rebuilt'])
            state_path=root/'output/asset_catalog_open/light-state.json'
            good=state_path.read_bytes()
            glbs={p:p.read_bytes() for p in root.glob('output/asset_catalog_open/generations/**/*.glb')}
            (root/'codigo/mundo/art.gd').write_text('source changed')
            with patch.object(preview.PreviewState,'capture_scene',return_value=False):
                with self.assertRaises(RuntimeError):light.prepare_catalog(root)
            self.assertEqual(good,state_path.read_bytes())
            self.assertEqual(glbs,{p:p.read_bytes() for p in glbs})

    def test_light_page_reuses_urls_without_embedding_model_or_image_bytes(self):
        self.assertTrue(hasattr(preview,'make_light_page'),'lightweight URL renderer is missing')
        root,state,manifest=self.exported_fixture()
        page=preview.make_light_page(state)
        self.assertLess(len(page.encode()),60000)
        for forbidden in ('base64,','srcdoc=','viewer-runtime-gzip','/api/version','function poll','data:image/'):
            self.assertNotIn(forbidden,page)
        expected=preview.expected_model_ids(root)
        self.assertEqual({entry['slug'] for entry in manifest['models']},expected)
        self.assertEqual(page.count('<iframe class="interactive-viewer"'),len(expected))
        self.assertEqual(page.count('/viewer/'),len(expected))
        for slug in expected:
            self.assertEqual(page.count('data-src="/viewer/'+slug+'"'),1)
        self.assertIn('/asset/actors/survivor_atlas.png',page)
        self.assertIn('tab-texturas',page)

    def test_search_filters_catalog_across_tabs_in_browser(self):
        try:
            from playwright.sync_api import sync_playwright, Error
        except ImportError:
            self.skipTest('Playwright not installed')
        root,state,manifest=self.exported_fixture()
        import light_asset_catalog as light
        page_html=preview.make_light_page(state)
        light.validate_light_page(page_html,manifest)
        with sync_playwright() as browser_api:
            try:
                browser=browser_api.chromium.launch(channel='msedge',headless=True)
            except Error:
                try:
                    browser=browser_api.chromium.launch(headless=True)
                except Error:
                    self.skipTest('Chromium browser not installed')
            try:
                page=browser.new_page(viewport={'width':1100,'height':800})
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                # Exercise the generated UI, without an engine capture or network.
                page.route('**/*',lambda route:route.abort())
                page.set_content(page_html)
                search=page.get_by_label('Buscar assets')
                cards=page.locator('#panel-modelos [data-search]')
                initial=cards.count()
                self.assertEqual(initial,len(manifest['models']))
                self.assertEqual(page.locator('#panel-modelos [data-search]:visible').count(),initial)
                search.fill('CARTOGRAPHY pencil')
                self.assertEqual(page.locator('#panel-modelos [data-search]:visible').count(),1)
                self.assertIn('Pencil',page.locator('#panel-modelos [data-search]:visible').get_attribute('data-search').title())
                search.fill('tr\u00e9e')
                self.assertEqual(page.locator('#panel-modelos [data-search]:visible').count(),1)
                search.fill('assets/cartography/paper_background.svg')
                self.assertEqual(page.locator('#panel-modelos [data-search]:visible').count(),0)
                self.assertTrue(page.locator('#panel-modelos .search-empty').is_visible())
                page.locator('#tab-imagens').click()
                self.assertEqual(page.locator('#panel-imagens [data-search]:visible').count(),1)
                self.assertEqual(page.locator('#panel-imagens img:visible').get_attribute('data-source'),'assets/cartography/paper_background.svg')
                for path in ('res://assets/cartography/paper_background.svg',
                             r'assets\cartography\paper_background.svg',
                             r'"C:\Meu Jogo\assets\cartography\paper_background.svg"'):
                    search.fill(path)
                    self.assertEqual(page.locator('#panel-imagens [data-search]:visible').count(),1,path)
                    self.assertEqual(page.locator('#panel-imagens img:visible').get_attribute('data-source'),
                                     'assets/cartography/paper_background.svg')
                search.fill('zz-no-such-asset')
                self.assertTrue(page.locator('#panel-imagens .search-empty').is_visible())
                self.assertIn('0 de ',page.locator('#catalog-search-status').inner_text())
                page.get_by_role('button',name='Limpar').click()
                self.assertEqual(search.input_value(),'')
                self.assertFalse(page.locator('#panel-imagens .search-empty').is_visible())
                page.locator('#tab-modelos').click()
                self.assertEqual(page.locator('#panel-modelos [data-search]:visible').count(),initial)
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_expanded_inspector_loads_glb_camera_controls_and_releases_frame(self):
        try:
            from playwright.sync_api import sync_playwright, Error
        except ImportError:
            self.skipTest('Playwright not installed')
        import threading
        import light_asset_catalog as light
        root,state,manifest=self.exported_fixture()
        from test_catalog_validation import material_fixture
        payload,png=material_fixture()
        model=next(m for m in manifest["models"] if m["slug"]=="sedan")
        (root/model["path"]).write_bytes(payload)
        import hashlib
        model["sha256"]=hashlib.sha256(payload).hexdigest()
        manifest=light.inspect_exports(root,state.scene_image.parent,manifest)
        state.inventory=manifest
        state.viewer_models={m["slug"]:m for m in manifest["models"]}
        page_html=preview.make_light_page(state)
        light.validate_light_page(page_html,manifest)
        server=light.create_server(root,page_html,manifest)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join,3)
        self.addCleanup(server.shutdown)
        with sync_playwright() as api:
            args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']
            try:
                browser=api.chromium.launch(channel='msedge',headless=True,args=args)
            except Error:
                try:
                    browser=api.chromium.launch(headless=True,args=args)
                except Error:
                    self.skipTest('Chromium browser not installed')
            try:
                page=browser.new_page(viewport={'width':1100,'height':800})
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                # Only the expanded frame needs WebGL for this focused test.
                page.route('**/viewer/*',lambda route:route.continue_() if 'inspect=1' in route.request.url else route.fulfill(body='<html></html>'))
                page.goto('http://127.0.0.1:'+str(server.server_address[1])+'/?session='+server.session_token)
                dialog=page.locator('#model-inspector')
                self.assertFalse(dialog.is_visible())
                self.assertEqual(dialog.locator('iframe').count(),0)
                search=page.get_by_label('Buscar assets')
                search.fill('sedan')
                trigger=page.get_by_role('button',name='Inspecionar sedan',exact=True)
                trigger.click()
                self.assertTrue(dialog.is_visible())
                self.assertEqual(dialog.locator('iframe').count(),1)
                self.assertEqual(dialog.locator('h2').inner_text(),'sedan')
                frame=page.frame_locator('#model-inspector iframe')
                frame.locator('#viewer canvas').wait_for(timeout=15000)
                frame.locator('#status').wait_for(state='hidden',timeout=15000)
                expanded=page.frames[-1]
                self.assertTrue(expanded.evaluate('window.__modelViewerState.loaded'))
                self.assertEqual(expanded.evaluate('window.__modelViewerState.meshes'),1)
                self.assertEqual(expanded.evaluate('window.__modelViewerState.slug'),'sedan')
                technical=frame.locator('.technical-panel')
                self.assertTrue(technical.is_visible())
                self.assertEqual(technical.locator('dd').all_text_contents()[:7],
                                 ['1,000 \u00d7 1,000 \u00d7 0,000 m','1','1','3','1','1','1'])
                self.assertEqual(technical.locator('dd').all_text_contents()[7],
                                 format(len(payload),',').replace(',','.')+' bytes')
                self.assertEqual(technical.locator('dd').all_text_contents()[8],'sedan')
                self.assertTrue(frame.locator('#viewer canvas').is_visible())
                pbr=frame.locator('.pbr-material')
                self.assertEqual(pbr.locator('summary').inner_text(),'Paint <sample>')
                pbr.locator('summary').click()
                self.assertEqual(pbr.locator('dd').all_text_contents()[:3],['0,2 / 0,3 / 0,4 / 0,8','0,7','0,25'])
                image=pbr.locator('img').first
                image.scroll_into_view_if_needed()
                image.wait_for(state='visible')
                expanded.wait_for_function("document.querySelector('.pbr-maps img').naturalWidth===2")
                self.assertEqual(pbr.locator('img').count(),5)
                endpoint=page.url.split('/?')[0]+'/material-image/sedan/0'
                response=page.request.get(endpoint)
                self.assertEqual(response.body(),png)
                self.assertEqual(response.headers['content-type'],'image/png')
                self.assertEqual(page.request.get(endpoint[:-1]+'99').status,404)
                unauthorized=api.request.new_context()
                try:
                    self.assertEqual(unauthorized.get(endpoint).status,403)
                finally:
                    unauthorized.dispose()
                camera=lambda:expanded.evaluate('window.__modelViewerTest.camera.position.toArray()')
                start=camera()
                frame.get_by_role('button',name='Frontal').click()
                front=camera()
                self.assertNotEqual(start,front)
                self.assertAlmostEqual(front[0],0,places=4)
                frame.get_by_role('button',name='Superior').click()
                self.assertGreater(camera()[1],front[1])
                frame.get_by_role('button',name='Reiniciar').click()
                for actual,expected in zip(camera(),start):
                    self.assertAlmostEqual(actual,expected,places=4)
                self.assertEqual(expanded.evaluate('window.__modelViewerTest.errors'),[])
                dialog.get_by_role('button',name='Fechar').click()
                self.assertFalse(dialog.is_visible())
                dialog.locator('iframe').wait_for(state='detached')
                self.assertEqual(dialog.locator('iframe').count(),0)
                self.assertTrue(trigger.evaluate('(el)=>document.activeElement===el'))
                self.assertEqual(search.input_value(),'sedan')
                search.fill('cartography pencil')
                page.get_by_role('button',name='Inspecionar cartography-pencil',exact=True).click()
                self.assertEqual(dialog.locator('h2').inner_text(),'cartography-pencil')
                page.keyboard.press('Escape')
                self.assertFalse(dialog.is_visible())
                dialog.locator('iframe').wait_for(state='detached')
                self.assertEqual(dialog.locator('iframe').count(),0)
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_comparison_syncs_relative_camera_and_displays_actual_metrics(self):
        try:
            from playwright.sync_api import sync_playwright, Error
        except ImportError:
            self.skipTest('Playwright not installed')
        import threading,hashlib
        import light_asset_catalog as light
        from test_catalog_validation import glb,glb_document,material_fixture
        root,state,manifest=self.exported_fixture()
        models={m["slug"]:m for m in manifest["models"]}
        document=glb_document()
        document["nodes"][0]["scale"]=[2,3,1]
        for slug,payload in (("tree",glb(document)),("sedan",material_fixture()[0])):
            model=models[slug]
            (root/model["path"]).write_bytes(payload)
            model["sha256"]=hashlib.sha256(payload).hexdigest()
        manifest=light.inspect_exports(root,state.scene_image.parent,manifest)
        state.inventory=manifest
        state.viewer_models={m["slug"]:m for m in manifest["models"]}
        page_html=preview.make_light_page(state)
        light.validate_light_page(page_html,manifest)
        server=light.create_server(root,page_html,manifest)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join,3)
        self.addCleanup(server.shutdown)
        with sync_playwright() as api:
            args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']
            try:
                browser=api.chromium.launch(channel='msedge',headless=True,args=args)
            except Error:
                try:
                    browser=api.chromium.launch(headless=True,args=args)
                except Error:
                    self.skipTest('Chromium browser not installed')
            try:
                page=browser.new_page(viewport={'width':1200,'height':900})
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.route('**/viewer/*',lambda route:route.continue_() if 'compare=1' in route.request.url else route.fulfill(body='<html></html>'))
                page.goto('http://127.0.0.1:'+str(server.server_address[1])+'/?session='+server.session_token)
                search=page.get_by_label('Buscar assets')
                search.fill('sedan')
                trigger=page.get_by_role('button',name='Comparar modelos 3D')
                trigger.click()
                dialog=page.locator('#model-comparison')
                self.assertTrue(dialog.is_visible())
                self.assertEqual(dialog.locator('iframe').count(),2)
                dialog.get_by_label('Modelo A').select_option('sedan')
                dialog.get_by_label('Modelo B').select_option('tree')
                dialog.get_by_text("Modelos prontos para comparar.",exact=True).wait_for(timeout=20000)
                self.assertEqual(dialog.locator('#compare-metrics tr').count(),9)
                self.assertEqual(dialog.locator('#compare-metrics tr').first.locator('td').all_text_contents(),['1 \u00d7 1 \u00d7 0 m','2 \u00d7 3 \u00d7 0 m'])
                self.assertEqual(dialog.locator('#compare-metrics tr').nth(5).locator('td').all_text_contents(),['1','0'])
                self.assertIn('Paint <sample>: 0,7 / 0,25',dialog.locator('#compare-metrics tr').last.inner_text())
                a=dialog.locator('#compare-stage-a iframe').element_handle().content_frame()
                b=dialog.locator('#compare-stage-b iframe').element_handle().content_frame()
                pose="""()=>{const a=window.__modelViewerTest;const offset=a.camera.position.clone().sub(a.controls.target);return {direction:offset.clone().normalize().toArray(),distance:offset.length()}}"""
                initial_a=a.evaluate(pose)
                initial_b=b.evaluate(pose)
                self.assertNotAlmostEqual(initial_a['distance'],initial_b['distance'])
                dialog.get_by_role('button',name='Frontal').click()
                self.assertAlmostEqual(a.evaluate(pose)['direction'][0],0,places=5)
                self.assertAlmostEqual(b.evaluate(pose)['direction'][0],0,places=5)
                dialog.get_by_role('button',name='Reiniciar').click()
                start_a=a.evaluate(pose)
                start_b=b.evaluate(pose)
                # Simulate a camera change from the first viewer.
                a.evaluate("""()=>{const a=window.__modelViewerTest;const offset=a.camera.position.clone().sub(a.controls.target).multiplyScalar(1.3);offset.x*= -1;a.camera.position.copy(a.controls.target).add(offset);a.controls.update()}""")
                moved_a=a.evaluate(pose)
                moved_b=b.evaluate(pose)
                for x,y in zip(moved_a['direction'],moved_b['direction']):
                    self.assertAlmostEqual(x,y,places=5)
                self.assertAlmostEqual(moved_a['distance']/start_a['distance'],moved_b['distance']/start_b['distance'],places=5)
                dialog.locator('#compare-sync').uncheck()
                b_before=b.evaluate(pose)
                a.evaluate("window.__modelViewerTest.setView('front')")
                self.assertEqual(b.evaluate(pose),b_before)
                dialog.locator('#compare-sync').check()
                for x,y in zip(a.evaluate(pose)['direction'],b.evaluate(pose)['direction']):
                    self.assertAlmostEqual(x,y,places=5)
                dialog.get_by_label('Modelo B').select_option('cartography-pencil')
                dialog.get_by_text("Modelos prontos para comparar.",exact=True).wait_for(timeout=20000)
                self.assertEqual(dialog.locator('#compare-label-b').inner_text(),'cartography-pencil')
                self.assertEqual(a.evaluate('window.__modelViewerState.slug'),'sedan')
                dialog.get_by_role('button',name='Fechar').click()
                dialog.locator('iframe').first.wait_for(state='detached')
                self.assertEqual(dialog.locator('iframe').count(),0)
                self.assertEqual(search.input_value(),'sedan')
                self.assertTrue(trigger.evaluate('(el)=>document.activeElement===el'))
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_animation_controls_seek_speed_direction_and_nonloop_playback(self):
        try:
            from playwright.sync_api import sync_playwright, Error, expect
        except ImportError:
            self.skipTest('Playwright not installed')
        from PIL import Image
        import json
        root,state,manifest=self.exported_fixture()
        metadata={"size":[40,48],"animations":{
            "walk_south":{"row":4,"frames":8,"fps":12,"loop":True},
            "walk_east":{"row":5,"frames":4,"fps":8,"loop":True},
            "attack_south":{"row":8,"frames":6,"fps":20,"loop":False},
            "attack_east":{"row":9,"frames":3,"fps":20,"loop":False}}}
        (root/'assets/actors/animations.json').write_text(json.dumps(metadata))
        for name in ('survivor','infected'):
            Image.new('RGBA',(320,480),(20,40,60,255)).save(root/f'assets/actors/{name}_atlas.png')
        page_html=preview.make_light_page(state)
        with sync_playwright() as api:
            try:
                browser=api.chromium.launch(channel='msedge',headless=True)
            except Error:
                try:
                    browser=api.chromium.launch(headless=True)
                except Error:
                    self.skipTest('Chromium browser not installed')
            try:
                page=browser.new_page(viewport={'width':1200,'height':900})
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.route('**/*',lambda route:route.abort())
                page.set_content(page_html)
                page.locator('#tab-personagens').click()
                actor=page.locator('.actor-block').first
                walk=actor.locator('.clip').filter(has=page.locator('[data-action=walk]'))
                attack=actor.locator('.clip').filter(has=page.locator('[data-action=attack]'))
                slider=walk.get_by_label('Linha do tempo')
                def seek(clip,index):
                    clip.get_by_label('Linha do tempo').evaluate("(el,n)=>{el.value=n;el.dispatchEvent(new Event('input',{bubbles:true}))}",index)
                seek(walk,3)
                self.assertEqual(walk.locator('.clip-frame').inner_text(),'4 / 8')
                self.assertEqual(walk.locator('.sprite').evaluate('(el)=>el.style.backgroundPosition'),'-120px -192px')
                self.assertEqual(walk.locator('[data-clip-action=toggle]').inner_text(),'Reproduzir')
                walk.get_by_label('Quadro anterior').click()
                self.assertEqual(slider.input_value(),'2')
                walk.get_by_label('Pr\u00f3ximo quadro').click()
                self.assertEqual(slider.input_value(),'3')
                walk.locator('.clip-speed').select_option('2')
                self.assertIn('24 fps',walk.locator('.clip-info').inner_text())
                self.assertTrue(walk.locator('.clip-loop').is_checked())
                seek(walk,7)
                walk.locator('[data-clip-action=toggle]').click()
                expect(walk.locator('.clip-frame')).not_to_have_text('8 / 8',timeout=2000)
                seek(walk,1)
                actor.locator('.direction').select_option('east')
                seek(walk,2)
                self.assertEqual(slider.get_attribute('max'),'3')
                self.assertEqual(walk.locator('.sprite').evaluate('(el)=>el.style.backgroundPosition'),'-80px -240px')
                self.assertIn('16 fps',walk.locator('.clip-info').inner_text())
                self.assertFalse(attack.locator('.clip-loop').is_checked())
                seek(attack,0)
                attack.locator('.clip-speed').select_option('2')
                attack.locator('[data-clip-action=toggle]').click()
                expect(attack.locator('.clip-frame')).to_have_text('3 / 3',timeout=2000)
                expect(attack.locator('[data-clip-action=toggle]')).to_have_text('Reproduzir',timeout=2000)
                attack.locator('[data-clip-action=toggle]').click()
                expect(attack.locator('[data-clip-action=toggle]')).to_have_text('Reproduzir',timeout=2000)
                self.assertEqual(attack.locator('.clip-frame').inner_text(),'3 / 3')
                seek(walk,0)
                walk.locator('[data-clip-action=toggle]').click()
                page.locator('#tab-modelos').click()
                frozen=slider.input_value()
                page.wait_for_timeout(200)
                self.assertEqual(slider.input_value(),frozen)
                page.locator('#tab-personagens').click()
                actor.locator('.direction').select_option('north')
                self.assertTrue(slider.is_disabled())
                self.assertEqual(walk.locator('.clip-frame').inner_text(),'0 / 0')
                self.assertEqual(walk.locator('.sprite').evaluate('(el)=>el.style.visibility'),'hidden')
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_gallery_bounds_active_viewers_and_releases_on_filter_tab_and_modal(self):
        try:
            from playwright.sync_api import sync_playwright, Error, expect
        except ImportError:
            self.skipTest('Playwright not installed')
        import threading
        import light_asset_catalog as light
        root,state,manifest=self.exported_fixture()
        page_html=preview.make_light_page(state)
        light.validate_light_page(page_html,manifest)
        with self.assertRaises(ValueError):
            light.validate_light_page(page_html.replace('data-src="/viewer/','src="/viewer/',1),manifest)
        server=light.create_server(root,page_html,manifest)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join,3)
        self.addCleanup(server.shutdown)
        with sync_playwright() as api:
            try:
                browser=api.chromium.launch(channel='msedge',headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
            except Error:
                try:
                    browser=api.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
                except Error:
                    self.skipTest('Chromium browser not installed')
            try:
                page=browser.new_page(viewport={'width':1600,'height':1050})
                errors=[]
                requests=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.on('request',lambda request:requests.append(request.url) if '/glb/' in request.url else None)
                page.goto('http://127.0.0.1:'+str(server.server_address[1])+'/?session='+server.session_token)
                active=page.locator('.interactive-viewer[src]')
                all_frames=page.locator('.interactive-viewer[data-src]')
                self.assertGreater(all_frames.count(),4)
                expect(active).to_have_count(4,timeout=15000)
                initial_urls=active.evaluate_all('(frames)=>frames.map(f=>f.getAttribute("src"))')
                for url in initial_urls:
                    frame=page.frame_locator('.interactive-viewer[src="'+url+'"]')
                    expect(frame.locator('#status')).to_be_hidden(timeout=15000)
                self.assertLessEqual(len(set(requests)),4)
                last=all_frames.last
                last_url=last.get_attribute('data-src')
                self.assertNotIn(last_url,initial_urls)
                page.set_viewport_size({'width':1600,'height':550})
                last.locator('..').scroll_into_view_if_needed()
                expect(last).to_have_attribute('src',last_url,timeout=15000)
                self.assertLessEqual(active.count(),4)
                self.assertTrue(set(initial_urls)-set(active.evaluate_all('(frames)=>frames.map(f=>f.getAttribute("src"))')))
                search=page.get_by_label('Buscar assets')
                search.fill('sedan')
                expect(active).to_have_count(1,timeout=10000)
                expect(active).to_have_attribute('src','/viewer/sedan')
                page.get_by_role('button',name='Inspecionar sedan').click()
                expect(active).to_have_count(0)
                expect(page.locator('#model-inspector iframe')).to_have_count(1)
                page.locator('#model-inspector').get_by_role('button',name='Fechar').click()
                expect(active).to_have_count(1)
                page.locator('#tab-personagens').click()
                expect(active).to_have_count(0)
                page.locator('#tab-modelos').click()
                expect(active).to_have_count(1)
                page.get_by_role('button',name='Comparar modelos 3D').click()
                expect(active).to_have_count(0)
                expect(page.locator('#model-comparison iframe')).to_have_count(2)
                page.locator('#model-comparison').get_by_role('button',name='Fechar').click()
                expect(active).to_have_count(1)
                search.fill('no-such-model-zz')
                expect(active).to_have_count(0)
                self.assertEqual(errors,[])
                print('Gallery fixture: %d models; initial live viewers %d; maximum %d' %
                      (all_frames.count(),len(initial_urls),4))
            finally:
                browser.close()

    def test_godot_reference_manifest_and_inspector(self):
        try:
            from playwright.sync_api import sync_playwright, Error, expect
        except ImportError:
            self.skipTest("Playwright not installed")
        from PIL import Image
        import copy,threading
        import light_asset_catalog as light
        root,state,manifest=self.exported_fixture()
        for index,color in ((0,"red"),(3,"blue")):
            Image.new("RGB",(16,16),color).save(state.model_frames/f"sedan-{index:02d}.png")
        manifest=light.inspect_exports(root,state.scene_image.parent,manifest)
        state.inventory=manifest
        state.viewer_models={m["slug"]:m for m in manifest["models"]}
        sedan=state.viewer_models["sedan"]
        self.assertEqual([r["label"] for r in sedan["godot_references"]],["Giro Godot: 0 graus","Giro Godot: 90 graus"])
        self.assertEqual(state.viewer_models["tree"]["godot_references"],[])
        routes=light.asset_routes(root,manifest)
        ref=sedan["godot_references"][0]
        self.assertEqual(routes[ref["url"]],(root/ref["path"]).resolve())
        bad=copy.deepcopy(manifest)
        next(m for m in bad["models"] if m["slug"]=="tree")["godot_references"]=[ref]
        with self.assertRaises(ValueError):light.asset_routes(root,bad)
        bad=copy.deepcopy(manifest)
        next(m for m in bad["models"] if m["slug"]=="sedan")["godot_references"][0]["sha256"]="bad"
        with self.assertRaises(ValueError):light.asset_routes(root,bad)
        page_html=preview.make_light_page(state)
        light.validate_light_page(page_html,manifest)
        server=light.create_server(root,page_html,manifest)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join,3)
        self.addCleanup(server.shutdown)
        with sync_playwright() as api:
            try:
                browser=api.chromium.launch(channel='msedge',headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
            except Error:
                try:
                    browser=api.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
                except Error:
                    self.skipTest('Chromium browser not installed')
            try:
                page=browser.new_page(viewport={'width':1300,'height':900})
                errors=[];requests=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('request',lambda req:requests.append(req.url) if '/godot-reference/' in req.url else None)
                page.route('**/viewer/*',lambda route:route.continue_() if 'inspect=1' in route.request.url else route.fulfill(body='<html></html>'))
                base='http://127.0.0.1:'+str(server.server_address[1])
                page.goto(base+'/?session='+server.session_token)
                search=page.get_by_label('Buscar assets')
                search.fill('sedan')
                page.get_by_role('button',name='Inspecionar sedan').click()
                dialog=page.locator('#model-inspector')
                toggle=dialog.locator('#godot-reference-toggle')
                expect(toggle).to_be_visible()
                self.assertEqual(requests,[])
                toggle.click()
                expect(dialog.locator('#godot-reference')).to_be_visible()
                image=dialog.locator('#godot-reference-image img')
                expect(image).to_have_attribute('src',ref["url"])
                expect(image).to_be_visible()
                self.assertEqual(page.request.get(base+ref["url"]).body(),(root/ref["path"]).read_bytes())
                expect(dialog.locator('#godot-reference-note')).to_contain_text('Compare qualitativamente')
                dialog.locator('#godot-reference-select').select_option('1')
                expect(image).to_have_attribute('src','/godot-reference/sedan/03.png')
                self.assertEqual(page.request.get(base+'/godot-reference/tree/00.png').status,404)
                unauthorized=api.request.new_context()
                try:
                    self.assertEqual(unauthorized.get(base+ref["url"]).status,403)
                finally:
                    unauthorized.dispose()
                dialog.get_by_role('button',name='Fechar').click()
                expect(dialog.locator('#godot-reference-image img')).to_have_count(0)
                search.fill('tree')
                page.get_by_role('button',name='Inspecionar tree').click()
                expect(toggle).to_be_hidden()
                expect(dialog.locator('#godot-reference-availability')).to_contain_text('Sem captura Godot')
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_allowlist_serves_only_manifest_assets_and_local_ui(self):
        import importlib.util
        self.assertIsNotNone(importlib.util.find_spec('light_asset_catalog'),'window-scoped server is missing')
        import light_asset_catalog as light
        root,state,manifest=self.exported_fixture()
        routes=light.asset_routes(root,manifest)
        self.assertEqual({route for route in routes if route.startswith('/glb/')},
                         {'/glb/'+slug+'.glb' for slug in preview.expected_model_ids(root)})
        self.assertEqual({route for route in routes if route.startswith('/asset/')},
                         {'/asset/'+p.relative_to(root/'assets').as_posix() for p in preview.source_images(root)})
        for forbidden in ('/project.godot','/dados/mundo/conteudo_mundo.gd','/asset/actors/animations.json','/../README.md','/output/asset_catalog_open/build-state.json'):
            self.assertNotIn(forbidden,routes)
        self.assertTrue(all(path.is_file() for path in routes.values()))

    def test_manifest_cannot_expand_allowlist_to_project_sources(self):
        import copy,light_asset_catalog as light
        root,state,manifest=self.exported_fixture()
        bad=copy.deepcopy(manifest)
        bad['models'][0]['path']='project.godot'
        bad['models'][0]['sha256']=light.sha(root/'project.godot')
        with self.assertRaises(ValueError):light.asset_routes(root,bad)

    def test_light_validator_rejects_omitted_tiles_wrong_categories_and_payloads(self):
        import re,light_asset_catalog as light
        self.assertTrue(hasattr(light,'validate_light_page'),'light inventory validator missing')
        root,state,manifest=self.exported_fixture()
        page=preview.make_light_page(state)
        light.validate_light_page(page,manifest)
        variants=[re.sub(r'<iframe.*?</iframe>','',page,count=1),page.replace('data-category="texturas"','data-category="assets"',1),page.replace('/asset/environment_3d/wall.png','data:image/png;base64,YmFk',1)]
        for invalid in variants:
            self.assertNotEqual(page,invalid,'fault injection must change the actual fixture page')
            with self.assertRaises(ValueError):light.validate_light_page(invalid,manifest)

    def test_server_requires_session_rejects_paths_methods_and_wrong_host(self):
        import light_asset_catalog as light
        self.assertTrue(hasattr(light,'create_server'),'restricted server missing')
        import http.client,threading
        root,state,manifest=self.exported_fixture()
        server=light.create_server(root,'<html>test</html>',manifest)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        port=server.server_address[1]
        connection=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
        def request(path,method='GET',headers=None):
            connection.request(method,path,headers=headers or {})
            response=connection.getresponse();body=response.read()
            return response.status,dict(response.getheaders()),body
        try:
            self.assertEqual(request('/')[0],403)
            status,headers,body=request('/?session='+server.session_token)
            self.assertEqual(status,200)
            cookie=headers['Set-Cookie'].split(';')[0]
            auth={'Cookie':cookie}
            for path in ('/dados/mundo/conteudo_mundo.gd','/asset/actors/animations.json','/asset/../project.godot','/%2e%2e/README.md','/api/version'):
                self.assertEqual(request(path,headers=auth)[0],404,path)
            self.assertEqual(request('/scene.png',headers=auth)[0],200)
            self.assertEqual(request('/viewer/sedan',headers=auth)[0],200)
            self.assertEqual(request('/glb/tree.glb',headers=auth)[0],200)
            self.assertEqual(request('/',method='POST',headers=auth)[0],405)
            self.assertEqual(request('/',headers={**auth,'Host':'evil.example'})[0],403)
            self.assertEqual(request('/',headers={**auth,'Origin':'https://evil.example'})[0],403)
        finally:
            connection.close();server.shutdown();server.server_close();thread.join(3)

    def test_lifetime_ends_after_window_close_or_browser_crash(self):
        import light_asset_catalog as light
        self.assertTrue(hasattr(light,'wait_for_window'),'browser lifetime supervisor missing')
        class Process:
            def poll(self):return None
        values=iter([True,True,False,False,False,False])
        self.assertEqual(light.wait_for_window(Process(),lambda:next(values,False),interval=.005,startup_timeout=.1,close_grace=.01),'window-closed')
        class Crashed:
            def poll(self):return 7
        self.assertEqual(light.wait_for_window(Crashed(),lambda:True,interval=.005),'browser-exited')
        with self.assertRaisesRegex(RuntimeError,'janela'):
            light.wait_for_window(Process(),lambda:False,interval=.005,startup_timeout=.02)

    def test_primary_entry_is_small_without_making_heavy_html_backup(self):
        import light_asset_catalog as light
        self.assertTrue(hasattr(light,'publish_entry'),'lightweight primary entry missing')
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root=Path(tmp)
            (root/'Catalogo visual.html').write_bytes(b'OLD HEAVY PAGE'*20000)
            light.publish_entry(root)
            entry=(root/'Catalogo visual.html').read_text(encoding='utf-8')
            self.assertLess(len(entry.encode()),2000)
            self.assertIn('Abrir catálogo visual',entry)
            self.assertNotIn('base64',entry)
            self.assertEqual(len(list(root.rglob('*'))),1,'primary migration must not duplicate the heavy old document')

    def test_retired_server_entry_has_no_source_watcher(self):
        self.assertFalse(hasattr(preview.PreviewState,'start'),'retired source watcher can still be started')
        import open_asset_catalog as launcher
        with patch.object(launcher,'main',return_value=0) as launched:
            self.assertEqual(preview.main(),0)
            launched.assert_called_once_with()

    def test_historical_template_has_no_baked_asset_payloads(self):
        import re
        template=(ROOT/'ferramentas/interactive_model_viewer.template.html').read_text(encoding='utf-8')
        models=re.search(r'<script id="viewer-models" type="application/json">(.*?)</script>',template,re.S)
        self.assertEqual(json.loads(models[1]),{},'archived template still duplicates four model payloads')

    def test_engine_fingerprint_tracks_capture_implementation_not_ui_code(self):
        import light_asset_catalog as light
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root=Path(tmp);self.fixture(root)
            source=root/'ferramentas/asset_preview_server.py'
            source.write_text('class PreviewState:\n def capture_scene(self):\n  return 1\n def _assemble_model_turntables(self):\n  return 2\n')
            first=light.engine_fingerprint(root)
            source.write_text(source.read_text()+'\ndef make_page(state):\n return "new UI"\n')
            self.assertEqual(first,light.engine_fingerprint(root))
            source.write_text(source.read_text().replace('return 1','return 3'))
            self.assertNotEqual(first,light.engine_fingerprint(root),'changed exporter driver reused stale engine cache')

if __name__=='__main__': unittest.main(verbosity=2)
