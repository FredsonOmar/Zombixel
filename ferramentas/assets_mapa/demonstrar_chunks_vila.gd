extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://assets/3d/mapas/colecao_vila_stream_preview.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_stream_save.gd")
const Rig = preload("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd")
var checks := 0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func _run() -> void:
	var layout := Layout.new()
	layout.generate(12345)
	var before := layout.to_dict()
	var world := Node3D.new()
	root.add_child(world)
	var stream := Stream.new()
	# Deterministic legacy fixtures; online controller is exercised separately.
	stream.spill_auto_enabled = false
	stream.spill_visual_enabled = false
	stream.spill_fx_enabled = false
	stream.layout = layout
	world.add_child(stream)
	if not stream.prepare():
		quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var render := args.size()==1
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 12.0
	camera.far = 160.0
	camera.make_current()
	var rig := Rig.new()
	if render:
		rig.setup(world)
		rig.set_time(840)
	for district in ["residential","commercial","hospital"]:
		var group := stream.proposals.filter(func(e): return e.district==district)
		var site: Rect2 = group[0].site
		var center := site.get_center()
		var focus := Vector3(center.x,layout.height_at(center),center.y)
		stream.refresh(focus)
		await physics_frame
		await physics_frame
		check(district+" real chunks",stream.chunks.size()==9 and stream.building_nodes.size()>0)
		for entry in group:
			var node: Node3D = stream.preview_instances.get(entry.id)
			check(entry.id+" resident",is_instance_valid(node) and node.get_parent()==stream.chunks[entry.chunk] and node.global_position.distance_to(entry.position)<.001)
			var body := node.get_node("FixedCollision") as StaticBody3D
			var collider := body.get_child(0) as CollisionShape3D
			var q := PhysicsRayQueryParameters3D.create(collider.global_position+Vector3.UP*3,collider.global_position-Vector3.UP*3,1)
			var excludes: Array[RID] = []
			for moving in node.find_children("*","AnimatableBody3D",true,false):
				excludes.append(moving.get_rid())
			q.exclude = excludes
			var hit := world.get_world_3d().direct_space_state.intersect_ray(q)
			check(entry.id+" collision",hit.get("collider")==body)
		if render:
			camera.size = 10.0
			camera.position = focus+Vector3(7,10,10)
			camera.look_at(focus+Vector3.UP*.4)
			for i in range(10):
				await process_frame
			await RenderingServer.frame_post_draw
			check(district+" capture",root.get_texture().get_image().save_png(args[0].path_join(district+".png"))==OK)
		var distant := focus+Vector3(0,0,layout.CHUNK*3)
		stream.refresh(distant)
		await physics_frame
		check(district+" unload",group.all(func(e):return not stream.preview_instances.has(e.id)))
		stream.refresh(focus)
		await physics_frame
		check(district+" reload",group.all(func(e):return stream.preview_instances.has(e.id)))
	check("campaign data unchanged",layout.to_dict()==before)
	await _validate_shared_residency(stream,layout)
	await _validate_state(stream)
	await _validate_disk(stream)
	world.queue_free()
	await process_frame
	await process_frame
	print("STREAM_PREVIEW_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==(652 if render else 626) else 1)

func _focuses(entries: Array[Dictionary]) -> Array[Vector3]:
	var result: Array[Vector3] = []
	for district in ["residential","commercial","hospital"]:
		for entry in entries:
			if entry.district==district:
				var center: Vector2 = entry.site.get_center()
				result.append(Vector3(center.x,entry.position.y,center.y))
				break
	return result

func _validate_shared_residency(stream: Stream, first: Layout) -> void:
	var templates_id := stream.templates.get_instance_id()
	for seed_value in [12345,42,20261206]:
		var layout := first if seed_value!=42 else Layout.new()
		layout.generate(seed_value)
		var before := layout.to_dict()
		var expected := Stream.Placement.propose(layout)
		var focuses := _focuses(expected)
		stream.layout = layout
		var humans: Array[Vector3] = [focuses[0],focuses[1]]
		var allies: Array[Vector3] = [focuses[2],focuses[2]]
		stream.refresh_with_allies(humans,allies)
		await physics_frame
		check("seed %s recalculated" % seed_value,stream.proposals==expected and expected.size()==7)
		check("seed %s shared chunks" % seed_value,stream.chunks.size()<=27 and stream.preview_instances.size()==7)
		check("seed %s template reused" % seed_value,stream.templates.get_instance_id()==templates_id)
		for entry in expected:
			var node: Node3D = stream.preview_instances.get(entry.id)
			check("seed %s %s unique resident" % [seed_value,entry.id],is_instance_valid(node) and node.get_parent()==stream.chunks.get(entry.chunk) and node.global_position.distance_to(entry.position)<.001 and node.get_parent().get_node_or_null(NodePath(entry.id))==node)
		var retained: Dictionary = stream.preview_instances.duplicate()
		stream.refresh_with_allies(humans,[])
		await physics_frame
		check("seed %s ally unload" % seed_value,stream.preview_instances.size()==4 and expected.filter(func(e):return e.district=="hospital").all(func(e):return not is_instance_valid(retained[e.id])))
		check("seed %s human retention" % seed_value,expected.filter(func(e):return e.district!="hospital").all(func(e):return stream.preview_instances.get(e.id)==retained[e.id]))
		stream.refresh_with_allies(humans,allies,true)
		await physics_frame
		check("seed %s force rebuild" % seed_value,stream.preview_instances.size()==7 and expected.all(func(e):return not is_instance_valid(retained[e.id]) and is_instance_valid(stream.preview_instances.get(e.id))))
		stream.refresh_many([])
		await physics_frame
		check("seed %s complete unload and unchanged layout" % seed_value,stream.chunks.is_empty() and stream.preview_instances.is_empty() and layout.to_dict()==before)

func _validate_state(stream: Stream) -> void:
	stream.set_physics_process(false)
	var focuses := _focuses(stream.proposals)
	stream.refresh_many(focuses)
	await physics_frame
	await physics_frame
	var before: Dictionary = stream.layout.to_dict()
	var cabinet := "preview_apoio_armario"
	var crate := "preview_apoio_caixa"
	var bin_id := "preview_servico_contentor"
	var cart_id := "preview_servico_carrinho"
	var cabinet_node: Node3D = stream.preview_instances[cabinet]
	var crate_node: Node3D = stream.preview_instances[crate]
	var bin_node: Node3D = stream.preview_instances[bin_id]
	var cart_node: Node3D = stream.preview_instances[cart_id]
	var cabinet_pos := cabinet_node.global_position
	var crate_pos := crate_node.global_position
	var bin_pos := bin_node.global_position
	check("closed loot rejected",stream.collect_container(cabinet,cabinet_pos).is_empty())
	check("distant interaction rejected",not stream.toggle_container(cabinet,cabinet_pos+Vector3(10,0,0)))
	check("cabinet opens",stream.toggle_container(cabinet,cabinet_pos))
	stream.step_containers(1.0)
	check("cabinet opened",is_equal_approx(float(stream.container_state[cabinet].fraction),1.0))
	check("cabinet loot granted once",stream.collect_container(cabinet,cabinet_pos)==Stream.Interactions.LOOT.Armario and stream.collect_container(cabinet,cabinet_pos).is_empty())
	var loot := cabinet_node.find_children("Loot_*","MeshInstance3D",true,false)
	check("cabinet loot hidden",not loot.is_empty() and loot.all(func(mesh):return not mesh.visible))
	check("crate and bin toggle",stream.toggle_container(crate,crate_pos) and stream.toggle_container(bin_id,bin_pos))
	stream.step_containers(.2)
	var fraction: float = stream.container_state[crate].fraction
	check("partially open",fraction>.25 and fraction<.35)
	var cart_start := cart_node.global_position
	var travel := stream.push_preview_cart(cart_id,cart_start,.08)
	check("cart moved",absf(travel)>.01 and cart_node.global_position.distance_to(cart_start)>.01)
	var cart_pos := cart_node.global_position
	var wheel := cart_node.find_child("Wheel_L_Back",true,false) as Node3D
	var angle := wheel.rotation.x
	check("cart wheels rolled",absf(angle)>.01)
	check("distant cart rejected",stream.push_preview_cart(cart_id,cart_pos+Vector3(10,0,0),.1)==0.0)
	var saved_inventory: Dictionary = stream.inventory.duplicate()
	stream.refresh_many([])
	await physics_frame
	check("all props unloaded",stream.preview_instances.is_empty())
	stream.step_containers(1.0)
	check("unloaded articulation frozen",is_equal_approx(float(stream.container_state[crate].fraction),fraction))
	check("unloaded interaction rejected",not stream.toggle_container(cabinet,cabinet_pos) and stream.collect_container(cabinet,cabinet_pos).is_empty())
	stream.refresh_many(focuses)
	await physics_frame
	await physics_frame
	cabinet_node = stream.preview_instances[cabinet]
	crate_node = stream.preview_instances[crate]
	cart_node = stream.preview_instances[cart_id]
	loot = cabinet_node.find_children("Loot_*","MeshInstance3D",true,false)
	check("reloaded cabinet empty",not loot.is_empty() and loot.all(func(mesh):return not mesh.visible) and stream.collect_container(cabinet,cabinet_pos).is_empty())
	var cabinet_player := cabinet_node.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
	var crate_player := crate_node.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
	check("reloaded cabinet pose",absf(cabinet_player.current_animation_position-1.1)<.001)
	check("reloaded partial crate pose",absf(crate_player.current_animation_position-1.2*fraction)<.001 and stream.container_state[crate].target==1.0)
	check("cart position and wheels restored",cart_node.global_position.distance_to(cart_pos)<.001 and absf(cart_node.find_child("Wheel_L_Back",true,false).rotation.x-angle)<.001)
	check("inventory survives unload",stream.inventory==saved_inventory)
	stream.step_containers(1.0)
	check("partial movement resumes",stream.collect_container(crate,crate_pos)==Stream.Interactions.LOOT.Caixa and stream.collect_container(bin_id,bin_pos).is_empty())
	stream.refresh_many(focuses,true)
	await physics_frame
	check("forced rebuild preserves loot",stream.container_state[cabinet].claimed and stream.container_state[crate].claimed and stream.inventory.get("bandagem")==3)
	check("layout unchanged after interactions",stream.layout.to_dict()==before)
	var replacement := Layout.new()
	replacement.generate(42)
	stream.layout = replacement
	stream.refresh_many(_focuses(Stream.Placement.propose(replacement)))
	await physics_frame
	check("new world resets preview state",stream.inventory.is_empty() and not stream.container_state[cabinet].claimed and stream.container_state[crate].fraction==0.0 and stream.cart_state.distance==0.0)

func _validate_disk(stream: Stream) -> void:
	var path := OS.get_cache_dir().path_join("zombixel_vila_test_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var cabinet := "preview_apoio_armario"
	var crate := "preview_apoio_caixa"
	var cart := "preview_servico_carrinho"
	var focuses := _focuses(stream.proposals)
	var cabinet_pos: Vector3 = stream.preview_instances[cabinet].global_position
	var crate_pos: Vector3 = stream.preview_instances[crate].global_position
	var cart_start: Vector3 = stream.preview_instances[cart].global_position
	stream.toggle_container(cabinet,cabinet_pos)
	stream.step_containers(1.0)
	stream.collect_container(cabinet,cabinet_pos)
	stream.toggle_container(crate,crate_pos)
	stream.step_containers(.2)
	stream.push_preview_cart(cart,cart_start,.08)
	var saved := Save.snapshot(stream)
	var saved_inventory := stream.inventory.duplicate()
	var cart_pos: Vector3 = stream.cart_state.position
	var cart_distance: float = stream.cart_state.distance
	var world_before: Dictionary = stream.layout.to_dict()
	var seed_value: int = stream.layout.seed_value
	check("disk fixture interacted",saved_inventory.get("kit_medico")==1 and cart_distance!=0.0 and saved.containers[crate].fraction>.25)
	check("disk save",Save.save_file(stream,path)==OK and FileAccess.file_exists(path))
	check("disk overwrite",Save.save_file(stream,path)==OK and not FileAccess.file_exists(path+".tmp"))
	var json := FileAccess.get_file_as_string(path)
	check("disk only authoritative fields",not json.contains("inventory") and not json.contains("position"))
	check("busy load rejected",Save.load_file(stream,path)==ERR_BUSY and Save.snapshot(stream)==saved)
	var parent := stream.get_parent()
	stream.free()
	await physics_frame
	check("old streamer destroyed",not is_instance_valid(stream))
	var restored := Stream.new()
	restored.spill_auto_enabled = false
	restored.spill_visual_enabled = false
	restored.spill_fx_enabled = false
	var layout := Layout.new()
	layout.generate(seed_value)
	restored.layout = layout
	parent.add_child(restored)
	restored.set_physics_process(false)
	check("disk restore fresh streamer",Save.load_file(restored,path)==OK)
	check("disk values restored",Save.snapshot(restored)==saved and restored.inventory==saved_inventory)
	check("disk cart reconstructed",restored.cart_state.position.distance_to(cart_pos)<.001)
	var bad := saved.duplicate(true)
	bad.version = 999
	check("unknown version rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	bad = saved.duplicate(true)
	bad.world.seed = "999"
	check("wrong seed rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	bad = saved.duplicate(true)
	bad.world.manifest = "changed"
	check("changed manifest rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	bad = saved.duplicate(true)
	bad.containers[cabinet].fraction = 1.5
	check("invalid fraction rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	bad = saved.duplicate(true)
	bad.containers["preview_servico_contentor"].claimed = true
	check("fake container loot rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	bad = saved.duplicate(true)
	bad.cart.x = 99999
	check("out of bounds cart rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	bad = saved.duplicate(true)
	bad.inventory = {"agua":999}
	check("injected inventory rejected",Save.restore(restored,bad)==ERR_INVALID_DATA)
	var invalid_path := path+".bad"
	var file := FileAccess.open(invalid_path,FileAccess.WRITE)
	file.store_string("{bad")
	file.close()
	check("corrupt JSON rejected",Save.load_file(restored,invalid_path)==ERR_PARSE_ERROR)
	file = FileAccess.open(invalid_path,FileAccess.WRITE)
	file.store_string("x".repeat(Save.MAX_BYTES+1))
	file.close()
	check("oversize file rejected",Save.load_file(restored,invalid_path)==ERR_INVALID_DATA)
	check("failed loads do not mutate",Save.snapshot(restored)==saved and restored.inventory==saved_inventory)
	restored.refresh_many(focuses)
	await physics_frame
	await physics_frame
	var node: Node3D = restored.preview_instances[cabinet]
	var loot := node.find_children("Loot_*","MeshInstance3D",true,false)
	check("disk reload hides claimed geometry",not loot.is_empty() and loot.all(func(mesh):return not mesh.visible) and restored.collect_container(cabinet,cabinet_pos).is_empty())
	var crate_node: Node3D = restored.preview_instances[crate]
	var player := crate_node.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
	check("disk reload partial pose",absf(player.current_animation_position-1.2*float(saved.containers[crate].fraction))<.001)
	var cart_node: Node3D = restored.preview_instances[cart]
	check("disk reload cart wheels",cart_node.global_position.distance_to(cart_pos)<.001 and absf(cart_node.find_child("Wheel_L_Back",true,false).rotation.x-fposmod(cart_distance/Stream.Interactions.WHEEL_RADIUS,TAU))<.001)
	restored.step_containers(1.0)
	check("disk reload continues action",restored.collect_container(crate,crate_pos)==Stream.Interactions.LOOT.Caixa and restored.inventory.get("bandagem")==3)
	check("disk reload campaign unchanged",layout.to_dict()==world_before)
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(invalid_path)
	await _validate_cart_migration(restored)

func _validate_cart_migration(stream: Stream) -> void:
	var id := "preview_servico_carrinho"
	var original: Dictionary = stream._entry(id)
	var layout = stream.layout
	var before: Dictionary = layout.to_dict()
	var legacy := Save.snapshot(stream)
	legacy.version = 1
	legacy.erase("cart")
	legacy.cart_distance = .08
	stream.refresh_many([])
	check("legacy cart save supported",Save.restore(stream,legacy)==OK and stream.cart_state.position.distance_to(Save.cart_position(original,.08))<.001)
	var fixture := Vector3.INF
	# Controlled fixture on a clear flat boundary in the actual generated map.
	var base: Vector2i = original.chunk
	for dx in range(-2,3):
		for dz in range(-2,3):
			var key := base+Vector2i(dx,dz)
			for offset in range(8,121,4):
				var p := Vector2((key.x+1)*layout.CHUNK-.04,key.y*layout.CHUNK+offset)
				var at := Vector3(p.x,layout.height_at(p),p.y)
				if layout.building_at(p).is_empty() and layout.building_at(p+Vector2(1,0)).is_empty() and stream.cart_ground_valid(at,PI/2) and stream.cart_ground_valid(at+Vector3(.1,0,0),PI/2) and stream.cart_ground_valid(at+Vector3(.5,0,0),PI/2):
					fixture = at
					break
			if fixture.is_finite():
				break
		if fixture.is_finite():
			break
	check("real boundary fixture found",fixture.is_finite())
	if not fixture.is_finite():
		return
	var old_key := stream.cart_chunk(fixture)
	var next_key := old_key+Vector2i.RIGHT
	stream.cart_state = {"position":fixture,"yaw":PI/2,"distance":0.0,"wheels":[0.0,0.0,0.0,0.0],"casters":[0.0,0.0,0.0,0.0]}
	stream.refresh(fixture)
	await physics_frame
	await physics_frame
	var node: Node3D = stream.preview_instances[id]
	var body := node.get_node("FixedCollision") as StaticBody3D
	check("cart belongs to fixture chunk",node.get_parent()==stream.chunks[old_key])
	var rid := body.get_rid()
	var moved := stream.push_preview_cart(id,fixture,.1)
	check("cart crosses boundary by movement",moved>.09 and stream.cart_chunk(node.global_position)==next_key)
	check("same model transferred",stream.preview_instances[id]==node and node.get_parent()==stream.chunks[next_key] and not stream.chunks[old_key].has_node(NodePath(id)))
	check("same collision body transferred",body.get_rid()==rid and body.is_inside_tree())
	var yaw_before: float = stream.cart_state.yaw
	stream.push_preview_cart(id,node.global_position,.02,.02)
	check("cart steering",absf(float(stream.cart_state.yaw)-yaw_before)>.01)
	var obstacle := StaticBody3D.new()
	obstacle.collision_layer = 1
	var obstacle_shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(.06,.7,.5)
	obstacle_shape.shape = box
	obstacle.add_child(obstacle_shape)
	stream.add_child(obstacle)
	obstacle.global_position = node.global_position+Vector3(.48,.5,0)
	await physics_frame
	await physics_frame
	var blocked_state := Save.snapshot(stream)
	check("cart blocked by physical obstacle",stream.push_preview_cart(id,node.global_position,.1)==0.0 and Save.snapshot(stream)==blocked_state)
	obstacle.free()
	var saved := Save.snapshot(stream)
	var position: Vector3 = stream.cart_state.position
	var new_yaw: float = stream.cart_state.yaw
	var phase: float = stream.cart_state.distance
	var wheel_phase: float = stream.cart_state.wheels[0]
	# Only destination chunk remains resident.
	var next_focus := Vector3((next_key.x+1.5)*layout.CHUNK,0,(next_key.y+.5)*layout.CHUNK)
	stream.refresh(next_focus)
	await physics_frame
	check("old chunk gone cart survives",not stream.chunks.has(old_key) and stream.preview_instances[id]==node)
	# Only the former chunk is resident; destination and cart unload.
	var old_focus := Vector3((old_key.x-.5)*layout.CHUNK,0,(old_key.y+.5)*layout.CHUNK)
	stream.refresh(old_focus)
	await physics_frame
	check("destination unload no origin duplicate",not stream.chunks.has(next_key) and not stream.preview_instances.has(id))
	stream.refresh(fixture)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[id]
	check("destination reload pose",node.global_position.distance_to(position)<.001 and absf(node.rotation.y-new_yaw)<.001 and node.get_parent()==stream.chunks[next_key])
	check("destination reload wheel phase",absf(node.find_child("Wheel_L_Back",true,false).rotation.x-wheel_phase)<.001)
	var path := OS.get_cache_dir().path_join("zombixel_cart_migration_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	check("migrated cart saved to disk",Save.save_file(stream,path)==OK)
	stream.refresh_many([])
	check("migrated save accepted",Save.load_file(stream,path)==OK and stream.cart_state.position.distance_to(position)<.001 and absf(float(stream.cart_state.yaw)-new_yaw)<.000001 and absf(float(stream.cart_state.distance)-phase)<.000001 and stream.container_state==saved.containers)
	DirAccess.remove_absolute(path)
	stream.refresh(fixture)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[id]
	check("restored in destination not origin",node.get_parent()==stream.chunks[next_key] and node.global_position.distance_to(position)<.001)
	var q := PhysicsRayQueryParameters3D.create(node.global_position+Vector3.UP*3,node.global_position-Vector3.UP*3,1)
	check("restored collision ray",node.get_world_3d().direct_space_state.intersect_ray(q).get("collider")==node.get_node("FixedCollision"))
	stream.refresh(next_focus)
	await physics_frame
	var unchanged := Save.snapshot(stream)
	check("unloaded neighbor blocks motion",stream.push_preview_cart(id,node.global_position,-.1)==0.0 and Save.snapshot(stream)==unchanged)
	check("migration leaves layout unchanged",layout.to_dict()==before)
	await _validate_cart_dynamics(stream,fixture)

func _validate_cart_dynamics(stream: Stream, fixture: Vector3) -> void:
	var id := stream.CART_ID
	stream.refresh_many([])
	stream.cart_state = {"position":fixture,"yaw":PI/2,"distance":0.0,"wheels":[0.0,0.0,0.0,0.0],"casters":[0.0,0.0,0.0,0.0]}
	stream.refresh(fixture)
	await physics_frame
	await physics_frame
	var node: Node3D = stream.preview_instances[id]
	await _validate_fall_preflight(stream,node)
	await _validate_fall_runtime(stream,node)
	node = stream.preview_instances[id]
	await _validate_auto_tip(stream,node)
	node = stream.preview_instances[id]
	await _validate_spill(stream,node)
	node = stream.preview_instances[id]
	check("dynamics remote input rejected",stream.drive_cart(node.global_position+Vector3(10,0,0),1,0,.1)==0.0 and stream.cart_speed==0.0)
	var first := stream.drive_cart(node.global_position,1,0,.1)
	check("dynamics progressive acceleration",first>0.0 and stream.cart_speed>0.15 and stream.cart_speed<.3)
	var second := stream.drive_cart(node.global_position,1,0,.1)
	check("dynamics second step faster",second>first and stream.cart_speed>.4)
	check("dynamics crosses boundary",stream.cart_chunk(node.global_position)!=stream.cart_chunk(fixture))
	var speed_before := stream.cart_speed
	var coast := stream.drive_cart(node.global_position,0,0,.1)
	check("dynamics coasts after release",coast>0.0 and stream.cart_speed>0.0 and stream.cart_speed<speed_before)
	var yaw_before: float = stream.cart_state.yaw
	stream.drive_cart(node.global_position,1,1,.1)
	check("dynamics steering responds",absf(angle_difference(yaw_before,float(stream.cart_state.yaw)))>.01)
	var angles: Array = stream.cart_state.wheels.duplicate()
	check("dynamics wheels differ in turn",absf(angle_difference(angles[0],angles[2]))>.01)
	check("dynamics four wheels match visual pose",is_equal_approx(float(node.find_child("Wheel_L_Back",true,false).rotation.x),float(angles[0])) and is_equal_approx(float(node.find_child("Wheel_L_Front",true,false).rotation.x),float(angles[1])) and is_equal_approx(float(node.find_child("Wheel_R_Back",true,false).rotation.x),float(angles[2])) and is_equal_approx(float(node.find_child("Wheel_R_Front",true,false).rotation.x),float(angles[3])))
	var before_brake := stream.cart_speed
	stream.drive_cart(node.global_position,0,0,.05,true)
	check("dynamics brake stronger than drag",before_brake-stream.cart_speed>.15)
	stream.drive_cart(node.global_position,0,0,.25,true)
	check("dynamics brake stops",is_zero_approx(stream.cart_speed))
	var reverse := stream.drive_cart(node.global_position,-1,0,.1)
	check("dynamics reverse",reverse<0.0 and stream.cart_speed<0.0)
	var saved := Save.snapshot(stream)
	var position: Vector3 = stream.cart_state.position
	var saved_angles: Array = stream.cart_state.wheels.duplicate()
	var path := OS.get_cache_dir().path_join("zombixel_cart_dynamics_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	check("dynamics save with four wheel phases",Save.save_file(stream,path)==OK)
	stream.refresh_many([])
	check("dynamics unload stops momentum",stream.cart_speed==0.0 and not stream.preview_instances.has(id))
	check("dynamics disk load",Save.load_file(stream,path)==OK and stream.cart_speed==0.0 and stream.cart_state.position.distance_to(position)<.001 and _angles_equal(stream.cart_state.wheels,saved_angles))
	DirAccess.remove_absolute(path)
	var legacy := saved.duplicate(true)
	legacy.version = 2
	legacy.cart.erase("spilled_cargo")
	legacy.cart.erase("wheels")
	legacy.cart.erase("casters")
	legacy.cart.erase("cargo")
	legacy.cart.erase("cargo_offsets")
	legacy.cart.erase("fall_angle")
	legacy.cart.erase("fall_target")
	check("dynamics v2 save migration",Save.restore(stream,legacy)==OK and _angles_equal(stream.cart_state.wheels,Save.legacy_wheels(float(legacy.cart.distance))))
	var bad := saved.duplicate(true)
	bad.cart.wheels[2] = 999.0
	check("dynamics invalid wheel phase rejected",Save.restore(stream,bad)==ERR_INVALID_DATA)
	Save.restore(stream,saved)
	stream.refresh(fixture)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[id]
	check("dynamics visual wheels restored",_angles_equal([node.find_child("Wheel_L_Back",true,false).rotation.x,node.find_child("Wheel_L_Front",true,false).rotation.x,node.find_child("Wheel_R_Back",true,false).rotation.x,node.find_child("Wheel_R_Front",true,false).rotation.x],saved_angles))
	await _validate_suspension(stream,node,saved)

func _angles_equal(a: Array,b: Array) -> bool:
	if a.size()!=4 or b.size()!=4:
		return false
	for i in range(4):
		if absf(angle_difference(float(a[i]),float(b[i])))>.0001:
			return false
	return true

func _validate_suspension(stream: Stream,node: Node3D,saved: Dictionary) -> void:
	var flat := Stream.suspension_pose([0.0,0.0,0.0,0.0])
	check("suspension flat neutral",flat.basis.is_equal_approx(Basis.IDENTITY) and flat.lift==0.0 and flat.travel.all(func(v):return absf(v)<.0001))
	var pitch := Stream.suspension_pose([-.02,.02,-.02,.02])
	check("suspension longitudinal alignment",(pitch.basis*Vector3.BACK).y>0.04)
	var roll := Stream.suspension_pose([-.02,-.02,.02,.02])
	check("suspension lateral alignment",(roll.basis*Vector3.RIGHT).y>0.06)
	var bump := Stream.suspension_pose([0.0,0.0,0.0,.03])
	check("suspension independent residuals",absf(bump.travel[0]-bump.travel[1])>.005)
	var extreme := Stream.suspension_pose([-1.0,1.0,-1.0,1.0])
	check("suspension travel bounded",extreme.travel.all(func(v):return absf(v)<=Stream.SUSPENSION_TRAVEL+.000001) and absf(extreme.basis.get_euler().x)<=Stream.MAX_TILT+.0001)
	var visual := node.get_node("CartVisual") as Node3D
	check("caster four separate pivots",visual.get_node("Caster_0")!=visual.get_node("Caster_1") and visual.get_node("Caster_2")!=visual.get_node("Caster_3"))
	var casters: Array = stream.cart_state.casters.duplicate()
	check("caster save restores orientation",_angles_equal(casters,saved.cart.casters))
	stream.push_preview_cart(stream.CART_ID,node.global_position,.02,.02)
	casters = stream.cart_state.casters.duplicate()
	check("caster steering responds to turn",casters.any(func(v):return absf(v)>.001))
	var turned := Save.snapshot(stream)
	check("caster visual orientation",_angles_equal([visual.get_node("Caster_0").rotation.y,visual.get_node("Caster_1").rotation.y,visual.get_node("Caster_2").rotation.y,visual.get_node("Caster_3").rotation.y],casters))
	stream.refresh_many([])
	check("caster turned state restores",Save.restore(stream,turned)==OK and _angles_equal(stream.cart_state.casters,casters))
	var legacy := saved.duplicate(true)
	legacy.version = 3
	legacy.cart.erase("spilled_cargo")
	legacy.cart.erase("casters")
	legacy.cart.erase("cargo")
	legacy.cart.erase("cargo_offsets")
	legacy.cart.erase("fall_angle")
	legacy.cart.erase("fall_target")
	check("caster v3 migration",Save.restore(stream,legacy)==OK and stream.cart_state.casters==[0.0,0.0,0.0,0.0])
	var bad := saved.duplicate(true)
	bad.cart.casters[0] = 999
	check("caster invalid angle rejected",Save.restore(stream,bad)==ERR_INVALID_DATA)
	var slope := Vector3.INF
	var layout = stream.layout
	for x in range(1400,1850,16):
		for z in range(-1000,1000,32):
			var p := Vector2(x,z)
			var at := Vector3(p.x,layout.height_at(p),p.y)
			var pose := stream.ground_pose(at,0.0)
			if stream.cart_ground_valid(at,0.0) and pose.basis.get_euler().length()>.005:
				slope = at
				break
		if slope.is_finite():
			break
	check("suspension real slope found",slope.is_finite())
	if not slope.is_finite():
		return
	stream.cart_state.position = slope
	stream.cart_state.yaw = 0.0
	stream.refresh(slope)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[stream.CART_ID]
	visual = node.get_node("CartVisual")
	var expected := stream.ground_pose(slope,0.0)
	check("suspension real terrain visual tilt",visual.basis.is_equal_approx(expected.basis) and visual.basis.get_euler().length()>.005)
	check("suspension collision stays upright",node.get_node("FixedCollision").global_basis.is_equal_approx(Basis.IDENTITY) and node.global_position.distance_to(slope)<.001)
	await _validate_load_transfer(stream,node)
	await _validate_surface(stream)
	await _validate_traction(stream)
	await _validate_cargo(stream)
	await _validate_cargo_shift(stream)
	await _validate_support(stream)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 3.6
		camera.global_position = slope+Vector3(3.4,2.6,4.0)
		camera.look_at(slope+Vector3.UP*.5)
		for i in range(10):
			await process_frame
		await RenderingServer.frame_post_draw
		check("suspension actual slope capture",root.get_texture().get_image().save_png(args[0].path_join("cart_support_v22.png"))==OK)

func _validate_load_transfer(stream: Stream,node: Node3D) -> void:
	var visual := node.get_node("CartVisual") as Node3D
	var forks_ok := true
	var i := 0
	for side in ["L","R"]:
		for axle in ["Back","Front"]:
			var pivot := visual.get_node("Caster_%s" % i) as Node3D
			var fork := pivot.get_node_or_null("ForkPivot_"+side+"_"+axle) as Node3D
			forks_ok = forks_ok and fork!=null and fork.find_children("*","MeshInstance3D",true,false).size()>0 and pivot.has_node("Wheel_"+side+"_"+axle)
			i += 1
	check("load four real articulated forks",forks_ok)
	stream.reset_cart_load()
	stream.step_cart_load(2.2,0.0,.016)
	check("load gradual onset",stream.load_tilt.x<0.0 and absf(stream.load_tilt.x)<.01)
	for j in range(30):
		stream.step_cart_load(2.2,0.0,1.0/60.0)
	check("load acceleration pitches back",stream.load_tilt.x<-.03 and absf(stream.load_tilt.x)<=Stream.LOAD_LIMIT)
	var before := stream.load_tilt.x
	for j in range(30):
		stream.step_cart_load(-3.8,0.0,1.0/60.0)
	check("load brake reverses pitch",before<0.0 and stream.load_tilt.x>.03)
	for j in range(30):
		stream.step_cart_load(0.0,1.5,1.0/60.0)
	check("load lateral weight transfer",stream.load_tilt.y>.02)
	stream._apply_cart(node)
	var ground := stream.ground_pose(stream.cart_state.position,float(stream.cart_state.yaw))
	check("load visible chassis roll",absf(angle_difference(visual.basis.get_euler().z,ground.basis.get_euler().z))>.01)
	var travel_ok := true
	for j in range(4):
		var pivot := visual.get_node("Caster_%s" % j) as Node3D
		var rest: Vector3 = pivot.get_meta("rest")
		travel_ok = travel_ok and absf(pivot.position.y-rest.y)<=Stream.SUSPENSION_TRAVEL+.0001
	check("load compensated wheel travel bounded",travel_ok)
	for j in range(120):
		stream.step_cart_load(0.0,0.0,1.0/60.0)
	check("load settles without perpetual oscillation",stream.load_tilt.length()<.0001 and stream.load_velocity.length()<.0001)
	stream.reset_cart_load()
	stream.step_cart_load(2.2,1.0,.2)
	var whole := stream.load_tilt
	stream.reset_cart_load()
	for j in range(12):
		stream.step_cart_load(2.2,1.0,1.0/60.0)
	check("load substep invariant",stream.load_tilt.distance_to(whole)<.00001)
	var saved := Save.snapshot(stream)
	var legacy := saved.duplicate(true)
	legacy.world.manifest = Save.PRE_FORK_MANIFEST
	stream.refresh_many([])
	check("load old manifest compatibility",Save.restore(stream,legacy)==OK)
	check("load reset transient tilt",stream.load_tilt==Vector2.ZERO and stream.load_velocity==Vector2.ZERO)
	stream.refresh(stream.cart_state.position)
	await physics_frame
	await physics_frame

func _validate_surface(stream: Stream) -> void:
	var layout = stream.layout
	var slope: Vector3 = stream.cart_state.position
	var node: Node3D = stream.preview_instances[stream.CART_ID]
	var road: Dictionary = layout.road_segments[0]
	var mid: Vector2 = (road.a+road.b)*.5
	var pavement := stream.cart_surface(Vector3(mid.x,layout.height_at(mid),mid.y))
	var rough := stream.cart_surface(slope)
	check("surface road matches rendered asphalt",pavement.is_equal_approx(Stream.SURFACES.asphalt))
	check("surface real rough terrain higher resistance",rough.x>pavement.x and rough.y>pavement.y)
	var asphalt_speed := Stream.surface_speed(1.0,0.0,false,pavement.x,0.0,.5)
	var rough_speed := Stream.surface_speed(1.0,0.0,false,rough.x,0.0,.5)
	check("surface rough terrain slows more",rough_speed<asphalt_speed and rough_speed>0)
	var down := Stream.surface_speed(.5,0.0,false,.22,-.065,.25)
	var up := Stream.surface_speed(.5,0.0,false,.22,.065,.25)
	check("surface gravity downhill uphill",down>.5 and up<.5)
	check("surface downhill starts from rest",Stream.surface_speed(0,0,false,.22,-.065,.25)>0.0)
	check("surface gentle slope held by rolling resistance",is_zero_approx(Stream.surface_speed(0,0,false,.42,.01,.25)))
	check("surface speed cap",is_equal_approx(Stream.surface_speed(Stream.MAX_COAST_SPEED,0,false,.22,-.07,.25),Stream.MAX_COAST_SPEED))
	check("surface brake holds downhill",is_zero_approx(Stream.surface_speed(0,0,true,.22,-.07,.25)))
	check("surface reversing grade sign",is_equal_approx(Stream.surface_speed(-.5,0,false,.22,.065,.25),-down))
	var samples := []
	for i in range(4):
		samples.append(Stream.wheel_rumble(slope,0.0,i,rough.y))
	check("surface rumble independent bounded",samples.all(func(v):return absf(v)<=rough.y+.000001) and absf(samples[0]-samples[2])>.00001)
	check("surface rumble deterministic and stationary zero",samples[0]==Stream.wheel_rumble(slope,0.0,0,rough.y) and Stream.wheel_rumble(slope,0.0,0,0)==0.0)
	# Select the steepest of the four axial headings at the real terrain fixture.
	var yaw := 0.0
	for heading in [PI/2,PI,-PI/2]:
		if stream.cart_grade(slope,heading)<stream.cart_grade(slope,yaw):
			yaw = heading
	check("surface measured real downhill grade",stream.cart_grade(slope,yaw)<-.003 and stream.cart_grade(slope,yaw+PI)>.003)
	stream.cart_state.yaw = yaw
	stream._apply_cart(node)
	await physics_frame
	await physics_frame
	var start := node.global_position
	var moved := stream.drive_cart(start,1,0,.2)
	check("surface actual slope movement",moved>.02 and node.global_position.distance_to(start)>.02 and not stream.cart_blocked)
	check("surface moving follows real ground",absf(node.global_position.y-layout.height_at(Vector2(node.global_position.x,node.global_position.z)))<.001)
	check("surface motion generates rumble",stream.roughness>0 and stream.roughness<=rough.y+.0001)
	var position := node.global_position
	stream.refresh_many([])
	check("surface unload resets transient vibration",stream.roughness==0.0 and stream.cart_speed==0.0)
	stream.refresh(position)
	await physics_frame
	await physics_frame

func _validate_traction(stream: Stream) -> void:
	var asphalt: Vector2 = Stream.SURFACES.asphalt
	var field: Vector2 = Stream.SURFACES.field
	var dry := Stream.traction_profile(asphalt,0.0)
	var wet := Stream.traction_profile(asphalt,1.0)
	var soil_dry := Stream.traction_profile(field,0.0)
	var soil_wet := Stream.traction_profile(field,1.0)
	check("traction wet asphalt loses lateral grip",wet.y<dry.y*.3 and wet.x==dry.x)
	check("traction wet soil increases rolling resistance",soil_wet.x>soil_dry.x and soil_wet.y<soil_dry.y)
	check("traction wet braking weaker",Stream.surface_speed(1.4,0,true,wet.x,0,.2,wet.z)>Stream.surface_speed(1.4,0,true,dry.x,0,.2,dry.z))
	check("traction interpolates moisture",Stream.traction_profile(asphalt,.5).y<dry.y and Stream.traction_profile(asphalt,.5).y>wet.y)
	check("traction moisture clamps",Stream.traction_profile(field,5.0)==soil_wet and Stream.traction_profile(field,-1.0)==soil_dry)
	var dt := 1.0/60.0
	var turn := 1.25*dt
	check("traction dry turn grips",is_zero_approx(Stream.lateral_step(0,1.4,turn,0,dry.y,dt)))
	check("traction wet turn slides outward",Stream.lateral_step(0,1.4,turn,0,wet.y,dt)<-.005)
	check("traction mirrored turn mirrors slide",is_equal_approx(Stream.lateral_step(0,1.4,-turn,0,wet.y,dt),-Stream.lateral_step(0,1.4,turn,0,wet.y,dt)))
	check("traction lateral velocity bounded",absf(Stream.lateral_step(-10,1.4,turn,0,wet.y,dt))<=Stream.MAX_LATERAL_SPEED)
	check("traction cross slope slides toward lower side",Stream.lateral_step(0,0,0,-.12,soil_wet.y,.1)>0)
	check("traction dry recovery faster",absf(Stream.lateral_step(.4,0,0,0,dry.y,.05))<absf(Stream.lateral_step(.4,0,0,0,wet.y,.05)))
	stream.set_preview_wetness(.35)
	check("traction preview moisture input",is_equal_approx(stream.cart_wetness(Vector3.ZERO),.35))
	stream.moisture_source = func(p: Vector3): return .9 if p.x>0 else .1
	check("traction spatial moisture provider",is_equal_approx(stream.cart_wetness(Vector3.RIGHT),.9) and is_equal_approx(stream.cart_wetness(Vector3.LEFT),.1))
	stream.moisture_source = func(_p: Vector3): return NAN
	check("traction invalid provider falls back",is_equal_approx(stream.cart_wetness(Vector3.ZERO),.35))
	stream.moisture_source = Callable()
	var node: Node3D = stream.preview_instances[stream.CART_ID]
	var before := Save.snapshot(stream)
	var start: Vector3 = node.global_position
	stream.set_preview_wetness(0)
	stream.cart_speed = Stream.Interactions.CART_SPEED
	stream.drive_cart(start,1,1,.15)
	var dry_slip := absf(stream.lateral_speed)
	stream.refresh_many([])
	Save.restore(stream,before)
	stream.refresh(start)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[stream.CART_ID]
	stream.set_preview_wetness(1)
	stream.cart_speed = Stream.Interactions.CART_SPEED
	var forward := stream.drive_cart(start,1,1,.15)
	check("traction real wet turn slides more than dry",forward>.1 and not stream.cart_blocked and absf(stream.lateral_speed)>dry_slip+.02)
	var old_position := node.global_position
	var right := Vector3.RIGHT.rotated(Vector3.UP,float(stream.cart_state.yaw))
	check("traction lateral motion moves actual model",stream._try_cart_motion(node,0,0,.04) and (node.global_position-old_position).dot(right)>.035)
	var body := node.get_node("FixedCollision") as StaticBody3D
	var shape := body.get_child(0) as CollisionShape3D
	var box := shape.shape as BoxShape3D
	var obstacle := StaticBody3D.new()
	obstacle.collision_layer = 1
	var obstacle_shape := CollisionShape3D.new()
	var obstacle_box := BoxShape3D.new()
	obstacle_box.size = Vector3(.03,.5,.4)
	obstacle_shape.shape = obstacle_box
	obstacle.add_child(obstacle_shape)
	stream.add_child(obstacle)
	obstacle.rotation.y = stream.cart_state.yaw
	obstacle.global_position = shape.global_position+right*(box.size.x*.5+.025)
	await physics_frame
	await physics_frame
	var blocked := Save.snapshot(stream)
	check("traction lateral sweep stops at obstacle",not stream._try_cart_motion(node,0,0,.06) and Save.snapshot(stream)==blocked)
	obstacle.free()
	stream.refresh_many([])
	check("traction unload clears slide",stream.lateral_speed==0 and stream.cart_speed==0)
	Save.restore(stream,before)
	stream.set_preview_wetness(0)
	stream.refresh(start)
	await physics_frame
	await physics_frame

func _validate_cargo(stream: Stream) -> void:
	var node: Node3D = stream.preview_instances[stream.CART_ID]
	var start := node.global_position
	var empty := stream.cargo_properties()
	check("cargo empty mass",is_equal_approx(empty.mass,18.0) and empty.center.is_equal_approx(Stream.EMPTY_COM))
	check("cargo rejects overload",not Stream.cargo_valid([12,12,12,12,12,0,0,0]))
	check("cargo rejects unsupported upper layer",not Stream.cargo_valid([0,0,0,0,4,0,0,0]))
	check("cargo rejects nonfinite mass",not Stream.cargo_valid([NAN,0,0,0,0,0,0,0]))
	var balanced := [6.0,6.0,6.0,6.0,0.0,0.0,0.0,0.0]
	check("cargo distant loading rejected",not stream.set_cart_cargo(start+Vector3(10,0,0),balanced))
	check("cargo balanced load accepted",stream.set_cart_cargo(start,balanced))
	var loaded := stream.cargo_properties()
	check("cargo weighted mass and center",is_equal_approx(loaded.mass,42.0) and absf(loaded.center.x)<.0001 and absf(loaded.center.z)<.0001 and loaded.center.y>empty.center.y)
	var stacked := [12.0,0.0,12.0,0.0,12.0,0.0,12.0,0.0]
	check("cargo stacked load accepted",stream.set_cart_cargo(start,stacked))
	var high := stream.cargo_properties()
	check("cargo asymmetric center of mass",high.center.x<-.08 and high.center.y>loaded.center.y and is_equal_approx(high.mass,66.0))
	check("cargo acceleration decreases",Stream.surface_speed(0,1,false,.22,0,.2,1,high.response)<Stream.surface_speed(0,1,false,.22,0,.2,1,empty.response))
	check("cargo braking distance increases",Stream.surface_speed(1.4,0,true,.22,0,.2,1,high.response)>Stream.surface_speed(1.4,0,true,.22,0,.2,1,empty.response))
	check("cargo stability margin lower",Stream.tip_margin(high.center,0,2,0,.04)<Stream.tip_margin(empty.center,0,2,0,.04))
	check("cargo turn limiter protects support",absf(Stream.stable_turn(high.center,1.4,.1,.04,1.0/60.0))<absf(Stream.stable_turn(empty.center,1.4,.1,.04,1.0/60.0)))
	var holder := node.get_node("CartVisual/Cargo")
	check("cargo four visible boxes",holder.get_children().filter(func(child):return child.visible).size()==4)
	stream.cart_speed = .5
	check("cargo moving load rejected",not stream.set_cart_cargo(start,balanced))
	stream.cart_speed = 0.0
	var saved := Save.snapshot(stream)
	var path := OS.get_cache_dir().path_join("zombixel_cargo_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	stream.refresh_many([])
	var restored := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	check("cargo disk restore",restored and stream.cargo==stacked and is_equal_approx(stream.cargo_properties().mass,66.0))
	var legacy := saved.duplicate(true)
	legacy.version = 4
	legacy.cart.erase("spilled_cargo")
	legacy.cart.erase("cargo")
	legacy.cart.erase("cargo_offsets")
	legacy.cart.erase("fall_angle")
	legacy.cart.erase("fall_target")
	check("cargo legacy save defaults empty",Save.restore(stream,legacy)==OK and stream.cargo_properties().mass==Stream.EMPTY_MASS)
	var bad := saved.duplicate(true)
	bad.cart.cargo[1] = 999
	check("cargo invalid disk state rejected",Save.restore(stream,bad)==ERR_INVALID_DATA and stream.cargo_properties().mass==Stream.EMPTY_MASS)
	stream.refresh(start)
	await physics_frame
	await physics_frame
	var empty_travel := stream.drive_cart(start,1,0,.2)
	stream.refresh_many([])
	Save.restore(stream,saved)
	stream.refresh(start)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[stream.CART_ID]
	check("cargo visual payload restored",node.get_node("CartVisual/Cargo").get_children().filter(func(child):return child.visible).size()==4)
	var loaded_travel := stream.drive_cart(start,1,0,.2)
	check("cargo actual loaded acceleration slower",empty_travel>.02 and loaded_travel>0.0 and loaded_travel<empty_travel*.65 and not stream.cart_blocked)
	check("cargo motion stability reported",is_finite(stream.stability_margin) and stream.stability_margin>0.0)
	stream.refresh_many([])
	Save.restore(stream,saved)
	stream.refresh(start)
	await physics_frame
	await physics_frame

func _validate_cargo_shift(stream: Stream) -> void:
	var node: Node3D = stream.preview_instances[stream.CART_ID]
	var start := node.global_position
	var mass: float = stream.cargo_properties().mass
	var centered: Vector3 = stream.cargo_properties().center
	var dt := 1.0/60.0
	stream.step_cargo_motion(Vector2(.2,.2),0,0,dt)
	check("cargo shift static friction holds",stream.cargo_offsets[0]==Vector2.ZERO)
	for i in range(12):
		stream.step_cargo_motion(Vector2(0,-4),0,0,dt)
	check("cargo shift braking moves forward",stream.cargo_offsets[0].y>.01)
	var shifted: Vector3 = stream.cargo_properties().center
	check("cargo shift changes center but conserves mass",shifted.z>centered.z+.005 and is_equal_approx(stream.cargo_properties().mass,mass))
	for i in range(12):
		stream.step_cargo_motion(Vector2(4,0),0,0,dt)
	check("cargo shift corner moves outward",stream.cargo_offsets[0].x<-.01)
	check("cargo shift empty stacks stay fixed",stream.cargo_offsets[1]==Vector2.ZERO and stream.cargo_offsets[3]==Vector2.ZERO)
	stream.reset_cargo_positions()
	stream.step_cargo_motion(Vector2(0,-120),0,0,dt)
	check("cargo shift wall impact rebounds",is_equal_approx(stream.cargo_offsets[0].y,Stream.CARGO_CLEARANCE.y) and stream.cargo_velocities[0].y<0.0)
	for i in range(120):
		stream.step_cargo_motion(Vector2.ZERO,0,0,dt)
	check("cargo shift settles with friction",stream.cargo_velocities.all(func(v):return v.length()<.0001))
	check("cargo shift all stack offsets bounded",stream.cargo_offsets.all(func(v):return absf(v.x)<=Stream.CARGO_CLEARANCE.x and absf(v.y)<=Stream.CARGO_CLEARANCE.y))
	stream._apply_cart(node)
	var holder := node.get_node("CartVisual/Cargo")
	var lower: Vector3 = holder.get_child(0).position
	var upper: Vector3 = holder.get_child(4).position
	check("cargo shift stacked meshes move together",is_equal_approx(lower.x,upper.x) and is_equal_approx(lower.z,upper.z) and not lower.is_equal_approx(Stream.CARGO_SLOTS[0]))
	var saved := Save.snapshot(stream)
	var before := stream.cargo_offsets.duplicate()
	stream.refresh_many([])
	check("cargo shift preserves offset on chunk unload",stream.cargo_offsets==before and stream.cargo_velocities.all(func(v):return v==Vector2.ZERO))
	var path := OS.get_cache_dir().path_join("zombixel_shift_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	var restored := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	check("cargo shift disk roundtrip",restored and stream.cargo_offsets==before)
	var bad := saved.duplicate(true)
	bad.cart.cargo_offsets[0][0] = 1.0
	check("cargo shift rejects offset outside basket",Save.restore(stream,bad)==ERR_INVALID_DATA and stream.cargo_offsets==before)
	var legacy := saved.duplicate(true)
	legacy.version = 5
	legacy.cart.erase("spilled_cargo")
	legacy.cart.erase("cargo_offsets")
	legacy.cart.erase("fall_angle")
	legacy.cart.erase("fall_target")
	check("cargo shift v5 migration centers cargo",Save.restore(stream,legacy)==OK and stream.cargo_offsets.all(func(v):return v==Vector2.ZERO) and is_equal_approx(stream.cargo_properties().mass,mass))
	Save.restore(stream,saved)
	stream.refresh(start)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[stream.CART_ID]
	check("cargo shift restores actual mesh position",node.get_node("CartVisual/Cargo").get_child(0).position.is_equal_approx(lower))
	# Real obstacle on the forward edge of the existing cart collision proxy.
	stream.reset_cargo_positions()
	var body := node.get_node("FixedCollision") as StaticBody3D
	var shape := body.get_child(0) as CollisionShape3D
	var box := shape.shape as BoxShape3D
	var forward := Vector3.BACK.rotated(Vector3.UP,float(stream.cart_state.yaw))
	var obstacle := StaticBody3D.new()
	obstacle.collision_layer = 1
	var wall := CollisionShape3D.new()
	var wall_box := BoxShape3D.new()
	wall_box.size = Vector3(.4,.5,.03)
	wall.shape = wall_box
	obstacle.add_child(wall)
	stream.add_child(obstacle)
	obstacle.rotation.y = stream.cart_state.yaw
	obstacle.global_position = shape.global_position+forward*(box.size.z*.5+.022)
	await physics_frame
	await physics_frame
	stream.cart_speed = 1.0
	stream.drive_cart(start,1,0,.05)
	check("cargo shift actual collision stops cart",stream.cart_blocked and stream.cart_speed==0)
	check("cargo shift actual collision shifts payload",stream.cargo_offsets[0].y>.005)
	obstacle.free()
	stream.refresh_many([])
	Save.restore(stream,saved)
	stream.refresh(start)
	await physics_frame
	await physics_frame

func _validate_support(stream: Stream) -> void:
	var equal := Stream.support_weights(Vector2.ZERO)
	check("support four equal contacts",equal.is_equal_approx(Vector4(.25,.25,.25,.25)))
	var edge := Stream.support_weights(Vector2(.245,0))
	check("support inner wheels unload",edge.is_equal_approx(Vector4(0,0,.5,.5)))
	var corner := Stream.support_weights(Vector2(-.245,.34))
	check("support single corner bears load",corner.is_equal_approx(Vector4(0,1,0,0)))
	var sum_weights := true
	for x in [-.5,-.1,0.0,.2,.5]:
		for z in [-.6,-.2,0.0,.3,.6]:
			var w := Stream.support_weights(Vector2(x,z))
			sum_weights = sum_weights and minf(minf(w.x,w.y),minf(w.z,w.w))>=0.0 and is_equal_approx(w.x+w.y+w.z+w.w,1.0)
	check("support load fractions conserve weight",sum_weights)
	var point := Stream.support_point(Stream.EMPTY_COM,-3.8,0,0,0)
	check("support brake loads front axle",point.y>0.0 and Stream.support_weights(point).y>Stream.support_weights(point).x)
	check("support neutral below rocking threshold",Stream.rocking_target(Vector2(.15,.1))==Vector2.ZERO)
	check("support rocking mirrors side",Stream.rocking_target(Vector2(.4,0)).is_equal_approx(-Stream.rocking_target(Vector2(-.4,0))))
	check("support diagonal rocking bounded",Stream.rocking_target(Vector2(10,10)).length()<=Stream.ROCK_LIMIT+.000001)
	var centers: Array[Vector3] = [Vector3(-.245,.065,-.34),Vector3(-.245,.065,.34),Vector3(.245,.065,-.34),Vector3(.245,.065,.34)]
	var tilt := Basis.from_euler(Vector3(0,0,-Stream.ROCK_LIMIT))
	var lift := Stream.rocking_lift(Basis.IDENTITY,tilt,centers)
	var low := INF
	var high := -INF
	for center in centers:
		var clearance := (tilt*center).y-center.y+lift
		low = minf(low,clearance)
		high = maxf(high,clearance)
	check("support rocking retains one edge and lifts opposite",absf(low)<.00001 and high>.04)
	var node: Node3D = stream.preview_instances[stream.CART_ID]
	stream.reset_cart_load()
	stream._apply_cart(node)
	var visual := node.get_node("CartVisual") as Node3D
	var before := visual.transform
	var baseline: Array[float] = []
	for i in range(4):
		baseline.append(visual.get_node("Caster_%s" % i).global_position.y)
	stream.step_cart_support(Vector2(12,0),0,0,1.0/60.0)
	check("support gradual filtered response",stream.support_projection.x<0 and absf(stream.support_projection.x)<.2)
	for i in range(60):
		stream.step_cart_support(Vector2(12,0),0,0,1.0/60.0)
	stream._apply_cart(node)
	var clearances: Array[float] = []
	for i in range(4):
		clearances.append(visual.get_node("Caster_%s" % i).global_position.y-baseline[i])
	check("support actual mesh lifts unloaded wheels",stream.rock_tilt.y>.08 and clearances[2]>.03 and clearances[3]>.03 and absf(minf(clearances[0],clearances[1]))<.001)
	check("support physics holder unchanged",node.get_node("FixedCollision").basis.is_equal_approx(Basis.IDENTITY) and node.global_position.is_equal_approx(stream.cart_state.position))
	for i in range(180):
		stream.step_cart_support(Vector2.ZERO,0,0,1.0/60.0)
	stream._apply_cart(node)
	check("support recovers after disturbance",stream.rock_tilt.length()<.0001 and visual.transform.is_equal_approx(before))
	stream.step_cart_support(Vector2(12,0),0,0,.2)
	var saved := Save.snapshot(stream)
	var position := node.global_position
	stream.refresh_many([])
	check("support transient resets on unload",stream.rock_tilt==Vector2.ZERO and stream.wheel_support.is_equal_approx(Vector4(.25,.25,.25,.25)) and Save.snapshot(stream)==saved)
	stream.refresh(position)
	await physics_frame
	await physics_frame

func _validate_fall_preflight(stream: Stream,node: Node3D) -> void:
	var body := node.get_node("FixedCollision") as StaticBody3D
	var shape := body.get_child(0) as CollisionShape3D
	var box := shape.shape as BoxShape3D
	var half := box.size*.5
	var center := shape.position
	var original := Save.snapshot(stream)
	check("fall upright pose identity",Stream.side_fall_pose(box.size,center,0.0).is_equal_approx(Transform3D.IDENTITY))
	var pose := Stream.side_fall_pose(box.size,center,PI*.5)
	var edge := center+Vector3(-half.x,-half.y,0)
	check("fall rotates around lower outer edge",(pose*edge).is_equal_approx(edge))
	var other := center+Vector3(half.x,-half.y,0)
	check("fall lifts opposite edge",is_equal_approx((pose*other).y-edge.y,box.size.x))
	var mirror := Stream.side_fall_pose(box.size,center,-PI*.5)
	check("fall mirrored center displacement",is_equal_approx((pose*center).x-center.x,-((mirror*center).x-center.x)))
	check("fall rejects invalid angles",not stream.cart_fall_clear(node,0,PI) and not stream.cart_fall_clear(node,NAN,0))
	var clear := stream.cart_fall_clear(node,0,0)
	check("fall upright fixture clearance",clear)
	var obstacle := StaticBody3D.new()
	obstacle.collision_layer = 1
	var wall := CollisionShape3D.new()
	var obstacle_box := BoxShape3D.new()
	obstacle_box.size = Vector3(.16,.35,.45)
	wall.shape = obstacle_box
	obstacle.add_child(wall)
	stream.add_child(obstacle)
	obstacle.rotation.y = node.rotation.y
	obstacle.global_position = node.to_global(center+Vector3(-half.x-.3,.05,0))
	await physics_frame
	await physics_frame
	check("fall detects obstacle during angular sweep",not stream.cart_fall_clear(node,0,PI*.5))
	check("fall preflight never mutates cart",Save.snapshot(stream)==original and body.basis.is_equal_approx(Basis.IDENTITY))
	obstacle.free()
	await physics_frame

func _validate_fall_runtime(stream: Stream,node: Node3D) -> void:
	var actor := node.global_position
	var direction := 1.0 if stream.cart_fall_clear(node,0,PI*.5) else -1.0
	check("tip remote rejected",not stream.tip_cart(actor+Vector3(10,0,0),direction))
	check("tip clear fixture",stream.tip_cart(actor,direction))
	stream.step_fall(.1)
	check("tip progressive first step",absf(stream.fall_angle)>0.0 and absf(stream.fall_angle)<PI*.5)
	for i in range(20):
		stream.step_fall(.1)
	var body := node.get_node("FixedCollision") as StaticBody3D
	var visual := node.get_node("CartVisual") as Node3D
	check("tip actual collider follows mesh",absf(stream.fall_angle)>1.5 and body.transform.is_equal_approx(visual.transform))
	check("tip disables movement and loading",stream.drive_cart(actor,1,0,.1)==0.0 and stream.push_preview_cart(stream.CART_ID,actor,.1)==0.0 and not stream.set_cart_cargo(actor,stream.cargo))
	check("tip remote recovery rejected",not stream.recover_cart(actor+Vector3(10,0,0)))
	var saved := Save.snapshot(stream)
	stream.refresh_many([])
	check("tip persisted in unloaded save",Save.snapshot(stream)==saved and Save.restore(stream,saved)==OK)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[stream.CART_ID]
	check("tip reloaded collision",absf(stream.fall_angle)>1.5 and not node.get_node("FixedCollision").basis.is_equal_approx(Basis.IDENTITY))
	check("tip recovery begins",stream.recover_cart(actor))
	stream.step_fall(.1)
	check("tip recovery gradual",absf(stream.fall_angle)>0.0 and absf(stream.fall_angle)<PI*.5)
	for i in range(80):
		stream.step_fall(.1)
	check("tip recover upright",stream.fall_angle==0.0 and node.get_node("FixedCollision").basis.is_equal_approx(Basis.IDENTITY))

func _validate_auto_tip(stream: Stream,node: Node3D) -> void:
	var dt := 1.0/60.0
	var actor := node.global_position
	var direction := 1.0 if stream.cart_fall_clear(node,0,PI*.5) else -1.0
	var acceleration := Vector2(direction*25.0,0)
	check("auto tip normal loads dissipate exposure",Stream.lateral_tip_exposure(.08,.15,.05)==0.0)
	check("auto tip opposite loads cancel exposure",absf(Stream.lateral_tip_exposure(.05,-.49,dt))<.05)
	check("auto tip small lateral impact insufficient",not Stream.lateral_impact_can_tip(Stream.EMPTY_COM,.25,0))
	check("auto tip offset mass lowers impact barrier",Stream.lateral_impact_can_tip(Vector3(.18,.7,0),.5,0) and not Stream.lateral_impact_can_tip(Stream.EMPTY_COM,.5,0))
	check("auto tip one spike does not trigger",not stream.evaluate_auto_tip(node,acceleration,0,0,dt) and stream.fall_target==0.0)
	stream.reset_cart_load()
	for i in range(20):
		stream.evaluate_auto_tip(node,Vector2(0,-25),0,0,dt)
	check("auto tip frontal braking alone does not roll sideways",stream.fall_target==0.0)
	stream.reset_cart_load()
	for i in range(12):
		stream.evaluate_auto_tip(node,acceleration,0,0,dt)
	check("auto tip sustained lateral overload starts correct fall",is_equal_approx(stream.fall_target,direction*PI*.5) and stream.cart_speed==0.0)
	for i in range(20):
		stream.step_fall(.1)
	check("auto tip completes collision checked fall",is_equal_approx(stream.fall_angle,direction*PI*.5))
	var recovered := stream.recover_cart(actor)
	for i in range(80):
		stream.step_fall(.1)
	check("auto tip recovery restores driving",recovered and stream.fall_angle==0.0 and stream.fall_target==0.0)
	var obstacle := StaticBody3D.new()
	obstacle.collision_layer = 1
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(.16,.35,.45)
	collision.shape = box
	obstacle.add_child(collision)
	stream.add_child(obstacle)
	obstacle.rotation.y = node.rotation.y
	obstacle.global_position = node.to_global(Vector3(-direction*.59,.55,-.0575))
	await physics_frame
	await physics_frame
	for i in range(12):
		stream.evaluate_auto_tip(node,acceleration,0,0,dt)
	check("auto tip obstacle vetoes unsafe fall",stream.fall_angle==0.0 and stream.fall_target==0.0)
	obstacle.free()
	await physics_frame
	stream.reset_cart_load()
	check("auto tip lateral impulse triggers checked fall",stream.evaluate_auto_tip(node,Vector2.ZERO,0,0,dt,-direction*2.0))
	stream.fall_target = 0.0
	stream.reset_cart_load()
	stream._apply_cart(node)


func _validate_spill(stream: Stream,node: Node3D) -> void:
	var actor := node.global_position
	var original := Save.snapshot(stream)
	var direction := 1.0 if stream.cart_fall_clear(node,0,PI*.5) else -1.0
	var loaded := stream.set_cart_cargo(actor,[6.0,0.0,0.0,0.0,4.0,0.0,0.0,0.0])
	check("spill initial stacked payload",loaded and is_equal_approx(stream.cargo_properties().mass,28.0))
	check("spill upright cannot eject",stream.spill_cart_payload(node)==0)
	var tipped := stream.tip_cart(actor,direction)
	for i in range(20):
		stream.step_fall(.1)
	check("spill full fall transfers boxes",tipped and stream.spilled_cargo.size()==2)
	check("flight launched above resting pose",stream.spill_flights.size()==2 and stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_position.y>stream.spill_position(item).y+.2))
	check("flight prevents recovery during motion",not stream.recover_cart(actor))
	var model := Stream.spill_flight(Vector3(0,.4,0),Vector3(1,.08,0),0,.45)
	var impact := Stream.spill_flight_pose(model,float(model.air))
	var rebound := Stream.spill_flight_pose(model,float(model.air)+float(model.bounce)*.5)
	check("flight gravity reaches ground continuously",is_equal_approx(impact.origin.y,.08) and rebound.origin.y>.08)
	var middle := Stream.spill_flight_pose(model,float(model.air)*.5)
	check("flight rotation includes pitch and roll",absf(middle.basis.get_euler().x)>.2 and absf(middle.basis.get_euler().z)>.2)
	var finish := Stream.spill_flight_pose(model,float(model.duration))
	var before_finish := Stream.spill_flight_pose(model,float(model.duration)-.02)
	check("flight spin and friction settle",finish.is_equal_approx(Transform3D(Basis.IDENTITY,Vector3(1,.08,0))) and finish.origin.distance_to(before_finish.origin)<.003)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		var side := Vector3.RIGHT.rotated(Vector3.UP,node.rotation.y)*-direction
		var focus := actor+side*.95
		camera.size = 4.0
		camera.global_position = focus+side*3.5+Vector3.UP*3.2+Vector3.BACK.rotated(Vector3.UP,node.rotation.y)*2.8
		camera.look_at(focus+Vector3.UP*.2)
		stream.step_spill_flights(.1)
		await RenderingServer.frame_post_draw
		check("flight actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_tumble_v29.png"))==OK)
	for i in range(20):
		stream.step_spill_flights(.1)
	check("flight settles all boxes",stream.spill_flights.is_empty() and stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_position.is_equal_approx(stream.spill_position(item))))
	check("flight final rotation aligned",stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_basis.is_equal_approx(Basis(Vector3.UP,float(item.yaw)))))
	await _validate_spill_redirect(stream)
	await _validate_spill_transfer(stream)
	await _validate_moving_spills(stream)
	await _validate_spill_chain(stream)
	var total: float = stream.cargo_properties().mass
	for item in stream.spilled_cargo:
		total += float(item.mass)
	check("spill preserves total mass",is_equal_approx(total,28.0) and is_equal_approx(stream.cargo_properties().mass,18.0))
	check("spill creates individual static colliders",stream.spill_instances.size()==2 and stream.spill_instances.values().all(func(body):return body is StaticBody3D and body.get_child(0) is CollisionShape3D))
	await physics_frame
	await physics_frame
	var hits := 0
	for box in stream.spill_instances.values():
		var point: Vector3 = box.global_position
		var query := PhysicsRayQueryParameters3D.create(point+Vector3.UP*.6,point-Vector3.UP*.1,1)
		var hit := stream.get_world_3d().direct_space_state.intersect_ray(query)
		if hit.get("collider")==box:
			hits += 1
	check("spill independent ground collision queries",hits==2)
	if args.size()==1:
		for frame in range(10):
			await process_frame
		await RenderingServer.frame_post_draw
		check("spill actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_settled_v29.png"))==OK)
	check("spill repeat is idempotent",stream.spill_cart_payload(node)==0)
	check("spill prevents reloading while items outside",not stream.set_cart_cargo(actor,[0,0,0,0,0,0,0,0]))
	var saved := Save.snapshot(stream)
	stream.refresh_many([])
	check("spill survives streaming unload",stream.spill_instances.is_empty() and stream.spilled_cargo.size()==2 and Save.snapshot(stream)==saved)
	var path := OS.get_cache_dir().path_join("zombixel_spill_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	var restored := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	check("spill disk roundtrip",restored and stream.spilled_cargo==saved.cart.spilled_cargo)
	var legacy := saved.duplicate(true)
	legacy.version = 8
	legacy.cart.erase("spilled_cargo")
	check("spill v8 migration",Save.restore(stream,legacy)==OK and stream.spilled_cargo.is_empty())
	Save.restore(stream,saved)
	var bad := saved.duplicate(true)
	if bad.cart.spilled_cargo.size()>0:
		bad.cart.spilled_cargo.append(bad.cart.spilled_cargo[0].duplicate())
	check("spill rejects duplicate id",not bad.cart.spilled_cargo.is_empty() and Save.restore(stream,bad)==ERR_INVALID_DATA)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	node = stream.preview_instances[stream.CART_ID]
	check("spill restores independent objects",stream.spill_instances.size()==2)
	await _validate_spill_stack(stream,actor)
	await _validate_tall_stack(stream,actor)
	await _validate_offset_stack(stream,actor)
	await _validate_rotated_stack(stream,actor)
	await _validate_spill_edge_tip(stream,actor)
	await _validate_spill_rock(stream,actor)
	await _validate_rock_accumulation(stream,actor)
	await _validate_motion_resume(stream,actor)
	await _validate_spill_optimization(stream,actor)
	await _validate_spill_budget(stream,actor)
	var recovered := stream.recover_cart(actor)
	for i in range(80):
		stream.step_fall(.1)
	var recovered_count := 0
	for item in stream.spilled_cargo.duplicate():
		var point := stream.spill_position(item)
		if stream.recover_spilled_cargo(int(item.slot),(point+actor)*.5):
			recovered_count += 1
	check("spill recover boxes into upright cart",recovered and recovered_count==2 and stream.spilled_cargo.is_empty() and is_equal_approx(stream.cargo_properties().mass,28.0))
	check("spill no duplicate recovery",not stream.recover_spilled_cargo(0,actor))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_spill_redirect(stream: Stream) -> void:
	# Create a fresh short flight from an existing settled box, then introduce
	# an obstacle after planning. The original spill ID and mass stay intact.
	var item: Dictionary = stream.spilled_cargo[0]
	var id := int(item.slot)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var original := item.duplicate()
	var origin := body.global_position+Vector3.UP*.4
	var away := (body.global_position-Vector3(stream.cart_state.position)).slide(Vector3.UP).normalized()
	var destination := origin+away*.55
	item.x = destination.x
	item.z = destination.z
	var landing := stream.spill_position(item)
	var flight := Stream.spill_flight(origin,landing,float(item.yaw),.45)
	body.global_transform = Stream.spill_flight_pose(flight,0.0)
	stream.spill_flights[id] = flight
	await physics_frame
	await physics_frame
	var obstacle := StaticBody3D.new()
	obstacle.collision_layer = 1
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(.16,.65,.16)
	shape.shape = box
	obstacle.add_child(shape)
	stream.add_child(obstacle)
	obstacle.global_position = landing+Vector3.UP*.22
	await physics_frame
	await physics_frame
	for i in range(30):
		stream.step_spill_flights(.1)
	check("flight dynamic obstruction redirects landing",stream.spill_redirects>0 and stream.spill_position(item).distance_to(landing)>.15)
	check("flight redirect preserves id and mass",item.slot==original.slot and item.mass==original.mass and stream.spilled_cargo.size()==2)
	check("flight redirected box reaches rest",not stream.spill_flights.has(id) and body.global_position.is_equal_approx(stream.spill_position(item)))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		await RenderingServer.frame_post_draw
		check("flight redirected actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_redirect_v29.png"))==OK)
	obstacle.free()
	await physics_frame
	check("flight redirected resting state valid",Save.validate(stream,Save.snapshot(stream)))
	# Restore the prior tested landing for the recovery checks that follow.
	item.x = original.x
	item.z = original.z
	stream.spill_flights.erase(id)
	body.global_transform = Transform3D(Basis(Vector3.UP,float(item.yaw)),stream.spill_position(item))
	var owner: Node3D = stream.chunks[stream.cart_chunk(body.global_position)]
	if body.get_parent()!=owner:
		body.reparent(owner,true)
	await physics_frame


func _validate_spill_transfer(stream: Stream) -> void:
	var response := Stream.spill_pair_impulse(3.0,0.0,4.0,6.0)
	check("spill impulse conserves normal momentum",is_equal_approx(4.0*response.x+6.0*response.y,12.0))
	check("spill impulse dissipates energy",4.0*response.x*response.x+6.0*response.y*response.y<36.0)
	check("spill impulse lighter target moves faster",Stream.spill_pair_impulse(3,0,6,4).y>Stream.spill_pair_impulse(3,0,4,6).y)
	check("spill impulse separating bodies unaffected",Stream.spill_pair_impulse(0,1,4,6)==Vector2(0,1))
	check("spill impulse friction limits travel",Stream.spill_slide_distance(1)<Stream.spill_slide_distance(2) and Stream.spill_slide_distance(100)<=.65)
	var source: Dictionary = stream.spilled_cargo[0]
	var target: Dictionary = stream.spilled_cargo[1]
	var a: AnimatableBody3D = stream.spill_instances[int(source.slot)]
	var b: AnimatableBody3D = stream.spill_instances[int(target.slot)]
	var original_a := source.duplicate()
	var original_b := target.duplicate()
	var start := a.global_position
	var away := (start-Vector3(stream.cart_state.position)).slide(Vector3.UP).normalized()
	var target_start := start+away*.48
	target.x = target_start.x
	target.z = target_start.z
	b.global_position = stream.spill_position(target)
	var original_target_pose := b.global_position
	var destination := start+away*1.8
	source.x = destination.x
	source.z = destination.z
	var landing := stream.spill_position(source)
	await physics_frame
	await physics_frame
	var flight := {"origin":start,"landing":landing,"yaw":float(source.yaw),"duration":.65,"elapsed":0.0,"ground_slide":true}
	stream.spill_flights[int(source.slot)] = flight
	var previous_transfers := stream.spill_transfers
	for i in range(40):
		stream.step_spill_flights(.1)
		await physics_frame
	check("spill impulse actual contact transfers motion",stream.spill_transfers>previous_transfers and b.global_position.distance_to(original_target_pose)>.015)
	check("spill impulse recipient settles at reserved point",not stream.spill_flights.has(int(target.slot)) and b.global_position.is_equal_approx(stream.spill_position(target)))
	check("spill impulse preserves identities and masses",source.slot==original_a.slot and source.mass==original_a.mass and target.slot==original_b.slot and target.mass==original_b.mass and Save.validate(stream,Save.snapshot(stream)))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		var focus := (a.global_position+b.global_position)*.5
		camera.size = 3.8
		camera.global_position = focus+Vector3(3,3,4)
		camera.look_at(focus+Vector3.UP*.15)
		await RenderingServer.frame_post_draw
		check("spill impulse actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_impulse_v30.png"))==OK)
	for pair in [[source,original_a,a],[target,original_b,b]]:
		var item: Dictionary = pair[0]
		var old: Dictionary = pair[1]
		var body: AnimatableBody3D = pair[2]
		item.x = old.x
		item.z = old.z
		item.yaw = old.yaw
		stream.spill_flights.erase(int(item.slot))
		body.global_transform = Transform3D(Basis(Vector3.UP,float(item.yaw)),stream.spill_position(item))
		var owner: Node3D = stream.chunks[stream.cart_chunk(body.global_position)]
		if body.get_parent()!=owner:
			body.reparent(owner,true)
	await physics_frame


func _validate_moving_spills(stream: Stream) -> void:
	check("angular centered impact no spin",Stream.spill_angular_impulse(4,Vector3.RIGHT*.1,Vector3.RIGHT*2)==0.0)
	var spin := Stream.spill_angular_impulse(4,Vector3.BACK*.05,Vector3.RIGHT*2)
	check("angular offset reverses spin",spin>0 and is_equal_approx(spin,-Stream.spill_angular_impulse(4,Vector3.FORWARD*.05,Vector3.RIGHT*2)))
	check("angular inertia reduces spin with mass",absf(Stream.spill_angular_impulse(8,Vector3.BACK*.05,Vector3.RIGHT*2))<absf(spin))
	var a_item: Dictionary = stream.spilled_cargo[0]
	var b_item: Dictionary = stream.spilled_cargo[1]
	var a: AnimatableBody3D = stream.spill_instances[int(a_item.slot)]
	var b: AnimatableBody3D = stream.spill_instances[int(b_item.slot)]
	var old_a := a_item.duplicate()
	var old_b := b_item.duplicate()
	var start := a.global_position
	var axis := (start-Vector3(stream.cart_state.position)).slide(Vector3.UP).normalized()
	var yaw := atan2(-axis.z,axis.x)
	var side := Vector3.UP.cross(axis)
	var target_start := start+axis*.46+side*.065
	b_item.x = target_start.x
	b_item.z = target_start.z
	b_item.yaw = yaw
	b.global_transform = Transform3D(Basis(Vector3.UP,yaw),stream.spill_position(b_item))
	var b_start := b.global_position
	var target_end := b_start+axis*.10
	b_item.x = target_end.x
	b_item.z = target_end.z
	var b_flight := {"origin":b_start,"landing":stream.spill_position(b_item),"yaw":yaw,"duration":1.2,"elapsed":0.0,"ground_slide":true}
	var destination := start+axis*1.8
	a_item.x = destination.x
	a_item.z = destination.z
	var a_flight := {"origin":start,"landing":stream.spill_position(a_item),"yaw":float(a_item.yaw),"duration":.60,"elapsed":0.0,"ground_slide":true}
	await physics_frame
	await physics_frame
	var before := stream.spill_moving_contacts
	var before_spin := stream.spill_spin_transfers
	stream.spill_flights[int(a_item.slot)] = a_flight
	stream.spill_flights[int(b_item.slot)] = b_flight
	for i in range(40):
		stream.step_spill_flights(.1)
		await physics_frame
	check("moving spill transfers relative momentum",stream.spill_moving_contacts>before and b.global_position.distance_to(b_start)>.10)
	check("moving spill off-center contact rotates recipient",stream.spill_spin_transfers>before_spin and absf(angle_difference(yaw,float(b_item.yaw)))>.01)
	check("moving spill final state valid",not stream.spill_flights.has(int(b_item.slot)) and Save.validate(stream,Save.snapshot(stream)))
	for pair in [[a_item,old_a,a],[b_item,old_b,b]]:
		var item: Dictionary = pair[0]
		var old: Dictionary = pair[1]
		var body: AnimatableBody3D = pair[2]
		item.x = old.x
		item.z = old.z
		item.yaw = old.yaw
		stream.spill_flights.erase(int(item.slot))
		body.global_transform = Transform3D(Basis(Vector3.UP,float(item.yaw)),stream.spill_position(item))
		var owner: Node3D = stream.chunks[stream.cart_chunk(body.global_position)]
		if body.get_parent()!=owner:
			body.reparent(owner,true)
	await physics_frame


func _validate_spill_chain(stream: Stream) -> void:
	var sample := {"x":0.0,"z":0.0,"yaw":0.0}
	check("chain oriented close contact is allowed",not Stream.spill_rect_overlap(sample,{"x":.24,"z":0.0,"yaw":0.0}))
	check("chain overlap rejected",Stream.spill_rect_overlap(sample,{"x":.15,"z":0.0,"yaw":0.0}))
	check("chain rotated overlap rejected",Stream.spill_rect_overlap(sample,{"x":.21,"z":0.0,"yaw":PI*.5}))
	var a_item: Dictionary = stream.spilled_cargo[0]
	var b_item: Dictionary = stream.spilled_cargo[1]
	var a: AnimatableBody3D = stream.spill_instances[int(a_item.slot)]
	var b: AnimatableBody3D = stream.spill_instances[int(b_item.slot)]
	var old_a := a_item.duplicate()
	var old_b := b_item.duplicate()
	var start := a.global_position
	var axis := (start-Vector3(stream.cart_state.position)).slide(Vector3.UP).normalized()
	var yaw := atan2(-axis.z,axis.x)
	var b_start := start+axis*.46
	var c_start := b_start+axis*.34
	a_item.yaw = yaw
	a.global_transform = Transform3D(Basis(Vector3.UP,yaw),start)
	b_item.x = b_start.x
	b_item.z = b_start.z
	b_item.yaw = yaw
	b.global_transform = Transform3D(Basis(Vector3.UP,yaw),stream.spill_position(b_item))
	var c_id := 0
	while stream.spill_instances.has(c_id):
		c_id += 1
	var c_item := {"slot":c_id,"mass":2.0,"x":c_start.x,"z":c_start.z,"yaw":yaw}
	stream.spilled_cargo.append(c_item)
	stream._spawn_spill(c_item)
	var c: AnimatableBody3D = stream.spill_instances[c_id]
	var c_origin := c.global_position
	var endpoint := start+axis*1.8
	a_item.x = endpoint.x
	a_item.z = endpoint.z
	var flight := {"origin":start,"landing":stream.spill_position(a_item),"yaw":yaw,"duration":.52,"elapsed":0.0,"ground_slide":true}
	await physics_frame
	await physics_frame
	var before := stream.spill_transfers
	stream.spill_flights[int(a_item.slot)] = flight
	for i in range(45):
		stream.step_spill_flights(.1)
		await physics_frame
	check("chain two successive impulse transfers",stream.spill_transfers>=before+2)
	check("chain third box physically displaced",c.global_position.distance_to(c_origin)>.02)
	check("chain third box settles",not stream.spill_flights.has(c_id) and c.global_position.is_equal_approx(stream.spill_position(c_item)))
	check("chain three distinct valid resting reservations",Save.validate(stream,Save.snapshot(stream)) and stream.spilled_cargo.size()==3)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		var focus := (a.global_position+c.global_position)*.5
		camera.size = 5.0
		camera.global_position = focus+Vector3(3,3,4)
		camera.look_at(focus+Vector3.UP*.15)
		await RenderingServer.frame_post_draw
		check("chain actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_chain_v32.png"))==OK)
	stream.spill_flights.erase(c_id)
	stream.spill_instances.erase(c_id)
	stream.spilled_cargo.erase(c_item)
	c.free()
	for pair in [[a_item,old_a,a],[b_item,old_b,b]]:
		var item: Dictionary = pair[0]
		var old: Dictionary = pair[1]
		var body: AnimatableBody3D = pair[2]
		item.x = old.x
		item.z = old.z
		item.yaw = old.yaw
		stream.spill_flights.erase(int(item.slot))
		body.global_transform = Transform3D(Basis(Vector3.UP,float(item.yaw)),stream.spill_position(item))
		var owner: Node3D = stream.chunks[stream.cart_chunk(body.global_position)]
		if body.get_parent()!=owner:
			body.reparent(owner,true)
	await physics_frame


