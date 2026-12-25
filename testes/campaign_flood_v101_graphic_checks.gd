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
	game.player.network_input={"move":Vector2(0.7071,0.7071),"sprint":true}
	# Actual campaign physics method, driven explicitly at 60Hz after the
	# engine physics frame, to measure its wall time without changing logic.
	for i in 90:
		await physics_frame
		var t:=Time.get_ticks_usec()
		game._physics_process(1.0/60.0)
		tick_times.append(float(Time.get_ticks_usec()-t)/1000.0)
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
	check(distance>0.6,"player physically moves in campaign")
	check(fx.emitted-started>=1 and peak>=1,"campaign capsule contacts emit")
	check(grid.storm_elapsed>initial_elapsed+1.0 and max_flow>0.001,"hydraulic solver advances during gameplay")
	check(transported>0,"foam uses live solver current")
	check(absf(d.error_m3)<0.000001 and d.solid_m3==0.0,"live water budget conserved")
	check(absf(grid.sediment_budget().error_kg)<0.00000001,"live sediment budget conserved")
	check(game.campaign.players[game.local_identity].position.distance_to(game.player.position)<0.01,"campaign position synchronized")
	var args:=OS.get_cmdline_user_args()
	if not args.is_empty():
		adapter.set_process(false)
		game.player.sprite.pause()
		root.use_taa=false
		adapter.bulk_fields=false
		adapter.refresh_field()
		for i in 5: await RenderingServer.frame_post_draw
		var old:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v101_campaign_before.png"))==OK,"full campaign legacy field capture")
		adapter.bulk_fields=true
		adapter.refresh_field()
		for i in 5: await RenderingServer.frame_post_draw
		var fresh:=root.get_texture().get_image()
		check(fresh.save_png(args[0].path_join("v101_campaign_after.png"))==OK,"full campaign bulk field capture")
		var changed:=0
		for y in range(0,fresh.get_height(),2):
			for x in range(0,fresh.get_width(),2):
				var p:=old.get_pixel(x,y)
				var q:=fresh.get_pixel(x,y)
				if maxf(absf(p.r-q.r),maxf(absf(p.g-q.g),absf(p.b-q.b)))>0.015: changed+=1
		print("CAMPAIGN frozen comparison samples changed ",changed)
		# Full campaign still contains animated materials outside water.
	game.free()
	print("V101 GRAPHIC RESULT checks=",checks," failures=",failures)
	print("RESULT ", JSON.stringify({"passed":passed_labels, "failed":failed_labels}))
	quit(0 if failures==0 else 1)
