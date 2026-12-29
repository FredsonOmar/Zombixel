extends Node3D
## Isolated visual comparison; no campaign state or gameplay changes.
const WATER := preload("res://assets/materials/canal_surface.tres")
const WATER_V19 := preload("res://cenas/prototipos/agua/canal_v19.gdshader")
const WETNESS := preload("res://cenas/prototipos/agua/bank_wetness.gd")
const BANK_V22 := preload("res://cenas/prototipos/agua/canal_bank_v22.gdshader")
const SHORE_V22 := preload("res://cenas/prototipos/agua/canal_shore_v22.gdshader")
var _wetness: RefCounted
var _wet_accum := 0.0
var _wet_demo := false
const BANK_V20 := preload("res://cenas/prototipos/agua/canal_bank_v20.gdshader")
const BED_V20 := preload("res://cenas/prototipos/agua/canal_bed_v20.gdshader")
const STONE_V20 := preload("res://cenas/prototipos/agua/canal_stone_v20.gdshader")
const SHORE_V20 := preload("res://cenas/prototipos/agua/canal_shore_v20.gdshader")
const ATMOSPHERE := preload("res://cenas/prototipos/agua/canal_atmosphere.gdshader")
const BED_SHADER := preload("res://cenas/prototipos/agua/canal_bed.gdshader")
const GRAVEL_ALBEDO := preload("res://assets/residential_quality/textures/gravel/gravel_diff_1k.jpg")
const GRAVEL_NORMAL := preload("res://assets/residential_quality/textures/gravel/gravel_nor_gl_1k.jpg")
var _v23_surfaces: Array[MeshInstance3D] = []
var _v23_origin := Vector3.ZERO
var _hydro_rocks: Array[Vector4] = []
var _impact_pos := Vector2.ZERO
var _impact_age := -1.0
const BANK_SHADER := preload("res://cenas/prototipos/agua/canal_bank.gdshader")
var _reflection: SubViewport
var _mirror_camera: Camera3D
var _geometry_reflection: SubViewport
var _geometry_camera: Camera3D
const FLOW_SIM := preload("res://cenas/prototipos/agua/local_water_sim.gd")
const FLOW_V17 := preload("res://cenas/prototipos/agua/local_water_sim_v17.gd")
const FLOW_LEGACY := preload("res://cenas/prototipos/agua/local_water_sim_v10.gd")
var _sim: RefCounted
var _old_water: ShaderMaterial
var _old_sim: RefCounted
const SPLASHES := preload("res://cenas/prototipos/agua/water_splashes.gd")
var _splashes: Node3D
var _left_splashes: Node3D
var _left_origin := Vector3.ZERO
var _logs: Array[MeshInstance3D] = []
var _moving := true
var _motion_time := 0.0
var _motion_accum := 0.0
var _last_contact := Vector2.ZERO
var _reflection_frame := 0
var _reflection_interval := 1
var _reflection_scale := 0.75
var _last_reflection_transform := Transform3D.IDENTITY
var _last_reflection_projection := Vector4.ZERO
var _last_reflection_size := Vector2i.ZERO
var _last_reflection_offset := Vector2.ZERO
var _legacy_solver := false
var _diagnostic := false
const WATER_LEVEL := -0.3475
var _water_level := WATER_LEVEL
var _all_water_surfaces: Array[MeshInstance3D] = []
var _clip_sources: Array[MeshInstance3D] = []
var _clip_proxies: Array[MeshInstance3D] = []
var _stage_demo := false
var _stage_receded := false
const BUDGET := preload("res://cenas/prototipos/agua/channel_budget.gd")
const OVERFLOW := preload("res://cenas/prototipos/agua/overflow_domain.gd")
var _budget: RefCounted
var _budget_demo := false
var _budget_rain := 0.0
var _hydraulic_offset := 0.0
var _stage_materials: Array[ShaderMaterial] = []
const CONTACT_DT := 1.0/30.0

