"""Window-scoped review of the surface-only v4 without changing v3."""
from pathlib import Path
import importlib.util
import sys
import traceback
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
spec=importlib.util.spec_from_file_location('grocery_base_review',HERE.parent/'review.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
OUT=ROOT/'output/soviet-grocery-store/v4-localized-finish/review'
base.OUT=OUT
base.MODEL=ROOT/'output/soviet-grocery-store/v4-localized-finish/candidate-d/soviet_grocery_store_v4.glb'


def prepare():
    page,runtime,model,meta=base.prepare()
    text=runtime.decode('utf-8')
    anchor='camera.position.set(fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69)'
    if text.count(anchor)!=1:raise ValueError('Review camera anchor changed')
    text=text.replace(anchor,'camera.position.set(-fitDistance*.54,targetY+fitDistance*.015,fitDistance*.68)')
    text=text.replace('targetY+fitDistance*.18,fitDistance','targetY+fitDistance*.01,fitDistance')
    return page,text.encode('utf-8'),model,meta

if __name__=='__main__':
    base.review.OUT=OUT;base.review.prepare=prepare
    try:base.review.main()
    except Exception:
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
