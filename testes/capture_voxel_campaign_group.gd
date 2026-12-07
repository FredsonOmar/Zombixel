extends "res://testes/campaign_playable_combat_checks.gd"
## Real AI and collision callbacks; controlled starting positions, no ambient respawns.
var actors: Array[CharacterBody3D] = []
var timeline: Array[Dictionary] = []
var close_view: SubViewport
var close_camera: Camera3D
var saved_frames: Array[Dictionary] = []
var interrupt_runner := false
var shot_committed := false
var shot_verified := false
var shot_tick := -1
var shot_hp := 0
var shot_ammo := 0
const Codec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")

func group_capture(tick: int) -> void:
	close_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.force_draw()
	var stem := ("voxel-group-interrupt-%03d" if interrupt_runner else "voxel-group-%03d") % tick
	var near_path := stem+"-close.png"
	var game_path := stem+"-game.png"
	var ok := close_view.get_texture().get_image().save_png("res://output/validation/"+near_path)==OK
	ok = root.get_texture().get_image().save_png("res://output/validation/"+game_path)==OK and ok
	check(ok,"group capture "+str(tick))
	saved_frames.append({"tick":tick,"close":near_path,"game":game_path,"health":game.session.health})

func _run() -> void:
	interrupt_runner = OS.get_cmdline_user_args().has("--interrupt-runner")
	node_added.connect(isolate_scene)
	create_timer(90).timeout.connect(func(): push_error("GROUP TIMEOUT"); quit(1))
	if DisplayServer.get_name()=="headless" or not OS.get_cmdline_user_args().has("--capture"):
		quit(1)
		return
	root.content_scale_size = Vector2i(640,360)
	root.size = Vector2i(1280,720)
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
	game.session.health = 100.0
	game.player.health = 100
	var kinds := ["walker","runner","crawler","special"]
	var offsets := [Vector3(0.85,0,0),Vector3(0,0,0.85),Vector3(-0.85,0,0),Vector3(0,0,-1.15)]
	for i in range(4):
		var id := str(game.campaign.layout.buildings[i].id)+"_guard"
		game._spawn_enemy_record(id,origin+offsets[i],kinds[i])
		actors.append(game.enemies.back())
	close_view = SubViewport.new()
	close_view.size = Vector2i(960,540)
	close_view.world_3d = game.get_world_3d()
	close_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(close_view)
	close_camera = Camera3D.new()
	close_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	close_camera.size = 3.6
	close_view.add_child(close_camera)
	var target := origin+Vector3.UP*0.5
	close_camera.global_position = target+Vector3(3,2,3)
	close_camera.look_at(target)
	close_camera.make_current()
	var started := [0,0,0,0]
	var finished := [0,0,0,0]
	var was_pending := [false,false,false,false]
	var peak_pending := 0
	var visible_ok := true
	var feedback_ok := true
	var cue_samples := 0
	var max_damage := 0.0
	var old_health: float = game.session.health
	var damage_events: Array[Dictionary] = []
	var recovered := [false,false,false,false]
	for tick in range(86):
		await frames(1)
		var pending := 0
		var row: Array[Dictionary] = []
		for i in range(4):
			var a := actors[i]
			var rig: Node3D = a.voxel_visual
			if a.attack_pending:
				pending += 1
				if not was_pending[i]:
					started[i] += 1
			elif was_pending[i]:
				finished[i] += 1
			was_pending[i] = a.attack_pending
			if finished[i]>0 and a.attack_time<=0.0 and rig.combat_recovery_remaining<=0.0:
				recovered[i] = true
			visible_ok = visible_ok and a.active and rig.body.visible and not rig.crowd_active and not a.sprite.visible
			if a.infected_type=="special":
				feedback_ok = feedback_ok and a.status_cue==null and not a.status.visible
			else:
				var expected := "!" if a.attack_pending else "?" if a.alert_state=="confirm" else ""
				feedback_ok = feedback_ok and a.status.layers==0 and a.status.outline_modulate.a==0.0 and a.status_cue.text==expected and a.status_cue.visible==not expected.is_empty()
				if not expected.is_empty():
					cue_samples += 1
			row.append({"kind":kinds[i],"position":[a.position.x,a.position.y,a.position.z],"pending":a.attack_pending,"attack_time":a.attack_time,"animation":str(a.sprite.animation),"recovery":rig.combat_recovery_remaining,"yaw":rig.body.rotation.y,"torso_pitch":rig.torso.rotation.x,"pose_updates":rig.body_pose_updates})
		peak_pending = maxi(peak_pending,pending)
		if game.session.health<old_health:
			var damage: float = old_health-game.session.health
			max_damage = maxf(max_damage,damage)
			damage_events.append({"tick":tick,"damage":damage,"health":game.session.health})
		old_health = game.session.health
		timeline.append({"tick":tick,"actors":row,"health":old_health})
		if interrupt_runner:
			var runner := actors[1]
			if shot_committed and not shot_verified:
				shot_verified = runner.health==shot_hp-35 and game.combat.magazine==shot_ammo-1 and not runner.attack_pending and runner.stun_time>0.0 and runner.voxel_visual.flash_active
			if not shot_committed and runner.attack_pending and runner.attack_time<=0.36 and runner.attack_time>0.12:
				shot_tick = tick
				shot_hp = runner.health
				shot_ammo = game.combat.magazine
				var point := aim(runner.position)
				for pressed in [true,false]:
					var event := InputEventMouseButton.new()
					event.position = point
					event.button_index = MOUSE_BUTTON_LEFT
					event.pressed = pressed
					root.push_input(event,true)
				shot_committed = true
		if tick%4==0 or tick==85:
			group_capture(tick)
	check(peak_pending>=3,"three or more attacks overlap")
	check(started==[1,1,1,1] and finished==[1,1,1,1],"each real AI commits and resolves exactly one attack")
	check(visible_ok,"all four articulated bodies remain visible")
	check(feedback_ok and cue_samples>0,"compact cues follow every live attack and confirmation without hidden name outlines")
	check(recovered==[true,true,true,true],"all four complete visual recovery")
	check(game.session.health==(56.0 if interrupt_runner else 44.0),"combined attacks debit expected HP")
	if interrupt_runner:
		check(shot_committed and shot_verified,"actual shot cancels committed runner windup with one round and hit flash")
		check(damage_events.size()==3,"interrupted runner causes no fourth damage event")
	print("GROUP SUMMARY ",JSON.stringify({"started":started,"finished":finished,"recovered":recovered,"peak_pending":peak_pending,"damage":damage_events,"final_health":game.session.health,"max_damage":max_damage}))
	# Exercise a real player shot after group recovery in the control.
	if not interrupt_runner:
		enemy = actors[1]
		var enemy_hp: int = enemy.health
		var ammo: int = game.combat.magazine
		var at := aim(enemy.position)
		await click(at)
		await frames(2)
		check(enemy.health==enemy_hp-35 and game.combat.magazine==ammo-1,"real shot hits recovered runner in group")
		check(enemy.voxel_visual.flash_active and enemy.voxel_visual.body.visible,"hit feedback reaches runner rig")
		group_capture(90)
		# Detail mode is local; the authoritative label payload stays unchanged.
		var before_snapshot: Dictionary = Codec.enemy_snapshot(enemy)
		game.hud.set_details_visible(true)
		game._refresh_world_labels()
		check(enemy.status.layers==1 and enemy.status.modulate.a==1.0 and Codec.enemy_snapshot(enemy)==before_snapshot,"F1 detail name remains available without changing snapshot")
		game.hud.set_details_visible(false)
		game._refresh_world_labels()
		check(enemy.status.layers==0 and enemy.status.outline_modulate.a==0.0 and Codec.enemy_snapshot(enemy)==before_snapshot,"F1 hides both name and outline without changing snapshot")
		enemy.knock_down(3.5)
		await frames(2)
		aim(enemy.position)
		game.hud.refresh()
		check(enemy.status_cue.visible and enemy.status_cue.text=="E" and enemy.status.text.contains("finalizar"),"downed enemy retains compact execution cue and full semantic prompt")
		group_capture(94)
		var replica_snapshot: Dictionary = Codec.enemy_snapshot(enemy)
		Codec.apply_enemy_snapshot(actors[0],replica_snapshot)
		game._refresh_world_labels()
		check(actors[0].status_cue.visible and actors[0].status_cue.text=="E" and not actors[0].is_physics_processing(),"replicated downed state renders local execution cue")
	var file := FileAccess.open("res://output/validation/"+("voxel-group-interrupt.json" if interrupt_runner else "voxel-group.json"),FileAccess.WRITE)
	if file!=null:
		file.store_string(JSON.stringify({"seed":812,"timeline":timeline,"frames":saved_frames,"damage_events":damage_events,"peak_pending":peak_pending,"interrupt_runner":interrupt_runner,"shot_tick":shot_tick,"shot_verified":shot_verified,"cue_samples":cue_samples}, "",true,true))
		file.close()
	check(file!=null,"group manifest written")
	close_view.free()
	game.free()
	await process_frame
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