func _ready() -> void:
	_legacy_solver = "--legacy-runtime" in OS.get_cmdline_user_args()
	var solver: GDScript = FLOW_LEGACY if _legacy_solver else FLOW_V17
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	var concrete := ShaderMaterial.new()
	concrete.shader = BANK_SHADER
	var ground := _material(Color("73774d"))
	WATER.set_shader_parameter("physical_spectrum",true)
	WATER.set_shader_parameter("integrated_underwater_light",true)
	WATER.set_shader_parameter("transported_foam",not _legacy_solver)
	WATER.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	WATER.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var old_water := ShaderMaterial.new()
	old_water.shader = WATER_V19
	# Preserve V19 water optics and shared base material overrides.
	for key: String in ["absorption","scatter_color","flow_speed","wave_strength","refraction_strength","foam_strength","turbidity","suspended_sediment","contact_foam_strength","caustic_strength","roughness","reflection_softness","reflection_distortion","geometric_amplitude","sediment_strength","micro_strength"]:
		old_water.set_shader_parameter(key,WATER.get_shader_parameter(key))
	_old_water = old_water
	old_water.set_shader_parameter("physical_spectrum",true)
	old_water.set_shader_parameter("integrated_underwater_light",true)
	old_water.set_shader_parameter("transported_foam",not _legacy_solver)
	old_water.set_shader_parameter("spectral_reference_depth",0.6725)
	old_water.set_shader_parameter("sun_direction", $Sun.global_basis.z.normalized())
	old_water.set_shader_parameter("sun_strength", $Sun.light_energy * 0.9)
	var right := Vector3(1.0, 0.0, -1.0).normalized()
	_left_origin = -right * 8.5
	_v23_origin = right * 8.5
	_wetness = WETNESS.new(Vector2(_v23_origin.x,_v23_origin.z))
	var detailed_bank := ShaderMaterial.new()
	detailed_bank.shader = BANK_V20
	detailed_bank.set_shader_parameter("concrete_albedo",load("res://assets/residential_quality/textures/dirty_concrete/dirty_concrete_diff_1k.jpg"))
	detailed_bank.set_shader_parameter("concrete_normal",load("res://assets/residential_quality/textures/dirty_concrete/dirty_concrete_nor_gl_1k.jpg"))
	detailed_bank.set_shader_parameter("concrete_roughness",load("res://assets/residential_quality/textures/dirty_concrete/dirty_concrete_rough_1k.jpg"))
	_build_channel(_left_origin, old_water, detailed_bank, ground)
	_build_channel(_v23_origin, WATER, detailed_bank, ground)
	var center := Vector2(_v23_origin.x, _v23_origin.z)
	var coupled_rocks: Array[Vector4] = []
	if not "--no-rock-coupling" in OS.get_cmdline_user_args():
		coupled_rocks = _hydro_rocks
	_sim = solver.new(Rect2(center-Vector2(4,8), Vector2(8,16)), center+Vector2(-0.55,-1.6), 0.42,true) if _legacy_solver else FLOW_SIM.new(Rect2(center-Vector2(4,8), Vector2(8,16)), center+Vector2(-0.55,-1.6), 0.42,true,true,coupled_rocks)
	WATER.set_shader_parameter("spectral_reference_depth",float(_sim.depth_diagnostics().center_depth))
	WATER.set_shader_parameter("flow_field", _sim.texture)
	WATER.set_shader_parameter("flow_simulation_enabled", true)
	var left_center := Vector2(_left_origin.x, _left_origin.z)
	var left_rocks: Array[Vector4] = []
	for rock: Vector4 in coupled_rocks:
		left_rocks.append(rock+Vector4(left_center.x-center.x,left_center.y-center.y,0,0))
	_old_sim = solver.new(Rect2(left_center-Vector2(4,8), Vector2(8,16)), left_center+Vector2(-0.55,-1.6), 0.42,true) if _legacy_solver else FLOW_SIM.new(Rect2(left_center-Vector2(4,8), Vector2(8,16)), left_center+Vector2(-0.55,-1.6), 0.42,true,true,left_rocks)
	old_water.set_shader_parameter("flow_field", _old_sim.texture)
	old_water.set_shader_parameter("flow_simulation_enabled", true)
	_splashes = SPLASHES.new()
	add_child(_splashes)
	_left_splashes = SPLASHES.new()
	add_child(_left_splashes)
	_splashes.configure_banks(center)
	_left_splashes.configure_banks(left_center)
	_splashes.bank_contact.connect(_on_bank_contact)
	$Camera.look_at(Vector3.ZERO, Vector3.UP)
	var args := OS.get_cmdline_user_args()
	args.erase("--no-rock-coupling")
	_wet_demo = "--wet-demo" in args
	args.erase("--wet-demo")
	args.erase("--wetness-debug")
	_budget_demo = "--hydrology-demo" in args
	args.erase("--hydrology-demo")
	_stage_demo = "--recede-demo" in args
	args.erase("--recede-demo")
	var requested_stage := 0.28 if _stage_demo else 0.0
	var stage_idx := args.find("--level-offset")
	if stage_idx>=0 and stage_idx+1<args.size():
		requested_stage=clampf(float(args[stage_idx+1]),-0.08,0.28)
		args.remove_at(stage_idx+1)
		args.remove_at(stage_idx)
	if "--balanced" in args:
		_reflection_interval = 2
		_reflection_scale = 0.55
		WATER.set_shader_parameter("refraction_steps",5)
		args.erase("--balanced")
	var capture_delay := 1.0
	if "--developed" in args:
		capture_delay = 4.0
		args.erase("--developed")
	if "--quick" in args:
		capture_delay = 0.22
		args.erase("--quick")
	if "--landscape" in args:
		ground.albedo_texture = load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg")
		ground.uv1_scale = Vector3(3.0,3.0,3.0)
		ground.albedo_color = Color(0.74,0.78,0.63)
		if not _build_landscape(_left_origin) or not _build_landscape(_v23_origin):
			push_error("Landscape asset missing")
			get_tree().quit(1)
			return
		args.erase("--landscape")
	if "--rain" in args:
		_budget_rain=60.0
		_wetness.set_rain(0.85)
		_set_weather(true)
		WATER.set_shader_parameter("rain_intensity",0.85)
		_old_water.set_shader_parameter("rain_intensity",0.85)
		args.erase("--rain")
	if "--overcast" in args:
		_set_weather(true)
		args.erase("--overcast")
	elif "--sunset" in args:
		_set_weather(false)
		args.erase("--sunset")
	if not "--plain-sky" in args:
		_install_atmosphere()
	args.erase("--plain-sky")
	_diagnostic = "--ablation" in args or "--mirror-check" in args or "--temporal-check" in args
	_moving = not "--static" in args and not _diagnostic
	args.erase("--static")
	if _moving:
		_build_logs()
	if "--bridge" in args:
		var bridge_scene := load("res://assets/3d/mapas/environment_3d/pedestrian_footbridge/passarela_metalica.glb") as PackedScene
		if bridge_scene == null:
			push_error("Could not load campaign footbridge")
			get_tree().quit(1)
			return
		for origin: Vector3 in [-right * 8.5, _v23_origin]:
			var bridge := bridge_scene.instantiate() as Node3D
			add_child(bridge)
			bridge.position = origin + Vector3(0.0, 0.0, 2.8)
			for instance: Node in bridge.find_children("*", "MeshInstance3D", true, false):
				(instance as MeshInstance3D).layers = 3
		args.erase("--bridge")
	if "--lowangle" in args:
		$Camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		$Camera.position = _v23_origin + Vector3(2.2, 1.6, 8.9)
		$Camera.look_at(_v23_origin + Vector3(0, -0.18, -2.2), Vector3.UP)
		$Camera.fov = 52.0
		$Legend.hide()
		args.erase("--lowangle")
	if "--closeup" in args:
		$Camera.position = _v23_origin + Vector3(10, 16, 10)
		$Camera.look_at(_v23_origin, Vector3.UP)
		$Camera.size = 12.5
		$Legend.hide()
		args.erase("--closeup")
	if "--check-wetness" in args:
		var model = WETNESS.new(center)
		var before: Vector2 = model.sample(1,40,0.30)
		model.deposit(Vector3(center.x+3.76,WATER_LEVEL+0.30,center.y),0.95)
		var wet: Vector2 = model.sample(1,40,0.30)
		for i in range(100):
			model.advance(0.1,PackedFloat32Array(),PackedFloat32Array(),false)
		var dry: Vector2 = model.sample(1,40,0.30)
		model.set_level(WATER_LEVEL+0.32)
		model.advance(0.1,PackedFloat32Array(),PackedFloat32Array(),false)
		var risen: Vector2 = model.sample(1,40,0.30)
		model.set_level(WATER_LEVEL)
		model.advance(0.1,PackedFloat32Array(),PackedFloat32Array(),false)
		var receded: Vector2 = model.sample(1,40,0.30)
		var rain_before: Vector2 = model.sample(0,20,0.50)
		model.set_rain(1.0)
		for i in range(30):
			model.advance(0.1,PackedFloat32Array(),PackedFloat32Array(),false)
		var rain_after: Vector2 = model.sample(0,20,0.50)
		_splashes.burst(center+Vector2(3.54,0.0),1.2,Vector2(1,0),96)
		for i in range(60):
			_splashes.step(CONTACT_DT)
		var drops: Dictionary = _splashes.diagnostics()
		var valid: bool = wet.x>before.x+0.5 and wet.y>0.5 and dry.x<wet.x*0.6 and dry.y<0.02 and risen.x>0.75 and receded.x>0.70 and rain_after.x>rain_before.x+0.25 and drops.bank_hits>0 and _wetness.diagnostics().hits>0
		print("WETNESS CHECK ","PASS" if valid else "FAIL"," before=",before," wet=",wet," dry=",dry," risen=",risen," receded=",receded," rain=",rain_after," drops=",drops," deposits=",_wetness.diagnostics().hits)
		get_tree().quit(0 if valid else 1)
		return
	if "--check-rocks" in args:
		var initial: Dictionary = _sim.rock_diagnostics()
		for i in range(180):
			_sim.advance(CONTACT_DT,false)
			_old_sim.advance(CONTACT_DT,false)
		var final: Dictionary = _sim.rock_diagnostics()
		var base: Dictionary = _old_sim.diagnostics()
		var dyn: Dictionary = _sim.diagnostics()
		var left_regions: Array[Vector4] = []
		for rock: Vector4 in _hydro_rocks:
			left_regions.append(rock+Vector4(left_center.x-center.x,left_center.y-center.y,0,0))
		var control_solver = FLOW_SIM.new(Rect2(left_center-Vector2(4,8),Vector2(8,16)),left_center+Vector2(-0.55,-1.6),0.42,true,true)
		for i in range(180):
			control_solver.advance(CONTACT_DT,false)
		var control: Dictionary = control_solver.rock_diagnostics(left_regions)
		base = control_solver.diagnostics()
		var tracer = FLOW_SIM.new(Rect2(center-Vector2(4,8),Vector2(8,16)),center+Vector2(-0.55,-1.6),0.42,true,true,_hydro_rocks)
		tracer.seed_foam_tracer(center+Vector2(3.0,-5.5))
		var first: Dictionary = tracer.foam_diagnostics()
		for i in range(180):
			tracer.advance(CONTACT_DT,false)
		var last: Dictionary = tracer.foam_diagnostics()
		var drift: float = absf(last.mass-first.mass)/first.mass
		var valid: bool = initial.rocks >= 12 and initial.rock_solid_cells > 0 and final.invalid_faces == 0 and final.near_peak_m > 0.0001 and final.near_foam > 0.0 and dyn.solid_peak == 0.0 and dyn.peak < 0.12
		valid = valid and drift < 0.001 and last.solid_mass == 0.0 and final.near_foam > control.near_foam and last.center.y > first.center.y
		print("ROCK CHECK ","PASS" if valid else "FAIL"," initial=",initial," final=",final," baseline=",base," coupled=",dyn," baseline_near=",control," tracer_drift=",drift," tracer_solid_mass=",last.solid_mass," tracer_downstream=",last.center.y-first.center.y)
		get_tree().quit(0 if valid else 1)
		return
	if "--current-map" in args:
		var index := args.find("--current-map")
		if index+1 >= args.size():
			get_tree().quit(1)
			return
		var err: int = _sim.export_current(args[index+1])
		get_tree().quit(err)
		return
	if "--check-foam" in args:
		var tracer = FLOW_SIM.new(Rect2(center-Vector2(4,8),Vector2(8,16)),center+Vector2(-0.55,-1.6),0.42,true,true)
		tracer.seed_foam_tracer(center+Vector2(0.8,-4.0))
		var first: Dictionary = tracer.foam_diagnostics()
		for i in range(180):
			tracer.advance(CONTACT_DT,false)
		var last: Dictionary = tracer.foam_diagnostics()
		var drift: float = absf(last.mass-first.mass)/first.mass
		var advance: float = last.center.y-first.center.y
		var ok: bool = drift < 0.001 and advance > 0.7 and last.solid_mass == 0.0 and last.variance > first.variance and last.peak < first.peak
		tracer.enable_tracer_decay()
		for i in range(90):
			tracer.advance(CONTACT_DT,false)
		var faded: Dictionary = tracer.foam_diagnostics()
		var ratio: float = faded.mass/last.mass
		ok = ok and ratio > 0.04 and ratio < 0.30 and faded.solid_mass == 0.0
		print("FOAM CHECK ","PASS" if ok else "FAIL"," initial=",first," final=",last," drift=",drift," downstream_m=",advance," remaining_after_decay=",ratio)
		get_tree().quit(0 if ok else 1)
		return
	if "--check-depth" in args:
		var d: Dictionary = _sim.depth_diagnostics()
		print("DEPTH: ",d)
		var valid: bool = d.center_depth > d.shore_depth and d.center_speed > d.shore_speed and d.cfl < 0.707
		print("DEPTH CHECK ","PASS" if valid else "FAIL")
		get_tree().quit(0 if valid else 1)
		return
	if "--check-flow" in args:
		_sim.impact(center+Vector2(1.2,1.4))
		for i in range(30):
			_sim.advance(1.0/30.0)
		var first: Dictionary = _sim.diagnostics()
		for i in range(150):
			_sim.advance(1.0/30.0)
		var last: Dictionary = _sim.diagnostics()
		print("FLOW after 1s: ",first," after 6s: ",last)
		var ok: bool = first.peak > 0.001 and first.peak < 0.12 and first.foam > 0.0 and last.solid_peak == 0.0 and last.energy < first.energy
		print("FLOW CHECK ","PASS" if ok else "FAIL")
		get_tree().quit(0 if ok else 1)
		return
	if "--check-motion" in args:
		_splashes.burst(center,1.0,Vector2.ZERO,32)
		for i in range(30):
			_step_interaction(CONTACT_DT)
			_sim.advance(CONTACT_DT)
		var motion: Dictionary = _sim.diagnostics()
		var drops: Dictionary = _splashes.diagnostics()
		print("MOTION: ",motion," DROPS: ",drops)
		var pass_motion: bool = motion.peak > 0.001 and motion.peak < 0.12 and motion.foam > 0.0 and motion.solid_peak == 0.0 and drops.spawned >= 32 and drops.landed > 0
		print("MOTION CHECK ","PASS" if pass_motion else "FAIL")
		get_tree().quit(0 if pass_motion else 1)
		return
	if _diagnostic:
		_reflection_scale = 1.0
		$WorldEnvironment.environment.ssr_enabled = false
		WATER.set_shader_parameter("diagnostic_time",2.0)
		WATER.set_shader_parameter("flow_simulation_enabled",false)
		for surface in _v23_surfaces:
			surface.set_instance_shader_parameter("obstacle",Vector4.ZERO)
		_old_water.set_shader_parameter("diagnostic_time",2.0)
		_old_water.set_shader_parameter("flow_simulation_enabled",false)
	$Camera.cull_mask = 1 # Reflection-only clipped proxies must not be drawn twice in the main camera.
	_clip_preview_boxes()
	for node in get_children():
		if node is MeshInstance3D and node.material_override is ShaderMaterial:
			var mat := node.material_override as ShaderMaterial
			if mat.shader in [BANK_V20,BANK_V22,STONE_V20,BED_V20] and not _stage_materials.has(mat):
				_stage_materials.append(mat)
	if not is_zero_approx(requested_stage) and not _legacy_solver:
		_apply_stage(requested_stage)
	_setup_reflection()
	if (_budget_demo or "--check-budget" in args or "--budget-csv" in args or "--budget-sequence" in args or "--check-overflow" in args) and not _legacy_solver:
		_budget=_build_budget(center,coupled_rocks,requested_stage)
	# Orthographic sky projection stretches cloud directions; keep the mirrored sky intact.
	if $Camera.projection == Camera3D.PROJECTION_ORTHOGONAL:
		var camera_environment := $WorldEnvironment.environment.duplicate() as Environment
		camera_environment.background_mode = Environment.BG_COLOR
		camera_environment.background_color = Color(0.20,0.24,0.25)
		$Camera.environment = camera_environment
	if "--check-overflow" in args:
		if _budget==null:
			get_tree().quit(1)
			return
		var domain = OVERFLOW.new()
		var previous_spill := 0.0
		var max_error := 0.0
		var peak_wet := 0
		var initial: Dictionary = _budget.diagnostics()
		var prefix := ""
		var map_index := args.find("--overflow-map")
		if map_index>=0 and map_index+1<args.size():
			prefix=args[map_index+1]
		var at_peak: Dictionary = {}
		for i in range(720):
			_budget.advance(0.5,0.85 if i<300 else 0.0,60.0 if i<300 else 0.0)
			var canal: Dictionary = _budget.diagnostics()
			var spill: float = canal.overflow_m3-previous_spill
			previous_spill=canal.overflow_m3
			domain.advance(0.5,spill)
			var d: Dictionary = domain.diagnostics()
			var combined: float = canal.volume_m3+d.stored_m3+d.infiltrated_m3+d.discharged_m3+canal.outlet_m3-initial.volume_m3-canal.inlet_m3-canal.rain_m3
			max_error=maxf(max_error,absf(combined))
			peak_wet=maxi(peak_wet,d.wet_cells)
			if i==299:
				at_peak=d
				if not prefix.is_empty():
					if domain.diagnostic_image().save_png(prefix+"_cheia.png")!=OK:
						get_tree().quit(1)
						return
		var final: Dictionary = domain.diagnostics()
		if not prefix.is_empty():
			if domain.diagnostic_image().save_png(prefix+"_recuo.png")!=OK:
				get_tree().quit(1)
				return
		var valid: bool = previous_spill>1.0 and max_error<0.000001 and absf(final.balance_error_m3)<0.000001 and final.min_depth_m>=-0.000000001 and peak_wet>30 and final.furthest_m>5.0 and final.infiltrated_m3>0.0 and final.discharged_m3>0.0
		print("OVERFLOW CHECK ","PASS" if valid else "FAIL"," spill_m3=",previous_spill," max_combined_error_m3=",max_error," peak_wet=",peak_wet," at_peak=",at_peak," final=",final)
		get_tree().quit(0 if valid else 1)
		return
	if "--budget-sequence" in args:
		var idx := args.find("--budget-sequence")
		if idx+1>=args.size() or _budget==null:
			get_tree().quit(1)
			return
		_diagnostic=true
		_budget_demo=true
		$Legend.hide()
		var directory := args[idx+1]
		var max_lag := 0.0
		var max_delta := 0.0
		var max_storage_error := 0.0
		var prior := _water_level
		var previous_hydraulic := _hydraulic_offset
		var rebuilds := 0
		var stamps := {0:"normal",60:"subida",150:"cheia",360:"recuo"}
		for i in range(361):
			if i>0:
				_step_interaction(CONTACT_DT)
				_sim.advance(CONTACT_DT,false)
				_old_sim.advance(CONTACT_DT,false)
				max_lag=maxf(max_lag,absf(_water_level-WATER_LEVEL-_hydraulic_offset))
				max_delta=maxf(max_delta,absf(_water_level-prior))
				prior=_water_level
				if not is_equal_approx(previous_hydraulic,_hydraulic_offset):
					rebuilds+=1
					previous_hydraulic=_hydraulic_offset
					max_storage_error=maxf(max_storage_error,absf(_sim.stage_diagnostics().estimated_volume_m3-_budget.diagnostics().volume_m3))
			if stamps.has(i):
				_sim.flush_texture()
				_old_sim.flush_texture()
				_wetness.flush_texture()
				_sync_reflection()
				for frame in range(4):
					await RenderingServer.frame_post_draw
				var path := directory.path_join("v24_"+str(stamps[i])+"_hd.png")
				var err := get_viewport().get_texture().get_image().save_png(path)
				if err!=OK:
					get_tree().quit(err)
					return
				print("BUDGET CAPTURE ",stamps[i]," ",_budget.diagnostics())
		var final: Dictionary = _budget.diagnostics()
		var valid: bool = max_lag<=0.02001 and max_delta<0.012 and final.stage_m<0.15 and absf(final.balance_error_m3)<0.000001 and _sim.diagnostics().solid_peak==0.0
		print("BUDGET RENDER CHECK ","PASS" if valid else "FAIL"," max_lag_m=",max_lag," max_step_m=",max_delta," rebuilds=",rebuilds," max_storage_error_m3=",max_storage_error," final=",final)
		get_tree().quit(0 if valid else 1)
		return
	if "--check-budget" in args:
		if _budget==null:
			get_tree().quit(1)
			return
		var initial: Dictionary = _budget.diagnostics()
		var peak := 0.0
		var max_step := 0.0
		var previous: float = _budget.stage()
		var max_balance := 0.0
		var samples := 0
		# Simulated rainfall/flow sequence, real units; no rendering in this loop.
		for i in range(1800):
			var inflow := 0.85 if i<600 else 0.0
			_budget.advance(0.5,inflow,60.0 if i<600 else 0.0,1.0)
			var h: float = _budget.stage()
			max_step=maxf(max_step,absf(h-previous))
			previous=h
			peak=maxf(peak,h)
			max_balance=maxf(max_balance,absf(_budget.diagnostics().balance_error_m3))
			samples+=1
		var result: Dictionary = _budget.diagnostics()
		# Independently verify rain-only depth gain with the outlet closed.
		var rain_test = BUDGET.new(_budget.stages,_budget.volumes,0.0)
		rain_test.advance(600.0,0.0,60.0,0.0)
		var rain: Dictionary = rain_test.diagnostics()
		var ok: bool = peak>0.27 and result.stage_m<0.03 and result.overflow_m3>0.0 and max_balance<0.000001 and max_step<0.01 and absf(rain.rain_m3-1.17)<0.000001
		print("BUDGET CHECK ","PASS" if ok else "FAIL"," initial=",initial," final=",result," peak=",peak," max_step=",max_step," max_balance=",max_balance," samples=",samples," rain_test=",rain)
		get_tree().quit(0 if ok else 1)
		return
	if "--budget-csv" in args:
		var idx := args.find("--budget-csv")
		if idx+1>=args.size() or _budget==null:
			get_tree().quit(1)
			return
		var file := FileAccess.open(args[idx+1],FileAccess.WRITE)
		if file==null:
			get_tree().quit(1)
			return
		file.store_line("time_s,stage_m,volume_m3,inlet_m3,rain_m3,outlet_m3,overflow_m3,balance_error_m3")
		for i in range(1801):
			var d: Dictionary=_budget.diagnostics()
			file.store_line("%.3f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.12f" % [d.time_s,d.stage_m,d.volume_m3,d.inlet_m3,d.rain_m3,d.outlet_m3,d.overflow_m3,d.balance_error_m3])
			if i<1800:
				_budget.advance(0.5,0.85 if i<600 else 0.0,60.0 if i<600 else 0.0)
		file.close()
		get_tree().quit(0)
		return
	if "--check-stage" in args:
		var base: Dictionary = _sim.stage_diagnostics()
		var rise: Dictionary = _apply_stage(0.28)
		var high: Dictionary = _sim.stage_diagnostics()
		var mirror_high := _check_mirror_projection()
		for i in range(60):
			_sim.advance(CONTACT_DT,false)
			_wetness.advance(CONTACT_DT,_sim.bank_wave(0),_sim.bank_wave(1),false)
		var wet: Vector2 = _wetness.sample(1,40,0.23)
		var fall: Dictionary = _apply_stage(-0.08)
		var low: Dictionary = _sim.stage_diagnostics()
		var mirror_low := _check_mirror_projection()
		for i in range(30):
			_sim.advance(CONTACT_DT,false)
			_wetness.advance(CONTACT_DT,_sim.bank_wave(0),_sim.bank_wave(1),false)
		var retained: Vector2 = _wetness.sample(1,40,0.23)
		var dyn: Dictionary = _sim.diagnostics()
		var ok: bool = high.estimated_volume_m3>base.estimated_volume_m3 and low.estimated_volume_m3<base.estimated_volume_m3 and rise.newly_wet>0 and fall.newly_dry>0 and low.solid_foam==0.0 and high.depth.cfl<0.707 and mirror_high and mirror_low and wet.x>0.8 and retained.x>0.7 and dyn.solid_peak==0.0
		print("STAGE CHECK ","PASS" if ok else "FAIL"," base=",base," high=",high," low=",low," rise=",rise," fall=",fall," wet=",wet," retained=",retained," dynamics=",dyn)
		get_tree().quit(0 if ok else 1)
		return
	if "--mirror-check" in args:
		var ok := _check_mirror_projection()
		get_tree().quit(0 if ok else 1)
		return
	if "--ablation" in args:
		var index := args.find("--ablation")
		if index+1 >= args.size():
			get_tree().quit(1)
			return
		var directory := args[index+1]
		$Legend.hide()
		var labels := ["01_mirror","02_fresnel","03_refraction","04_macro","05_normals","06_full","07_normal_rgb","08_confidence","09_caustics_original","10_glint","11_foam"]
		for stage in range(1,12):
			WATER.set_shader_parameter("diagnostic_stage",stage)
			for frame in range(12):
				await RenderingServer.frame_post_draw
			var filename := directory.path_join(labels[stage-1]+".png")
			var err := get_viewport().get_texture().get_image().save_png(filename)
			print("ABLATION ",stage," ",filename," result=",err)
			if err != OK:
				push_error("Diagnostic capture failed: "+filename)
				get_tree().quit(err)
				return
		get_tree().quit(0)
		return
	if "--temporal-check" in args:
		var idx := args.find("--temporal-check")
		if idx+1 >= args.size():
			get_tree().quit(1)
			return
		await _temporal_check(args[idx+1], "--baseline" in args, "--moving-camera" in args)
		return
	if "--benchmark" in args:
		if "--v22-only" in args:
			for surface in _v23_surfaces:
				surface.material_override = _old_water
			# Keep the right domain's actual data independent from the left domain.
			var baseline := _old_water.duplicate() as ShaderMaterial
			baseline.set_shader_parameter("flow_field",_sim.texture)
			for surface in _v23_surfaces:
				surface.material_override = baseline
		for i in range(30):
			await RenderingServer.frame_post_draw
		var times: Array[float] = []
		var previous := Time.get_ticks_usec()
		for i in range(120):
			await RenderingServer.frame_post_draw
			var now := Time.get_ticks_usec()
			times.append(float(now-previous)/1000.0)
			previous = now
		times.sort()
		var sum := 0.0
		for ms in times:
			sum += ms
		print("BENCH wall frame ms mean=",sum/120.0," median=",times[60]," p95=",times[113]," frames=120")
		get_tree().quit(0)
		return
	if "--wetness-map" in args:
		var idx := args.find("--wetness-map")
		if idx+1 >= args.size():
			get_tree().quit(1)
			return
		var path := args[idx+1]
		await get_tree().create_timer(4.0).timeout
		get_tree().quit(_wetness.export_map(path))
		return
	if "--transmission-field" in args:
		WATER.set_shader_parameter("diagnostic_stage",13)
		args.erase("--transmission-field")
	if "--sun-field" in args:
		WATER.set_shader_parameter("diagnostic_stage",14)
		args.erase("--sun-field")
	if "--foam-field" in args:
		WATER.set_shader_parameter("diagnostic_stage",12)
		args.erase("--foam-field")
	if "--impact" in args:
		_trigger_impact(Vector2(_v23_origin.x, _v23_origin.z))
		args.erase("--impact")
	if args.size() >= 2 and args[0] == "--capture":
		for path: String in args.slice(1):
			await get_tree().create_timer(capture_delay).timeout
			await RenderingServer.frame_post_draw
			var result := get_viewport().get_texture().get_image().save_png(path)
			if path.ends_with("geometry_check.png") and is_instance_valid(_geometry_reflection):
				_geometry_reflection.get_texture().get_image().save_png(path.get_basename()+"_buffer.png")
			if path.ends_with("lowangle_hd.png"):
				var mirror_result := _reflection.get_texture().get_image().save_png(path.get_basename() + "_mirror.png")
				if mirror_result != OK:
					push_error("Mirror capture failed: %s" % mirror_result)
					get_tree().quit(mirror_result)
					return
			if result != OK:
				push_error("Water preview capture failed: %s" % result)
				get_tree().quit(result)
				return
		get_tree().quit(0)

