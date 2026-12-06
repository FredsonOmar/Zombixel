extends Node3D
## Standalone visual test of V25 routing; no campaign changes.
const DOMAIN := preload("res://cenas/prototipos/agua/overflow_domain.gd")
const BUDGET := preload("res://cenas/prototipos/agua/channel_budget.gd")
const SOLVER := preload("res://cenas/prototipos/agua/local_water_sim.gd")
const TERRAIN := preload("res://cenas/prototipos/agua/overflow_terrain.gdshader")
const SURFACE := preload("res://cenas/prototipos/agua/overflow_surface.gdshader")
const SKY := preload("res://cenas/prototipos/agua/canal_atmosphere.gdshader")
const ROCK_SHADER := preload("res://cenas/prototipos/agua/overflow_rock.gdshader")
const ROCKS := [Vector4(-0.75,-4.25,0.78,0.72),Vector4(1.65,-1.65,0.82,0.82),Vector4(-1.9,1.25,0.85,0.90),Vector4(0.10,4.0,0.92,0.77),Vector4(2.1,6.0,0.68,0.62)]
var domain = DOMAIN.new()
var obstacle_mode := true
var max_solid_volume := 0.0
var peak_contact := 0
var budget: RefCounted
var wetness := PackedFloat32Array()
var field: Image
var field_texture: ImageTexture
var surface_mat: ShaderMaterial
var elapsed := 0.0
var accumulator := 0.0
var wave_clock := 0.0
var capture_mode := false
var previous_spill := 0.0
var max_error := 0.0
var initial_storage := 0.0

func _ready() -> void:
	obstacle_mode=not ("--flat-control" in OS.get_cmdline_user_args())
	if obstacle_mode:
		_build_domain()
	wetness.resize(DOMAIN.NX*DOMAIN.NZ)
	field=Image.create_empty(DOMAIN.NX,DOMAIN.NZ,false,Image.FORMAT_RGBAF)
	_update_field()
	field_texture=ImageTexture.create_from_image(field)
	_build_budget()
	_build_scene()
	var args := OS.get_cmdline_user_args()
	if "--flood-capture" in args:
		var i := args.find("--flood-capture")
		if i+1>=args.size():
			get_tree().quit(1)
			return
		capture_mode=true
		await _capture_sequence(args[i+1])
	elif "--check-flood-visual" in args:
		capture_mode=true
		await _capture_sequence("")

func _build_domain() -> void:
	var heights: PackedFloat64Array=domain.bed.duplicate()
	var mask := PackedByteArray()
	mask.resize(DOMAIN.NX*DOMAIN.NZ)
	for z in range(DOMAIN.NZ):
		for x in range(DOMAIN.NX):
			var i := z*DOMAIN.NX+x
			var p := _cell_position(x,z)
			# Smooth, metre-scale ridges and depressions, shared by hydraulics and mesh.
			heights[i]+=0.055*sin(p.x*1.2+p.y*0.47)*sin(p.y*0.69)-0.07*exp(-p.distance_squared_to(Vector2(1.5,2.0))/2.7)
			for rock: Vector4 in ROCKS:
				if p.distance_to(Vector2(rock.x,rock.y))<=rock.z*0.72:
					mask[i]=1
	domain=DOMAIN.new(heights,mask)

func _cell_position(x: int,z: int) -> Vector2:
	return Vector2(float(x)-(DOMAIN.NX-1)*0.5,float(z)-(DOMAIN.NZ-1)*0.5)*DOMAIN.DX

func _sample_bed(p: Vector2) -> float:
	var gx := clampf(p.x/DOMAIN.DX+(DOMAIN.NX-1)*0.5,0,DOMAIN.NX-1)
	var gz := clampf(p.y/DOMAIN.DX+(DOMAIN.NZ-1)*0.5,0,DOMAIN.NZ-1)
	var x := mini(floori(gx),DOMAIN.NX-2)
	var z := mini(floori(gz),DOMAIN.NZ-2)
	var i := z*DOMAIN.NX+x
	return lerpf(lerpf(domain.bed[i],domain.bed[i+1],gx-x),lerpf(domain.bed[i+DOMAIN.NX],domain.bed[i+DOMAIN.NX+1],gx-x),gz-z)

