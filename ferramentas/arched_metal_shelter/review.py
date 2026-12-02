"""Configure the existing viewer without touching its shared sources."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_curved_shelter_viewer',ROOT/'ferramentas/guardhouse/review.py');review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
review.MODEL=ROOT/'assets/environment_3d/arched_metal_shelter/abrigo_metalico_curvo.glb';review.OUT=ROOT/'output/arched-metal-shelter'


def prepare():
    page,runtime,model,meta=review.prepare();page=page.replace('Guarita de vigilância — avaliação'.encode(),'Abrigo metálico curvo — avaliação'.encode()).replace(b'"guardhouse"',b'"arched-metal-shelter"').replace('Porta de serviço'.encode(),b'Traseira').replace(b'Cobertura',b'Topo');review.lifecycle.atomic_write(review.OUT/'review.html',page);return page,runtime,model,meta


if __name__=='__main__':
    review.lifecycle.OUT=review.OUT;review.lifecycle.prepare=prepare
    try:review.lifecycle.main()
    except Exception:
        import traceback
        (review.OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
