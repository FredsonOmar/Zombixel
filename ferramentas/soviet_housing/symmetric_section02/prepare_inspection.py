"""Parent-owned graphical viewer for a single approved-scope symmetric study."""
from pathlib import Path
import argparse
import hashlib
import json
import os

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-section02'
OLD = ROOT / 'output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    model, out = args.model.resolve(), args.out.resolve()
    assert model.is_file() and model.is_relative_to(UNIT.resolve())
    assert not out.exists() and out.is_relative_to(UNIT.resolve())
    claim = json.loads((UNIT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert digest(claim['source_model']) == claim['source_sha256']
    script = (OLD / 'inspection_free.gd').read_text(encoding='utf-8')
    script = once(script, 'const ENTRY_TARGET := Vector3(7.5, 1.75, 5.2)',
                  'const ENTRY_TARGET := Vector3(0, 1.75, 5.2)')
    script = once(script, '\tcamera.near = 0.01\n\treset_view()',
                  '\tcamera.near = 0.01\n\tshow_building()')
    script = script.replace('6: prédio inteiro', '6: seção simétrica inteira')
    scene = (OLD / 'entrada_inspecao_livre.tscn').read_text(encoding='utf-8')
    scene = once(scene, 'res://modelo_parede_sem_ressaltos.glb', 'res://secao_simetrica.glb')
    scene = once(scene, 'name="InspecaoEntradaLivre"', 'name="InspecaoSecaoSimetrica"')
    tests = (OLD / 'free_inspection_checks.gd').read_text(encoding='utf-8')
    tests = once(tests, 'var baseline := OS.get_environment("FREE_INSPECTION_BASELINE") == "1"',
                 'var baseline := false')
    tests = once(tests, 'load("res://entrada_parede_lisa.tscn" if baseline else "res://entrada_inspecao_livre.tscn")',
                 'load("res://inspection.tscn")')
    tests = once(tests, 'FileAccess.get_sha256("res://modelo_parede_sem_ressaltos.glb") == "529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f"',
                 'FileAccess.get_sha256("res://secao_simetrica.glb") == "%s"' % digest(model))
    tests = tests.replace('Vector3(7.5, 1.75, 5.2)', 'Vector3(0, 1.75, 5.2)')
    tests = once(tests, 'camera.size > 50 and camera.position.is_finite()',
                 'camera.size > 20 and camera.size < 45 and camera.position.is_finite()')
    tests = once(tests, '\tawait capture("predio-inteiro")', '\tawait capture("secao-geral")')
    views = '''\tkey(KEY_6)
\tinstance.set("yaw", 0.0)
\tinstance.set("pitch", 0.0)
\tinstance.call("update_camera")
\tawait capture("secao-frente")
\tinstance.set("yaw", PI)
\tinstance.call("update_camera")
\tawait capture("secao-tras")
\tinstance.set("yaw", -0.6)
\tinstance.set("pitch", 0.55)
\tinstance.call("update_camera")
\tawait capture("secao-cobertura")
\tinstance.set("yaw", 0.6)
\tinstance.set("pitch", 0.18)
\tinstance.call("update_camera")
\tawait capture("secao-direita")
\tkey(KEY_1)
\tkey(KEY_R)
\tinstance.set("yaw", 0.0)
\tinstance.set("pitch", 0.12)
\tinstance.set("target", Vector3(6.0, 8.5, 5.1))
\tcamera.size = 11.8
\tinstance.call("update_camera")
\tawait capture("sacadas-direita")
'''
    tests = once(tests, '\tvar report := {"passed": true', views + '\tvar report := {"passed": true')
    tests = tests.replace('"model_unchanged": true', '"current_model_hash_verified": true')
    tests = tests.replace('Private inspection navigation only; no gameplay',
                           'One new symmetric exterior section, graphical input and current model; no gameplay')
    project = '''config_version=5
[application]
config/name="Secao residencial simetrica — inspecao"
run/main_scene="res://inspection.tscn"
config/use_custom_user_dir=true
config/custom_user_dir_name="hermes_symmetric_section02_inspection"
config/features=PackedStringArray("4.7", "GL Compatibility")
[display]
window/size/viewport_width=1300
window/size/viewport_height=1000
window/size/window_width_override=1100
window/size/window_height_override=846
[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
anti_aliasing/quality/msaa_3d=2
'''
    out.mkdir()
    os.link(model, out / 'secao_simetrica.glb')
    assert digest(out / 'secao_simetrica.glb') == digest(model)
    for name, contents in [('project.godot', project), ('inspection.tscn', scene),
                           ('inspection_free.gd', script), ('inspection_checks.gd', tests)]:
        with (out / name).open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(contents)
    with (out / 'input-binding.json').open('x', encoding='utf-8') as stream:
        json.dump({'model': str(model), 'sha256': digest(model), 'hardlink': True,
                   'parent_adapter_sha256': digest(__file__), 'historical_camera_sha256': digest(OLD / 'inspection_free.gd')}, stream, indent=2)
    print('SYMMETRIC_INSPECTION_PREPARED', out)


if __name__ == '__main__':
    main()
