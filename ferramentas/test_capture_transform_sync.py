"""Capture synchronization source contracts; native graphical evidence is separate."""
from pathlib import Path
import re
import unittest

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


if __name__ == '__main__':
    unittest.main(verbosity=2)