func _setup_reflection() -> void:
	_reflection = SubViewport.new()
	_reflection.size = Vector2i(get_viewport().get_visible_rect().size * _reflection_scale)
	_reflection.world_3d = get_world_3d()
	_reflection.render_target_update_mode = SubViewport.UPDATE_ALWAYS if _reflection_interval == 1 else SubViewport.UPDATE_ONCE
	_reflection.use_hdr_2d = true
	_reflection.msaa_3d = Viewport.MSAA_2X
	add_child(_reflection)
	_mirror_camera = Camera3D.new()
	_mirror_camera.cull_mask = 2
	_reflection.add_child(_mirror_camera)
	_mirror_camera.current = true
	if _diagnostic:
		var mirror_env := $WorldEnvironment.environment.duplicate() as Environment
		mirror_env.background_mode = Environment.BG_COLOR
		mirror_env.background_color = Color(0.48,0.61,0.74)
		_mirror_camera.environment = mirror_env
	_sync_reflection()
	WATER.set_shader_parameter("planar_reflection", _reflection.get_texture())
	WATER.set_shader_parameter("planar_enabled", true)
	WATER.set_shader_parameter("projected_planar", true)
	_old_water.set_shader_parameter("projected_planar", true)
	_old_water.set_shader_parameter("planar_reflection", _reflection.get_texture())
	_old_water.set_shader_parameter("planar_enabled", true)
	# Perspective already has a coherent planar sky. Isolate geometry only for orthographic views.
	if $Camera.projection != Camera3D.PROJECTION_ORTHOGONAL:
		WATER.set_shader_parameter("directional_sky",false)
		return
	_geometry_reflection = SubViewport.new()
	_geometry_reflection.size = _reflection.size
	_geometry_reflection.world_3d = get_world_3d()
	_geometry_reflection.transparent_bg = true
	_geometry_reflection.use_hdr_2d = false
	_geometry_reflection.render_target_update_mode = SubViewport.UPDATE_ALWAYS if _reflection_interval == 1 else SubViewport.UPDATE_ONCE
	add_child(_geometry_reflection)
	_geometry_camera = Camera3D.new()
	_geometry_camera.cull_mask = 2
	_geometry_reflection.add_child(_geometry_camera)
	var env := $WorldEnvironment.environment.duplicate() as Environment
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0,0,0,0)
	_geometry_camera.environment = env
	_geometry_camera.current = true
	_sync_reflection()
	WATER.set_shader_parameter("geometry_reflection",_geometry_reflection.get_texture())
	WATER.set_shader_parameter("directional_sky",false)
	WATER.set_shader_parameter("geometry_mask_enabled",true)
	_old_water.set_shader_parameter("geometry_reflection",_geometry_reflection.get_texture())
	_old_water.set_shader_parameter("directional_sky",false)
	_old_water.set_shader_parameter("geometry_mask_enabled",true)
	WATER.set_shader_parameter("filtered_environment",true)
	_old_water.set_shader_parameter("filtered_environment",true)
	var sky_mat = $WorldEnvironment.environment.sky.sky_material
	if sky_mat is ShaderMaterial:
		for material: ShaderMaterial in [WATER,_old_water]:
			material.set_shader_parameter("sky_color",sky_mat.get_shader_parameter("zenith"))
			material.set_shader_parameter("horizon_color",sky_mat.get_shader_parameter("horizon"))
			for key: String in ["cloud_light","cloud_shadow","cloud_cover"]:
				material.set_shader_parameter(key,sky_mat.get_shader_parameter(key))
	else:
		WATER.set_shader_parameter("cloud_cover",0.0)
		_old_water.set_shader_parameter("cloud_cover",0.0)

