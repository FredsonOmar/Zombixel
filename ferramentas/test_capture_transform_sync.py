"""Capture synchronization source contracts; native graphical evidence is separate."""
from pathlib import Path
import re
import unittest
import hashlib
import json
import struct
import tempfile
from unittest.mock import patch
import check_physical_scope as physical_scope

ROOT = Path(__file__).resolve().parents[1]


class CaptureTransformSyncContracts(unittest.TestCase):
    def test_capture_consumer_flushes_before_final_draw(self):
        text = (ROOT/'ferramentas/capture_residential_quality.gd').read_text()
        self.assertIn('preload("res://ferramentas/capture_transform_sync.gd")', text)
        capture = text.split('func capture(label: String) -> void:', 1)[1].split('func _run()', 1)[0]
        self.assertLess(capture.index('await settle()'), capture.index('flush_attached_subtree(scene)'))
        self.assertLess(capture.index('flush_attached_subtree(scene)'), capture.index('RenderingServer.force_draw()'))
        self.assertLess(capture.index('RenderingServer.force_draw()'), capture.index('get_image()'))
        self.assertIn('quit(1)', capture)
        self.assertIn('return', capture)

    def test_descendants_including_non_owned_nodes_flushed(self):
        text = (ROOT/'ferramentas/capture_transform_sync.gd').read_text()
        self.assertIn('attached_root.force_update_transform()', text)
        self.assertIn('for visual: Node3D in attached_root.find_children("*", "Node3D", true, false):', text)
        self.assertIn('\t\tvisual.force_update_transform()', text)
        self.assertLess(text.index('attached_root.force_update_transform()'), text.index('for visual: Node3D'))

    def test_invalid_context_surfaces_error(self):
        text = (ROOT/'ferramentas/capture_transform_sync.gd').read_text()
        self.assertIn('attached_root == null or not attached_root.is_inside_tree()', text)
        self.assertIn('push_error(', text)
        self.assertIn('return false', text)

    def test_no_simulation_settings_geometry_or_artwork_side_effects(self):
        text = (ROOT/'ferramentas/capture_transform_sync.gd').read_text()
        for token in ['await ', 'set_time(', 'set_process(', 'set_physics_process(', 'RenderingServer.',
                      'add_child(', 'remove_child(', '.free(', 'shadow_', 'light_energy', 'position =',
                      'transform =', '.mesh =', 'load(', 'preload(']:
            self.assertNotIn(token, text)
        self.assertFalse(re.search(r'(?m)^\s*(?:var|const)\s+', text))

    def test_normal_capture_keeps_original_scene_and_profile(self):
        text = (ROOT/'ferramentas/capture_residential_quality.gd').read_text()
        self.assertIn('load("res://cenas/prototipos/residential_quality.tscn").instantiate()', text)
        self.assertNotIn('ReferenceGableStrip', text)
        self.assertNotIn('build_strip', text)
        self.assertNotIn('parallel-shadows', text)
        self.assertNotIn('shadow_bias', text)
        self.assertNotIn('light_energy', text)




class PhysicalScopeContracts(unittest.TestCase):
    def test_selects_real_paths_and_loaded_variant(self):
        suite = physical_scope.select_suites(["asset_integration_checks"])[0]
        self.assertEqual(suite["script"], "testes/asset_integration_checks.gd")
        self.assertEqual(suite["protocolo"], "json")
        cart = {**suite, "nome": "cart_physics_checks", "script": "testes/cart_physics_checks.gd"}
        loaded = {**cart, "nome": "cart_physics_checks_loaded", "argumentos": ["--loaded"]}
        with patch.object(physical_scope.runner, "descobrir_testes", return_value=[suite, cart, loaded]):
            selected = physical_scope.select_suites(["asset_integration_checks", "cart_physics_checks_loaded"])
            self.assertEqual(selected, [suite, loaded])
            self.assertEqual(physical_scope.select_suites(["testes/cart_physics_checks.gd"]), [cart, loaded])

    def test_rejects_unknown_suite_and_deduplicates(self):
        with self.assertRaises(ValueError):
            physical_scope.select_suites(["unknown_suite"])
        suites = physical_scope.select_suites(["asset_integration_checks", "testes/asset_integration_checks.gd"])
        self.assertEqual(len(suites), 1)

    def test_snapshot_includes_real_runtime_paths_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {"project.godot": b"config", "codigo/a.gd": b"code",
                     "cenas/a.tscn": b"scene", "dados/a.json": b"data",
                     "testes/a.gd": b"test", "assets/a.glb": b"model",
                     "tools/a.gd": b"tool", "ferramentas/a.gd": b"capture",
                     ".godot/cache": b"cache", "output/validation/a.png": b"output"}
            for name, data in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            manifest = physical_scope.snapshot_hashes(root)
            expected = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()
                        if not name.startswith((".godot/", "output/"))}
            self.assertEqual(manifest, expected)

    def test_import_failure_blocks_suites_even_with_zero_exit(self):
        for output in ("ERROR: missing resource", "SCRIPT ERROR: bad script", "Parse Error: invalid"):
            self.assertFalse(physical_scope.import_succeeded({"codigo": 0, "texto": output, "timeout": False}))
        self.assertFalse(physical_scope.import_succeeded({"codigo": 0, "texto": "", "timeout": True}))
        self.assertFalse(physical_scope.import_succeeded({"codigo": 1, "texto": "", "timeout": False}))
        self.assertTrue(physical_scope.import_succeeded({"codigo": 0, "texto": "Import complete", "timeout": False}))

    def test_command_keeps_native_suite_arguments_and_graphical_requirement(self):
        suite = {"script": "testes/cart_physics_checks.gd", "grafico": False, "argumentos": ["--loaded"]}
        command = physical_scope.suite_command("godot", Path("project"), suite, False, Path("engine.log"))
        self.assertIn("--headless", command)
        self.assertEqual(command[-2:], ["--", "--loaded"])
        self.assertIn("res://testes/cart_physics_checks.gd", command)
        graphical = {**suite, "grafico": True}
        self.assertNotIn("--headless", physical_scope.suite_command("godot", Path("project"), graphical, False, Path("engine.log")))