func _build_rocks() -> void:
	var mat := ShaderMaterial.new()
	mat.shader=ROCK_SHADER
	mat.set_shader_parameter("field",field_texture)
	mat.set_shader_parameter("stone",load("res://assets/residential_quality/textures/gravel/gravel_diff_1k.jpg"))
	for k in range(ROCKS.size()):
		var rock: Vector4=ROCKS[k]
		var sphere := SphereMesh.new()
		sphere.radius=1.0
		sphere.height=2.0
		sphere.radial_segments=16
		sphere.rings=8
		var arrays := sphere.get_mesh_arrays()
		var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		for i in range(vertices.size()):
			var v := vertices[i]
			var r := 1.0+0.09*sin(v.x*8.3+v.y*5.7+float(k)*2.3)*cos(v.z*7.7-v.y*2.8)
			vertices[i]=v*r
		arrays[Mesh.ARRAY_VERTEX]=vertices
		var irregular := ArrayMesh.new()
		irregular.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		var obj := MeshInstance3D.new()
		obj.mesh=irregular
		obj.scale=Vector3(rock.z,rock.w*0.68,rock.z*0.92)
		obj.position=Vector3(rock.x,_sample_bed(Vector2(rock.x,rock.y))+rock.w*0.20,rock.y)
		obj.rotation.y=float(k)*1.8
		obj.material_override=mat
		add_child(obj)

func _build_budget() -> void:
	var solver = SOLVER.new(Rect2(Vector2(-4,-8),Vector2(8,16)),Vector2(-0.55,-1.6),0.42,true,false)
	var levels := PackedFloat64Array()
	var volumes := PackedFloat64Array()
	for i in range(19):
		var h := -0.08+float(i)*0.02
		solver.set_stage(h)
		levels.append(h)
		volumes.append(float(solver.stage_diagnostics().estimated_volume_m3))
	budget=BUDGET.new(levels,volumes,0.0)
	initial_storage=budget.volume

