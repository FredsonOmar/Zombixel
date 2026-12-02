"""Exercise the real root launcher and capture only this revision's HWND."""
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-spacing04'

if __name__ == '__main__':
    path = ROOT / 'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py'
    spec = importlib.util.spec_from_file_location('scoped_launcher_capture04', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.UNIT = UNIT
    module.PROJECT = UNIT / 'inspecao'
    module.main()
