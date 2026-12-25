extends "res://testes/campaign_playable_combat_checks.gd"
## Controlled encounters in the production campaign, not a horde benchmark.
## Run in an imported isolated copy with a distinct user:// directory.
var encounter_samples: Array[Dictionary] = []
var close_view: SubViewport
var close_camera: Camera3D
var attack_sequences: Array[Dictionary] = []
var sequence_enabled := false
var sequence_frames: Array[Dictionary] = []
var sequence_capture_ok := true

func sequence_capture(kind: String,stage: String) -> void:
	var tick := Engine.get_physics_frames()
	var stem := "voxel-sequence-%s-%06d" % [kind,tick]
	close_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.force_draw()
	var close_path := "res://output/validation/"+stem+"-close.png"
	var game_path := "res://output/validation/"+stem+"-game.png"
	var close_image := close_view.get_texture().get_image()
	var game_image := root.get_texture().get_image()
	var ok := close_image.save_png(close_path)==OK and game_image.save_png(game_path)==OK
	sequence_capture_ok = sequence_capture_ok and ok
	sequence_frames.append({"kind":kind,"stage":stage,"tick":tick,"attack_time":enemy.attack_time,"health":game.session.health,"animation":str(enemy.sprite.animation),"close":stem+"-close.png","game":stem+"-game.png"})

func close_capture(kind: String,label: String) -> void:
	var target: Vector3 = enemy.global_position+Vector3.UP*0.55
	close_camera.global_position = target+Vector3(2.8,1.7,3.2)
	close_camera.look_at(target)
	close_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var path := "res://output/validation/voxel-close-"+kind+"-"+label+".png"
	check(close_view.get_texture().get_image().save_png(path)==OK,kind+" close capture "+label+" saved")

func sample_actor(kind: String, label: String) -> void:
	var rig: Node3D = enemy.voxel_visual
	encounter_samples.append({"kind":kind,"stage":label,"position":[enemy.position.x,enemy.position.y,enemy.position.z],"animation":str(enemy.sprite.animation),"frame":enemy.sprite.frame,"attack_time":enemy.attack_time,"player_health":game.session.health,"physics_tick":Engine.get_physics_frames(),"body_pose_updates":rig.body_pose_updates})
	await capture("voxel-"+kind+"-"+label)
	await close_capture(kind,label)