func _sync_reflection() -> void:
	if not is_instance_valid(_mirror_camera):
		return
	var camera: Camera3D = $Camera
	var target_size := Vector2i(get_viewport().get_visible_rect().size * _reflection_scale)
	if _reflection.size != target_size:
		_reflection.size = target_size
	var pos := camera.global_position
	pos.y = 2.0 * _water_level - pos.y
	var forward := -camera.global_basis.z
	forward.y = -forward.y
	var up := camera.global_basis.y
	up.y = -up.y
	_mirror_camera.global_position = pos
	_mirror_camera.look_at(pos + forward, up)
	_mirror_camera.projection = camera.projection
	_mirror_camera.size = camera.size
	_mirror_camera.fov = camera.fov
	_mirror_camera.near = camera.near
	_mirror_camera.far = camera.far
	_mirror_camera.keep_aspect = camera.keep_aspect
	_mirror_camera.h_offset = -camera.h_offset
	_mirror_camera.v_offset = camera.v_offset
	var mirror_vp := _mirror_camera.get_camera_projection()*Projection(_mirror_camera.get_camera_transform().affine_inverse())
	WATER.set_shader_parameter("mirror_view_projection",mirror_vp)
	_old_water.set_shader_parameter("mirror_view_projection",mirror_vp)
	if is_instance_valid(_geometry_camera):
		if _geometry_reflection.size != target_size:
			_geometry_reflection.size = target_size
		_geometry_camera.global_transform = _mirror_camera.global_transform
		_geometry_camera.projection = camera.projection
		_geometry_camera.size = camera.size
		_geometry_camera.fov = camera.fov
		_geometry_camera.near = camera.near
		_geometry_camera.far = camera.far
		_geometry_camera.keep_aspect = camera.keep_aspect
		_geometry_camera.h_offset = _mirror_camera.h_offset
		_geometry_camera.v_offset = _mirror_camera.v_offset

