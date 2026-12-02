"""Reuse the same isolated viewer, pointing only to the sign-corrected v6."""
from pathlib import Path
import importlib.util
import traceback
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('v5_review',ROOT/'ferramentas/soviet_grocery_store/v5/review.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
OUT=ROOT/'output/soviet-grocery-store/v6-reference-sign/review'
previous.base.OUT=OUT
previous.base.MODEL=ROOT/'output/soviet-grocery-store/v6-reference-sign/candidate-b/soviet_grocery_store_v6.glb'
if __name__=='__main__':
    previous.base.review.OUT=OUT;previous.base.review.prepare=previous.prepare
    try:previous.base.review.main()
    except Exception:
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