func _validate_spill_stack(stream: Stream,actor: Vector3) -> void:
	var original := Save.snapshot(stream)
	var legacy := original.duplicate(true)
	legacy.version = 9
	check("stack accepts legacy flat spill state",Save.validate(stream,legacy))
	var upper: Dictionary = stream.spilled_cargo[0]
	var base: Dictionary = stream.spilled_cargo[1]
	var upper_id := int(upper.slot)
	var base_id := int(base.slot)
	var nearby := (stream.spill_position(upper)+stream.spill_position(base))*.5
	check("stack distant actor rejected",not stream.stack_spilled_cargo(upper_id,base_id,nearby+Vector3.UP*10))
	check("stack local placement succeeds",stream.stack_spilled_cargo(upper_id,base_id,nearby))
	var upper_body: AnimatableBody3D = stream.spill_instances[upper_id]
	var base_body: AnimatableBody3D = stream.spill_instances[base_id]
	check("stack support and actual height",Stream.spill_supports(base,upper) and is_equal_approx(upper_body.global_position.y-base_body.global_position.y,Stream.SPILL_STACK_STEP))
	check("stack rejects self and repeated placement",not stream.stack_spilled_cargo(upper_id,upper_id,nearby) and not stream.stack_spilled_cargo(base_id,upper_id,nearby))
	var saved := Save.snapshot(stream)
	var bad := saved.duplicate(true)
	bad.cart.spilled_cargo[1].x += .5
	check("stack rejects unsupported upper in save",Save.validate(stream,saved) and not Save.validate(stream,bad))
	await physics_frame
	await physics_frame
	var point := upper_body.global_position
	var ray := PhysicsRayQueryParameters3D.create(point+Vector3.UP*.5,point-Vector3.UP*.3,1)
	check("stack ray hits upper collider",stream.get_world_3d().direct_space_state.intersect_ray(ray).get("collider")==upper_body)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		var focus := base_body.global_position
		camera.size = 2.2
		camera.global_position = focus+Vector3(2,1.7,2)
		camera.look_at(focus+Vector3.UP*.12)
		await RenderingServer.frame_post_draw
		check("stack actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_stack_v33.png"))==OK)
	var path := OS.get_cache_dir().path_join("zombixel_stack_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	stream.refresh_many([])
	var restored := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	upper = stream._spill_item(upper_id)
	base = stream._spill_item(base_id)
	upper_body = stream.spill_instances[upper_id]
	check("stack disk and streaming roundtrip",restored and Stream.spill_supports(base,upper) and upper_body.global_position.is_equal_approx(stream.spill_position(upper)))
	var recovered := stream.recover_cart(actor)
	for i in range(80):
		stream.step_fall(.1)
	var origin := upper_body.global_position
	var picked := stream.recover_spilled_cargo(base_id,(actor+stream.spill_position(base))*.5)
	check("stack removing base releases upper",recovered and picked and stream.spill_flights.has(upper_id) and int(upper.get("level",0))==0)
	stream.step_spill_flights(.05)
	check("stack gravity lowers upper progressively",upper_body.global_position.y<origin.y and upper_body.global_position.y>stream.spill_position(upper).y)
	for i in range(20):
		stream.step_spill_flights(.1)
	check("stack collapse settles without mass loss",not stream.spill_flights.has(upper_id) and upper_body.global_position.is_equal_approx(stream.spill_position(upper)) and is_equal_approx(stream.cargo_properties().mass+float(upper.mass),28.0))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_tall_stack(stream: Stream,actor: Vector3) -> void:
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var top_id := int(upper.slot)
	var center := stream.spill_position(base)
	var stacked := stream.stack_spilled_cargo(top_id,base_id,(center+stream.spill_position(upper))*.5)
	var extra_ids: Array[int] = []
	for i in range(2):
		var id := 0
		while stream.spill_instances.has(id):
			id += 1
		for angle in range(12):
			var point := center+Vector3.RIGHT.rotated(Vector3.UP,float(angle)*TAU/12.0)*.65
			var item := {"slot":id,"mass":3.0,"x":point.x,"z":point.z,"yaw":float(base.yaw)}
			if not stream._spill_landing_clear(item):
				continue
			stream.spilled_cargo.append(item)
			stream._spawn_spill(item)
			await physics_frame
			await physics_frame
			if stream.stack_spilled_cargo(id,top_id,center+Vector3.UP*.3):
				extra_ids.append(id)
				top_id = id
				await physics_frame
				await physics_frame
				break
			stream.spill_instances[id].free()
			stream.spill_instances.erase(id)
			stream.spilled_cargo.erase(item)
			await physics_frame
	var members := stream.spill_stack_members(base)
	check("tall stack four levels via local placement",stacked and members.size()==4 and extra_ids.size()==2)
	var axis := (center-actor).slide(Vector3.UP).normalized()
	var props := Stream.spill_stack_properties(members,axis)
	check("tall stack weighted mass and center",is_equal_approx(float(props.mass),16.0) and float(props.height)>.20)
	check("tall stack saved support chain valid",Save.validate(stream,Save.snapshot(stream)))
	var legacy := Save.snapshot(stream)
	legacy.version = 10
	check("tall stack old format rejects new levels",not Save.validate(stream,legacy))
	check("tall stack weak impact remains supported",not stream.try_spill_stack_impact(base_id,axis,float(props.threshold)*.5))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 2.4
		camera.global_position = center+Vector3(2,1.7,2)
		camera.look_at(center+Vector3.UP*.3)
		await RenderingServer.frame_post_draw
		check("tall stack actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_stack_v34.png"))==OK)
	var cascade_fixture := Save.snapshot(stream)
	var released := stream.try_spill_stack_impact(base_id,axis,float(props.threshold)*2.0)
	check("tall stack strong impact releases top",released and stream.spill_flights.has(top_id) and stream.spill_stack_members(base).size()==3)
	for i in range(20):
		stream.step_spill_flights(.1)
		await physics_frame
	check("tall stack detached box settles",not stream.spill_flights.has(top_id) and Save.validate(stream,Save.snapshot(stream)))
	var recovered := stream.recover_cart(actor)
	for i in range(80):
		stream.step_fall(.1)
	var picked := stream.recover_spilled_cargo(base_id,(actor+center)*.5)
	check("tall stack base removal releases remaining levels",recovered and picked and stream.spill_flights.size()==2)
	for i in range(20):
		stream.step_spill_flights(.1)
		await physics_frame
	check("tall stack lower first fall settles all",stream.spill_flights.is_empty() and stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_position.is_equal_approx(stream.spill_position(item))))
	check("tall stack mass preserved and no unsupported boxes",Save.validate(stream,Save.snapshot(stream)) and is_equal_approx(stream.cargo_properties().mass+stream.spilled_cargo.reduce(func(sum,item):return sum+float(item.mass),0.0),34.0))
	await _validate_stack_cascade(stream,actor,cascade_fixture,base_id)
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_offset_stack(stream: Stream,actor: Vector3) -> void:
	var samples: Array[Dictionary] = [{"x":0.0,"z":0.0,"yaw":0.0,"mass":4.0},{"x":.06,"z":0.0,"yaw":0.0,"mass":4.0,"level":1}]
	var shifted := Stream.spill_stack_stability(samples)
	check("offset support area and pressure valid",shifted.stable and float(shifted.pressure)>8.0*9.81/(.20*.28)*.5)
	var centered: Array[Dictionary] = samples.duplicate(true)
	centered[1].x = 0.0
	check("offset reduces support margin",float(shifted.margin)<float(Stream.spill_stack_stability(centered).margin))
	var forward := Stream.spill_stack_properties(samples,Vector3.RIGHT)
	var reverse := Stream.spill_stack_properties(samples,Vector3.LEFT)
	check("offset center changes directional tipping threshold",float(forward.center.x)>0 and float(forward.threshold)<float(reverse.threshold))
	samples.append({"x":.12,"z":0.0,"yaw":0.0,"mass":10.0,"level":2})
	check("offset pairwise support can still be collectively unstable",Stream.spill_supports(samples[0],samples[1]) and Stream.spill_supports(samples[1],samples[2]) and not Stream.spill_stack_stability(samples).stable)
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	var nearby := (center+stream.spill_position(upper))*.5
	check("offset excessive overhang rejected",not stream.stack_spilled_cargo(upper_id,base_id,nearby,Vector2(.15,0)))
	var placed := stream.stack_spilled_cargo(upper_id,base_id,nearby,Vector2(.045,.025))
	check("offset actual placement and support",placed and Stream.spill_supports(base,upper) and Stream.spill_local_offset(base,upper).is_equal_approx(Vector2(.045,.025)))
	var saved := Save.snapshot(stream)
	var legacy := saved.duplicate(true)
	legacy.version = 11
	check("offset save validates and old format rejects",Save.validate(stream,saved) and not Save.validate(stream,legacy))
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	check("offset actual collision body shifted",body.global_position.is_equal_approx(stream.spill_position(upper)) and body.global_position.distance_to(center)>Stream.SPILL_STACK_STEP)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.8
		camera.global_position = center+Vector3(2,1.6,2)
		camera.look_at(center+Vector3.UP*.14)
		await RenderingServer.frame_post_draw
		check("offset actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_offset_v35.png"))==OK)
	var path := OS.get_cache_dir().path_join("zombixel_offset_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	stream.refresh_many([])
	var restored := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	base = stream._spill_item(base_id)
	upper = stream._spill_item(upper_id)
	check("offset disk and stream preserve support",restored and Stream.spill_supports(base,upper) and stream.spill_instances[upper_id].global_position.is_equal_approx(stream.spill_position(upper)))
	# Launch away from the cart, into the open spill area.
	var axis := (stream.spill_position(base)-actor).slide(Vector3.UP).normalized()
	var props := Stream.spill_stack_properties(stream.spill_stack_members(base),axis)
	var released := stream.try_spill_stack_impact(base_id,axis,float(props.threshold)*2.0)
	check("offset lateral impact detaches top",released and stream.spill_flights.has(upper_id))
	for i in range(20):
		stream.step_spill_flights(.1)
		await physics_frame
	check("offset detached box rests and validates",released and not stream.spill_flights.has(upper_id) and int(upper.get("level",0))==0 and Save.validate(stream,Save.snapshot(stream)))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_rotated_stack(stream: Stream,actor: Vector3) -> void:
	var base_sample := {"x":0.0,"z":0.0,"yaw":0.0,"mass":4.0}
	var upper_sample := {"x":0.0,"z":0.0,"yaw":PI*.5,"mass":6.0,"level":1}
	var polygon := Stream.spill_contact_polygon(upper_sample,base_sample)
	check("rotated contact ninety degrees exact area",is_equal_approx(Stream.spill_polygon_area(polygon),.04))
	check("rotated contact center margin",is_equal_approx(Stream.spill_polygon_margin(polygon,Vector2.ZERO),.10))
	check("rotated contact rejects outside projection",Stream.spill_polygon_margin(polygon,Vector2(.12,0))<0)
	upper_sample.yaw = PI*.25
	polygon = Stream.spill_contact_polygon(upper_sample,base_sample)
	check("rotated contact clips octagonal footprint",polygon.size()==8 and Stream.spill_polygon_area(polygon)<.056 and Stream.spill_polygon_area(polygon)>.04)
	upper_sample.x = .04
	check("rotated contact symmetric area",is_equal_approx(Stream.spill_polygon_area(Stream.spill_contact_polygon(upper_sample,base_sample)),Stream.spill_polygon_area(Stream.spill_contact_polygon(base_sample,upper_sample))))
	var samples: Array[Dictionary] = [base_sample,upper_sample]
	check("rotated support stable with independent orientation",Stream.spill_supports(base_sample,upper_sample) and Stream.spill_stack_stability(samples).stable)
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	var nearby := (center+stream.spill_position(upper))*.5
	check("rotated placement rejects invalid angle",not stream.stack_spilled_cargo(upper_id,base_id,nearby,Vector2.ZERO,NAN))
	var placed := stream.stack_spilled_cargo(upper_id,base_id,nearby,Vector2(.025,.015),PI*.25)
	check("rotated placement uses independent yaw",placed and is_equal_approx(angle_difference(float(base.yaw),float(upper.yaw)),PI*.25))
	var saved := Save.snapshot(stream)
	var legacy := saved.duplicate(true)
	legacy.version = 12
	check("rotated save new format and legacy guard",Save.validate(stream,saved) and not Save.validate(stream,legacy))
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	check("rotated actual body orientation",body.global_basis.is_equal_approx(Basis(Vector3.UP,float(upper.yaw))))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.6
		camera.global_position = center+Vector3(1.7,2.0,1.7)
		camera.look_at(center+Vector3.UP*.13)
		await RenderingServer.frame_post_draw
		check("rotated actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_rotated_v36.png"))==OK)
	var path := OS.get_cache_dir().path_join("zombixel_rotated_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	stream.refresh_many([])
	var restored := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	base = stream._spill_item(base_id)
	upper = stream._spill_item(upper_id)
	check("rotated disk and streaming roundtrip",restored and Stream.spill_supports(base,upper) and is_equal_approx(angle_difference(float(base.yaw),float(upper.yaw)),PI*.25))
	var recovered := stream.recover_cart(actor)
	for i in range(80):
		stream.step_fall(.1)
	var picked := stream.recover_spilled_cargo(base_id,(actor+center)*.5)
	for i in range(20):
		stream.step_spill_flights(.1)
		await physics_frame
	check("rotated support removal settles preserving yaw",recovered and picked and stream.spill_flights.is_empty() and int(upper.get("level",0))==0 and stream.spill_instances[upper_id].global_basis.is_equal_approx(Basis(Vector3.UP,float(upper.yaw))) and Save.validate(stream,Save.snapshot(stream)))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_spill_edge_tip(stream: Stream,actor: Vector3) -> void:
	var lower := {"x":0.0,"z":0.0,"yaw":0.0}
	var upper_sample := {"x":0.0,"z":0.0,"yaw":0.0,"level":1}
	var polygon := Stream.spill_contact_polygon(upper_sample,lower)
	var edge := Stream.spill_tip_edge(polygon,Vector2.ZERO,Vector2.RIGHT)
	check("edge tip selects expected side",is_equal_approx(float(edge.distance),.10) and Vector3(edge.pivot).is_equal_approx(Vector3(.10,-.08,0)))
	check("edge tip rejects invalid projection",Stream.spill_tip_edge(polygon,Vector2(.3,0),Vector2.RIGHT).is_empty())
	var start := Transform3D(Basis(Vector3.UP,.37),Vector3(1,.6,2))
	var tilted := Stream.spill_tip_pose(start,edge,.4)
	check("edge tip maintains fixed pivot",(tilted*Vector3(edge.pivot)).is_equal_approx(start*Vector3(edge.pivot)))
	check("edge tip leans toward impact", (start.basis.inverse()*(tilted.basis.y)).x>0.0)
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	var nearby := (center+stream.spill_position(upper))*.5
	var placed := stream.stack_spilled_cargo(upper_id,base_id,nearby)
	await physics_frame
	await physics_frame
	var direction := (center-actor).slide(Vector3.UP).normalized()
	var props := Stream.spill_stack_properties(stream.spill_stack_members(base),direction)
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	var before := body.global_transform
	var released := stream.try_spill_stack_impact(base_id,direction,float(props.threshold)*2.0)
	var flight: Dictionary = stream.spill_flights.get(upper_id,{})
	check("edge tip real stack starts checked prelude",placed and released and flight.has("tip_edge"))
	stream.step_spill_flights(.08)
	var pivot: Vector3 = flight.get("tip_edge",edge).pivot
	check("edge tip actual body rotates around contact",not body.global_basis.is_equal_approx(before.basis) and (body.global_transform*pivot).is_equal_approx(before*pivot))
	check("edge tip save retains valid final reservation",Save.validate(stream,Save.snapshot(stream)))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.6
		camera.global_position = center+Vector3(1.7,1.2,1.7)
		camera.look_at(center+Vector3.UP*.15)
		await RenderingServer.frame_post_draw
		check("edge tip actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_edge_tip_v37.png"))==OK)
	for i in range(30):
		stream.step_spill_flights(.1)
		await physics_frame
	check("edge tip settles at reserved pose",released and stream.spill_flights.is_empty() and body.global_position.is_equal_approx(stream.spill_position(upper)))
	check("edge tip leaves base unchanged",stream.spill_position(base).is_equal_approx(center) and Save.validate(stream,Save.snapshot(stream)))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_spill_rock(stream: Stream,actor: Vector3) -> void:
	var peak := Stream.spill_rock_peak(.10,.08,.65)
	check("rock peak grows with energy",peak>Stream.spill_rock_peak(.10,.08,.35) and peak<atan2(.10,.08))
	check("rock rejects zero and invalid energy",Stream.spill_rock_peak(.10,.08,0)==0.0 and Stream.spill_rock_peak(.10,.08,NAN)==0.0)
	var period := .5
	check("rock successive rebounds dissipate",is_equal_approx(Stream.spill_rock_angle(.75,peak,period),peak*.38) and is_equal_approx(Stream.spill_rock_angle(1.25,peak,period),peak*.38*.38))
	check("rock returns flat at contact and completion",is_zero_approx(Stream.spill_rock_angle(.5,peak,period)) and is_zero_approx(Stream.spill_rock_angle(1.5,peak,period)))
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	var nearby := (center+stream.spill_position(upper))*.5
	var placed := stream.stack_spilled_cargo(upper_id,base_id,nearby)
	await physics_frame
	await physics_frame
	var direction := (center-actor).slide(Vector3.UP).normalized()
	var props := Stream.spill_stack_properties(stream.spill_stack_members(base),direction)
	var threshold := float(props.threshold)
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	var before := body.global_transform
	var stable := Save.snapshot(stream)
	check("rock rejects weak or supercritical impulses",not stream.try_spill_stack_rock(base_id,direction,threshold*.05) and not stream.try_spill_stack_rock(base_id,direction,threshold*1.1))
	var reacted := stream.try_spill_stack_rock(base_id,direction,threshold*.8)
	var flight: Dictionary = stream.spill_flights.get(upper_id,{})
	check("rock starts without removing support",placed and reacted and flight.get("rock",false) and Stream.spill_supports(base,upper))
	stream.step_spill_flights(.1)
	stream.step_spill_flights(.1)
	check("rock body tilts in place",not body.global_basis.is_equal_approx(before.basis) and body.global_position.distance_to(before.origin)<.1)
	check("rock rejects overlapping impact while active",not stream.try_spill_stack_rock(base_id,direction,threshold*.8) and not stream.try_spill_stack_impact(base_id,direction,threshold*2.0))
	check("rock preserves authoritative save",Save.snapshot(stream).cart.spilled_cargo==stable.cart.spilled_cargo and Save.validate(stream,Save.snapshot(stream)))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.6
		camera.global_position = center+Vector3(1.7,1.2,1.7)
		camera.look_at(center+Vector3.UP*.15)
		await RenderingServer.frame_post_draw
		check("rock actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_rock_v38.png"))==OK)
	for i in range(30):
		stream.step_spill_flights(.1)
		await physics_frame
	check("rock settles at original pose",stream.spill_flights.is_empty() and body.global_transform.is_equal_approx(before) and Save.snapshot(stream)==stable)
	var again := stream.try_spill_stack_rock(base_id,direction,threshold*.8)
	stream.step_spill_flights(.1)
	stream.refresh_many([])
	var restored := Save.restore(stream,stable)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	check("explicit older snapshot restores supported rest",again and restored and stream.spill_flights.is_empty() and stream.spill_instances[upper_id].global_transform.is_equal_approx(before))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_rock_accumulation(stream: Stream,actor: Vector3) -> void:
	check("accumulation phase amplifies aligned outward impact",Stream.spill_rock_coupling(.05,.5,1.0)>.9)
	check("accumulation opposing phase damps",Stream.spill_rock_coupling(.05,.5,-1.0)<-.9 and Stream.spill_rock_coupling(.45,.5,1.0)<-.9)
	check("accumulation residual decays",Stream.spill_rock_residual(1.0,2)<Stream.spill_rock_residual(1.0,1))
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	var nearby := (center+stream.spill_position(upper))*.5
	var placed := stream.stack_spilled_cargo(upper_id,base_id,nearby)
	await physics_frame
	await physics_frame
	var direction := (center-actor).slide(Vector3.UP).normalized()
	var props := Stream.spill_stack_properties(stream.spill_stack_members(base),direction)
	var threshold := float(props.threshold)
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	var stable := Save.snapshot(stream)
	var first := stream.register_spill_stack_impact(base_id,direction,threshold*.65)
	stream.step_spill_flights(.05)
	var flight: Dictionary = stream.spill_flights.get(upper_id,{})
	var pose := body.global_transform
	var coupling := Stream.spill_rock_coupling(float(flight.elapsed),float(flight.period),1.0)
	var cancel := Stream.spill_rock_residual(float(flight.rock_impulse),1)/maxf(coupling,.01)
	var opposed := stream.register_spill_stack_impact(base_id,-direction,cancel)
	check("accumulation opposite impulse queues without teleport",placed and first and opposed and float(flight.rock_pending)<0.0 and body.global_transform.is_equal_approx(pose))
	for i in range(8):
		stream.step_spill_flights(.1)
	check("accumulation cancellation returns flat",stream.spill_flights.is_empty() and body.global_transform.is_equal_approx(flight.tip_start))
	var restarted := stream.register_spill_stack_impact(base_id,direction,threshold*.45)
	stream.step_spill_flights(.05)
	flight = stream.spill_flights.get(upper_id,{})
	var initial_peak := float(flight.peak)
	var reinforced := stream.register_spill_stack_impact(base_id,direction,threshold*.4)
	for i in range(6):
		stream.step_spill_flights(.1)
	var next: Dictionary = stream.spill_flights.get(upper_id,{})
	check("accumulation subcritical reinforcement restarts with larger amplitude",restarted and reinforced and next.get("rock",false) and float(next.get("peak",0.0))>initial_peak)
	check("accumulation remains supported and save unchanged",Save.snapshot(stream).cart.spilled_cargo==stable.cart.spilled_cargo and Stream.spill_supports(base,upper))
	for i in range(30):
		stream.step_spill_flights(.1)
	var started := stream.register_spill_stack_impact(base_id,direction,threshold*.8)
	stream.step_spill_flights(.05)
	flight = stream.spill_flights.get(upper_id,{})
	var accepted := stream.register_spill_stack_impact(base_id,direction,threshold*.8)
	check("accumulation two individually moderate impulses accepted",started and accepted and float(flight.rock_pending)>0.0)
	check("accumulation pending keeps original support until contact",Stream.spill_supports(base,upper) and Save.snapshot(stream).cart.spilled_cargo==stable.cart.spilled_cargo)
	for i in range(12):
		stream.step_spill_flights(.05)
		if int(upper.get("level",0))==0:
			break
	check("accumulation constructive impacts detach at contact",int(upper.get("level",0))==0 and stream.spill_flights.has(upper_id))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.8
		camera.global_position = center+Vector3(1.7,1.2,1.7)
		camera.look_at(center+Vector3.UP*.15)
		stream.step_spill_flights(.08)
		await RenderingServer.frame_post_draw
		check("accumulation actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_accumulation_v39.png"))==OK)
	for i in range(30):
		stream.step_spill_flights(.1)
		await physics_frame
	check("accumulation detached box settles",stream.spill_flights.is_empty() and body.global_position.is_equal_approx(stream.spill_position(upper)))
	check("accumulation final state retains mass and stable base",Save.validate(stream,Save.snapshot(stream)) and is_equal_approx(float(base.mass)+float(upper.mass),10.0) and stream.spill_position(base).is_equal_approx(center))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_stack_cascade(stream: Stream,actor: Vector3,fixture: Dictionary,base_id: int) -> void:
	stream.refresh_many([])
	var restored := Save.restore(stream,fixture)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	var base := stream._spill_item(base_id)
	var members := stream.spill_stack_members(base)
	var center := stream.spill_position(base)
	var direction := (center-actor).slide(Vector3.UP).normalized()
	var transmission := Stream.spill_stack_transmission(members,0)
	check("cascade lower impacts attenuate through extra supports",restored and members.size()==4 and is_equal_approx(transmission,.85*.85) and Stream.spill_stack_transmission(members,2)==1.0)
	var shifted: Array[Dictionary] = members.duplicate(true)
	shifted[3].yaw = wrapf(float(shifted[3].yaw)+PI*.25,-PI,PI)
	check("cascade reduced contact area attenuates more",Stream.spill_stack_transmission(shifted,0)<transmission)
	var residual := Stream.spill_cascade_residual(12,5,16,13)
	check("cascade residual energy decreases",residual>0 and residual*residual/13.0<(12.0*12.0-25.0)/16.0)
	check("cascade subthreshold has no excess energy",Stream.spill_cascade_residual(4,5,16,13)==0.0)
	var props := Stream.spill_stack_properties(members,direction)
	var threshold := float(props.threshold)
	var reacted := stream.register_spill_stack_impact(base_id,direction,threshold*.8)
	var top_id := int(members.back().slot)
	var rock: Dictionary = stream.spill_flights.get(top_id,{})
	check("cascade moderate impact reaches top with attenuation",reacted and rock.get("rock",false) and float(rock.get("rock_impulse",INF))<=threshold*.8*transmission+.00001)
	for i in range(25):
		stream.step_spill_flights(.1)
		await physics_frame
	var released := stream.register_spill_stack_impact(base_id,direction,threshold*5.0)
	var initial: Dictionary = stream.spill_flights.get(top_id,{})
	check("cascade starts with top and reserves residual",released and stream.spill_stack_members(base).size()==3 and initial.get("cascade_ids",[]).size()==3)
	stream.step_spill_flights(.05)
	var snapshot := Save.snapshot(stream)
	var saved_pose := Stream.spill_flight_pose(initial,float(initial.elapsed))
	var path := OS.get_cache_dir().path_join("zombixel_cascade_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	stream.refresh_many([])
	var reloaded := Save.load_file(stream,path)==OK if written else false
	DirAccess.remove_absolute(path)
	stream.refresh(actor)
	base = stream._spill_item(base_id)
	var resumed: Dictionary = stream.spill_flights.get(top_id,{})
	check("cascade disk preserves residual and member ids",reloaded and resumed.get("cascade_ids",[])==initial.get("cascade_ids",[]) and is_equal_approx(float(resumed.get("cascade_impulse",0)),float(initial.get("cascade_impulse",0))))
	check("cascade disk restores exact pose",Save.validate(stream,snapshot) and stream.spill_instances[top_id].global_transform.is_equal_approx(saved_pose))
	await physics_frame
	await physics_frame
	var lowest_count := 3
	var captured := false
	var args := OS.get_cmdline_user_args()
	for i in range(70):
		stream.step_spill_flights(.1)
		await physics_frame
		var count := stream.spill_stack_members(base).size()
		lowest_count = mini(lowest_count,count)
		if args.size()==1 and not captured and count==2 and not stream.spill_flights.is_empty():
			var camera := root.get_camera_3d()
			camera.size = 3.0
			camera.global_position = center+Vector3(2,1.8,2)
			camera.look_at(center+Vector3.UP*.2)
			await RenderingServer.frame_post_draw
			captured = root.get_texture().get_image().save_png(args[0].path_join("cart_spill_cascade_v40.png"))==OK
	check("cascade multiple levels detach progressively",lowest_count<=2)
	check("cascade all detached boxes rest safely",stream.spill_flights.is_empty() and stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_position.is_equal_approx(stream.spill_position(item))))
	check("cascade mass support and base remain valid",Save.validate(stream,Save.snapshot(stream)) and is_equal_approx(stream.cargo_properties().mass+stream.spilled_cargo.reduce(func(sum,item):return sum+float(item.mass),0.0),34.0) and stream.spill_position(base).is_equal_approx(center))
	if args.size()==1:
		check("cascade actual capture",captured)