func _trigger_impact(at: Vector2) -> void:
	_impact_pos = at
	_impact_age = 0.0
	if _sim != null:
		_sim.impact(at)
		var corresponding := at+Vector2(_left_origin.x-_v23_origin.x,_left_origin.z-_v23_origin.z)
		_old_sim.impact(corresponding)
		_splashes.burst(at,1.25,Vector2.ZERO,48)
		_left_splashes.burst(corresponding,1.25,Vector2.ZERO,48)

func _process(delta: float) -> void:
	_reflection_frame += 1
	if is_instance_valid(_reflection):
		var camera: Camera3D = $Camera
		var projection_state := Vector4(camera.projection,camera.size,camera.fov,camera.keep_aspect)
		var offset := Vector2(camera.h_offset,camera.v_offset)
		var size := Vector2i(get_viewport().get_visible_rect().size * _reflection_scale)
		var camera_changed := not camera.global_transform.is_equal_approx(_last_reflection_transform) or projection_state != _last_reflection_projection or offset != _last_reflection_offset or size != _last_reflection_size
		_sync_reflection()
		_last_reflection_transform = camera.global_transform
		_last_reflection_projection = projection_state
		_last_reflection_offset = offset
		_last_reflection_size = size
		if _reflection_interval > 1 and (camera_changed or _reflection_frame % _reflection_interval == 0):
			# The color and coverage textures must correspond to the same camera and frame.
			_reflection.render_target_update_mode = SubViewport.UPDATE_ONCE
			if is_instance_valid(_geometry_reflection):
				_geometry_reflection.render_target_update_mode = SubViewport.UPDATE_ONCE
	if _diagnostic:
		return
	_motion_accum = minf(_motion_accum+delta,CONTACT_DT*4.0)
	var stepped := false
	while _motion_accum >= CONTACT_DT:
		_step_interaction(CONTACT_DT)
		if _sim != null:
			if _legacy_solver:
				_sim.advance(CONTACT_DT)
				_old_sim.advance(CONTACT_DT)
			else:
				_sim.advance(CONTACT_DT,false)
				_old_sim.advance(CONTACT_DT,false)
				stepped = true
		_motion_accum -= CONTACT_DT
	if stepped:
		_sim.flush_texture()
		_old_sim.flush_texture()
	if _impact_age < 0.0:
		return
	_impact_age += delta
	for surface in _v23_surfaces:
		surface.set_instance_shader_parameter("ripple_event", Vector4(_impact_pos.x, _impact_pos.y, _impact_age, 1.0))
	if _impact_age > 5.0:
		_impact_age = -1.0

func _build_logs() -> void:
	var wood := _material(Color("604535"))
	wood.roughness = 0.88
	for origin: Vector3 in [_left_origin,_v23_origin]:
		var body := MeshInstance3D.new()
		var log_mesh := CylinderMesh.new()
		log_mesh.top_radius = 0.17
		log_mesh.bottom_radius = 0.20
		log_mesh.height = 0.92
		log_mesh.radial_segments = 12
		log_mesh.material = wood
		body.mesh = log_mesh
		body.rotation.z = PI*0.5
		body.position = origin+Vector3(1.4,-0.28,-3.7)
		body.layers = 3
		add_child(body)
		_logs.append(body)
	_last_contact = Vector2(_v23_origin.x+1.4,_v23_origin.z-3.7)

func _step_interaction(dt: float) -> void:
	_motion_time += dt
	if _budget_demo and _budget!=null:
		# 30x hydrological time for the visual demo, normal wave/particle time.
		var raining := _budget_rain>0.0 and _motion_time<5.0
		_budget.advance(dt*30.0,0.85 if _motion_time<5.0 else 0.0,_budget_rain if raining else 0.0,1.0)
		var rain_visual := 0.85 if raining else 0.0
		_wetness.set_rain(rain_visual)
		WATER.set_shader_parameter("rain_intensity",rain_visual)
		_old_water.set_shader_parameter("rain_intensity",rain_visual)
		var target: float = _budget.stage()
		# Refresh the expensive stencil at 2 cm intervals; draw the exact stage.
		if absf(target-_hydraulic_offset)>=0.02:
			_apply_stage(target)
		elif absf(target-(_water_level-WATER_LEVEL))>0.00001:
			_set_visual_stage(target)
	if _stage_demo and not _stage_receded and _motion_time>=1.5 and not _legacy_solver:
		_stage_receded=true
		_apply_stage(-0.08)
	if _wet_demo and int(_motion_time*30.0)%15==0 and _motion_time<3.0:
		var at := Vector2(_v23_origin.x+3.48,_v23_origin.z-2.0+_motion_time*1.2)
		_splashes.burst(at,1.15,Vector2(1,0),32)
		_left_splashes.burst(at+Vector2(_left_origin.x-_v23_origin.x,_left_origin.z-_v23_origin.z),1.15,Vector2(1,0),32)
	if _moving and _logs.size() == 2:
		# A deterministic tow path, identical in the two samples.
		var z := -3.7+3.4*(1.0-cos(_motion_time*0.54))
		var x := 1.4+0.22*sin(_motion_time*0.86)
		for i in range(2):
			var origin := _left_origin if i == 0 else _v23_origin
			_logs[i].position = origin+Vector3(x,_water_level+0.0675+sin(_motion_time*3.5)*0.013,z)
			_logs[i].rotation.x = sin(_motion_time*2.3)*0.045
		var contact := Vector2(_v23_origin.x+x,_v23_origin.z+z)
		var velocity := (contact-_last_contact)/dt
		_sim.moving_contact(contact,velocity,0.35,dt)
		_old_sim.moving_contact(contact+Vector2(_left_origin.x-_v23_origin.x,_left_origin.z-_v23_origin.z),velocity,0.35,dt)
		if velocity.length() > 0.7 and int(_motion_time*30.0)%5 == 0:
			_splashes.burst(contact+velocity.normalized()*0.25,0.55,velocity,5)
			_left_splashes.burst(contact+velocity.normalized()*0.25+Vector2(_left_origin.x-_v23_origin.x,_left_origin.z-_v23_origin.z),0.55,velocity,5)
		_last_contact = contact
	var hits: Array[Vector2] = _splashes.step(dt)
	_left_splashes.step(dt)
	_wet_accum+=dt
	if _wet_accum>=0.1:
		if _legacy_solver:
			_wetness.advance(_wet_accum,PackedFloat32Array(),PackedFloat32Array())
		else:
			_wetness.advance(_wet_accum,_sim.bank_wave(0),_sim.bank_wave(1))
		_wet_accum=0.0
	# Secondary surface impacts are deliberately capped per step.
	for i in range(mini(hits.size(),6)):
		_sim.impact(hits[i],0.045)
		_old_sim.impact(hits[i]+Vector2(_left_origin.x-_v23_origin.x,_left_origin.z-_v23_origin.z),0.045)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var camera: Camera3D = $Camera
		var ray_origin := camera.project_ray_origin(event.position)
		var ray_dir := camera.project_ray_normal(event.position)
		var hit: Variant = Plane(Vector3.UP, _water_level).intersects_ray(ray_origin, ray_dir)
		if hit is Vector3 and abs(hit.x - _v23_origin.x) < 3.7 and abs(hit.z - _v23_origin.z) < 7.7:
			_trigger_impact(Vector2(hit.x, hit.z))

