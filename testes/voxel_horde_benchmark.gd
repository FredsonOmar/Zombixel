extends Node3D
## Isolated graphical workload; never enters the campaign or touches saves.
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
const CrowdBatch = preload("res://testes/voxel_crowd_batch.gd")
const KINDS := ["walker","runner","crawler","special"]
var authoritative := false
var actors: Node3D
var camera: Camera3D
var sun: DirectionalLight3D
var modes: Array[String] = ["animated_shadows"]
var profile_poses := false
var profile_probes := false
const MODES := ["animated_shadows","frozen_shadows","animated_no_shadows","frozen_no_shadows","animation_only"]
var warmup_frames := 60
var sample_frames := 180
var all_visible := false
var smoke := false
var capture_dir := ""
var counts: Array[int] = [50,100,200,500]

func simulation_paused() -> bool:
	return true

func condition_index() -> int:
	return 0

func _ready() -> void:
	call_deferred("_run")

func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--warmup="):
			warmup_frames = clampi(int(arg.get_slice("=",1)),10,600)
		elif arg.begins_with("--samples="):
			sample_frames = clampi(int(arg.get_slice("=",1)),10,1200)
		elif arg.begins_with("--count="):
			counts.assign([clampi(int(arg.get_slice("=",1)),1,500)])
		elif arg=="--diagnose":
			modes.assign(MODES)
		elif arg=="--compare-budget":
			modes.assign(["animated_unbudgeted_shadows","animated_shadows"])
		elif arg=="--compare-dense":
			modes.assign(["animated_previous_shadows","animated_dense_unsmoothed_shadows","animated_shadows"])
		elif arg=="--compare-crowd":
			modes.assign(["animated_no_crowd_shadows","animated_shadows"])
		elif arg=="--compare-batches":
			modes.assign(["animated_shadows","animated_batched_shadows"])
		elif arg=="--compare-batches-balanced":
			modes.assign(["animated_shadows","animated_batched_shadows","animated_batched_shadows","animated_shadows"])
		elif arg=="--compare-spatial-batches":
			modes.assign(["animated_shadows","animated_spatial_batched_shadows","animated_spatial_batched_shadows","animated_shadows"])
		elif arg=="--compare-vat":
			modes.assign(["animated_shadows","animated_vat_shadows","animated_vat_shadows","animated_shadows"])
		elif arg=="--compare-vat-bulk":
			modes.assign(["animated_vat_shadows","animated_vat_bulk_shadows","animated_vat_bulk_shadows","animated_vat_shadows"])
		elif arg=="--compare-vat-spatial":
			modes.assign(["animated_shadows","animated_vat_bulk_shadows","animated_vat_spatial_shadows","animated_vat_spatial_shadows","animated_vat_bulk_shadows","animated_shadows"])
		elif arg=="--compare-proxy-camera":
			modes.assign(["animated_proxy_uncached_shadows","animated_shadows","animated_shadows","animated_proxy_uncached_shadows"])
		elif arg=="--profile-poses":
			profile_poses = true
		elif arg=="--profile-probes":
			profile_probes = true
		elif arg=="--all-visible":
			all_visible = true
		elif arg=="--smoke":
			smoke = true
			warmup_frames = 10
			sample_frames = 10
		elif arg.begins_with("--capture-dir="):
			capture_dir = arg.substr(14)
	if DisplayServer.get_name()=="headless" and not smoke:
		push_error("Graphical benchmark requires a display. Use --smoke only for headless validation.")
		get_tree().quit(1)
		return
	Engine.max_fps = 0
	if not smoke:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_build_stage()
	print("HORDE CONFIG ",JSON.stringify({"renderer":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"viewport":str(get_viewport().get_visible_rect().size),"all_visible":all_visible,"warmup":warmup_frames,"samples":sample_frames,"smoke":smoke}))
	var results: Array = []
	for count in counts:
		var rows: Array = await _measure(count)
		for row: Dictionary in rows:
			results.append(row)
			print("HORDE SAMPLE ",JSON.stringify(row))
			if row.has("error"):
				get_tree().quit(1)
				return
	print("HORDE RESULT ",JSON.stringify({"samples":results.size(),"smoke":smoke,"results":results}))
	get_tree().quit(0)