func _validate_motion_resume(stream: Stream,actor: Vector3) -> void:
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var base_id := int(base.slot)
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	var placed := stream.stack_spilled_cargo(upper_id,base_id,(center+stream.spill_position(upper))*.5)
	await physics_frame
	await physics_frame
	var direction := (center-actor).slide(Vector3.UP).normalized()
	var threshold := float(Stream.spill_stack_properties(stream.spill_stack_members(base),direction).threshold)
	var started := stream.register_spill_stack_impact(base_id,direction,threshold*.8)
	stream.step_spill_flights(.05)
	var queued := stream.register_spill_stack_impact(base_id,direction,threshold*.8)
	var flight: Dictionary = stream.spill_flights[upper_id]
	var pose := Stream.spill_flight_pose(flight,float(flight.elapsed))
	var saved := Save.snapshot(stream)
	check("motion save contains active trajectory and pending impulse",placed and started and queued and saved.cart.has("motion") and Save.validate(stream,saved))
	var bad := saved.duplicate(true)
	bad.cart.motion[str(upper_id)].elapsed = 99.0
	check("motion rejects invalid elapsed",not Save.validate(stream,bad))
	bad = saved.duplicate(true)
	bad.cart.motion[str(upper_id)].landing[0] += 100.0
	check("motion rejects displaced reservation",not Save.validate(stream,bad))
	stream.refresh_many([])
	stream.step_spill_flights(.1)
	check("motion unload freezes timeline",stream.spill_instances.is_empty() and Save.snapshot(stream)==saved)
	stream.refresh(actor)
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	check("motion streaming restores exact interpolated pose",body.global_transform.is_equal_approx(pose))
	stream.refresh_many([])
	var path := OS.get_cache_dir().path_join("zombixel_motion_%s_%s.json" % [OS.get_process_id(),Time.get_ticks_usec()])
	var written := Save.save_file(stream,path)==OK
	var restored := Save.load_file(stream,path)==OK if written else false
	stream.refresh(actor)
	body = stream.spill_instances[upper_id]
	check("motion disk roundtrip retains phase and queued impulse",restored and body.global_transform.is_equal_approx(pose) and is_equal_approx(float(stream.spill_flights[upper_id].rock_pending),float(flight.rock_pending)))
	for i in range(16):
		stream.step_spill_flights(.05)
		if int(stream._spill_item(upper_id).get("level",0))==0:
			break
	check("motion resumed pending impulse detaches box",int(stream._spill_item(upper_id).get("level",0))==0 and stream.spill_flights.has(upper_id))
	stream.step_spill_flights(.1)
	var airborne: Dictionary = stream.spill_flights[upper_id]
	var airborne_pose := body.global_transform
	var airborne_saved := Save.snapshot(stream)
	var airborne_written := Save.save_file(stream,path)==OK
	stream.refresh_many([])
	var airborne_restored := Save.load_file(stream,path)==OK if airborne_written else false
	DirAccess.remove_absolute(path)
	stream.refresh(actor)
	body = stream.spill_instances[upper_id]
	check("motion airborne disk roundtrip",airborne_restored and body.global_transform.is_equal_approx(airborne_pose) and is_equal_approx(float(stream.spill_flights[upper_id].elapsed),float(airborne.elapsed)))
	check("motion airborne snapshot remains valid",Save.validate(stream,airborne_saved))
	for i in range(30):
		stream.step_spill_flights(.1)
		await physics_frame
	check("motion resumed flight settles with valid mass",stream.spill_flights.is_empty() and body.global_position.is_equal_approx(stream.spill_position(stream._spill_item(upper_id))) and Save.validate(stream,Save.snapshot(stream)))
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_spill_optimization(stream: Stream,actor: Vector3) -> void:
	var original := Save.snapshot(stream)
	var base: Dictionary = stream.spilled_cargo[1]
	var upper: Dictionary = stream.spilled_cargo[0]
	var upper_id := int(upper.slot)
	var center := stream.spill_position(base)
	stream.reset_spill_metrics()
	for i in range(20):
		stream.step_spill_flights(.1)
	check("optimization idle boxes perform zero substeps or queries",stream.spill_tick_steps==0 and stream.spill_overlap_queries==0 and stream.spill_sweep_queries==0)
	var shape := stream.spill_shape()
	check("optimization reuses immutable query shape",shape==stream.spill_shape() and shape.size.is_equal_approx(Stream.SPILL_SIZE))
	stream.terrain_rid_cache.clear()
	var first := stream.cart_terrain_exclusions(center)
	var count := first.size()
	first.clear()
	var second := stream.cart_terrain_exclusions(center)
	check("optimization terrain cache isolates caller mutation",count>0 and second.size()==count and stream.terrain_cache_hits==1 and stream.terrain_cache_misses==1)
	var body: AnimatableBody3D = stream.spill_instances[upper_id]
	var far := body.global_transform
	far.origin += Vector3.RIGHT*10.0
	check("optimization isolated contact skips narrow phase",stream._spill_contact_id(body,far)==-1 and stream.spill_contact_skips==1)
	var placed := stream.stack_spilled_cargo(upper_id,int(base.slot),(center+stream.spill_position(upper))*.5)
	await physics_frame
	await physics_frame
	var direction := (center-actor).slide(Vector3.UP).normalized()
	var threshold := float(Stream.spill_stack_properties(stream.spill_stack_members(base),direction).threshold)
	var started := stream.register_spill_stack_impact(int(base.slot),direction,threshold*.8)
	stream.reset_spill_metrics()
	stream.step_spill_flights(.1)
	check("optimization active motion retains collision queries",placed and started and stream.spill_tick_steps==6 and stream.spill_overlap_queries>0 and stream.terrain_cache_hits>0)
	var saved := Save.snapshot(stream)
	stream.refresh_many([])
	stream.reset_spill_metrics()
	for i in range(20):
		stream.step_spill_flights(.1)
	check("optimization unloaded motion has zero substeps and queries",stream.spill_tick_steps==0 and stream.spill_overlap_queries==0 and Save.snapshot(stream)==saved)
	check("optimization terrain cache invalidated on unload",stream.terrain_rid_cache.is_empty())
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	for i in range(25):
		stream.step_spill_flights(.1)
		await physics_frame
	check("optimization reload resumes and settles",stream.spill_flights.is_empty() and stream.terrain_cache_misses>0 and Save.validate(stream,Save.snapshot(stream)))
	print("SPILL_OPTIMIZATION resident_steps=",stream.spill_tick_steps," cache_hits=",stream.terrain_cache_hits," cache_misses=",stream.terrain_cache_misses," overlap=",stream.spill_overlap_queries," sweep=",stream.spill_sweep_queries)
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_spill_budget(stream: Stream,actor: Vector3) -> void:
	var original := Save.snapshot(stream)
	var anchor := stream.spill_position(stream.spilled_cargo[0])
	# Build eight separate, fully checked slides in the real loaded world.
	stream.refresh_many([])
	var empty := original.duplicate(true)
	empty.cart.spilled_cargo = []
	empty.cart.cargo = [0,0,0,0,0,0,0,0]
	Save.restore(stream,empty)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	for z in range(-4,5):
		for x in range(-4,5):
			if stream.spilled_cargo.size()>=8:
				break
			var start := anchor+Vector3(float(x)*.75,0,float(z)*.75)
			var item := {"slot":stream.spilled_cargo.size(),"mass":6.0,"x":start.x,"z":start.z,"yaw":0.0}
			if not stream._spill_landing_clear(item):
				continue
			var origin := stream.spill_position(item)
			var end := item.duplicate()
			end.x += .20
			if not stream._spill_landing_clear(end):
				continue
			var flight := {"origin":origin,"landing":stream.spill_position(end),"yaw":0.0,"duration":.6,"elapsed":0.0,"ground_slide":true}
			if not stream._flight_path_clear(flight):
				continue
			stream.spilled_cargo.append(end)
			stream.spill_flights[int(end.slot)] = flight
			stream._spawn_spill(end)
			await physics_frame
			await physics_frame
		if stream.spilled_cargo.size()>=8:
			break
	check("budget eight active boxes full 48 kg",stream.spill_flights.size()==8 and Save.validate(stream,Save.snapshot(stream)))
	var fixture := Save.snapshot(stream)
	stream.spill_step_budget = 48
	stream.reset_spill_metrics()
	var tick := Time.get_ticks_usec()
	stream.step_spill_flights(.1)
	var full_usec := Time.get_ticks_usec()-tick
	var full_work := stream.spill_last_work
	check("budget full setting advances 48 body steps",full_work==48 and is_zero_approx(stream.spill_time_debt))
	stream.refresh_many([])
	Save.restore(stream,fixture)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	stream.spill_step_budget = 24
	stream.reset_spill_metrics()
	tick = Time.get_ticks_usec()
	stream.step_spill_flights(.1)
	var limited_usec := Time.get_ticks_usec()-tick
	var limited_work := stream.spill_last_work
	check("budget limited setting admits only 24 body steps",limited_work==24 and stream.spill_budget_deferrals==1)
	check("budget all eight objects retain same phase",stream.spill_flights.values().all(func(flight):return is_equal_approx(float(flight.elapsed),.05)))
	check("budget bounded debt preserves deferred time",is_equal_approx(stream.spill_time_debt,.05))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 8.0
		camera.global_position = anchor+Vector3(4,5,4)
		camera.look_at(anchor)
		await RenderingServer.frame_post_draw
		check("budget actual capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_budget_v43.png"))==OK)
	for i in range(4):
		stream.step_spill_flights(.1)
		await physics_frame
	check("budget caps backlog and peak work",stream.spill_time_debt<=Stream.SPILL_MAX_DEBT and stream.spill_peak_work<=24)
	check("budget active checks still performed",stream.spill_overlap_queries>=limited_work and stream.spill_sweep_queries>0)
	for i in range(30):
		stream.step_spill_flights(1.0/60.0)
		await physics_frame
	check("budget all eight settle without starvation",stream.spill_flights.is_empty() and stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_position.is_equal_approx(stream.spill_position(item))))
	check("budget final state conserves 48 kg",Save.validate(stream,Save.snapshot(stream)) and is_equal_approx(stream.spilled_cargo.reduce(func(sum,item):return sum+float(item.mass),0.0),48.0))
	print("SPILL_BUDGET full_work=",full_work," limited_work=",limited_work," full_usec=",full_usec," limited_usec=",limited_usec," peak_work=",stream.spill_peak_work," deferrals=",stream.spill_budget_deferrals)
	await _validate_spill_lod(stream,actor,fixture)
	await _validate_mixed_lod(stream,actor,fixture)
	_validate_spatial_index()
	_validate_spill_island_graph()
	_validate_incremental_index()
	_validate_terrain_cache(stream)
	await _validate_free_cells(stream)
	await _validate_query_reuse(stream)
	await _benchmark_spill(stream,actor,fixture)
	stream.spill_step_budget = Stream.SPILL_STEP_BUDGET
	stream.refresh_many([])
	Save.restore(stream,original)
	stream.refresh(actor)
	await physics_frame
	await physics_frame


