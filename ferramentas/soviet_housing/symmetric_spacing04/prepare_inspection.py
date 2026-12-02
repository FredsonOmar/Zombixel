"""Reuse current camera with wider facade and spacing-focused capture."""
from pathlib import Path
import importlib.util
import os
import sys

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-spacing04'
ADAPTER = ROOT / 'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py'

if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('verified_symmetric_camera04', ADAPTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.UNIT = UNIT
    module.main()
    destination = Path(sys.argv[sys.argv.index('--out') + 1])
    project = destination / 'project.godot'
    text = project.read_text(encoding='utf-8')
    original = 'config/custom_user_dir_name="hermes_symmetric_section02_inspection"'
    assert text.count(original) == 1
    project.write_text(text.replace(original, 'config/custom_user_dir_name="hermes_symmetric_spacing04_inspection"'), encoding='utf-8')
    checker = destination / 'inspection_checks.gd'
    text = checker.read_text(encoding='utf-8')
    assert text.count('Vector3(6.0, 8.5, 5.1)') == 1
    checker.write_text(text.replace('Vector3(6.0, 8.5, 5.1)', 'Vector3(8.0, 8.5, 5.1)'), encoding='utf-8')
    import json
    claim = json.loads((UNIT / 'claim.json').read_text())
    os.link(claim['source_model'], destination / 'baseline03.glb')
