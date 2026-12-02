"""Run the exact root VBS and capture only the current variant viewer HWND."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-variants06'
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('variant06_owned_window',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.UNIT=UNIT;module.PROJECT=UNIT/'inspecao-aprovada08';module.main()