class GLBAuditContracts(unittest.TestCase):
    def make_glb(self, root, document, binary=None):
        payload = json.dumps(document).encode("utf-8")
        payload += b" " * (-len(payload) % 4)
        chunks = struct.pack("<I4s", len(payload), b"JSON") + payload
        if binary is not None:
            binary += b"\0" * (-len(binary) % 4)
            chunks += struct.pack("<I4s", len(binary), b"BIN\0") + binary
        path = root / "model.glb"
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)
        return path

    def test_percent_encoded_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "map 50%.bin").write_bytes(b"x")
            for uri in ("map%2050%25.bin", "data:;base64,eA%3D%3D", "data:,%FF"):
                with self.subTest(uri=uri):
                    path = self.make_glb(root, {"asset": {"version": "2.0"},
                        "buffers": [{"uri": uri, "byteLength": 1}]})
                    self.assertEqual(physical_scope.audit_glb(path)["errors"], [])

    def test_malformed_resource_escapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bad%ZZ.bin").write_bytes(b"x")
            (root / "bad\ufffd.bin").write_bytes(b"x")
            for uri in ("bad%ZZ.bin", "bad%FF.bin", "data:,bad%", "data:,bad%0"):
                with self.subTest(uri=uri):
                    path = self.make_glb(root, {"asset": {"version": "2.0"},
                        "buffers": [{"uri": uri, "byteLength": 1}]})
                    self.assertTrue(physical_scope.audit_glb(path)["errors"])

    def test_valid_container_padding_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_glb(Path(tmp), {"asset": {"version": "2.0"},
                "buffers": [{"byteLength": 5}], "bufferViews": [{"buffer": 0, "byteLength": 5}]}, b"12345")
            result = physical_scope.audit_glb(path)
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_truncated_container_and_lfs_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_glb(Path(tmp), {"asset": {"version": "2.0"}})
            path.write_bytes(path.read_bytes()[:-1])
            self.assertTrue(physical_scope.audit_glb(path)["errors"])
            path.write_text("version https://git-lfs.github.com/spec/v1\n")
            self.assertIn("LFS", " ".join(physical_scope.audit_glb(path)["errors"]))

    def test_invalid_buffer_view_and_missing_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_glb(Path(tmp), {"asset": {"version": "2.0"},
                "buffers": [{"byteLength": 4}], "bufferViews": [{"buffer": 0, "byteOffset": 3, "byteLength": 2}]}, b"1234")
            self.assertTrue(physical_scope.audit_glb(path)["errors"])
            path = self.make_glb(Path(tmp), {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 4}]})
            self.assertTrue(physical_scope.audit_glb(path)["errors"])

    def test_external_resources_and_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "image.png").write_bytes(b"image")
            path = self.make_glb(root, {"asset": {"version": "2.0"}, "images": [{"uri": "image.png"}]})
            result = physical_scope.audit_glb(path)
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["external_resources"], ["image.png"])
            path = self.make_glb(root, {"asset": {"version": "2.0"},
                "images": [{"uri": "missing.png"}, {"uri": "../escape.png"}, {"uri": "https://example.com/image.png"}]})
            self.assertEqual(len(physical_scope.audit_glb(path)["errors"]), 3)

    def test_bad_image_reference_and_embedded_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self.make_glb(root, {"asset": {"version": "2.0"}, "images": [{"bufferView": 0, "mimeType": "image/png"}]})
            self.assertTrue(physical_scope.audit_glb(path)["errors"])
            path = self.make_glb(root, {"asset": {"version": "2.0"}, "images": [{"uri": "data:image/png;base64,YQ=="}]})
            self.assertEqual(physical_scope.audit_glb(path)["errors"], [])

    def test_bad_texture_and_mesh_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_glb(Path(tmp), {"asset": {"version": "2.0"},
                "textures": [{"source": 3}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]})
            self.assertEqual(len(physical_scope.audit_glb(path)["errors"]), 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
