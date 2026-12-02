"""Review v3 in place without replacing the rejected canonical model."""
from pathlib import Path
import importlib.util
import sys
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
spec=importlib.util.spec_from_file_location('grocery_base_review',HERE.parent/'review.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
OUT=ROOT/'output/soviet-grocery-store/v3-reference-study/review'
base.OUT=OUT
base.MODEL=ROOT/'output/soviet-grocery-store/v3-reference-study/model-r3/soviet_grocery_store_v3.glb'


def prepare():
    page,runtime,model,meta=base.prepare()
    source=runtime.decode('utf-8')
    anchor='camera.position.set(fitDistance*.60,targetY+fitDistance*.39,fitDistance*.69)'
    if source.count(anchor)!=1:raise ValueError('Default review camera anchor changed')
    source=source.replace(anchor,'camera.position.set(-fitDistance*.54,targetY+fitDistance*.015,fitDistance*.68)')
    source=source.replace('targetY+fitDistance*.18,fitDistance','targetY+fitDistance*.01,fitDistance')
    return page,source.encode('utf-8'),model,meta


if __name__=='__main__':
    base.review.OUT=OUT;base.review.prepare=prepare
    try:base.review.main()
    except Exception:
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
