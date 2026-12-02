"""Reuse the actual glass/inside viewer, only model and own output change."""
from pathlib import Path
import importlib.util,traceback
ROOT=Path(__file__).resolve().parents[3];s=importlib.util.spec_from_file_location('v14_review',ROOT/'ferramentas/soviet_grocery_store/v14/review.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old);base=old.base
OUT=ROOT/'output/soviet-grocery-store/v15-storefront/review';base.OUT=OUT;base.MODEL=ROOT/'output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.glb'
if __name__=='__main__':
 base.review.OUT=OUT;base.review.prepare=old.previous.prepare
 try:base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
