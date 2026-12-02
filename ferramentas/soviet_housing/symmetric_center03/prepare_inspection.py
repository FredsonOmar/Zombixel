"""Reuse the verified camera adapter with a new owned unit and user directory."""
from pathlib import Path
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-center03'
ADAPTER = ROOT / 'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py'

if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('unchanged_symmetric_camera_adapter', ADAPTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.UNIT = UNIT
    module.main()
    destination = Path(sys.argv[sys.argv.index('--out') + 1])
    project = destination / 'project.godot'
    text = project.read_text(encoding='utf-8')
    before = 'config/custom_user_dir_name="hermes_symmetric_section02_inspection"'
    assert text.count(before) == 1
    project.write_text(text.replace(before, 'config/custom_user_dir_name="hermes_symmetric_center03_inspection"'), encoding='utf-8')