func _validate_spill_lod(stream: Stream,actor: Vector3,fixture: Dictionary) -> void:
	var single := fixture.duplicate(true)
	var item: Dictionary = single.cart.spilled_cargo[0]
	var id := int(item.slot)
	var key := str(id)
	var motion: Dictionary = single.cart.motion[key]
	single.cart.spilled_cargo = [item]
	single.cart.motion = {key:motion}
	stream.refresh_many([])
	var restored := Save.restore(stream,single)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	var body: AnimatableBody3D = stream.spill_instances[id]
	var origin := body.global_position
	var far := origin+Vector3.RIGHT*40.0
	var medium := origin+Vector3.RIGHT*28.0
	var near := origin+Vector3.RIGHT*20.0
	check("lod near focus keeps full detail",restored and not stream._spill_lod_eligible([id]))
	stream.spill_step_budget = 48
	stream.reset_spill_metrics()
	for i in range(6):
		stream.step_spill_flights(1.0/60.0)
	var fine_pose := body.global_transform
	var fine_queries := stream.spill_overlap_queries
	check("lod fine six fixed steps",fine_queries==6 and stream.spill_lod_coarse_steps==0)
	stream.refresh_many([])
	Save.restore(stream,single)
	stream.refresh(far)
	await physics_frame
	await physics_frame
	body = stream.spill_instances[id]
	stream.reset_spill_metrics()
	check("lod distant isolated straight path eligible",stream._spill_lod_eligible([id]))
	stream.step_spill_flights(1.0/60.0)
	check("lod first distant callback defers half interval",stream.spill_overlap_queries==0 and is_equal_approx(stream.spill_time_debt,1.0/60.0))
	for i in range(5):
		stream.step_spill_flights(1.0/60.0)
	var coarse_queries := stream.spill_overlap_queries
	check("lod distant three swept checks instead of six",stream.spill_lod_coarse_steps==3 and coarse_queries==3 and stream.spill_sweep_queries==3)
	check("lod same simulated phase and pose",is_equal_approx(float(stream.spill_flights[id].elapsed),.1) and body.global_transform.is_equal_approx(fine_pose))
	stream.refresh(medium)
	check("lod hysteresis retains distant tier at 28 meters",stream._spill_lod_eligible([id]))
	stream.step_spill_flights(1.0/60.0)
	var elapsed := float(stream.spill_flights[id].elapsed)
	stream.refresh_many([far,near])
	check("lod secondary nearby focus promotes full detail",not stream._spill_lod_eligible([id]))
	stream.step_spill_flights(1.0/60.0)
	check("lod promotion processes deferred time without jump",is_equal_approx(float(stream.spill_flights[id].elapsed),elapsed+1.0/30.0) and is_zero_approx(stream.spill_time_debt))
	stream.refresh(far)
	var active: Dictionary = stream.spill_flights[id]
	active.spin = .2
	check("lod rotating path always remains fine",not stream._spill_lod_eligible([id]))
	active.erase("spin")
	# A thin live obstacle intersects the next swept segment but not the
	# initial pose. The coarse proposal must reject it.
	var obstacle := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(.01,.3,.3)
	collision.shape = box
	obstacle.add_child(collision)
	stream.add_child(obstacle)
	obstacle.global_position = body.global_position+Vector3.RIGHT*.125
	await physics_frame
	await physics_frame
	check("lod live obstacle rejects coarse sweep",stream._spill_lod_round([id],1.0/30.0).is_empty())
	obstacle.free()
	await physics_frame
	for i in range(50):
		stream.step_spill_flights(1.0/60.0)
		await physics_frame
	check("lod finishes at valid reserved position",stream.spill_flights.is_empty() and body.global_position.is_equal_approx(stream.spill_position(stream._spill_item(id))) and Save.validate(stream,Save.snapshot(stream)))
	print("SPILL_LOD fine_queries=",fine_queries," coarse_queries=",coarse_queries," coarse_steps=",stream.spill_lod_coarse_steps)


