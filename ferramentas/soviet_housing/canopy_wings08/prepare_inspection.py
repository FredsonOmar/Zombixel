"""Isolated view of centre-flat/wing-slope correction, historical viewers intact."""
from pathlib import Path
import importlib.util
import json
import os
import sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/canopy-wings08'
if __name__=='__main__':
    spec=importlib.util.spec_from_file_location('wings08_camera',ROOT/'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.UNIT=UNIT
    module.main()
    out=Path(sys.argv[sys.argv.index('--out')+1]);p=out/'project.godot';text=p.read_text();p.write_text(text.replace('hermes_symmetric_section02_inspection','hermes_canopy_wings08_inspection'))
    claim=json.loads((UNIT/'claim.json').read_text());os.link(claim['source_model'],out/'baseline07.glb')
    os.link(Path(__file__).with_name('compare_wings.gd'),out/'compare_wings.gd')
    p=out/'inspection_checks.gd';text=p.read_text();assert text.count('Vector3(6.0, 8.5, 5.1)')==1;p.write_text(text.replace('Vector3(6.0, 8.5, 5.1)','Vector3(8.0, 8.5, 5.1)'))
