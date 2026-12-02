from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('door10_exact_launcher',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-access-doors10'
module.PROJECT=module.UNIT/'inspecao'
if __name__=='__main__':module.main()
