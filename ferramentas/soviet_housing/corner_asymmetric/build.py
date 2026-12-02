"""Build both conditions of the asymmetric L from the shared original builder."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'ferramentas/soviet_housing/corner_l'))
from build import build
if __name__ == '__main__':
    build(False, 'asymmetric')
    build(True, 'asymmetric')
