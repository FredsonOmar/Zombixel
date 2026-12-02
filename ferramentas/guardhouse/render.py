"""Guardhouse renders using this sequence's existing import-safe render harness."""
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_guardhouse_render',ROOT/'ferramentas/bus_shelter/render.py')
render=importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
render.MODEL=ROOT/'assets/environment_3d/guardhouse/guarita.glb'
render.OUT=ROOT/'output/guardhouse'
if __name__=='__main__':
    render.main()