func _validate_mixed_lod(stream: Stream,actor: Vector3,fixture: Dictionary) -> void:
	var mixed := fixture.duplicate(true)
	mixed.cart.spilled_cargo.resize(1)
	var near_item: Dictionary = mixed.cart.spilled_cargo[0]
	var near_id := int(near_item.slot)
	mixed.cart.motion = {str(near_id):fixture.cart.motion[str(near_id)]}
	stream.refresh_many([])
	Save.restore(stream,mixed)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	var far_id := (near_id+1)%8
	var found := false
	for radius in [40.0,48.0,56.0]:
		for angle in range(24):
			var point := actor+Vector3.RIGHT.rotated(Vector3.UP,TAU*float(angle)/24.0)*float(radius)
			var item := {"slot":far_id,"mass":6.0,"x":point.x,"z":point.z,"yaw":0.0}
			if not stream._spill_landing_clear(item):
				continue
			var origin := stream.spill_position(item)
			var end := item.duplicate()
			end.x += .20
			if not stream._spill_landing_clear(end):
				continue
			var flight := {"origin":origin,"landing":stream.spill_position(end),"yaw":0.0,"duration":.6,"elapsed":0.0,"ground_slide":true}
			if not stream._flight_path_clear(flight):
				continue
			stream.spilled_cargo.append(end)
			stream.spill_flights[far_id] = flight
			stream._spawn_spill(end)
			found = true
			break
		if found:
			break
	check("mixed lod two separated valid trajectories",found and Save.validate(stream,Save.snapshot(stream)))
	if not found:
		for i in range(9):
			check("mixed lod fixture unavailable",false)
		return
	await physics_frame
	await physics_frame
	var far_body: AnimatableBody3D = stream.spill_instances[far_id]
	var far_origin := far_body.global_position
	check("mixed lod near fine and far coarse simultaneously eligible",not stream._spill_lod_eligible([near_id]) and stream._spill_lod_eligible([far_id]))
	var initial_islands := stream._spill_islands()
	check("islands real separated trajectories form two active groups",initial_islands.groups.size()==2 and initial_islands.groups.all(func(group):return not group.sleeping))
	var original_far_motion: Dictionary = Save.encode_motion(stream.spill_flights[far_id])
	stream.reset_spill_metrics()
	stream.step_spill_flights(1.0/60.0)
	check("mixed lod near advances while far defers",is_equal_approx(float(stream.spill_flights[near_id].elapsed),1.0/60.0) and is_zero_approx(float(stream.spill_flights[far_id].elapsed)) and stream.spill_lod_pending.has(far_id))
	for i in range(5):
		stream.step_spill_flights(1.0/60.0)
	check("mixed lod both reach equal phase",is_equal_approx(float(stream.spill_flights[near_id].elapsed),.1) and is_equal_approx(float(stream.spill_flights[far_id].elapsed),.1))
	check("mixed lod nine overlap queries instead of twelve",stream.spill_overlap_queries==9 and stream.spill_lod_coarse_steps==3 and stream.spill_lod_mixed_steps==6)
	check("index actual mixed rounds reuse index across rounds",stream.spill_index_builds==1 and stream.spill_index_reuses==5 and stream.spill_index_possible_pairs==12 and stream.spill_index_candidates==0)
	check("cache mixed rounds reuse graph across rounds",stream.spill_island_builds==1 and stream.spill_island_reuses==5)
	print("SPILL_CACHE builds=",stream.spill_index_builds," reuses=",stream.spill_index_reuses," graph_builds=",stream.spill_island_builds," graph_reuses=",stream.spill_island_reuses)
	print("SPILL_INDEX live_builds=",stream.spill_index_builds," tested=",stream.spill_index_candidates," possible=",stream.spill_index_possible_pairs)
	stream.step_spill_flights(1.0/60.0)
	var before := float(stream.spill_flights[far_id].elapsed)
	stream.refresh_many([actor,far_origin])
	stream.step_spill_flights(1.0/60.0)
	check("mixed lod promotion catches up deferred far box",is_equal_approx(float(stream.spill_flights[far_id].elapsed),before+1.0/30.0) and not stream.spill_lod_pending.has(far_id))
	check("mixed lod promotion preserves near clock",is_equal_approx(float(stream.spill_flights[near_id].elapsed),float(stream.spill_flights[far_id].elapsed)))
	stream.refresh(actor)
	var far_flight: Dictionary = stream.spill_flights[far_id]
	var old_landing: Vector3 = far_flight.landing
	far_flight.landing = stream.spill_instances[near_id].global_position
	check("mixed lod intersecting corridors force fine detail",not stream._spill_lod_eligible([far_id]))
	far_flight.landing = old_landing
	var context := {}
	var first_index := stream._spill_spatial_index(context)
	check("index unchanged revision reuses snapshot",is_same(first_index,stream._spill_spatial_index(context)))
	stream.spill_spatial_revision += 1
	far_flight.landing = stream.spill_instances[near_id].global_position
	var rebuilt := stream._spill_spatial_index(context)
	check("index revised reservation rebuilds and detects crossing",not is_same(first_index,rebuilt) and Stream.spill_index_neighbors(rebuilt,far_id).has(near_id))
	far_flight.landing = old_landing
	stream.spill_spatial_revision += 1
	stream.spill_step_budget = 16
	for i in range(40):
		stream.step_spill_flights(1.0/60.0)
		await physics_frame
	check("mixed lod finishes without starvation within budget",stream.spill_flights.is_empty() and stream.spill_peak_work<=16)
	check("mixed lod all final poses and mass valid",Save.validate(stream,Save.snapshot(stream)) and stream.spilled_cargo.all(func(item):return stream.spill_instances[int(item.slot)].global_position.is_equal_approx(stream.spill_position(item))) and is_equal_approx(stream.spilled_cargo.reduce(func(sum,item):return sum+float(item.mass),0.0),12.0))
	print("SPILL_MIXED_LOD fine_and_coarse_queries=9 baseline=12 mixed_steps=",stream.spill_lod_mixed_steps)
	var rest := Save.snapshot(stream)
	var partly_active := rest.duplicate(true)
	partly_active.cart.motion = {str(far_id):original_far_motion}
	stream.refresh_many([])
	var loaded := Save.restore(stream,partly_active)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	var state := stream._spill_islands()
	check("islands independent sleep and wake state",loaded and state.groups.size()==2 and state.membership[near_id].sleeping and not state.membership[far_id].sleeping)
	var near_body: AnimatableBody3D = stream.spill_instances[near_id]
	var near_pose := near_body.global_transform
	stream.reset_spill_metrics()
	stream.step_spill_flights(.1)
	check("islands sleeping group remains solid while other advances",stream.spill_island_sleep_skips>0 and near_body.global_transform.is_equal_approx(near_pose) and near_body.collision_layer==1 and float(stream.spill_flights[far_id].elapsed)>0.0)
	print("SPILL_ISLANDS sleeping_skips=",stream.spill_island_sleep_skips," builds=",stream.spill_island_builds," active_steps=",stream.spill_body_steps)
	var both := partly_active.duplicate(true)
	both.cart.motion[str(near_id)] = fixture.cart.motion[str(near_id)]
	stream.refresh_many([])
	var reloaded := Save.restore(stream,both)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	state = stream._spill_islands()
	check("islands restored active trajectory wakes resting group",reloaded and not state.membership[near_id].sleeping and state.membership[near_id].active==[near_id])
	stream.refresh_many([])
	Save.restore(stream,rest)
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	state = stream._spill_islands()
	check("islands all resting groups sleep after restore",state.groups.size()==2 and state.groups.all(func(group):return group.sleeping))
	var resting_index := stream._spill_spatial_index({})
	stream.refresh(actor)
	check("cache unchanged chunk refresh retains index",is_same(resting_index,stream._spill_spatial_index({})))
	var resting_body: AnimatableBody3D = stream.spill_instances[near_id]
	var old_pose := resting_body.global_transform
	resting_body.global_position += Vector3.RIGHT*3.0
	var changed_index := stream._spill_spatial_index({})
	check("cache movement outside envelope updates bounds",not is_same(resting_index,changed_index) and changed_index.corridors[near_id].has_point(Vector2(resting_body.global_position.x,resting_body.global_position.z)))
	resting_body.global_transform = old_pose
	stream.refresh_many([])
	check("cache unloaded bodies removed",stream._spill_spatial_index({}).corridors.is_empty())
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	check("cache reload reconstructs both sleeping islands",stream._spill_islands().groups.size()==2 and stream._spill_islands().groups.all(func(group):return group.sleeping))


