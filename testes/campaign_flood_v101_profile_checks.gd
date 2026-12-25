extends SceneTree
# Actual campaign scene, isolated credentials and disabled persistence.
var checks:=0
var failures:=0
var passed_labels: Array[String] = []
var failed_labels: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	(passed_labels if ok else failed_labels).append(label)
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var game=load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode=false
	game.credentials_path="res://output/validation/flood-v100-unused-credentials.json"
	game.automatic_persistence=false
	game.seed_override=812
	root.add_child(game)
	game.set_physics_process(false)
	for actor in game.survivors.values(): actor.set_physics_process(false)
	for actor in game.enemies: actor.set_physics_process(false)
	var stream=game.environment_stream
	var target:=Vector3(-1416,game.campaign.layout.height_at(Vector2(-1416,-936)),-936)
	game.campaign.players[game.local_identity].position=target
	game.player.position=target
	game.refresh_stream(true)
	# Frozen actors, same campaign method and location, water disabled.
	var dry_times: Array[float]=[]
	for i in 90:
		await physics_frame
		var stamp:=Time.get_ticks_usec()
		game._physics_process(1.0/60.0)
		dry_times.append(float(Time.get_ticks_usec()-stamp)/1000.0)
	print_stats("DRY campaign",dry_times)
	check(stream.enable_local_flood(Vector2(-1424,-944),Vector2i(32,32)),"campaign flood enabled")
	if stream.flood_grid==null: game.free(); quit(1); return
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	check(stream.start_local_storm(180.0,120.0,Vector2(3,-2)),"actual storm enabled")
	check(stream.enable_flood_contacts(),"actual contacts enabled")
	check(stream.configure_flood_reflections(true,game.scene_lighting.sun),"actual automatic planar enabled")
	grid.enable_sediments()
	for z in range(7,26):
		for x in range(7,26):
			var i:=z*32+x
			if grid.solid[i]==0:
				var depth:=maxf(0.0,0.56-grid.surface_bed(i))+0.025*float(26-x)
				grid.inject(i,depth*grid.AREA)
				grid.add_sediment(i,0.001)
	# A/B on the same frozen hydraulic state, no change in upload cadence.
	adapter.bulk_fields=false
	adapter.refresh_field()
	var expected: Array[PackedByteArray]=[adapter.field.get_data(),adapter.flow_image.get_data(),adapter.tracer_image.get_data(),adapter.soil_image.get_data()]
	adapter.bulk_fields=true
	adapter.refresh_field()
	var actual: Array[PackedByteArray]=[adapter.field.get_data(),adapter.flow_image.get_data(),adapter.tracer_image.get_data(),adapter.soil_image.get_data()]
	check(expected==actual,"all four field textures byte identical")
	var field_ab: Array[float]=[]
	for enabled in [false,true,false,true]:
		adapter.bulk_fields=enabled
		var samples: Array[float]=[]
		for i in 30:
			var stamp:=Time.get_ticks_usec()
			adapter.refresh_field()
			samples.append(float(Time.get_ticks_usec()-stamp)/1000.0)
		print_stats("FIELD AB bulk="+str(enabled),samples)
		field_ab.append(samples[15])
	adapter.bulk_fields=true
	var fx=adapter.contact_fx
	var mat: ShaderMaterial=adapter.water_mat
	check(mat.shader.code.contains("uniform bool rounded_step_foam"),"campaign uses V100")
	game.player.controlled_locally=false
	game.player.network_input={}
	game.player.set_physics_process(true)
	for i in 12: await physics_frame
	var start: Vector3=game.player.global_position
	var initial_elapsed: float=grid.storm_elapsed
	var started: int=fx.emitted
	var peak:=0
	var transported:=0
	var max_flow:=0.0
	var tick_times: Array[float]=[]
	var solver_times: Array[float]=[]
	var field_times: Array[float]=[]
	var contact_times: Array[float]=[]
	var remainder_times: Array[float]=[]
	grid.profile_weather=true
	adapter.profile_water=true
	game.player.network_input={"move":Vector2(0.7071,0.7071),"sprint":true}
	# Actual campaign physics method, driven explicitly at 60Hz after the
	# engine physics frame, to measure its wall time without changing logic.
	for i in 90:
		await physics_frame
		var prev: int=adapter.field_calls
		var t:=Time.get_ticks_usec()
		game._physics_process(1.0/60.0)
		tick_times.append(float(Time.get_ticks_usec()-t)/1000.0)
		var f: float=float(adapter.field_us)/1000.0 if adapter.field_calls!=prev else 0.0
		var sol: float=float(grid.last_weather_us)/1000.0
		var co: float=float(adapter.contact_us)/1000.0
		solver_times.append(sol)
		contact_times.append(co)
		if adapter.field_calls!=prev: field_times.append(f)
		remainder_times.append(maxf(0.0,tick_times.back()-f-sol-co))
		peak=maxi(peak,int(mat.get_shader_parameter("contact_count")))
		for e in fx.effects:
			if e.splash and Vector2(e.drift).length()>0.001: transported+=1
		var sample: Dictionary=grid.sample_contact(game.player.global_position)
		if not sample.is_empty(): max_flow=maxf(max_flow,Vector2(sample.flow).length())
	game.player.network_input={}
	game.player.set_physics_process(false)
	var distance: float=game.player.global_position.distance_to(start)
	var d: Dictionary=grid.diagnostics()
	print_stats("WET campaign",tick_times)
	print_stats("SOLVER every tick",solver_times)
	print_stats("FIELD only updates",field_times)
	print_stats("CONTACT",contact_times)
	print_stats("REST campaign",remainder_times)
	adapter.bulk_fields=false
	adapter.refresh_field()
	expected=[adapter.field.get_data(),adapter.flow_image.get_data(),adapter.tracer_image.get_data(),adapter.soil_image.get_data()]
	adapter.bulk_fields=true
	adapter.refresh_field()
	actual=[adapter.field.get_data(),adapter.flow_image.get_data(),adapter.tracer_image.get_data(),adapter.soil_image.get_data()]
	check(expected==actual,"all four evolving field textures byte identical")
	check(field_times.size()>0 and adapter.contact_calls==90,"profile samples collected")
	tick_times.sort()
	print("CAMPAIGN distance=",distance," events=",fx.emitted-started," peak=",peak," transported samples=",transported," flow=",max_flow," elapsed=",grid.storm_elapsed-initial_elapsed)
	print("CAMPAIGN physics method wall ms median=",tick_times[45]," p95=",tick_times[85]," max=",tick_times.back())
	check(distance>0.6,"player physically moves in campaign")
	check(fx.emitted-started>=1 and peak>=1,"campaign capsule contacts emit")
	check(grid.storm_elapsed>initial_elapsed+1.0 and max_flow>0.001,"hydraulic solver advances during gameplay")
	check(transported>0,"foam uses live solver current")
	check(absf(d.error_m3)<0.000001 and d.solid_m3==0.0,"live water budget conserved")
	check(absf(grid.sediment_budget().error_kg)<0.00000001,"live sediment budget conserved")
	check(game.campaign.players[game.local_identity].position.distance_to(game.player.position)<0.01,"campaign position synchronized")
	game.free()
	print("V101 PROFILE RESULT checks=",checks," failures=",failures)
	print("RESULT ", JSON.stringify({"passed":passed_labels, "failed":failed_labels}))
	quit(0 if failures==0 else 1)

func print_stats(label: String,values: Array[float]) -> void:
	if values.is_empty(): return
	var sum:=0.0
	for v in values: sum+=v
	values.sort()
	print("PROFILE ",label," n=",values.size()," mean=",sum/values.size()," median=",values[values.size()/2]," p95=",values[mini(values.size()-1,ceili(values.size()*0.95)-1)]," max=",values.back())
