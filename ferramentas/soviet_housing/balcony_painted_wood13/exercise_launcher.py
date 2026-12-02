"""Exercise actual wood13 root VBS and capture exact owned HWND."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('wood13_exact_launcher',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
h.UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-painted-wood13'
h.PROJECT=h.UNIT/'inspecao'
if __name__=='__main__':h.main()
