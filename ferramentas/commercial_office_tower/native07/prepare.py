"""Create only the explicitly separate native inspection, retaining the source GLB."""
from pathlib import Path
import hashlib,json,os,shutil,datetime
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/commercial-office-tower/revision-07';PROJECT=OUT/'godot-inspection'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if OUT.exists():raise FileExistsError(OUT)
    claim=json.loads((HERE.parent/'ownership.json').read_text())
    assert claim['asset_id']=='commercial_office_tower' and claim['owner']=='commercial-tower-20261117-current'
    model=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_acabamento04.glb'
    assert sha(model)=='9bedbb5efc380fb67a1aa74ae611f4b4dc693136cdea5ee629e4e06e4b5cd2fa'
    PROJECT.mkdir(parents=True)
    os.link(model,PROJECT/'model.glb')
    for n in ['inspection.gd','facade_glass.gdshader']:shutil.copy2(HERE/n,PROJECT/n)
    (PROJECT/'project.godot').write_text('''config_version=5
[application]
config/name="Edificio comercial - inspecao isolada 07"
run/main_scene="res://inspection.tscn"
config/features=PackedStringArray("4.7", "Forward Plus")
config/use_custom_user_dir=true
config/custom_user_dir="commercial-office-inspection07"
[display]
window/size/viewport_width=1280
window/size/viewport_height=900
window/size/window_width_override=1280
window/size/window_height_override=900
[rendering]
renderer/rendering_method="forward_plus"
anti_aliasing/quality/msaa_3d=2
''',encoding='utf8')
    (PROJECT/'inspection.tscn').write_text('''[gd_scene load_steps=2 format=3]
[ext_resource type="Script" path="res://inspection.gd" id="1"]
[node name="CommercialInspection" type="Node3D"]
script = ExtResource("1")
''',encoding='utf8')
    (PROJECT/'facade_glass.tres').write_text('''[gd_resource type="ShaderMaterial" load_steps=2 format=3]
[ext_resource type="Shader" path="res://facade_glass.gdshader" id="1"]
[resource]
resource_name = "Vidro da fachada - nativo isolado07"
shader = ExtResource("1")
shader_parameter/index_of_refraction = 1.5
shader_parameter/reflection_strength = 1.5
shader_parameter/neutral_transmission = 0.45
shader_parameter/roughness_value = 0.035
shader_parameter/reflections_enabled = true
''',encoding='utf8')
    protected=[model,model.with_suffix('.asset.json'),ROOT/'project.godot',ROOT/'Abrir edificio comercial.vbs',HERE.parent/'current-v6.json',Path('C:/Projects/regression-automation/state/STOP')]
    (OUT/'contract.json').write_text(json.dumps({'owner':claim['owner'],'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'user_authorization':'sim to separate native Godot glass inspection, no campaign or original GLB changes','project':str(PROJECT),'GLB_hardlinked':os.path.samefile(model,PROJECT/'model.glb'),'model_sha256':sha(model),'protected':{str(p):sha(p) for p in protected},'human_appearance_approved':False,'campaign_integration':False},ensure_ascii=False,indent=2),encoding='utf8')
    print(PROJECT)
if __name__=='__main__':main()
