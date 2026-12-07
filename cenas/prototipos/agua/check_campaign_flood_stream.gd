extends SceneTree
const WORLD := preload("res://codigo/mundo/world_layout.gd")
const GRID := preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
# The actual streamer, terrain, roads, buildings and collision. Omit unrelated
# landmark/vegetation rendering to keep this an isolated hydraulic test.
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void:
		pass
	func _landmarks(_chunk: Node3D, _key: Vector2i) -> void:
		pass
	func _vegetation(_chunk: Node3D, _rect: Rect2, _key: Vector2i) -> void:
		pass

var failures := 0
var checks := 0
func _initialize() -> void:
	call_deferred("run")

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures += 1
	print("PASS " if condition else "FAIL ", label)

func run() -> void:
	var args := OS.get_cmdline_user_args()
	var layout = WORLD.new()
	layout.generate(812)
	var at := Vector2(-1432,-948)
	var left := Vector2i(-12,-8)
	var right := Vector2i(-11,-8)
	var focus := Vector3(at.x+24.0, 0.0, at.y+12.0)
	var stream := TestStream.new()
	stream.layout = layout
	root.add_child(stream)
	stream.refresh(focus)
	var ground := stream.chunks[left].get_node("Terrain") as MeshInstance3D
	var original_mesh := ground.mesh
	var original_material := ground.material_override
	var collision := ground.get_child(0)
	check(stream.flood_grid == null and ground.material_overlay == null, "default streamer unchanged")
	check(not stream.enable_local_flood(at+Vector2(0.1,0),Vector2i(96,48)), "reject unaligned window")
	check(stream.enable_local_flood(at, Vector2i(96,48)), "enable land window")
	if stream.flood_grid == null:
		quit(1)
		return
	var grid = stream.flood_grid
	var adapter = stream.flood_renderer
	check(adapter.chunks.size()==2 and adapter.overlays.size()==2, "both streamed chunks attached")
	check(ground.mesh==original_mesh and ground.material_override==original_material and ground.get_child(0)==collision, "actual terrain, original material and collider retained")
	check(ground.material_overlay==adapter.wet_mat and adapter.position.is_equal_approx(Vector3(at.x,0,at.y)), "wetness on real world coordinates")
	var roads := 0
	var roads_wet := 0
	for key in adapter.chunks:
		check(adapter.chunks[key].get_child_count()==1 and adapter.chunks[key].has_node("FloodSurface"), "water mesh only "+str(key))
		for node in stream.chunks[key].get_children():
			if node.has_meta("flood_road_surface"):
				roads += 1
				if node.material_overlay == adapter.wet_mat:
					roads_wet += 1
	check(roads > 0 and roads == roads_wet, "existing road surfaces receive wetness")
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.36,0.41,0.45)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.72,0.81,0.92)
	env.ambient_light_energy=0.65
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color=Color(0.23,0.43,0.70)
	sky_mat.sky_horizon_color=Color(0.76,0.79,0.80)
	sky_mat.ground_horizon_color=Color(0.55,0.57,0.53)
	sky.sky_material=sky_mat
	env.sky=sky
	env.set("reflected_light_source", 2)
	var world := WorldEnvironment.new()
	world.environment=env
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-55,-120,0)
	sun.light_energy=1.0
	sun.shadow_enabled=true
	root.add_child(sun)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.position=focus+Vector3(20,22,25)
	camera.look_at(focus,Vector3.UP)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=21
	camera.far=150
	camera.current=true
	if not args.is_empty():
		await capture(args[0],"v31_terrain_dry.png")
	for i in grid.water.size():
		var p: Vector2=grid.center_at(i)-at
		if p.distance_to(Vector2(24,12))<4.0 and p.x<24.0:
			grid.inject(i,0.09)
	for i in 60:
		stream.advance_local_flood(0.1)
	check(grid.diagnostics().seam_transfer_m3>0.1 and absf(grid.diagnostics().error_m3)<0.000001, "conservative flow across actual seam")
	if not args.is_empty():
		await capture(args[0],"v31_terrain_flood.png")
		await optical_check(args[0],adapter,focus)
	var saved = grid.water.duplicate()
	var old_patch: Node = adapter.chunks[left]
	var old_ground: Node = ground
	stream.refresh(focus+Vector3(512,0,0))
	check(adapter.chunks.is_empty() and adapter.overlays.is_empty() and not is_instance_valid(old_patch) and not is_instance_valid(old_ground), "stream unload removes surfaces")
	check(grid.water==saved, "unload retains hydraulic state")
	for i in 60:
		stream.advance_local_flood(0.1)
	var later = grid.water.duplicate()
	stream.refresh(focus)
	var new_ground := stream.chunks[left].get_node("Terrain") as MeshInstance3D
	check(adapter.chunks.size()==2 and adapter.overlays.size()==2 and new_ground.material_overlay==adapter.wet_mat and grid.water==later, "reload attaches wetness without resetting state")
	check(grid.water!=saved and absf(grid.diagnostics().error_m3)<0.000001, "unloaded simulation continues conservatively")
	if not args.is_empty():
		await capture(args[0],"v31_terrain_reloaded.png")
	stream.refresh(focus,true)
	new_ground=stream.chunks[left].get_node("Terrain") as MeshInstance3D
	check(new_ground.material_overlay==adapter.wet_mat and adapter.overlays.size()==2, "forced chunk rebuild reattaches overlay")
	stream.disable_local_flood()
	check(new_ground.material_overlay==null and stream.flood_grid==null and not is_instance_valid(adapter), "disable restores original terrain")
	print("V31 STREAM RESULT checks=",checks," failures=",failures," diagnostics=",grid.diagnostics())
	stream.free()
	quit(0 if failures==0 else 1)

func capture(directory: String, filename: String) -> void:
	for i in 5:
		await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(directory.path_join(filename))==OK, "capture "+filename)

# GPU-only controlled geometry probe; never added to the campaign.
func optical_check(directory: String, adapter: Node3D, focus: Vector3) -> void:
	var probe := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size=Vector3(5.0,2.5,0.35)
	probe.mesh=box
	var material := StandardMaterial3D.new()
	material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color=Color(0.85,0.32,0.04)
	probe.material_override=material
	root.add_child(probe)
	probe.position=focus+Vector3(-3.5,1.25,-3.0)
	probe.rotation.y=0.6
	adapter.water_mat.set_shader_parameter("optical_debug",1)
	await capture(directory,"v31_reflection_hits.png")
	var count := count_debug_pixels(true)
	adapter.water_mat.set_shader_parameter("screen_reflections",false)
	for i in 5:
		await RenderingServer.frame_post_draw
	var disabled := count_debug_pixels(true)
	check(count>20 and disabled==0,"visible geometry reflection hits=%d disabled=%d"%[count,disabled])
	adapter.water_mat.set_shader_parameter("screen_reflections",true)
	adapter.water_mat.set_shader_parameter("optical_debug",2)
	await capture(directory,"v31_refraction_hits.png")
	var transmitted := count_debug_pixels(false)
	check(transmitted>20,"validated submerged refraction pixels=%d"%transmitted)
	adapter.water_mat.set_shader_parameter("optical_debug",0)
	await capture(directory,"v31_geometry_reflection.png")
	probe.free()

func count_debug_pixels(reflection: bool) -> int:
	var img := root.get_texture().get_image()
	var count := 0
	for y in range(img.get_height()):
		for x in range(img.get_width()):
			var c := img.get_pixel(x,y)
			if c.b>0.6 and (c.r>0.6 and c.g<0.15 if reflection else c.g>0.6 and c.r<0.15):
				count+=1
	return count
