"""Parent-owned isolated Godot inspection; no source-model edits."""
from pathlib import Path
import argparse
import hashlib
import json
import os

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/khrushchyovka-section01'
OLD = ROOT / 'output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError('Unexpected adapter anchor: ' + old[:90])
    return text.replace(old, new, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--body', type=Path, required=True)
    parser.add_argument('--west', type=Path, required=True)
    parser.add_argument('--east', type=Path, required=True)
    parser.add_argument('--width', type=float, default=18.0)
    parser.add_argument('--out', type=Path, default=UNIT / 'inspecao')
    args = parser.parse_args()
    dest = args.out.resolve()
    if dest.exists() or not dest.is_relative_to(UNIT.resolve()):
        raise RuntimeError('Fresh owned viewer output required')
    claim = json.loads((UNIT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(claim['source_model']) == claim['source_sha256']
    inputs = {'secao_miolo.glb': args.body.resolve(),
              'tampa_esquerda.glb': args.west.resolve(),
              'tampa_direita.glb': args.east.resolve()}
    assert args.width == 18.0
    for path in inputs.values():
        assert path.is_file() and path.is_relative_to(UNIT.resolve()), path
    camera = (OLD / 'inspection_free.gd').read_text(encoding='utf-8')
    camera = replace_once(camera, '\tcamera.near = 0.01\n\treset_view()',
                          '\tcamera.near = 0.01\n\tshow_building()')
    camera = camera.replace('6: prédio inteiro', '6: seção inteira')
    scene = (OLD / 'entrada_inspecao_livre.tscn').read_text(encoding='utf-8')
    scene = replace_once(scene, 'res://modelo_parede_sem_ressaltos.glb', 'res://secao_fechada.tscn')
    scene = replace_once(scene, 'name="InspecaoEntradaLivre"', 'name="InspecaoSecaoModular"')
    tests = (OLD / 'free_inspection_checks.gd').read_text(encoding='utf-8')
    tests = replace_once(tests, 'var baseline := OS.get_environment("FREE_INSPECTION_BASELINE") == "1"',
                         'var baseline := false')
    tests = replace_once(tests, 'load("res://entrada_parede_lisa.tscn" if baseline else "res://entrada_inspecao_livre.tscn")',
                         'load("res://inspection.tscn")')
    old_hash_check = '\tif not require_check(FileAccess.get_sha256("res://modelo_parede_sem_ressaltos.glb") == "529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f", "Unchanged current model hash"):\n\t\treturn'
    checks = []
    for name, path in inputs.items():
        checks.append('\tif not require_check(FileAccess.get_sha256("res://%s") == "%s", "Current asset hash %s"):\n\t\treturn' % (name, sha(path), name))
    tests = replace_once(tests, old_hash_check, '\n'.join(checks))
    tests = replace_once(tests, 'camera.size > 50 and camera.position.is_finite()',
                         'camera.size > 18 and camera.size < 40 and camera.position.is_finite()')
    tests = replace_once(tests, '\tawait capture("predio-inteiro")',
                         '\tawait capture("secao-geral")')
    extra_views = '''\tkey(KEY_6)
\tinstance.set("yaw", 0.0)
\tinstance.set("pitch", 0.0)
\tinstance.call("update_camera")
\tawait capture("secao-frente")
\tinstance.set("yaw", PI)
\tinstance.call("update_camera")
\tawait capture("secao-tras")
\tinstance.set("yaw", -1.068)
\tinstance.set("pitch", 0.5)
\tinstance.call("update_camera")
\tawait capture("secao-telhado")
\tinstance.set("yaw", 1.068)
\tinstance.set("pitch", 0.18)
\tinstance.call("update_camera")
\tawait capture("secao-direita")
\tinstance.get_node("ModeloCorrigido/TampaEsquerda").visible = false
\tinstance.get_node("ModeloCorrigido/TampaDireita").visible = false
\tinstance.set("yaw", -1.3)
\tinstance.set("pitch", 0.2)
\tinstance.call("update_camera")
\tawait capture("interface-esquerda-aberta")
\tinstance.set("yaw", 1.3)
\tinstance.call("update_camera")
\tawait capture("interface-direita-aberta")
\tinstance.get_node("ModeloCorrigido/TampaEsquerda").visible = true
\tinstance.get_node("ModeloCorrigido/TampaDireita").visible = true
'''
    tests = replace_once(tests, '\tvar report := {"passed": true', extra_views + '\tvar report := {"passed": true')
    tests = tests.replace('"model_unchanged": true', '"asset_hashes_verified": true')
    tests = tests.replace('"scope": "Private inspection navigation only; no gameplay"',
                           '"scope": "One extracted section, graphical input and presentation; no campaign"')
    wrapper = '''[gd_scene load_steps=4 format=3]
[ext_resource type="PackedScene" path="res://secao_miolo.glb" id="1"]
[ext_resource type="PackedScene" path="res://tampa_esquerda.glb" id="2"]
[ext_resource type="PackedScene" path="res://tampa_direita.glb" id="3"]
[node name="SecaoFechada" type="Node3D"]
[node name="Miolo" parent="." instance=ExtResource("1")]
[node name="TampaEsquerda" parent="." instance=ExtResource("2")]
[node name="TampaDireita" parent="." instance=ExtResource("3")]
position = Vector3(18, 0, 0)
'''
    project = '''config_version=5
[application]
config/name="Secao modular Khrushchyovka — inspecao"
run/main_scene="res://inspection.tscn"
config/use_custom_user_dir=true
config/custom_user_dir_name="hermes_khrushchyovka_section01_inspection"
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
    dest.mkdir()
    records = []
    for name, path in inputs.items():
        os.link(path, dest / name)
        assert sha(dest / name) == sha(path)
        records.append({'source': str(path), 'hardlink': str(dest / name), 'sha256': sha(path)})
    for name, contents in [('project.godot', project), ('secao_fechada.tscn', wrapper),
                           ('inspection_free.gd', camera), ('inspection.tscn', scene),
                           ('section_inspection_checks.gd', tests)]:
        with (dest / name).open('x', encoding='utf-8', newline='\n') as file:
            file.write(contents)
    receipt = {'viewer': str(dest), 'inputs': records, 'source_model': claim['source_model'],
               'source_sha256': claim['source_sha256'], 'gameplay_integration': False,
               'adapter_sha256': sha(__file__),
               'old_camera_sha256': sha(OLD / 'inspection_free.gd'),
               'old_scene_sha256': sha(OLD / 'entrada_inspecao_livre.tscn'),
               'old_checks_sha256': sha(OLD / 'free_inspection_checks.gd')}
    with (dest / 'viewer-inputs.json').open('x', encoding='utf-8') as file:
        json.dump(receipt, file, indent=2)
    print('SECTION_VIEWER_PREPARED', dest)


if __name__ == '__main__':
    main()
