extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _shrubs(_chunk: Node3D,_key: Vector2i) -> void: pass
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func median(samples: Array) -> float:
	samples.sort()
	return (float(samples[samples.size()/2-1])+float(samples[samples.size()/2]))*0.5
func snapshot(a: Node3D) -> Array:
	var bounds: Array=[]
	for key in a.chunks: bounds.append(a.chunks[key].get_node("FloodSurface").custom_aabb)
	return [a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data(),bounds,a.rain_instance_count(),a.residual_drip_instance_count()]
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var at: Vector2=fixture[0]
		var dims: Vector2i=fixture[1]
		var label:=str(dims)
		var center:=at+Vector2(dims)*0.25
		var focus:=Vector3(center.x,layout.height_at(center),center.y)
		var stream:=TestStream.new()
		stream.layout=layout
		root.add_child(stream)
		stream.refresh(focus)
		check(stream.enable_local_flood(at,dims),"resident window "+label)
		var g=stream.flood_grid
		var a=stream.flood_renderer
		a.set_process(false)
		g.contact_enabled=true
		g.enable_soil_weather()
		g.enable_canopy_weather()
		g.enable_sediments()
		g.advance_weather(0.1)
		a.refresh_field()
		var dry: Dictionary=g.export_state()
		var dry_flow: PackedVector2Array=g.flow.duplicate()
		var cell: int=g.solid.find(0)
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=24.0
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_energy=0.8
		cam.environment=env
		root.use_taa=false
		a.profile_water=true
		a.profile_refresh_phases=true
		var graphics:=DisplayServer.get_name()!="headless"
		var deposit_state: Dictionary={}
		for phase in ["dry","deposit","changing","wet"]:
			if phase=="deposit":
				for i in range(0,g.water.size(),13):
					if g.solid[i]==0: g.add_sediment(i,0.01)
			if phase=="wet":
				g.set_rainfall(500.0)
				for i in g.water.size():
					if g.solid[i]==0:
						g.inject(i,0.015+0.008*(i%7))
						if i%3==0: g.add_sediment(i,0.004)
				g.advance_weather(0.1)
			var initial: Dictionary=g.export_state()
			if phase=="deposit": deposit_state=initial.duplicate(true)
			var initial_flow: PackedVector2Array=g.flow.duplicate()
			var cycles: Array=[[],[]]
			var packs: Array=[[],[]]
			var uploads: Array=[0,0]
			var skips: Array=[0,0]
			var reference: Array=[]
			var exact:=true
			for mode in [0,1,1,0]:
				check(g.restore_state(initial),"restore "+label+" "+phase)
				g.flow=initial_flow.duplicate()
				a.fast_dry_deposit_reuse=mode==1
				a.refresh_field()
				var before: int=a.dry_deposit_skips
				for j in 16:
					if phase=="changing": g.add_sediment(cell,0.001)
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					a.refresh_field()
					cycles[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					packs[mode].append(a.refresh_pack_us/1000.0)
					uploads[mode]+=a.packed_upload_calls
					var current:=snapshot(a)+[g.export_state(),g.flow.to_byte_array()]
					if reference.size()<=j: reference.append(current)
					else: exact=exact and current==reference[j]
					if graphics: await RenderingServer.frame_post_draw
				skips[mode]+=a.dry_deposit_skips-before
			check(exact,"paired fields/state exact "+label+" "+phase)
			if phase=="deposit":
				check(skips==[0,32] and uploads[0]-uploads[1]==32,"deposit uploads skipped "+label+" "+phase)
			else: check(skips==[0,0] and uploads[0]==uploads[1],"active fields not skipped "+label)
			print("BENCH ",label," ",phase," cycle=",median(cycles[0]),"/",median(cycles[1])," pack=",median(packs[0]),"/",median(packs[1])," uploads=",uploads," skips=",skips)
		check(g.restore_state(deposit_state),"restore dry deposit "+label)
		g.flow=dry_flow.duplicate()
		a.fast_dry_deposit_reuse=true
		a.refresh_field()
		a.refresh_field()
		var resident_keys: Array=a.chunks.keys()
		var state_before: Array=snapshot(a)
		a.set_resident([])
		a.refresh_field()
		a.set_resident(resident_keys)
		a.refresh_field()
		check(a.field.get_data()==state_before[0] and a.flow_image.get_data()==state_before[1] and a.tracer_image.get_data()==state_before[2] and a.soil_image.get_data()==state_before[3] and a.rain_instance_count()==0,"dry residency reload exact "+label)
		var exact:=true
		# Explicitly exercise the first publication after wet and empty fields.
		for transition in ["changed","mobile","wet","restore","empty","restore","legacy","profile","v120","disable","reenable"]:
			a.fast_dry_deposit_reuse=true
			a.refresh_field()
			match transition:
				"changed": g.add_sediment(cell,0.005)
				"mobile": g.suspended[cell]=0.001; g.foam_mass[cell]=0.002
				"wet": g.inject(cell,0.2); g.wetness[cell]=0.5
				"restore":
					check(g.restore_state(deposit_state),"restore deposit "+label)
					g.flow=dry_flow.duplicate()
				"empty":
					check(g.restore_state(dry),"restore empty "+label)
					g.flow=dry_flow.duplicate()
				"legacy":
					a.bulk_fields=false
					a.refresh_field()
					a.bulk_fields=true
				"profile":
					a.profile_tracer_pack=true
					a.refresh_field()
					a.profile_tracer_pack=false
				"v120":
					a.fast_deposit_pack=true
					a.refresh_field()
					a.fast_deposit_pack=false
				"disable": g.sediment_enabled=false
				"reenable": g.sediment_enabled=true
			var start:=Time.get_ticks_usec()
			a.refresh_field()
			print("TRANSITION ",label," ",transition," pack=",a.refresh_pack_us/1000.0," refresh=",float(Time.get_ticks_usec()-start)/1000.0)
			var current:=snapshot(a)
			if graphics:
				await RenderingServer.frame_post_draw
				exact=exact and a.tracer_texture.get_image().get_data()==current[2]
			a.fast_dry_deposit_reuse=false
			a.refresh_field()
			exact=exact and current==snapshot(a)
		check(exact,"deposit transitions exact "+label)
		# Compare the cached path with an uncached pack after each mutation.
		for probe in ["deposit","soil","flow","wetness","water","dry","bed","solid","terrain","legacy","static","disable","reenable"]:
			a.fast_dry_deposit_reuse=true
			a.refresh_field()
			match probe:
				"deposit": g.add_sediment(cell,0.002)
				"soil": g.soil_capacity[cell]=0.005; g.soil_water[cell]=0.001
				"flow": g.flow[cell]=Vector2(0.1,-0.2)
				"wetness": g.wetness[cell]=0.3
				"water": g.inject(cell,0.3)
				"dry":
					check(g.restore_state(dry),"restore original dry "+label)
					g.flow=dry_flow.duplicate()
				"bed": g.natural_bed[cell]+=0.125
				"solid": g.solid[cell]=1-g.solid[cell]
				"terrain": g.natural_weather=not g.natural_weather
				"legacy":
					a.bulk_fields=false
					a.refresh_field()
					a.bulk_fields=true
				"static":
					a.fast_static_pack=false
					a.refresh_field()
					a.fast_static_pack=true
				"disable": g.contact_enabled=false; g.sediment_enabled=false
				"reenable": g.contact_enabled=true; g.sediment_enabled=true
			a.fast_dry_deposit_reuse=true
			a.refresh_field()
			a.refresh_field()
			var current:=snapshot(a)
			if graphics:
				await RenderingServer.frame_post_draw
				exact=exact and a.texture.get_image().get_data()==current[0] and a.flow_texture.get_image().get_data()==current[1] and a.tracer_texture.get_image().get_data()==current[2] and a.soil_texture.get_image().get_data()==current[3]
			a.fast_dry_deposit_reuse=false
			a.refresh_field()
			exact=exact and current==snapshot(a)
		check(exact,"all mutation and fallback fields exact "+label)
		if graphics:
			await RenderingServer.frame_post_draw
			check(a.texture.get_image().get_data()==a.field.get_data() and a.flow_texture.get_image().get_data()==a.flow_image.get_data() and a.tracer_texture.get_image().get_data()==a.tracer_image.get_data() and a.soil_texture.get_image().get_data()==a.soil_image.get_data(),"GPU readback exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V136 DRY DEPOSIT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
