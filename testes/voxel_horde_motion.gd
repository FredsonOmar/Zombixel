extends "res://testes/voxel_horde_benchmark.gd"
## Fixed-tick scripted movement and combat presentation on a sloped collider.
## No campaign simulation, network or saves. Actor AI remains disabled.
const SLOPE := 0.12
var moving_actors: Array = []
var origins: Array[Vector3] = []
var prior_proxy: Array[bool] = []
var prior_urgent: Array[bool] = []
var tick := 0
var running := false
var errors: Array[String] = []
var checks := 0
var promotions := 0
var demotions := 0
var urgent_promotions := 0
var urgent_checks := 0
var min_proxies := 500
var max_proxies := 0
var moved_distance := 0.0
var max_slope_error := 0.0
var movement_ticks := 0
var audit_usec := 0
var drive_usec := 0
var audit_enabled := true
var park_body := true
var profile_motion := false
var motion_shadows := true
var heading_budget := true
var motion_vat := false
var fast_vat := false
var cached_clearance := true
var shared_ranking := true
var fast_preparation := false
var combined_proxy := false
var ground_proxy := false
var ground_pruned := true
var ground_reuse := true
var slide_motion := false
var ground_physics := true
var ground_edge_guard := false
var ground_box := true
var ground_box_cache := false
var physical_floor_ticks := 0
var demotion_ground_error := 0.0
var demotion_ground_max := 0.0
var demotion_ground_count := 0
var motion_batch: Node3D
var render_audits := 0
var render_batched_sum := 0
var render_batches_sum := 0
var render_draws := 0.0
var render_primitives := 0.0
var render_samples := 0

func _ready() -> void:
	counts.assign([500])
	warmup_frames = 30
	sample_frames = 240
	audit_enabled = not OS.get_cmdline_user_args().has("--motion-no-audit")
	park_body = not OS.get_cmdline_user_args().has("--motion-no-park")
	profile_motion = OS.get_cmdline_user_args().has("--motion-profile")
	motion_shadows = not OS.get_cmdline_user_args().has("--motion-no-shadows")
	heading_budget = not OS.get_cmdline_user_args().has("--motion-no-heading-budget")
	cached_clearance = not OS.get_cmdline_user_args().has("--motion-no-clearance-cache")
	shared_ranking = not OS.get_cmdline_user_args().has("--motion-no-shared-ranking")
	fast_preparation = OS.get_cmdline_user_args().has("--motion-fast-preparation")
	combined_proxy = OS.get_cmdline_user_args().has("--motion-combined-proxy")
	ground_proxy = OS.get_cmdline_user_args().has("--motion-ground-proxy")
	ground_pruned = not OS.get_cmdline_user_args().has("--motion-ground-all-points")
	ground_reuse = not OS.get_cmdline_user_args().has("--motion-ground-no-reuse")
	slide_motion = OS.get_cmdline_user_args().has("--motion-slide")
	ground_physics = not OS.get_cmdline_user_args().has("--motion-ground-no-physics")
	ground_edge_guard = OS.get_cmdline_user_args().has("--motion-ground-edge-guard")
	ground_box = not OS.get_cmdline_user_args().has("--motion-ground-no-box")
	ground_box_cache = OS.get_cmdline_user_args().has("--motion-ground-box-cache")
	fast_vat = OS.get_cmdline_user_args().has("--motion-vat-fast")
	motion_vat = fast_vat or OS.get_cmdline_user_args().has("--motion-vat")
	process_physics_priority = -100
	set_physics_process(false)
	super._ready()

func _build_stage() -> void:
	super._build_stage()
	for child in get_children():
		if child is StaticBody3D:
			# This isolated test ramp has no obstacles on its top face.
			child.set_meta(&"visual_clear_top",true)
			child.rotation.z = atan(SLOPE)
			child.position.y = -0.1/cos(child.rotation.z)
			break

func record(ok: bool,description: String) -> void:
	checks += 1
	if not ok and errors.size()<16:
		errors.append(description)

