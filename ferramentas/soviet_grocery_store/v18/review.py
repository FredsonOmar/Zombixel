"""Existing isolated viewer, unchanged materials, corrected left corner derivative."""
from pathlib import Path
import importlib.util,traceback
ROOT=Path(__file__).resolve().parents[3];s=importlib.util.spec_from_file_location('v15_review',ROOT/'ferramentas/soviet_grocery_store/v15/review.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old);base=old.base
OUT=ROOT/'output/soviet-grocery-store/v18-corner/review';base.OUT=OUT;base.MODEL=ROOT/'output/soviet-grocery-store/v18-corner/candidate-e/soviet_grocery_store_v18.glb'
if __name__=='__main__':
 base.review.OUT=OUT;base.review.prepare=old.old.previous.prepare
 try:base.review.main()
 except Exception:
  OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