func _run() -> void:
	node_added.connect(isolate_scene)
	sequence_enabled = OS.get_cmdline_user_args().has("--sequence")
	create_timer(120 if sequence_enabled else 90).timeout.connect(func(): push_error("VOXEL CAMPAIGN ENCOUNTERS TIMEOUT"); quit(1))
	if DisplayServer.get_name()=="headless" or not OS.get_cmdline_user_args().has("--capture"):
		push_error("Run encounter capture with a real renderer and --capture")
		quit(1)
		return
	root.content_scale_size = Vector2i(640,360)
	root.size = Vector2i(1280,720)
	root.set_flag(Window.FLAG_NO_FOCUS,true)
	root.mouse_passthrough = true
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.seed_override = 812
	game.automatic_persistence = false
	root.add_child(game)
	current_scene = game
	game.hud.set_details_visible(true)
	clear_enemies()
	enemy_id = str(game.campaign.layout.buildings[0].id)+"_guard"
	await frames(8)
	origin = game.player.position
	# Independent viewport shares the world, without replacing gameplay camera.
	close_view = SubViewport.new()
	close_view.size = Vector2i(960,540)
	close_view.world_3d = game.get_world_3d()
	close_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(close_view)
	close_camera = Camera3D.new()
	close_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	close_camera.size = 2.8
	close_view.add_child(close_camera)
	close_camera.make_current()
	for kind: String in ["walker","runner","crawler","special"]:
		reset_combat()
		# Isolate the health ledger between encounters; avoid a downed player
		# making the final species' attack incomparable.
		game.session.health = 100.0
		game.player.health = 100
		spawn(Vector3(3.0,0,0),kind)
		await frames(2)
		var start: Vector3 = enemy.position
		var initial_health: float = game.session.health
		var walked := false
		var windup := false
		var midwindup := false
		var visible_ok := true
		var poses_before: int = enemy.voxel_visual.body_pose_updates
		for step in range(420):
			await frames(1)
			if not is_instance_valid(enemy):
				break
			var rig: Node3D = enemy.voxel_visual
			visible_ok = visible_ok and rig.body.visible and not rig.crowd_active and not enemy.sprite.visible
			if not walked and enemy.position.distance_to(start)>0.25:
				walked = true
				await sample_actor(kind,"pursuit")
			if not windup and enemy.attack_pending:
				windup = true
				await sample_actor(kind,"windup")
			if windup and not midwindup and enemy.attack_pending and enemy.attack_time<=enemy.attack_windup*0.55:
				midwindup = true
				await sample_actor(kind,"midwindup")
			if game.session.health<initial_health:
				await sample_actor(kind,"impact")
				break
		print("ENCOUNTER SUMMARY ",JSON.stringify({"kind":kind,"start_distance":start.distance_to(origin),"end_distance":enemy.position.distance_to(game.player.position),"player_damage":initial_health-game.session.health,"alert":enemy.alert_state,"attack_time":enemy.attack_time,"walked":walked,"windup":windup}))
		check(walked,kind+" real AI moves toward survivor")
		check(windup,kind+" real AI initiates attack windup")
		check(visible_ok and enemy.voxel_visual.body_pose_updates>poses_before,kind+" articulated visual stays active during encounter")
		check(game.session.health<initial_health,kind+" actual attack reaches campaign health ledger")
		clear_enemies()
		await frames(2)
		# Start inside reach, facing away. AI must commit its actual strike
		# heading even without a preceding movement update.
		reset_combat()
		game.session.health = 100.0
		game.player.health = 100
		spawn(Vector3(0.85,0,0),kind)
		enemy.facing = Vector2.RIGHT
		enemy.aim_direction = Vector3.BACK
		var original_aim: Vector3 = enemy.aim_direction
		var found := false
		for tick in range(90):
			await frames(1)
			if enemy.attack_pending:
				found = true
				break
		var committed: Vector3 = enemy.charge_direction
		var presented: Vector3 = enemy.world_to_walk(enemy.facing)
		check(found and presented.dot(committed)>0.999,kind+" stationary strike locks replicated presentation heading")
		check(enemy.aim_direction.is_equal_approx(original_aim),kind+" strike heading preserves perception vector")
		if sequence_enabled:
			# Fixed independent camera, framing both actors for the entire strike.
			var target: Vector3 = (enemy.global_position+game.player.global_position)*0.5+Vector3.UP*0.55
			close_camera.global_position = target+Vector3(2.8,1.7,3.2)
			close_camera.look_at(target)
			close_camera.size = 2.8
		var sequence_start := sequence_frames.size()
		var samples: Array[Dictionary] = []
		var direction_ok := true
		var aligned_at_impact := false
		var previous_tick := -1
		for tick in range(90):
			var rig: Node3D = enemy.voxel_visual
			var now := Engine.get_physics_frames()
			if now!=previous_tick:
				previous_tick = now
				samples.append({"tick":now,"attack_time":enemy.attack_time,"body_yaw":rig.body.rotation.y,"torso_pitch":rig.torso.rotation.x,"left_arm":rig.shoulders[0].rotation.x,"right_arm":rig.shoulders[1].rotation.x,"health":game.session.health})
			if enemy.attack_pending:
				direction_ok = direction_ok and enemy.world_to_walk(enemy.facing).dot(committed)>0.999
			if game.session.health<100.0 and enemy.attack_time>0.0:
				var front := Vector3(sin(rig.body.rotation.y),0,cos(rig.body.rotation.y))
				aligned_at_impact = aligned_at_impact or front.dot(committed)>0.99
			if sequence_enabled and (tick%4==0 or enemy.attack_time<=0.0):
				sequence_capture(kind,"attack")
			if enemy.attack_time<=0.0:
				break
			await frames(1)
		check(direction_ok and samples.size()>15 and enemy.attack_time<=0.0,kind+" committed heading remains stable through attack sequence")
		check(aligned_at_impact and game.session.health==100.0-(20.0 if kind=="special" else 12.0),kind+" rendered body aligns at real impact and applies exactly one hit")
		var recovery: Array[Dictionary] = []
		var recovery_ok := true
		var previous_remaining: float = enemy.voxel_visual.combat_recovery_remaining
		for step in range(10):
			await frames(1)
			var rig: Node3D = enemy.voxel_visual
			recovery_ok = recovery_ok and rig.body.visible and not rig.crowd_active and rig.combat_recovery_remaining<=previous_remaining+0.00001
			previous_remaining = rig.combat_recovery_remaining
			recovery.append({"tick":Engine.get_physics_frames(),"animation":str(enemy.sprite.animation),"remaining":previous_remaining,"torso_pitch":rig.torso.rotation.x,"left_arm":rig.shoulders[0].rotation.x,"right_arm":rig.shoulders[1].rotation.x,"health":game.session.health})
			if sequence_enabled and (step%4==3 or step==9):
				sequence_capture(kind,"recovery")
		check(recovery_ok and previous_remaining==0.0 and game.session.health==100.0-(20.0 if kind=="special" else 12.0),kind+" recovery completes without repeated damage or hidden body")
		if sequence_enabled:
			check(sequence_capture_ok and sequence_frames.size()-sequence_start>=10,kind+" sequence captured in both actual viewports")
		attack_sequences.append({"kind":kind,"samples":samples,"recovery":recovery})
		clear_enemies()
		await frames(2)
	var file := FileAccess.open("res://output/validation/voxel-campaign-encounters.json",FileAccess.WRITE)
	if file==null:
		check(false,"encounter manifest could not be written")
	else:
		file.store_string(JSON.stringify({"samples":encounter_samples,"attack_sequences":attack_sequences,"sequence_frames":sequence_frames,"seed":812,"limits":"One staged enemy per encounter; ambient spawns suppressed; actual actor AI, collisions and attacks; no FPS or temporal visual acceptance."},"",true,true))
		file.close()
		check(encounter_samples.size()==16,"all four encounters recorded pursuit, windup, midwindup and impact")
	close_view.free()
	game.free()
	await process_frame
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
