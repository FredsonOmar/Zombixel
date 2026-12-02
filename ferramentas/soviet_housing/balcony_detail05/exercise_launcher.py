"""Exercise actual VBS and capture the exact owned balcony revision window."""
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-detail05'

if __name__ == '__main__':
    helper = ROOT / 'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py'
    spec = importlib.util.spec_from_file_location('balcony05_scoped_window', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.UNIT = UNIT
    module.PROJECT = UNIT / 'inspecao-refined'
    module.main()
