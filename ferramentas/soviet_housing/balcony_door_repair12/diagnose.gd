extends SceneTree
## Frozen-source diagnostics: no source GLB or runtime file is modified.
var s: Node3D
var pane: MeshInstance3D
var out := OS.get_environment("DOOR_DIAG_OUTPUT")
var images: Array[String] = []
func _initialize() -> void:
	call_deferred("run")
func capture(label: String) -> void:
	for i in range(12):await process_frame
	RenderingServer.force_draw()
	await RenderingServer.frame_post_draw
	var path := out.path_join(label+".png")
	assert(root.get_texture().get_image().save_png(path)==OK)
	images.append(path)
func run() -> void:
	s=(load("res://inspection.tscn") as PackedScene).instantiate()
	root.add_child(s)
	await process_frame
	s.set_process(false)
	s.call("generate",10,0)
	pane=s.get_node("ModeloCorrigido").find_child("balcony_door12_1_left_leaf_upper_glass",true,false) as MeshInstance3D
	assert(pane!=null)
	var original := pane.get_active_material(0) as StandardMaterial3D
	print("IMPORTED_GLASS color=",original.albedo_color," transparency=",original.transparency," roughness=",original.roughness," shadow=",pane.cast_shadow)
	s.set("target",Vector3(-8,4.4,4.25));s.set("orbit_distance",0.70);s.set("yaw",0.28);s.set("pitch",0.0)
	(s.get_node("Camera3D") as Camera3D).size=2.55
	s.call("update_camera")
	await capture("outside-present")
	pane.visible=false
	await capture("outside-hidden")
	pane.visible=true
	s.set("target",Vector3(-8,4.55,4.25));s.set("orbit_distance",0.9);s.set("yaw",PI);s.set("pitch",0.23)
	s.call("update_camera")
	await capture("inside-present")
	pane.visible=false
	await capture("inside-hidden")
	pane.visible=true
	var clear := original.duplicate() as StandardMaterial3D
	clear.albedo_color=Color(0.98,0.99,1.0,0.025)
	clear.roughness=0.04
	pane.material_override=clear
	await capture("inside-clear-probe")
	pane.material_override=null
	var file:=FileAccess.open(out.path_join("diagnostic.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"images":images,"source_unchanged":true,"hypothesis":"Distinguish pane opacity from existing rear wall; clear-glass material probe is diagnostic only","imported_alpha":original.albedo_color.a,"imported_transparency":original.transparency,"interiors_added":false},"  "));file.close()
	print("DOOR_DIAGNOSTIC_COMPLETE")
	quit(0)
