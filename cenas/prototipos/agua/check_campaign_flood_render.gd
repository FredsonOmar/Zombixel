extends SceneTree
const WORLD := preload("res://codigo/mundo/world_layout.gd")
const GRID := preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
const RENDER := preload("res://cenas/prototipos/agua/campaign_flood_renderer.gd")
const SKY := preload("res://cenas/prototipos/agua/canal_atmosphere.gdshader")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		quit(1)
		return
	var directory: String=args[0]
	var capture := "--capture" in args
	var layout = WORLD.new()
	layout.generate(812)
	var at := Vector2(-1432,-948)
	var grid = GRID.new(layout,at,Vector2i(96,48))
	var left := Vector2i(-12,-8)
	var right := Vector2i(-11,-8)
	var root3d := Node3D.new()
	root.add_child(root3d)
	var renderer = RENDER.new()
	root3d.add_child(renderer)
	renderer.setup(grid)
	renderer.set_resident([left,right])
	var env := Environment.new()
	var sky := Sky.new()
	var sm := ShaderMaterial.new()
	sm.shader=SKY
	sky.sky_material=sm
	env.sky=sky
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.18,0.21,0.20)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy=0.7
	env.set("reflected_light_source",2)
	var world := WorldEnvironment.new()
	world.environment=env
	root3d.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-50,-135,0)
	sun.light_energy=1.0
	sun.light_specular=0.25
	sun.shadow_enabled=true
	root3d.add_child(sun)
	sm.set_shader_parameter("sun_direction",sun.global_basis.z.normalized())
	var camera := Camera3D.new()
	root3d.add_child(camera)
	camera.position=Vector3(40,25,35)
	camera.look_at(Vector3(24,0,12),Vector3.UP)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=32.0
	camera.current=true
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA
	var valid: bool = renderer.chunks.size()==2
	if capture:
		valid=await _capture(directory,"v29_seco_hd.png") and valid
	# Distributed spill on both sides of actual parcel boundary, not a rainfall calibration.
	var injected := 0.0
	for i in range(grid.water.size()):
		var p: Vector2=grid.center_at(i)-at
		if p.distance_to(Vector2(24,12))<4.0 and p.x<24.0 and grid.inject(i,0.09):
			injected+=0.09
	for i in range(60):
		grid.advance(0.1)
	renderer.refresh_field()
	if capture:
		valid=await _capture(directory,"v29_alagado_hd.png") and valid
	var old_node: Node=renderer.chunks[right]
	renderer.set_resident([left])
	valid=valid and renderer.chunks.size()==1 and not is_instance_valid(old_node)
	for i in range(60):
		grid.advance(0.1)
	renderer.refresh_field()
	var path := directory.path_join("v29_flood_state.bin")
	valid=grid.write_state(path) and valid
	var state: Dictionary=grid.export_state()
	var fresh = GRID.new(layout,at,Vector2i(96,48))
	valid=fresh.read_state(path) and valid
	var mismatch: Dictionary=state.duplicate(true)
	mismatch.seed=813
	valid=not fresh.restore_state(mismatch) and valid
	var corrupt: Dictionary=state.duplicate(true)
	var invalid_water: PackedFloat64Array=corrupt.water
	invalid_water[0]=-1.0
	corrupt.water=invalid_water
	valid=not fresh.restore_state(corrupt) and valid
	var same: bool=fresh.water==grid.water and fresh.wetness==grid.wetness and fresh.diagnostics()==grid.diagnostics()
	valid=valid and same
	renderer.free()
	renderer=RENDER.new()
	root3d.add_child(renderer)
	renderer.setup(fresh)
	renderer.set_resident([left,right])
	valid=valid and renderer.chunks.size()==2
	if capture:
		valid=await _capture(directory,"v29_restaurado_hd.png") and valid
	for i in range(30):
		grid.advance(0.1)
		fresh.advance(0.1)
	var same_after: bool=fresh.water==grid.water and fresh.wetness==grid.wetness
	var d: Dictionary=fresh.diagnostics()
	valid=valid and same_after and d.solid_m3==0.0 and absf(d.error_m3)<0.000001 and d.seam_transfer_m3>0.0 and injected>0.0
	print("V29 RENDER STATE CHECK ","PASS" if valid else "FAIL"," restored_equal=",same," continued_equal=",same_after," resident_nodes=",renderer.chunks.size()," injected=",injected," ",d)
	root3d.free()
	quit(0 if valid else 1)

func _capture(directory: String,name: String) -> bool:
	for i in range(5):
		await RenderingServer.frame_post_draw
	return root.get_texture().get_image().save_png(directory.path_join(name))==OK
