"""Pier-only configuration of the existing read-only viewer and lifecycle."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_timber_pier_viewer',ROOT/'ferramentas/guardhouse/review.py')
review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
review.MODEL=ROOT/'assets/environment_3d/timber_fishing_pier/pier_madeira.glb'
review.OUT=ROOT/'output/timber-fishing-pier'


def prepare():
    page,runtime,model,meta=review.prepare()
    for old,new in [('Guarita de vigilância — avaliação','Píer de madeira em T — avaliação'),('"guardhouse"','"timber-fishing-pier"'),('Porta de serviço','Outro lado'),('Cobertura','Topo')]:
        if old.encode() not in page:raise ValueError('Shared viewer template changed: '+old)
        page=page.replace(old.encode(),new.encode())
    review.lifecycle.atomic_write(review.OUT/'review.html',page)
    return page,runtime,model,meta


if __name__=='__main__':
    review.lifecycle.OUT=review.OUT;review.lifecycle.prepare=prepare
    try:review.lifecycle.main()
    except Exception:
        import traceback
        review.OUT.mkdir(parents=True,exist_ok=True)
        (review.OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
