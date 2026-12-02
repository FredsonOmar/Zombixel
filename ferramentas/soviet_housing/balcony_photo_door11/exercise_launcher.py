"""Exercise exact revision11 clickable launcher and its own native window."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('photo11_actual_launcher',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
helper.UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-photo-door11'
helper.PROJECT=helper.UNIT/'inspecao-finalizada'
if __name__=='__main__':helper.main()