func _validate_spatial_index() -> void:
	var separated := {}
	for id in range(8):
		separated[id] = Rect2(Vector2(float(id%4)*12.0-24.0,float(id/4)*12.0-12.0),Vector2(2.0,2.0))
	var index := Stream.spill_make_index(separated)
	var tested := 0
	var isolated := true
	for id in separated:
		var stats := {}
		isolated = isolated and Stream.spill_index_neighbors(index,int(id),stats).is_empty()
		tested += int(stats.get("tested",0))
	check("index eight separated boxes require no pair comparisons",isolated and tested==0)
	var touching := {0:Rect2(-6,-2,2,2),1:Rect2(-4,-2,2,2),2:Rect2(0,-2,2,2)}
	index = Stream.spill_make_index(touching)
	check("index negative cell boundary detects touching corridors",Stream.spill_index_neighbors(index,0)==[1] and Stream.spill_index_neighbors(index,1)==[0])
	var duplicates := {0:Rect2(-2,-2,8,8),1:Rect2(0,0,4,4)}
	index = Stream.spill_make_index(duplicates)
	var stats := {}
	check("index shared buckets deduplicate pairs",Stream.spill_index_neighbors(index,0,stats)==[1] and int(stats.tested)==1)
	var long_path := {0:Rect2(-200,-200,400,400),1:Rect2(30,30,2,2),2:Rect2(300,300,2,2)}
	index = Stream.spill_make_index(long_path)
	check("index oversized path uses bounded overflow fallback",index.overflow==[0] and Stream.spill_index_neighbors(index,0)==[1] and Stream.spill_index_neighbors(index,1)==[0] and Stream.spill_index_neighbors(index,2).is_empty())
	var rng := RandomNumberGenerator.new()
	rng.seed = 46312
	var exact := true
	var comparisons := 0
	for trial in range(120):
		var corridors := {}
		for id in range(8):
			corridors[id] = Rect2(Vector2(rng.randf_range(-12,12),rng.randf_range(-12,12)),Vector2(rng.randf_range(.1,8),rng.randf_range(.1,8)))
		index = Stream.spill_make_index(corridors)
		for id in corridors:
			var expected: Array[int] = []
			for other in corridors:
				if other!=id and corridors[id].intersects(corridors[other],true):
					expected.append(int(other))
			expected.sort()
			stats = {}
			exact = exact and Stream.spill_index_neighbors(index,int(id),stats)==expected
			comparisons += int(stats.get("tested",0))
	check("index 120 seeded fixtures match brute force",exact)
	check("index randomized candidates reduce pair comparisons",comparisons<120*8*7)
	check("index empty set is bounded",Stream.spill_make_index({}).buckets.is_empty())
	print("SPILL_INDEX synthetic_tested=",comparisons," brute_force=",120*8*7," separated_tested=",tested)


func _validate_spill_island_graph() -> void:
	var corridors := {7:Rect2(30,30,2,2),2:Rect2(3,0,2,2),0:Rect2(0,0,2,2),1:Rect2(1.5,0,2,2),4:Rect2(-20,0,2,2)}
	var index := Stream.spill_make_index(corridors)
	var graph := Stream.spill_make_islands(index,[2])
	check("islands graph transitive bridge groups three bodies",graph.groups.size()==3 and graph.membership[0].members==[0,1,2] and graph.membership[2].active==[2])
	check("islands isolated stationary groups sleep",graph.membership[4].sleeping and graph.membership[7].sleeping and not graph.membership[1].sleeping)
	var linked := Stream.spill_make_islands(index,[2],{2:[7]})
	check("islands explicit cascade links distant groups",linked.groups.size()==2 and linked.membership[7].members==[0,1,2,7] and not linked.membership[7].sleeping)
	corridors[1] = Rect2(15,15,2,2)
	var split := Stream.spill_make_islands(Stream.spill_make_index(corridors),[2])
	check("islands graph splits when bridge moves",split.groups.size()==5 and split.membership[0].sleeping and split.membership[2].members==[2])
	check("islands empty graph safe",Stream.spill_make_islands(Stream.spill_make_index({}),[]).groups.is_empty())


func _validate_incremental_index() -> void:
	var initial := {0:Rect2(-6,-2,2,2),1:Rect2(-4,-2,2,2),2:Rect2(20,20,2,2),3:Rect2(-200,-200,400,400)}
	var original := Stream.spill_make_index(initial)
	var next := initial.duplicate()
	next[1] = Rect2(20,20,2,2)
	var stats := {}
	var updated := Stream.spill_update_index(original,next,stats)
	check("cache incremental move touches one entry",int(stats.dirty)==1 and Stream.spill_index_neighbors(updated,1)==[2,3])
	check("cache incremental update preserves original snapshot",Stream.spill_index_neighbors(original,1)==[0,3] and original.corridors==initial)
	next = next.duplicate()
	next.erase(3)
	next[4] = Rect2(-400,-400,800,800)
	var changed := Stream.spill_update_index(updated,next,stats)
	check("cache incremental removal and overflow insertion match rebuild",int(stats.dirty)==2 and changed.overflow==[4] and changed.buckets==Stream.spill_make_index(next).buckets)


func _terrain_clear_reference(stream: Stream,pose: Transform3D) -> bool:
	if not stream.chunks.has(stream.cart_chunk(pose.origin)):
		return false
	for x in [-1.0,1.0]:
		for y in [-1.0,1.0]:
			for z in [-1.0,1.0]:
				var corner := pose*Vector3(x*Stream.SPILL_SIZE.x*.5,y*Stream.SPILL_SIZE.y*.5,z*Stream.SPILL_SIZE.z*.5)
				var ground := Vector2(corner.x,corner.z)
				if not stream.chunks.has(stream.cart_chunk(corner)) or not stream.layout.passable(ground) or corner.y<stream.layout.height_at(ground)-.025:
					return false
	return true

func _validate_terrain_cache(stream: Stream) -> void:
	stream.reset_spill_metrics()
	var rng := RandomNumberGenerator.new()
	rng.seed = 49123
	var bounds: Rect2 = stream.layout.bounds
	var max_error := 0.0
	var sloped := false
	for i in range(180):
		var p := bounds.position+bounds.size*Vector2(rng.randf(),rng.randf())
		var expected: float = stream.layout.height_at(p)
		max_error = maxf(max_error,absf(stream.spill_terrain_height(p)-expected))
		sloped = sloped or expected>.1
	check("terrain cache matches 180 world samples including slopes",max_error<.000001 and sloped)
	var boundary_error := 0.0
	for base in [Vector2(-48,-32),Vector2(-16,16),Vector2(32,48)]:
		for offset in [Vector2.ZERO,Vector2(8,8),Vector2(15.999,0),Vector2(16,16),Vector2(-.001,-.001)]:
			var p: Vector2 = base+offset
			boundary_error = maxf(boundary_error,absf(stream.spill_terrain_height(p)-float(stream.layout.height_at(p))))
	check("terrain cache exact on cell boundaries and diagonals",boundary_error<.000001)
	check("terrain cache memory bounded after random sampling",stream.spill_height_vertices.size()<=Stream.SPILL_HEIGHT_CACHE_LIMIT)
	var item: Dictionary = stream.spilled_cargo[0]
	var body: AnimatableBody3D = stream.spill_instances[int(item.slot)]
	var pose := body.global_transform
	stream.reset_spill_metrics()
	var valid := true
	for i in range(20):
		valid = valid and stream._spill_terrain_clear(pose)
	check("terrain cache flat valid pose uses four unique samples",valid and stream.spill_terrain_samples==80 and stream.spill_terrain_duplicates==80)
	check("terrain cache repeated poses reuse grid vertices",stream.spill_height_hits>300 and stream.spill_height_misses<=16)
	print("SPILL_TERRAIN samples=",stream.spill_terrain_samples," duplicate_skips=",stream.spill_terrain_duplicates," vertex_hits=",stream.spill_height_hits," vertex_misses=",stream.spill_height_misses," max_error=",max_error)
	var same := true
	for i in range(24):
		var trial := pose
		trial.basis = Basis.from_euler(Vector3(rng.randf_range(-.4,.4),float(item.yaw),rng.randf_range(-.4,.4)))
		trial.origin += Vector3(rng.randf_range(-.1,.1),rng.randf_range(-.08,.15),rng.randf_range(-.1,.1))
		same = same and stream._spill_terrain_clear(trial)==_terrain_clear_reference(stream,trial)
	check("terrain cache tilted poses match original eight-corner checks",same)
	var below := pose
	below.origin.y -= .2
	check("terrain cache still rejects ground penetration",not stream._spill_terrain_clear(below))
	stream.clear_spill_height_cache()
	check("terrain cache explicit invalidation clears world identity",stream.spill_height_vertices.is_empty() and stream.spill_height_identity.is_empty())


func _validate_free_cells(stream: Stream) -> void:
	stream.reset_spill_metrics()
	var rng := RandomNumberGenerator.new()
	rng.seed = 50123
	var bounds: Rect2 = stream.layout.bounds
	var same := true
	for i in range(180):
		var p := bounds.position+bounds.size*Vector2(rng.randf(),rng.randf())
		same = (stream.spill_layout_passable(p)==stream.layout.passable(p)) and same
	check("free cell cache matches authoritative predicate across world",same)
	var boundary := bounds.position+Vector2(.1,.1)
	check("free cell cache does not certify outside world margin",not stream.spill_layout_passable(boundary))
	var buildings: Array = stream.layout.buildings
	var parcel: Dictionary = buildings[0]
	var center := Vector2(parcel.position.x,parcel.position.z)
	var parcel_cell := Rect2(center.floor(),Vector2.ONE)
	check("free cell cache declines certification inside building parcel",not stream._spill_certify_free(parcel_cell))
	var water: Array = stream.layout.water
	var wet: Vector2 = water[0].rect.get_center()
	check("free cell cache declines certification near water and crossings",not stream._spill_certify_free(Rect2(wet.floor(),Vector2.ONE)))
	var anchor := stream.spill_position(stream.spilled_cargo[0])
	var free_pose := Transform3D.IDENTITY
	var found := false
	for z in range(-8,9):
		for x in range(-8,9):
			var point := Vector2(anchor.x,anchor.z).floor()+Vector2(x+.5,z+.5)
			if not stream._spill_certify_free(Rect2(point.floor(),Vector2.ONE)):
				continue
			var height: float = stream.layout.height_at(point)
			var pose := Transform3D(Basis.IDENTITY,Vector3(point.x,height+Stream.SPILL_SIZE.y*.5+.01,point.y))
			if stream._spill_flight_clear(pose,pose):
				free_pose = pose
				found = true
				break
		if found:
			break
	check("free cell cache finds certified live clear pose",found)
	if not found:
		for i in range(3):
			check("free cell fixture unavailable",false)
		return
	stream.reset_spill_metrics()
	var point := Vector2(free_pose.origin.x,free_pose.origin.z)
	var valid := true
	for i in range(100):
		var sample := point+Vector2(rng.randf_range(-.4,.4),rng.randf_range(-.4,.4))
		valid = stream.spill_layout_passable(sample) and valid
	check("free cell repeated distinct points use one certification",valid and stream.spill_free_builds==1 and stream.spill_free_hits==100 and stream.spill_free_fallbacks==0)
	print("SPILL_FREE_CELL queries=",100," certifications=",stream.spill_free_builds," certified=",stream.spill_free_hits," fallback=",stream.spill_free_fallbacks)
	var obstacle := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(.2,.2,.2)
	collision.shape = shape
	obstacle.add_child(collision)
	stream.add_child(obstacle)
	obstacle.global_position = free_pose.origin
	await physics_frame
	await physics_frame
	check("free cell cache never bypasses newly inserted physical collider",stream.spill_layout_passable(point) and not stream._spill_flight_clear(free_pose,free_pose))
	obstacle.free()
	await physics_frame
	stream.clear_spill_free_cache()
	check("free cell explicit invalidation rebuilds certification",stream.spill_free_cells.is_empty() and stream.spill_layout_passable(point) and stream.spill_free_builds==2 and stream.spill_free_cells.size()==1)