func _validate_previous() -> void:
	var proxy_count := 0
	for i in range(moving_actors.size()):
		var enemy = moving_actors[i]
		var rig = enemy.voxel_visual
		var compact: bool = rig.crowd_active
		if compact:
			proxy_count += 1
			# A physics tick may precede the next batch synchronization.
			# Check exclusive ownership, then audit actual batches after drawing.
			record(is_instance_valid(rig.crowd_proxy) and (rig.crowd_proxy.visible or (motion_vat and rig.crowd_external_pose)) and not rig.body.visible,"compact visibility "+str(i))
		else:
			record(rig.body.visible and (not is_instance_valid(rig.crowd_proxy) or not rig.crowd_proxy.visible),"full visibility "+str(i))
		if rig.combat_recovery_remaining>0.00001:
			record(not compact,"combat recovery prematurely compact "+str(i)+" tick "+str(tick))
		if prior_urgent[i]:
			urgent_checks += 1
			record(not compact,"urgent actor remained compact "+str(i)+" tick "+str(tick))
		if tick>1:
			if prior_proxy[i] and not compact:
				promotions += 1
				if prior_urgent[i]:
					urgent_promotions += 1
			elif not prior_proxy[i] and compact:
				demotions += 1
				# Independent vertex audit on the known physical ramp.
				var normal := Vector3(-SLOPE,1,0).normalized()
				var mesh: ArrayMesh = rig._crowd_mesh(rig.crowd_frame)
				var vertices: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				var minimum := INF
				for vertex in vertices:
					minimum = minf(minimum,normal.dot(rig.crowd_proxy.to_global(vertex)-enemy.global_position))
				var error := absf(minimum-0.003*normal.dot(rig.global_basis.y))
				demotion_ground_error += error
				demotion_ground_max = maxf(demotion_ground_max,error)
				demotion_ground_count += 1
		prior_proxy[i] = compact
		var p: Vector3 = enemy.position
		max_slope_error = maxf(max_slope_error,absf(p.y-p.x*SLOPE))
	min_proxies = mini(min_proxies,proxy_count)
	max_proxies = maxi(max_proxies,proxy_count)

func _audit_rendered_batches() -> void:
	var grouped: Dictionary = {}
	for proxy in motion_batch.suppressed:
		if not is_instance_valid(proxy):
			record(false,"invalid suppressed proxy")
			continue
		var rig = proxy.get_parent()
		var id: int = proxy.get_instance_id()
		record(not grouped.has(id) and rig.crowd_active and rig.crowd_external_pose and not proxy.visible and not rig.body.visible,"batched proxy ownership "+str(id))
		grouped[id] = true
	var active := 0
	for enemy in moving_actors:
		var rig = enemy.voxel_visual
		if rig.crowd_active:
			active += 1
			var proxy: MeshInstance3D = rig.crowd_proxy
			record(grouped.has(proxy.get_instance_id())!=proxy.visible,"rendered compact exclusivity")
		else:
			record(not rig.crowd_external_pose and rig.body.visible,"rendered full ownership")
	var instances := 0
	for entry in motion_batch.batches.values():
		var node: MultiMeshInstance3D = entry["node"]
		if node.visible:
			instances += node.multimesh.visible_instance_count
	record(instances==grouped.size() and instances==motion_batch.batched_actors and active==instances+motion_batch.singleton_count,"rendered batch accounting")
	render_audits += 1

func _physics_process(delta: float) -> void:
	if not running:
		return
	# This callback precedes the rigs. At this point their previous tick is complete.
	if tick>0 and audit_enabled:
		var audit_start := Time.get_ticks_usec()
		_validate_previous()
		audit_usec += Time.get_ticks_usec()-audit_start
	if tick>=warmup_frames+sample_frames:
		running = false
		set_physics_process(false)
		return
	var drive_start := Time.get_ticks_usec()
	var t := float(tick)/60.0
	var focus := Vector3(sin(t*1.2)*3.5,0,cos(t*0.8)*2.0)
	camera.position = Vector3(19,21,19)+focus
	camera.look_at(focus)
	camera.size = 12.0+sin(t*1.7)*1.25
	for i in range(moving_actors.size()):
		var enemy = moving_actors[i]
		var old: Vector3 = enemy.position
		var phase := float(i%17)*0.37
		var pos := origins[i]+Vector3(sin(t*0.95+phase)*0.95,0,cos(t*0.75+phase)*0.75)
		pos.y = pos.x*SLOPE
		if slide_motion:
			var requested := (pos-old)/maxf(delta,0.0001)
			enemy.velocity = Vector3(requested.x,-0.5 if enemy.is_on_floor() else maxf(-35.0,enemy.velocity.y-18.0*delta),requested.z)
			enemy.move_and_slide()
			enemy._record_visual_floor_contact()
			if enemy.is_on_floor():
				physical_floor_ticks += 1
		else:
			enemy.position = pos
			enemy.velocity = (pos-old)/maxf(delta,0.0001)
		if tick>0:
			moved_distance += old.distance_to(enemy.position)
		var v: Vector3 = enemy.velocity
		var screen := Vector2(v.x-v.z,v.x+v.z)
		if screen.length_squared()>0.0001:
			enemy.facing = screen.normalized()
		var cycle := posmod(tick+i*7,150)
		var attack := i%29==0 and cycle<24
		var knock := i%37==0 and cycle>=65 and cycle<95
		var flash := i%31==0 and cycle>=105 and cycle<112
		enemy.attack_time = float(24-cycle)/60.0 if attack else 0.0
		enemy.knockdown_time = float(95-cycle)/60.0 if knock else 0.0
		var tint := Color(1.0,0.35,0.35) if flash else Color.WHITE
		if enemy.sprite.modulate!=tint:
			enemy.sprite.modulate = tint
		var clip := "attack_south" if attack else "walk_south"
		if enemy.sprite.animation!=clip:
			enemy.sprite.play(clip)
		prior_urgent[i] = attack or knock or flash
	tick += 1
	movement_ticks += 1
	drive_usec += Time.get_ticks_usec()-drive_start

