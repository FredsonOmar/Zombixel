"""Run proven ready-frame acceptance with explicit17 ownership and destination."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
def main():
    path=ROOT/'ferramentas/soviet_housing/balcony_window_types16/exercise.py'
    s=importlib.util.spec_from_file_location('inner17_launcher',path);assert s and s.loader
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);setattr(m,'UNIT',UNIT);m.main()
if __name__=='__main__':main()
