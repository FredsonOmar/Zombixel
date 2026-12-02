extends SceneTree
var s: Node3D
var out := OS.get_environment("WOOD_DIAG_OUTPUT")
func _initialize() -> void:call_deferred("run")
func capture(name: String) -> void:
	for i in range(12):await process_frame
	RenderingServer.force_draw();await RenderingServer.frame_post_draw
	assert(root.get_texture().get_image().save_png(out.path_join(name+".png"))==OK)
func run() -> void:
	s=(load("res://inspection.tscn") as PackedScene).instantiate();root.add_child(s);await process_frame
	s.set_process(false);s.call("generate",10,0);s.set("target",Vector3(-8,4.4,4.25));s.set("orbit_distance",.70);s.set("yaw",.28);s.set("pitch",0.0);s.get_node("Camera3D").size=2.55;s.call("update_camera")
	await capture("original")
	for mesh in s.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if str(mesh.name).begins_with("balcony_door12_1_left") and mesh.get_active_material(0).resource_name=="door12_painted_wood":
			var m=mesh.get_active_material(0).duplicate();m.normal_enabled=false;mesh.material_override=m
	await capture("no-normal")
	for mesh in s.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if mesh.material_override!=null:
			mesh.material_override.albedo_texture=null;mesh.material_override.roughness_texture=null
	await capture("flat-control")
	for mesh in s.get_node("ModeloCorrigido").find_children("*","MeshInstance3D",true,false):
		if str(mesh.name).begins_with("balcony_door12_1_left"):
			mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	await capture("local-shadow-off")
	print("WOOD_ARTIFACT_DIAG_COMPLETE");quit(0)
