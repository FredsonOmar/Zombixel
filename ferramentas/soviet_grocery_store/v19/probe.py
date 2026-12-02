"""Probe installed renderer RNA rather than assuming Blender-version API."""
from pathlib import Path
import bpy,json
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v19-glass-presentation';BASE.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.mesh.primitive_cube_add();obj=bpy.context.object;light=bpy.data.lights.new('Probe','AREA');scene=bpy.context.scene
out={'version':bpy.app.version_string,'cycles':{p.identifier:str(getattr(scene.cycles,p.identifier)) for p in scene.cycles.bl_rna.properties if any(x in p.identifier for x in ('bounc','caustic','sample','glossy'))},'object_cycles':{p.identifier:str(getattr(obj.cycles,p.identifier)) for p in obj.cycles.bl_rna.properties if any(x in p.identifier for x in ('caustic','shadow'))},'light_cycles':{p.identifier:str(getattr(light.cycles,p.identifier)) for p in light.cycles.bl_rna.properties},'view':{'look':scene.view_settings.look,'exposure':scene.view_settings.exposure,'gamma':scene.view_settings.gamma}}
p=BASE/'installed-renderer-probe.json'
if p.exists():raise FileExistsError(p)
p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
