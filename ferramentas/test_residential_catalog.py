"""Focused residential catalog checks; never launches the user's catalog/gameplay suite."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_preview_server as preview

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')


class ResidentialCatalogTests(unittest.TestCase):
    def engine_snapshot(self):
        import hashlib
        import shutil
        temporary = tempfile.TemporaryDirectory(prefix='residential-catalog-', dir=SCRATCH)
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for folder in ('ferramentas', 'exports', 'assets/shaders'):
            (root / folder).mkdir(parents=True)
        for folder in ('codigo/mundo/residencial', 'codigo/apresentacao/iluminacao',
                       'dados/mundo', 'dados/iluminacao', 'assets/residential_quality'):
            shutil.copytree(ROOT / folder, root / folder)
        scene = 'cenas/prototipos/residential_quality.tscn'
        (root / scene).parent.mkdir(parents=True)
        shutil.copy2(ROOT / scene, root / scene)
        for name in ('asset_preview_campaign.gd', 'asset_preview_capture.gd'):
            shutil.copy2(ROOT / 'ferramentas' / name, root / 'ferramentas' / name)
        # The material factory loads this shared ground shader; the lighting rig
        # preloads the campaign profile copied above. Neither requires gameplay.
        shutil.copy2(ROOT / 'assets/shaders/residential_ground.gdshader',
                     root / 'assets/shaders/residential_ground.gdshader')
        # Only the disposable fixture points at the inspected scene; preserve
        # production renderer/settings without requiring the campaign assets.
        settings = (ROOT / 'project.godot').read_text(encoding='utf-8')
        import re
        settings = re.sub(r'^run/main_scene=.*$', f'run/main_scene="res://{scene}"', settings, flags=re.M)
        (root / 'project.godot').write_text(settings, encoding='utf-8')
        self.assertIn(f'run/main_scene="res://{scene}"', settings)
        self.assertFalse((root / 'scripts').exists(), 'fixture must use the new source layout')
        self.assertFalse((root / 'scenes').exists(), 'fixture must use the new scene layout')
        self.assertTrue((root / 'dados/mundo/garden_composition.json').is_file())
        hashes = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in root.rglob('*') if p.is_file()}
        (root / 'source-hashes.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
        print('RESIDENTIAL_SNAPSHOT ' + str(root), flush=True)
        return root

    def engine_run(self, root, label, arguments):
        import subprocess
        result = subprocess.run([str(preview.GODOT_DEFAULT), '--path', str(root), *arguments],
                                capture_output=True, text=True, encoding='utf-8', timeout=120)
        output = result.stdout + result.stderr
        (root / (label + '.log')).write_text(output, encoding='utf-8')
        self.assertEqual(result.returncode, 0, output)
        self.assertNotRegex(output, r'(?:SCRIPT ERROR:|ERROR:)')
        return output

    def test_vertex_color_compaction_rejects_nonexact_and_shared_geometry(self):
        import shutil
        with tempfile.TemporaryDirectory(prefix='color-pack-',dir=SCRATCH) as tmp:
            root=Path(tmp)
            (root/'project.godot').write_text('config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
            shutil.copy2(ROOT/'ferramentas/asset_preview_campaign.gd',root/'exporter.gd')
            (root/'check.gd').write_text('''extends SceneTree
func _initialize() -> void:
    var exporter = load("res://exporter.gd")
    var accessor := {"bufferView": 0, "componentType": 5126, "type": "VEC4", "count": 1, "min": [0,0,0,0], "max": [1,1,1,1]}
    var view := {"buffer": 0, "byteLength": 16, "byteStride": 16}
    var data := {"accessors": [accessor], "bufferViews": [view], "meshes": [{"primitives": [{"attributes": {"COLOR_0": 0}}]}]}
    var original := PackedByteArray()
    original.resize(16)
    for i in 4: original.encode_float(i*4, float(i*85)/255.0)
    var changed: Dictionary = accessor.duplicate(true)
    var changed_view: Dictionary = view.duplicate(true)
    var packed: PackedByteArray = exporter._pack_exact_vertex_colors(original, changed, changed_view)
    var ok: bool = packed == PackedByteArray([0,85,170,255]) and changed.componentType == 5121 and changed.normalized and changed_view.byteStride == 4
    original.encode_float(4, 0.5)
    var rejected: PackedByteArray = exporter._pack_exact_vertex_colors(original, accessor, view)
    ok = ok and rejected.is_empty() and accessor.componentType == 5126 and not accessor.has("normalized") and view.byteStride == 16
    ok = ok and exporter._residential_color_views(data).has(0)
    data.meshes[0].primitives[0].attributes["POSITION"] = 0
    ok = ok and exporter._residential_color_views(data).is_empty()
    data.meshes[0].primitives[0].attributes.erase("POSITION")
    data.accessors.append(accessor.duplicate(true))
    ok = ok and exporter._residential_color_views(data).is_empty()
    print("COLOR_PACK_EXACT_AND_FALLBACK=", ok)
    quit(0 if ok else 1)
''',encoding='utf-8')
            output=self.engine_run(root,'color-pack',['--headless','--script','res://check.gd'])
            self.assertIn('COLOR_PACK_EXACT_AND_FALLBACK=true',output)

    def test_actual_house_export_preserves_geometry_and_sources_only_copy_loses_colliders(self):
        root = self.engine_snapshot()
        (root / 'ferramentas/check.gd').write_text('''extends SceneTree
func _initialize() -> void:
    call_deferred("check")
func check() -> void:
    var exporter = load("res://ferramentas/asset_preview_campaign.gd")
    if not exporter.has_method("export_residential_house") or not exporter.has_method("_residential_export_copy"):
        print("MISSING_RESIDENTIAL_EXPORT")
        quit(1)
        return
    var holder := Node3D.new()
    root.add_child(holder)
    var palette: Dictionary = load("res://codigo/mundo/residencial/residential_materials.gd").create()
    var source: Node3D = load("res://codigo/mundo/residencial/residential_house_detail.gd").build(holder, palette)
    var original_colliders: int = source.find_children("*", "CollisionObject3D", true, false).size()
    var original_maps: Texture2D = palette.siding.albedo_texture
    var copy: Node3D = exporter._residential_export_copy(source)
    var copy_holder := Node3D.new()
    root.add_child(copy_holder)
    copy_holder.add_child(copy)
    var failures: Array[String] = []
    if original_colliders == 0 or source.find_children("*", "CollisionObject3D", true, false).size() != original_colliders:
        failures.append("source colliders altered/absent")
    if copy.find_children("*", "CollisionObject3D", true, false).size() != 0:
        failures.append("export copy contains colliders")
    for node in copy.find_children("*", "", true, false):
        if node.owner != copy: failures.append("missing recursive owner")
    var originals: Array[Node] = source.find_children("*", "MeshInstance3D", true, false)
    var copies: Array[Node] = copy.find_children("*", "MeshInstance3D", true, false)
    var expected_meshes: int = originals.size()
    if copies.size() != expected_meshes: failures.append("mesh count changed")
    for index in range(mini(originals.size(), copies.size())):
        var mesh: MeshInstance3D = originals[index]
        var other: MeshInstance3D = copies[index]
        if not mesh.transform.is_equal_approx(other.transform) or mesh.mesh != other.mesh:
            failures.append("canonical geometry/transform altered: " + str(mesh.name))
        for surface in range(mesh.mesh.get_surface_count()):
            var before: Material = mesh.get_active_material(surface)
            var after: Material = other.get_active_material(surface)
            if before is StandardMaterial3D and before.uv1_triplanar:
                if before == after or not before.albedo_color.is_equal_approx(after.albedo_color): failures.append("material tint/resource changed")
                if after.uv1_triplanar or after.albedo_texture != null or after.normal_texture != null or after.roughness_texture != null: failures.append("unsupported triplanar maps in browser copy")
    if palette.siding.albedo_texture != original_maps or not palette.siding.uv1_triplanar:
        failures.append("actual material source altered")
    var raw_document := GLTFDocument.new()
    var raw_state := GLTFState.new()
    var raw_error: Error = raw_document.append_from_scene(copy, raw_state)
    if raw_error == OK:
        var raw_payload := raw_document.generate_buffer(raw_state)
        var raw_file := FileAccess.open("res://exports/residential-house-raw.glb", FileAccess.WRITE)
        raw_file.store_buffer(raw_payload)
        raw_error = raw_file.get_error()
        raw_file.close()
        var compact_payload: PackedByteArray = exporter._compact_residential_glb(raw_payload, raw_state.json, palette.roof.albedo_texture)
        var compact_file := FileAccess.open("res://exports/residential-house-compact-comparison.glb", FileAccess.WRITE)
        compact_file.store_buffer(compact_payload)
        raw_error = compact_file.get_error() if raw_error == OK else raw_error
        compact_file.close()
    if raw_error != OK: failures.append("raw comparison export failed")
    var result: Dictionary = exporter.export_residential_house(ProjectSettings.globalize_path("res://exports"))
    print("RESIDENTIAL_EXPORT_RESULT " + JSON.stringify({"export": result, "expected_meshes": expected_meshes, "original_colliders": original_colliders, "failures": failures}))
    copy_holder.free()
    holder.free()
    quit(0 if result.ok and failures.is_empty() else 1)
''', encoding='utf-8')
        self.engine_run(root, 'import', ['--headless', '--editor', '--import'])
        output = self.engine_run(root, 'house-export', ['--headless', '--audio-driver', 'Dummy', '--script', 'res://ferramentas/check.gd'])
        line = next(line for line in output.splitlines() if line.startswith('RESIDENTIAL_EXPORT_RESULT '))
        data = json.loads(line.removeprefix('RESIDENTIAL_EXPORT_RESULT '))
        self.assertEqual(data['failures'], [])
        self.assertGreater(data['expected_meshes'], 50)
        self.assertEqual(len(data['export']['models']), 1)
        model = data['export']['models'][0]
        self.assertEqual(model['slug'], 'residential-house')
        self.assertEqual(model['label'], 'Casa residencial detalhada')
        self.assertIn('codigo/mundo/residencial/residential_house_detail.gd::build', model['source'])
        self.assertIn('codigo/mundo/residencial/residential_materials.gd::create', model['source'])
        self.assertIn('aproxima', model['description'])
        self.assertIn('triplanar', model['description'])
        payload = (root / 'exports/residential-house.glb').read_bytes()
        self.assertEqual(preview.validate_glb(payload), data['expected_meshes'])
        self.assertEqual(model['meshes'], data['expected_meshes'])
        self.assertLess(len(payload), 12_000_000, 'house-only GLB must not expand scene vegetation')
        production_payload = payload
        # Compare the same generated container before/after repacking. Separate
        # factory builds legitimately assign different automatic node names.
        payload = (root / 'exports/residential-house-compact-comparison.glb').read_bytes()
        self.assertEqual(preview.validate_glb(payload), data['expected_meshes'])
        document = json.loads(payload[20:20 + int.from_bytes(payload[12:16], 'little')])
        raw_payload = (root / 'exports/residential-house-raw.glb').read_bytes()
        raw_document = json.loads(raw_payload[20:20 + int.from_bytes(raw_payload[12:16], 'little')])
        # Repacking must not simplify/reindex geometry or change transforms,
        # UVs, decoded colours, materials, image IDs or texture-channel assignments.
        for key in ('meshes', 'nodes', 'materials', 'textures', 'samplers'):
            self.assertEqual(document.get(key), raw_document.get(key), key)
        def view_bytes(binary, doc, index):
            start = 28 + int.from_bytes(binary[12:16], 'little')
            view = doc['bufferViews'][index]
            start += view.get('byteOffset', 0)
            return binary[start:start + view['byteLength']]
        image_views = {image['bufferView'] for image in document.get('images', [])}
        import struct
        color_ids = {p['attributes']['COLOR_0'] for mesh in raw_document['meshes'] for p in mesh['primitives']
                     if 'COLOR_0' in p['attributes']}
        self.assertEqual(len(document['accessors']), len(raw_document['accessors']))
        packed_views=set()
        for index,(after,before) in enumerate(zip(document['accessors'],raw_document['accessors'],strict=True)):
            if after==before:
                continue
            self.assertIn(index,color_ids)
            self.assertEqual((before['componentType'],before['type'],after['componentType'],after['type'],after['normalized']),
                             (5126,'VEC4',5121,'VEC4',True))
            unchanged=lambda a:{k:v for k,v in a.items() if k not in ('componentType','normalized','min','max')}
            self.assertEqual(unchanged(after),unchanged(before))
            view=after['bufferView']
            packed_views.add(view)
            encoded=view_bytes(payload,document,view)
            original=view_bytes(raw_payload,raw_document,view)
            self.assertEqual(len(encoded),before['count']*4)
            self.assertEqual(struct.pack('<'+'f'*len(encoded),*(v/255 for v in encoded)),original)
            self.assertEqual(document['bufferViews'][view]['byteStride'],4)
            for key,fn in (('min',min),('max',max)):
                if key in before:self.assertEqual(after[key],[fn(encoded[c::4]) for c in range(4)])
        self.assertTrue(packed_views,'expected lossless vertex color compaction')
        for index, view in enumerate(document['bufferViews']):
            if index not in image_views and index not in packed_views:
                self.assertEqual(view_bytes(payload, document, index), view_bytes(raw_payload, raw_document, index), index)
        from PIL import Image
        from io import BytesIO
        import hashlib
        shared = {}
        originals_reused = 0
        for image, before in zip(document.get('images', []), raw_document.get('images', []), strict=True):
            encoded = view_bytes(payload, document, image['bufferView'])
            if image.get('name') == 'roof_slates_02_diff_1k':
                original = root / 'assets/residential_quality/textures/roof_slates_02/roof_slates_02_diff_1k.jpg'
                self.assertEqual(encoded, original.read_bytes())
                self.assertEqual(image['mimeType'], 'image/jpeg')
                originals_reused += 1
            else:
                self.assertEqual(encoded, view_bytes(raw_payload, raw_document, before['bufferView']))
            with Image.open(BytesIO(encoded)) as decoded:
                decoded.load()
                self.assertEqual(decoded.size, (1024, 1024))
            digest = hashlib.sha256(encoded).hexdigest()
            view = document['bufferViews'][image['bufferView']]
            location = (view.get('byteOffset', 0), view['byteLength'])
            self.assertEqual(shared.setdefault(digest, location), location, 'duplicate texture payload stored again')
        self.assertEqual(originals_reused, 1)
        self.assertFalse(any('grass' in n.get('name', '').lower() for n in document['nodes']))
        self.assertFalse(any('SolidSurface' in n.get('name', '') for n in document['nodes']))
        self.assertTrue(any(m.get('pbrMetallicRoughness', {}).get('baseColorFactor') for m in document['materials']))
        print('RESIDENTIAL_EXPORT_VERIFIED ' + json.dumps({'meshes': model['meshes'], 'bytes': len(production_payload), 'raw_bytes': len(raw_payload), 'geometry_and_map_integrity': True, 'artifact': str(root / 'exports/residential-house.glb')}), flush=True)

    def test_real_scene_capture_uses_own_world_and_restores_parent_camera_hud_topology(self):
        self.verify_scene_capture(minimized=False)

    def test_minimized_scene_capture_completes_without_automatic_window_redraws(self):
        self.verify_scene_capture(minimized=True)

    def verify_scene_capture(self, minimized):
        from PIL import Image, ImageStat
        root = self.engine_snapshot()
        (root / 'ferramentas/check_capture.gd').write_text('''extends "res://ferramentas/asset_preview_capture.gd"
func _capture() -> void:
    create_timer(15).timeout.connect(func(): print("MINIMIZED_CAPTURE_TIMEOUT"); quit(1))
    if not has_method("_capture_residential_scene"):
        print("MISSING_RESIDENTIAL_CAPTURE")
        quit(1)
        return
    var game := Node3D.new()
    game.name = "UntouchedGame"
    root.add_child(game)
    var camera := Camera3D.new()
    camera.position = Vector3(1, 3, 5)
    game.add_child(camera)
    camera.make_current()
    var hud := CanvasLayer.new()
    game.add_child(hud)
    var before: Array[Node] = root.get_children()
    var transform := camera.transform
    var ok: bool = await call("_capture_residential_scene", ProjectSettings.globalize_path("res://exports"))
    var unchanged: bool = root.get_children() == before and game.get_child_count() == 2 and camera.current and camera.transform == transform and hud.visible
    print("RESIDENTIAL_CAPTURE_TEST " + JSON.stringify({"ok": ok, "unchanged": unchanged}))
    game.free()
    quit(0 if ok and unchanged else 1)
'''.replace('    var ok: bool = await call(',
            ('    root.mode = Window.MODE_MINIMIZED\n' if minimized else '') + '    var ok: bool = await call(', 1), encoding='utf-8')
        self.engine_run(root, 'import', ['--headless', '--editor', '--import'])
        output = self.engine_run(root, 'scene-capture', ['--audio-driver', 'Dummy', '--script', 'res://ferramentas/check_capture.gd'])
        self.assertIn('RESIDENTIAL_CAPTURE_TEST ', output)
        line = next(line for line in output.splitlines() if line.startswith('RESIDENTIAL_CAPTURE_TEST '))
        self.assertEqual(json.loads(line.removeprefix('RESIDENTIAL_CAPTURE_TEST ')), {'ok': True, 'unchanged': True})
        path = root / 'exports/residential-quality.png'
        with Image.open(path) as image:
            self.assertEqual(image.size, (640, 360))
            self.assertGreater(sum(ImageStat.Stat(image.convert('RGB')).stddev), 20, 'real frame must not be uniform/blank')
        self.assertIn('RESIDENTIAL_SCENE_CAPTURE ', output)
        self.assertIn('sdfgi=true', output)
        print('RESIDENTIAL_CAPTURE_VERIFIED ' + str(path), flush=True)

    def residential_light_fixture(self, root):
        from test_cartography_catalog import CartographyCatalogTests
        from test_catalog_validation import glb, glb_document
        from PIL import Image
        import hashlib
        state = CartographyCatalogTests().light_fixture(root)
        (root / 'codigo/mundo/residencial').mkdir(parents=True, exist_ok=True)
        (root / 'codigo/mundo/residencial/residential_house_detail.gd').write_text('extends RefCounted\n')
        (root / 'cenas/prototipos').mkdir(parents=True, exist_ok=True)
        (root / 'cenas/prototipos/residential_quality.tscn').write_text('[gd_scene format=3]\n[node name="ResidentialQuality" type="Node3D"]\n')
        payload = glb(glb_document())
        (state.model_frames / 'residential-house.glb').write_bytes(payload)
        state.inventory['models'].append({'slug': 'residential-house', 'label': 'Casa residencial detalhada',
            'file': 'residential-house.glb', 'meshes': 1, 'sha256': hashlib.sha256(payload).hexdigest()})
        Image.new('RGB', (16, 16), 'green').save(state.model_frames / 'residential-quality.png')
        return state

    def test_residential_capture_tile_manifest_and_readonly_http_reconcile(self):
        import light_asset_catalog as light
        import http.client
        import threading
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            state = self.residential_light_fixture(root)
            manifest = light.inspect_exports(root, state.scene_image.parent, state.inventory)
            captures = [i for i in manifest['images'] if i['category'] == 'cena']
            self.assertEqual(len(captures), 4)
            residential = next(i for i in captures if i['url'] == '/campaign-scene/residential-quality.png')
            residence=next(m for m in manifest['models'] if m['slug']=='residential-house')
            self.assertEqual(residence['godot_references'],[{'url':residential['url'],'label':'Cena residencial','kind':'scene'}])
            state.viewer_models = {m['slug']: m for m in manifest['models']}
            page = preview.make_light_page(state)
            light.validate_light_page(page, manifest)
            self.assertEqual(page.count('data-src="/viewer/residential-house"'), 1)
            self.assertEqual(page.count('data-source="' + residential['source'] + '"'), 1)
            self.assertIn('Casa residencial detalhada', page)
            self.assertIn('não reproduz a iluminação do jogo', page)
            server = light.create_server(root, page, manifest)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            conn = http.client.HTTPConnection('127.0.0.1', server.server_address[1], timeout=5)
            try:
                conn.request('GET', '/?session=' + server.session_token)
                response = conn.getresponse(); response.read()
                auth = {'Cookie': response.getheader('Set-Cookie').split(';')[0]}
                for url, expected in [(residential['url'], (root / residential['path']).read_bytes()),
                                      ('/glb/residential-house.glb', (state.model_frames / 'residential-house.glb').read_bytes())]:
                    conn.request('GET', url, headers=auth)
                    response = conn.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.read(), expected)
                conn.request('POST', residential['url'], headers=auth)
                response = conn.getresponse(); response.read()
                self.assertEqual(response.status, 405)
            finally:
                conn.close(); server.shutdown(); server.server_close(); thread.join(3)
            self.assertFalse(thread.is_alive())
            (state.model_frames / 'residential-quality.png').unlink()
            with self.assertRaises(OSError):
                light.inspect_exports(root, state.scene_image.parent, state.inventory)

    def test_gltf_referenced_plant_images_are_textures_not_unrelated_art(self):
        from PIL import Image
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            folder = root / 'assets/residential_quality/plants/fern_02'
            folder.mkdir(parents=True)
            for name in ('leaf albedo.png', 'normal.png', 'reference.png'):
                Image.new('RGB', (4, 4), 'green').save(folder / name)
            gltf = folder / 'fern.gltf'
            gltf.write_text(json.dumps({'asset': {'version': '2.0'},
                'images': [{'uri': 'leaf%20albedo.png'}, {'uri': 'normal.png'},
                           {'uri': 'https://example.invalid/reference.png'}, {'uri': '../../../../outside.png'}],
                'textures': [{'source': 0}, {'source': 1}],
                'materials': [{'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}, 'normalTexture': {'index': 1}}]}))
            inventory = {i['source']: i for i in preview.classify_images(root)}
            for name in ('leaf albedo.png', 'normal.png'):
                item = inventory[(folder / name).relative_to(root).as_posix()]
                self.assertEqual(item['category'], 'texturas')
                self.assertTrue(any('fern.gltf' in e and 'images[' in e for e in item['evidence']))
            self.assertEqual(inventory[(folder / 'reference.png').relative_to(root).as_posix()]['category'], 'imagens')

    def test_actual_pbr_factory_slots_and_plant_image_uris_stay_texture_inventory(self):
        from urllib.parse import unquote
        provenance = json.loads((ROOT / 'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
        inventory = {i['source']: i for i in preview.classify_images(ROOT)}
        for source in provenance['factory_texture_roles']:
            self.assertEqual(inventory[source]['category'], 'texturas', source)
        gltfs = list((ROOT / 'assets/residential_quality/plants').rglob('*.gltf'))
        self.assertTrue(gltfs, 'actual downloaded glTF plants required')
        referenced = set()
        for path in gltfs:
            for image in json.loads(path.read_text(encoding='utf-8')).get('images', []):
                source = (path.parent / unquote(image['uri'])).resolve().relative_to(ROOT.resolve()).as_posix()
                referenced.add(source)
                self.assertEqual(inventory[source]['category'], 'texturas', source)
        print('RESIDENTIAL_PBR_VERIFIED ' + json.dumps({'factory_roles': len(provenance['factory_texture_roles']), 'gltf_sources': len(gltfs), 'plant_images': len(referenced)}), flush=True)

    def test_provenance_preserves_original_maps_and_documented_alpha_map_derivatives_as_textures(self):
        from PIL import Image
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            folder = root / 'assets/residential_quality'
            folder.mkdir(parents=True)
            for name in ('original.png', 'diffuse.png', 'opacity.png', 'combined.png', 'reference.png'):
                Image.new('RGB', (4, 4), 'green').save(folder / name)
            (folder / 'PROVENANCE.json').write_text(json.dumps({'assets': [{'asset_id': 'scan',
                'maps': {'diffuse': {'path': 'assets/residential_quality/original.png'}}}]}))
            plants = folder / 'plants'; plants.mkdir()
            (plants / 'PROVENANCE.json').write_text(json.dumps({'derivations': [{
                'path': 'assets/residential_quality/combined.png',
                'operation': 'Pillow RGB from original diffuse JPEG, alpha from original opacity PNG; same resolution; no synthetic pixels',
                'inputs': ['diffuse.png', 'opacity.png']}]}))
            (folder / 'plant.gltf').write_text(json.dumps({'images': [{'uri': 'diffuse.png'}]}))
            inventory = {i['source']: i for i in preview.classify_images(root)}
            for name in ('original.png', 'diffuse.png', 'opacity.png', 'combined.png'):
                self.assertEqual(inventory['assets/residential_quality/' + name]['category'], 'texturas', name)
            self.assertEqual(inventory['assets/residential_quality/reference.png']['category'], 'imagens')

    def test_house_id_requires_factory_source_never_cached_exports(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root / 'dados/mundo').mkdir(parents=True)
            (root / 'codigo/mundo/residencial').mkdir(parents=True)
            (root / 'dados/mundo/conteudo_mundo.gd').write_text(
                'const CATALOG: Dictionary = {\n "house": {"size": Vector2(1,1)},\n}\n')
            legacy = set(preview.MODEL_PREVIEWS) | {'campaign-house'}
            self.assertEqual(preview.expected_model_ids(root), legacy)
            (root / 'assets').mkdir()
            (root / 'assets/residential-house.glb').touch()
            self.assertEqual(preview.expected_model_ids(root), legacy)
            factory = root / 'codigo/mundo/residencial/residential_house_detail.gd'
            factory.write_text('extends RefCounted\n')
            self.assertEqual(preview.expected_model_ids(root), legacy | {'residential-house'})
            factory.unlink()
            self.assertEqual(preview.expected_model_ids(root), legacy)


if __name__ == '__main__':
    unittest.main(verbosity=2)
