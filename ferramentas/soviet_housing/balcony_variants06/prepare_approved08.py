"""Separate native viewer; keep earlier interrupted assembly/captures intact."""
from pathlib import Path
import importlib.util
import json
import os
import sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-variants06'


def main():
    assets=UNIT/'approved08-assets';out=UNIT/'inspecao-aprovada08'
    assert not out.exists()
    manifest=json.loads((assets/'manifest.json').read_text())
    spec=importlib.util.spec_from_file_location('approved08_view_adapter',ROOT/'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py')
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter);adapter.UNIT=UNIT
    sys.argv=[str(__file__),'--model',str(assets/'shell.glb'),'--out',str(out)];adapter.main()
    for name in ('open_rail','glazed_smooth','glazed_siding','glazed_aged'):os.link(assets/(name+'.glb'),out/(name+'.glb'))
    scene=out/'inspection.tscn';text=scene.read_text(encoding='utf-8');assert text.count('path="res://inspection_free.gd"')==1
    scene.write_text(text.replace('path="res://inspection_free.gd"','path="res://balcony_generator.gd"'),encoding='utf-8')
    p=out/'project.godot';text=p.read_text(encoding='utf-8');p.write_text(text.replace('hermes_symmetric_section02_inspection','hermes_balcony_variants06_approved08'),encoding='utf-8')
    for name in ('balcony_generator.gd','generation_checks.gd'):
        source_name='balcony_generator_approved08.gd' if name=='balcony_generator.gd' else name
        with (out/name).open('xb') as f:f.write((Path(__file__).parent/source_name).read_bytes())
    p=out/'inspection_checks.gd';text=p.read_text(encoding='utf-8');assert text.count('Vector3(6.0, 8.5, 5.1)')==1
    p.write_text(text.replace('Vector3(6.0, 8.5, 5.1)','Vector3(8.0, 8.5, 5.1)'),encoding='utf-8')
    print('APPROVED08_VIEWER_READY',out)


if __name__=='__main__':main()
