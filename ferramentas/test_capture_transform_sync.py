"""Capture synchronization source contracts; native graphical evidence is separate."""
from pathlib import Path
import re
import unittest
import hashlib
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


if __name__ == '__main__':
    unittest.main(verbosity=2)
