extends SceneTree
## Read-only frozen13 shadow diagnosis. No production geometry/material changes.
var subject: Node3D
var out := OS.get_environment("THRESHOLD_OUTPUT")
var records: Array = []
func _initialize() -> void:
	call_deferred("run")
func capture(label: String) -> void:
	for i in range(20): await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	assert(image.save_png(out.path_join(label+".png")) == OK)
	var camera := subject.get_node("Camera3D") as Camera3D
	var light := subject.get_node("Daylight") as DirectionalLight3D
	records.append({"name":label,"camera_far":camera.far,"shadow_enabled":light.shadow_enabled,"max_distance":light.directional_shadow_max_distance,"bias":light.shadow_bias,"normal_bias":light.shadow_normal_bias,"width":image.get_width(),"height":image.get_height()})
func run() -> void:
	assert(not out.is_empty())
	subject=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(subject)
	await process_frame
	subject.set_process(false)
	subject.call("generate",10,0)
	subject.set("target",Vector3(-8,4.4,4.25))
	subject.set("orbit_distance",0.70)
	subject.set("yaw",0.28)
	subject.set("pitch",0.0)
	var camera := subject.get_node("Camera3D") as Camera3D
	camera.size=2.55
	subject.call("update_camera")
	var light := subject.get_node("Daylight") as DirectionalLight3D
	await capture("baseline13")
	light.shadow_enabled=false
	await capture("diagnostic-no-shadows")
	light.shadow_enabled=true
	camera.far=40.0
	await capture("diagnostic-camera-far40")
	camera.far=500.0
	light.directional_shadow_max_distance=30.0
	await capture("diagnostic-shadow-range30")
	var file := FileAccess.open(out.path_join("diagnosis.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"records":records,"diagnostic_only":true,"materials_geometry_unchanged":true},"  "))
	file.close()
	print("THRESHOLD14_DIAG_COMPLETE ",JSON.stringify(records))
	quit(0)
