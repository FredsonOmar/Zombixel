"""Focused cartography catalog tests; no broad rebuild or browser lifecycle."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_preview_server as preview

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')
CARTOGRAPHY_IDS = {'cartography-' + kind for kind in ('map', 'paper', 'pencil', 'pen')}


class CartographyCatalogTests(unittest.TestCase):
    def test_expected_models_require_authoritative_script_not_preview_glbs(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root / 'dados/mundo').mkdir(parents=True)
            (root / 'codigo/mundo').mkdir(parents=True)
            (root / 'dados/mundo/conteudo_mundo.gd').write_text(
                'const CATALOG: Dictionary = {\n "house": {"size": Vector2(1,1)},\n}\n')
            legacy = set(preview.MODEL_PREVIEWS) | {'campaign-house'}
            self.assertEqual(preview.expected_model_ids(root), legacy)
            (root / 'assets').mkdir()
            (root / 'assets/cartography-map.glb').touch()
            self.assertEqual(preview.expected_model_ids(root), legacy)
            (root / 'codigo/mundo/cartography_props.gd').write_text(
                'extends RefCounted\nstatic func create_prop(kind: String) -> Node3D:\n return Node3D.new()\n')
            self.assertEqual(preview.expected_model_ids(root), legacy | CARTOGRAPHY_IDS)

    def test_engine_exports_four_actual_factory_nodes_without_campaign_startup(self):
        import json
        import shutil
        import subprocess
        godot = Path(preview.GODOT_DEFAULT)
        self.assertTrue(godot.is_file(), 'Godot required for focused exporter verification')
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root / 'ferramentas').mkdir()
            (root / 'codigo/mundo').mkdir(parents=True)
            (root / 'exports').mkdir()
            (root / 'project.godot').write_text('config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
            shutil.copy2(ROOT / 'ferramentas/asset_preview_campaign.gd', root / 'ferramentas/exporter.gd')
            # Explicit test fixture: only the exporter is production code here.
            (root / 'codigo/mundo/cartography_props.gd').write_text('''extends RefCounted
static var calls: Array[String] = []
static func create_prop(kind: String) -> Node3D:
    calls.append(kind)
    var model := Node3D.new()
    model.name = kind
    var nested := Node3D.new()
    nested.position = Vector3(0.2, 0.3, 0.4)
    model.add_child(nested)
    for index in range(2):
        var part := MeshInstance3D.new()
        part.name = kind + str(index)
        var mesh := BoxMesh.new()
        mesh.size = Vector3(kind.length() * 0.1, 0.05, 0.2)
        part.mesh = mesh
        part.position = Vector3(index * 0.1, 0, 0)
        nested.add_child(part)
    return model
''')
            (root / 'ferramentas/check.gd').write_text('''extends SceneTree
func _initialize() -> void:
    var exporter = load("res://ferramentas/exporter.gd")
    if not exporter.has_method("export_cartography"):
        print("MISSING_EXPORT_CARTOGRAPHY")
        quit(1)
        return
    var result: Dictionary = exporter.export_cartography(ProjectSettings.globalize_path("res://exports"))
    var props = load("res://codigo/mundo/cartography_props.gd")
    print("CARTOGRAPHY_FIXTURE_RESULT " + JSON.stringify({"export": result, "calls": props.calls}))
    quit(0 if result.ok else 1)
''')
            command = [str(godot), '--headless', '--path', str(root), '--script', 'res://ferramentas/check.gd']
            result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=30)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, 0, output)
            self.assertNotRegex(output, r'(?:SCRIPT ERROR:|ERROR:)')
            line = next(line for line in output.splitlines() if line.startswith('CARTOGRAPHY_FIXTURE_RESULT '))
            data = json.loads(line.removeprefix('CARTOGRAPHY_FIXTURE_RESULT '))
            self.assertEqual(data['calls'], ['map', 'paper', 'pencil', 'pen'])
            models = data['export']['models']
            self.assertEqual({m['slug'] for m in models}, CARTOGRAPHY_IDS)
            for model in models:
                self.assertEqual(model['source'], 'codigo/mundo/cartography_props.gd::create_prop("' + model['kind'] + '")')
                self.assertEqual(preview.validate_glb((root / 'exports' / model['file']).read_bytes()), 2)
                self.assertEqual(model['meshes'], 2)
            self.assertEqual({p.name for p in (root / 'exports').iterdir()}, {slug + '.glb' for slug in CARTOGRAPHY_IDS})

    def test_svg_icons_and_background_follow_existing_image_semantics(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root / 'assets/cartography').mkdir(parents=True)
            (root / 'codigo/mundo').mkdir(parents=True)
            for kind in ('map', 'paper', 'pencil', 'pen', 'recipe', 'paper_background'):
                (root / 'assets/cartography' / (kind + '.svg')).write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M0 0h16v16z" fill="#ead8ad"/></svg>')
            # Reuse existing usage tracing: UI art is Assets, standalone Imagens.
            (root / 'codigo/mundo/ui.gd').write_text('''extends Node
func build():
    var icon := Sprite2D.new()
    icon.texture = load("res://assets/cartography/map.svg")
''')
            inventory = {i['source']: i['category'] for i in preview.classify_images(root)}
            self.assertEqual(inventory, {
                'assets/cartography/' + kind + '.svg': ('assets' if kind == 'map' else 'imagens')
                for kind in ('map', 'paper', 'pencil', 'pen', 'recipe', 'paper_background')})
            self.assertEqual({p.relative_to(root).as_posix() for p in preview.source_images(root)}, set(inventory))

    def light_fixture(self, root):
        import hashlib
        import shutil
        from test_catalog_categories import CategoryTests
        from test_catalog_validation import glb, glb_document
        state = CategoryTests().fixture(root)
        (root / 'codigo/mundo/cartography_props.gd').write_text('extends RefCounted\n')
        folder = root / 'assets/cartography'
        folder.mkdir()
        for kind in ('map', 'paper', 'pencil', 'pen', 'recipe', 'paper_background'):
            (folder / (kind + '.svg')).write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><rect width="16" height="16" fill="#ead8ad"/></svg>')
        export_root = root / 'output/asset_catalog_open/generations/cartography-test'
        shutil.copytree(state.scene_image.parent, export_root)
        state = preview.PreviewState(export_root, None, root)
        payload = glb(glb_document())
        state.inventory = {'models': []}
        for slug in sorted(preview.expected_model_ids(root)):
            (state.model_frames / (slug + '.glb')).write_bytes(payload)
            state.inventory['models'].append({'slug': slug, 'file': slug + '.glb', 'label': slug,
                'source': 'codigo/mundo/cartography_props.gd' if slug in CARTOGRAPHY_IDS else 'fixture',
                'meshes': 1, 'sha256': hashlib.sha256(payload).hexdigest()})
        return state

    def test_light_catalog_validates_svg_originals_and_renders_individual_model_routes(self):
        import light_asset_catalog as light
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.light_fixture(root)
            manifest = light.inspect_exports(root, state.scene_image.parent, state.inventory)
            state.viewer_models = {m['slug']: m for m in manifest['models']}
            page = preview.make_light_page(state)
            light.validate_light_page(page, manifest)
            routes = light.asset_routes(root, manifest)
            for slug in CARTOGRAPHY_IDS:
                self.assertEqual(page.count('data-src="/viewer/' + slug + '"'), 1)
                self.assertIn('/glb/' + slug + '.glb', routes)
            images = [i for i in manifest['images'] if i['source'].startswith('assets/cartography/')]
            self.assertEqual(len(images), 6)
            self.assertTrue(all(i['category'] == 'imagens' for i in images))
            for image in images:
                self.assertEqual(routes[image['url']], (root / image['source']).resolve())
                self.assertEqual(image['path'], image['source'])
                self.assertEqual(page.count('data-source="' + image['source'] + '"'), 1)
            self.assertNotIn('base64,', page)
            self.assertNotIn('srcdoc=', page)
            self.assertIn('background:#fff', page)
            (root / 'assets/cartography/map.svg').write_text('<svg><path></svg>')
            with self.assertRaises((ValueError, OSError)):
                light.inspect_exports(root, state.scene_image.parent, state.inventory)
            (root / 'assets/cartography/map.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            (root / 'assets/urban/street.png').write_bytes(b'not a PNG')
            with self.assertRaises((ValueError, OSError)):
                light.inspect_exports(root, state.scene_image.parent, state.inventory)

    def test_archived_standalone_validates_svg_originals_and_expected_hashes(self):
        import base64
        import open_asset_catalog as catalog
        from test_catalog_categories import CategoryTests
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = CategoryTests().fixture(root)
            source = root / 'assets/reference.svg'
            payload = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M0 0h16v16z"/></svg>'
            source.write_bytes(payload)
            page = catalog.make_standalone(preview.make_page(state, lightweight=False), root, state.scene_image.parent)
            inventory = catalog.validate_standalone(page, state, root)
            self.assertEqual({item['source'] for item in inventory['images']},
                             {p.relative_to(root).as_posix() for p in preview.source_images(root)} |
                             {'capture/0', 'capture/1', 'capture/2'})
            self.assertIn('data:image/svg+xml;base64,' + base64.b64encode(payload).decode(), page)
            changed = payload.replace(b'16v16', b'8v8')
            tampered = page.replace(base64.b64encode(payload).decode(), base64.b64encode(changed).decode())
            with self.assertRaisesRegex(ValueError, 'Bytes de imagem'):
                catalog.validate_standalone(tampered, state, root)
            # MIME dispatch is explicit: SVG must not bypass either validator.
            with self.assertRaises((ValueError, OSError)):
                catalog.validate_standalone(page.replace('data:image/svg+xml;', 'data:image/png;'), state, root)
            with self.assertRaises(ValueError):
                catalog.validate_standalone(page.replace('data:image/png;', 'data:image/svg+xml;'), state, root)

    def test_archived_standalone_rejects_unsafe_svg_even_with_matching_source_hash(self):
        import open_asset_catalog as catalog
        from test_catalog_categories import CategoryTests
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = CategoryTests().fixture(root)
            source = root / 'assets/reference.svg'
            for body in ('<script>alert(1)</script>', '<use href="https://example.invalid/x.svg"/>', '<path>'):
                source.write_text('<svg xmlns="http://www.w3.org/2000/svg">' + body + '</svg>')
                page = catalog.make_standalone(preview.make_page(state, lightweight=False), root, state.scene_image.parent)
                with self.subTest(body=body), self.assertRaisesRegex(ValueError, 'SVG'):
                    catalog.validate_standalone(page, state, root)

    def test_svg_validation_parses_xml_and_rejects_active_or_external_content(self):
        self.assertTrue(hasattr(preview, 'validate_svg'), 'secure SVG validation missing')
        good = b'''<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><defs><linearGradient id="ink"><stop offset="0" stop-color="#333"/></linearGradient><path id="mark" d="M0 0h8v8z"/></defs><use href="#mark" style="fill:url('#ink')"/></svg>'''
        preview.validate_svg(good)
        bodies = (
            '<path>', '<script>alert(1)</script>', '<foreignObject/>',
            '<image href="https://example.invalid/x.png"/>',
            '<use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="file:///etc/passwd"/>',
            '<use href="data:image/svg+xml,bad"/>', '<a href="javascript:alert(1)"><path/></a>',
            '<path fill="url(https://example.invalid/x)"/>',
            '<style>@import "https://example.invalid/style.css";</style>',
            '<style>path {fill: u\\\\rl(https://example.invalid/x);}</style>',
            '<path style="fill: u/**/rl(https://example.invalid/x)"/>',
            '<path onload="alert(1)"/>', '<animate attributeName="href" to="https://example.invalid/x"/>',
            '<g xml:base="https://example.invalid/"><use href="#mark"/></g>',
            '<xi:include xmlns:xi="http://www.w3.org/2001/XInclude" href="file:///etc/passwd"/>',
        )
        invalid = [('<svg xmlns="http://www.w3.org/2000/svg">' + body + '</svg>').encode() for body in bodies]
        invalid.extend((b'not XML', b'<html/>', b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg>&x;</svg>',
            b'<?xml-stylesheet href="https://example.invalid/x.css"?><svg/>',
            '<svg xmlns="http://www.w3.org/2000/svg"/>'.encode('utf-16')))
        for payload in invalid:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                preview.validate_svg(payload)

    def test_http_routes_reuse_original_svg_with_browser_mime(self):
        import http.client
        import threading
        import light_asset_catalog as light
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.light_fixture(root)
            manifest = light.inspect_exports(root, state.scene_image.parent, state.inventory)
            page = '<html>fixture</html>'
            class FixtureHandler(preview.PreviewHandler):
                pass
            FixtureHandler.state = state
            for mode in ('light', 'legacy-helper'):
                with self.subTest(mode=mode):
                    server = (light.create_server(root, page, manifest) if mode == 'light' else
                              preview.PreviewHTTPServer(('127.0.0.1', 0), FixtureHandler))
                    thread = threading.Thread(target=server.serve_forever, daemon=True)
                    thread.start()
                    connection = http.client.HTTPConnection('127.0.0.1', server.server_address[1], timeout=3)
                    try:
                        headers = {}
                        if mode == 'light':
                            connection.request('GET', '/?session=' + server.session_token)
                            response = connection.getresponse()
                            response.read()
                            self.assertEqual(response.status, 200)
                            headers['Cookie'] = response.getheader('Set-Cookie').split(';')[0]
                        for kind in ('map', 'paper', 'pencil', 'pen', 'recipe', 'paper_background'):
                            connection.request('GET', '/asset/cartography/' + kind + '.svg', headers=headers)
                            response = connection.getresponse()
                            payload = response.read()
                            self.assertEqual(response.status, 200)
                            self.assertEqual(response.getheader('Content-Type'), 'image/svg+xml')
                            self.assertEqual(payload, (root / 'assets/cartography' / (kind + '.svg')).read_bytes())
                        connection.request('GET', '/asset/../project.godot', headers=headers)
                        response = connection.getresponse()
                        response.read()
                        self.assertEqual(response.status, 404)
                    finally:
                        connection.close()
                        server.shutdown()
                        server.server_close()
                        thread.join(3)
                    self.assertFalse(thread.is_alive())

    def test_route_revalidation_rejects_unsafe_svg_even_with_matching_hash(self):
        import light_asset_catalog as light
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.light_fixture(root)
            manifest = light.inspect_exports(root, state.scene_image.parent, state.inventory)
            source = root / 'assets/cartography/map.svg'
            source.write_text('<svg xmlns="http://www.w3.org/2000/svg"><use href="https://example.invalid/x.svg"/></svg>')
            for item in manifest['images']:
                if item['source'] == 'assets/cartography/map.svg':
                    item['sha256'] = light.sha(source)
            with self.assertRaisesRegex(ValueError, 'SVG'):
                light.asset_routes(root, manifest)

    def test_real_cartography_props_export_in_minimal_isolated_project(self):
        import hashlib
        import json
        import shutil
        import subprocess
        godot = Path(preview.GODOT_DEFAULT)
        source = ROOT / 'codigo/mundo/cartography_props.gd'
        self.assertTrue(source.is_file(), 'authoritative cartography factory missing')
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root / 'ferramentas').mkdir()
            (root / 'codigo/mundo').mkdir(parents=True)
            (root / 'exports').mkdir()
            (root / 'project.godot').write_text('config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
            shutil.copy2(ROOT / 'ferramentas/asset_preview_campaign.gd', root / 'ferramentas/exporter.gd')
            shutil.copy2(source, root / 'codigo/mundo/cartography_props.gd')
            shutil.copytree(ROOT / 'assets/cartography', root / 'assets/cartography')
            (root / 'ferramentas/check.gd').write_text('''extends SceneTree
func _initialize() -> void:
    var factory = load("res://codigo/mundo/cartography_props.gd")
    var expected: Dictionary = {}
    for kind in ["map", "paper", "pencil", "pen"]:
        var model: Node3D = factory.create_prop(kind)
        expected[kind] = model.find_children("*", "MeshInstance3D", true, false).size()
        model.free()
    var result: Dictionary = load("res://ferramentas/exporter.gd").export_cartography(ProjectSettings.globalize_path("res://exports"))
    print("CARTOGRAPHY_REAL_RESULT " + JSON.stringify({"export": result, "expected": expected}))
    quit(0 if result.ok else 1)
''')
            invocations = [
                [str(godot), '--headless', '--path', str(root), '--editor', '--import'],
                [str(godot), '--headless', '--path', str(root), '--script', 'res://ferramentas/check.gd'],
            ]
            for command in invocations:
                result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=45)
                output = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0, output)
                self.assertNotRegex(output, r'(?:SCRIPT ERROR:|ERROR:)')
            line = next(line for line in output.splitlines() if line.startswith('CARTOGRAPHY_REAL_RESULT '))
            data = json.loads(line.removeprefix('CARTOGRAPHY_REAL_RESULT '))
            models = data['export']['models']
            self.assertEqual({m['slug'] for m in models}, CARTOGRAPHY_IDS)
            signatures = set()
            for model in models:
                payload = (root / 'exports' / model['file']).read_bytes()
                self.assertGreater(data['expected'][model['kind']], 0)
                self.assertEqual(preview.validate_glb(payload), data['expected'][model['kind']])
                self.assertEqual(model['meshes'], data['expected'][model['kind']])
                signatures.add(hashlib.sha256(payload).hexdigest())
            self.assertEqual(len(signatures), 4, 'actual independent geometry exports required')
            for image in (root / 'assets/cartography').glob('*.svg'):
                preview.validate_svg(image.read_bytes())
            print('CARTOGRAPHY_REAL_VERIFIED meshes=' + json.dumps(data['expected'], sort_keys=True))


if __name__ == '__main__':
    unittest.main(verbosity=2)