func _build_scene() -> void:
	var env := Environment.new()
	var sky := Sky.new()
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader=SKY
	sky.sky_material=sky_mat
	env.sky=sky
	env.background_mode=Environment.BG_SKY
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy=0.7
	env.set("reflected_light_source",2) # sky radiance
	# The world environment supplies the sky radiance; camera only changes the background.
	var world := WorldEnvironment.new()
	world.environment=env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-50,-135,0)
	sun.light_energy=1.1
	sun.light_specular=0.30
	sun.shadow_enabled=true
	add_child(sun)
	sky_mat.set_shader_parameter("sun_direction",sun.global_basis.z.normalized())
	var camera := Camera3D.new()
	add_child(camera)
	camera.position=Vector3(12,17,16)
	camera.look_at(Vector3(0,0.25,0),Vector3.UP)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=20.0
	camera.current=true
	var camera_env := env.duplicate() as Environment
	camera_env.background_mode=Environment.BG_COLOR
	camera_env.background_color=Color(0.18,0.21,0.20)
	camera.environment=camera_env
	get_viewport().screen_space_aa=Viewport.SCREEN_SPACE_AA_FXAA
	var mesh := PlaneMesh.new()
	mesh.size=Vector2((DOMAIN.NX-1)*DOMAIN.DX,(DOMAIN.NZ-1)*DOMAIN.DX)
	mesh.subdivide_width=(DOMAIN.NX-1)*4-1
	mesh.subdivide_depth=(DOMAIN.NZ-1)*4-1
	var terrain := MeshInstance3D.new()
	terrain.mesh=mesh
	terrain.extra_cull_margin=2.0
	var ground := ShaderMaterial.new()
	ground.shader=TERRAIN
	ground.set_shader_parameter("field",field_texture)
	ground.set_shader_parameter("gravel",load("res://assets/residential_quality/textures/gravel/gravel_diff_1k.jpg"))
	ground.set_shader_parameter("gravel_normal",load("res://assets/residential_quality/textures/gravel/gravel_nor_gl_1k.jpg"))
	ground.set_shader_parameter("grass",load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg"))
	terrain.material_override=ground
	add_child(terrain)
	var liquid := MeshInstance3D.new()
	liquid.mesh=mesh
	liquid.extra_cull_margin=2.0
	liquid.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	surface_mat=ShaderMaterial.new()
	surface_mat.shader=SURFACE
	surface_mat.set_shader_parameter("field",field_texture)
	liquid.material_override=surface_mat
	add_child(liquid)
	if obstacle_mode:
		_build_rocks()

func _advance(dt: float) -> void:
	budget.advance(dt,0.85 if elapsed<150.0 else 0.0,60.0 if elapsed<150.0 else 0.0)
	var d: Dictionary=budget.diagnostics()
	domain.advance(dt,d.overflow_m3-previous_spill)
	previous_spill=d.overflow_m3
	elapsed+=dt
	for i in range(wetness.size()):
		var depth: float=domain.water[i]/DOMAIN.AREA
		wetness[i]=maxf(wetness[i]*exp(-dt/150.0),smoothstep(0.001,0.018,depth))
	var external: Dictionary=domain.diagnostics()
	max_solid_volume=maxf(max_solid_volume,external.solid_volume_m3)
	peak_contact=maxi(peak_contact,external.contact_wet_cells)
	var error: float=d.volume_m3+external.stored_m3+external.infiltrated_m3+external.discharged_m3+d.outlet_m3-initial_storage-d.inlet_m3-d.rain_m3
	max_error=maxf(max_error,absf(error))

func _update_field() -> void:
	for z in range(DOMAIN.NZ):
		for x in range(DOMAIN.NX):
			var i := z*DOMAIN.NX+x
			field.set_pixel(x,z,Color(domain.water[i]/DOMAIN.AREA,wetness[i],domain.bed[i],-1.0 if domain.solid[i]!=0 else domain.contact[i]))
	if field_texture!=null:
		field_texture.update(field)

func _process(delta: float) -> void:
	if capture_mode or budget==null:
		return
	wave_clock+=delta
	surface_mat.set_shader_parameter("wave_time",wave_clock)
	accumulator+=minf(delta,0.1)*15.0
	var changed := false
	while accumulator>=0.5:
		_advance(0.5)
		accumulator-=0.5
		changed=true
	if changed:
		_update_field()

func _capture_sequence(directory: String) -> void:
	var stamps := {0:"seco",300:"cheia",720:"recuo",2400:"umidade"}
	var peak_wet := 0
	var retained := 0
	var valid := true
	for i in range(2401):
		if i>0:
			_advance(0.5)
		if stamps.has(i):
			_update_field()
			surface_mat.set_shader_parameter("wave_time",float(i)*0.05)
			var d: Dictionary=domain.diagnostics()
			peak_wet=maxi(peak_wet,d.wet_cells)
			var remembered := 0
			for j in range(wetness.size()):
				if domain.water[j]/DOMAIN.AREA<0.002 and wetness[j]>0.10:
					remembered+=1
			retained=maxi(retained,remembered)
			print("FLOOD STATE ",stamps[i]," wet_memory_cells=",remembered," ",d)
			if not directory.is_empty():
				for frame in range(5):
					await RenderingServer.frame_post_draw
				var err := get_viewport().get_texture().get_image().save_png(directory.path_join(("v27_" if obstacle_mode else "v27_control_")+str(stamps[i])+"_hd.png"))
				valid=valid and err==OK
	valid=valid and previous_spill>1.0 and max_error<0.000001 and peak_wet>30 and retained>0
	if obstacle_mode:
		valid=valid and max_solid_volume==0.0 and peak_contact>0 and domain.blocked_faces>0
	print("OBSTACLE CHECK solid_volume_m3=",max_solid_volume," peak_contact_cells=",peak_contact," blocked_faces=",domain.blocked_faces)
	print("FLOOD VISUAL CHECK ","PASS" if valid else "FAIL"," max_balance_error_m3=",max_error," peak_sample_wet_cells=",peak_wet," retained_wet_cells=",retained)
	get_tree().quit(0 if valid else 1)
