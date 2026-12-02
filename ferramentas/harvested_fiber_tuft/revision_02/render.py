"""Reimport the exact repaired study02 GLB through the existing renderer.
Own fresh paths only; study01 geometry, captures and renderer stay untouched.
"""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/harvested-fiber-tuft/refinement-02'

def main():
    model=OUT/'staging/frame-fixed-a.glb';dest=OUT/'renders-frame-a';manifest=OUT/'renders-frame-a.json'
    if dest.exists() or manifest.exists():raise FileExistsError('Fresh capture destination required')
    spec=importlib.util.spec_from_file_location('fiber02_original_render',HERE.parent/'render.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.MODEL=model;m.STAGING=model.parent;m.RENDERS=dest;m.MANIFEST=manifest;m.SCRIPT=Path(__file__).resolve()
    m.main()
    r=json.loads(manifest.read_text(encoding='utf8'))
    r['shared_renderer']={'path':'ferramentas/harvested_fiber_tuft/render.py','sha256':m.sha(HERE.parent/'render.py')}
    r['limits']='Same study01 renderer/light/camera formulas; framing fitted independently to actual bounds. Detail intentionally crops strands. Not human acceptance or engine validation.'
    manifest.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
if __name__=='__main__':main()