func _measure_mode(count: int,mode: String,spawn_ms: float) -> Dictionary:
	if mode!="animated_shadows":
		return {"error":"motion workload currently supports individual proxies only"}
	sun.shadow_enabled = motion_shadows
	moving_actors = actors.get_children()
	origins.clear()
	prior_proxy.clear()
	prior_urgent.clear()
	for enemy in moving_actors:
		origins.append(enemy.position)
		if slide_motion:
			# Stage at the first point of the prescribed path; avoid a
			# one-tick high-speed correction to the initial phase offset.
			# This workload isolates world contact, not crowd avoidance.
			enemy.collision_mask = 1
			var initial_phase := float((origins.size()-1)%17)*0.37
			enemy.position += Vector3(sin(initial_phase)*0.95,0,cos(initial_phase)*0.75)
			enemy.position.y = enemy.position.x*SLOPE+0.01
		prior_proxy.append(false)
		prior_urgent.append(false)
		enemy.voxel_visual.set_physics_process(true)
		enemy.voxel_visual.crowd_fast_path_enabled = true
		enemy.voxel_visual.crowd_park_body_enabled = park_body
		enemy.voxel_visual.crowd_heading_budget_enabled = heading_budget
		enemy.voxel_visual.crowd_heading_skips = 0
		enemy.voxel_visual.crowd_combined_transform = combined_proxy
		enemy.voxel_visual.crowd_ground_enabled = ground_proxy
		enemy.voxel_visual.crowd_ground_pruned = ground_pruned
		enemy.voxel_visual.crowd_ground_reuse_enabled = ground_reuse
		enemy.voxel_visual.crowd_ground_physics_enabled = ground_physics
		enemy.voxel_visual.crowd_ground_edge_guard_enabled = ground_edge_guard
		enemy.voxel_visual.crowd_ground_box_enabled = ground_box
		enemy.voxel_visual.crowd_ground_box_cache_enabled = ground_box_cache
		enemy.voxel_visual.crowd_ground_box_cache_hits = 0
		enemy.voxel_visual.crowd_ground_box_cache_builds = 0
		enemy.voxel_visual.crowd_ground_box_accepts = 0
		enemy.voxel_visual.crowd_ground_edge_probes = 0
		enemy.voxel_visual.crowd_ground_edge_rejections = 0
		enemy.voxel_visual.crowd_ground_physics_reuses = 0
		enemy.voxel_visual.crowd_ground_reuses = 0
		enemy.voxel_visual.crowd_ground_point_visits = 0
		enemy.voxel_visual.crowd_ground_queries = 0
		enemy.voxel_visual.crowd_ground_samples = 0
		enemy.voxel_visual.crowd_ground_adjustments = 0
		enemy.voxel_visual.crowd_combined_writes = 0
		enemy.voxel_visual.crowd_height_skips = 0
		enemy.voxel_visual.cached_clearance_enabled = cached_clearance
		enemy.voxel_visual.ranking_shared_projection = shared_ranking
		enemy.voxel_visual.preparation_fast_enabled = fast_preparation
		enemy.voxel_visual.preparation_hash_skips = 0
		enemy.voxel_visual.preparation_spring_reuses = 0
		enemy.voxel_visual.preparation_budget_reset_skips = 0
		enemy.voxel_visual.ranking_projection_reuses = 0
		enemy.voxel_visual.ranking_refreshes = 0
		enemy.voxel_visual.ranking_usec = 0
		enemy.voxel_visual.motion_profile_enabled = profile_motion
		enemy.voxel_visual.motion_profile_prepare_usec = 0
		enemy.voxel_visual.motion_profile_pose_usec = 0
		enemy.voxel_visual.motion_profile_contact_usec = 0
		enemy.voxel_visual.motion_profile_clearance_usec = 0
		enemy.voxel_visual.motion_profile_clearance_calls = 0
		enemy.voxel_visual.motion_profile_proxy_usec = 0
		enemy.voxel_visual.motion_profile_full_usec = 0
		enemy.voxel_visual.motion_profile_proxy_ticks = 0
		enemy.voxel_visual.motion_profile_full_ticks = 0
		enemy.sprite.play("walk_south")
	tick = 0
	physical_floor_ticks = 0
	errors.clear()
	checks = 0
	promotions = 0
	demotions = 0
	demotion_ground_error = 0.0
	demotion_ground_max = 0.0
	demotion_ground_count = 0
	urgent_promotions = 0
	urgent_checks = 0
	min_proxies = count
	max_proxies = 0
	moved_distance = 0.0
	max_slope_error = 0.0
	movement_ticks = 0
	audit_usec = 0
	drive_usec = 0
	render_audits = 0
	render_batched_sum = 0
	render_batches_sum = 0
	render_draws = 0.0
	render_primitives = 0.0
	render_samples = 0
	if motion_vat:
		motion_batch = CrowdBatch.new()
		motion_batch.actors = actors
		motion_batch.vat_enabled = true
		motion_batch.vat_bulk = true
		motion_batch.vat_fast_sync = fast_vat
		add_child(motion_batch)
	running = true
	set_physics_process(true)
	var timings: Array[float] = []
	var last := Time.get_ticks_usec()
	var measuring := false
	var sync_start := 0
	var sync_usec_start := 0
	var uploads_start := 0
	var bytes_start := 0
	while running:
		await get_tree().process_frame
		if not smoke:
			await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if tick>=warmup_frames:
			if measuring:
				timings.append(float(now-last)/1000.0)
				if not smoke:
					render_draws += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
					render_primitives += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
					render_samples += 1
				if is_instance_valid(motion_batch):
					render_batched_sum += int(motion_batch.batched_actors)
					render_batches_sum += int(motion_batch.batch_count)
			if not measuring and is_instance_valid(motion_batch):
				sync_start = int(motion_batch.sync_count)
				sync_usec_start = int(motion_batch.sync_usec)
				uploads_start = int(motion_batch.buffer_uploads)
				bytes_start = int(motion_batch.buffer_bytes)
			measuring = true
		if is_instance_valid(motion_batch) and audit_enabled:
			_audit_rendered_batches()
		last = now
	if audit_enabled:
		record(max_proxies>0,"dynamic population never selected compact rigs")
		record(promotions>0 and demotions>0 and urgent_promotions>0,"dynamic workload did not exercise all representation transitions")
		if slide_motion:
			record(max_slope_error<0.045,"physical root too far from ramp")
			record(physical_floor_ticks>=count*tick*0.95,"physical motion lacked floor contact")
		else:
			record(max_slope_error<0.0001,"scripted root failed to follow slope")
		if motion_vat:
			record(render_audits>0 and render_batched_sum>0,"VAT never rendered grouped instances")
	record(moved_distance>float(count),"insufficient movement")
	var total := 0.0
	for ms in timings:
		total += ms
	timings.sort()
	var mean := total/maxi(timings.size(),1)
	var result := {"count":count,"mode":mode+"_motion","spawn_ms":spawn_ms,"physics_ticks":tick,"sample_frames":timings.size(),"checks":checks,"failed":errors,"promotions":promotions,"demotions":demotions,"urgent_promotions":urgent_promotions,"urgent_checks":urgent_checks,"min_proxies":min_proxies,"max_proxies":max_proxies,"total_actor_travel_m":moved_distance,"max_root_slope_error":max_slope_error,"mean_ms":mean,"fps":1000.0/maxf(mean,0.001),"audit_enabled":audit_enabled,"park_body":park_body,"audit_ms_per_tick":float(audit_usec)/maxi(tick,1)/1000.0,"drive_ms_per_tick":float(drive_usec)/maxi(movement_ticks,1)/1000.0}
	result["shadows"] = motion_shadows
	result["motion_vat"] = motion_vat
	result["fast_vat"] = fast_vat
	result["cached_clearance"] = cached_clearance
	result["shared_ranking"] = shared_ranking
	result["fast_preparation"] = fast_preparation
	var hash_skips := 0
	var spring_reuses := 0
	var reset_skips := 0
	for enemy in moving_actors:
		hash_skips += int(enemy.voxel_visual.preparation_hash_skips)
		spring_reuses += int(enemy.voxel_visual.preparation_spring_reuses)
		reset_skips += int(enemy.voxel_visual.preparation_budget_reset_skips)
	result.merge({"preparation_hash_skips":hash_skips,"preparation_spring_reuses":spring_reuses,"preparation_budget_reset_skips":reset_skips})
	var projection_reuses := 0
	var refreshes := 0
	var ranking_us := 0
	for enemy in moving_actors:
		projection_reuses += int(enemy.voxel_visual.ranking_projection_reuses)
		refreshes += int(enemy.voxel_visual.ranking_refreshes)
		ranking_us += int(enemy.voxel_visual.ranking_usec)
	result["ranking_projection_reuses"] = projection_reuses
	if profile_motion:
		result["ranking_refreshes"] = refreshes
		result["ranking_ms_per_refresh"] = float(ranking_us)/maxi(refreshes,1)/1000.0
	result["render_audits"] = render_audits
	if render_samples>0:
		result["draw_calls"] = render_draws/render_samples
		result["primitives"] = render_primitives/render_samples
	if is_instance_valid(motion_batch):
		result["vat_variant_reuses"] = motion_batch.vat_variant_reuses
		result["bounds_writes"] = motion_batch.bounds_writes
		result.merge({"mean_batched_actors":float(render_batched_sum)/maxi(timings.size(),1),"mean_batches":float(render_batches_sum)/maxi(timings.size(),1),"batch_sync_ms":float(int(motion_batch.sync_usec)-sync_usec_start)/maxi(int(motion_batch.sync_count)-sync_start,1)/1000.0,"buffer_uploads":int(motion_batch.buffer_uploads)-uploads_start,"buffer_bytes":int(motion_batch.buffer_bytes)-bytes_start})
	var mesh_swaps := 0
	for enemy in moving_actors:
		mesh_swaps += int(enemy.voxel_visual.crowd_mesh_swaps)
	result["mesh_swaps"] = mesh_swaps
	result["heading_budget"] = heading_budget
	var heading_skips := 0
	for enemy in moving_actors:
		heading_skips += int(enemy.voxel_visual.crowd_heading_skips)
	result["heading_skips"] = heading_skips
	var recovery_holds := 0
	for enemy in moving_actors:
		recovery_holds += int(enemy.voxel_visual.combat_recovery_holds)
	result["combat_recovery_holds"] = recovery_holds
	result["combined_proxy"] = combined_proxy
	result["ground_proxy"] = ground_proxy
	result["ground_pruned"] = ground_pruned
	result["ground_reuse"] = ground_reuse
	result["slide_motion"] = slide_motion
	result["ground_physics"] = ground_physics
	result["ground_edge_guard"] = ground_edge_guard
	result["ground_box"] = ground_box
	result["ground_box_cache"] = ground_box_cache
	var box_cache_hits := 0
	var box_cache_builds := 0
	for enemy in moving_actors:
		box_cache_hits += int(enemy.voxel_visual.crowd_ground_box_cache_hits)
		box_cache_builds += int(enemy.voxel_visual.crowd_ground_box_cache_builds)
	result.merge({"ground_box_cache_hits":box_cache_hits,"ground_box_cache_builds":box_cache_builds})
	var box_accepts := 0
	for enemy in moving_actors:
		box_accepts += int(enemy.voxel_visual.crowd_ground_box_accepts)
	result["ground_box_accepts"] = box_accepts
	var edge_probes := 0
	var edge_rejections := 0
	for enemy in moving_actors:
		edge_probes += int(enemy.voxel_visual.crowd_ground_edge_probes)
		edge_rejections += int(enemy.voxel_visual.crowd_ground_edge_rejections)
	result["ground_edge_probes"] = edge_probes
	result["ground_edge_rejections"] = edge_rejections
	result["physical_floor_ticks"] = physical_floor_ticks
	var contact_reuses := 0
	for enemy in moving_actors:
		contact_reuses += int(enemy.voxel_visual.crowd_ground_physics_reuses)
	result["ground_physics_reuses"] = contact_reuses
	var support_reuses := 0
	for enemy in moving_actors:
		support_reuses += int(enemy.voxel_visual.crowd_ground_reuses)
	result["ground_reuses"] = support_reuses
	var point_visits := 0
	var ground_queries := 0
	for enemy in moving_actors:
		point_visits += int(enemy.voxel_visual.crowd_ground_point_visits)
		ground_queries += int(enemy.voxel_visual.crowd_ground_queries)
	result.merge({"ground_point_visits":point_visits,"ground_queries":ground_queries,"ground_points_per_query":float(point_visits)/maxi(ground_queries,1)})
	var ground_samples := 0
	var ground_adjustments := 0
	for enemy in moving_actors:
		ground_samples += int(enemy.voxel_visual.crowd_ground_samples)
		ground_adjustments += int(enemy.voxel_visual.crowd_ground_adjustments)
	result.merge({"ground_samples":ground_samples,"ground_adjustments":ground_adjustments})
	if audit_enabled and demotion_ground_count>0:
		result.merge({"demotion_ground_count":demotion_ground_count,"demotion_ground_mean_m":demotion_ground_error/demotion_ground_count,"demotion_ground_max_m":demotion_ground_max})
	var combined_writes := 0
	var height_skips := 0
	for enemy in moving_actors:
		combined_writes += int(enemy.voxel_visual.crowd_combined_writes)
		height_skips += int(enemy.voxel_visual.crowd_height_skips)
	result["combined_writes"] = combined_writes
	result["height_skips"] = height_skips
	if profile_motion:
		var proxy_us := 0
		var full_us := 0
		var proxy_ticks := 0
		var full_ticks := 0
		var prepare_us := 0
		var pose_us := 0
		var contact_us := 0
		var clearance_us := 0
		var clearance_calls := 0
		for enemy in moving_actors:
			var rig = enemy.voxel_visual
			proxy_us += int(rig.motion_profile_proxy_usec)
			full_us += int(rig.motion_profile_full_usec)
			proxy_ticks += int(rig.motion_profile_proxy_ticks)
			full_ticks += int(rig.motion_profile_full_ticks)
			prepare_us += int(rig.motion_profile_prepare_usec)
			pose_us += int(rig.motion_profile_pose_usec)
			contact_us += int(rig.motion_profile_contact_usec)
			clearance_us += int(rig.motion_profile_clearance_usec)
			clearance_calls += int(rig.motion_profile_clearance_calls)
		result.merge({"prepare_ms_per_tick":float(prepare_us)/maxi(tick,1)/1000.0,"pose_ms_per_tick":float(pose_us)/maxi(tick,1)/1000.0,"contact_ms_per_tick":float(contact_us)/maxi(tick,1)/1000.0,"clearance_calls":clearance_calls,"clearance_us_per_call":float(clearance_us)/maxi(clearance_calls,1)})
		result.merge({"proxy_ms_per_tick":float(proxy_us)/maxi(tick,1)/1000.0,"full_ms_per_tick":float(full_us)/maxi(tick,1)/1000.0,"proxy_callbacks":proxy_ticks,"full_callbacks":full_ticks,"proxy_us_per_callback":float(proxy_us)/maxi(proxy_ticks,1),"full_us_per_callback":float(full_us)/maxi(full_ticks,1)})
	if not audit_enabled:
		# Missing measurements must not appear as zero failures/transitions.
		for field in ["promotions","demotions","urgent_promotions","urgent_checks","min_proxies","max_proxies","max_root_slope_error"]:
			result.erase(field)
	if timings.is_empty():
		result["error"] = "no measured presentation frames"
	else:
		result["p95_ms"] = timings[int(floor((timings.size()-1)*0.95))]
	if not errors.is_empty():
		result["error"] = "motion invariants failed"
	if not smoke and not capture_dir.is_empty():
		var path := capture_dir.path_join("horde_"+str(count)+("_motion_vat_fast.png" if fast_vat else "_motion_vat.png" if motion_vat else "_motion.png"))
		var err := get_viewport().get_texture().get_image().save_png(path)
		if err!=OK:
			result["error"] = "motion capture failed: "+str(err)
		else:
			result["capture"] = path
	if is_instance_valid(motion_batch):
		motion_batch.release()
		motion_batch.queue_free()
		motion_batch = null
	return result