func _validate_query_reuse(stream: Stream) -> void:
	stream.reset_spill_metrics()
	var item: Dictionary = stream.spilled_cargo[0]
	var body: AnimatableBody3D = stream.spill_instances[int(item.slot)]
	var pose := body.global_transform
	var rid := body.get_rid()
	var first := stream._spill_query("flight",pose,3,.012,[rid])
	first.motion = Vector3.RIGHT
	first.collide_with_areas = true
	first.collide_with_bodies = false
	var second := stream._spill_query("flight",pose,3,.012,[])
	check("query pool resets motion masks flags and exclusions",first==second and second.motion==Vector3.ZERO and second.exclude.is_empty() and second.collide_with_bodies and not second.collide_with_areas and second.collision_mask==3 and is_equal_approx(second.margin,.012))
	var contact := stream._spill_query("contact",pose,1,.025,[rid])
	var landing := stream._spill_query("landing",pose,3,.012,[])
	check("query pool separate purposes never alias",contact!=second and landing!=second and contact!=landing and contact.exclude==[rid] and contact.collision_mask==1)
	stream.reset_spill_metrics()
	var clear := true
	for i in range(60):
		clear = stream._spill_flight_clear(pose,pose,rid) and clear
	check("query pool repeated live checks remain clear",clear and stream.spill_overlap_queries==60)
	check("query pool sixty checks allocate once",stream.spill_query_allocations==1 and stream.spill_query_reuses==59 and stream.spill_query_slots.size()==1)
	print("SPILL_QUERY_POOL checks=",stream.spill_overlap_queries," allocations=",stream.spill_query_allocations," reuses=",stream.spill_query_reuses)
	check("query pool previous exclusion cannot hide live collider",not stream._spill_flight_clear(pose,pose))
	check("query pool exclusion restored only on request",stream._spill_flight_clear(pose,pose,rid))
	var corners_ok := true
	var i := 0
	for x in [-1.0,1.0]:
		for y in [-1.0,1.0]:
			for z in [-1.0,1.0]:
				corners_ok = corners_ok and Stream.SPILL_CORNERS[i].is_equal_approx(Vector3(x,y,z)*Stream.SPILL_SIZE*.5)
				i += 1
	check("query pool constant corners match original geometry",corners_ok)
	stream.reset_spill_metrics()
	check("query pool reset releases all cached parameter objects",stream.spill_query_slots.is_empty() and stream.spill_query_allocations==0)
	await physics_frame


func _bench_stats(samples: Array) -> Dictionary:
	var sorted := samples.duplicate()
	sorted.sort()
	return {"n":sorted.size(),"median_us":sorted[sorted.size()/2],"max_us":sorted.back(),"min_us":sorted.front()}

func _bench_rewind(stream: Stream,fixture: Dictionary) -> void:
	stream.spill_flights.clear()
	stream.spill_time_debt = 0.0
	stream.spill_lod_pending.clear()
	stream.spill_lod_members.clear()
	stream.spill_lod_coarse = false
	stream.spill_spatial_revision += 1
	for key in fixture.cart.motion:
		var id := int(key)
		var flight := Save.decode_motion(fixture.cart.motion[key])
		stream.spill_flights[id] = flight
		stream.spill_instances[id].global_transform = Stream.spill_flight_pose(flight,0.0)

func _bench_reference_query(stream: Stream,pose: Transform3D,previous: Transform3D,rid: RID) -> bool:
	if not _terrain_clear_reference(stream,pose):
		return false
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = stream.spill_shape()
	query.transform = pose
	query.collision_mask = 3
	query.margin = .012
	var exclusions := stream.cart_terrain_exclusions(pose.origin)
	exclusions.append(rid)
	query.exclude = exclusions
	var space := stream.get_world_3d().direct_space_state
	if not space.intersect_shape(query,1).is_empty():
		return false
	query.transform = previous
	query.motion = pose.origin-previous.origin
	if query.motion.length_squared()>.00000001:
		var result := space.cast_motion(query)
		if result.size()!=2 or result[0]<.999:
			return false
	return true

func _benchmark_spill(stream: Stream,actor: Vector3,fixture: Dictionary) -> void:
	# Measure only synchronous script calls, not scene loading or rendering.
	# One warmup and seven measured trials; no wall-time pass threshold.
	var idle: Array = []
	stream.spill_profile_enabled = false
	stream.reset_spill_metrics()
	for trial in range(8):
		var start := Time.get_ticks_usec()
		for i in range(1000):
			stream.step_spill_flights(1.0/60.0)
		if trial>0:
			idle.append(Time.get_ticks_usec()-start)
	check("benchmark idle 8000 calls do no physics work",stream.spill_flights.is_empty() and stream.spill_overlap_queries==0 and stream.spill_body_steps==0)
	stream.refresh_many([])
	var loaded := Save.restore(stream,fixture)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	stream.spill_step_budget = 48
	stream.spill_lod_enabled = false
	stream.reset_spill_metrics()
	var full: Array = []
	var terrain: Array = []
	var physics: Array = []
	var islands: Array = []
	var remainder: Array = []
	var exact := loaded
	for trial in range(8):
		_bench_rewind(stream,fixture)
		await physics_frame
		await physics_frame
		stream.reset_spill_profile()
		var prior := stream.spill_body_steps
		stream.spill_profile_enabled = true
		var start := Time.get_ticks_usec()
		for i in range(6):
			stream.step_spill_flights(1.0/60.0)
		var elapsed := Time.get_ticks_usec()-start
		stream.spill_profile_enabled = false
		exact = exact and stream.spill_body_steps-prior==48 and stream.spill_flights.size()==8 and stream.spill_flights.values().all(func(f):return is_equal_approx(float(f.elapsed),.1))
		if trial>0:
			full.append(elapsed)
			terrain.append(int(stream.spill_profile_usec.terrain))
			physics.append(int(stream.spill_profile_usec.physics))
			islands.append(int(stream.spill_profile_usec.islands))
			remainder.append(maxi(0,elapsed-int(stream.spill_profile_usec.terrain)-int(stream.spill_profile_usec.physics)-int(stream.spill_profile_usec.islands)))
	check("benchmark eight boxes repeat equal phase and workload",exact)
	check("benchmark profile records terrain physics and island calls",stream.spill_profile_calls.terrain==48 and stream.spill_profile_calls.physics==48 and stream.spill_profile_calls.islands==6)
	print("SPILL_BENCH ",JSON.stringify({"case":"idle_1000_calls","timing":_bench_stats(idle)}))
	print("SPILL_BENCH ",JSON.stringify({"case":"eight_boxes_6_ticks","timing":_bench_stats(full),"terrain":_bench_stats(terrain),"physics":_bench_stats(physics),"islands":_bench_stats(islands),"other":_bench_stats(remainder)}))
	var single := fixture.duplicate(true)
	single.cart.spilled_cargo.resize(1)
	var item: Dictionary = single.cart.spilled_cargo[0]
	var id := int(item.slot)
	single.cart.motion = {str(id):fixture.cart.motion[str(id)]}
	stream.refresh_many([])
	loaded = Save.restore(stream,single)==OK
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	var body: AnimatableBody3D = stream.spill_instances[id]
	var far := body.global_position+Vector3.RIGHT*40.0
	stream.refresh(far)
	await physics_frame
	await physics_frame
	var times := {"fine":[],"coarse":[]}
	var counts := {"fine":[],"coarse":[]}
	var phase_ok := loaded
	var end_poses := {}
	for trial in range(8):
		# Alternate order to reduce systematic warm-cache bias.
		var order := ["fine","coarse"] if trial%2==0 else ["coarse","fine"]
		for mode in order:
			_bench_rewind(stream,single)
			await physics_frame
			await physics_frame
			stream.spill_lod_enabled = mode=="coarse"
			var prior := stream.spill_overlap_queries
			var start := Time.get_ticks_usec()
			for i in range(6):
				stream.step_spill_flights(1.0/60.0)
			var elapsed := Time.get_ticks_usec()-start
			var queries := stream.spill_overlap_queries-prior
			phase_ok = phase_ok and is_equal_approx(float(stream.spill_flights[id].elapsed),.1)
			end_poses[mode] = body.global_transform
			if trial>0:
				times[mode].append(elapsed)
				counts[mode].append(queries)
		phase_ok = phase_ok and Transform3D(end_poses.fine).is_equal_approx(end_poses.coarse)
	check("benchmark fine and coarse paths end at identical phase and pose",phase_ok)
	check("benchmark coarse halves overlap checks for all seven trials",counts.fine.all(func(v):return v==6) and counts.coarse.all(func(v):return v==3))
	print("SPILL_BENCH ",JSON.stringify({"case":"isolated_6_ticks","fine":_bench_stats(times.fine),"coarse":_bench_stats(times.coarse),"fine_queries":counts.fine,"coarse_queries":counts.coarse}))
	# Calibrate from paired trials, not from one noisy frame.
	var fine_median := float(_bench_stats(times.fine).median_us)
	var coarse_median := float(_bench_stats(times.coarse).median_us)
	var calibrated := stream.calibrate_spill_lod_single(fine_median,coarse_median)
	var prefer_coarse := bool(stream.spill_lod_single_calibration.prefer_coarse)
	check("adaptive lod chooses measured benefit with ten percent guard",calibrated and prefer_coarse==(coarse_median<fine_median*.90))
	var calibration := stream.spill_lod_single_calibration.duplicate()
	check("adaptive lod rejects invalid calibration without changing policy",not stream.calibrate_spill_lod_single(0.0,NAN) and stream.spill_lod_single_calibration==calibration)
	var adaptive_times: Array = []
	var adaptive_ok := true
	for trial in range(8):
		_bench_rewind(stream,single)
		await physics_frame
		await physics_frame
		stream.spill_lod_enabled = true
		var prior := stream.spill_overlap_queries
		var start := Time.get_ticks_usec()
		for i in range(6):
			stream.step_spill_flights(1.0/60.0)
		var elapsed := Time.get_ticks_usec()-start
		adaptive_ok = adaptive_ok and stream.spill_overlap_queries-prior==(3 if prefer_coarse else 6) and body.global_transform.is_equal_approx(end_poses.fine)
		if trial>0:
			adaptive_times.append(elapsed)
	check("adaptive lod follows calibration and preserves pose",adaptive_ok)
	print("SPILL_ADAPTIVE ",JSON.stringify({"fine_us":fine_median,"coarse_us":coarse_median,"selected":"coarse" if prefer_coarse else "fine","adaptive":_bench_stats(adaptive_times)}))
	stream.calibrate_spill_lod_single(100.0,120.0)
	_bench_rewind(stream,single)
	await physics_frame
	await physics_frame
	var prior := stream.spill_overlap_queries
	stream.step_spill_flights(1.0/60.0)
	check("adaptive lod expensive coarse mode uses full precision",stream.spill_overlap_queries-prior==1 and stream.spill_lod_cost_fallbacks>0)
	stream.calibrate_spill_lod_single(100.0,50.0)
	stream.step_spill_flights(1.0/60.0)
	check("adaptive lod cheaper coarse mode defers bounded half step",is_equal_approx(stream.spill_time_debt,1.0/60.0))
	stream.calibrate_spill_lod_single(100.0,120.0)
	stream.step_spill_flights(1.0/60.0)
	check("adaptive lod transition consumes deferred time at full precision",is_zero_approx(stream.spill_time_debt) and is_equal_approx(float(stream.spill_flights[id].elapsed),.05))
	stream.spill_lod_single_calibration.clear()
	var loaded_match := true
	var rng := RandomNumberGenerator.new()
	rng.seed = 53001
	for i in range(100):
		var sample := body.global_transform
		sample.origin += Vector3(rng.randf_range(-300,300),0,rng.randf_range(-300,300))
		sample.basis = Basis.from_euler(Vector3(rng.randf_range(-1,1),rng.randf_range(-3,3),rng.randf_range(-1,1)))
		var expected := stream.chunks.has(stream.cart_chunk(sample.origin))
		for corner in Stream.SPILL_CORNERS:
			expected = expected and stream.chunks.has(stream.cart_chunk(sample*corner))
		loaded_match = loaded_match and expected==stream._spill_pose_loaded(sample)
	check("adaptive lod chunk envelope matches eight corner reference",loaded_match)
	var pose := body.global_transform
	var previous := pose
	previous.origin.x -= .005
	var rid := body.get_rid()
	var reference: Array = []
	var optimized: Array = []
	var valid := true
	for trial in range(8):
		for mode in (["reference","optimized"] if trial%2==0 else ["optimized","reference"]):
			var start := Time.get_ticks_usec()
			for i in range(30):
				var clear := _bench_reference_query(stream,pose,previous,rid) if mode=="reference" else stream._spill_flight_clear(pose,previous,rid)
				valid = valid and clear
			var elapsed := Time.get_ticks_usec()-start
			if trial>0:
				if mode=="reference":
					reference.append(elapsed)
				else:
					optimized.append(elapsed)
	check("benchmark reference and optimized live queries both clear",valid)
	check("benchmark seven samples per mode recorded",full.size()==7 and reference.size()==7 and optimized.size()==7 and times.fine.size()==7 and times.coarse.size()==7)
	print("SPILL_BENCH ",JSON.stringify({"case":"30_clear_sweeps","reference":_bench_stats(reference),"optimized":_bench_stats(optimized)}))
	stream.spill_lod_enabled = true
	stream.spill_profile_enabled = false
	stream.reset_spill_profile()
	stream._spill_flight_clear(pose,previous,rid)
	check("benchmark profiling disabled outside measurements",stream.spill_profile_calls.terrain==0 and stream.spill_profile_calls.physics==0)
	await _validate_online_spill(stream,single,actor,far)
	await _validate_spill_visuals(stream,single,actor,far)
	await _validate_visual_transitions(stream,single,actor,far)
	await _validate_spill_fx(stream,single,actor)
	await _validate_wet_slide_fx(stream,single,actor)
	await _validate_spill_marks(stream,single,actor)
	await _validate_ripple_banks(stream,single,actor)


func _validate_online_spill(stream: Stream,single: Dictionary,actor: Vector3,far: Vector3) -> void:
	stream.spill_step_budget = 24
	stream.reset_spill_auto()
	stream.spill_auto_enabled = true
	var target := stream.spill_auto_target_usec
	for i in range(2):
		stream.spill_auto_record_cost(target*2.0,8)
	check("online budget ignores isolated spikes",stream.spill_auto_budget==24)
	stream.spill_auto_record_cost(target*2.0,8)
	check("online budget reduces after three sustained expensive calls",stream.spill_auto_budget==16)
	for i in range(9):
		stream.spill_auto_record_cost(target*2.0,8)
	check("online budget retains minimum full eight body round",stream.spill_auto_budget==8)
	for i in range(11):
		stream.spill_auto_record_cost(target*.2,8)
	check("online budget recovery requires twelve cheap calls",stream.spill_auto_budget==8)
	stream.spill_auto_record_cost(target*.2,8)
	for i in range(24):
		stream.spill_auto_record_cost(target*.2,8)
	check("online budget recovers but never exceeds configured cap",stream.spill_auto_budget==24 and stream.spill_auto_adjustments==4)
	stream.reset_spill_auto()
	_bench_rewind(stream,single)
	stream.refresh(far)
	await physics_frame
	await physics_frame
	var id := int(single.cart.spilled_cargo[0].slot)
	for i in range(12):
		stream.step_spill_flights(1.0/60.0)
	check("online calibration learns from six real paired windows",stream.spill_auto_calibrations==1 and stream.spill_auto_probe_windows==24 and not stream.spill_lod_single_calibration.is_empty())
	check("online calibration preserves exact simulated time",is_equal_approx(float(stream.spill_flights[id].elapsed),.2) and is_zero_approx(stream.spill_time_debt))
	print("SPILL_ONLINE ",JSON.stringify({"calibrations":stream.spill_auto_calibrations,"policy":stream.spill_lod_single_calibration,"simulated_seconds":stream.spill_flights[id].elapsed,"budget":stream.spill_auto_budget}))
	var old_policy := stream.spill_lod_single_calibration.duplicate()
	stream.refresh(actor)
	for i in range(2):
		stream.step_spill_flights(1.0/60.0)
	check("online near actor invalidates sampling window",stream.spill_auto_window.is_empty() and stream.spill_auto_probe_windows==24 and stream.spill_lod_single_calibration==old_policy)
	stream.refresh(far)
	stream.spill_auto_probe_windows = 0
	stream.spill_auto_probe_coarse = true
	stream.step_spill_flights(1.0/60.0)
	stream.refresh_many([])
	stream.step_spill_flights(1.0/60.0)
	check("online unloaded chunk discards unfinished timing sample",stream.spill_auto_window.is_empty() and stream.spill_auto_samples.coarse.is_empty())
	stream.refresh(far)
	await physics_frame
	await physics_frame
	check("online calibration not stored in authoritative snapshot",Save.validate(stream,Save.snapshot(stream)) and not Save.snapshot(stream).cart.has("spill_auto_budget"))
	stream.spill_auto_enabled = false
	stream.reset_spill_auto()


func _validate_spill_visuals(stream: Stream,single: Dictionary,actor: Vector3,far: Vector3) -> void:
	stream.spill_visual_enabled = true
	stream.spill_lod_enabled = true
	stream.refresh(far)
	_bench_rewind(stream,single)
	await physics_frame
	await physics_frame
	var id := int(single.cart.spilled_cargo[0].slot)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var mesh := body.get_node("CargoVisual") as MeshInstance3D
	var before := body.global_transform
	stream.step_spill_flights(1.0/60.0)
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	var flight: Dictionary = stream.spill_flights[id]
	var physical := body.global_transform
	var snapshot := Save.snapshot(stream)
	check("visual coarse physics commits while mesh starts at previous pose",stream.spill_visual_segments.has(id) and Stream.spill_visual_pose_equal(mesh.global_transform,before) and not Stream.spill_visual_pose_equal(physical,before))
	var overlap := stream.spill_overlap_queries
	var sweep := stream.spill_sweep_queries
	var samples := []
	for i in range(3):
		stream.step_spill_visuals(1.0/120.0)
		samples.append(mesh.global_position)
	var expected := Stream.spill_flight_pose(flight,.025)
	check("visual 120 Hz samples follow exact approved trajectory",Stream.spill_visual_pose_equal(mesh.global_transform,expected) and samples[0].distance_to(before.origin)<samples[1].distance_to(before.origin) and samples[1].distance_to(before.origin)<samples[2].distance_to(before.origin))
	check("visual interpolation never changes collider or save state",Stream.spill_visual_pose_equal(body.global_transform,physical) and Save.snapshot(stream)==snapshot)
	check("visual interpolation performs no additional physics queries",overlap==stream.spill_overlap_queries and sweep==stream.spill_sweep_queries)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 2.0
		camera.global_position = physical.origin+Vector3(2,2,2)
		camera.look_at(physical.origin)
		await RenderingServer.frame_post_draw
		check("visual interpolated frame capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_interpolation_v55.png"))==OK)
	stream.step_spill_visuals(1.0/120.0)
	check("visual interpolation converges to exact collider pose",mesh.transform==Transform3D.IDENTITY and stream.spill_visual_segments.is_empty())
	stream.refresh(actor)
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	check("visual near fine step uses one sixtieth interval",stream.spill_visual_segments.has(id) and is_equal_approx(float(stream.spill_visual_segments[id].duration),1.0/60.0))
	stream.spill_visual_enabled = false
	stream.step_spill_visuals(.005)
	check("visual disable snaps mesh and suspends frame work",mesh.transform==Transform3D.IDENTITY and stream.spill_visual_segments.is_empty() and not stream.is_processing())
	stream.spill_visual_enabled = true
	var landing := stream.spill_position(stream._spill_item(id))
	var arc := Stream.spill_flight(landing+Vector3(.05,.30,0),landing,float(stream._spill_item(id).yaw),.3)
	var preflight := stream._flight_path_clear(arc,body.get_rid())
	stream.spill_flights[id] = arc
	body.global_transform = Stream.spill_flight_pose(arc,0.0)
	await physics_frame
	await physics_frame
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	stream.step_spill_visuals(1.0/120.0)
	check("visual airborne path interpolates rotation and height",preflight and stream.spill_visual_segments.has(id) and Stream.spill_visual_pose_equal(mesh.global_transform,Stream.spill_flight_pose(arc,1.0/120.0)))
	var saved := Save.snapshot(stream)
	stream.refresh_many([])
	check("visual unload discards transient segment",stream.spill_visual_segments.is_empty())
	var restored := Save.restore(stream,saved)==OK
	stream.refresh(actor)
	body = stream.spill_instances[id]
	mesh = body.get_node("CargoVisual") as MeshInstance3D
	check("visual restore starts at authoritative physical pose",restored and mesh.transform==Transform3D.IDENTITY and Stream.spill_visual_pose_equal(body.global_transform,Stream.spill_flight_pose(stream.spill_flights[id],float(stream.spill_flights[id].elapsed))))
	print("SPILL_VISUAL physics_queries_unchanged=true render_samples=3 interval_hz=120 updates=",stream.spill_visual_updates)
	stream.spill_visual_enabled = false
	stream.clear_spill_visuals()


func _validate_visual_transitions(stream: Stream,single: Dictionary,actor: Vector3,far: Vector3) -> void:
	stream.spill_visual_enabled = true
	stream.spill_lod_enabled = true
	stream.refresh(far)
	_bench_rewind(stream,single)
	await physics_frame
	await physics_frame
	var id := int(single.cart.spilled_cargo[0].slot)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var mesh := body.get_node("CargoVisual") as MeshInstance3D
	var flight: Dictionary = stream.spill_flights[id]
	stream.step_spill_flights(1.0/60.0)
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	stream.step_spill_visuals(.025)
	var shown := mesh.global_transform
	var old_carries := stream.spill_visual_carries
	stream.refresh(actor)
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	check("visual transition 30 to 60 preserves current displayed pose",Stream.spill_visual_pose_equal(mesh.global_transform,shown) and stream.spill_visual_carries==old_carries+1 and is_equal_approx(float(stream.spill_visual_segments[id].from),.025))
	check("visual transition carries only confirmed history",is_equal_approx(float(stream.spill_visual_segments[id].to),.05) and is_equal_approx(float(stream.spill_visual_segments[id].duration),.025))
	var snapshot := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	stream.step_spill_visuals(.010)
	check("visual transition advances along trajectory without new queries",Stream.spill_visual_pose_equal(mesh.global_transform,Stream.spill_flight_pose(flight,.035)) and stream.spill_overlap_queries==queries and Save.snapshot(stream)==snapshot)
	stream.step_spill_visuals(.015)
	stream.refresh(far)
	stream.step_spill_flights(1.0/60.0)
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	check("visual transition 60 to 30 starts from previous confirmed endpoint",Stream.spill_visual_pose_equal(mesh.global_transform,Stream.spill_flight_pose(flight,.05)) and is_equal_approx(float(stream.spill_visual_segments[id].duration),1.0/30.0))
	stream.refresh(actor)
	var trims := stream.spill_visual_trims
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	var segment: Dictionary = stream.spill_visual_segments[id]
	check("visual transition catchup trims excessive history only",stream.spill_visual_trims==trims+1 and is_equal_approx(float(segment.to)-float(segment.from),1.0/30.0) and Stream.spill_visual_pose_equal(mesh.global_transform,Stream.spill_flight_pose(flight,float(segment.from))))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 2.0
		camera.global_position = body.global_position+Vector3(2,2,2)
		camera.look_at(body.global_position)
		await RenderingServer.frame_post_draw
		check("visual transition frame capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_transition_v56.png"))==OK)
	var replacement := flight.duplicate(true)
	stream.spill_flights[id] = replacement
	stream.step_spill_visuals(.001)
	check("visual transition replaced trajectory snaps immediately",mesh.transform==Transform3D.IDENTITY and stream.spill_visual_segments.is_empty())
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	var authoritative := body.global_transform
	body.global_position += Vector3.RIGHT*.03
	stream.step_spill_visuals(.001)
	check("visual transition external correction drops stale history",mesh.transform==Transform3D.IDENTITY and stream.spill_visual_segments.is_empty())
	body.global_transform = authoritative
	stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	stream.step_spill_visuals(.1)
	check("visual transition slow frame converges without extrapolation",mesh.transform==Transform3D.IDENTITY and stream.spill_visual_segments.is_empty() and not stream.is_processing())
	print("SPILL_VISUAL_TRANSITIONS carries=",stream.spill_visual_carries," trims=",stream.spill_visual_trims," max_delay_seconds=",Stream.SPILL_VISUAL_MAX_INTERVAL)
	stream.spill_visual_enabled = false
	stream.clear_spill_visuals()


