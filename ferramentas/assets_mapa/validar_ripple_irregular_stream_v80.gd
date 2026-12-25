extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_ripple_irregular_stream.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_stream_save.gd")
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _run() -> void:
	var layout := Layout.new()
	layout.generate(12345)
	var world := Node3D.new()
	root.add_child(world)
	var stream := Stream.new()
	stream.layout = layout
	stream.spill_auto_enabled = false
	stream.spill_visual_enabled = false
	world.add_child(stream)
	if not stream.prepare():
		quit(1)
		return
	var p: Vector2 = stream.proposals[0].site.get_center()
	var point := Vector3(p.x,layout.height_at(p),p.y)
	stream.refresh(point)
	await physics_frame
	await physics_frame
	stream.set_physics_process(false)
	var surface := point.y+.08
	var area := Rect2(p-Vector2(.24,.24),Vector2(.48,.48))
	var revision := [0]
	var closed := [false]
	var drying := [false]
	var aperture := [1.0]
	var gate := func(a: Vector2,b: Vector2):
		return (0.0 if closed[0] else aperture[0]) if a.y<p.y-.08 and b.y>=p.y-.08 else 1.0
	stream.spill_water_depth_source = func(at: Vector3):return maxf(0.0,surface-at.y) if area.has_point(Vector2(at.x,at.z)) and (at.x<p.x or at.z<p.y) and not (drying[0] and absf(at.x-p.x+.16)<.025) else 0.0
	stream.ripple_irregular_source = func(_at: Vector3):return {"id":"L","bounds":area,"grid":Vector2i(12,12),"revision":revision[0],"face_open":gate}
	var snapshot := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	var hit := point+Vector3(-.14,0,-.14)
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("disabled option retains ordinary effects",stream.ripple_irregular_jobs.is_empty())
	stream.clear_spill_fx()
	stream.ripple_irregular_enabled = true
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("wet impact builds irregular field and surface",stream.ripple_irregular_jobs.size()==1 and stream.ripple_irregular_builds==1)
	if stream.ripple_irregular_jobs.is_empty():
		print("SPEC ",stream._irregular_spec(hit)," samples=",stream.ripple_irregular_samples)
		quit(1)
		return
	var job: Dictionary = stream.ripple_irregular_jobs["L"]
	var node: MeshInstance3D = job.node
	var mesh := node.mesh
	check("L footprint and shared shader certified",job.model.cells.size()==108 and node.material_override.get_shader_parameter("compartment_active")==true)
	var samples := stream.ripple_irregular_samples
	var uploads := stream.ripple_irregular_uploads
	var steps := stream.ripple_irregular_steps
	for i in range(6):
		stream.step_spill_fx(1.0/120.0)
	check("near mesh uploads throttled while simulation runs at 120hz",stream.ripple_irregular_steps-steps==6 and stream.ripple_irregular_uploads-uploads<=2 and stream.ripple_irregular_uploads>uploads)
	check("mesh resource reused with no terrain query during ordinary updates",node.mesh==mesh and stream.ripple_irregular_samples==samples)
	stream._emit_spill_mark(hit+Vector3(.04,0,0),Vector3.UP,10.0,false)
	stream.set_process(false)
	check("successive impacts reuse field topology",stream.ripple_irregular_builds==1 and stream.ripple_irregular_jobs["L"].node==node)
	var focus_before := stream.spill_lod_focuses.duplicate()
	stream.spill_lod_focuses.assign([node.global_position+Vector3.RIGHT*30.0])
	uploads = stream.ripple_irregular_uploads
	steps = stream.ripple_irregular_steps
	for i in range(9):
		stream.step_spill_fx(1.0/120.0)
	check("far visual tier skips uploads without skipping physics steps",stream.ripple_irregular_uploads==uploads and stream.ripple_irregular_steps-steps==9)
	stream.step_spill_fx(1.0/120.0)
	check("far visual tier publishes after interval",stream.ripple_irregular_uploads==uploads+1)
	stream.spill_lod_focuses.assign(focus_before)
	var original_source := stream.ripple_irregular_source
	stream.ripple_irregular_source = func(at: Vector3):
		var raw: Dictionary = original_source.call(at)
		if at.x>hit.x+.015:
			raw.id = "overlap"
		return raw
	var prior_rejections := stream.ripple_irregular_overlap_rejections
	stream._emit_spill_mark(hit+Vector3(.04,0,0),Vector3.UP,20.0,false)
	stream.set_process(false)
	check("overlapping adapter IDs cannot create duplicate fields",stream.ripple_irregular_jobs.size()==1 and stream.ripple_irregular_jobs.has("L") and stream.ripple_irregular_overlap_rejections==prior_rejections+1)
	stream.ripple_irregular_source = original_source
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		stream.set_process(false)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = .74
		world.add_child(camera)
		camera.global_position = point+Vector3(.65,.9,.55)
		camera.look_at(point+Vector3.UP*.08)
		camera.make_current()
		var light := DirectionalLight3D.new()
		light.rotation_degrees = Vector3(-40,-35,0)
		light.light_energy = 2.0
		world.add_child(light)
		var base_material := StandardMaterial3D.new()
		base_material.albedo_color = Color("#42656e")
		base_material.roughness = .18
		var tiles: Array[MeshInstance3D] = []
		for i in range(2):
			var tile := MeshInstance3D.new()
			var plane := PlaneMesh.new()
			plane.size = Vector2(.48,.24) if i==0 else Vector2(.24,.24)
			tile.mesh = plane
			tile.material_override = base_material
			world.add_child(tile)
			tile.global_position = Vector3(p.x-(.12 if i==1 else 0.0),surface,p.y+(-.12 if i==0 else .12))
			tiles.append(tile)
		for i in range(5):
			await process_frame
		await RenderingServer.frame_post_draw
		check("streamed irregular water rendered",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_irregular_stream_v80.png"))==OK)
		for tile in tiles:
			tile.free()
	closed[0]=true
	stream.step_spill_fx(.20)
	check("changed gate invalidates old connectivity",stream.ripple_irregular_jobs.is_empty() and not is_instance_valid(node))
	closed[0]=false
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("new impact builds reopened region",stream.ripple_irregular_jobs.size()==1 and stream.ripple_irregular_builds==2)
	drying[0]=true
	stream.step_spill_fx(.20)
	check("drying invalidates cached footprint",stream.ripple_irregular_jobs.is_empty())
	drying[0]=false
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	revision[0]+=1
	stream.step_spill_fx(.001)
	check("adapter revision clears old mesh immediately",stream.ripple_irregular_jobs.is_empty())
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("field recreated before chunk unload",stream.ripple_irregular_jobs.size()==1)
	stream.ripple_irregular_transfer_enabled = true
	var live: Dictionary = stream.ripple_irregular_jobs["L"]
	var live_node: MeshInstance3D = live.node
	var initial_model = live.model
	var initial_heights := Stream._heights(initial_model)
	var initial_energy: float = initial_model.energy()
	var initial_surface = live.smooth
	var initial_mesh = live.node.mesh
	var cache_hits: int = stream.ripple_irregular_topology_hits
	var cache_misses: int = stream.ripple_irregular_topology_misses
	live.recheck = Stream.IRREGULAR_RECHECK
	stream.step_spill_fx(.00001)
	check("stable topology recheck reuses live model",stream.ripple_irregular_topology_hits==cache_hits+1 and stream.ripple_irregular_topology_misses==cache_misses and live.model==initial_model and live.node==live_node and Stream._heights(live.model)==initial_heights)
	stream.ripple_irregular_topology_cache_enabled = false
	live.recheck = Stream.IRREGULAR_RECHECK
	stream.step_spill_fx(.00001)
	check("legacy full recheck remains available",stream.ripple_irregular_topology_hits==cache_hits+1 and live.model==initial_model and Stream._heights(live.model)==initial_heights)
	stream.ripple_irregular_topology_cache_enabled = true
	closed[0] = true
	live.recheck = Stream.IRREGULAR_RECHECK
	stream.step_spill_fx(.001)
	check("opt-in closing transfers state without height jump",stream.ripple_irregular_transfers==1 and live.node==live_node and live.model==initial_model and Stream._heights(live.model)==initial_heights and live.model.energy()<=initial_energy+1e-15)
	check("changed gate records cache miss",stream.ripple_irregular_topology_misses==cache_misses+1)
	check("closing updates only changed faces in existing model",stream.ripple_irregular_incremental_updates==1 and stream.ripple_irregular_incremental_faces>0 and stream.ripple_irregular_incremental_faces<live.model.edges.size())
	check("closing reuses mesh resource and updates local corners",live.smooth==initial_surface and live.node.mesh==initial_mesh and stream.ripple_irregular_surface_reuses==1 and stream.ripple_irregular_corner_rebuilds>0)
	closed[0] = false
	live.recheck = Stream.IRREGULAR_RECHECK
	stream.step_spill_fx(.001)
	check("opt-in reopening retains state and layer",stream.ripple_irregular_transfers==2 and stream.ripple_irregular_jobs.size()==1 and live.node==live_node and Stream._heights(live.model)==initial_heights)
	check("reopening retains original mesh resource",live.smooth==initial_surface and live.node.mesh==initial_mesh and stream.ripple_irregular_surface_reuses==2)
	stream.ripple_irregular_incremental_enabled = false
	aperture[0] = .25
	live.recheck = Stream.IRREGULAR_RECHECK
	stream.step_spill_fx(.001)
	var restricted := false
	for edge in live.model.edges:
		restricted = restricted or is_equal_approx(float(edge.aperture),.25)
	check("partial gate changes impedance without recreating field node",stream.ripple_irregular_transfers==3 and live.node==live_node and restricted and Stream._heights(live.model)==initial_heights)
	check("legacy transfer still available for gate changes",live.model!=initial_model and stream.ripple_irregular_incremental_updates==2)
	stream.ripple_irregular_incremental_enabled = true
	var prior_model = live.model
	stream.ripple_irregular_turbulence_enabled = true
	for i in range(18):
		stream.step_spill_fx(1.0/120.0)
	check("live turbulence toggle dissipates local flux without rebuilding",live.model==prior_model and live.node==live_node and live.model.turbulence_enabled and live.model.turbulence_loss>0.0)
	stream.ripple_irregular_circulation_enabled = true
	for i in range(12):
		stream.step_spill_fx(1.0/120.0)
	check("live circulation mode retains mesh and dissipates local cycles",live.node==live_node and live.model==prior_model and live.model.circulation_enabled and live.model.circulation_loss>0.0)
	stream.ripple_irregular_circulation_visual_enabled = true
	var before_visual_energy: float = live.model.energy()
	var before_visual_mesh: ArrayMesh = live.node.mesh
	stream._publish_irregular(live)
	var expected_visual := Stream.CirculationVisual.prepare(live.model,Vector2(live.node.global_position.x,live.node.global_position.z))
	check("live circulation material uses current signed loops without physics changes",expected_visual.count>0 and live.node.material_override.get_shader_parameter("circulation_count")==expected_visual.count and live.model.energy()==before_visual_energy and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_circulation_visual_enabled = false
	stream.step_spill_fx(.001)
	check("disabling circulation visuals clears shader immediately",live.node.material_override.get_shader_parameter("circulation_count")==0)
	stream.ripple_irregular_foam_enabled = true
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	var foam_before: float = live.model.foam.total
	check("impact seeds bounded surface foam on existing mesh",foam_before>0.0 and foam_before<=1.0 and live.node.mesh==before_visual_mesh and live.node.material_override.get_shader_parameter("foam_count")>0)
	for i in range(12):
		stream.step_spill_fx(1.0/120.0)
	check("foam transports and decays on fixed solver steps",live.model.foam.total>0.0 and live.model.foam.total<foam_before)
	stream.ripple_irregular_foam_shear_enabled = true
	live.model.foam.setup(live.model.cells,live.model.spacing)
	var restricted_edge: Dictionary = {}
	for edge in live.model.edges:
		if float(edge.aperture)<.99:
			restricted_edge = edge
			break
	if not restricted_edge.is_empty():
		restricted_edge.q = .0001
	stream.step_spill_fx(1.0/120.0)
	check("live shear source creates foam without a new impact",not restricted_edge.is_empty() and live.model.foam.generation_enabled and live.model.foam.total>0.0)
	stream.ripple_irregular_foam_shear_enabled = false
	stream.ripple_irregular_foam_retention_enabled = true
	stream.step_spill_fx(.00001)
	check("live retention mode enabled without replacing model",live.model.foam.retention_enabled and live.node.mesh==before_visual_mesh)
	var capture_index: int = restricted_edge.b
	live.model.foam.setup(live.model.cells,live.model.spacing)
	live.model.foam.seed(capture_index,.1)
	var saved_fluxes := PackedFloat64Array()
	for edge in live.model.edges:
		saved_fluxes.append(float(edge.q))
		edge.q = 0.0
	var edge_a: Vector2i = live.model.cells[restricted_edge.a].id
	var edge_b: Vector2i = live.model.cells[restricted_edge.b].id
	var face_length: float = live.model.spacing.x if edge_a.x!=edge_b.x else live.model.spacing.y
	restricted_edge.q = .02*face_length/float(restricted_edge.inertance)
	live.model.foam.exchange(live.model.cells,live.model.edges,live.model.circulation.loops,live.model.spacing,.1)
	check("retained foam reaches shared material",live.model.foam.retained[capture_index]>0.0 and Stream.FoamVisual.prepare(live.model,Vector2(live.node.global_position.x,live.node.global_position.z)).count>0)
	stream._publish_irregular_material(live)
	check("retained foam publishes obstacle bands without replacing mesh",int(live.node.material_override.get_shader_parameter("foam_bank_count"))>0 and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_bubbles_enabled = true
	var bubble_energy: float = live.model.energy()
	stream._publish_irregular_material(live)
	check("bubble microstructure publishes without physics or mesh changes",live.node.material_override.get_shader_parameter("foam_bubbles_enabled")==true and live.model.energy()==bubble_energy and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_film_enabled = true
	stream._publish_irregular_material(live)
	check("film optical effect uses existing mesh without changing solver",live.node.material_override.get_shader_parameter("foam_film_enabled")==true and live.model.energy()==bubble_energy and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_curvature_enabled = true
	stream._publish_irregular_material(live)
	check("bubble curvature uses existing mesh without changing solver",live.node.material_override.get_shader_parameter("foam_curvature_enabled")==true and live.model.energy()==bubble_energy and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_deformation_enabled = true
	stream.step_spill_fx(1.0/120.0)
	stream._publish_irregular_material(live)
	var strains: PackedVector2Array = live.node.material_override.get_shader_parameter("foam_strains")
	check("live deformation publishes bounded strain without replacing mesh",live.model.foam.deformation_enabled and strains.size()==8 and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_deformation_enabled = false
	stream.step_spill_fx(.00001)
	var zero_strains: PackedVector2Array = live.node.material_override.get_shader_parameter("foam_strains")
	check("disabling deformation clears shader strain immediately",not live.model.foam.deformation_enabled and zero_strains==PackedVector2Array([Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]))
	stream.ripple_irregular_foam_packing_enabled = true
	stream.step_spill_fx(1.0/120.0)
	stream._publish_irregular_material(live)
	var pack_values: PackedFloat32Array = live.node.material_override.get_shader_parameter("foam_packing")
	var max_pack := 0.0
	for value in pack_values:
		max_pack = maxf(max_pack,value)
	check("live packing updates bounded material field",live.model.foam.packing_enabled and max_pack>0.0 and max_pack<=1.0 and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_network_enabled = true
	var network_energy: float = live.model.energy()
	stream._publish_irregular_material(live)
	check("network uses existing mesh without affecting energy",live.node.material_override.get_shader_parameter("foam_network_enabled")==true and live.node.mesh==before_visual_mesh and live.model.energy()==network_energy)
	stream.ripple_irregular_foam_quality = 0
	stream._publish_irregular_material(live)
	check("quality switches without rebuilding mesh or solver",live.node.material_override.get_shader_parameter("foam_quality")==0 and live.node.mesh==before_visual_mesh and live.model.energy()==network_energy)
	stream.ripple_irregular_foam_quality = 2
	stream._publish_irregular_material(live)
	check("full detail restored on same material",live.node.material_override.get_shader_parameter("foam_quality")==2)
	stream.ripple_irregular_foam_auto_quality_enabled = true
	var timing := {"ms":25.0}
	stream.ripple_irregular_foam_budget_source = func():return timing.ms
	var switches_before: int = stream.ripple_irregular_foam_quality_switches
	for i in range(8):
		stream._update_foam_budget(.05)
	var uploads_before_budget: int = stream.ripple_irregular_material_uploads
	var mesh_before_budget: int = stream.ripple_irregular_uploads
	stream.step_spill_fx(.00001)
	check("sustained automatic overload updates only quality uniform",live.node.material_override.get_shader_parameter("foam_quality")==1 and stream.ripple_irregular_foam_quality_switches==switches_before+1 and live.node.mesh==before_visual_mesh and stream.ripple_irregular_material_uploads==uploads_before_budget and stream.ripple_irregular_uploads==mesh_before_budget)
	timing.ms = 8.0
	for i in range(80):
		stream._update_foam_budget(.05)
	stream.step_spill_fx(.00001)
	check("sustained headroom restores live full detail",live.node.material_override.get_shader_parameter("foam_quality")==2 and stream.ripple_irregular_foam_quality_switches==switches_before+2)
	stream.ripple_irregular_foam_auto_quality_enabled = false
	stream.ripple_irregular_foam_budget_source = Callable()
	stream.ripple_irregular_foam_quality = 1
	stream.step_spill_fx(.00001)
	check("manual mode restores explicit quality",live.node.material_override.get_shader_parameter("foam_quality")==1 and stream.ripple_irregular_foam_budget_kind=="")
	stream.ripple_irregular_cpu_budget_enabled = true
	stream.ripple_irregular_cpu_budget_us = 1.0
	var limited_before: int = stream.ripple_irregular_cpu_limited_frames
	var steps_before_budget: int = live.model.steps
	stream.step_spill_fx(2.0/120.0)
	check("CPU budget caps fixed steps and retains debt",live.model.steps==steps_before_budget+1 and live.model.debt>=1.0/120.0-.000000001 and stream.ripple_irregular_cpu_limited_frames==limited_before+1 and live.model.last_step_cost_us>0.0)
	stream.ripple_irregular_cpu_budget_enabled = false
	stream.step_spill_fx(1.0/120.0)
	check("disabling CPU budget drains pending steps",live.model.debt<1.0/120.0 and live.model.steps>=steps_before_budget+3)
	stream.ripple_irregular_cpu_budget_us = 4000.0
	stream.ripple_irregular_foam_quality = 2
	stream.ripple_irregular_foam_packing_enabled = false
	stream.step_spill_fx(.00001)
	check("packing toggle clears shader immediately",not live.model.foam.packing_enabled and live.node.material_override.get_shader_parameter("foam_packing")==PackedFloat32Array([0,0,0,0,0,0,0,0]))
	check("network disabled immediately without packing",live.node.material_override.get_shader_parameter("foam_network_enabled")==false)
	stream.ripple_irregular_foam_network_enabled = false
	stream.ripple_irregular_foam_aging_enabled = true
	stream.step_spill_fx(1.0/120.0)
	stream._publish_irregular_material(live)
	var ages: PackedFloat32Array = live.node.material_override.get_shader_parameter("foam_ages")
	var maximum_age := 0.0
	for value in ages:
		maximum_age = maxf(maximum_age,value)
	check("live foam aging advances and reaches material",live.model.foam.aging_enabled and maximum_age>0.0 and live.node.mesh==before_visual_mesh)
	stream.ripple_irregular_foam_aging_enabled = false
	stream.step_spill_fx(1.0/120.0)
	stream._publish_irregular_material(live)
	var reset_ages: PackedFloat32Array = live.node.material_override.get_shader_parameter("foam_ages")
	check("disabling aging clears visible maturity",not live.model.foam.aging_enabled and reset_ages==PackedFloat32Array([0,0,0,0,0,0,0,0]))
	stream.ripple_irregular_foam_bubbles_enabled = false
	stream.step_spill_fx(.00001)
	check("disabling bubbles clears microstructure immediately",live.node.material_override.get_shader_parameter("foam_bubbles_enabled")==false)
	check("film automatically disabled without bubbles",live.node.material_override.get_shader_parameter("foam_film_enabled")==false)
	check("curvature automatically disabled without bubbles",live.node.material_override.get_shader_parameter("foam_curvature_enabled")==false)
	stream.ripple_irregular_foam_curvature_enabled = false
	stream.ripple_irregular_foam_film_enabled = false
	for i in range(live.model.edges.size()):
		live.model.edges[i].q = saved_fluxes[i]
	stream.ripple_irregular_foam_retention_enabled = false
	stream.step_spill_fx(1.0/120.0)
	check("live retention disable releases reservoir",not live.model.foam.retention_enabled and live.model.foam.retained[capture_index]==0.0 and live.model.foam.total>0.0)
	stream.ripple_irregular_foam_enabled = false
	stream.step_spill_fx(.001)
	check("disabling foam clears tracer and shader",live.model.foam.total==0.0 and live.node.material_override.get_shader_parameter("foam_count")==0 and live.node.material_override.get_shader_parameter("foam_bank_count")==0)
	stream.ripple_irregular_particles_enabled = true
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	check("particle mode seeds and publishes on existing mesh",live.model.tracers.particles.size()>0 and live.node.mesh==before_visual_mesh and live.node.material_override.get_shader_parameter("foam_count")>0)
	var particle: Dictionary = live.model.tracers.particles[0]
	for i in range(12):
		stream.step_spill_fx(1.0/120.0)
	check("particle mode advances with fixed solver steps",float(particle.age)>.08 and live.model.tracers.particles.size()<=8)
	stream._publish_irregular(live)
	check("particle history is published on the existing water mesh",particle.history.size()>0 and live.node.material_override.get_shader_parameter("foam_trail_count")>0 and live.node.mesh==before_visual_mesh)
	# Force a sub-threshold geometry delta at the next visual tick.
	var mesh_uploads := stream.ripple_irregular_uploads
	var material_uploads := stream.ripple_irregular_material_uploads
	live.published = Stream._heights(live.model)
	live.upload_age = Stream.IRREGULAR_NEAR_PERIOD
	live.material_age = Stream.IRREGULAR_NEAR_PERIOD
	live.model.debt = 0.0
	stream.step_spill_fx(.00001)
	check("trails update independently of unchanged mesh",stream.ripple_irregular_uploads==mesh_uploads and stream.ripple_irregular_material_uploads==material_uploads+1)
	stream.ripple_irregular_particles_enabled = false
	stream.step_spill_fx(.001)
	check("disabling particles removes tracers and shader patches",live.model.tracers.particles.is_empty() and live.node.material_override.get_shader_parameter("foam_count")==0 and live.node.material_override.get_shader_parameter("foam_trail_count")==0)
	drying[0] = true
	live.recheck = Stream.IRREGULAR_RECHECK
	stream.step_spill_fx(.001)
	check("opt-in drying still discards uncertified topology",stream.ripple_irregular_jobs.is_empty())
	drying[0] = false
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	stream.ripple_irregular_shore_enabled = true
	stream.step_spill_fx(.001)
	check("changing shoreline mode invalidates old mesh",stream.ripple_irregular_jobs.is_empty())
	stream._emit_spill_mark(hit,Vector3.UP,20.0,false)
	stream.set_process(false)
	var shore_job: Dictionary = stream.ripple_irregular_jobs.get("L",{})
	check("streamer publishes shoreline mesh and shader",not shore_job.is_empty() and shore_job.smooth is Stream.Shore and shore_job.node.material_override.get_shader_parameter("compartment_shore_active")==true)
	if not shore_job.is_empty():
		var shore_mesh: ArrayMesh = shore_job.node.mesh
		var shore_cache: int = shore_job.smooth.shore_queries
		for i in range(8):
			stream.step_spill_fx(1.0/120.0)
		check("animated shore reuses cached distances and mesh",shore_job.node.mesh==shore_mesh and shore_job.smooth.shore_queries==shore_cache and shore_mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size()==540)
		stream.ripple_irregular_gpu_surface_enabled = true
		stream._publish_irregular(shore_job)
		var graphic := DisplayServer.get_name()!="headless"
		check("GPU surface opt-in selects renderer-specific path",shore_job.node.material_override.get_shader_parameter("compartment_gpu_active")==graphic and (shore_job.node.mesh==shore_job.smooth.gpu_mesh if graphic else shore_job.node.mesh==shore_mesh))
		stream._publish_irregular(shore_job)
		check("GPU publication reuses mesh and field texture",shore_job.smooth.gpu_uploads==2 and shore_job.smooth.gpu_geometry_builds==1 if graphic else shore_job.smooth.gpu_uploads==0)
		var legacy_payload: int = shore_job.smooth.gpu_payload_bytes
		stream.ripple_irregular_gpu_gradients_enabled = true
		stream._publish_irregular(shore_job)
		check("compact GPU mode reduces payload or selects headless fallback",shore_job.smooth.gpu_payload_bytes<legacy_payload and shore_job.node.material_override.get_shader_parameter("compartment_gpu_gradients")==true if graphic else shore_job.node.mesh==shore_mesh and shore_job.smooth.gpu_uploads==0)
		var compact_stencil = shore_job.smooth.gpu_stencil_texture
		stream._publish_irregular(shore_job)
		check("compact GPU mode reuses static stencil",shore_job.smooth.gpu_stencil_texture==compact_stencil and shore_job.smooth.gpu_geometry_builds==2 if graphic else shore_job.smooth.gpu_geometry_builds==0)
		var group_payload: int = shore_job.smooth.gpu_payload_bytes
		stream.ripple_irregular_gpu_cell_field_enabled = true
		stream._publish_irregular(shore_job)
		check("cell field selects raw hydraulic heights",shore_job.smooth.gpu_payload_bytes<=group_payload and shore_job.smooth.gpu_payload_bytes==1024 and shore_job.node.material_override.get_shader_parameter("compartment_gpu_cells")==true if graphic else shore_job.node.mesh==shore_mesh and shore_job.smooth.gpu_uploads==0)
		var cell_stencil = shore_job.smooth.gpu_cell_stencil_texture
		var cell_field = shore_job.smooth.gpu_field
		stream._publish_irregular(shore_job)
		check("cell field retains static mapping and texture",shore_job.smooth.gpu_cell_stencil_texture==cell_stencil and shore_job.smooth.gpu_field==cell_field and shore_job.smooth.gpu_geometry_builds==3 if graphic else shore_job.smooth.gpu_geometry_builds==0)
		stream.ripple_irregular_gpu_cell_field_enabled = false
		stream._publish_irregular(shore_job)
		check("group field restored after raw cell mode",shore_job.smooth.gpu_payload_bytes==group_payload and shore_job.node.material_override.get_shader_parameter("compartment_gpu_cells")==false and shore_job.node.material_override.get_shader_parameter("compartment_gpu_gradients")==graphic)
		stream.ripple_irregular_gpu_gradients_enabled = false
		stream._publish_irregular(shore_job)
		check("legacy GPU field restored",shore_job.smooth.gpu_payload_bytes==legacy_payload and shore_job.node.material_override.get_shader_parameter("compartment_gpu_gradients")==false)
		stream.ripple_irregular_gpu_surface_enabled = false
		stream._publish_irregular(shore_job)
		check("CPU path restored without replacing job",shore_job.node.mesh==shore_mesh and shore_job.node.material_override.get_shader_parameter("compartment_gpu_active")==false)
		stream.ripple_irregular_surface_auto_enabled = true
		stream.ripple_irregular_surface_gpu_source = func(): return 1.0
		stream._publish_irregular(shore_job)
		shore_job.surface_cpu_us = 5000.0
		for i in range(9):
			stream._update_surface_budget(.05)
		check("auto policy promotes on sustained CPU cost only with graphical timing",stream._surface_mode()==(1 if graphic else 0))
		stream._publish_irregular(shore_job)
		check("auto mode publishes selected surface without resetting physics",shore_job.surface_mode==(1 if graphic else 0) and shore_job.node.material_override.get_shader_parameter("compartment_gpu_active")==graphic)
		stream.ripple_irregular_surface_gpu_source = func(): return 100.0
		for i in range(40):
			stream._update_surface_budget(.05)
		stream._publish_irregular(shore_job)
		check("auto GPU pressure restores CPU mesh",stream._surface_mode()==0 and shore_job.node.mesh==shore_mesh and shore_job.node.material_override.get_shader_parameter("compartment_gpu_active")==false)
		stream.ripple_irregular_surface_auto_enabled = false
		stream._update_surface_budget(.05)
		stream.ripple_irregular_gpu_surface_enabled = true
		stream.ripple_irregular_gpu_cell_field_enabled = true
		stream.ripple_irregular_gpu_temporal_enabled = true
		stream._publish_irregular(shore_job)
		stream._publish_irregular(shore_job)
		check("temporal mode blends only on graphical renderer",shore_job.node.material_override.get_shader_parameter("compartment_gpu_temporal")==graphic and shore_job.smooth.gpu_temporal_alpha==(0.0 if graphic else 1.0))
		var temporal_uploads := stream.ripple_irregular_uploads
		shore_job.recheck = 0.0
		stream.step_spill_fx(.001)
		check("streamer advances temporal blend without uploading geometry",stream.ripple_irregular_uploads==temporal_uploads and (shore_job.smooth.gpu_temporal_alpha>0.0 and shore_job.smooth.gpu_temporal_alpha<1.0 if graphic else shore_job.smooth.gpu_temporal_alpha==1.0))
		stream.ripple_irregular_gpu_cubic_enabled = true
		stream._publish_irregular(shore_job)
		shore_job.model.advance(4.0*Stream.Irregular.STEP)
		stream._publish_irregular(shore_job)
		check("cubic temporal uses physical rates only on GPU",shore_job.node.material_override.get_shader_parameter("compartment_gpu_cubic")==graphic and (shore_job.smooth.gpu_payload_bytes==2048 if graphic else shore_job.smooth.gpu_uploads==0))
		stream.ripple_irregular_gpu_conservative_enabled = true
		stream._publish_irregular(shore_job)
		shore_job.model.advance(4.0*Stream.Irregular.STEP)
		stream._publish_irregular(shore_job)
		check("conservative mode publishes component controls only on GPU",shore_job.node.material_override.get_shader_parameter("compartment_gpu_conservative")==graphic and (shore_job.smooth.gpu_payload_bytes==4096 if graphic else shore_job.smooth.gpu_uploads==0))
		stream.ripple_irregular_gpu_conservative_compact_enabled = true
		stream._publish_irregular(shore_job)
		shore_job.model.advance(4.0*Stream.Irregular.STEP)
		stream._publish_irregular(shore_job)
		check("compact conservative mode transmits three floats per wet cell",shore_job.node.material_override.get_shader_parameter("compartment_gpu_conservative_compact")==graphic and (shore_job.smooth.gpu_payload_bytes==shore_job.model.cells.size()*12 and shore_job.node.material_override.get_shader_parameter("compartment_gpu_conservative") if graphic else shore_job.smooth.gpu_uploads==0))
		stream.ripple_irregular_gpu_conservative_compact_enabled = false
		stream.step_spill_fx(.001)
		check("compact toggle clears active blend",not shore_job.node.material_override.get_shader_parameter("compartment_gpu_conservative_compact") and shore_job.smooth.gpu_temporal_alpha==1.0)
		stream.ripple_irregular_gpu_conservative_enabled = false
		stream.step_spill_fx(.001)
		check("conservative toggle clears active blend",not shore_job.node.material_override.get_shader_parameter("compartment_gpu_conservative") and shore_job.smooth.gpu_temporal_alpha==1.0)
		stream.ripple_irregular_gpu_cubic_enabled = false
		stream.step_spill_fx(.001)
		check("cubic toggle clears active cubic blend",not shore_job.node.material_override.get_shader_parameter("compartment_gpu_cubic") and shore_job.smooth.gpu_temporal_alpha==1.0)
		stream.ripple_irregular_gpu_temporal_enabled = false
		stream.step_spill_fx(.001)
		check("streamer disables temporal sampling immediately",shore_job.smooth.gpu_temporal_alpha==1.0 and not shore_job.node.material_override.get_shader_parameter("compartment_gpu_temporal"))
		stream.ripple_irregular_temporal_auto_enabled = true
		stream.ripple_irregular_surface_gpu_source = func(): return 1.0
		stream._publish_irregular(shore_job)
		shore_job.temporal_cpu_us = 100.0
		for i in range(35):
			stream._update_temporal_budget(.05)
		check("temporal auto promotes with sustained headroom",stream._temporal_mode(3)==(1 if graphic else 0))
		stream._publish_irregular(shore_job)
		check("auto temporal publication selects linear path",shore_job.temporal_mode==(1 if graphic else 0) and shore_job.smooth.gpu_temporal_enabled==graphic and not shore_job.smooth.gpu_cubic_enabled)
		stream.ripple_irregular_surface_gpu_source = func(): return 100.0
		for i in range(60):
			stream._update_temporal_budget(.05)
		stream._publish_irregular(shore_job)
		check("auto temporal GPU overload restores baseline",shore_job.temporal_mode==0 and not shore_job.node.material_override.get_shader_parameter("compartment_gpu_temporal"))
		stream.ripple_irregular_coordinated_enabled = true
		stream.ripple_irregular_foam_enabled = true
		stream.ripple_irregular_foam_bubbles_enabled = true
		stream.ripple_irregular_foam_auto_quality_enabled = true
		stream.ripple_irregular_foam_quality = 2
		stream.ripple_irregular_foam_budget.reset(2)
		stream.ripple_irregular_temporal_budget.mode = 3
		var calls := [0]
		stream.ripple_irregular_surface_gpu_source = func(): calls[0] += 1; return 100.0
		for i in range(10):
			stream._update_visual_budgets(.05)
		check("coordinator uses single GPU sample and lowers foam first",calls[0]==(10 if graphic else 0) and stream._effective_foam_quality()==(1 if graphic else 2) and stream._temporal_mode(3)==(3 if graphic else 0))
		for i in range(30):
			stream._update_visual_budgets(.05)
		check("coordinated pressure serializes foam changes",stream._effective_foam_quality()==(0 if graphic else 2) and stream._temporal_mode(3)==(3 if graphic else 0))
		for i in range(30):
			stream._update_visual_budgets(.05)
		check("coordinator lowers temporal only after foam exhausted",stream._temporal_mode(3)==(2 if graphic else 0) and stream._surface_mode()==3)
		stream._publish_irregular(shore_job)
		check("coordinated mode publishes without replacing solver",shore_job.temporal_mode==(2 if graphic else 0) and shore_job.model!=null)
		stream.ripple_irregular_foam_auto_quality_enabled = false
		stream.ripple_irregular_predictive_enabled = true
		stream.ripple_irregular_temporal_budget.mode = 0
		stream.ripple_irregular_temporal_auto_cap = 1
		stream.ripple_irregular_surface_gpu_source = func(): return 1.0
		stream._update_visual_budgets(.05)
		stream._publish_irregular(shore_job)
		shore_job.coordinated_cpu_us = 100.0
		for i in range(35):
			stream._update_visual_budgets(.05)
		check("predictive controller allows first measured trial",stream._temporal_mode(3)==(1 if graphic else 0))
		stream._publish_irregular(shore_job)
		shore_job.coordinated_cpu_us = 2000.0
		for i in range(32):
			stream._update_visual_budgets(.05)
		check("predictive controller records overload and restores baseline",stream._temporal_mode(3)==0 and stream.ripple_irregular_coordinated_budget.rejected.size()==(1 if graphic else 0))
		stream._publish_irregular(shore_job)
		shore_job.coordinated_cpu_us = 100.0
		for i in range(100):
			stream._update_visual_budgets(.05)
		check("predictive controller prevents repeated failed trial",stream._temporal_mode(3)==0 and (stream.ripple_irregular_coordinated_budget.blocked>0 if graphic else stream.ripple_irregular_coordinated_budget.costs.is_empty()))
		stream.ripple_irregular_coordinated_cpu_us = 1200.0
		stream._update_visual_budgets(.05)
		check("budget change invalidates learned costs",stream.ripple_irregular_coordinated_budget.costs.is_empty() and stream.ripple_irregular_coordinated_budget.rejected.is_empty())
		stream.ripple_irregular_predictive_enabled = false
		stream.ripple_irregular_coordinated_enabled = false
		stream.ripple_irregular_temporal_auto_enabled = false
		stream._update_visual_budgets(.05)
		check("independent mode restored and coordination history cleared",stream._coordinated_key.is_empty() and stream.ripple_irregular_coordinated_budget.pending==Vector3i.ZERO)
		var priority_focuses := stream.spill_lod_focuses.duplicate()
		var near_at: Vector3 = shore_job.node.global_position
		var distant_node := MeshInstance3D.new()
		world.add_child(distant_node)
		distant_node.global_position = near_at+Vector3.RIGHT*30.0
		distant_node.material_override = Stream.Interference.make_material([])
		var distant_model := stream._build_irregular(shore_job.spec)
		var distant_smooth := stream._make_irregular_surface()
		distant_smooth.setup(distant_model)
		var distant := {"node":distant_node,"model":distant_model,"smooth":distant_smooth,"spec":shore_job.spec,"published":PackedFloat32Array(),"upload_age":0.0,"material_age":0.0}
		stream.ripple_irregular_jobs["priority_probe"] = distant
		stream.ripple_irregular_priority_enabled = true
		stream.ripple_irregular_temporal_auto_enabled = true
		stream.ripple_irregular_temporal_budget.mode = 3
		stream.ripple_irregular_foam_auto_quality_enabled = true
		stream.ripple_irregular_foam_budget.reset(2)
		stream.spill_lod_focuses.assign([near_at])
		stream._refresh_visual_priorities()
		check("near surface retains full quality and distant surface yields budget",not shore_job.priority_reduced and distant.priority_reduced and stream._job_foam_quality(shore_job)==2 and stream._job_foam_quality(distant)==0)
		check("near 30 Hz and competing far 8 Hz",is_equal_approx(stream._job_visual_period(shore_job),1.0/30.0) and is_equal_approx(stream._job_visual_period(distant),1.0/8.0))
		var near_model = shore_job.model
		var near_energy: float = near_model.energy()
		var far_energy: float = distant_model.energy()
		stream._publish_irregular(shore_job)
		stream._publish_irregular(distant)
		check("two publication paths retain physical state and use local quality",shore_job.model==near_model and near_model.energy()==near_energy and distant_model.energy()==far_energy and shore_job.temporal_mode==(3 if graphic else 0) and distant.temporal_mode==(1 if graphic else 0) and distant_node.material_override.get_shader_parameter("foam_quality")==0)
		# Controlled costs: both 600 us/publication; far contributes 8/30.
		shore_job.surface_mode = 3
		distant.surface_mode = 3
		shore_job.temporal_mode = stream._job_temporal_mode(shore_job,3)
		distant.temporal_mode = stream._job_temporal_mode(distant,3)
		shore_job.coordinated_cpu_us = 600.0
		distant.coordinated_cpu_us = 600.0
		check("shared cost uses cadence-weighted sum instead of maximum",absf(stream._priority_cpu_sample(3)-760.0)<.001)
		distant.upload_age = .6
		check("stale distant cost prevents speculative promotion",stream._priority_cpu_sample(3)==0.0)
		distant.upload_age = 0.0
		stream.spill_lod_focuses.assign([near_at+Vector3.RIGHT*10.0])
		stream._refresh_visual_priorities()
		check("distance hysteresis retains far allocation at 20 metres",distant.priority_reduced)
		stream.spill_lod_focuses.assign([distant_node.global_position])
		stream._refresh_visual_priorities()
		check("moving focus transfers priority between surfaces",shore_job.priority_reduced and not distant.priority_reduced and stream._job_foam_quality(shore_job)==0 and stream._job_foam_quality(distant)==2)
		stream.ripple_irregular_temporal_auto_enabled = false
		stream.ripple_irregular_foam_auto_quality_enabled = false
		stream.ripple_irregular_gpu_temporal_enabled = true
		stream.ripple_irregular_gpu_cubic_enabled = true
		stream.ripple_irregular_gpu_conservative_enabled = true
		check("priority never overrides manual temporal and foam quality",stream._job_temporal_mode(shore_job,3)==(3 if graphic else 0) and stream._job_foam_quality(shore_job)==2)
		stream.ripple_irregular_gpu_temporal_enabled = false
		stream.ripple_irregular_gpu_cubic_enabled = false
		stream.ripple_irregular_gpu_conservative_enabled = false
		stream.spill_lod_focuses.assign([near_at,distant_node.global_position])
		stream._refresh_visual_priorities()
		check("multiple player focuses preserve both nearby surfaces",not shore_job.priority_reduced and not distant.priority_reduced and is_equal_approx(stream._job_visual_period(shore_job),1.0/30.0) and is_equal_approx(stream._job_visual_period(distant),1.0/30.0))
		stream.ripple_irregular_stagger_enabled = true
		var near_id: String = shore_job.spec.id
		var schedule_jobs := {near_id:shore_job,"priority_probe":distant}
		var scheduled_counts := {near_id:0,"priority_probe":0}
		var initial_deferrals := stream.ripple_irregular_stagger_deferrals
		var serial := true
		var max_age := 0.0
		for scheduled_job in schedule_jobs.values():
			stream._publish_irregular(scheduled_job)
		# Synchronized 30 Hz demands at a 60 Hz render cadence.
		for frame in range(120):
			var ready := {}
			for scheduled_id in schedule_jobs:
				var scheduled_job: Dictionary = schedule_jobs[scheduled_id]
				scheduled_job.upload_age += 1.0/60.0
				scheduled_job.material_age += 1.0/60.0
				if scheduled_job.upload_age+1e-8>=stream._job_visual_period(scheduled_job):
					ready[scheduled_id] = true
			var prior_uploads := stream.ripple_irregular_uploads
			stream._dispatch_visual_publications(ready)
			serial = serial and stream.ripple_irregular_uploads-prior_uploads<=1
			for scheduled_id in schedule_jobs:
				var scheduled_job: Dictionary = schedule_jobs[scheduled_id]
				max_age = maxf(max_age,scheduled_job.upload_age)
				if scheduled_job.upload_age==0.0:
					scheduled_counts[scheduled_id] += 1
		print("STAGGER_COUNTS=",scheduled_counts," MAX_AGE=",max_age)
		check("stagger serializes synchronized publications at 60 Hz",serial and stream.ripple_irregular_stagger_peak_due==2 and stream.ripple_irregular_stagger_deferrals>initial_deferrals)
		check("both surfaces retain nominal cadence without starvation",scheduled_counts[near_id]>=59 and scheduled_counts["priority_probe"]>=59 and max_age<=1.0/30.0+1e-8 and stream.ripple_irregular_stagger_deadline_misses==0)
		check("visual dispatch never advances hydraulic state",near_model.energy()==near_energy and distant_model.energy()==far_energy)
		shore_job.upload_age = .04
		distant.material_age = .26
		var material_before := stream.ripple_irregular_material_uploads
		var geometry_before := stream.ripple_irregular_uploads
		stream._dispatch_visual_publications({near_id:true,"priority_probe":false})
		check("overdue material publication gets deadline priority",distant.material_age==0.0 and shore_job.upload_age==.04 and stream.ripple_irregular_material_uploads==material_before+1 and stream.ripple_irregular_uploads==geometry_before)
		shore_job.upload_age = .26
		distant.upload_age = .28
		var missed_before := stream.ripple_irregular_stagger_deadline_misses
		stream._dispatch_visual_publications({near_id:true,"priority_probe":true})
		check("saturated deadline is counted and oldest job wins",distant.upload_age==0.0 and shore_job.upload_age==.26 and stream.ripple_irregular_stagger_deadline_misses==missed_before+1)
		stream._dispatch_visual_publications({near_id:true,"missing_probe":true})
		check("removed candidates are ignored and remaining work served",shore_job.upload_age==0.0)
		stream.ripple_irregular_stagger_cost_enabled = true
		stream.ripple_irregular_stagger_budget_us = 1000000.0
		shore_job.upload_age = .05
		distant.upload_age = .05
		stream._dispatch_visual_publications({near_id:true,"priority_probe":true})
		check("unmeasured second publication waits for calibration",int(shore_job.upload_age==0.0)+int(distant.upload_age==0.0)==1 and stream.ripple_irregular_stagger_last_cost_us>0.0)
		shore_job.upload_age = .05
		distant.upload_age = .05
		stream._dispatch_visual_publications({"priority_probe":true})
		stream._dispatch_visual_publications({near_id:true})
		check("both geometry costs are measured independently",is_finite(stream._visual_cost_estimate(shore_job,true)) and is_finite(stream._visual_cost_estimate(distant,true)) and not is_finite(stream._visual_cost_estimate(distant,false)))
		shore_job.upload_age = .05
		distant.upload_age = .05
		stream._dispatch_visual_publications({near_id:true,"priority_probe":true})
		check("ample budget serves both calibrated publications",shore_job.upload_age==0.0 and distant.upload_age==0.0 and stream.ripple_irregular_stagger_last_cost_us>0.0)
		stream.ripple_irregular_stagger_budget_us = 1.0
		shore_job.upload_age = .06
		distant.upload_age = .05
		var budget_overruns := stream.ripple_irregular_stagger_budget_overruns
		stream._dispatch_visual_publications({near_id:true,"priority_probe":true})
		check("tight budget preserves progress and defers optional work",shore_job.upload_age==0.0 and distant.upload_age==.05 and stream.ripple_irregular_stagger_budget_overruns>=budget_overruns)
		shore_job.upload_age = .27
		distant.upload_age = .28
		var urgent_bypasses := stream.ripple_irregular_stagger_urgent_bypasses
		stream._dispatch_visual_publications({near_id:true,"priority_probe":true})
		check("expired deadline bypasses soft budget",shore_job.upload_age==0.0 and distant.upload_age==0.0 and stream.ripple_irregular_stagger_urgent_bypasses==urgent_bypasses+1)
		stream._dispatch_visual_publications({"priority_probe":false})
		check("material-only publication maintains separate cost estimate",is_finite(stream._visual_cost_estimate(distant,false)) and is_finite(stream._visual_cost_estimate(distant,true)))
		stream.ripple_irregular_foam_quality = 1
		check("changed quality invalidates publication estimates",not is_finite(stream._visual_cost_estimate(distant,true)) and not is_finite(stream._visual_cost_estimate(distant,false)))
		stream.ripple_irregular_foam_quality = 2
		stream.ripple_irregular_stagger_cost_enabled = false
		print("STAGGER_COST_PEAK_US=",stream.ripple_irregular_stagger_peak_cost_us," BUDGET_OVERRUNS=",stream.ripple_irregular_stagger_budget_overruns," URGENT_BYPASSES=",stream.ripple_irregular_stagger_urgent_bypasses)
		stream.spill_lod_focuses.assign([distant_node.global_position])
		stream._refresh_visual_priorities()
		stream.ripple_irregular_jobs.erase("priority_probe")
		distant_node.free()
		stream._refresh_visual_priorities()
		check("lone distant surface restores ordinary 12 Hz tier",not shore_job.priority_reduced and is_equal_approx(stream._job_visual_period(shore_job),1.0/12.0))
		stream.spill_lod_focuses.assign([])
		stream._refresh_visual_priorities()
		check("no focus restores ordinary near tier",not shore_job.distance_far and is_equal_approx(stream._job_visual_period(shore_job),1.0/30.0))
		stream.ripple_irregular_priority_enabled = false
		stream.ripple_irregular_temporal_auto_enabled = false
		stream.ripple_irregular_foam_auto_quality_enabled = false
		stream.spill_lod_focuses.assign(priority_focuses)
		stream._refresh_visual_priorities()
		stream.ripple_irregular_gpu_cell_field_enabled = false
		stream.ripple_irregular_gpu_surface_enabled = false
		stream._publish_irregular(shore_job)
		var stagger_steps := stream.ripple_irregular_steps
		var stagger_publications := stream.ripple_irregular_stagger_publications
		shore_job.upload_age = .25
		shore_job.recheck = 0.0
		stream.step_spill_fx(1.0/120.0)
		check("real streamer advances physics and dispatches due visual work",stream.ripple_irregular_steps==stagger_steps+1 and stream.ripple_irregular_stagger_publications==stagger_publications+1)
		stream.ripple_irregular_stagger_enabled = false
		stream.ripple_irregular_packed_sweep_enabled = true
		stream.ripple_irregular_foam_enabled = false
		stream.ripple_irregular_particles_enabled = false
		stream.ripple_irregular_circulation_enabled = false
		shore_job.recheck = 0.0
		var packed_steps: int = shore_job.model.packed_sweep_steps
		stream.step_spill_fx(1.0/120.0)
		check("streamer opts into packed physical sweep",shore_job.model.packed_sweep_steps==packed_steps+1 and shore_job.model.packed_sweep_enabled)
		stream.ripple_irregular_packed_sweep_enabled = false
		stream.step_spill_fx(1.0/120.0)
		check("streamer restores reference physical sweep",shore_job.model.packed_sweep_steps==packed_steps+1 and not shore_job.model.packed_sweep_enabled)
		if args.size()==1:
			stream.set_process(false)
			var mat := StandardMaterial3D.new()
			mat.albedo_color = Color("#42656e")
			mat.roughness = .18
			for i in range(2):
				var tile := MeshInstance3D.new()
				var plane := PlaneMesh.new()
				plane.size = Vector2(.48,.24) if i==0 else Vector2(.24,.24)
				tile.mesh = plane
				tile.material_override = mat
				world.add_child(tile)
				tile.global_position = Vector3(p.x-(.12 if i==1 else 0.0),surface,p.y+(-.12 if i==0 else .12))
			for i in range(5):
				await process_frame
			await RenderingServer.frame_post_draw
			check("shoreline overlay rendered",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_shore_v81.png"))==OK)
	else:
		check("animated shore reuses cached distances and mesh",false)
		check("GPU surface opt-in selects renderer-specific path",false)
		check("GPU publication reuses mesh and field texture",false)
		check("compact GPU mode reduces payload or selects headless fallback",false)
		check("compact GPU mode reuses static stencil",false)
		check("cell field selects raw hydraulic heights",false)
		check("cell field retains static mapping and texture",false)
		check("group field restored after raw cell mode",false)
		check("legacy GPU field restored",false)
		check("CPU path restored without replacing job",false)
		check("auto policy promotes on sustained CPU cost only with graphical timing",false)
		check("auto mode publishes selected surface without resetting physics",false)
		check("auto GPU pressure restores CPU mesh",false)
		check("temporal mode blends only on graphical renderer",false)
		check("streamer advances temporal blend without uploading geometry",false)
		check("cubic temporal uses physical rates only on GPU",false)
		check("conservative mode publishes component controls only on GPU",false)
		check("compact conservative mode transmits three floats per wet cell",false)
		check("compact toggle clears active blend",false)
		check("conservative toggle clears active blend",false)
		check("cubic toggle clears active cubic blend",false)
		check("streamer disables temporal sampling immediately",false)
		check("temporal auto promotes with sustained headroom",false)
		check("auto temporal publication selects linear path",false)
		check("auto temporal GPU overload restores baseline",false)
		check("coordinator uses single GPU sample and lowers foam first",false)
		check("coordinated pressure serializes foam changes",false)
		check("coordinator lowers temporal only after foam exhausted",false)
		check("coordinated mode publishes without replacing solver",false)
		check("predictive controller allows first measured trial",false)
		check("predictive controller records overload and restores baseline",false)
		check("predictive controller prevents repeated failed trial",false)
		check("budget change invalidates learned costs",false)
		check("independent mode restored and coordination history cleared",false)
		check("near surface retains full quality and distant surface yields budget",false)
		check("near 30 Hz and competing far 8 Hz",false)
		check("two publication paths retain physical state and use local quality",false)
		check("shared cost uses cadence-weighted sum instead of maximum",false)
		check("stale distant cost prevents speculative promotion",false)
		check("distance hysteresis retains far allocation at 20 metres",false)
		check("moving focus transfers priority between surfaces",false)
		check("priority never overrides manual temporal and foam quality",false)
		check("multiple player focuses preserve both nearby surfaces",false)
		check("lone distant surface restores ordinary 12 Hz tier",false)
		check("no focus restores ordinary near tier",false)
		check("stagger serializes synchronized publications at 60 Hz",false)
		check("both surfaces retain nominal cadence without starvation",false)
		check("visual dispatch never advances hydraulic state",false)
		check("overdue material publication gets deadline priority",false)
		check("saturated deadline is counted and oldest job wins",false)
		check("removed candidates are ignored and remaining work served",false)
		check("unmeasured second publication waits for calibration",false)
		check("both geometry costs are measured independently",false)
		check("ample budget serves both calibrated publications",false)
		check("tight budget preserves progress and defers optional work",false)
		check("expired deadline bypasses soft budget",false)
		check("material-only publication maintains separate cost estimate",false)
		check("changed quality invalidates publication estimates",false)
		check("real streamer advances physics and dispatches due visual work",false)
		check("streamer opts into packed physical sweep",false)
		check("streamer restores reference physical sweep",false)
		if args.size()==1:
			check("shoreline overlay rendered",false)
	stream.refresh_many([])
	check("chunk unload releases irregular state",stream.ripple_irregular_jobs.is_empty())
	check("cosmetic simulation preserves save and collision query count",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	print("RIPPLE_IRREGULAR_V80 builds=",stream.ripple_irregular_builds," uploads=",stream.ripple_irregular_uploads," steps=",stream.ripple_irregular_steps," samples=",stream.ripple_irregular_samples)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==(130 if args.size()==1 else 128) and failures==0 else 1)
