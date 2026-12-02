"""Exercise actual root launcher; capture this revision's exact native window."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-partial09'
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('partial09_owned_hwnd',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.UNIT=UNIT;module.PROJECT=UNIT/'inspecao';module.main()