func _material(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.96
	return mat

func _box(pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	instance.mesh = mesh
	instance.material_override = mat
	instance.position = pos
	add_child(instance)
	return instance

func _build_channel(origin: Vector3, water: Material, concrete: Material, ground: Material) -> void:
	# Match the campaign's 8 m drainage channel dimensions and surface level.
	# Split into two meshes so the preview also exposes a possible seam.
	var bounds := Vector4(origin.x - 4.0, origin.z - 8.0, origin.x + 4.0, origin.z + 8.0)
	for z: float in [-4.0, 4.0]:
		var surface := _box(origin + Vector3(0.0, -0.3475, z), Vector3(8.0, 0.025, 8.0), water)
		var grid := PlaneMesh.new()
		grid.size = Vector2(8.0, 8.0)
		grid.subdivide_width = 95
		grid.subdivide_depth = 95
		surface.mesh = grid
		_all_water_surfaces.append(surface)
		surface.extra_cull_margin = 0.15
		surface.set_instance_shader_parameter("bank_bounds", bounds)
		if water == WATER:
			_v23_surfaces.append(surface)
		surface.set_instance_shader_parameter("optical_pier",Vector4(0.35,0.35,-0.65,0.75))
		surface.set_instance_shader_parameter("obstacle", Vector4(origin.x - 0.55, origin.z - 1.6, 0.42, 1.0))
	# Identical pier/obstacles and above-water structures in both samples.
	var pier := _box(origin + Vector3(-0.55, 0.05, -1.6), Vector3(0.7, 1.4, 0.7), concrete)
	pier.layers = 3
	var post_mat := _material(Color("66503a"))
	for z: float in [-4.0, 0.0, 4.0]:
		var post := _box(origin + Vector3(-4.65, 0.65, z), Vector3(0.14, 1.3, 0.14), post_mat)
		post.layers = 3
	var rail := _box(origin + Vector3(-4.65, 0.98, 0.0), Vector3(0.12, 0.12, 9.0), post_mat)
	rail.layers = 3
	var sediment := ShaderMaterial.new()
	var enhanced := true
	sediment.shader = BED_V20 if enhanced else BED_SHADER
	if enhanced:
		sediment.set_shader_parameter("gravel_rough",load("res://assets/residential_quality/textures/gravel/gravel_rough_1k.jpg"))
	sediment.set_shader_parameter("gravel_albedo",GRAVEL_ALBEDO)
	sediment.set_shader_parameter("gravel_normal",GRAVEL_NORMAL)
	_build_bed(origin,sediment,enhanced)
	var wet_stone := ShaderMaterial.new()
	wet_stone.shader = STONE_V20
	wet_stone.set_shader_parameter("stone_albedo",GRAVEL_ALBEDO)
	wet_stone.set_shader_parameter("stone_normal",GRAVEL_NORMAL)
	var variants: Array[ArrayMesh] = []
	if enhanced:
		for variant in range(6):
			variants.append(_irregular_stone(variant))
	# Identical submerged gravel and shallows in both specimens.
	var rng := RandomNumberGenerator.new()
	rng.seed = 2203
	var clusters: Array[Vector2] = [Vector2(-2.7,-5.0),Vector2(2.5,-2.0),Vector2(-1.7,3.3),Vector2(2.9,6.2),Vector2(0.3,-0.6)]
	for i in range(185):
		var center := clusters[i%clusters.size()]
		var x := clampf(center.x+rng.randfn(0.0,0.78),-3.6,3.6)
		var z := clampf(center.y+rng.randfn(0.0,1.1),-7.6,7.6)
		var s := lerpf(0.055,0.48,pow(rng.randf(),2.1))
		var stone := _material(Color("4c4b40").lerp(Color("a99c80"), rng.randf()))
		stone.roughness = 0.83
		var pebble := _box(origin + Vector3(x, _bed_height(x,z)+s*0.08, z), Vector3(s, rng.randf_range(0.07, 0.22), s * rng.randf_range(0.6, 1.5)), stone)
		var rounded := SphereMesh.new()
		rounded.radius = s * 0.5
		rounded.height = s
		rounded.radial_segments = 12
		rounded.rings = 6
		pebble.mesh = rounded
		pebble.scale = Vector3(rng.randf_range(0.7,1.35),rng.randf_range(0.30,0.58),rng.randf_range(0.65,1.4))
		pebble.rotation.y = rng.randf_range(0.0, TAU)
		if enhanced:
			pebble.mesh = variants[i%variants.size()]
			pebble.scale *= Vector3(s, s*1.12, s)
			pebble.material_override = wet_stone
			pebble.set_instance_shader_parameter("stone_tint",stone.albedo_color)
			# Bury the base into the lecho rather than floating above it.
			pebble.position.y = _bed_height(x,z)+s*0.035
			if pebble.position.y+pebble.scale.y*0.63 > WATER_LEVEL-0.08:
				_add_stone_reflection(pebble)
			if pebble.position.y+pebble.scale.y*0.63 > WATER_LEVEL and water == WATER:
				_register_hydro_rock(pebble)
	var bank_material: Material = concrete
	if water == WATER:
		var dynamic_bank := ShaderMaterial.new()
		dynamic_bank.shader = BANK_V22
		for key: String in ["concrete_albedo","concrete_normal","concrete_roughness"]:
			dynamic_bank.set_shader_parameter(key,(concrete as ShaderMaterial).get_shader_parameter(key))
		dynamic_bank.set_shader_parameter("wetness_field",_wetness.texture)
		dynamic_bank.set_shader_parameter("channel_origin",Vector2(origin.x,origin.z))
		dynamic_bank.set_shader_parameter("wetness_debug","--wetness-debug" in OS.get_cmdline_user_args())
		bank_material=dynamic_bank
	var shore: Material = ground
	if enhanced:
		var shore_material := ShaderMaterial.new()
		shore_material.shader = SHORE_V22 if water == WATER else SHORE_V20
		if water == WATER:
			shore_material.set_shader_parameter("wetness_field",_wetness.texture)
			shore_material.set_shader_parameter("channel_origin",Vector2(origin.x,origin.z))
			shore_material.set_shader_parameter("wetness_debug","--wetness-debug" in OS.get_cmdline_user_args())
		shore_material.set_shader_parameter("grass_albedo",load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg"))
		shore_material.set_shader_parameter("gravel_albedo",GRAVEL_ALBEDO)
		shore = shore_material
		# A few larger embedded stones rise through the waterline in the shallow shelf.
		for j in range(12):
			var side := -1.0 if j%2==0 else 1.0
			var x := side*rng.randf_range(3.36,3.55)
			var z := -6.7+float(j/2)*2.45+rng.randf_range(-0.25,0.25)
			var rock := MeshInstance3D.new()
			rock.mesh = variants[j%variants.size()]
			rock.material_override = wet_stone
			rock.position = origin+Vector3(x,_bed_height(x,z)+0.045,z)
			rock.scale = Vector3(rng.randf_range(0.28,0.44),rng.randf_range(0.25,0.38),rng.randf_range(0.26,0.48))
			rock.rotation.y = rng.randf_range(0.0,TAU)
			add_child(rock)
			rock.set_instance_shader_parameter("stone_tint",Color("867a65").lerp(Color("514f47"),rng.randf()))
			_add_stone_reflection(rock)
			if water == WATER:
				_register_hydro_rock(rock)
	for side: float in [-1.0, 1.0]:
		var bank := _box(origin + Vector3(side * 3.88, -0.34, 0.0), Vector3(0.24, 0.66, 16.0), bank_material)
		bank.layers = 3
		var strip := _box(origin + Vector3(side * 4.9, -0.12, 0.0), Vector3(1.8, 0.24, 16.0), shore)
		if enhanced:
			strip.set_instance_shader_parameter("channel_center_x",origin.x)
			strip.layers = 3

func _bed_height(x: float,z: float) -> float:
	# Continuous shelf, no hard step at the edge. Both specimens share this relief.
	var edge := maxf(0.0,3.85-absf(x))
	var deep := smoothstep(0.0,2.25,edge)
	var ripples := sin(x*2.5+sin(z*0.7))*0.028+sin(z*1.91+x*0.8)*0.018
	return lerpf(-0.43,-1.02,deep)+ripples*deep

func _build_bed(origin: Vector3,material: Material, enhanced: bool = false) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for iz in range(80):
		for ix in range(40):
			var x := -4.0+ix*0.2
			var z := -8.0+iz*0.2
			var a := Vector3(x,_bed_height(x,z),z)
			var b := Vector3(x+0.2,_bed_height(x+0.2,z),z)
			var c := Vector3(x,_bed_height(x,z+0.2),z+0.2)
			var d := Vector3(x+0.2,_bed_height(x+0.2,z+0.2),z+0.2)
			for p: Vector3 in [a,b,c,b,d,c]:
				st.set_uv(Vector2(p.x,p.z))
				st.add_vertex(p)
	st.index()
	st.generate_normals()
	st.generate_tangents()
	var bed := MeshInstance3D.new()
	bed.mesh = st.commit()
	bed.material_override = material
	bed.position = origin
	if enhanced:
		bed.set_instance_shader_parameter("bed_origin",Vector2(origin.x,origin.z))
	add_child(bed)

func _set_weather(overcast: bool) -> void:
	var sky_mat: ProceduralSkyMaterial = $WorldEnvironment.environment.sky.sky_material
	if overcast:
		$Sun.light_energy = 0.22
		$Sun.light_color = Color(0.82,0.88,1.0)
		sky_mat.sky_top_color = Color(0.46,0.50,0.54)
		sky_mat.sky_horizon_color = Color(0.68,0.70,0.72)
		$WorldEnvironment.environment.ambient_light_energy = 0.85
	else:
		$Sun.rotation_degrees = Vector3(-18,-135,0)
		$Sun.light_energy = 1.15
		$Sun.light_color = Color(1.0,0.67,0.37)
		sky_mat.sky_top_color = Color(0.20,0.32,0.55)
		sky_mat.sky_horizon_color = Color(0.90,0.58,0.34)
		$WorldEnvironment.environment.ambient_light_energy = 0.48
	for material: ShaderMaterial in [WATER,_old_water]:
		material.set_shader_parameter("sun_direction",$Sun.global_basis.z.normalized())
		material.set_shader_parameter("sun_strength",$Sun.light_energy*0.9)
		material.set_shader_parameter("sky_color",sky_mat.sky_top_color)
		material.set_shader_parameter("horizon_color",sky_mat.sky_horizon_color)
	for material: ShaderMaterial in [WATER,_old_water]:
		material.set_shader_parameter("sun_tint",$Sun.light_color)
		material.set_shader_parameter("wind_exposure",0.85 if overcast else 0.36)

func _build_landscape(origin: Vector3) -> bool:
	var base := "res://assets/residential_quality/plants/"
	var shrubs := load(base+"shrub_02/shrub_02_1k.gltf") as PackedScene
	var grass := load(base+"grass_medium_02/grass_medium_02_1k.gltf") as PackedScene
	var rocks := load("res://assets/3d/mapas/environment_3d/nature_rocks/rock_rounded.glb") as PackedScene
	var trees := load(base+"searsia_lucida/searsia_lucida_1k.gltf") as PackedScene
	if shrubs == null or grass == null or rocks == null or trees == null:
		return false
	var shrub_mat := _plant_material("shrub_02")
	var grass_mat := _plant_material("grass_medium_02")
	var tree_mat := _plant_material("searsia_lucida")
	var rock_mat := _material(Color(0.62,0.60,0.54))
	rock_mat.vertex_color_use_as_albedo = true
	var rng := RandomNumberGenerator.new()
	rng.seed = 9402
	var terrain := StandardMaterial3D.new()
	terrain.albedo_color = Color(0.58,0.61,0.42)
	terrain.roughness = 0.94
	var tex := load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg") as Texture2D
	if tex != null:
		terrain.albedo_texture = tex
		terrain.uv1_scale = Vector3(3.0,3.0,3.0)
	for side: float in [-1.0,1.0]:
		var strip := _box(origin+Vector3(side*6.1,-0.24,0.0),Vector3(4.0,0.22,17.0),terrain)
		strip.layers = 3
		for j in range(9):
			var z := -7.5+j*1.8+rng.randf_range(-0.36,0.36)
			_place_nature(shrubs,origin+Vector3(side*rng.randf_range(5.1,6.8),0.015,z),rng.randf_range(0.85,1.65),rng.randf_range(0.0,TAU),shrub_mat)
		for j in range(20):
			_place_nature(grass,origin+Vector3(side*rng.randf_range(4.2,5.8),0.015,rng.randf_range(-7.6,7.6)),rng.randf_range(0.20,0.46),rng.randf_range(0.0,TAU),grass_mat)
		for j in range(4):
			_place_nature(rocks,origin+Vector3(side*rng.randf_range(4.4,5.5),0.015,rng.randf_range(-7.3,7.3)),rng.randf_range(0.25,0.65),rng.randf_range(0.0,TAU),rock_mat)
		for j in range(3):
			_place_nature(trees,origin+Vector3(side*7.2,0.0,-6.0+j*5.9),rng.randf_range(2.4,3.6),rng.randf_range(0.0,TAU),tree_mat,3)
	return true

func _plant_material(species: String) -> StandardMaterial3D:
	var base := "res://assets/residential_quality/plants/"+species+"/textures/"+species
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = load(base+"_albedo_alpha_1k.png")
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.10 if species == "grass_medium_02" else 0.42
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 0.88
	mat.metallic_specular = 0.24
	mat.normal_enabled = true
	mat.normal_texture = load(base+"_nor_gl_1k.jpg")
	mat.vertex_color_use_as_albedo = true
	mat.backlight_enabled = true
	mat.backlight = Color(0.12,0.16,0.07)
	return mat

func _place_nature(scene: PackedScene, at: Vector3, height: float, angle: float, material: Material, first_variant: int = 0) -> void:
	# Original plant scenes contain multiple showroom variants. Use one mesh, not the entire showroom.
	var source := scene.instantiate() as Node3D
	var variants := source.find_children("*","MeshInstance3D",true,false)
	if variants.is_empty():
		source.free()
		return
	var start := mini(first_variant,variants.size()-1)
	var index := start+int(angle*100.0)%(variants.size()-start)
	var variant := variants[index] as MeshInstance3D
	var holder := Node3D.new()
	var instance := MeshInstance3D.new()
	instance.mesh = variant.mesh
	instance.basis = variant.basis
	instance.material_override = material
	instance.layers = 3
	var bounds := Transform3D(instance.basis,Vector3.ZERO)*instance.mesh.get_aabb()
	source.free()
	if bounds.size.y < 0.001:
		instance.free()
		holder.free()
		return
	add_child(holder)
	holder.add_child(instance)
	instance.position = -Vector3(bounds.get_center().x,bounds.position.y,bounds.get_center().z)
	holder.scale = Vector3.ONE*(height/bounds.size.y)
	holder.rotation.y = angle
	holder.position = at

func _install_atmosphere() -> void:
	var environment: Environment = $WorldEnvironment.environment
	var previous: ProceduralSkyMaterial = environment.sky.sky_material
	var sky := Sky.new()
	var mat := ShaderMaterial.new()
	mat.shader = ATMOSPHERE
	var overcast: bool = $Sun.light_energy < 0.4
	var sunset: bool = $Sun.rotation_degrees.x > -30.0
	mat.set_shader_parameter("zenith",previous.sky_top_color if overcast or sunset else Color(0.19,0.40,0.72))
	mat.set_shader_parameter("horizon",previous.sky_horizon_color)
	mat.set_shader_parameter("sun_direction",$Sun.global_basis.z.normalized())
	mat.set_shader_parameter("sunlight",$Sun.light_color)
	mat.set_shader_parameter("sun_energy",$Sun.light_energy)
	mat.set_shader_parameter("cloud_cover",0.90 if overcast else 0.57)
	if sunset:
		mat.set_shader_parameter("cloud_light",Color(0.98,0.74,0.51))
		mat.set_shader_parameter("cloud_shadow",Color(0.37,0.35,0.48))
	elif overcast:
		mat.set_shader_parameter("cloud_light",Color(0.72,0.75,0.78))
		mat.set_shader_parameter("cloud_shadow",Color(0.37,0.42,0.48))
	sky.sky_material = mat
	environment.sky = sky

# The CPU projection test measures both the reflection identity and the exact shader UV mapping.
func _check_mirror_projection() -> bool:
	var camera: Camera3D = $Camera
	var original := camera.global_transform
	var projection := camera.projection
	var max_error := 0.0
	var max_uv_error := 0.0
	var count := 0
	for mode: int in [Camera3D.PROJECTION_ORTHOGONAL,Camera3D.PROJECTION_PERSPECTIVE]:
		camera.projection = mode
		for offset: Vector3 in [Vector3.ZERO,Vector3(2,0.4,-1.2),Vector3(-3,2,1)]:
			camera.global_transform = original
			camera.global_position += offset
			_sync_reflection()
			var matrix := _mirror_camera.get_camera_projection()*Projection(_mirror_camera.get_camera_transform().affine_inverse())
			var main_size := get_viewport().get_visible_rect().size
			var mirror_size := Vector2(_reflection.size)
			for p: Vector3 in [Vector3(0,1.2,0),Vector3(1,0.1,-2),Vector3(-1,2,2),Vector3(3,_water_level,1),Vector3(12,3,-3)]:
				p += Vector3(_v23_origin.x,0,_v23_origin.z)
				var reflected := Vector3(p.x,2.0*_water_level-p.y,p.z)
				var a := camera.unproject_position(reflected)/main_size
				var b := _mirror_camera.unproject_position(p)/mirror_size
				max_error = maxf(max_error,(a-Vector2(1.0-b.x,b.y)).length()*main_size.x)
				var clip := matrix*Vector4(p.x,p.y,p.z,1)
				var uv := Vector2(clip.x,-clip.y)/clip.w*0.5+Vector2(0.5,0.5)
				max_uv_error = maxf(max_uv_error,(uv-b).length()*main_size.x)
				count += 1
	camera.projection = projection
	camera.global_transform = original
	_sync_reflection()
	var valid := max_error < 0.05 and max_uv_error < 0.05
	print("MIRROR CHECK ","PASS" if valid else "FAIL"," samples=",count," max_identity_px=",max_error," max_shader_uv_px=",max_uv_error)
	return valid

# Preview clipping for axis-aligned boxes that cross the reflecting plane.
# Arbitrary meshes still need a general oblique clip plane in production.
func _clip_preview_boxes() -> void:
	for node in get_children():
		if not node is MeshInstance3D:
			continue
		var mesh_instance := node as MeshInstance3D
		if (mesh_instance.layers & 2)==0 or not mesh_instance.mesh is BoxMesh:
			continue
		if not mesh_instance.rotation.is_zero_approx() or not mesh_instance.scale.is_equal_approx(Vector3.ONE):
			continue
		var box := mesh_instance.mesh as BoxMesh
		if mesh_instance.position.y-box.size.y*0.5>=WATER_LEVEL+0.28:
			continue
		_clip_sources.append(mesh_instance)
		mesh_instance.layers = mesh_instance.layers & ~2
		var proxy := MeshInstance3D.new()
		proxy.layers=2
		proxy.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		proxy.material_override=mesh_instance.material_override
		proxy.mesh=BoxMesh.new()
		add_child(proxy)
		if mesh_instance.material_override is ShaderMaterial and (mesh_instance.material_override as ShaderMaterial).shader in [SHORE_V20,SHORE_V22]:
			proxy.set_instance_shader_parameter("channel_center_x",mesh_instance.get_instance_shader_parameter("channel_center_x"))
		_clip_proxies.append(proxy)
	_update_clip_boxes()

func _update_clip_boxes() -> void:
	for i in range(_clip_sources.size()):
		var source := _clip_sources[i]
		var box := source.mesh as BoxMesh
		var top := source.position.y+box.size.y*0.5
		var bottom := maxf(source.position.y-box.size.y*0.5,_water_level)
		var proxy := _clip_proxies[i]
		proxy.visible=top>bottom
		if proxy.visible:
			(proxy.mesh as BoxMesh).size=Vector3(box.size.x,top-bottom,box.size.z)
			proxy.position=Vector3(source.position.x,(top+bottom)*0.5,source.position.z)

# Fixed camera, same domain/material overrides, exact shader time at 30 Hz.
# Read a fixed rectangular ROI of the actual rendered viewport. No image files per frame.
func _temporal_check(path: String, baseline: bool, moving_camera: bool = false) -> void:
	$Legend.hide()
	var active: ShaderMaterial = WATER
	if baseline:
		active = _old_water.duplicate() as ShaderMaterial
		active.set_shader_parameter("flow_field",_sim.texture)
		for surface in _v23_surfaces:
			surface.material_override = active
	var file := FileAccess.open(path,FileAccess.WRITE)
	if file == null:
		push_error("Cannot open temporal metrics path")
		get_tree().quit(1)
		return
	file.store_line("frame,mean_abs_luma,p95_abs_luma,max_abs_luma")
	var previous := PackedFloat32Array()
	var sample_count := 0
	var camera: Camera3D = $Camera
	var initial := camera.global_transform
	for frame in range(300):
		if moving_camera:
			camera.global_transform = initial
			camera.global_position += initial.basis.x * sin(float(frame)*TAU/300.0)*0.8
			_sync_reflection()
			active.set_shader_parameter("mirror_view_projection",_mirror_camera.get_camera_projection()*Projection(_mirror_camera.get_camera_transform().affine_inverse()))
		active.set_shader_parameter("diagnostic_time",float(frame)/30.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var size := img.get_size()
		# Central water ROI of --closeup; avoid banks and pillar.
		var roi := Rect2i(int(size.x*0.48),int(size.y*0.55),int(size.x*0.16),int(size.y*0.10))
		var luma := PackedFloat32Array()
		for y in range(roi.position.y,roi.end.y,3):
			for x in range(roi.position.x,roi.end.x,3):
				var col := img.get_pixel(x,y)
				luma.append(col.r*0.2126+col.g*0.7152+col.b*0.0722)
		if not previous.is_empty():
			var changes := PackedFloat32Array()
			var sum := 0.0
			var maximum := 0.0
			for j in range(luma.size()):
				var delta := absf(luma[j]-previous[j])
				changes.append(delta)
				sum += delta
				maximum = maxf(maximum,delta)
			changes.sort()
			file.store_line("%d,%.8f,%.8f,%.8f" % [frame,sum/luma.size(),changes[int((changes.size()-1)*0.95)],maximum])
		previous = luma
		sample_count = luma.size()
	file.close()
	print("TEMPORAL CHECK frames=300 samples_per_frame=",sample_count," baseline=",baseline," moving_camera=",moving_camera)
	get_tree().quit(0)

# Six reusable irregular rock meshes: deform a unit sphere, recompute normals.
# All original placements, sizes, rotations and random sequence remain identical.
func _irregular_stone(variant: int) -> ArrayMesh:
	var sphere := SphereMesh.new()
	sphere.radius = 0.5
	sphere.height = 1.0
	sphere.radial_segments = 16
	sphere.rings = 8
	var arrays := sphere.get_mesh_arrays()
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in range(vertices.size()):
		var p := vertices[i]
		var d := p.normalized()
		var phase := float(variant)*1.73
		var shape := 1.0+0.13*sin(d.x*5.1+d.y*3.3+phase)*sin(d.z*4.7-phase)+0.08*cos(d.z*8.4-d.x*3.7+phase)
		vertices[i] = p*shape
	arrays[Mesh.ARRAY_VERTEX] = vertices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var st := SurfaceTool.new()
	st.create_from(mesh,0)
	st.generate_normals()
	return st.commit()

# Only the reflected camera sees this proxy; the stone shader discards submerged
# fragments in that pass, including when a mesh straddles the waterline.
func _add_stone_reflection(stone: MeshInstance3D) -> void:
	var proxy := MeshInstance3D.new()
	proxy.mesh = stone.mesh
	proxy.material_override = stone.material_override
	proxy.layers = 2
	proxy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(proxy)
	proxy.transform = stone.transform
	proxy.set_instance_shader_parameter("stone_tint",stone.get_instance_shader_parameter("stone_tint"))
	proxy.set_instance_shader_parameter("reflection_proxy",1)

# Derive approximate footprint from the actual transformed mesh bounds.
func _register_hydro_rock(rock: MeshInstance3D) -> void:
	var box := rock.transform*rock.mesh.get_aabb()
	var r := 0.5*sqrt(box.size.x*box.size.z)
	var top := box.end.y-WATER_LEVEL
	_hydro_rocks.append(Vector4(box.get_center().x,box.get_center().z,r,top))

func _on_bank_contact(at: Vector3,strength: float) -> void:
	_wetness.deposit(at,strength)

# Both specimens share a water stage so a single planar reflection remains valid.
# Fixed spectral reference avoids phase jumps when the stage changes.
func _apply_stage(offset: float) -> Dictionary:
	offset=clampf(offset,-0.08,0.28)
	_hydraulic_offset=offset
	var change: Dictionary = _sim.set_stage(offset)
	_old_sim.set_stage(offset)
	_set_visual_stage(offset)
	return change

func _set_visual_stage(offset: float) -> void:
	_water_level=WATER_LEVEL+offset
	_wetness.set_level(_water_level)
	_splashes.set_water_level(_water_level)
	_left_splashes.set_water_level(_water_level)
	for surface in _all_water_surfaces:
		surface.position.y=_water_level
	for material: ShaderMaterial in [WATER,_old_water]:
		material.set_shader_parameter("mean_water_level",_water_level)
	for mat: ShaderMaterial in _stage_materials:
		mat.set_shader_parameter("water_level",_water_level)
	for log_node in _logs:
		log_node.position.y=_water_level+0.0675
	_update_clip_boxes()
	_sync_reflection()
	if is_instance_valid(_reflection) and _reflection_interval>1:
		_reflection.render_target_update_mode=SubViewport.UPDATE_ONCE
		if is_instance_valid(_geometry_reflection):
			_geometry_reflection.render_target_update_mode=SubViewport.UPDATE_ONCE

# Sample storage on an isolated solver, leaving live wave and foam state intact.
func _build_budget(center: Vector2,rocks: Array[Vector4],offset: float) -> RefCounted:
	var probe = FLOW_SIM.new(Rect2(center-Vector2(4,8),Vector2(8,16)),center+Vector2(-0.55,-1.6),0.42,true,false,rocks)
	var levels:=PackedFloat64Array()
	var volumes:=PackedFloat64Array()
	for i in range(19):
		var h: float = -0.08+float(i)*0.02
		probe.set_stage(h)
		levels.append(h)
		volumes.append(float(probe.stage_diagnostics().estimated_volume_m3))
	return BUDGET.new(levels,volumes,offset)
