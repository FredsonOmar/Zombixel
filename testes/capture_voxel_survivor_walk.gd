extends "res://testes/campaign_playable_combat_checks.gd"
## Directional walk in the real 3D campaign; deliberate aim aligned with input.
var close_view: SubViewport
var close_camera: Camera3D
var records: Array[Dictionary] = []
var captures: Array[Dictionary] = []
var capture_enabled := false

func sample(direction: String,tick: int,stage: String) -> void:
	var a: CharacterBody3D = game.player
	var rig = a.voxel_visual
	var clip := str(a.sprite.animation)
	records.append({"direction":direction,"tick":tick,"stage":stage,"clip":clip,"frame":a.sprite.frame,"progress":a.sprite.frame_progress,"position":[a.position.x,a.position.y,a.position.z],"yaw":rig.body.rotation.y,"hips":rig.gait_hips.duplicate(),"weight":rig.locomotion_weight,"floor":a.is_on_floor(),"contacts":rig.contact_valid.duplicate()})
	if not capture_enabled:
		return
	# Close camera follows only for inspection; the real game camera is untouched.
	var target: Vector3 = a.global_position+Vector3.UP*0.55
	close_camera.global_position = target+game.camera.global_basis.z*5.0
	close_camera.look_at(target)
	close_camera.force_update_transform()
	close_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.force_draw()
	# Prime the viewport after its first activation or camera transform change.
	close_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.force_draw()
	var stem := "survivor-walk-%s-%03d" % [direction,tick]
	var a_path := stem+"-close.png"
	var b_path := stem+"-game.png"
	var ok := close_view.get_texture().get_image().save_png("res://output/validation/"+a_path)==OK
	ok = root.get_texture().get_image().save_png("res://output/validation/"+b_path)==OK and ok
	check(ok,"capture "+direction+" "+str(tick))
	captures.append({"direction":direction,"tick":tick,"stage":stage,"close":a_path,"game":b_path})

func _run() -> void:
	capture_enabled = OS.get_cmdline_user_args().has("--capture")
	node_added.connect(isolate_scene)
	create_timer(110).timeout.connect(func(): push_error("SURVIVOR WALK TIMEOUT"); quit(1))
	root.content_scale_size = Vector2i(640,360)
	root.size = Vector2i(1280,720)
	if capture_enabled:
		if DisplayServer.get_name()=="headless":
			quit(1)
			return
		root.set_flag(Window.FLAG_NO_FOCUS,true)
		root.mouse_passthrough = true
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 812
	root.add_child(game)
	current_scene = game
	clear_enemies()
	await frames(8)
	origin = game.player.position
	reset_combat()
	if capture_enabled:
		close_view = SubViewport.new()
		close_view.size = Vector2i(960,540)
		close_view.world_3d = game.get_world_3d()
		close_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(close_view)
		close_camera = Camera3D.new()
		close_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		close_camera.size = 2.2
		close_view.add_child(close_camera)
		var initial_target := origin+Vector3.UP*0.55
		close_camera.global_position = initial_target+game.camera.global_basis.z*5.0
		close_camera.look_at(initial_target)
		close_camera.make_current()
	var names := ["east","west","north","south"]
	var actions := ["move_right","move_left","move_up","move_down"]
	var directions := [Vector2.RIGHT,Vector2.LEFT,Vector2.UP,Vector2.DOWN]
	var player: CharacterBody3D = game.player
	var rig = player.voxel_visual
	for i in range(4):
		var name: String = names[i]
		var action: String = actions[i]
		var world: Vector3 = player.world_to_walk(directions[i])
		reset_combat()
		rig.reset_secondary_motion()
		rig.reset_terrain_contact()
		player.aim_at(origin+world*5.0)
		await frames(30)
		var start: Vector3 = player.position
		check(str(player.sprite.animation)=="idle_"+name,name+" directional idle before start")
		sample(name,0,"idle")
		Input.action_press(action)
		var phases: Array[int] = []
		var max_hip := 0.0
		var min_hip := 0.0
		var grounded := true
		var heading_ok := true
		var moving_ok := true
		for tick in range(1,49):
			await frames(1)
			moving_ok = moving_ok and str(player.sprite.animation)=="walk_"+name
			grounded = grounded and player.is_on_floor() and rig.contact_valid.has(true)
			heading_ok = heading_ok and rig.body.global_basis.z.normalized().dot(world)>0.98
			if not phases.has(player.sprite.frame):
				phases.append(player.sprite.frame)
			max_hip = maxf(max_hip,rig.gait_hips[0])
			min_hip = minf(min_hip,rig.gait_hips[0])
			if tick in [1,8,16,24,32,40,48]:
				sample(name,tick,"walk")
		Input.action_release(action)
		var stop: Vector3 = player.position
		check(moving_ok and phases.size()>=6,name+" walk starts and advances distinct animation frames")
		var move := stop-start
		move.y = 0.0
		check(move.dot(world)>0.8 and (move-world*move.dot(world)).length()<0.10,name+" real displacement follows requested direction")
		check(heading_ok and grounded,name+" rig heading and physical ground contacts")
		check(max_hip>0.15 and min_hip<-0.15,name+" alternating leg swing")
		await frames(1)
		check(str(player.sprite.animation)=="idle_"+name,name+" input release returns to directional idle")
		sample(name,49,"stop")
		await frames(23)
		check(Vector2(player.position.x-stop.x,player.position.z-stop.z).length()<0.015 and rig.locomotion_weight<0.08 and absf(rig.gait_hips[0])<0.03,name+" rest settles without horizontal drift")
		sample(name,72,"settled")
		print("WALK ",JSON.stringify({"direction":name,"distance":move.length(),"frames":phases.size(),"hip_min":min_hip,"hip_max":max_hip,"weight":rig.locomotion_weight}))
	check(rig.visible and not player.sprite.visible,"native articulated model is active, not legacy billboard")
	var file := FileAccess.open("res://output/validation/survivor-walk.json",FileAccess.WRITE)
	check(file!=null,"directional motion manifest written")
	if file!=null:
		file.store_string(JSON.stringify({"seed":812,"records":records,"captures":captures},"",true,true))
		file.close()
	if is_instance_valid(close_view):
		close_view.free()
	game.free()
	await process_frame
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