func _validate_spill_fx(stream: Stream,single: Dictionary,actor: Vector3) -> void:
	var weak := Stream.spill_fx_profile(2.0,Stream.SURFACES.forest,0.0)
	var strong := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,0.0)
	var hard := Stream.spill_fx_profile(20.0,Stream.SURFACES.asphalt,0.0)
	var wet := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,1.0)
	var elevated := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,0.0,false)
	check("impact fx stronger energy creates more particles",strong.dust>weak.dust and strong.chips>weak.chips)
	check("impact fx asphalt has less dust than forest",hard.dust<strong.dust and hard.color!=strong.color)
	check("impact fx wet and elevated contacts suppress dry dust",wet.dust==0 and elevated.dust==0 and elevated.chips>0)
	stream.spill_fx_enabled = true
	stream.spill_visual_enabled = false
	stream.refresh(actor)
	_bench_rewind(stream,single)
	await physics_frame
	await physics_frame
	var id := int(single.cart.spilled_cargo[0].slot)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var landing := stream.spill_position(stream._spill_item(id))
	var arc := Stream.spill_flight(landing+Vector3(.05,.30,0),landing,float(stream._spill_item(id).yaw),.3)
	var preflight := stream._flight_path_clear(arc,body.get_rid())
	stream.spill_flights[id] = arc
	body.global_transform = Stream.spill_flight_pose(arc,0.0)
	await physics_frame
	await physics_frame
	var old_wetness := stream.preview_wetness
	stream.set_preview_wetness(0.0)
	var before_events := stream.spill_fx_events
	var air: float = arc.air
	for i in range(ceili(air*60.0)):
		stream.step_spill_flights(1.0/60.0)
	stream.set_process(false)
	check("impact fx fires once at first accepted ground contact",preflight and stream.spill_fx_events==before_events+1 and stream.spill_fx_bursts.size()==1 and float(arc.elapsed)>=air)
	var snapshot := Save.snapshot(stream)
	var physical := body.global_transform
	var overlap := stream.spill_overlap_queries
	var sweep := stream.spill_sweep_queries
	stream.step_spill_fx(.05)
	check("impact fx cannot alter body save state or queries",snapshot==Save.snapshot(stream) and physical==body.global_transform and overlap==stream.spill_overlap_queries and sweep==stream.spill_sweep_queries)
	var burst: Node3D = stream.spill_fx_bursts[0].node
	check("impact fx uses particle emitters without physical bodies",burst.get_child_count()>0 and burst.get_children().all(func(n):return n is CPUParticles3D and n.one_shot) and burst.find_children("*","CollisionObject3D",true,false).is_empty())
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.4
		camera.global_position = landing+Vector3(1.8,1.5,1.8)
		camera.look_at(landing+Vector3.UP*.08)
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		check("impact fx actual rendered capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_impact_v57.png"))==OK)
	var dropped := stream.spill_fx_dropped
	for i in range(Stream.SPILL_FX_MAX_BURSTS+2):
		stream._emit_spill_fx(landing,Vector3.UP,20.0)
	stream.set_process(false)
	check("impact fx burst budget bounds peak particles",stream.spill_fx_bursts.size()==Stream.SPILL_FX_MAX_BURSTS and stream.spill_fx_dropped==dropped+3)
	stream.step_spill_fx(1.0)
	check("impact fx expired bursts free resources and suspend frame work",stream.spill_fx_bursts.is_empty() and not stream.is_processing() and not is_instance_valid(burst))
	stream._emit_spill_fx(landing,Vector3.UP,20.0)
	stream.refresh_many([])
	check("impact fx unload removes transient emitters",stream.spill_fx_bursts.is_empty())
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	stream._emit_spill_fx(landing,Vector3.UP,20.0)
	var saved := Save.snapshot(stream)
	stream.refresh_many([])
	var restored := Save.restore(stream,saved)==OK
	stream.refresh(actor)
	check("impact fx save restore never replays old bursts",restored and stream.spill_fx_bursts.is_empty() and Save.snapshot(stream)==saved)
	print("SPILL_FX dry_forest=",strong," dry_asphalt=",hard," wet=",wet," events=",stream.spill_fx_events," dropped=",stream.spill_fx_dropped)
	stream.set_preview_wetness(old_wetness)
	stream.spill_fx_enabled = false
	stream.clear_spill_fx()


func _validate_wet_slide_fx(stream: Stream,single: Dictionary,actor: Vector3) -> void:
	var dry := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,0.0)
	var damp := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,.5)
	var wet := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,1.0)
	check("wet fx transitions from dust to spray continuously",dry.splash==0 and damp.splash>0 and damp.splash<wet.splash and wet.splash==14 and damp.dust>0 and wet.dust==0)
	var bounded := true
	for moisture in range(101):
		var profile := Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,float(moisture)/100.0)
		bounded = bounded and int(profile.dust)+int(profile.chips)+int(profile.splash)<=Stream.SPILL_FX_MAX_PARTICLES
	check("wet fx all moisture levels respect particle budget",bounded)
	check("wet fx elevated contacts never create spray",Stream.spill_fx_profile(20.0,Stream.SURFACES.forest,1.0,false).splash==0)
	stream.spill_fx_enabled = true
	stream.refresh(actor)
	var old_wetness := stream.preview_wetness
	var id := int(single.cart.spilled_cargo[0].slot)
	var dry_state := {}
	var trail_counts := {}
	var positions := {}
	var total_queries := {}
	for mode in ["dry","wet"]:
		stream.clear_spill_fx()
		stream.set_preview_wetness(0.0 if mode=="dry" else 1.0)
		_bench_rewind(stream,single)
		await physics_frame
		await physics_frame
		var start_trails := stream.spill_fx_trails
		var start_queries := stream.spill_overlap_queries
		for i in range(36):
			stream.step_spill_flights(1.0/60.0)
		stream.set_process(false)
		trail_counts[mode] = stream.spill_fx_trails-start_trails
		total_queries[mode] = stream.spill_overlap_queries-start_queries
		var current := []
		var only_expected := true
		for burst in stream.spill_fx_bursts:
			current.append(burst.node.global_position)
			only_expected = only_expected and burst.trail and burst.profile.chips==0 and (burst.profile.dust>0 and burst.profile.splash==0 if mode=="dry" else burst.profile.dust==0 and burst.profile.splash>0)
		positions[mode] = current
		check("slide fx "+mode+" emits bounded material-specific trails",only_expected and trail_counts[mode]>=3 and trail_counts[mode]<=4)
		if mode=="dry":
			dry_state = Save.snapshot(stream)
			var args := OS.get_cmdline_user_args()
			if args.size()==1:
				var camera := root.get_camera_3d()
				var body: AnimatableBody3D = stream.spill_instances[id]
				camera.size = 1.2
				camera.global_position = body.global_position+Vector3(1.4,1.5,1.5)
				camera.look_at(body.global_position)
				await create_timer(.12).timeout
				await RenderingServer.frame_post_draw
				check("slide fx dry rendered capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_dust_trail_v58.png"))==OK)
	check("slide fx distance markers identical dry and wet",positions.dry==positions.wet and trail_counts.dry==trail_counts.wet)
	check("slide fx wet and dry preserve identical physics",Save.snapshot(stream)==dry_state and total_queries.dry==total_queries.wet)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var point := body.global_position
	point.y = stream.layout.height_at(Vector2(point.x,point.z))+.035
	stream.clear_spill_fx()
	var emitted := stream._emit_spill_fx(point,Vector3.UP,20.0)
	stream.set_process(false)
	var node: Node3D = stream.spill_fx_bursts[0].node
	var splash := node.get_node_or_null("Splash") as CPUParticles3D
	check("wet fx real spray emitter uses gravity and short lifetime",emitted and splash!=null and splash.amount==14 and splash.gravity.y<0.0 and splash.lifetime<.3 and node.get_node_or_null("Dust")==null)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var camera := root.get_camera_3d()
		camera.size = 1.1
		camera.global_position = point+Vector3(1.3,1.3,1.4)
		camera.look_at(point+Vector3.UP*.08)
		# Slow only the diagnostic emitter; the live effect keeps real time.
		splash.speed_scale = .2
		splash.restart()
		splash.emitting = true
		await create_timer(.22).timeout
		await RenderingServer.frame_post_draw
		check("wet fx rendered spray capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_wet_splash_v58.png"))==OK)
		splash.speed_scale = 1.0
	var dust_mesh := stream._spill_fx_mesh("dust") as QuadMesh
	var material := dust_mesh.material as StandardMaterial3D
	check("dust fx uses transparent radial billboard texture",material.albedo_texture is GradientTexture2D and material.albedo_texture.fill==GradientTexture2D.FILL_RADIAL and material.billboard_mode==BaseMaterial3D.BILLBOARD_ENABLED)
	stream.step_spill_fx(1.0)
	check("wet fx cleanup removes all short-lived effects",stream.spill_fx_bursts.is_empty() and not stream.is_processing())
	print("SPILL_FX_V58 dry_trails=",trail_counts.dry," wet_trails=",trail_counts.wet," spray=",wet.splash," total_particles_cap=",Stream.SPILL_FX_MAX_BURSTS*Stream.SPILL_FX_MAX_PARTICLES)
	stream.set_preview_wetness(old_wetness)
	stream.spill_fx_enabled = false
	stream.clear_spill_fx()


func _validate_spill_marks(stream: Stream,single: Dictionary,actor: Vector3) -> void:
	stream.spill_fx_enabled = true
	stream.refresh(actor)
	var old_wetness := stream.preview_wetness
	stream.set_preview_wetness(1.0)
	stream.clear_spill_fx()
	var id := int(single.cart.spilled_cargo[0].slot)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var point := body.global_position
	var floor_y: float = stream.layout.height_at(Vector2(point.x,point.z))
	point.y = floor_y+.035
	stream.spill_water_depth_source = Callable()
	var emitted := stream._emit_spill_fx(point,Vector3.RIGHT,20.0)
	stream.set_process(false)
	check("marks saturated ground without standing water has no ripple",emitted and stream.spill_fx_marks.size()==1 and not stream.spill_fx_marks[0].ring)
	var mark: MeshInstance3D = stream.spill_fx_marks[0].node
	var alpha: float = mark.material_override.albedo_color.a
	stream.step_spill_fx(.2)
	check("marks dry contact fades and remains near terrain",mark.material_override.albedo_color.a<alpha and absf(mark.global_position.y-floor_y)<.008)
	stream.clear_spill_fx()
	stream.spill_water_depth_source = func(_p: Vector3):return NAN
	check("marks invalid depth adapter falls back to zero",stream.spill_water_depth(point)==0.0)
	stream.spill_water_depth_source = func(_p: Vector3):return .035
	var before := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	var old_ripples := stream.spill_fx_ripples
	emitted = stream._emit_spill_fx(point,Vector3.UP,20.0)
	stream.set_process(false)
	check("marks depth adapter creates ripple at supplied water elevation",emitted and stream.spill_fx_ripples==old_ripples+1 and stream.spill_fx_marks.size()==1 and stream.spill_fx_marks[0].ring and absf(float(stream.spill_fx_marks[0].node.global_position.y)-floor_y-.039)<.001)
	var ring: MeshInstance3D = stream.spill_fx_marks[0].node
	var initial_size: float = ring.material_override.get_shader_parameter("wave_radius")
	var initial_alpha: float = ring.material_override.get_shader_parameter("tint").a
	stream.step_spill_fx(.18)
	check("marks ripple expands and fades over time",float(ring.material_override.get_shader_parameter("wave_radius"))>initial_size and ring.material_override.get_shader_parameter("tint").a<initial_alpha)
	check("marks cosmetic geometry changes neither save nor physics queries",Save.snapshot(stream)==before and stream.spill_overlap_queries==queries and ring.find_children("*","CollisionObject3D",true,false).is_empty())
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		# Diagnostic water plane only: the adapter is not the campaign water system.
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(1,1)
		water.mesh = plane
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(.23,.34,.36,.65)
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.roughness = .12
		water.material_override = material
		stream.add_child(water)
		water.global_position = Vector3(point.x,floor_y+.035,point.z)
		var camera := root.get_camera_3d()
		camera.size = 1.2
		camera.global_position = point+Vector3(1.4,1.5,1.4)
		camera.look_at(point)
		stream.step_spill_fx(.16)
		await RenderingServer.frame_post_draw
		check("marks rendered ripple on diagnostic water plane",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_ripple_v59.png"))==OK)
		water.free()
	stream.step_spill_fx(1.0)
	check("marks expire without leaving processing active",stream.spill_fx_marks.is_empty() and not is_instance_valid(ring) and not stream.is_processing())
	for i in range(Stream.SPILL_FX_MAX_MARKS+3):
		stream._emit_spill_mark(point,Vector3.RIGHT,20.0,false)
	check("marks cap bounds simultaneous overlays",stream.spill_fx_marks.size()==Stream.SPILL_FX_MAX_MARKS)
	stream.refresh_many([])
	check("marks streaming unload discards all overlays",stream.spill_fx_marks.is_empty())
	stream.refresh(actor)
	await physics_frame
	await physics_frame
	var water_mesh := stream._spill_fx_mesh("splash") as SphereMesh
	var material := water_mesh.material as StandardMaterial3D
	check("marks droplets use nonmetallic translucent dielectric approximation",material.metallic==0.0 and material.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA and material.clearcoat_enabled)
	print("SPILL_MARKS_V59 ripples=",stream.spill_fx_ripples," mark_cap=",Stream.SPILL_FX_MAX_MARKS," ripple_lifetime_variable depth_threshold=.005")
	stream.spill_water_depth_source = Callable()
	stream.set_preview_wetness(old_wetness)
	stream.spill_fx_enabled = false
	stream.clear_spill_fx()


func _validate_ripple_banks(stream: Stream,single: Dictionary,actor: Vector3) -> void:
	var shallow := Stream.spill_ripple_profile(.01,1.0)
	var deep := Stream.spill_ripple_profile(.08,1.0)
	check("ripple deeper water travels faster and lasts longer",deep.speed>shallow.speed and deep.lifetime>shallow.lifetime and absf(float(shallow.speed)-sqrt(9.81*.01))<.00001)
	check("ripple profile caps speed and lifetime",Stream.spill_ripple_profile(2.0,1.0).speed<=.9 and Stream.spill_ripple_profile(2.0,1.0).lifetime<=.82)
	stream.spill_fx_enabled = true
	stream.refresh(actor)
	stream.clear_spill_fx()
	var id := int(single.cart.spilled_cargo[0].slot)
	var body: AnimatableBody3D = stream.spill_instances[id]
	var point := body.global_position
	point.y = stream.layout.height_at(Vector2(point.x,point.z))
	var surface := point.y+.08
	var center := Vector2(point.x,point.z)
	var bank_x := point.x+.16
	stream.spill_water_depth_source = func(p: Vector3):return maxf(0.0,surface-p.y) if p.x<=bank_x else 0.0
	var sample_before := stream.spill_ripple_bank_samples
	var cap := stream.spill_ripple_limit(point,surface,.45)
	check("ripple bank stops circle before sampled dry shore",cap>=.125 and cap<=.16 and stream.spill_ripple_bank_samples-sample_before<=288)
	var snapshot := Save.snapshot(stream)
	var queries := stream.spill_overlap_queries
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	check("ripple bank limits stored per sector",stream.spill_fx_marks.size()==1 and stream.spill_fx_marks[0].sectors.size()==Stream.SPILL_RIPPLE_SECTORS)
	var mark: MeshInstance3D = stream.spill_fx_marks[0].node
	var sectors: PackedFloat32Array = stream.spill_fx_marks[0].sectors
	var fixed_mesh := mark.mesh
	stream.step_spill_fx(.30)
	check("ripple expanding sectors stay inside sampled bank",mark.global_position.x+mark.mesh.get_aabb().end.x<=bank_x+.00001 and mark.mesh.get_aabb().position.x<-.35)
	check("ripple wet side travels farther than blocked side",sectors[0]<=cap+.00001 and sectors[8]>.35)
	check("ripple shader advances through fixed geometry without rebuilding",mark.mesh==fixed_mesh and float(mark.material_override.get_shader_parameter("wave_radius"))>cap)
	var arrays := mark.mesh.surface_get_arrays(0)
	check("ripple mesh bounded to sixteen triangles",arrays[Mesh.ARRAY_VERTEX].size()<=Stream.SPILL_RIPPLE_SECTORS*3 and arrays[Mesh.ARRAY_TEX_UV2].size()==arrays[Mesh.ARRAY_VERTEX].size())
	check("ripple sampled sectors honor maximum radius",float(Array(sectors).max())<=Stream.SPILL_RIPPLE_MAX_RADIUS+.00001)
	var neighbor_caps := true
	for index in range(0,arrays[Mesh.ARRAY_VERTEX].size(),3):
		var data: Vector2 = arrays[Mesh.ARRAY_TEX_UV][index]
		var bank: Vector2 = arrays[Mesh.ARRAY_TEX_UV2][index]
		var sector := roundi(data.y)
		neighbor_caps = neighbor_caps and is_equal_approx(bank.x,sectors[sector]) and is_equal_approx(bank.y,minf(sectors[sector],sectors[posmod(sector-1,sectors.size())])) and is_equal_approx(data.x,minf(sectors[sector],sectors[(sector+1)%sectors.size()]))
	check("ripple adjacent bank caps are exact and conservative",neighbor_caps)
	check("ripple normals are supplied for every triangle vertex",arrays[Mesh.ARRAY_NORMAL].size()==arrays[Mesh.ARRAY_VERTEX].size() and Array(arrays[Mesh.ARRAY_NORMAL]).all(func(n):return n.dot(Vector3.UP)>.999))
	var seam := PackedFloat32Array()
	seam.resize(16)
	seam.fill(.45)
	seam[0] = .10
	var seam_arrays := Stream.spill_ripple_sector_mesh(seam).surface_get_arrays(0)
	check("ripple wraparound sector shares the shorter bank limit",is_equal_approx(float(seam_arrays[Mesh.ARRAY_TEX_UV][45].x),.10) and is_equal_approx(float(seam_arrays[Mesh.ARRAY_TEX_UV2][0].y),.10))
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(.76,1.2)
		water.mesh = plane
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(.23,.34,.36,.65)
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		water.material_override = mat
		stream.add_child(water)
		water.global_position = Vector3(bank_x-.38,surface,point.z)
		var camera := root.get_camera_3d()
		camera.size = 1.3
		camera.global_position = point+Vector3(1.4,1.6,1.4)
		camera.look_at(point)
		await RenderingServer.frame_post_draw
		check("ripple asymmetric bank rendered capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_ripple_bank_v62.png"))==OK)
		water.free()
	stream.spill_water_depth_source = func(_p: Vector3):return 0.0
	stream.step_spill_fx(.01)
	check("ripple disappears when water drains at source",stream.spill_fx_marks.is_empty() and not is_instance_valid(mark))
	stream.spill_water_depth_source = func(p: Vector3):return maxf(0.0,surface-p.y) if Vector2(p.x,p.z).distance_to(center)<.012 else 0.0
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	check("ripple isolated wet speck cannot support a visible wave",stream.spill_fx_marks.is_empty())
	stream.spill_water_depth_source = func(p: Vector3):return maxf(0.0,surface-p.y)
	stream._emit_spill_mark(point,Vector3.UP,20.0,false)
	var shader := stream.spill_ripple_shader
	check("ripple shader has two separate moving crests",shader!=null and shader.code.contains("float leading") and shader.code.contains("float trailing"))
	check("ripple depth and bank queries leave physics and save unchanged",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	var open_sectors: PackedFloat32Array = stream.spill_fx_marks[0].sectors
	check("ripple open water reaches all sectors equally",float(Array(open_sectors).min())>.35 and is_equal_approx(float(Array(open_sectors).min()),float(Array(open_sectors).max())))
	stream.spill_water_depth_source = func(p: Vector3):return 0.0 if p.x>center.x+.075 and p.x<center.x+.15 else maxf(0.0,surface-p.y)
	var gap := stream.spill_ripple_sectors(point,surface,.45)
	check("ripple ray stops at first dry gap despite water behind",gap[0]<=.075+.00001 and gap[8]>.35)
	stream.spill_water_depth_source = func(p: Vector3):return maxf(0.0,surface-p.y)
	check("ripple sector geometry does not require additional physics calls",stream.spill_overlap_queries==queries)
	check("ripple shader instance reused across marks",stream.spill_fx_marks[0].node.material_override.shader==shader)
	check("ripple shader blends adjacent bank limits and respects triangle chords",shader.code.contains("smoothstep(0.0,0.32,fraction)") and shader.code.contains("smoothstep(0.68,1.0,fraction)") and shader.code.contains("min(shore,chord)"))
	check("ripple shader uses lit dielectric normals without emissive white",shader.code.contains("NORMAL = normalize") and shader.code.contains("specular_schlick_ggx") and shader.code.contains("METALLIC = 0.0") and not shader.code.contains("unshaded") and not shader.code.contains("EMISSION"))
	if args.size()==1:
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(1.2,1.2)
		water.mesh = plane
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(.23,.34,.36,.65)
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.roughness = .12
		water.material_override = material
		stream.add_child(water)
		water.global_position = Vector3(point.x,surface,point.z)
		var camera := root.get_camera_3d()
		camera.size = 1.3
		camera.global_position = point+Vector3(1.4,1.6,1.4)
		camera.look_at(point)
		stream.step_spill_fx(.30)
		await RenderingServer.frame_post_draw
		check("ripple concentric rendered diagnostic capture",root.get_texture().get_image().save_png(args[0].path_join("cart_spill_ripple_v62.png"))==OK)
		water.free()
	# Change the water footprint after the ripple was emitted.
	var dynamic_mark: MeshInstance3D = stream.spill_fx_marks[0].node
	var original_mesh := dynamic_mark.mesh
	var prior_rebuilds := stream.spill_ripple_recheck_rebuilds
	for tick in range(12):
		stream._step_spill_ripple_banks()
	check("ripple stable water never rebuilds footprint",dynamic_mark.mesh==original_mesh and stream.spill_ripple_recheck_rebuilds==prior_rebuilds)
	stream.spill_water_depth_source = func(p: Vector3):return maxf(0.0,surface-p.y) if p.x<=bank_x else 0.0
	var budget_ok := true
	for tick in range(24):
		var before_samples := stream.spill_ripple_recheck_samples
		stream._step_spill_ripple_banks()
		budget_ok = budget_ok and stream.spill_ripple_recheck_samples-before_samples<=Stream.SPILL_RIPPLE_RECHECK_BUDGET
	var contracted: PackedFloat32Array = stream.spill_fx_marks[0].sectors
	check("ripple dynamic shore contracts existing mesh",dynamic_mark.mesh!=original_mesh and dynamic_mark.global_position.x+dynamic_mark.mesh.get_aabb().end.x<=bank_x+.00001)
	check("ripple dynamic shore leaves wet side unchanged",contracted[0]<=cap+.00001 and contracted[8]>.35)
	check("ripple dynamic recheck observes global budget",budget_ok)
	stream.spill_water_depth_source = func(p: Vector3):return maxf(0.0,surface-p.y)
	for tick in range(12):
		stream._step_spill_ripple_banks()
	check("ripple returning water does not expand old footprint",stream.spill_fx_marks[0].sectors==contracted)
	check("ripple rechecks preserve physics and save",Save.snapshot(stream)==snapshot and stream.spill_overlap_queries==queries)
	stream.clear_spill_fx()
	check("ripple cleanup clears depth dependent marks",stream.spill_fx_marks.is_empty())
	print("SPILL_RIPPLE_V60 shallow_speed=",shallow.speed," deep_speed=",deep.speed," bank_radius=",cap," sample_spacing=",Stream.SPILL_RIPPLE_BANK_STEP)
	stream.spill_water_depth_source = Callable()
	stream.spill_fx_enabled = false