func _build_stage() -> void:
	actors = Node3D.new()
	actors.name = "Actors"
	add_child(actors)
	var floor_body := StaticBody3D.new()
	add_child(floor_body)
	floor_body.position.y = -0.1
	var floor_shape := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(80,0.2,80)
	floor_shape.shape = shape
	floor_body.add_child(floor_shape)
	var floor_mesh := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = shape.size
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#626b58")
	material.roughness = 0.94
	mesh.material = material
	floor_mesh.mesh = mesh
	floor_body.add_child(floor_mesh)
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#202930")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#d6e2ed")
	env.ambient_light_energy = 0.45
	environment.environment = env
	add_child(environment)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48,-35,0)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 12.0
	camera.position = Vector3(19,21,19)
	add_child(camera)
	camera.look_at(Vector3.ZERO)
	camera.current = true

func _measure(count: int) -> Array:
	for child in actors.get_children():
		actors.remove_child(child)
		child.queue_free()
	await get_tree().process_frame
	var positions: Array[Vector3] = []
	var width := ceili(sqrt(float(count)))
	for x in range(width):
		for z in range(width):
			positions.append(Vector3((float(x)-(width-1)*0.5)*1.25,0,(float(z)-(width-1)*0.5)*1.25))
	positions.sort_custom(func(a:Vector3,b:Vector3)->bool: return a.length_squared()<b.length_squared())
	camera.size = float(width)*1.25*1.8+4.0 if all_visible else 12.0
	var start_spawn := Time.get_ticks_usec()
	for i in range(count):
		var enemy := Actor.new()
		enemy.actor_kind = "infected"
		enemy.is_player = false
		enemy.infected_type = KINDS[i%4]
		enemy.set_meta("id","benchmark-"+str(i))
		enemy.position = positions[i]
		actors.add_child(enemy)
		enemy.set_physics_process(false)
		enemy.velocity = Vector3.ZERO
		enemy.sprite.play("walk_south")
		enemy.sprite.set_frame_and_progress(i%6,0.0)
	var spawn_ms := float(Time.get_ticks_usec()-start_spawn)/1000.0
	var rows: Array = []
	if profile_probes:
		# Same scene and actors; both runs use the reusable ray parameters.
		rows.append(await _profile_pose_stages(count,false))
		rows.append(await _profile_pose_stages(count,true))
		return rows
	if profile_poses:
		rows.append(await _profile_pose_stages(count,true))
		return rows
	for mode in modes:
		var row: Dictionary = await _measure_mode(count,mode,spawn_ms)
		rows.append(row)
		if row.has("error"):
			break
	return rows

# One explicit update per actor per sample inside physics_frame; avoids the
# frame-rate feedback loop in which slow frames trigger catch-up physics ticks.
func _profile_pose_stages(count: int,reuse_root: bool) -> Dictionary:
	var rigs: Array[Node3D] = []
	for enemy in actors.get_children():
		enemy.voxel_visual.set_physics_process(false)
		enemy.sprite.pause()
		rigs.append(enemy.voxel_visual)
	var totals := [0,0,0]
	var max_total := 0
	var rays := 0
	var reused := 0
	for tick in range(warmup_frames+sample_frames):
		await get_tree().physics_frame
		if tick==warmup_frames:
			for rig in rigs:
				rig.terrain_ray_count = 0
				rig.terrain_ray_reuse = 0
		var start := Time.get_ticks_usec()
		for rig in rigs:
			if reuse_root:
				rig._begin_contact_probes()
			rig._sample_terrain_preview("walk",0.0,1.0/60.0,false,0)
		var preview_end := Time.get_ticks_usec()
		for rig in rigs:
			rig.apply_infected_pose("walk",fposmod(float(tick)/60.0,1.0),0.0,1.0/60.0,false,"idle",float(tick)/60.0)
		var pose_end := Time.get_ticks_usec()
		for rig in rigs:
			rig._update_infected_contact(1.0/60.0,"walk",false)
			if reuse_root:
				rig._end_contact_probes()
		var contact_end := Time.get_ticks_usec()
		if tick>=warmup_frames:
			totals[0] += preview_end-start
			totals[1] += pose_end-preview_end
			totals[2] += contact_end-pose_end
			max_total = maxi(max_total,contact_end-start)
	for rig in rigs:
		rays += rig.terrain_ray_count
		reused += rig.terrain_ray_reuse
	var divisor := float(sample_frames)*1000.0
	return {"mode":"pose_stage_profile","reuse_root":reuse_root,"count":count,"samples":sample_frames,"preview_ms":totals[0]/divisor,"pose_ms":totals[1]/divisor,"contact_ms":totals[2]/divisor,"total_ms":(totals[0]+totals[1]+totals[2])/divisor,"max_ms":max_total/1000.0,"terrain_rays":rays,"reused_rays":reused}

