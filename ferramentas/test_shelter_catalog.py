"""Actual production bed geometry, separate from gameplay regression."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_preview_server as preview
ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')

class ShelterCatalogTests(unittest.TestCase):
    def test_real_bed_is_expected_only_from_authoritative_runtime_source(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            (root/'dados/mundo').mkdir(parents=True)
            (root/'codigo/sistema').mkdir(parents=True)
            (root/'dados/mundo/conteudo_mundo.gd').write_text('const CATALOG: Dictionary = {\n "house": {"size": Vector2(1,1)},\n}\n')
            self.assertNotIn('shelter-bed', preview.expected_model_ids(root))
            (root/'codigo/sistema/expedition_campaign.gd').write_text((ROOT/'codigo/sistema/expedition_campaign.gd').read_text(encoding='utf-8'), encoding='utf-8')
            self.assertIn('shelter-bed', preview.expected_model_ids(root))

    def test_real_bed_geometry_exports_without_starting_campaign_or_reading_saves(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            root = Path(tmp)
            for name in ('codigo', 'dados', 'cenas'):
                shutil.copytree(ROOT/name,root/name)
            (root/'ferramentas').mkdir()
            (root/'exports').mkdir()
            shutil.copy2(ROOT/'ferramentas/asset_preview_campaign.gd',root/'ferramentas/exporter.gd')
            (root/'project.godot').write_text('config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
            (root/'ferramentas/check.gd').write_text('''extends SceneTree
func _initialize() -> void:
    var exporter = load("res://ferramentas/exporter.gd")
    if not exporter.has_method("export_shelter"):
        print("MISSING_SHELTER_EXPORT")
        quit(1)
        return
    var result: Dictionary = exporter.export_shelter(ProjectSettings.globalize_path("res://exports"))
    print("SHELTER_EXPORT_RESULT " + JSON.stringify(result))
    quit(0 if result.ok else 1)
''')
            run = subprocess.run([preview.GODOT_DEFAULT,'--headless','--path',str(root),'--script','res://ferramentas/check.gd'],capture_output=True,text=True,encoding='utf-8',timeout=45)
            output = run.stdout+run.stderr
            self.assertEqual(run.returncode,0,output)
            self.assertNotRegex(output,r'(?:SCRIPT ERROR:|ERROR:)')
            line=next(line for line in output.splitlines() if line.startswith('SHELTER_EXPORT_RESULT '))
            result=json.loads(line.removeprefix('SHELTER_EXPORT_RESULT '))
            self.assertTrue(result['ok'])
            self.assertEqual(len(result['models']),1)
            model=result['models'][0]
            self.assertEqual(model['slug'],'shelter-bed')
            self.assertEqual(model['source'],'codigo/sistema/expedition_campaign.gd::_build_shelter_bed_visual')
            self.assertEqual(preview.validate_glb((root/'exports/shelter-bed.glb').read_bytes()),8)
            self.assertEqual(model['meshes'],8)

if __name__ == '__main__':
    unittest.main()
