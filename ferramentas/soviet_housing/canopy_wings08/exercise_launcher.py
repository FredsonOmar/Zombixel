"""Exercise the actual root VBS and capture only this owned Godot window."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/canopy-wings08'
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('wings08_window',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.UNIT=UNIT;module.PROJECT=UNIT/'inspecao';module.main()
