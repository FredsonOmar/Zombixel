"""Small isolated native project; source assets reused by hardlink."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-variants06'


def main():
    model_dir = UNIT / 'final-assets'
    out = UNIT / 'inspecao'
    assert not out.exists()
    ids = ('open_rail', 'glazed_smooth', 'glazed_siding', 'glazed_aged')
    assert (model_dir / 'shell.glb').is_file()
    library_dir = UNIT / 'palette-libraries'
    for name in ids:
        assert (library_dir / (name + '.glb')).is_file(), name
    spec = importlib.util.spec_from_file_location('variants06_camera', ROOT / 'ferramentas/soviet_housing/symmetric_section02/prepare_inspection.py')
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    adapter.UNIT = UNIT
    sys.argv = [str(__file__), '--model', str(model_dir / 'shell.glb'), '--out', str(out)]
    adapter.main()
    for id in ids:
        os.link(library_dir / (id + '.glb'), out / (id + '.glb'))
    scene = out / 'inspection.tscn'
    text = scene.read_text(encoding='utf-8')
    assert text.count('path="res://inspection_free.gd"') == 1
    scene.write_text(text.replace('path="res://inspection_free.gd"', 'path="res://balcony_generator.gd"'), encoding='utf-8')
    project = out / 'project.godot'
    text = project.read_text(encoding='utf-8')
    project.write_text(text.replace('hermes_symmetric_section02_inspection', 'hermes_balcony_variants06_inspection'), encoding='utf-8')
    for name in ('balcony_generator.gd', 'generation_checks.gd'):
        os.link(Path(__file__).parent / name, out / name)
    tests = out / 'inspection_checks.gd'
    text = tests.read_text(encoding='utf-8')
    assert text.count('Vector3(6.0, 8.5, 5.1)') == 1
    tests.write_text(text.replace('Vector3(6.0, 8.5, 5.1)', 'Vector3(8.0, 8.5, 5.1)'), encoding='utf-8')
    print('VARIANTS06_INSPECTION_READY', out)


if __name__ == '__main__':
    main()
