"""Existing scoped viewer on the exact no-conduit/no-lamp derivative."""
from pathlib import Path
import importlib.util,traceback
ROOT=Path(__file__).resolve().parents[3];s=importlib.util.spec_from_file_location('v13_review',ROOT/'ferramentas/soviet_grocery_store/v13/review.py');previous=importlib.util.module_from_spec(s);s.loader.exec_module(previous);base=previous.base
OUT=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp/review';base.OUT=OUT;base.MODEL=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.glb'
if __name__=='__main__':
 base.review.OUT=OUT;base.review.prepare=previous.prepare
 try:base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
