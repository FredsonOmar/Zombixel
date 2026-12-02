"""Offline projection regressions: native capture must import only its inputs."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_preview_server as preview
import open_asset_catalog as launcher

SCRATCH = preview.default_scratch_dir()


class CaptureInputTests(unittest.TestCase):
    def test_native_capture_projects_real_dependencies_not_unrelated_authoring(self):
        with tempfile.TemporaryDirectory(prefix='catalog-projection-test-', dir=SCRATCH) as temp:
            root = Path(temp) / 'source'
            files = {
                'project.godot': 'config_version=5\n',
                'codigo/main.gd': 'extends Node\nconst DIR = "res://assets/plants/"\nvar texture = "res://assets/required.png"\n',
                'cenas/main.tscn': '[gd_scene format=3]\n',
                'ferramentas/asset_preview_capture.gd': 'extends SceneTree\n',
                'ferramentas/asset_preview_campaign.gd': 'extends RefCounted\n',
                'ferramentas/export_preview_models.gd': 'extends SceneTree\n',
                'tools/importar_bloco_residencial.gd': '@tool\nextends EditorScenePostImport\n',
                'assets/required.png': 'required texture bytes',
                'assets/required.png.import': 'required importer sidecar',
                'assets/plants/plant.gltf': '{"buffers":[{"uri":"plant.bin"}],"images":[{"uri":"textures/leaf.png"}]}',
                'assets/plants/plant.bin': 'mesh bytes',
                'assets/plants/textures/leaf.png': 'atlas bytes',
                'assets/unrelated/huge.glb': 'not referenced',
                'assets/unrelated/huge.blend': 'authoring only',
                'ferramentas/another-editor/runtime/browser-profile/Default/Cookies': 'never copy browser profile',
            }
            for name, text in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8')
            before = {n: (root / n).read_bytes() for n in files}
            seen = {}
            def stop_after_copy(command, **kwargs):
                project = Path(kwargs['cwd'])
                seen.update({p.relative_to(project).as_posix(): p.read_bytes() for p in project.rglob('*') if p.is_file()})
                return mock.Mock(returncode=1, stdout='deliberate offline stop before native import', stderr='')
            state = preview.PreviewState(Path(temp) / 'exports', sys.executable, root)
            with mock.patch.object(preview.subprocess, 'run', side_effect=stop_after_copy):
                self.assertFalse(state.capture_scene())
            for name in files:
                self.assertEqual((root / name).read_bytes(), before[name], name)
            self.assertIn('assets/required.png', seen)
            self.assertIn('assets/required.png.import', seen)
            self.assertIn('assets/plants/plant.bin', seen)
            self.assertIn('assets/plants/textures/leaf.png', seen)
            self.assertNotIn('assets/unrelated/huge.glb', seen)
            self.assertNotIn('assets/unrelated/huge.blend', seen)
            self.assertFalse(any('browser-profile' in n for n in seen))

    def test_tool_browser_profile_state_does_not_invalidate_catalog(self):
        with tempfile.TemporaryDirectory(prefix='catalog-profile-fingerprint-', dir=SCRATCH) as temp:
            root = Path(temp)
            (root / 'ferramentas').mkdir()
            (root / 'ferramentas/exporter.py').write_text('version=1', encoding='utf-8')
            before = launcher.fingerprint(root)
            generated = root / 'ferramentas/editor/runtime/browser-profile/Default/Preferences'
            generated.parent.mkdir(parents=True)
            generated.write_text('browser-only state', encoding='utf-8')
            self.assertEqual(launcher.fingerprint(root), before)
            (root / 'ferramentas/exporter.py').write_text('version=2', encoding='utf-8')
            self.assertNotEqual(launcher.fingerprint(root), before)

    def test_unrelated_authoring_tools_do_not_invalidate_but_runtime_helpers_do(self):
        with tempfile.TemporaryDirectory(prefix='catalog-tool-scope-', dir=SCRATCH) as temp:
            root = Path(temp)
            (root/'codigo').mkdir()
            (root/'ferramentas').mkdir()
            (root/'codigo/main.gd').write_text('extends Node\nconst HELPER = "res://ferramentas/needed/helper.gd"', encoding='utf-8')
            helper = root/'ferramentas/needed/helper.gd'
            helper.parent.mkdir()
            helper.write_text('extends RefCounted\n', encoding='utf-8')
            first = launcher.fingerprint(root)
            unrelated = root/'ferramentas/separate_asset/build.py'
            unrelated.parent.mkdir()
            unrelated.write_text('# independent art authoring, not catalog/runtime', encoding='utf-8')
            self.assertEqual(launcher.fingerprint(root), first)
            helper.write_text('extends RefCounted\nconst VERSION = 2', encoding='utf-8')
            second = launcher.fingerprint(root)
            self.assertNotEqual(second, first)
            output = root/'assets/new-authored-model.glb'
            output.parent.mkdir()
            output.write_bytes(b'actual new source model')
            self.assertNotEqual(launcher.fingerprint(root), second)


if __name__ == '__main__':
    unittest.main(verbosity=2)
