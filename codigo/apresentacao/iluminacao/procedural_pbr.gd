extends RefCounted
## Only the stream-owned procedural palette, created per stream by StreamedMaterials.
## No mutation of imported assets, geometry, textures, water or shader materials.
const FINISHES := {"metal":Vector2(0.82,0.46),"glass":Vector2(0.0,0.20)}
var _entries:Dictionary={}

func sync(stream:Node3D, enabled:bool) -> bool:
	var wanted:Dictionary={}
	if enabled and is_instance_valid(stream):
		var palette:Dictionary=stream.get("_materials")
		for label:String in FINISHES:
			var mat:=palette.get(label) as StandardMaterial3D
			if mat!=null:
				wanted[mat.get_instance_id()]={"material":mat,"finish":FINISHES[label]}
	var changed:=false
	for key in _entries.keys():
		if not wanted.has(key):
			_restore(key)
			changed=true
	for key in wanted:
		if _entries.has(key):
			continue
		var mat:StandardMaterial3D=wanted[key].material
		var finish:Vector2=wanted[key].finish
		_entries[key]={"material":mat,"original":Vector2(mat.metallic,mat.roughness),"finish":finish}
		mat.metallic=finish.x
		mat.roughness=finish.y
		changed=true
	return changed

func _restore(key:int) -> void:
	var entry:Dictionary=_entries[key]
	var mat:StandardMaterial3D=entry.material
	var finish:Vector2=entry.finish
	var original:Vector2=entry.original
	if is_equal_approx(mat.metallic,finish.x):
		mat.metallic=original.x
	if is_equal_approx(mat.roughness,finish.y):
		mat.roughness=original.y
	_entries.erase(key)

func release() -> void:
	for key in _entries.keys():
		_restore(key)