func _measure_mode(count: int,mode: String,spawn_ms: float) -> Dictionary:
	var animated := mode.begins_with("animated") or mode=="animation_only"
	var shadows := mode.ends_with("_shadows") and not mode.ends_with("_no_shadows")
	var visible_meshes := mode!="animation_only"
	sun.shadow_enabled = shadows
	for enemy in actors.get_children():
		enemy.voxel_visual.visible = visible_meshes
		enemy.voxel_visual.animation_budget_enabled = mode!="animated_unbudgeted_shadows"
		enemy.voxel_visual.dense_budget_enabled = mode!="animated_previous_shadows"
		enemy.voxel_visual.budget_smoothing_enabled = mode!="animated_dense_unsmoothed_shadows"
		enemy.voxel_visual.crowd_fast_path_enabled = mode!="animated_proxy_uncached_shadows"
		enemy.voxel_visual.crowd_enabled = mode not in ["animated_no_crowd_shadows","animated_previous_shadows","animated_dense_unsmoothed_shadows"]
		enemy.voxel_visual.set_physics_process(animated)
		if animated:
			enemy.sprite.play("walk_south")
		else:
			enemy.sprite.pause()
	# Experimental only: do not register the manager in the campaign.
	var batch_manager: Node3D
	if mode in ["animated_batched_shadows","animated_spatial_batched_shadows","animated_vat_shadows","animated_vat_bulk_shadows","animated_vat_spatial_shadows"]:
		batch_manager = CrowdBatch.new()
		batch_manager.actors = actors
		batch_manager.vat_enabled = mode in ["animated_vat_shadows","animated_vat_bulk_shadows","animated_vat_spatial_shadows"]
		batch_manager.vat_bulk = mode in ["animated_vat_bulk_shadows","animated_vat_spatial_shadows"]
		if mode=="animated_vat_spatial_shadows":
			batch_manager.cell_size = 12.0
			batch_manager.min_batch_size = 2
		if mode=="animated_spatial_batched_shadows":
			batch_manager.cell_size = 8.0
			batch_manager.min_batch_size = 3
		add_child(batch_manager)
	for frame in range(warmup_frames):
		await get_tree().process_frame
	var batch_sync_start: int = batch_manager.sync_count if is_instance_valid(batch_manager) else 0
	var batch_usec_start: int = batch_manager.sync_usec if is_instance_valid(batch_manager) else 0
	var batch_write_start: int = batch_manager.transform_writes if is_instance_valid(batch_manager) else 0
	var batch_skip_start: int = batch_manager.skipped_transform_writes if is_instance_valid(batch_manager) else 0
	var timings: Array[float] = []
	var draws := 0.0
	var primitives := 0.0
	var objects := 0.0
	var physics_ms := 0.0
	var process_ms := 0.0
	var first_physics := Engine.get_physics_frames()
	var pose_start := 0
	var smooth_start := 0
	var crowd_start := 0
	var mesh_swap_start := 0
	var camera_reuse_start := 0
	var upload_start: int = batch_manager.buffer_uploads if is_instance_valid(batch_manager) else 0
	var bytes_start: int = batch_manager.buffer_bytes if is_instance_valid(batch_manager) else 0
	for enemy in actors.get_children():
		pose_start += int(enemy.voxel_visual.body_pose_updates)
		smooth_start += int(enemy.voxel_visual.smoothing_updates)
		crowd_start += int(enemy.voxel_visual.crowd_pose_updates)
		mesh_swap_start += int(enemy.voxel_visual.crowd_mesh_swaps)
		camera_reuse_start += int(enemy.voxel_visual.crowd_camera_reuses)
	var last := Time.get_ticks_usec()
	for frame in range(sample_frames):
		await get_tree().process_frame
		if not smoke:
			await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		timings.append(float(now-last)/1000.0)
		last = now
		if not smoke:
			draws += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			primitives += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
			objects += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)
			physics_ms += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)*1000.0
			process_ms += Performance.get_monitor(Performance.TIME_PROCESS)*1000.0
	var tiers := [0,0,0]
	var pose_end := 0
	var smooth_end := 0
	var crowd_end := 0
	var mesh_swap_end := 0
	var camera_reuse_end := 0
	var crowd_count := 0
	var budget_histogram := {}
	for enemy in actors.get_children():
		if not is_instance_valid(enemy.voxel_visual):
			return {"error":"missing infected visual","count":count}
		tiers[enemy.voxel_visual.animation_lod] += 1
		pose_end += int(enemy.voxel_visual.body_pose_updates)
		smooth_end += int(enemy.voxel_visual.smoothing_updates)
		crowd_end += int(enemy.voxel_visual.crowd_pose_updates)
		mesh_swap_end += int(enemy.voxel_visual.crowd_mesh_swaps)
		camera_reuse_end += int(enemy.voxel_visual.crowd_camera_reuses)
		crowd_count += int(enemy.voxel_visual.crowd_active)
		var key := str(enemy.voxel_visual.budget_interval)
		budget_histogram[key] = int(budget_histogram.get(key,0))+1
	if all_visible and tiers[0]!=count:
		return {"error":"all-visible framing failed","count":count,"tiers":tiers}
	var result := {"count":count,"mode":mode,"spawn_ms":spawn_ms,"tiers":tiers,"physics_ticks":Engine.get_physics_frames()-first_physics,"body_pose_updates":pose_end-pose_start,"smoothing_updates":smooth_end-smooth_start,"crowd_actors":crowd_count,"crowd_pose_changes":crowd_end-crowd_start,"crowd_mesh_swaps":mesh_swap_end-mesh_swap_start,"crowd_camera_reuses":camera_reuse_end-camera_reuse_start,"budget_intervals":budget_histogram}
	if is_instance_valid(batch_manager):
		batch_manager.sync()
		var syncs: int = batch_manager.sync_count-batch_sync_start
		result.merge({"batched_actors":batch_manager.batched_actors,"multimesh_batches":batch_manager.batch_count,"singleton_proxies":batch_manager.singleton_count,"batch_syncs":syncs,"batch_sync_mean_ms":float(batch_manager.sync_usec-batch_usec_start)/maxi(syncs,1)/1000.0,"batch_transform_writes":batch_manager.transform_writes-batch_write_start,"batch_transform_skips":batch_manager.skipped_transform_writes-batch_skip_start,"vat_variants":batch_manager.vat_cache.size(),"vat_phase_writes":batch_manager.phase_writes,"buffer_uploads":batch_manager.buffer_uploads-upload_start,"buffer_bytes":batch_manager.buffer_bytes-bytes_start})
		if int(batch_manager.batched_actors)+int(batch_manager.singleton_count)!=crowd_count or int(batch_manager.batch_count)*2>int(batch_manager.batched_actors):
			batch_manager.release()
			batch_manager.queue_free()
			return {"error":"crowd batch accounting mismatch","count":count}
	if not smoke:
		timings.sort()
		var mean := 0.0
		for ms in timings:
			mean += ms
		mean /= timings.size()
		result.merge({"mean_ms":mean,"p50_ms":timings[int(floor((timings.size()-1)*0.5))],"p95_ms":timings[int(floor((timings.size()-1)*0.95))],"fps":1000.0/maxf(mean,0.001),"draw_calls":draws/sample_frames,"primitives":primitives/sample_frames,"objects":objects/sample_frames})
		result.merge({"physics_monitor_ms":physics_ms/sample_frames,"process_monitor_ms":process_ms/sample_frames})
		if draws<=0.0 or primitives<=0.0:
			return {"error":"renderer counters are zero","count":count}
		if not capture_dir.is_empty():
			var path := capture_dir.path_join("horde_"+str(count)+"_"+mode+".png")
			var err := get_viewport().get_texture().get_image().save_png(path)
			if err!=OK:
				return {"error":"capture failed: "+str(err),"path":path}
			result["capture"] = path
	if is_instance_valid(batch_manager):
		batch_manager.release()
		batch_manager.queue_free()
	return result
