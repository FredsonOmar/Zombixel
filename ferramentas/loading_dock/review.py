"""Loading-platform-only viewer configuration; original GLB and shared renderer."""
from pathlib import Path
import importlib.util
import sys
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_dock_viewer',ROOT/'ferramentas/guardhouse/review.py')
review=importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
review.MODEL=ROOT/'assets/environment_3d/loading_dock/plataforma_carga.glb'
review.OUT=ROOT/'output/loading-dock'


def prepare():
    page,runtime,model,meta=review.prepare()
    page=page.replace('Guarita de vigilância — avaliação'.encode(),'Plataforma de carga — avaliação'.encode())
    page=page.replace(b'Porta de servi\xc3\xa7o',b'Traseira')
    page=page.replace(b'"guardhouse"',b'"loading-dock"')
    review.lifecycle.atomic_write(review.OUT/'review.html',page)
    return page,runtime,model,meta


if __name__=='__main__':
    review.lifecycle.OUT=review.OUT
    review.lifecycle.prepare=prepare
    try:
        review.lifecycle.main()
    except Exception:
        import traceback
        review.OUT.mkdir(parents=True,exist_ok=True)
        (review.OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
