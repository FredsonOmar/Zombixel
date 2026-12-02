"""Isolated balcony-detail viewer, reusing existing free-camera controls."""
from pathlib import Path
import importlib.util
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-detail05'

if __name__ == '__main__':
    path = ROOT / 'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py'
    spec = importlib.util.spec_from_file_location('balcony05_camera_adapter', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.UNIT = UNIT
    module.main()
    destination = Path(sys.argv[sys.argv.index('--out')+1])
    project = destination/'project.godot'
    text = project.read_text(encoding='utf-8')
    before = 'config/custom_user_dir_name="hermes_symmetric_section02_inspection"'
    assert text.count(before)==1
    project.write_text(text.replace(before,'config/custom_user_dir_name="hermes_balcony_detail05_inspection"'),encoding='utf-8')
    test = destination/'inspection_checks.gd'
    text = test.read_text(encoding='utf-8')
    assert text.count('Vector3(6.0, 8.5, 5.1)')==1
    test.write_text(text.replace('Vector3(6.0, 8.5, 5.1)','Vector3(8.0, 8.5, 5.1)'),encoding='utf-8')
    claim = json.loads((UNIT/'claim.json').read_text())
    os.link(claim['source_model'],destination/'baseline04.glb')
