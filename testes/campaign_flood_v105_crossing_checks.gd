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
	var target:=Vector3(-1410,game.campaign.layout.height_at(Vector2(-1410,-936)),-936)
	game.campaign.players[game.local_identity].position=target
	game.player.position=target
	game.refresh_stream(true)
	check(stream.enable_local_flood(Vector2(-1432,-948),Vector2i(96,48)),"campaign flood enabled")
	if stream.flood_grid==null: game.free(); quit(1); return
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	check(stream.start_local_storm(180.0,120.0,Vector2(3,-2)),"actual storm enabled")
	check(stream.enable_flood_contacts(),"actual contacts enabled")
	check(stream.configure_flood_reflections(true,game.scene_lighting.sun),"actual automatic planar enabled")
	grid.enable_sediments()
	for z in range(18,30):
		for x in range(36,70):
			var i:=z*96+x
			if grid.solid[i]==0:
				var depth:=maxf(0.0,0.56-grid.surface_bed(i))+0.005*float(70-x)
				grid.inject(i,depth*grid.AREA)
				grid.add_sediment(i,0.001)
	adapter.refresh_field()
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
	var initial_key: Vector2i=grid.layout.chunk_key(Vector2(start.x,start.z))
	var crossed:=false
	var keys: Array=adapter.chunks.keys()
	var base_count: int=adapter.base_builds
	var crossings:=0
	var previous_key:=initial_key
	var initial_rain: int=adapter.rain_builds
	game.player.network_input={"move":Vector2(0.7071,0.7071),"sprint":true}
	# Actual campaign physics method, driven explicitly at 60Hz after the
	# engine physics frame, to measure its wall time without changing logic.
	for i in 90:
		await physics_frame
		var t:=Time.get_ticks_usec()
		game._physics_process(1.0/60.0)
		tick_times.append(float(Time.get_ticks_usec()-t)/1000.0)
		var key: Vector2i=grid.layout.chunk_key(Vector2(game.player.position.x,game.player.position.z))
		if key!=previous_key:
			crossed=true
			crossings+=1
			previous_key=key
			game.refresh_stream()
		peak=maxi(peak,int(mat.get_shader_parameter("contact_count")))
		for e in fx.effects:
			if e.splash and Vector2(e.drift).length()>0.001: transported+=1
		var sample: Dictionary=grid.sample_contact(game.player.global_position)
		if not sample.is_empty(): max_flow=maxf(max_flow,Vector2(sample.flow).length())
	game.player.network_input={}
	game.player.set_physics_process(false)
	var distance: float=game.player.global_position.distance_to(start)
	var d: Dictionary=grid.diagnostics()
	tick_times.sort()
	print("CAMPAIGN distance=",distance," events=",fx.emitted-started," peak=",peak," transported samples=",transported," flow=",max_flow," elapsed=",grid.storm_elapsed-initial_elapsed)
	print("CAMPAIGN physics method wall ms median=",tick_times[45]," p95=",tick_times[85]," max=",tick_times.back())
	print("CROSS start=",initial_key," end=",previous_key," crossings=",crossings," base builds=",adapter.base_builds-base_count," rain builds=",adapter.rain_builds-initial_rain," start=",start," end=",game.player.global_position)
	check(crossed and distance>2.0,"player physically crosses chunk boundary")
	check(adapter.chunks.size()==2 and adapter.base_builds==base_count,"resident water meshes retained across boundary")
	check(fx.emitted-started>=1 and peak>=1,"campaign capsule contacts emit")
	check(grid.storm_elapsed>initial_elapsed+1.0 and max_flow>0.001,"hydraulic solver advances during gameplay")
	check(transported>0,"foam uses live solver current")
	check(absf(d.error_m3)<0.000001 and d.solid_m3==0.0,"live water budget conserved")
	check(absf(grid.sediment_budget().error_kg)<0.00000001,"live sediment budget conserved")
	check(game.campaign.players[game.local_identity].position.distance_to(game.player.position)<0.01,"campaign position synchronized")
	game.free()
	print("V105 CROSSING RESULT checks=",checks," failures=",failures)
	print("RESULT ", JSON.stringify({"passed":passed_labels, "failed":failed_labels}))
	quit(0 if failures==0 else 1)
