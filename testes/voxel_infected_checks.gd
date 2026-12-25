extends SceneTree

const Codec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")
const Actor = preload("res://codigo/jogador/campaign_actor.gd")
var failures: Array[String] = []
var checks := 0
var passed_labels: Array[String] = []

class Context extends Node3D:
	var authoritative := false
	var weather := 0
	func simulation_paused() -> bool: return true
	func condition_index() -> int: return weather

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool,label: String) -> void:
	checks += 1
	if ok: passed_labels.append(label)
	print(("PASS " if ok else "FAIL ")+label)
	if not ok: failures.append(label)

func make_enemy(group: Node3D,kind: String,id: String) -> CharacterBody3D:
	var enemy := Actor.new()
	enemy.actor_kind = "infected"
	enemy.is_player = false
	enemy.infected_type = kind
	enemy.set_meta("id",id)
	group.add_child(enemy)
	enemy.set_physics_process(false)
	enemy.voxel_visual.set_physics_process(false)
	return enemy

func lowest_mesh(rig: Node3D) -> float:
	var lowest := INF
	for part: MeshInstance3D in rig.enemy_meshes:
		var bounds: AABB = part.global_transform*part.mesh.get_aabb()
		lowest = minf(lowest,bounds.position.y)
	return lowest-rig.global_position.y

func make_ground(parent: Node3D, at: Vector3, dimensions: Vector3, pitch: float=0.0,clear_top: bool=false) -> void:
	var ground := StaticBody3D.new()
	if clear_top:
		ground.set_meta(&"visual_clear_top",true)
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = dimensions
	collision.shape = box
	ground.add_child(collision)
	parent.add_child(ground)
	ground.position = at
	ground.rotation.x = pitch

func _run() -> void:
	var context := Context.new()
	root.add_child(context)
	var group := Node3D.new()
	context.add_child(group)
	var enemies: Array[CharacterBody3D] = []
	var kinds := ["walker","runner","crawler","special"]
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"test-"+kind)
		enemies.append(enemy)
		var rig = enemy.voxel_visual
		check(rig != null and rig.visible and not enemy.sprite.visible,kind+" campaign model replaces sprite")
		check(rig.infected_kind==kind and not rig.torso.has_node("Harness") and not rig.torso.has_node("PackPivot") and not rig.head.has_node("FaceAndCap"),kind+" has distinct civilian geometry")
		check(rig.enemy_meshes.size()==(27 if kind=="special" else 25)+int(rig.appearance_variant==2),kind+" expected mesh count")
		check(enemy.get_node("AwarenessFeedback")==enemy.status,kind+" existing gameplay feedback retained")
		rig.apply_infected_pose("walk",0.25,0.0,1.0)
		check(absf(rig.shoulders[0].rotation.x-rig.shoulders[1].rotation.x)>0.08,kind+" asymmetric arms")
		if kind=="crawler":
			var supported := true
			for i in range(24):
				rig.apply_infected_pose("walk",float(i)/24.0,0.0,1.0)
				supported = supported and absf(lowest_mesh(rig)-0.003)<0.008
			check(rig.pelvis.rotation.x>1.2 and supported,"crawler stays close to floor through cycle")
		# Sample an entire cycle and its wrap, not just a single attractive pose.
		var peak_knees := Vector2.ZERO
		var supported_cycle := true
		rig.apply_infected_pose("walk",0.0,0.0,1.0)
		var first_pose: Vector3 = rig.thighs[0].rotation
		var first_torso: Vector3 = rig.torso.rotation
		for tick in range(1,121):
			rig.apply_infected_pose("walk",float(tick)/120.0,0.0,1.0)
			peak_knees.x = maxf(peak_knees.x,rig.shins[0].rotation.x)
			peak_knees.y = maxf(peak_knees.y,rig.shins[1].rotation.x)
			supported_cycle = supported_cycle and absf(lowest_mesh(rig))<0.012
		check(supported_cycle,kind+" full stride remains supported")
		check(first_pose.distance_to(rig.thighs[0].rotation)<0.001 and first_torso.distance_to(rig.torso.rotation)<0.001,kind+" stride loops seamlessly")
		if kind=="walker":
			var weak_knee := peak_knees.x if rig.appearance_variant%2==0 else peak_knees.y
			var strong_knee := peak_knees.y if rig.appearance_variant%2==0 else peak_knees.x
			check(strong_knee-weak_knee>0.25,"walker limps on deterministic side")
		elif kind=="runner":
			check(minf(peak_knees.x,peak_knees.y)>0.85 and absf(peak_knees.x-peak_knees.y)<0.03,"runner high bilateral knee lift")
		elif kind=="special":
			check(peak_knees.x>0.40 and peak_knees.x<0.60,"special heavy low knee lift")
		else:
			check(maxf(peak_knees.x,peak_knees.y)<0.35,"crawler legs trail with limited lift")
		# Exercise the actual timer-driven presentation at 60 Hz, including recovery.
		var duration: float = rig.ATTACK_DURATION[kind]
		var lead_index := 0 if rig.appearance_variant%2==0 else 1
		rig.apply_infected_pose("idle",0.0,0.0,1.0)
		var neutral_arm: float = rig.shoulders[lead_index].rotation.x
		var neutral_lean: float = rig.torso.rotation.x
		enemy.sprite.play("attack_south")
		var early_arm := 0.0
		var early_lean := 0.0
		var prep_arm := 0.0
		var prep_lean := 0.0
		var impact_arm := 0.0
		var impact_lean := 0.0
		var grounded := true
		var neutral_wrist: Vector3 = rig.body.to_local(rig.hands[lead_index].global_position)
		var neutral_head: Vector3 = rig.body.to_local(rig.head.global_position)
		var prep_wrist := Vector3.ZERO
		var strike_wrist := Vector3.ZERO
		var prep_head := Vector3.ZERO
		var brace_wrist := Vector3.ZERO
		var ticks := int(ceil(duration*60.0))
		for tick in range(ticks+1):
			enemy.attack_time = maxf(0.0,duration-float(tick)/60.0)
			rig._physics_process(1.0/60.0)
			if tick == int(ceil(duration*0.28*60.0)):
				early_arm = rig.shoulders[lead_index].rotation.x
				early_lean = rig.torso.rotation.x
			if tick == int(duration*0.44*60.0):
				prep_arm = rig.shoulders[lead_index].rotation.x
				prep_lean = rig.torso.rotation.x
				prep_wrist = rig.body.to_local(rig.hands[lead_index].global_position)
				prep_head = rig.body.to_local(rig.head.global_position)
			if tick == int(ceil((duration-0.12)*60.0)):
				impact_arm = rig.shoulders[lead_index].rotation.x
				impact_lean = rig.torso.rotation.x
				strike_wrist = rig.body.to_local(rig.hands[lead_index].global_position)
				brace_wrist = rig.body.to_local(rig.hands[1-lead_index].global_position)
			if kind=="crawler":
				grounded = grounded and absf(lowest_mesh(rig)-0.003)<0.008
		check(early_arm>neutral_arm+0.30 and early_lean<neutral_lean-0.08,kind+" early attack cue visibly retracts arm and loads torso before strike")
		check(impact_arm < prep_arm-0.45 and impact_lean > prep_lean+0.20,kind+" strike extends at authoritative impact after anticipation")
		check(rig.shoulders[lead_index].rotation.x > impact_arm+0.10,kind+" strike follows through into recovery")
		if kind=="crawler":
			check(grounded,"crawler remains grounded during attack")
			print("CRAWLER STRIKE ",JSON.stringify({"prep_wrist_z":prep_wrist.z,"impact_wrist_z":strike_wrist.z,"neutral_wrist_z":neutral_wrist.z,"prep_head_lift":prep_head.y-neutral_head.y,"impact_wrist_y":strike_wrist.y,"brace_wrist_y":brace_wrist.y}))
			check(strike_wrist.z>neutral_wrist.z+0.15 and strike_wrist.z>prep_wrist.z+0.25,"crawler striking wrist reaches forward beyond idle and preparation")
			check(prep_head.y>neutral_head.y+0.07 and absf(strike_wrist.y-brace_wrist.y)>0.04,"crawler windup raises head and separates striking and bracing arms")
		enemy.sprite.play("idle_south")
		rig.apply_infected_pose("idle",0.0,0.0,1.0)
		check(absf(rig.shoulders[lead_index].rotation.x-(-1.10 if kind=="crawler" else -0.65 if lead_index==0 else -0.29))<0.001,kind+" idle returns after attack")
		# Check recoil and recovery without the hit changing the actor position.
		var origin: Vector3 = enemy.global_position
		var neutral_elbow: float = rig.forearms[0].rotation.x
		rig.apply_infected_pose("hurt",0.20,0.0,1.0)
		check(rig.forearms[0].rotation.x<neutral_elbow-0.25,kind+" hurt braces arms at impact")
		rig.apply_infected_pose("hurt",1.0,0.0,1.0)
		check(absf(rig.forearms[0].rotation.x-neutral_elbow)<0.001,kind+" hurt releases into recovery")
		var fall_grounded := true
		var fall_monotonic := true
		var previous_angle := 0.0
		for tick in range(18):
			rig.apply_infected_pose("hurt",0.2,0.0,1.0/60.0,true)
			fall_grounded = fall_grounded and absf(lowest_mesh(rig)-0.003)<0.008
			fall_monotonic = fall_monotonic and rig.pelvis.rotation.z<=previous_angle+0.0001
			previous_angle = rig.pelvis.rotation.z
			if tick==0:
				check(previous_angle<0.0 and previous_angle>-0.3,kind+" fall starts smoothly")
		check(fall_grounded and fall_monotonic and previous_angle < -1.5,kind+" progressive fall stays grounded")
		var rise_grounded := true
		var rise_monotonic := true
		for tick in range(18):
			rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false)
			rise_grounded = rise_grounded and absf(lowest_mesh(rig)-0.003)<0.008
			rise_monotonic = rise_monotonic and rig.pelvis.rotation.z>=previous_angle-0.0001
			previous_angle = rig.pelvis.rotation.z
		check(rise_grounded and rise_monotonic and absf(previous_angle)<0.001,kind+" progressive recovery stays grounded")
		check(enemy.global_position.is_equal_approx(origin),kind+" reaction preserves actor position")
		rig.apply_infected_pose("hurt",0.2,0.0,1.0,true)
		check(rig.pelvis.rotation.z < -1.5 and absf(lowest_mesh(rig)-0.003)<0.008,kind+" fallen model rests at floor")
		rig.apply_infected_pose("idle",0.0,0.0,1.0,false)
		check(absf(rig.pelvis.rotation.z)<0.001,kind+" recovers from knockdown")
		enemy.set_voxel_visual(false)
		var extras_visible := true
		for extra in enemy.legacy_infected_extras:
			extras_visible = extras_visible and extra.visible
		check(enemy.sprite.visible and not rig.visible and extras_visible,kind+" legacy fallback")
		enemy.set_voxel_visual(true)
		rig.set_physics_process(false)
		var extras_hidden := true
		for extra in enemy.legacy_infected_extras:
			extras_hidden = extras_hidden and not extra.visible
		check(not enemy.sprite.visible and rig.visible and extras_hidden,kind+" no duplicate billboards")
	var walker = enemies[0]
	var runner = enemies[1]
	var special = enemies[3]
	check(special.voxel_visual.scale.y>walker.voxel_visual.scale.y and runner.voxel_visual.scale.x<walker.voxel_visual.scale.x,"different enemy silhouettes")
	check(special.legacy_infected_extras.size()==2 and special.voxel_visual.hands[0].has_node("KnucklePivot/Claws"),"special replaces both pixel claws with 3D claws")
	var replica := make_enemy(group,"walker","test-walker")
	check(replica.voxel_visual.appearance_variant==walker.voxel_visual.appearance_variant,"stable appearance derived from replicated id")
	check(replica.voxel_visual.enemy_meshes[0].mesh==walker.voxel_visual.enemy_meshes[0].mesh,"same variant shares meshes")
	walker.facing = Vector2.RIGHT
	walker.sprite.play("attack_east")
	walker.attack_time = 0.35
	walker.sprite.modulate = Color("#ff8d88")
	walker.status.text = "attack"
	var packet := Codec.enemy_snapshot(walker)
	Codec.apply_enemy_snapshot(replica,packet)
	walker.voxel_visual._physics_process(1.0)
	replica.voxel_visual._physics_process(1.0)
	check(replica.voxel_visual.body.rotation.is_equal_approx(walker.voxel_visual.body.rotation) and replica.voxel_visual.shoulders[0].rotation.is_equal_approx(walker.voxel_visual.shoulders[0].rotation),"snapshot reproduces facing and attack pose")
	check(replica.voxel_visual.flash_active and replica.voxel_visual.enemy_meshes[0].material_overlay!=null,"replicated hit tint reaches mesh")
	check(not runner.voxel_visual.flash_active and runner.voxel_visual.enemy_meshes[0].material_overlay==null,"hit flash isolated per enemy")
	walker.active = false
	Codec.apply_enemy_snapshot(replica,Codec.enemy_snapshot(walker))
	replica.voxel_visual._physics_process(1.0)
	check(replica.voxel_visual.pelvis.rotation.z < -1.5 and not replica.active,"replicated death triggers fallen pose")
	# Real collision geometry, including nonuniformly scaled runner/special rigs.
	make_ground(group,Vector3(5,-0.10,0),Vector3(3,0.20,3))
	make_ground(group,Vector3(5.09,0.04,0),Vector3(0.16,0.08,1.0))
	var pitch := 0.22
	make_ground(group,Vector3(10,-0.10*cos(pitch),-0.10*sin(pitch)),Vector3(3,0.20,3),pitch)
	make_ground(group,Vector3(15,-0.10,0),Vector3(3,0.20,3))
	make_ground(group,Vector3(15.25,0.035,0.4),Vector3(0.25,0.07,0.8))
	await physics_frame
	await physics_frame
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"terrain-"+kind)
		var rig = enemy.voxel_visual
		enemy.position = Vector3(5,0,0)
		for tick in range(30):
			rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
			rig._update_infected_contact(1.0/60.0,"idle",false)
		if kind=="crawler":
			check(not rig.contact_valid.has(true) and rig.pelvis.rotation.x>1.2,"crawler bypasses standing terrain IK")
			enemy.position = Vector3(15,0,0)
			for tick in range(40):
				rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
				rig._update_infected_contact(1.0/60.0,"idle",false)
			var palm_left: Vector3 = rig.hands[0].to_global(rig.PALM_CENTER)
			var palm_right: Vector3 = rig.hands[1].to_global(rig.PALM_CENTER)
			check(rig.palm_valid[0] and rig.palm_valid[1],"crawler probes both palms independently")
			check(absf(palm_left.y-0.004)<0.018 and absf(palm_right.y-0.074)<0.018,"crawler palms follow separate step heights")
			check(enemy.position.is_equal_approx(Vector3(15,0,0)),"crawler contact does not move gameplay actor")
			enemy.position = Vector3(10,0,0)
			rig._reset_palm_contact()
			for tick in range(40):
				rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
				rig._update_infected_contact(1.0/60.0,"idle",false)
			var palm_normal: Vector3 = rig.hands[0].global_basis.z.normalized()
			check(rig.palm_valid[0] and palm_normal.dot(Vector3(0,cos(pitch),sin(pitch)))>0.995,"crawler palm aligns to ramp")
			var supported := true
			var lengths := true
			for tick in range(60):
				rig.apply_infected_pose("walk",float(tick)/60.0,0.0,1.0/60.0)
				rig._update_infected_contact(1.0/60.0,"walk",false)
				supported = supported and rig.palm_valid.has(true) and maxf(rig.palm_support[0],rig.palm_support[1])>=0.49
				for i in range(2):
					lengths = lengths and absf(rig.shoulders[i].global_position.distance_to(rig.forearms[i].global_position)-0.18*rig.scale.y)<0.001
					lengths = lengths and absf(rig.forearms[i].global_position.distance_to(rig.hands[i].global_position)-0.16*rig.scale.y)<0.001
			check(supported and lengths,"crawler alternates support without stretching arms")
			rig._update_infected_contact(1.0/60.0,"attack",false)
			check(not rig.palm_valid.has(true) and not rig.palm_planted.has(true),"crawler attack releases hand support")
			enemy.position.y = 0.8
			rig._update_infected_contact(1.0/60.0,"walk",false)
			check(not rig.palm_valid.has(true),"airborne crawler does not plant hands")
			continue
		var sole_left: Vector3 = rig.feet[0].to_global(Vector3(0,-rig.SOLE_DEPTH,rig.SOLE_CENTER))
		var sole_right: Vector3 = rig.feet[1].to_global(Vector3(0,-rig.SOLE_DEPTH,rig.SOLE_CENTER))
		check(rig.contact_valid[0] and rig.contact_valid[1],kind+" probes both feet on step")
		check(absf(sole_left.y)<0.012 and absf(sole_right.y-0.08)<0.012,kind+" soles follow different step heights")
		check(enemy.position.is_equal_approx(Vector3(5,0,0)),kind+" IK never moves gameplay actor")
		rig.reset_terrain_contact()
		enemy.position = Vector3(10,0,0)
		for tick in range(40):
			rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
			rig._update_infected_contact(1.0/60.0,"idle",false)
		var normal: Vector3 = Vector3(0,cos(pitch),sin(pitch))
		var foot_normal: Vector3 = rig.feet[0].global_basis.inverse().transposed().y.normalized()
		check(rig.contact_valid[0] and foot_normal.dot(normal)>0.995,kind+" sole aligns to ramp normal")
		# Anchors are held during support then released on attack/airborne state.
		rig.apply_infected_pose("walk",0.0,0.0,1.0)
		rig._update_infected_contact(1.0/60.0,"walk",false)
		check(rig.anchored.has(true),kind+" walking acquires planted foot anchor")
		rig._update_infected_contact(1.0/60.0,"attack",false)
		check(not rig.anchored.has(true) and not rig.contact_valid.has(true),kind+" attack clears terrain history")
		enemy.position.y = 0.8
		rig._update_infected_contact(1.0/60.0,"walk",false)
		check(not rig.contact_valid.has(true),kind+" airborne replica does not plant feet")
	# Inertia is presentation only and uses the replicated velocity on clients.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"inertia-"+kind)
		var rig = enemy.voxel_visual
		enemy.position = Vector3(20,0,0)
		rig.apply_infected_pose("idle",0.0,0.0,1.0)
		var rest_torso: float = rig.torso.rotation.x
		var rest_head: float = rig.head.rotation.x
		rig._sample_infected_motion("idle",0.0,1.0/60.0,false)
		enemy.velocity = Vector3(0,0,3.6)
		for tick in range(12):
			rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		check(rig.inertia_angles.x>0.015,kind+" forward acceleration drives inertia")
		rig.apply_infected_pose("idle",0.0,0.0,1.0)
		check(rig.torso.rotation.x>rest_torso+0.01 and rig.head.rotation.x<rest_head-0.005,kind+" torso leans and head compensates")
		for tick in range(120):
			rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		enemy.velocity = Vector3.ZERO
		for tick in range(15):
			rig._sample_infected_motion("idle",0.0,1.0/60.0,false)
		check(rig.inertia_angles.x< -0.015,kind+" braking reverses lean")
		for tick in range(180):
			rig._sample_infected_motion("idle",0.0,1.0/60.0,false)
		check(rig.inertia_angles.length()<0.001,kind+" settles at rest")
		rig.previous_yaw = PI-0.01
		rig._update_infected_inertia(Vector3.ZERO,-PI+0.01,1.0/60.0)
		check(absf(rig.inertia_angles.y)<0.002,kind+" turn uses shortest angular path")
		rig.reset_secondary_motion()
		rig._sample_infected_motion("idle",0.0,1.0/60.0,false)
		for tick in range(15):
			var yaw := float(tick)*0.08
			enemy.velocity = Vector3(sin(yaw),0,cos(yaw))*3.6
			rig._sample_infected_motion("walk",yaw,1.0/60.0,false)
		check(absf(rig.inertia_angles.z)>0.015 and rig.inertia_angles.length()<0.28,kind+" turns lean within safe bounds")
		check(enemy.position.is_equal_approx(Vector3(20,0,0)),kind+" inertia never changes gameplay position")
		enemy.position.x += 2.0
		rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		check(rig.inertia_angles==Vector3.ZERO and rig.filtered_velocity==Vector3.ZERO,kind+" teleport clears motion history")
		for tick in range(12):
			rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		rig._sample_infected_motion("attack",0.0,1.0/60.0,false)
		check(rig.inertia_angles==Vector3.ZERO and not rig.motion_initialized,kind+" attack resets locomotion inertia")
		rig._sample_infected_motion("hurt",0.0,1.0/60.0,true)
		check(not rig.motion_initialized and rig.inertia_velocity==Vector3.ZERO,kind+" knockdown clears inertia")
		# The authoritative actor uses measured displacement, even with an unrelated velocity.
		enemy.set_physics_process(true)
		enemy.velocity = Vector3.ZERO
		rig._sample_infected_motion("idle",0.0,1.0/60.0,false)
		for tick in range(12):
			enemy.position.z += 0.06
			rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		enemy.set_physics_process(false)
		check(rig.inertia_angles.x>0.015 and rig.filtered_velocity.z>2.0,kind+" host samples actual displacement")
		# Actual codec packet supplies velocity; no fake per-tick displacement on the replica.
		var remote := make_enemy(group,kind,"inertia-remote-"+kind)
		var remote_rig = remote.voxel_visual
		enemy.velocity = Vector3(0,0,3.6)
		enemy.sprite.play("walk_south")
		Codec.apply_enemy_snapshot(remote,Codec.enemy_snapshot(enemy))
		remote_rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		for tick in range(12):
			remote_rig._sample_infected_motion("walk",0.0,1.0/60.0,false)
		check(remote_rig.inertia_angles.x>0.015 and absf(remote_rig.filtered_velocity.z-rig.filtered_velocity.z)<0.001,kind+" replicated motion stays smooth between packets")
		# Identical inputs, including clamped delta and wraparound turns.
		rig.reset_secondary_motion()
		remote_rig.reset_secondary_motion()
		rig.previous_yaw = 0.0
		remote_rig.previous_yaw = 0.0
		rig.preparation_fast_enabled = false
		remote_rig.preparation_fast_enabled = true
		var inertia_equivalent := true
		for sample in range(180):
			var time := float(sample)*0.1
			var input_velocity := Vector3(sin(time)*6.0,cos(time),cos(time)*4.0)
			var input_yaw := wrapf(time,-PI,PI)
			var dt: float = [0.0,1.0/60.0,1.0/30.0,0.4][sample%4]
			rig._update_infected_inertia(input_velocity,input_yaw,dt)
			remote_rig._update_infected_inertia(input_velocity,input_yaw,dt)
			inertia_equivalent = inertia_equivalent and rig.inertia_angles.is_equal_approx(remote_rig.inertia_angles) and rig.inertia_velocity.is_equal_approx(remote_rig.inertia_velocity) and rig.filtered_velocity.is_equal_approx(remote_rig.filtered_velocity)
		check(inertia_equivalent,kind+" allocation-free inertia matches reference spring over 180 updates")
		rig.preparation_fast_enabled = true
	# Orthographic camera: screen edges still use the full pose and terrain solver.
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 18.5
	group.add_child(camera)
	camera.position = Vector3(110,16,110)
	camera.look_at(Vector3(100,0,100),Vector3.UP)
	camera.current = true
	var rect := camera.get_viewport().get_visible_rect()
	var center := rect.get_center()
	var pixels := minf(rect.size.x,rect.size.y)
	var world_per_pixel := camera.project_position(center+Vector2.RIGHT,20.0).distance_to(camera.project_position(center,20.0))
	var side := camera.global_basis.x.normalized()
	var middle := Vector3(100,0,100)
	var edge := middle+side*(rect.size.x*0.48*world_per_pixel)
	var medium := middle+side*(rect.size.x*0.5+pixels*0.32)*world_per_pixel
	var far := middle+side*(rect.size.x*0.5+pixels*0.75)*world_per_pixel
	var test_actor := make_enemy(group,"walker","lod-check")
	var test_rig = test_actor.voxel_visual
	test_actor.position = edge
	check(test_rig._camera_animation_lod(camera)==0,"orthographic screen edge retains full quality")
	test_actor.position = medium
	check(test_rig._camera_animation_lod(camera)==1,"offscreen guard band uses medium LOD")
	test_actor.position = far
	check(test_rig._camera_animation_lod(camera)==2,"distant offscreen actor uses low LOD")
	camera.size *= 3.0
	check(test_rig._camera_animation_lod(camera)==0,"zoomed out visible actor retains full quality")
	camera.size /= 3.0
	test_actor.sprite.play("walk_south")
	test_rig._physics_process(1.0/60.0)
	for tick in range(6):
		test_rig._physics_process(1.0/60.0)
	test_actor.sprite.play("attack_south")
	test_actor.attack_time = 0.7
	test_rig._physics_process(1.0/60.0)
	check(test_rig.lod_elapsed==0.0 and test_rig.lod_previous_state=="attack","offscreen attack starts immediately")
	test_actor.sprite.modulate = Color("#ff8d88")
	test_rig._physics_process(1.0/60.0)
	check(test_rig.flash_active,"offscreen hit tint updates without delay")
	test_actor.active = false
	test_rig._physics_process(1.0/60.0)
	check(test_rig.lod_elapsed==0.0 and test_rig.collapse_progress>0.0,"offscreen death starts falling immediately")
	test_actor.position = middle
	test_rig._physics_process(1.0/60.0)
	check(test_rig.animation_lod==0 and test_rig.lod_elapsed==0.0,"camera reentry forces immediate current pose")
	# Same actors, states and collision floor, with and without screen-based throttling.
	group.remove_child(camera)
	make_ground(group,Vector3(100,-0.10,100),Vector3(150,0.20,150))
	var horde: Array[CharacterBody3D] = []
	for i in range(80):
		var enemy := make_enemy(group,kinds[i%4],"lod-horde-"+str(i))
		enemy.position = middle if i<20 else medium if i<40 else far
		enemy.sprite.play("walk_south")
		horde.append(enemy)
	await physics_frame
	await physics_frame
	var baseline := 0
	var start := Time.get_ticks_usec()
	for tick in range(120):
		for enemy in horde:
			enemy.sprite.set_frame_and_progress(tick%6,0.0)
			enemy.voxel_visual._physics_process(1.0/60.0)
			baseline += int(enemy.voxel_visual.lod_elapsed==0.0)
	var baseline_us := Time.get_ticks_usec()-start
	group.add_child(camera)
	camera.current = true
	var optimized := 0
	start = Time.get_ticks_usec()
	for tick in range(120):
		for enemy in horde:
			enemy.sprite.set_frame_and_progress(tick%6,0.0)
			enemy.voxel_visual._physics_process(1.0/60.0)
			optimized += int(enemy.voxel_visual.lod_elapsed==0.0)
	var optimized_us := Time.get_ticks_usec()-start
	var detail_updates := 0
	var detail_visible := 0
	var detail_hidden := 0
	for i in range(horde.size()):
		var updates: int = horde[i].voxel_visual.detail_pose_updates-120
		detail_updates += updates
		if i<20:
			detail_visible += updates
		else:
			detail_hidden += updates
	check(detail_visible==2400 and detail_hidden==60,"visible details remain full rate; offscreen stable details evaluate only on transition")
	check(detail_updates==2460 and detail_updates<optimized,"facial and finger workload reduced beyond body LOD")
	print("DETAIL LOD BENCHMARK ",JSON.stringify({"previous_detail_updates":optimized,"new_detail_updates":detail_updates,"visible":detail_visible,"offscreen":detail_hidden}))
	check(baseline==9600 and optimized>=4800 and optimized<=4860,"80 actor workload halves pose updates")
	check(horde[0].voxel_visual.animation_lod==0 and horde[20].voxel_visual.animation_lod==1 and horde[40].voxel_visual.animation_lod==2,"horde distributes across three LOD tiers")
	check(horde[20].voxel_visual.contact_valid.has(true)==false and horde[40].voxel_visual.contact_valid.has(true)==false,"offscreen tiers bypass terrain probes")
	print("LOD BENCHMARK ",JSON.stringify({"actors":80,"ticks":120,"full_pose_updates":baseline,"lod_pose_updates":optimized,"full_us":baseline_us,"lod_us":optimized_us}))
	# Verify all 12 bounded appearance combinations per species, through real actor IDs.
	for kind: String in kinds:
		var combinations := {}
		var jackets := {}
		var faces := {}
		var shapes := {}
		var contact_ok := true
		var mesh_budget_ok := true
		for i in range(240):
			var identifier := "wardrobe-"+kind+"-"+str(i)
			var seed := identifier.hash()
			var key := posmod(seed,12)
			if combinations.has(key):
				continue
			var enemy := make_enemy(group,kind,identifier)
			var rig = enemy.voxel_visual
			combinations[key] = enemy
			var jacket: MeshInstance3D = rig.torso.get_node("Jacket")
			var face: MeshInstance3D = rig.head.get_node("InfectedFace")
			jackets[jacket.mesh.get_instance_id()] = true
			faces[face.mesh.get_instance_id()] = true
			# Equal vertex counts do not imply equal geometry (shirt and vest).
			var geometry: Array = []
			for surface in range(jacket.mesh.get_surface_count()):
				geometry.append(jacket.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX])
			shapes[hash(geometry)] = true
			mesh_budget_ok = mesh_budget_ok and rig.enemy_meshes.size()==(27 if kind=="special" else 25)+int(rig.appearance_variant==2)
			for sample in range(12):
				rig.apply_infected_pose("walk",float(sample)/12.0,0.0,1.0)
				contact_ok = contact_ok and absf(lowest_mesh(rig))<0.012
			if combinations.size()==12:
				break
		check(combinations.size()==12 and jackets.size()==12 and faces.size()==3,kind+" has twelve deterministic wardrobe combinations")
		check(shapes.size()==4,kind+" clothing styles differ in geometry not just color")
		check(contact_ok and mesh_budget_ok,kind+" variants preserve ground contact and mesh node budget")
		var original = combinations.values()[0]
		var copy := make_enemy(group,kind,str(original.get_meta("id")))
		check(copy.voxel_visual.outfit_variant==original.voxel_visual.outfit_variant and copy.voxel_visual.torso.get_node("Jacket").mesh==original.voxel_visual.torso.get_node("Jacket").mesh and copy.voxel_visual.head.get_node("InfectedFace").mesh==original.voxel_visual.head.get_node("InfectedFace").mesh,kind+" replicated identity shares wardrobe meshes")
	# Worn material maps are bounded shared resources; no mesh nodes or animated noise.
	var rig = enemies[0].voxel_visual
	var maps_ok := true
	var hashes := {}
	var wear_count := 0
	for region: String in rig.WEAR_REGIONS:
		for variant in range(3):
			var key: String = rig._wear_key(region,variant)
			var mat: StandardMaterial3D = rig.materials[key]
			var albedo := mat.albedo_texture.get_image()
			var roughness := mat.roughness_texture.get_image()
			var low := 1.0
			var high := 0.0
			for y in range(0,albedo.get_height(),3):
				for x in range(0,albedo.get_width(),3):
					var r := roughness.get_pixel(x,y).r
					low = minf(low,r)
					high = maxf(high,r)
			maps_ok = maps_ok and albedo.has_mipmaps() and roughness.has_mipmaps()
			maps_ok = maps_ok and albedo.get_width()==96 and roughness.get_width()==96
			maps_ok = maps_ok and high-low>0.08 and low>=0.60 and high<=1.0
			maps_ok = maps_ok and mat.vertex_color_use_as_albedo and mat.roughness==1.0
			hashes[hash(albedo.get_data())] = true
			wear_count += 1
	check(maps_ok and wear_count==12 and hashes.size()==12,"12 distinct mipmapped albedo and roughness pairs")
	var jacket: MeshInstance3D = rig.torso.get_node("Jacket")
	var thigh: MeshInstance3D = rig.thighs[0].get_node("Thigh")
	var boot: MeshInstance3D = rig.feet[0].get_node("Boot")
	var face: MeshInstance3D = rig.head.get_node("InfectedFace")
	check(jacket.mesh.surface_get_material(0)==rig.materials[rig._wear_key("cloth",rig.appearance_variant)],"jacket uses localized fabric wear")
	var mud_found := false
	for surface in range(thigh.mesh.get_surface_count()):
		mud_found = mud_found or thigh.mesh.surface_get_material(surface)==rig.materials[rig._wear_key("mud_cloth",rig.appearance_variant)]
	check(mud_found,"trousers use stronger ground dirt")
	check(boot.mesh.surface_get_material(0)==rig.materials[rig._wear_key("leather",rig.appearance_variant)],"boots use worn leather")
	check(face.mesh.surface_get_material(0)==rig.materials[rig._wear_key("skin",rig.appearance_variant)],"face uses subdued skin variation")
	var survivor = load("res://codigo/jogador/voxel_survivor_visual.gd").new()
	group.add_child(survivor)
	survivor.set_physics_process(false)
	check(survivor.torso.get_node("Jacket").mesh.surface_get_material(0)==rig.materials["cloth"] and rig.materials["cloth"].roughness_texture==null,"infected wear does not modify survivor materials")
	check(replica.voxel_visual.torso.get_node("Jacket").mesh.surface_get_material(0)==jacket.mesh.surface_get_material(0),"identical infected share worn material resources")
	# Confirm the torn sections actually expose inset skin, with staggered cloth
	# edges, rather than relying on the material color or surface order.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"torn-"+kind)
		var model = enemy.voxel_visual
		var arm_index := 0 if model.appearance_variant%2==0 else 1
		var leg_index := 1-arm_index
		var sleeve: MeshInstance3D = model.shoulders[arm_index].get_node("Sleeve")
		var intact: MeshInstance3D = model.shoulders[1-arm_index].get_node("Sleeve")
		var torn_leg: MeshInstance3D = model.thighs[leg_index].get_node("Thigh")
		var intact_leg: MeshInstance3D = model.thighs[1-leg_index].get_node("Thigh")
		var skin: Material = model.materials[model._wear_key("skin",model.appearance_variant)]
		var cloth: Material = model.materials[model._wear_key("cloth",model.appearance_variant)]
		var mud: Material = model.materials[model._wear_key("mud_cloth",model.appearance_variant)]
		check(sleeve.mesh.get_surface_count()==2 and intact.mesh.get_surface_count()==1 and sleeve.mesh.surface_get_material(0)==skin,kind+" asymmetric sleeve exposes skin geometry")
		check(torn_leg.mesh.get_surface_count()==2 and intact_leg.mesh.get_surface_count()==1 and torn_leg.mesh.surface_get_material(0)==skin,kind+" asymmetric trouser tear exposes skin geometry")
		var hem_levels := {}
		for surface in range(sleeve.mesh.get_surface_count()):
			if sleeve.mesh.surface_get_material(surface)==cloth:
				var vertices: PackedVector3Array = sleeve.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
				for v in vertices:
					if absf(v.z)>0.07 and v.y< -0.09:
						hem_levels[roundi(v.y*1000.0)] = true
		check(hem_levels.size()>=6,kind+" sleeve has multiple actual ragged edge heights")
		var gap_clear := true
		for surface in range(torn_leg.mesh.get_surface_count()):
			if torn_leg.mesh.surface_get_material(surface)==mud:
				var vertices: PackedVector3Array = torn_leg.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
				for v in vertices:
					if absf(v.x)<0.019 and absf(v.z)>0.071 and v.y< -0.122 and v.y> -0.154:
						gap_clear = false
		check(gap_clear,kind+" central trouser tear has physical cloth gap")
		var jacket_mesh: MeshInstance3D = model.torso.get_node("Jacket")
		var repair := false
		for surface in range(jacket_mesh.mesh.get_surface_count()):
			if jacket_mesh.mesh.surface_get_material(surface)==cloth:
				var vertices: PackedVector3Array = jacket_mesh.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
				for v in vertices:
					if v.z< -0.129 and absf(v.y-0.168)<0.006 and v.x< -0.025:
						repair = true
		check(repair,kind+" raised repair stitches integrated into jacket mesh")
		check(model.enemy_meshes.size()==(27 if kind=="special" else 25)+int(model.appearance_variant==2),kind+" damaged clothing preserves mesh node count")
	# Exercise actual face geometry and replicated alert state.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"expression-"+kind)
		var model = enemy.voxel_visual
		var remote := make_enemy(group,kind,"expression-"+kind)
		var mouth: MeshInstance3D = model.jaw.get_node("Jaw")
		check(model.jaw.get_parent()==model.head and model.enemy_meshes.has(mouth),"jaw is articulated and included in hit feedback: "+kind)
		model.apply_infected_pose("idle",0.25,0.0,1.0)
		var idle_angle: float = model.jaw.rotation.x
		var idle_head: Vector3 = model.head.rotation
		var chin: Vector3 = model.head.to_local(model.jaw.to_global(Vector3(0,-0.044,0.17)))
		model.apply_infected_pose("idle",0.25,0.0,1.0,false,"confirm")
		check(model.jaw.rotation.x>idle_angle+0.15 and model.head.rotation.distance_to(idle_head)>0.1,kind+" alert visibly raises head and opens mouth")
		model.apply_infected_pose("walk",0.25,0.0,1.0,false,"chase")
		var chase: float = model.jaw.rotation.x
		check(chase>idle_angle+0.1,kind+" chase sustains open mouth")
		var impact: float = 1.0-0.12/float(model.ATTACK_DURATION[kind])
		model.apply_infected_pose("attack",impact,0.0,1.0,false,"chase")
		var open_chin: Vector3 = model.head.to_local(model.jaw.to_global(Vector3(0,-0.044,0.17)))
		check(model.jaw.rotation.x>chase+0.2 and open_chin.y<chin.y-0.06,kind+" impact rotates actual jaw and lowers chin")
		model.apply_infected_pose("attack",1.0,0.0,1.0,false,"chase")
		check(model.jaw.rotation.x<0.10,kind+" attack recovery closes jaw")
		model.apply_infected_pose("hurt",0.18,0.0,1.0,true,"chase")
		check(absf(model.jaw.rotation.x-0.1)<0.001 and absf(lowest_mesh(model)-0.003)<0.008,kind+" collapse relaxes jaw and remains grounded")
		enemy.alert_state = "confirm"
		enemy.sprite.play("idle_south")
		enemy.sprite.set_frame_and_progress(0,0.0)
		Codec.apply_enemy_snapshot(remote,Codec.enemy_snapshot(enemy))
		model.apply_infected_pose("idle",0.0,0.0,1.0)
		model._physics_process(1.0)
		remote.voxel_visual._physics_process(1.0)
		check(remote.voxel_visual.lod_previous_alert=="confirm" and absf(remote.voxel_visual.jaw.rotation.x-model.jaw.rotation.x)<0.001,kind+" snapshot reproduces expression")
	# Runtime ambient motion must not change gameplay or the strike pose.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"ambient-"+kind)
		var model = enemy.voxel_visual
		var other := make_enemy(group,kind,"ambient-other-"+kind)
		var same := make_enemy(group,kind,"ambient-"+kind)
		check(model.ambient_seed==same.voxel_visual.ambient_seed and model.ambient_seed!=other.voxel_visual.ambient_seed,kind+" individual ambient rhythm is stable by id")
		model.apply_infected_pose("idle",0.0,0.0,1.0)
		var idle_hip: float = model.thighs[0].rotation.x
		model.apply_infected_pose("walk",0.0,0.0,1.0/60.0)
		check(model.gait_weight>0.0 and model.gait_weight<0.15 and absf(model.thighs[0].rotation.x-idle_hip)<0.025,kind+" first step ramps in without abrupt stride")
		var previous: float = model.gait_weight
		var monotonic := true
		var grounded := true
		for tick in range(18):
			model.apply_infected_pose("walk",float(tick)/18.0,0.0,1.0/60.0)
			monotonic = monotonic and model.gait_weight>=previous
			previous = model.gait_weight
			grounded = grounded and absf(lowest_mesh(model))<0.012
		check(monotonic and grounded and model.gait_weight==1.0,kind+" acceleration reaches full grounded stride")
		var stop_hip: float = model.thighs[0].rotation.x
		model.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
		check(model.gait_weight<1.0 and model.gait_weight>0.85 and absf(model.thighs[0].rotation.x-stop_hip)<0.15,kind+" stopping preserves smooth joint recovery")
		for tick in range(60):
			model.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
		check(model.gait_weight==0.0 and absf(model.thighs[0].rotation.x-idle_hip)<0.001,kind+" gait settles fully at idle")
		var min_pitch := INF
		var max_pitch := -INF
		var max_burst := 0.0
		var quiet := 0
		var step_delta := 0.0
		var previous_head: Vector3 = model.head.rotation
		var origin: Vector3 = enemy.global_position
		for tick in range(600):
			var clock := float(tick)/60.0
			model.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false,"idle",clock)
			var sample: Vector3 = model._ambient_pose(clock)
			min_pitch = minf(min_pitch,model.torso.rotation.x)
			max_pitch = maxf(max_pitch,model.torso.rotation.x)
			max_burst = maxf(max_burst,sample.z)
			quiet += int(sample.z<0.001)
			step_delta = maxf(step_delta,model.head.rotation.distance_to(previous_head))
			previous_head = model.head.rotation
		check(max_pitch-min_pitch>0.008 and max_pitch-min_pitch<0.06,kind+" independent breathing moves torso subtly")
		check(max_burst>0.9 and quiet>480 and step_delta<0.03,kind+" sparse smooth muscular twitches")
		check(enemy.global_position.is_equal_approx(origin),kind+" ambient animation never moves gameplay actor")
		var impact: float = 1.0-0.12/float(model.ATTACK_DURATION[kind])
		model.apply_infected_pose("attack",impact,0.0,1.0,false,"chase",0.0)
		var strike: Vector3 = model.torso.rotation
		var strike_head: Vector3 = model.head.rotation
		model.apply_infected_pose("attack",impact,0.0,1.0,false,"chase",6.0)
		check(model.torso.rotation.distance_to(strike)<0.001 and model.head.rotation.distance_to(strike_head)<0.001 and model.gait_weight==0.0,kind+" combat suppresses ambient motion")
		model.apply_infected_pose("hurt",0.2,0.0,1.0,true,"chase",6.0)
		var fallen: Vector3 = model.head.rotation
		model.apply_infected_pose("hurt",0.2,0.0,1.0,true,"chase",8.0)
		check(model.head.rotation.distance_to(fallen)<0.001 and absf(lowest_mesh(model)-0.003)<0.008,kind+" downed actor has no ambient twitch")
	# Grounded turns: measure actual sole positions, not just joint angles.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"pivot-"+kind)
		var model = enemy.voxel_visual
		enemy.position = Vector3(100,0,100)
		model.apply_infected_pose("idle",0.0,0.0,1.0)
		model._update_infected_contact(1.0,"idle",false)
		var origin: Vector3 = enemy.global_position
		var sole := Vector3(0,-model.SOLE_DEPTH,model.SOLE_CENTER)
		var target_yaw := PI*0.5
		if kind=="crawler":
			model._pivot_yaw("idle",target_yaw,1.0/60.0,false,0)
			check(not model.pivot_active,"crawler retains arm-supported turn")
			continue
		for target: float in [PI*0.5,-PI*0.5]:
			var max_drift := 0.0
			var max_lift := 0.0
			var max_yaw_step := 0.0
			var supporting_feet := {}
			var solved := true
			for tick in range(130):
				var before: float = model.body.rotation.y
				var yaw: float = model._pivot_yaw("idle",target,1.0/60.0,false,0)
				var active: bool = model.pivot_active
				var support: int = 1-model.pivot_foot
				model.apply_infected_pose("idle",0.0,yaw,1.0/60.0)
				model._update_infected_contact(1.0/60.0,"idle",false)
				max_yaw_step = maxf(max_yaw_step,absf(wrapf(model.body.rotation.y-before,-PI,PI)))
				if active:
					supporting_feet[support] = true
					var planted: Vector3 = model.feet[support].to_global(sole)
					var lifted: Vector3 = model.feet[1-support].to_global(sole)
					var anchor: Vector3 = model.pivot_anchors[support]
					max_drift = maxf(max_drift,Vector2(planted.x-anchor.x,planted.z-anchor.z).length())
					max_lift = maxf(max_lift,lifted.y)
					solved = solved and absf(planted.y)<0.006 and model.thighs[support].basis.determinant()>0.99
			check(absf(wrapf(model.body.rotation.y-target,-PI,PI))<0.01 and not model.pivot_active,kind+" pivot converges to requested yaw "+str(target))
			check(supporting_feet.size()==2 and max_lift>0.03 and solved,kind+" pivot alternates planted and lifted feet "+str(target))
			check(max_drift<0.025 and max_yaw_step<0.16,kind+" pivot limits planted sole sliding and rotation jumps "+str(target))
			print("PIVOT BENCHMARK ",JSON.stringify({"kind":kind,"yaw":target,"max_sole_drift_m":max_drift,"max_lift_m":max_lift,"max_yaw_step_rad":max_yaw_step}))
		check(enemy.global_position.is_equal_approx(origin),kind+" pivot never moves gameplay actor")
		model._pivot_yaw("idle",0.0,1.0/60.0,false,0)
		model._pivot_yaw("attack",0.0,1.0/60.0,false,0)
		check(not model.pivot_active and model.pivot_head_lead==0.0,kind+" attack cancels pivot")
		model._pivot_yaw("idle",0.0,1.0/60.0,false,0)
		model._pivot_yaw("idle",0.0,1.0/60.0,false,2)
		check(not model.pivot_active,kind+" offscreen LOD skips pivot solver")
		enemy.position.y = 0.8
		model._pivot_yaw("idle",0.0,1.0/60.0,false,0)
		check(not model.pivot_active,kind+" airborne turn skips planted feet")
	# Real geometry: flat approach, a discrete low step, and continuous slope.
	make_ground(group,Vector3(200,-0.10,0),Vector3(4,0.20,4))
	make_ground(group,Vector3(200,0.05,0.68),Vector3(2,0.10,1.0))
	await physics_frame
	await physics_frame
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"grade-"+kind)
		var model = enemy.voxel_visual
		enemy.position = Vector3(10,0,0)
		model.apply_infected_pose("walk",0.4,0.0,1.0)
		var neutral: Vector3 = model.torso.rotation
		model._sample_terrain_preview("walk",0.0,1.0,false,0)
		model.apply_infected_pose("walk",0.4,0.0,1.0)
		var downhill: float = model.torso.rotation.x
		check(model.terrain_preview_valid and model.terrain_grade.y< -0.20 and absf(model.terrain_step)<0.001,kind+" distinguishes downhill ramp from discrete ledge")
		model._sample_terrain_preview("walk",PI,1.0,false,0)
		model.apply_infected_pose("walk",0.4,PI,1.0)
		check(model.terrain_grade.y>0.20 and model.torso.rotation.x>neutral.x+0.012 and downhill<neutral.x-0.012,kind+" uphill and downhill produce opposite torso compensation")
		model._sample_terrain_preview("walk",PI*0.5,1.0,false,0)
		model.apply_infected_pose("walk",0.4,PI*0.5,1.0)
		check(absf(model.terrain_grade.x)>0.20 and absf(model.terrain_grade.y)<0.001 and absf(model.torso.rotation.z-neutral.z)>0.01,kind+" cross slope changes lateral balance")
		enemy.position = Vector3(200,0,0)
		model.filtered_velocity = Vector3(0,0,1.6)
		model._sample_terrain_preview("walk",0.0,1.0,false,0)
		check(model.terrain_preview_valid and absf(model.terrain_grade.length())<0.001 and absf(model.terrain_step-0.10)<0.002,kind+" sees upcoming step before reaching it")
		var max_gain := 0.0
		var ground_ok := true
		for tick in range(24):
			var phase := float(tick)/24.0
			model.terrain_step = 0.0
			model.apply_infected_pose("walk",phase,0.0,1.0)
			var baseline_angle: float = model.forearms[0].rotation.x if kind=="crawler" else model.shins[0].rotation.x
			model.terrain_step = 0.10
			model.apply_infected_pose("walk",phase,0.0,1.0)
			var angle: float = model.forearms[0].rotation.x if kind=="crawler" else model.shins[0].rotation.x
			max_gain = maxf(max_gain,absf(angle-baseline_angle))
			ground_ok = ground_ok and absf(lowest_mesh(model))<0.012
		check(max_gain>0.04 and ground_ok,kind+" anticipatory flexion increases without losing nominal ground support")
		model._sample_terrain_preview("walk",PI,1.0,false,0)
		check(model.terrain_step<0.001,kind+" does not anticipate step behind actor")
		model._sample_terrain_preview("walk",0.0,1.0,false,0)
		model._sample_terrain_preview("attack",0.0,1.0/60.0,false,0)
		check(model.terrain_step==0.0 and model.terrain_grade==Vector2.ZERO and not model.terrain_preview_valid,kind+" attack cancels slope anticipation")
		model._sample_terrain_preview("walk",0.0,1.0,false,0)
		model._sample_terrain_preview("walk",0.0,1.0/60.0,false,2)
		check(model.terrain_step==0.0 and not model.terrain_preview_valid,kind+" offscreen LOD skips preview")
		enemy.position.y = 0.8
		model._sample_terrain_preview("walk",0.0,1.0,false,0)
		check(model.terrain_step==0.0 and not model.terrain_preview_valid and enemy.position.is_equal_approx(Vector3(200,0.8,0)),kind+" airborne preview clears without moving actor")
	# The free tips follow springs while their attachment points stay fixed.
	for kind: String in kinds:
		var identifier := ""
		for i in range(30):
			identifier = "fabric-"+kind+"-"+str(i)
			if posmod(identifier.hash(),3)==2:
				break
		var enemy := make_enemy(group,kind,identifier)
		var model = enemy.voxel_visual
		model.apply_infected_pose("idle",0.0,0.0,1.0)
		check(model.cloth_flap.get_parent()==model.torso and model.hair_lock.get_parent()==model.head,kind+" loose pieces have independent attached pivots")
		var root_position: Vector3 = model.cloth_flap.position
		var hair_position: Vector3 = model.hair_lock.position
		var tip: Vector3 = model.torso.to_local(model.cloth_flap.to_global(Vector3(0,-0.09,0)))
		var hair_tip: Vector3 = model.head.to_local(model.hair_lock.to_global(Vector3(0,-0.14,0)))
		model.filtered_velocity = Vector3(0,0,4.0)
		model._update_fabric_motion("walk",1.0/60.0,false,0,Vector3.ZERO)
		check(model.cloth_angles.x>0.0 and model.cloth_angles.x<0.01,kind+" fabric acceleration is gradual")
		for tick in range(60):
			model._update_fabric_motion("walk",1.0/60.0,false,0,Vector3.ZERO)
		var moved_tip: Vector3 = model.torso.to_local(model.cloth_flap.to_global(Vector3(0,-0.09,0)))
		var moved_hair: Vector3 = model.head.to_local(model.hair_lock.to_global(Vector3(0,-0.14,0)))
		check(moved_tip.z<tip.z-0.004 and moved_hair.z<hair_tip.z-0.004 and model.cloth_flap.position==root_position and model.hair_lock.position==hair_position,kind+" free tips trail motion without detaching roots")
		model.filtered_velocity = Vector3.ZERO
		for tick in range(120):
			model._update_fabric_motion("idle",1.0/60.0,false,0,Vector3.ZERO)
		check(model.cloth_angles.length()<0.001 and model.hair_angles.length()<0.001,kind+" loose pieces settle after stopping")
		context.weather = 0
		check(model._ambient_wind()==Vector3.ZERO,kind+" calm weather has no artificial wind")
		context.weather = 1
		model.ambient_clock = 1.0
		var breeze: Vector3 = model._ambient_wind()
		for tick in range(60):
			model._update_fabric_motion("idle",1.0/60.0,false,0,breeze)
		check(breeze.length()>0.5 and model.cloth_angles.z>0.01,kind+" wind condition moves fabric at rest")
		model.body.rotation.y = PI
		for tick in range(60):
			model._update_fabric_motion("idle",1.0/60.0,false,0,breeze)
		check(model.cloth_angles.z< -0.01 and model.hair_angles.z< -0.005,kind+" world wind changes local response with heading")
		var origin: Vector3 = enemy.global_position
		model._update_fabric_motion("attack",1.0/60.0,false,0,breeze)
		check(model.cloth_angles==Vector3.ZERO and model.hair_angles==Vector3.ZERO,kind+" combat clears fabric springs")
		for tick in range(20):
			model._update_fabric_motion("idle",1.0/60.0,false,0,breeze)
		model._update_fabric_motion("idle",1.0/60.0,false,2,breeze)
		check(model.cloth_velocity==Vector3.ZERO and model.hair_velocity==Vector3.ZERO and model.cloth_flap.rotation==Vector3.ZERO,kind+" offscreen LOD clears fabric work")
		check(enemy.global_position.is_equal_approx(origin),kind+" fabric motion preserves gameplay position")
		context.weather = 0
	# Preserve momentum direction across a fall even when facing changes.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"directional-impact-"+kind)
		var model = enemy.voxel_visual
		var origin: Vector3 = enemy.global_position
		var directions := [Vector3.RIGHT,Vector3.LEFT,Vector3.BACK,Vector3.FORWARD]
		var directional_ok := true
		var grounded := true
		var recovery_ok := true
		var stable := true
		for direction: Vector3 in directions:
			model.apply_infected_pose("walk",0.0,0.0,1.0)
			model.filtered_velocity = direction*2.0
			model._capture_impact_travel("walk",false)
			model._capture_impact_travel("hurt",false)
			directional_ok = directional_ok and model.impact_direction.dot(direction)>0.999
			model.filtered_velocity = -direction*2.0
			for tick in range(18):
				model._capture_impact_travel("hurt",true)
				model.apply_infected_pose("hurt",0.2,float(tick)*0.08,1.0/60.0,true)
				grounded = grounded and absf(lowest_mesh(model)-0.003)<0.008
				stable = stable and model.impact_direction.dot(direction)>0.999
			var lying: Vector3 = model.pelvis.global_basis.y.normalized()
			directional_ok = directional_ok and lying.dot(direction)>0.995
			for tick in range(24):
				model._capture_impact_travel("idle",false)
				model.apply_infected_pose("idle",0.0,1.36,1.0/60.0,false)
			model._capture_impact_travel("idle",false)
			recovery_ok = recovery_ok and not model.impact_latched and model.impact_direction==Vector3.ZERO and model.collapse_progress==0.0
		check(directional_ok,kind+" four directional falls align with prior world momentum")
		check(grounded and stable,kind+" falls keep floor contact and latch direction")
		check(recovery_ok and enemy.global_position.is_equal_approx(origin),kind+" directional recovery clears history without root motion")
		model.filtered_velocity = Vector3.ZERO
		model._capture_impact_travel("idle",false)
		model._capture_impact_travel("hurt",true)
		model.apply_infected_pose("hurt",0.2,0.0,1.0,true)
		check(model.impact_direction==Vector3.ZERO and model.pelvis.rotation.z< -1.5,kind+" stationary impact keeps lateral fallback")
	# Getting up uses a distinct support phase and knee tuck within the
	# original recovery duration. Exercise real collision geometry.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"rise-"+kind)
		var model = enemy.voxel_visual
		enemy.position = Vector3(100,0,100)
		var origin: Vector3 = enemy.global_position
		var all_grounded := true
		var contact_frames := 0
		var near_floor_frames := 0
		var ordered := true
		var extended := true
		var lengths := true
		for direction: Vector3 in [Vector3.RIGHT,Vector3.LEFT,Vector3.BACK,Vector3.FORWARD]:
			model.impact_direction = direction
			model.apply_infected_pose("hurt",0.2,0.0,1.0,true)
			var support_peak := -1
			var knee_peak := -1
			var max_support := 0.0
			var max_knee := 0.0
			for tick in range(18):
				model.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
				model._update_infected_contact(1.0/60.0,"idle",false)
				if model.rise_support>max_support:
					max_support = model.rise_support
					support_peak = tick
				if model.rise_kneel>max_knee:
					max_knee = model.rise_kneel
					knee_peak = tick
				if model.rise_contact:
					contact_frames += 1
					var palm: Vector3 = model.hands[model.rise_hand].to_global(model.PALM_CENTER)
					near_floor_frames += int(absf(palm.y)<0.035)
				if model.collapse_progress>0.0:
					all_grounded = all_grounded and lowest_mesh(model)>= -0.007
				for i in range(2):
					lengths = lengths and absf(model.forearms[i].position.length()-0.18)<0.001 and absf(model.hands[i].position.length()-0.16)<0.001
			ordered = ordered and support_peak>=0 and knee_peak>support_peak and max_support>0.95 and max_knee>0.95
			extended = extended and model.collapse_progress<0.001 and model.rise_support<0.001 and model.rise_kneel<0.001
		check(ordered,kind+" recovery reaches with hand before peak knee tuck")
		check(extended and enemy.global_position.is_equal_approx(origin),kind+" recovery completes in existing eighteen ticks")
		check(all_grounded and lengths,kind+" recovery preserves floor clearance and arm lengths")
		check(contact_frames>=4 and near_floor_frames==contact_frames,kind+" reachable hand support approaches actual collision floor")
		print("RISE CONTACT ",JSON.stringify({"kind":kind,"contact_frames":contact_frames,"near_floor_frames":near_floor_frames}))
		model.apply_infected_pose("hurt",0.2,0.0,1.0,true)
		model.apply_infected_pose("idle",0.0,0.0,0.09)
		model.apply_infected_pose("attack",0.5,0.0,1.0/60.0)
		check(model.rise_support==0.0 and model.rise_kneel==0.0 and not model.rise_contact,kind+" attack interrupts recovery support")
		enemy.position.y = 0.8
		model.apply_infected_pose("hurt",0.2,0.0,1.0,true)
		model.apply_infected_pose("idle",0.0,0.0,0.09)
		model._update_infected_contact(1.0/60.0,"idle",false)
		check(not model.rise_contact,kind+" airborne recovery never plants hand")
	# Sequential spawn IDs must not produce a synchronized crowd.
	var bins := {}
	var old_bins := {}
	var signatures := {}
	var smooth_cycles := true
	var max_bucket := 0
	for enemy in horde:
		var model = enemy.voxel_visual
		var sample: float = fposmod(model._individual_gait_phase(0.25)+model.appearance_variant*0.117,1.0)
		var bucket := floori(sample*12.0)
		bins[bucket] = int(bins.get(bucket,0))+1
		max_bucket = maxi(max_bucket,bins[bucket])
		old_bins[floori(fposmod(0.25+model.appearance_variant*0.117,1.0)*12.0)] = true
		signatures[model.gait_signature] = true
		var total := 0.0
		var previous: float = model._individual_gait_phase(0.0)
		for tick in range(1,121):
			var next: float = model._individual_gait_phase(float(tick)/120.0)
			var step := fposmod(next-previous,1.0)
			total += step
			smooth_cycles = smooth_cycles and step>=0.82/120.0 and step<=1.18/120.0
			previous = next
		smooth_cycles = smooth_cycles and absf(total-1.0)<0.0001
	check(bins.size()==12 and signatures.size()==80 and max_bucket<=15,"80 sequential actors occupy all gait phase bins without bunching")
	check(smooth_cycles,"individual gait warp is continuous, monotonic and preserves one full stride cycle")
	print("GAIT DIVERSITY ",JSON.stringify({"actors":80,"old_phase_bins":old_bins.size(),"new_phase_bins":bins.size(),"largest_bucket":max_bucket,"unique_signatures":signatures.size()}))
	for kind: String in kinds:
		var original := make_enemy(group,kind,"gait-replica-"+kind)
		var remote := make_enemy(group,kind,"gait-replica-"+kind)
		original.position = Vector3(220,0,0)
		remote.position = original.position
		original.sprite.play("walk_south")
		original.sprite.set_frame_and_progress(2,0.4)
		Codec.apply_enemy_snapshot(remote,Codec.enemy_snapshot(original))
		original.voxel_visual._physics_process(1.0)
		remote.voxel_visual._physics_process(1.0)
		var a = original.voxel_visual
		var b = remote.voxel_visual
		check(a.gait_signature==b.gait_signature and a.thighs[0].rotation.is_equal_approx(b.thighs[0].rotation) and a.shoulders[0].rotation.is_equal_approx(b.shoulders[0].rotation),kind+" replicated identity reproduces individual gait")
		var raw_phase: float = (float(original.sprite.frame)+original.sprite.frame_progress)/float(original.sprite.sprite_frames.get_frame_count(original.sprite.animation))
		var before: float = a._individual_gait_phase(raw_phase)
		original.animate_actor("walk",Vector2.RIGHT,1.5)
		var changed_phase: float = (float(original.sprite.frame)+original.sprite.frame_progress)/float(original.sprite.sprite_frames.get_frame_count(original.sprite.animation))
		check(absf(wrapf(a._individual_gait_phase(changed_phase)-before,-0.5,0.5))<0.0001,kind+" facing change retains individualized stride phase")
		original.sprite.play("attack_south")
		original.attack_time = 0.12
		a._physics_process(1.0)
		var attack_arm: Vector3 = a.shoulders[0].rotation
		a.gait_signature = Vector3(0.8,0.9,0.1)
		a._physics_process(1.0)
		check(a.shoulders[0].rotation.distance_to(attack_arm)<0.001,kind+" gait variation does not shift strike phase")
	# Compare actual world-space sole drift on equal flat-floor trajectories.
	for kind: String in ["walker","runner","special"]:
		var enemy := make_enemy(group,kind,"stride-speed-"+kind)
		var model = enemy.voxel_visual
		var reference := 4.6 if kind=="runner" else 5.7 if kind=="special" else 1.05
		model.filtered_velocity = Vector3.BACK*reference*0.25
		model._update_stride_scale("walk",1.0,false)
		var slow: float = model.stride_scale
		model.filtered_velocity = Vector3.BACK*reference
		model._update_stride_scale("walk",1.0,false)
		check(absf(slow-0.5)<0.001 and absf(model.stride_scale-1.0)<0.001,kind+" stride amplitude adapts to measured speed")
		var averages: Array[float] = []
		var grounded := true
		for mode in range(2):
			var rig_actor := make_enemy(group,kind,"stride-drift-"+kind)
			var stride_rig = rig_actor.voxel_visual
			rig_actor.position = Vector3(80,0,100)
			stride_rig.adaptive_stride = mode==1
			stride_rig.stride_scale = 1.0
			var speed := reference*0.5
			var cycle_speed := speed/(0.48 if kind=="walker" else 0.90 if kind=="runner" else 0.75)
			var total := 0.0
			var samples := 0
			var previous: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
			for tick in range(180):
				rig_actor.position.z += speed/60.0
				stride_rig.apply_infected_pose("walk",fposmod(float(tick)*cycle_speed/60.0,1.0),0.0,1.0/60.0)
				stride_rig._update_infected_contact(1.0/60.0,"walk",false)
				for i in range(2):
					var sole: Vector3 = stride_rig.feet[i].to_global(Vector3(0,-stride_rig.SOLE_DEPTH,stride_rig.SOLE_CENTER))
					if tick>15 and absf(sole.y)<0.02 and absf(previous[i].y)<0.02:
						total += Vector2(sole.x-previous[i].x,sole.z-previous[i].z).length()
						samples += 1
					previous[i] = sole
					grounded = grounded and sole.y> -0.015
			averages.append(total/maxi(samples,1))
		print("STRIDE DRIFT ",JSON.stringify({"kind":kind,"before_m_per_tick":averages[0],"after_m_per_tick":averages[1]}))
		check(averages[1]<averages[0] and grounded,kind+" stronger anchor reduces measured planted sole drift")
		model._update_stride_scale("attack",1.0,true)
		check(not model.adaptive_stride and absf(model.stride_scale-1.0)<0.001,kind+" combat disables adaptive stride")
	# Compare identical terrain targets with and without impact compression.
	for kind: String in ["walker","runner","special"]:
		var enemy := make_enemy(group,kind,"weight-"+kind)
		var control := make_enemy(group,kind,"weight-"+kind)
		enemy.position = Vector3(100,0,100)
		control.position = enemy.position
		var loaded = enemy.voxel_visual
		var neutral = control.voxel_visual
		loaded.adaptive_stride = true
		neutral.adaptive_stride = true
		var min_balance := 1.0
		var max_balance := -1.0
		var min_shift := 1.0
		var max_shift := -1.0
		var max_drop := 0.0
		var max_sole_error := 0.0
		var grounded := true
		var lengths := true
		for tick in range(120):
			var phase := float(tick%60)/60.0
			loaded.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"idle",0.0)
			neutral.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"idle",0.0)
			neutral.landing_compression = 0.0
			loaded._update_infected_contact(1.0/60.0,"walk",false)
			neutral._update_infected_contact(1.0/60.0,"walk",false)
			min_balance = minf(min_balance,loaded.load_balance)
			max_balance = maxf(max_balance,loaded.load_balance)
			min_shift = minf(min_shift,loaded.torso.position.x)
			max_shift = maxf(max_shift,loaded.torso.position.x)
			max_drop = maxf(max_drop,(neutral.pelvis.position.y-loaded.pelvis.position.y)*loaded.scale.y)
			for i in range(2):
				var sole: Vector3 = loaded.feet[i].to_global(Vector3(0,-loaded.SOLE_DEPTH,loaded.SOLE_CENTER))
				var other_sole: Vector3 = neutral.feet[i].to_global(Vector3(0,-neutral.SOLE_DEPTH,neutral.SOLE_CENTER))
				max_sole_error = maxf(max_sole_error,sole.distance_to(other_sole))
				grounded = grounded and sole.y>= -0.015 and loaded.contact_valid[i]
				lengths = lengths and absf(loaded.shins[i].position.length()-0.24)<0.001 and absf(loaded.feet[i].position.length()-0.22)<0.001
		check(min_balance< -0.8 and max_balance>0.8 and min_shift< -0.008 and max_shift>0.008,kind+" torso transfers weight between stance legs")
		check(max_drop>0.010 and max_drop<0.050 and max_sole_error<0.002 and grounded and lengths,kind+" touchdown compresses pelvis without displacing sole targets")
		print("WEIGHT BENCHMARK ",JSON.stringify({"kind":kind,"max_drop_m":max_drop,"max_sole_error_m":max_sole_error,"torso_range_m":max_shift-min_shift}))
		loaded.apply_infected_pose("attack",0.5,0.0,1.0,false,"chase",0.0)
		check(loaded.landing_compression==0.0 and loaded.load_balance==0.0 and absf(loaded.torso.position.x)<0.001,kind+" combat clears stance loading")
		loaded.apply_infected_pose("walk",0.1,0.0,1.0,false,"idle",0.0)
		loaded.apply_infected_pose("hurt",0.2,0.0,1.0,true,"chase",0.0)
		check(loaded.landing_compression==0.0 and loaded.load_balance==0.0 and absf(lowest_mesh(loaded)-0.003)<0.008,kind+" collapse clears stance compression")
		check(enemy.position.is_equal_approx(Vector3(100,0,100)),kind+" weight transfer does not move physical actor")
	# Compare rolling boots with the flat-contact reference at the same phase.
	for kind: String in ["walker","runner","special"]:
		var enemy := make_enemy(group,kind,"ankle-roll-"+kind)
		var control := make_enemy(group,kind,"ankle-roll-"+kind)
		enemy.position = Vector3(100,0,100)
		control.position = enemy.position
		var rolling = enemy.voxel_visual
		var flat = control.voxel_visual
		rolling.adaptive_stride = true
		flat.adaptive_stride = true
		var heel_max := 0.0
		var toe_max := 0.0
		var edge_error := 0.0
		var lowest_boot := INF
		var samples := 0
		var lengths := true
		for tick in range(120):
			var phase := float(tick%60)/60.0
			rolling.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"idle",0.0)
			flat.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"idle",0.0)
			flat.foot_roll[0] = 0.0
			flat.foot_roll[1] = 0.0
			rolling._update_infected_contact(1.0/60.0,"walk",false)
			flat._update_infected_contact(1.0/60.0,"walk",false)
			for i in range(2):
				var foot: Node3D = rolling.feet[i]
				var angle := -asin(clampf(foot.global_basis.z.normalized().y,-1.0,1.0))
				heel_max = maxf(heel_max,-angle)
				toe_max = maxf(toe_max,angle)
				var rolling_boot: MeshInstance3D = foot.get_node("Boot")
				lowest_boot = minf(lowest_boot,(rolling_boot.global_transform*rolling_boot.mesh.get_aabb()).position.y)
				if absf(angle)>0.05:
					var sole_edge := Vector3(0,-rolling.SOLE_DEPTH,rolling.SOLE_CENTER+signf(angle)*0.12)
					edge_error = maxf(edge_error,foot.to_global(sole_edge).distance_to(flat.feet[i].to_global(sole_edge)))
					samples += 1
				lengths = lengths and absf(foot.position.length()-0.22)<0.001
		check(heel_max>0.06 and toe_max>0.10 and samples>10,kind+" actual ankle alternates heel strike and toe push")
		check(lowest_boot>= -0.012 and edge_error<0.006 and lengths,kind+" rolling boot retains support edge and limb length")
		var start_angle: float = rolling._foot_roll_angle(0.0,0.6)
		check(absf(rolling._foot_roll_angle(1.0,0.6)-start_angle)<0.00001 and absf(rolling._foot_roll_angle(0.3,0.6))<0.0001,kind+" roll cycle closes smoothly with flat midstance")
		print("ANKLE BENCHMARK ",JSON.stringify({"kind":kind,"heel_degrees":rad_to_deg(heel_max),"toe_degrees":rad_to_deg(toe_max),"edge_error_m":edge_error,"lowest_boot_m":lowest_boot,"samples":samples}))
		rolling.apply_infected_pose("attack",0.5,0.0,1.0,false,"chase",0.0)
		check(rolling.foot_roll==[0.0,0.0] and enemy.position.is_equal_approx(Vector3(100,0,100)),kind+" attack cancels ankle roll without moving actor")
	# Lumbar articulation must leave leg IK independent of chest motion.
	for kind: String in ["walker","runner","special","crawler"]:
		var enemy := make_enemy(group,kind,"lumbar-"+kind)
		enemy.position = Vector3(100,0,100)
		var spine_rig = enemy.voxel_visual
		spine_rig.adaptive_stride = kind!="crawler"
		var mesh_count: int = spine_rig.enemy_meshes.size()
		var crawler_reference: Node3D
		var crawler_floor_delta := 0.0
		var crawler_min_floor := INF
		if kind=="crawler":
			var reference_actor := make_enemy(group,kind,"lumbar-"+kind)
			reference_actor.position = enemy.position
			crawler_reference = reference_actor.voxel_visual
			# Reconstruct the original hierarchy for the unchanged crawler.
			var reference_hips: Node3D = crawler_reference.waist.get_node("BeltAndHips")
			reference_hips.reparent(crawler_reference.pelvis,false)
			reference_hips.position += crawler_reference.waist.position
			crawler_reference.torso.reparent(crawler_reference.pelvis,false)
			crawler_reference.torso.position += crawler_reference.waist.position
		check(spine_rig.waist.get_parent()==spine_rig.pelvis and spine_rig.torso.get_parent()==spine_rig.waist and spine_rig.waist.has_node("BeltAndHips") and spine_rig.thighs[0].get_parent()==spine_rig.pelvis,kind+" separate lumbar chest and leg hierarchy")
		var min_waist := 0.0
		var max_waist := 0.0
		var counter_samples := 0
		var max_shoulder := 0.0
		var min_shoulder := 0.0
		var max_sole_change := 0.0
		var valid := true
		for tick in range(120):
			var phase := float(tick%60)/60.0
			spine_rig.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"chase",0.0)
			spine_rig._update_infected_contact(1.0/60.0,"walk",false)
			var angle: float = spine_rig.waist.rotation.y
			min_waist = minf(min_waist,angle)
			max_waist = maxf(max_waist,angle)
			counter_samples += int(absf(angle)>0.025 and angle*spine_rig.torso.rotation.y<0.0)
			var offset: float = spine_rig.shoulders[0].position.z-spine_rig.shoulder_rest[0].z
			max_shoulder = maxf(max_shoulder,offset)
			min_shoulder = minf(min_shoulder,offset)
			var sole_before: Vector3 = spine_rig.feet[0].to_global(Vector3(0,-spine_rig.SOLE_DEPTH,spine_rig.SOLE_CENTER))
			var saved: Vector3 = spine_rig.waist.rotation
			spine_rig.waist.rotation = Vector3.ZERO
			max_sole_change = maxf(max_sole_change,sole_before.distance_to(spine_rig.feet[0].to_global(Vector3(0,-spine_rig.SOLE_DEPTH,spine_rig.SOLE_CENTER))))
			spine_rig.waist.rotation = saved
			if kind=="crawler":
				crawler_reference.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"chase",0.0)
				crawler_reference._update_infected_contact(1.0/60.0,"walk",false)
				crawler_floor_delta = maxf(crawler_floor_delta,absf(lowest_mesh(spine_rig)-lowest_mesh(crawler_reference)))
				crawler_min_floor = minf(crawler_min_floor,lowest_mesh(spine_rig))
				valid = valid and spine_rig.palm_valid.has(true) and crawler_floor_delta<0.001 and crawler_min_floor>= -0.005
			else:
				valid = valid and lowest_mesh(spine_rig)>= -0.015
			valid = valid and absf(spine_rig.forearms[0].position.length()-0.18)<0.001
		if kind!="crawler":
			check(min_waist< -0.025 and max_waist>0.025 and counter_samples>20,kind+" lumbar rotation alternates with chest counterrotation")
			check(min_shoulder< -0.005 and max_shoulder>0.005 and max_shoulder-min_shoulder<0.032,kind+" shoulder girdle travels independently within bounds")
		else:
			check(min_waist==0.0 and max_waist==0.0 and min_shoulder==0.0 and max_shoulder==0.0,"crawler retains palm-supported spine")
			print("CRAWLER REFERENCE ",JSON.stringify({"lowest_m":crawler_min_floor,"max_floor_difference_m":crawler_floor_delta}))
		check(max_sole_change<0.0001 and valid and spine_rig.enemy_meshes.size()==mesh_count,kind+" spine layer preserves foot targets and mesh budget")
		print("SPINE BENCHMARK ",JSON.stringify({"kind":kind,"waist_range_deg":rad_to_deg(max_waist-min_waist),"opposed_samples":counter_samples,"shoulder_travel_m":max_shoulder-min_shoulder,"sole_change_m":max_sole_change}))
		spine_rig.apply_infected_pose("attack",0.5,0.0,1.0,false,"chase",0.0)
		check(spine_rig.waist.rotation==Vector3.ZERO and spine_rig.shoulders[0].position==spine_rig.shoulder_rest[0] and enemy.position.is_equal_approx(Vector3(100,0,100)),kind+" combat resets extra spine layer without root motion")
	# Sample three different looks and a moving root; both the loaded and
	# unloaded glove must remain above the flat support plane.
	for variant in range(3):
		var identifier := ""
		for candidate in range(30):
			identifier = "crawler-clearance-"+str(candidate)
			if posmod(identifier.hash(),3)==variant:
				break
		var enemy := make_enemy(group,"crawler",identifier)
		enemy.position = Vector3(100+variant,0,100)
		var crawl_rig = enemy.voxel_visual
		var origin: Vector3 = enemy.position
		var min_glove := INF
		var min_body := INF
		var maximum_reach_error := 0.0
		var support_frames := 0
		var swing_frames := 0
		var max_root_error := 0.0
		var min_twist := 0.0
		var max_twist := 0.0
		var min_drag: Array[float] = [1.0,1.0]
		var max_drag: Array[float] = [0.0,0.0]
		var load_matches := 0
		var load_samples := 0
		var min_torso_x := 0.0
		var max_torso_x := 0.0
		for tick in range(180):
			var expected := origin+Vector3(0,0,float(tick)*0.012)
			enemy.position = expected
			var phase := float(tick%60)/60.0
			crawl_rig.apply_infected_pose("walk",phase,0.0,1.0/60.0,false,"chase",float(tick)/60.0)
			crawl_rig._update_infected_contact(1.0/60.0,"walk",false)
			min_body = minf(min_body,lowest_mesh(crawl_rig))
			min_twist = minf(min_twist,crawl_rig.crawl_twist)
			max_twist = maxf(max_twist,crawl_rig.crawl_twist)
			min_torso_x = minf(min_torso_x,crawl_rig.torso.position.x)
			max_torso_x = maxf(max_torso_x,crawl_rig.torso.position.x)
			var support_difference: float = crawl_rig.palm_support[1]-crawl_rig.palm_support[0]
			if absf(support_difference)>0.8:
				load_samples += 1
				load_matches += int(support_difference*crawl_rig.crawl_load>0.2)
			for i in range(2):
				min_drag[i] = minf(min_drag[i],crawl_rig.crawl_drag[i])
				max_drag[i] = maxf(max_drag[i],crawl_rig.crawl_drag[i])
				var glove_mesh: MeshInstance3D = crawl_rig.hands[i].get_node("Glove")
				var bottom := (glove_mesh.global_transform*glove_mesh.mesh.get_aabb()).position.y
				min_glove = minf(min_glove,bottom)
				if crawl_rig.palm_support[i]>0.95 and absf(bottom)<0.025:
					support_frames += 1
				if crawl_rig.palm_support[i]<0.05 and bottom>= -0.002:
					swing_frames += 1
				var upper_error: float = absf(crawl_rig.shoulders[i].global_position.distance_to(crawl_rig.forearms[i].global_position)-0.18*crawl_rig.scale.y)
				var lower_error: float = absf(crawl_rig.forearms[i].global_position.distance_to(crawl_rig.hands[i].global_position)-0.16*crawl_rig.scale.y)
				maximum_reach_error = maxf(maximum_reach_error,maxf(upper_error,lower_error))
			max_root_error = maxf(max_root_error,enemy.position.distance_to(expected))
		check(min_glove>= -0.005 and min_body>= -0.005,"crawler moving variant "+str(variant)+" avoids flat floor penetration")
		check(support_frames>30 and swing_frames>30,"crawler variant "+str(variant)+" retains alternating hand support")
		check(maximum_reach_error<0.001 and max_root_error<0.0001,"crawler variant "+str(variant)+" preserves limb lengths and physical path")
		print("CRAWL CLEARANCE ",JSON.stringify({"variant":variant,"min_glove_m":min_glove,"min_body_m":min_body,"support_frames":support_frames,"swing_frames":swing_frames}))
		check(min_twist< -0.025 and max_twist>0.025 and max_twist-min_twist<=0.111,"crawler variant "+str(variant)+" alternates bounded longitudinal hip roll")
		check(load_samples>100 and float(load_matches)/maxi(load_samples,1)>0.75 and min_torso_x< -0.008 and max_torso_x>0.008,"crawler variant "+str(variant)+" shifts toward loaded arm")
		check(min_drag[0]<0.15 and min_drag[1]<0.15 and max_drag[0]>0.85 and max_drag[1]>0.85,"crawler variant "+str(variant)+" both trailing legs alternate flexion and extension")
		print("CRAWL MOTION ",JSON.stringify({"variant":variant,"hip_roll_range_deg":rad_to_deg(max_twist-min_twist),"torso_travel_m":max_torso_x-min_torso_x,"load_matches":load_matches,"load_samples":load_samples}))
		crawl_rig.apply_infected_pose("attack",0.5,0.0,1.0,false,"chase",0.0)
		check(crawl_rig.crawl_load==0.0 and crawl_rig.crawl_twist==0.0 and crawl_rig.crawl_drag==[0.0,0.0],"crawler variant "+str(variant)+" attack clears extra crawl layers")
	# Articulated digits share a hinge per hand, independent of arm length.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"digits-"+kind)
		var hand_rig = enemy.voxel_visual
		enemy.position = Vector3(100,0,100)
		var origin: Vector3 = enemy.position
		hand_rig.apply_infected_pose("idle",0.0,0.0,1.0)
		var rest_curl: float = hand_rig.finger_curl[0]
		var pivot: Node3D = hand_rig.finger_pivots[0]
		var root_position: Vector3 = pivot.position
		var tip := Vector3(0,-0.052,0)
		check(pivot.get_parent()==hand_rig.hands[0] and hand_rig.finger_meshes[0].get_parent()==pivot and hand_rig.enemy_meshes.has(hand_rig.finger_meshes[0]),kind+" articulated digit geometry included in hit feedback")
		hand_rig.apply_infected_pose("attack",0.40,0.0,1.0)
		var open_angle: float = pivot.rotation.x
		var open_tip: Vector3 = pivot.transform*tip
		hand_rig.apply_infected_pose("attack",1.0,0.0,1.0)
		var close_angle: float = pivot.rotation.x
		var closed_tip: Vector3 = pivot.transform*tip
		check(open_angle<0.08 and close_angle>0.62 and open_tip.distance_to(closed_tip)>0.025 and pivot.position==root_position,kind+" fingers open for reach and close through follow-through")
		hand_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
		check(absf(pivot.rotation.x-rest_curl)<absf(close_angle-rest_curl) and absf(pivot.rotation.x-rest_curl)>0.01,kind+" finger recovery is gradual")
		for tick in range(60):
			hand_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
		check(absf(pivot.rotation.x-rest_curl)<0.001 and enemy.position.is_equal_approx(origin),kind+" digit articulation settles without gameplay displacement")
		print("FINGER BENCHMARK ",JSON.stringify({"kind":kind,"open_degrees":rad_to_deg(open_angle),"closed_degrees":rad_to_deg(close_angle),"tip_travel_m":open_tip.distance_to(closed_tip)}))
		if kind=="crawler":
			var digit_floor := INF
			var planted_max := 0.0
			var swing_max := 0.0
			for tick in range(180):
				hand_rig.apply_infected_pose("walk",float(tick%60)/60.0,0.0,1.0/60.0,false,"chase",float(tick)/60.0)
				hand_rig._update_infected_contact(1.0/60.0,"walk",false)
				for i in range(2):
					var part: MeshInstance3D = hand_rig.finger_meshes[i]
					digit_floor = minf(digit_floor,(part.global_transform*part.mesh.get_aabb()).position.y)
					if tick>20 and hand_rig.palm_support[i]>0.95:
						planted_max = maxf(planted_max,hand_rig.finger_curl[i])
					if tick>20 and hand_rig.palm_support[i]<0.05:
						swing_max = maxf(swing_max,hand_rig.finger_curl[i])
			check(digit_floor>= -0.005 and swing_max>0.20 and planted_max<0.16,"crawler fingers open during support and clear floor throughout cycle")
			print("DIGIT CLEARANCE ",JSON.stringify({"min_m":digit_floor,"support_max_deg":rad_to_deg(planted_max),"swing_max_deg":rad_to_deg(swing_max)}))
	# Heading anticipation uses replicated data only; no extra perception ray.
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"cervical-"+kind)
		var neck_replica := make_enemy(group,kind,"cervical-"+kind)
		var neck_rig = enemy.voxel_visual
		var remote_rig = neck_replica.voxel_visual
		enemy.position = Vector3(100,0,100)
		neck_replica.position = enemy.position
		var origin: Vector3 = enemy.position
		check(neck_rig.head.get_parent()==neck_rig.neck_pivot and neck_rig.neck_pivot.get_parent()==neck_rig.torso,kind+" cervical pivot carries existing head")
		enemy.alert_state = "confirm"
		enemy.aim_direction = Vector3.RIGHT
		Codec.apply_enemy_snapshot(neck_replica,Codec.enemy_snapshot(enemy))
		neck_rig.look_direction = enemy.aim_direction
		remote_rig.look_direction = neck_replica.aim_direction
		neck_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false,"confirm",0.0)
		var first_turn: float = neck_rig.neck_angles.y
		var max_turn := 0.0
		for tick in range(60):
			neck_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false,"confirm",0.0)
			remote_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false,"confirm",0.0)
			max_turn = maxf(max_turn,neck_rig.neck_angles.y)
		check(first_turn>0.0 and first_turn<0.025 and max_turn>0.12 and max_turn<0.33,kind+" neck gradually anticipates heading to right")
		check(neck_rig.neck_angles.distance_to(remote_rig.neck_angles)<0.0001,kind+" replicated heading yields matching cervical pose")
		neck_rig.look_direction = Vector3.LEFT
		for tick in range(60):
			neck_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false,"confirm",0.0)
		check(neck_rig.neck_angles.y< -0.12 and neck_rig.neck_angles.y> -0.33,kind+" leftward heading reverses cervical rotation")
		neck_rig.look_direction = Vector3.ZERO
		var scan_min := 0.0
		var scan_max := 0.0
		var max_step := 0.0
		var previous_angle: Vector3 = neck_rig.neck_angles
		for tick in range(720):
			neck_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0,false,"idle",float(tick)/60.0)
			if tick>60:
				scan_min = minf(scan_min,neck_rig.neck_angles.y)
				scan_max = maxf(scan_max,neck_rig.neck_angles.y)
				max_step = maxf(max_step,neck_rig.neck_angles.distance_to(previous_angle))
			previous_angle = neck_rig.neck_angles
		check(scan_min< -0.035 and scan_max>0.035 and max_step<0.015,kind+" idle inspection scans both ways without abrupt rotation")
		neck_rig.apply_infected_pose("attack",0.5,0.0,1.0,false,"chase",0.0)
		check(neck_rig.neck_angles==Vector3.ZERO and neck_rig.neck_velocity==Vector3.ZERO and enemy.position.is_equal_approx(origin),kind+" combat clears inspection without root motion")
		print("CERVICAL BENCHMARK ",JSON.stringify({"kind":kind,"heading_peak_deg":rad_to_deg(max_turn),"scan_range_deg":rad_to_deg(scan_max-scan_min),"max_scan_step_deg":rad_to_deg(max_step)}))
	# The skin-colored upper lid actually covers the pale eye geometry.
	var idle_lids := {}
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"eyelids-"+kind)
		var other := make_enemy(group,kind,"eyelids-other-"+kind)
		var lid_rig = enemy.voxel_visual
		var other_lid_rig = other.voxel_visual
		lid_rig.apply_infected_pose("idle",0.0,0.0,1.0)
		var idle_closure: float = (lid_rig.eyelid_closure[0]+lid_rig.eyelid_closure[1])*0.5
		idle_lids[kind] = idle_closure
		lid_rig.apply_infected_pose("idle",0.0,0.0,1.0,false,"confirm")
		check(lid_rig.eyelid_closure[0]<idle_closure and lid_rig.eyelid_closure[1]<idle_closure,kind+" confirm widens eyes")
		lid_rig.apply_infected_pose("idle",0.0,0.0,1.0,false,"chase")
		check(lid_rig.eyelid_closure[0]>idle_closure and lid_rig.eyelid_closure[1]>idle_closure,kind+" chase narrows eyes")
		var blink_times: Array[float] = []
		var was_closed := false
		var peak := 0.0
		var covers_both := false
		var distinct_samples := 0
		var anchored_lids := true
		for tick in range(2160):
			var clock := float(tick)/60.0
			lid_rig._update_eyelids("idle","idle",clock,1.0/60.0,false,0.0,0.0,0.0)
			var fully_closed: bool = minf(lid_rig.eyelid_closure[0],lid_rig.eyelid_closure[1])>0.90
			if fully_closed and not was_closed:
				blink_times.append(clock)
			was_closed = fully_closed
			peak = maxf(peak,minf(lid_rig.eyelid_closure[0],lid_rig.eyelid_closure[1]))
			distinct_samples += int(absf(lid_rig._blink_amount(clock)-other_lid_rig._blink_amount(clock))>0.1)
			var covered := true
			for i in range(2):
				var lid_mesh: MeshInstance3D = lid_rig.eyelids[i]
				var hinge := lid_mesh.get_parent() as Node3D
				var extent: AABB = hinge.transform*lid_mesh.transform*lid_mesh.mesh.get_aabb()
				var eye_center := 0.185 if i==0 else 0.175
				covered = covered and extent.position.y<=eye_center-0.0125 and extent.end.y>=eye_center+0.0125 and extent.end.z>0.164
				anchored_lids = anchored_lids and absf(extent.end.y-(eye_center+0.014))<0.0001 and lid_rig.enemy_meshes.has(lid_mesh)
			covers_both = covers_both or covered
		var shortest := INF
		var longest := 0.0
		for i in range(1,blink_times.size()):
			var spacing := blink_times[i]-blink_times[i-1]
			shortest = minf(shortest,spacing)
			longest = maxf(longest,spacing)
		check(blink_times.size()>=4 and longest-shortest>0.5 and distinct_samples>20,kind+" blink timing varies by window and identity")
		check(peak>0.94 and covers_both and anchored_lids,kind+" upper eyelids cover both eyes without moving roots")
		lid_rig._update_eyelids("hurt","chase",0.0,1.0,true,0.0,0.0,1.0)
		check(minf(lid_rig.eyelid_closure[0],lid_rig.eyelid_closure[1])>0.89,kind+" downed pose closes eyelids")
		print("BLINK BENCHMARK ",JSON.stringify({"kind":kind,"blinks_36s":blink_times.size(),"shortest_s":shortest,"longest_s":longest,"peak_closure":peak,"idle_closure":idle_closure}))
	check(idle_lids.runner<idle_lids.walker and idle_lids.walker<idle_lids.crawler and idle_lids.crawler<idle_lids.special,"species have distinct resting eye apertures")
	# Validate actual facial geometry and the attack-driven expression layer.
	var expression_peaks := {}
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"facial-"+kind)
		var face_rig = enemy.voxel_visual
		enemy.position = Vector3(100,0,100)
		var origin: Vector3 = enemy.position
		face_rig.apply_infected_pose("idle",0.0,0.0,1.0,false,"confirm")
		var raised_y: float = face_rig.brows[0].position.y
		var raised_rotation: float = face_rig.brows[0].rotation.z
		check(raised_y>face_rig.brow_rest[0].y and raised_rotation>0.04,kind+" confirmation raises inner eyebrow")
		var peak_phase: float = 1.0-0.12/face_rig.ATTACK_DURATION[kind]-0.06
		face_rig.apply_infected_pose("attack",peak_phase,0.0,1.0,false,"chase")
		var max_brow: float = maxf(absf(face_rig.brows[0].rotation.z),absf(face_rig.brows[1].rotation.z))
		var min_brow: float = minf(absf(face_rig.brows[0].rotation.z),absf(face_rig.brows[1].rotation.z))
		expression_peaks[kind] = max_brow
		var inner_left: Vector3 = face_rig.brows[0].transform*Vector3(0.03,0,0)
		var outer_left: Vector3 = face_rig.brows[0].transform*Vector3(-0.03,0,0)
		check(max_brow>0.14 and max_brow<=0.231 and max_brow-min_brow>0.03 and inner_left.y<outer_left.y,kind+" strike produces asymmetric inward brow contraction")
		var cheek_max := 0.0
		var cheek_ok := true
		for i in range(2):
			var cheek_offset: Vector3 = face_rig.cheeks[i].position-face_rig.cheek_rest[i]
			cheek_max = maxf(cheek_max,cheek_offset.length())
			var mesh_part: MeshInstance3D = face_rig.cheeks[i].get_node("Cheek")
			var brow_part: MeshInstance3D = face_rig.brows[i].get_node("Brow")
			var extent: AABB = face_rig.cheeks[i].transform*mesh_part.transform*mesh_part.mesh.get_aabb()
			cheek_ok = cheek_ok and cheek_offset.y>0.002 and cheek_offset.length()<0.008 and extent.end.z<0.164 and face_rig.enemy_meshes.has(mesh_part) and face_rig.enemy_meshes.has(brow_part)
		check(cheek_ok,kind+" cheek volumes contract without covering eyes and remain in hit feedback")
		var tension_before: float = face_rig.face_tension[0]
		face_rig.apply_infected_pose("idle",0.0,0.0,1.0/60.0)
		check(face_rig.face_tension[0]<tension_before and face_rig.face_tension[0]>0.15,kind+" expression relaxes gradually")
		face_rig.apply_infected_pose("hurt",0.2,0.0,1.0,true)
		check(absf(face_rig.face_tension[0])<0.001 and face_rig.brows[0].position.distance_to(face_rig.brow_rest[0])<0.001 and enemy.position.is_equal_approx(origin) and absf(lowest_mesh(face_rig)-0.003)<0.008,kind+" downed face relaxes without root displacement")
		print("FACIAL BENCHMARK ",JSON.stringify({"kind":kind,"brow_peak_deg":rad_to_deg(max_brow),"asymmetry_deg":rad_to_deg(max_brow-min_brow),"cheek_displacement_m":cheek_max}))
	check(expression_peaks.crawler<expression_peaks.walker and expression_peaks.walker<expression_peaks.runner and expression_peaks.runner<expression_peaks.special,"species have distinct attack expression intensities")
	# Exercise real camera transitions rather than only calling the pose helper.
	test_actor.active = true
	test_actor.knockdown_time = 0.0
	test_actor.sprite.play("idle_south")
	test_actor.alert_state = "idle"
	test_actor.position = far
	for tick in range(90):
		test_rig._physics_process(1.0/60.0)
	var frozen_details: int = test_rig.detail_pose_updates
	var frozen_lids: Array = test_rig.eyelid_closure.duplicate()
	var frozen_face: Array = test_rig.face_tension.duplicate()
	var frozen_fingers: Array = test_rig.finger_curl.duplicate()
	for tick in range(360):
		test_rig._physics_process(1.0/60.0)
	check(test_rig.animation_lod==2 and test_rig.detail_pose_updates==frozen_details and test_rig.eyelid_closure==frozen_lids and test_rig.face_tension==frozen_face and test_rig.finger_curl==frozen_fingers and test_rig.neck_angles==Vector3.ZERO,"offscreen idle holds settled details without blink or neck updates")
	test_actor.alert_state = "chase"
	test_rig._physics_process(1.0/60.0)
	check(test_rig.detail_pose_updates==frozen_details+1 and test_rig.face_tension[0]>frozen_face[0],"offscreen alert forces immediate facial refresh")
	test_actor.sprite.play("attack_south")
	test_actor.attack_time = 0.7
	var attack_detail_start: int = test_rig.detail_pose_updates
	test_rig._physics_process(1.0/60.0)
	var attack_curl_min := 1.0
	var attack_curl_max := 0.0
	for tick in range(48):
		test_actor.attack_time = maxf(0.0,0.7-float(tick)/60.0)
		test_rig._physics_process(1.0/60.0)
		attack_curl_min = minf(attack_curl_min,test_rig.finger_curl[0])
		attack_curl_max = maxf(attack_curl_max,test_rig.finger_curl[0])
	check(test_rig.detail_pose_updates>=attack_detail_start+12 and attack_curl_max>0.5 and attack_curl_min<0.1,"offscreen combat still evaluates detailed poses at body rate")
	test_actor.sprite.play("idle_south")
	test_actor.alert_state = "idle"
	test_rig._physics_process(1.0/60.0)
	var reentry_start: int = test_rig.detail_pose_updates
	test_actor.position = middle
	test_rig._physics_process(1.0/60.0)
	check(test_rig.animation_lod==0 and test_rig.detail_pose_updates==reentry_start+1,"camera reentry refreshes fine joints on first tick")
	for tick in range(60):
		test_rig._physics_process(1.0/60.0)
	check(test_rig.detail_pose_updates==reentry_start+61,"visible details update every physics tick after reentry")
	# Compare cached full and coarse geometry: material identity, bounds,
	# unchanged near meshes, and the actual number of indexed triangles.
	var full_triangles := 0
	var coarse_triangles := 0
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"geometry-"+kind)
		var twin := make_enemy(group,kind,"geometry-"+kind)
		var geometry_rig = enemy.voxel_visual
		var twin_rig = twin.voxel_visual
		var full_count := 0
		var low_count := 0
		var same_bounds := true
		var same_materials := true
		var shared := true
		geometry_rig._set_geometry_lod(true)
		twin_rig._set_geometry_lod(true)
		for i in range(geometry_rig.enemy_meshes.size()):
			var original: ArrayMesh = geometry_rig.full_detail_meshes[i]
			var reduced: ArrayMesh = geometry_rig.enemy_meshes[i].mesh
			same_bounds = same_bounds and original.get_aabb().position.distance_to(reduced.get_aabb().position)<0.00001 and original.get_aabb().size.distance_to(reduced.get_aabb().size)<0.00001
			same_materials = same_materials and original.get_surface_count()==reduced.get_surface_count()
			shared = shared and reduced==twin_rig.enemy_meshes[i].mesh
			for surface in range(original.get_surface_count()):
				full_count += int(original.surface_get_array_index_len(surface)/3)
				low_count += int(reduced.surface_get_array_index_len(surface)/3)
				same_materials = same_materials and original.surface_get_material(surface)==reduced.surface_get_material(surface)
		check(same_bounds and same_materials and low_count<full_count*0.35,kind+" coarse geometry reduces triangles with unchanged bounds and materials")
		check(shared,kind+" identical infected share coarse meshes")
		geometry_rig._set_geometry_lod(false)
		var restored := true
		for i in range(geometry_rig.enemy_meshes.size()):
			restored = restored and geometry_rig.enemy_meshes[i].mesh==geometry_rig.full_detail_meshes[i]
		check(restored,kind+" full detail restores exact source mesh references")
		full_triangles += full_count
		coarse_triangles += low_count
		print("GEOMETRY BENCHMARK ",JSON.stringify({"kind":kind,"full_triangles":full_count,"coarse_triangles":low_count}))
	var texture_bytes := 0
	var rgb_bytes := 0
	var format_ok := true
	for region: String in test_rig.WEAR_REGIONS:
		for variant in range(3):
			var mat: StandardMaterial3D = test_rig.materials[test_rig._wear_key(region,variant)]
			var rough_map: Image = mat.roughness_texture.get_image()
			format_ok = format_ok and rough_map.get_format()==Image.FORMAT_R8 and rough_map.has_mipmaps() and mat.roughness_texture_channel==BaseMaterial3D.TEXTURE_CHANNEL_RED
			texture_bytes += rough_map.get_data().size()
			rough_map.convert(Image.FORMAT_RGB8)
			rgb_bytes += rough_map.get_data().size()
	check(format_ok and rgb_bytes==texture_bytes*3,"roughness maps retain red channel and mipmaps using one third of RGB bytes")
	print("GEOMETRY TOTAL ",JSON.stringify({"full_triangles":full_triangles,"coarse_triangles":coarse_triangles,"roughness_bytes":texture_bytes,"rgb_bytes":rgb_bytes}))
	var geometry_reentry: bool = not test_rig.coarse_detail_active
	test_actor.position = far
	test_rig._physics_process(1.0/60.0)
	geometry_reentry = geometry_reentry and test_rig.coarse_detail_active
	test_actor.position = medium
	test_rig._physics_process(1.0/60.0)
	geometry_reentry = geometry_reentry and not test_rig.coarse_detail_active and test_rig.animation_lod==1
	test_actor.position = middle
	test_rig._physics_process(1.0/60.0)
	check(geometry_reentry and test_rig.animation_lod==0 and not test_rig.coarse_detail_active,"camera guard band restores original geometry immediately")
	# Native shadow proxies must preserve the exact ordered triangle vertices
	# of each coarse source, not just its envelope or triangle count.
	var shadow_total_vertices := 0
	var source_total_vertices := 0
	for kind: String in kinds:
		var enemy := make_enemy(group,kind,"shadow-"+kind)
		var twin := make_enemy(group,kind,"shadow-"+kind)
		var shadow_rig = enemy.voxel_visual
		var shadow_twin = twin.voxel_visual
		var exact := true
		var compact := true
		var shared := true
		var source_vertices := 0
		var shadow_vertices := 0
		var original_modes: Array[int] = []
		for part: MeshInstance3D in shadow_rig.enemy_meshes:
			original_modes.append(part.cast_shadow)
		shadow_rig._set_geometry_lod(true)
		shadow_twin._set_geometry_lod(true)
		for i in range(shadow_rig.enemy_meshes.size()):
			var mesh_part: MeshInstance3D = shadow_rig.enemy_meshes[i]
			var reduced: ArrayMesh = mesh_part.mesh
			var proxy: ArrayMesh = reduced.shadow_mesh
			shared = shared and proxy!=null and shadow_twin.enemy_meshes[i].mesh.shadow_mesh==proxy
			if proxy==null or proxy.get_surface_count()!=reduced.get_surface_count():
				exact = false
				continue
			exact = exact and proxy.get_aabb().is_equal_approx(reduced.get_aabb()) and mesh_part.cast_shadow==original_modes[i]
			for surface in range(reduced.get_surface_count()):
				var source_arrays := reduced.surface_get_arrays(surface)
				var proxy_arrays := proxy.surface_get_arrays(surface)
				var vertices: PackedVector3Array = source_arrays[Mesh.ARRAY_VERTEX]
				var positions: PackedVector3Array = proxy_arrays[Mesh.ARRAY_VERTEX]
				var indices: PackedInt32Array = source_arrays[Mesh.ARRAY_INDEX]
				var proxy_indices: PackedInt32Array = proxy_arrays[Mesh.ARRAY_INDEX]
				source_vertices += vertices.size()
				shadow_vertices += positions.size()
				compact = compact and positions.size()<=vertices.size()
				for attribute in range(Mesh.ARRAY_MAX):
					if attribute!=Mesh.ARRAY_VERTEX and attribute!=Mesh.ARRAY_INDEX:
						compact = compact and (proxy_arrays[attribute]==null or proxy_arrays[attribute].size()==0)
				if indices.size()!=proxy_indices.size():
					exact = false
					continue
				for index in range(indices.size()):
					exact = exact and vertices[indices[index]]==positions[proxy_indices[index]]
		check(exact,kind+" shadow proxy retains exact triangles, bounds and cast settings")
		check(compact and shadow_vertices<source_vertices*0.5,kind+" shadow proxy fuses vertices and omits unused attributes")
		check(shared,kind+" shadow proxy shared across identical infected")
		shadow_rig._set_geometry_lod(false)
		var restored_shadow := true
		for i in range(shadow_rig.enemy_meshes.size()):
			restored_shadow = restored_shadow and shadow_rig.enemy_meshes[i].mesh==shadow_rig.full_detail_meshes[i] and shadow_rig.enemy_meshes[i].cast_shadow==original_modes[i]
		check(restored_shadow,kind+" near shadow retains original geometry and settings")
		shadow_total_vertices += shadow_vertices
		source_total_vertices += source_vertices
		print("SHADOW BENCHMARK ",JSON.stringify({"kind":kind,"source_vertices":source_vertices,"proxy_vertices":shadow_vertices}))
	print("SHADOW TOTAL ",JSON.stringify({"source_vertices":source_total_vertices,"proxy_vertices":shadow_total_vertices}))
	# Root probe sharing is exact and scoped to one update. Limb rays and
	# changed positions must never reuse a root result.
	var probe_enemy := make_enemy(group,"walker","probe-reuse")
	probe_enemy.position = Vector3(100,0,100)
	var probe_rig = probe_enemy.voxel_visual
	probe_rig._begin_contact_probes()
	var ray_start: int = probe_rig.terrain_ray_count
	var reuse_start: int = probe_rig.terrain_ray_reuse
	var root_hit: Dictionary = probe_rig._ground_probe(probe_enemy.global_position)
	var storage: PhysicsRayQueryParameters3D = probe_rig.ground_ray
	var repeated_hit: Dictionary = probe_rig._ground_probe(probe_enemy.global_position)
	check(not root_hit.is_empty() and root_hit==repeated_hit and probe_rig.terrain_ray_count==ray_start+1 and probe_rig.terrain_ray_reuse==reuse_start+1,"identical root probes reuse exact hit during update")
	probe_rig._ground_probe(probe_enemy.global_position+Vector3(0.1,0,0))
	check(probe_rig.terrain_ray_count==ray_start+2 and probe_rig.ground_ray==storage,"limb rays remain independent and reuse query storage")
	probe_enemy.position.x += 0.2
	probe_rig._ground_probe(probe_enemy.global_position)
	check(probe_rig.terrain_ray_count==ray_start+3,"changed actor position invalidates root probe")
	probe_rig._end_contact_probes()
	probe_rig._ground_probe(probe_enemy.global_position)
	check(probe_rig.terrain_ray_count==ray_start+4 and not probe_rig.center_probe_sampled,"root cache does not escape update scope")
	probe_enemy.position = Vector3(100,0.6,100)
	probe_rig._begin_contact_probes()
	var miss_start: int = probe_rig.terrain_ray_count
	var miss: Dictionary = probe_rig._ground_probe(probe_enemy.global_position)
	var repeat_miss: Dictionary = probe_rig._ground_probe(probe_enemy.global_position)
	check(miss.is_empty() and repeat_miss.is_empty() and probe_rig.terrain_ray_count==miss_start+1,"empty root queries also reuse exact result")
	probe_rig._end_contact_probes()
	probe_enemy.position = Vector3(100,0,100)
	probe_enemy.sprite.play("walk_south")
	var full_rays: int = probe_rig.terrain_ray_count
	var shared_rays: int = probe_rig.terrain_ray_reuse
	for tick in range(120):
		probe_rig._physics_process(1.0/60.0)
	var ray_delta: int = probe_rig.terrain_ray_count-full_rays
	var reuse_delta: int = probe_rig.terrain_ray_reuse-shared_rays
	check(reuse_delta==120 and ray_delta==480 and not probe_rig.contact_probe_scope,"replica walking shares one of five physical probes per tick")
	print("PROBE BENCHMARK ",JSON.stringify({"actual_rays":ray_delta,"avoided_rays":reuse_delta,"ticks":120}))
	# Compare the analytic minimum to all eight transformed corners,
	# including arbitrary orientations, nonuniform scales and offsets.
	var projection_rng := RandomNumberGenerator.new()
	projection_rng.seed = 104004
	var projection_error := 0.0
	var projection_bounds_ok := true
	var benchmark_bounds: Array[AABB] = []
	var benchmark_poses: Array[Transform3D] = []
	var benchmark_axes: Array[Vector3] = []
	for sample in range(2048):
		var bound := AABB(Vector3(projection_rng.randf_range(-0.2,0.2),projection_rng.randf_range(-0.2,0.2),projection_rng.randf_range(-0.2,0.2)),Vector3(projection_rng.randf_range(0.01,0.4),projection_rng.randf_range(0.01,0.4),projection_rng.randf_range(0.01,0.4)))
		var orientation := Basis.from_euler(Vector3(projection_rng.randf_range(-PI,PI),projection_rng.randf_range(-PI,PI),projection_rng.randf_range(-PI,PI)))
		var pose := Transform3D(orientation.scaled(Vector3(projection_rng.randf_range(0.5,1.5),projection_rng.randf_range(0.5,1.5),projection_rng.randf_range(0.5,1.5))),Vector3(projection_rng.randf_range(-0.2,0.2),projection_rng.randf_range(-0.2,0.2),projection_rng.randf_range(-0.2,0.2)))
		var axis := Vector3(projection_rng.randf_range(-1.0,1.0),projection_rng.randf_range(-1.0,1.0),projection_rng.randf_range(-1.0,1.0)).normalized()
		var brute := INF
		for corner in range(8):
			brute = minf(brute,(pose*bound.get_endpoint(corner)).dot(axis))
		var fast: float = probe_rig._projected_minimum(bound,pose,axis)
		projection_error = maxf(projection_error,absf(brute-fast))
		projection_bounds_ok = projection_bounds_ok and is_finite(fast)
		benchmark_bounds.append(bound)
		benchmark_poses.append(pose)
		benchmark_axes.append(axis)
	var brute_checksum := 0.0
	var fast_checksum := 0.0
	var brute_start := Time.get_ticks_usec()
	for iteration in range(16):
		for sample in range(2048):
			var brute := INF
			var bound := benchmark_bounds[sample]
			var pose := benchmark_poses[sample]
			var axis := benchmark_axes[sample]
			for corner in range(8):
				brute = minf(brute,(pose*bound.get_endpoint(corner)).dot(axis))
			brute_checksum += brute
	var brute_us := Time.get_ticks_usec()-brute_start
	var fast_start := Time.get_ticks_usec()
	for iteration in range(16):
		for sample in range(2048):
			fast_checksum += probe_rig._projected_minimum(benchmark_bounds[sample],benchmark_poses[sample],benchmark_axes[sample])
	var fast_us := Time.get_ticks_usec()-fast_start
	check(absf(brute_checksum-fast_checksum)<0.001,"projection benchmark accumulates equivalent results")
	print("PROJECTION TIMING ",JSON.stringify({"samples":32768,"brute_us":brute_us,"fast_us":fast_us}))
	check(projection_bounds_ok and projection_error<0.000001,"analytic palm projection matches eight-corner reference across 2048 transformed bounds")
	print("PROJECTION BENCHMARK ",JSON.stringify({"samples":2048,"max_error_m":projection_error,"previous_corners_per_mesh":8,"new_corners_per_mesh":1}))
	# Exercise budget scheduling through actual physics callbacks.
	var budget_rigs: Array[Node3D] = []
	for i in range(80):
		var budget_actor := horde[i]
		budget_actor.position = middle+Vector3(float(i%9-4)*0.65,0,float(i/9-4)*0.65)
		budget_actor.sprite.play("walk_south")
		budget_actor.voxel_visual.set_physics_process(true)
		budget_rigs.append(budget_actor.voxel_visual)
	for tick in range(12):
		await physics_frame
	# Compare both ranking paths in the same tick, without moving the camera
	# or advancing animations. Include actors outside and behind the view.
	var rank_saved: Array[Vector3] = []
	for i in range(3):
		rank_saved.append(budget_rigs[i].actor.global_position)
	budget_rigs[0].actor.global_position = camera.global_position+camera.global_basis.z*2.0
	budget_rigs[1].actor.global_position = middle+Vector3(100,0,0)
	budget_rigs[2].actor.global_position = middle+Vector3(7,0,0)
	var rank_driver: Node3D = budget_rigs[3]
	rank_driver.ranking_shared_projection = false
	rank_driver.preparation_fast_enabled = false
	camera.get_viewport().set_meta(&"_voxel_infected_budget_stamp",-100)
	rank_driver._refresh_animation_budget(camera)
	var rank_snapshot: Array = []
	for budget_rig in budget_rigs:
		rank_snapshot.append([budget_rig.crowd_camera_tier,budget_rig.budget_interval,budget_rig.budget_slot,budget_rig.budget_dense,budget_rig.budget_smooth_priority,budget_rig.crowd_preferred])
	rank_driver.ranking_shared_projection = true
	rank_driver.preparation_fast_enabled = true
	var rank_reuses: int = rank_driver.ranking_projection_reuses
	camera.get_viewport().set_meta(&"_voxel_infected_budget_stamp",-100)
	rank_driver._refresh_animation_budget(camera)
	var rank_equivalent := true
	for i in range(budget_rigs.size()):
		var budget_rig: Node3D = budget_rigs[i]
		rank_equivalent = rank_equivalent and rank_snapshot[i]==[budget_rig.crowd_camera_tier,budget_rig.budget_interval,budget_rig.budget_slot,budget_rig.budget_dense,budget_rig.budget_smooth_priority,budget_rig.crowd_preferred]
	check(rank_equivalent and rank_driver.ranking_projection_reuses>rank_reuses and budget_rigs[0].crowd_camera_tier==2,"shared camera projection preserves entire ranking including behind-camera actors")
	for i in range(3):
		budget_rigs[i].actor.global_position = rank_saved[i]
	camera.get_viewport().set_meta(&"_voxel_infected_budget_stamp",-100)
	rank_driver._refresh_animation_budget(camera)
	var protected: Array[Node3D] = []
	var throttled: Array[Node3D] = []
	var budget_start: Dictionary = {}
	for budget_rig in budget_rigs:
		budget_start[budget_rig] = budget_rig.body_pose_updates
		if budget_rig.budget_interval==1:
			protected.append(budget_rig)
		else:
			throttled.append(budget_rig)
	var budget_max_gap := 0.0
	for tick in range(60):
		await physics_frame
		for budget_rig in budget_rigs:
			budget_max_gap = maxf(budget_max_gap,budget_rig.lod_elapsed)
	var budget_full_ok := protected.size()==12
	var budget_reduced_ok := throttled.size()==68
	var budget_evaluations := 0
	for budget_rig in budget_rigs:
		var evaluations: int = budget_rig.body_pose_updates-int(budget_start[budget_rig])
		budget_evaluations += evaluations
		if protected.has(budget_rig):
			budget_full_ok = budget_full_ok and evaluations==60
		else:
			budget_reduced_ok = budget_reduced_ok and evaluations>=14 and evaluations<=17 and not budget_rig.coarse_detail_active
	check(budget_full_ok,"budget protects twelve central rigs at full update rate")
	check(budget_reduced_ok and budget_max_gap<0.07 and budget_evaluations<1900,"dense visible horde staggers poses without coarse geometry or starvation")
	var urgent_rig := throttled[0]
	var urgent_actor: CharacterBody3D = urgent_rig.actor
	urgent_actor.sprite.play("attack_south")
	urgent_actor.attack_time = 0.6
	var urgent_start: int = urgent_rig.body_pose_updates
	for tick in range(6):
		await physics_frame
	check(urgent_rig.body_pose_updates-urgent_start==6,"visible attack bypasses animation budget")
	urgent_actor.active = false
	urgent_actor.sprite.play("idle_south")
	await physics_frame
	check(urgent_rig.collapse_progress>0.0 and urgent_rig.lod_elapsed==0.0,"visible collapse starts immediately")
	for budget_rig in budget_rigs:
		budget_rig.set_physics_process(false)
	urgent_actor.active = true
	urgent_actor.position = middle
	urgent_rig.set_physics_process(true)
	for tick in range(24):
		await physics_frame
	check(urgent_rig.budget_interval==1,"budget recovers full quality when active horde shrinks")
	urgent_rig.set_physics_process(false)
	print("POSE BUDGET ",JSON.stringify({"actors":80,"ticks":60,"protected":protected.size(),"throttled":throttled.size(),"updates":budget_evaluations,"baseline":4800,"max_gap_s":budget_max_gap}))
	# Dense-horde interpolation is restricted to upper-body non-support joints.
	var smooth_enemy := make_enemy(group,"walker","smooth-budget")
	smooth_enemy.position = middle
	var smooth_rig = smooth_enemy.voxel_visual
	smooth_rig.apply_infected_pose("walk",0.0,0.0,1.0/60.0,false,"idle",0.0)
	var old_head: Vector3 = smooth_rig.head.rotation
	var old_foot: Transform3D = smooth_rig.feet[0].transform
	smooth_rig._prepare_pose_smoothing(true)
	smooth_rig.head.rotation = old_head+Vector3(0.2,0.3,0.1)
	var goal: Vector3 = smooth_rig.head.rotation
	smooth_rig._finish_pose_smoothing(0.1)
	check(smooth_rig.head.rotation.distance_to(old_head)<0.00001 and smooth_rig.smoothing_active,"smoothing starts at the displayed pose rather than snapping")
	smooth_rig._advance_pose_smoothing(0.05)
	check(smooth_rig.head.rotation.distance_to(old_head.lerp(goal,0.5))<0.0001 and smooth_rig.feet[0].transform==old_foot,"upper body interpolation reaches midpoint without changing feet")
	smooth_rig._advance_pose_smoothing(0.05)
	check(smooth_rig.head.rotation.distance_to(goal)<0.0001 and not smooth_rig.smoothing_active,"interpolation reaches evaluated target")
	smooth_rig._prepare_pose_smoothing(true)
	smooth_rig.head.rotation = goal+Vector3(0.1,0,0)
	smooth_rig._finish_pose_smoothing(0.1)
	smooth_rig._prepare_pose_smoothing(true)
	check(smooth_rig.head.rotation.distance_to(goal+Vector3(0.1,0,0))<0.0001,"solver resumes from evaluated pose, not display interpolation")
	smooth_rig._prepare_pose_smoothing(false)
	check(not smooth_rig.smoothing_active,"urgent state transition cancels interpolation")
	# Real callbacks: grow the previous horde beyond the dense threshold.
	for budget_rig in budget_rigs:
		budget_rig.actor.active = true
		budget_rig.actor.sprite.play("walk_south")
		budget_rig.set_physics_process(true)
	for i in range(40):
		var dense_actor := make_enemy(group,kinds[i%4],"dense-budget-"+str(i))
		dense_actor.position = middle+Vector3(float(i%8-4)*0.8,0,float(i/8-2)*0.8)
		dense_actor.sprite.play("walk_south")
		dense_actor.voxel_visual.set_physics_process(true)
		budget_rigs.append(dense_actor.voxel_visual)
	for tick in range(18):
		await physics_frame
	var dense_count := 0
	var priority_count := 0
	var dense_smooth_start := 0
	var crawler_smooth_start := 0
	for budget_rig in budget_rigs:
		dense_count += int(budget_rig.budget_dense)
		priority_count += int(budget_rig.budget_smooth_priority)
		if budget_rig.infected_kind=="crawler":
			crawler_smooth_start += budget_rig.smoothing_updates
		else:
			dense_smooth_start += budget_rig.smoothing_updates
	for tick in range(60):
		await physics_frame
	var dense_smooth_end := 0
	var crawler_smooth_end := 0
	var dense_contact_ok := true
	for budget_rig in budget_rigs:
		if budget_rig.infected_kind=="crawler":
			crawler_smooth_end += budget_rig.smoothing_updates
		else:
			dense_smooth_end += budget_rig.smoothing_updates
		if budget_rig.budget_dense:
			dense_contact_ok = dense_contact_ok and budget_rig.budget_interval==6 and not budget_rig.coarse_detail_active
		budget_rig.set_physics_process(false)
	check(dense_count==108 and dense_contact_ok,"120 visible actors activate dense budget without coarse meshes")
	check(priority_count==24 and dense_smooth_end-dense_smooth_start>300 and dense_smooth_end-dense_smooth_start<=24*60 and crawler_smooth_end==crawler_smooth_start,"dense callbacks limit interpolation to priority upright upper bodies and never crawler support arms")
	print("DENSE SMOOTHING ",JSON.stringify({"actors":120,"dense":dense_count,"priority":priority_count,"upright_interpolations":dense_smooth_end-dense_smooth_start,"crawler_interpolations":crawler_smooth_end-crawler_smooth_start}))
	# Isolated ramp with a raised landing on one side and a void on the other.
	make_ground(group,Vector3(-20,-0.10*cos(pitch),-0.10*sin(pitch)),Vector3(3,0.20,3),pitch,true)
	make_ground(group,Vector3(-17.5,-0.02,0),Vector3(2,0.20,3))
	await physics_frame
	await physics_frame
	# Compact crowd meshes must share resources and never replace collision.
	for crowd_kind: String in kinds:
		var crowd_enemy := make_enemy(group,crowd_kind,"crowd-check-"+crowd_kind)
		var crowd_twin := make_enemy(group,crowd_kind,"crowd-check-"+crowd_kind)
		crowd_enemy.position = middle
		var crowd_rig = crowd_enemy.voxel_visual
		var crowd_other = crowd_twin.voxel_visual
		# Compare the compact authored limb angles with the actual articulated
		# steady-state solver at each of the nine cached frames and variants.
		var saved_variant: int = crowd_other.appearance_variant
		var saved_signature: Vector3 = crowd_other.gait_signature
		crowd_other.gait_signature.z = 0.5
		crowd_other.adaptive_stride = false
		var nominal_ok := true
		var max_angle_error := 0.0
		var old_landmark_error := 0.0
		var new_landmark_error := 0.0
		var landmark_count := 0
		for variant in range(3):
			crowd_other.appearance_variant = variant
			for frame in range(9):
				crowd_other.enemy_initialized = false
				crowd_other.apply_infected_pose("walk" if frame>0 else "idle",float(maxi(0,frame-1))/8.0,0.0,1.0,false,"idle",0.0)
				var before: Array[Transform3D] = crowd_other._crowd_skeleton(frame,false)
				var after: Array[Transform3D] = crowd_other._crowd_skeleton(frame)
				var actual_nodes: Array[Node3D] = [crowd_other.neck_pivot,crowd_other.feet[0],crowd_other.hands[0],crowd_other.feet[1],crowd_other.hands[1]]
				var slots := [2,5,8,11,14]
				for marker in range(actual_nodes.size()):
					var actual: Vector3 = crowd_other.body.to_local(actual_nodes[marker].global_position)-crowd_other.pelvis.position
					old_landmark_error += actual.distance_to(before[slots[marker]].origin)
					new_landmark_error += actual.distance_to(after[slots[marker]].origin)
					landmark_count += 1
				for limb in range(2):
					var reference := Vector4(crowd_other.gait_hips[limb],crowd_other.gait_knees[limb],crowd_other.authored_shoulders[limb].x,crowd_other.authored_elbows[limb])
					var compact_angles: Vector4 = crowd_other._crowd_limb_angles(frame,limb)
					max_angle_error = maxf(max_angle_error,reference.distance_to(compact_angles))
					nominal_ok = nominal_ok and reference.distance_to(compact_angles)<0.0001
		check(nominal_ok,crowd_kind+" compact nominal limbs match articulated poses across 3 appearances and 9 frames")
		check(new_landmark_error<old_landmark_error*0.25,crowd_kind+" compact joint landmarks better match articulated rig relative to pelvis")
		print("CROWD LANDMARK ",JSON.stringify({"kind":crowd_kind,"samples":landmark_count,"before_mean_m":old_landmark_error/landmark_count,"after_mean_m":new_landmark_error/landmark_count}))
		crowd_other.appearance_variant = saved_variant
		crowd_other.gait_signature = saved_signature
		crowd_other.enemy_initialized = false
		var max_phase_error := 0.0
		for phase_sample in range(128):
			var phase := float(phase_sample)/128.0
			crowd_rig._set_crowd_pose("walk",phase,0.0,1.0/60.0)
			var expected_phase: float = crowd_rig._individual_gait_phase(phase)
			var cached_phase := float(crowd_rig.crowd_frame-1)/8.0
			max_phase_error = maxf(max_phase_error,absf(wrapf(cached_phase-expected_phase,-0.5,0.5)))
		check(max_phase_error<=0.062501,crowd_kind+" nearest cyclic frame limits phase mismatch to one sixteenth cycle")
		print("CROWD PHASE ",JSON.stringify({"kind":crowd_kind,"max_angle_error_rad":max_angle_error,"max_phase_error":max_phase_error}))
		crowd_rig._restore_crowd_rig()
		var crowd_mesh_ok := true
		var crowd_triangle_count := 0
		for frame in range(9):
			var crowd_mesh: ArrayMesh = crowd_rig._crowd_mesh(frame)
			crowd_mesh_ok = crowd_mesh_ok and crowd_mesh==crowd_other._crowd_mesh(frame) and crowd_mesh.get_surface_count()==1 and crowd_mesh.get_aabb().size.y>0.0
			crowd_triangle_count = maxi(crowd_triangle_count,int(crowd_mesh.surface_get_array_index_len(0)/3))
		check(crowd_mesh_ok and crowd_triangle_count<=264,crowd_kind+" crowd geometry uses one shared surface")
		crowd_twin.position = crowd_enemy.position
		crowd_other.crowd_combined_transform = true
		var combined_ok := true
		for sample in range(120):
			var pose_state := "idle" if sample%23<3 else "walk"
			var pose_phase := float(sample%16)/16.0
			var pose_heading := sin(float(sample)*0.12)*2.7
			crowd_rig._set_crowd_pose(pose_state,pose_phase,pose_heading,1.0/60.0,true)
			crowd_other._set_crowd_pose(pose_state,pose_phase,pose_heading,1.0/60.0,true)
			combined_ok = combined_ok and crowd_rig.crowd_frame==crowd_other.crowd_frame and crowd_rig.crowd_proxy.mesh==crowd_other.crowd_proxy.mesh and crowd_rig.crowd_proxy.global_transform.is_equal_approx(crowd_other.crowd_proxy.global_transform)
		check(combined_ok and crowd_other.crowd_combined_writes+crowd_other.crowd_height_skips>0,crowd_kind+" combined proxy transforms preserve phase height and heading over 120 updates")
		crowd_rig._restore_crowd_rig()
		crowd_other._restore_crowd_rig()
		crowd_other.crowd_combined_transform = false
		var baked: Dictionary = preload("res://testes/voxel_crowd_vat.gd").bake(crowd_rig)
		var vat_ok := not baked.is_empty()
		if vat_ok:
			var vat_image: Image = baked["image"]
			var vat_mesh: ArrayMesh = baked["mesh"]
			var vat_indices: PackedInt32Array = vat_mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
			var vat_bounds: AABB = baked["bounds"]
			for vat_frame in range(9):
				var source_pose: ArrayMesh = crowd_rig._crowd_mesh(vat_frame)
				var source_arrays: Array = source_pose.surface_get_arrays(0)
				var source_indices: PackedInt32Array = source_arrays[Mesh.ARRAY_INDEX]
				var source_vertices: PackedVector3Array = source_arrays[Mesh.ARRAY_VERTEX]
				var source_normals: PackedVector3Array = source_arrays[Mesh.ARRAY_NORMAL]
				vat_ok = vat_ok and vat_bounds.grow(0.0001).encloses(source_pose.get_aabb())
				for corner in range(vat_indices.size()):
					var vat_p := vat_image.get_pixel(vat_indices[corner],vat_frame*2)
					var vat_n := vat_image.get_pixel(vat_indices[corner],vat_frame*2+1)
					vat_ok = vat_ok and Vector3(vat_p.r,vat_p.g,vat_p.b).is_equal_approx(source_vertices[source_indices[corner]]) and Vector3(vat_n.r,vat_n.g,vat_n.b).is_equal_approx(source_normals[source_indices[corner]])
		check(vat_ok,crowd_kind+" VAT reproduces every triangle corner and normal across all nine poses")
		# Compare exact envelope against live mesh-resource queries at both LODs.
		var envelope_ok := true
		for coarse in [false,true,false]:
			crowd_rig._set_geometry_lod(coarse)
			for sample in range(6):
				crowd_rig.apply_infected_pose("walk",float(sample)/6.0,float(sample)*0.8,1.0/60.0,sample>=3)
				crowd_rig.cached_clearance_enabled = false
				var reference_y: float = crowd_rig._lowest_mesh_y()
				var reference_stop: float = crowd_rig._lowest_mesh_y(reference_y+0.01)
				crowd_rig.cached_clearance_enabled = true
				envelope_ok = envelope_ok and is_equal_approx(reference_y,crowd_rig._lowest_mesh_y()) and is_equal_approx(reference_stop,crowd_rig._lowest_mesh_y(reference_y+0.01))
		check(envelope_ok,crowd_kind+" cached clearance matches live bounds through pose and LOD transitions")
		# Actual collider ramp at x=10; compare every pose and four headings.
		crowd_enemy.position = Vector3(10,0,0)
		var slope_normal := Vector3(0,cos(pitch),sin(pitch))
		var exact_support := true
		var support_full := 0
		var support_pruned := 0
		var support_max_error := 0.0
		for sample in range(144):
			crowd_rig._set_crowd_pose("walk",float(sample%8)/8.0,float(sample%36)*TAU/36.0,1.0)
			var normal := Vector3(sin(float(sample)*0.7)*0.50,1.0,cos(float(sample)*0.7)*0.50).normalized()
			var mesh: ArrayMesh = crowd_rig._crowd_mesh(crowd_rig.crowd_frame)
			crowd_rig.crowd_ground_pruned = false
			var visits_before: int = crowd_rig.crowd_ground_point_visits
			var reference: float = crowd_rig._crowd_ground_height(mesh,normal)
			support_full += crowd_rig.crowd_ground_point_visits-visits_before
			crowd_rig.crowd_ground_pruned = true
			visits_before = crowd_rig.crowd_ground_point_visits
			var support_height: float = crowd_rig._crowd_ground_height(mesh,normal)
			support_pruned += crowd_rig.crowd_ground_point_visits-visits_before
			support_max_error = maxf(support_max_error,absf(reference-support_height))
			exact_support = exact_support and absf(reference-support_height)<0.000001
		check(exact_support and support_pruned<support_full*0.7,crowd_kind+" bounded support subset matches exact scan and reduces vertices")
		print("CROWD SUPPORT ",JSON.stringify({"kind":crowd_kind,"full_visits":support_full,"pruned_visits":support_pruned,"max_error_m":support_max_error}))
		var slope_before := 0.0
		var slope_after := 0.0
		var slope_ok := true
		for sample in range(32):
			crowd_rig._set_crowd_pose("walk",float(sample%8)/8.0,float(sample/8)*PI*0.5,1.0)
			var proxy: MeshInstance3D = crowd_rig.crowd_proxy
			var mesh: ArrayMesh = crowd_rig._crowd_mesh(crowd_rig.crowd_frame)
			var vertices: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			proxy.position.y = -mesh.get_aabb().position.y+0.003
			var target := 0.003*slope_normal.dot(crowd_rig.global_basis.y)
			var before_y := INF
			for vertex in vertices:
				before_y = minf(before_y,slope_normal.dot(proxy.to_global(vertex)-crowd_enemy.global_position))
			crowd_rig._update_crowd_ground(1.0/60.0)
			var after_y := INF
			for vertex in vertices:
				after_y = minf(after_y,slope_normal.dot(proxy.to_global(vertex)-crowd_enemy.global_position))
			slope_before += absf(before_y-target)
			slope_after += absf(after_y-target)
			slope_ok = slope_ok and crowd_rig.crowd_ground_normal.dot(slope_normal)>0.999 and absf(after_y-target)<0.001
		check(slope_ok and slope_after<slope_before*0.1,crowd_kind+" compact slope support matches physical plane across poses and headings")
		print("CROWD GROUND ",JSON.stringify({"kind":crowd_kind,"samples":32,"before_mean_m":slope_before/32.0,"after_mean_m":slope_after/32.0}))
		# On an unchanged ramp pose, reuse the exact result, but invalidate
		# when the phase, yaw, scale, surface or representation changes.
		crowd_rig.crowd_ground_enabled = true
		crowd_rig._set_crowd_pose("idle",0.0,0.0,1.0)
		crowd_rig._update_crowd_ground(1.0/60.0)
		var support_reuses_before: int = crowd_rig.crowd_ground_reuses
		var support_queries_before: int = crowd_rig.crowd_ground_queries
		var support_writes_before: int = crowd_rig.crowd_ground_adjustments
		var support_y: float = crowd_rig.crowd_proxy.position.y
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(crowd_rig.crowd_ground_reuses==support_reuses_before+1 and crowd_rig.crowd_ground_queries==support_queries_before and crowd_rig.crowd_ground_adjustments==support_writes_before and is_equal_approx(support_y,crowd_rig.crowd_proxy.position.y),crowd_kind+" unchanged ground support avoids scan and height write")
		var cache_ok := true
		for change in range(3):
			var before_queries: int = crowd_rig.crowd_ground_queries
			match change:
				0: crowd_rig._set_crowd_pose("walk",0.4,0.0,1.0)
				1: crowd_rig._set_crowd_pose("walk",0.4,PI*0.5,1.0)
				2: crowd_rig.scale *= Vector3(1.07,1.02,0.97)
			crowd_rig._update_crowd_ground(1.0/60.0)
			var current_mesh: ArrayMesh = crowd_rig._crowd_mesh(crowd_rig.crowd_frame)
			cache_ok = cache_ok and crowd_rig.crowd_ground_queries==before_queries+1 and absf(crowd_rig.crowd_proxy.position.y-crowd_rig._crowd_ground_height(current_mesh,slope_normal))<0.00001
		crowd_rig.scale /= Vector3(1.07,1.02,0.97)
		check(cache_ok,crowd_kind+" support cache invalidates for phase yaw and scale")
		crowd_enemy.position = Vector3(15,0,0)
		crowd_rig._update_crowd_ground(1.0/60.0)
		var flat_mesh: ArrayMesh = crowd_rig._crowd_mesh(crowd_rig.crowd_frame)
		check(crowd_rig.crowd_ground_normal.is_equal_approx(Vector3.UP) and absf(crowd_rig.crowd_proxy.position.y+flat_mesh.get_aabb().position.y-0.003)<0.00001,crowd_kind+" compact support clears slope on flat ground")
		# Exercise actual CharacterBody3D slide contacts, not a fabricated normal.
		crowd_enemy.position = Vector3(10,0.02,0)
		var physical_ground_ok := true
		var physical_error := 0.0
		var physical_reuses: int = crowd_rig.crowd_ground_physics_reuses
		var physical_rays: int = crowd_rig.crowd_ground_samples
		for sample in range(24):
			await physics_frame
			crowd_enemy.velocity = Vector3(0.2,-1.0,0.0)
			crowd_enemy.move_and_slide()
			crowd_enemy._record_visual_floor_contact()
			crowd_rig._set_crowd_pose("walk",float(sample)/24.0,PI*0.5,1.0/60.0)
			crowd_rig._update_crowd_ground(1.0/60.0)
			physical_ground_ok = physical_ground_ok and crowd_enemy.is_on_floor() and crowd_rig.crowd_ground_from_physics and crowd_rig.crowd_ground_normal.dot(slope_normal)>0.999
			var support_mesh: ArrayMesh = crowd_rig._crowd_mesh(crowd_rig.crowd_frame)
			physical_error = maxf(physical_error,absf(crowd_rig.crowd_proxy.position.y-crowd_rig._crowd_ground_height(support_mesh,slope_normal)))
		check(physical_ground_ok and physical_error<0.001 and crowd_rig.crowd_ground_physics_reuses==physical_reuses+24 and crowd_rig.crowd_ground_samples==physical_rays,crowd_kind+" actual slide contacts avoid 24 rays on ramp")
		# A teleport without another move must reject the old certificate.
		crowd_enemy.position = Vector3(15,0,0)
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(not crowd_rig.crowd_ground_from_physics and crowd_rig.crowd_ground_samples==physical_rays+1 and crowd_rig.crowd_ground_normal==Vector3.UP,crowd_kind+" teleport invalidates slide certificate immediately")
		# A fresh airborne move clears old support without a ray.
		crowd_enemy.position = Vector3(10,2.0,0)
		await physics_frame
		# Upward movement prevents floor snap from the prior grounded state.
		crowd_enemy.velocity = Vector3(0,2.0,0)
		crowd_enemy.move_and_slide()
		crowd_enemy._record_visual_floor_contact()
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(not crowd_enemy.is_on_floor() and crowd_rig.crowd_ground_from_physics and crowd_rig.crowd_ground_normal==Vector3.UP and crowd_rig.crowd_ground_samples==physical_rays+1,crowd_kind+" airborne slide clears slope without probe")
		await physics_frame
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(not crowd_rig.crowd_ground_from_physics and crowd_rig.crowd_ground_samples==physical_rays+2,crowd_kind+" stale tick falls back to ray")
		print("CROWD PHYSICS GROUND ",JSON.stringify({"kind":crowd_kind,"contacts":24,"max_height_error_m":physical_error}))
		# Verify the effective support normal, rather than assuming every
		# nearby collider is an extension of the center ray's plane.
		crowd_rig.crowd_ground_edge_guard_enabled = true
		crowd_enemy.position = Vector3(10,0.005,0)
		await physics_frame
		crowd_enemy.velocity = Vector3(0,-1,0)
		crowd_enemy.move_and_slide()
		crowd_enemy._record_visual_floor_contact()
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(not is_instance_valid(crowd_enemy.visual_floor_shape),crowd_kind+" untagged ramp never certifies unobstructed top")
		crowd_enemy.position = Vector3(-20,0.005,0)
		await physics_frame
		crowd_enemy.velocity = Vector3(0,-1,0)
		crowd_enemy.move_and_slide()
		crowd_enemy._record_visual_floor_contact()
		var box_accepts_before: int = crowd_rig.crowd_ground_box_accepts
		var box_rays_before: int = crowd_rig.crowd_ground_edge_probes
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(is_instance_valid(crowd_enemy.visual_floor_shape) and crowd_rig.crowd_ground_box_accepts==box_accepts_before+1 and crowd_rig.crowd_ground_edge_probes==box_rays_before and crowd_rig.crowd_ground_cache_normal.dot(slope_normal)>0.999,crowd_kind+" certified box interior avoids all four edge rays")
		var radius := 0.55 if crowd_kind=="crawler" else 0.30
		check(not crowd_rig._crowd_box_interior(Vector3(-21.42,0,0),slope_normal,radius) and not crowd_rig._crowd_box_interior(Vector3(-18.58,0,0),slope_normal,radius),crowd_kind+" certified box rejects both face margins")
		var box_match := true
		var box_checks := 0
		for ix in range(-9,10):
			for iz in range(-9,10):
				for lift in [-0.06,0.0,0.06]:
					var probe_position := Vector3(-20+ix*0.19,-tan(pitch)*iz*0.19+lift,iz*0.19)
					crowd_rig.crowd_ground_box_cache_enabled = false
					var box_reference: bool = crowd_rig._crowd_box_interior(probe_position,slope_normal,radius)
					crowd_rig.crowd_ground_box_cache_enabled = true
					box_match = box_match and box_reference==crowd_rig._crowd_box_interior(probe_position,slope_normal,radius)
					box_checks += 1
		check(box_match,crowd_kind+" cached face agrees with direct projection over 1083 points")
		var certified_shape: CollisionShape3D = crowd_enemy.visual_floor_shape
		var certified_size: Vector3 = certified_shape.shape.size
		var certified_at := certified_shape.position
		var box_builds_before: int = crowd_rig.crowd_ground_box_cache_builds
		var center_point := Vector3(-20,0,0)
		var before_change: bool = crowd_rig._crowd_box_interior(center_point,slope_normal,radius)
		certified_shape.shape.size = Vector3(0.1,certified_size.y,0.1)
		var rejects_small: bool = not crowd_rig._crowd_box_interior(center_point,slope_normal,radius)
		certified_shape.shape.size = certified_size
		var restored_box: bool = crowd_rig._crowd_box_interior(center_point,slope_normal,radius)
		certified_shape.position.x += 5.0
		var rejects_moved: bool = not crowd_rig._crowd_box_interior(center_point,slope_normal,radius)
		certified_shape.position = certified_at
		var restored_position: bool = crowd_rig._crowd_box_interior(center_point,slope_normal,radius)
		check(before_change and rejects_small and restored_box and rejects_moved and restored_position and crowd_rig.crowd_ground_box_cache_builds>=box_builds_before+4,crowd_kind+" certified face cache rebuilds on size and transform changes")
		print("CROWD BOX CACHE ",JSON.stringify({"kind":crowd_kind,"comparisons":box_checks,"match":box_match}))
		crowd_enemy.position = Vector3(-20,0,0)
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(crowd_rig.crowd_ground_edge_planar and crowd_rig.crowd_ground_cache_normal.dot(slope_normal)>0.999,crowd_kind+" interior ramp retains planar support")
		var edge_rays: int = crowd_rig.crowd_ground_edge_probes
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(crowd_rig.crowd_ground_edge_probes==edge_rays,crowd_kind+" stationary edge guard reuses its neighborhood")
		crowd_enemy.position.x = -21.42
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(not crowd_rig.crowd_ground_edge_planar and crowd_rig.crowd_ground_normal.dot(slope_normal)>0.999 and crowd_rig.crowd_ground_cache_normal==Vector3.UP,crowd_kind+" void at ramp edge rejects plane extrapolation")
		crowd_enemy.position.x = -18.58
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(not crowd_rig.crowd_ground_edge_planar and crowd_rig.crowd_ground_cache_normal==Vector3.UP,crowd_kind+" raised landing rejects incompatible plane")
		crowd_enemy.position = Vector3(-20,0,0)
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(crowd_rig.crowd_ground_edge_planar and crowd_rig.crowd_ground_cache_normal.dot(slope_normal)>0.999,crowd_kind+" return to ramp interior restores support")
		var step_rays: int = crowd_rig.crowd_ground_samples
		crowd_enemy.position.y += 0.08
		crowd_rig._update_crowd_ground(1.0/60.0)
		check(crowd_rig.crowd_ground_samples==step_rays+1 and crowd_rig.crowd_ground_cache_normal==Vector3.UP,crowd_kind+" vertical discontinuity invalidates cached center ray immediately")
		crowd_rig._restore_crowd_rig()
		crowd_rig.crowd_ground_enabled = false
		crowd_rig.crowd_ground_edge_guard_enabled = false
		crowd_rig.crowd_ground_box_cache_enabled = false
		crowd_enemy.velocity = Vector3.ZERO
		crowd_enemy.position = middle
		var saved_collision_layer := crowd_enemy.collision_layer
		var saved_collision_mask := crowd_enemy.collision_mask
		crowd_rig._set_crowd_pose("idle",0.0,0.0,1.0/60.0)
		var crowd_part: MeshInstance3D = crowd_rig.crowd_proxy
		var crowd_floor := (crowd_part.global_transform*crowd_part.mesh.get_aabb()).position.y-middle.y
		check(crowd_rig.crowd_active and crowd_part.visible and not crowd_rig.body.visible and absf(crowd_floor-0.003*crowd_rig.scale.y)<0.001,crowd_kind+" proxy replaces visual only and aligns to flat ground")
		var crowd_updates_before: int = crowd_rig.crowd_pose_updates
		crowd_rig._set_crowd_pose("idle",0.0,0.0,1.0/60.0)
		check(crowd_rig.crowd_pose_updates==crowd_updates_before,crowd_kind+" unchanged proxy phase reuses mesh")
		crowd_rig._set_crowd_pose("walk",0.25,0.0,1.0/60.0)
		check(crowd_rig.crowd_frame>0 and crowd_rig.crowd_pose_updates==crowd_updates_before+1,crowd_kind+" moving proxy follows sprite phase")
		# Coalesce only small headings; pose frames and sharp turns stay immediate.
		crowd_rig._set_crowd_pose("walk",0.25,0.0,1.0/60.0)
		var heading_before: float = crowd_part.rotation.y
		var heading_skips_before: int = crowd_rig.crowd_heading_skips
		var heading_frame_before: int = crowd_rig.crowd_frame
		crowd_rig._set_crowd_pose("walk",0.5,heading_before+0.1,1.0/60.0,true)
		check(crowd_rig.crowd_heading_skips==heading_skips_before+1 and is_equal_approx(crowd_part.rotation.y,heading_before) and crowd_rig.crowd_frame!=heading_frame_before,crowd_kind+" heading budget never throttles pose frames")
		crowd_rig._set_crowd_pose("walk",0.5,heading_before+0.1,1.0/60.0,true)
		check(is_equal_approx(crowd_part.rotation.y,heading_before+0.1*(1.0-exp(-18.0/30.0))),crowd_kind+" heading update integrates accumulated time")
		var sharp_before: float = crowd_part.rotation.y
		crowd_rig._set_crowd_pose("walk",0.5,sharp_before+0.9,1.0/60.0,true)
		check(crowd_part.rotation.y>sharp_before+0.1 and crowd_rig.crowd_heading_skips==heading_skips_before+1,crowd_kind+" sharp turn bypasses heading budget")
		crowd_rig._set_crowd_pose("walk",0.25,0.0,1.0/60.0)
		var prior_proxy_mesh: Mesh = crowd_part.mesh
		var swaps_before: int = crowd_rig.crowd_mesh_swaps
		crowd_rig.set_crowd_external_pose(true)
		crowd_rig._set_crowd_pose("idle",0.0,0.0,1.0/60.0)
		check(crowd_part.mesh==prior_proxy_mesh and crowd_rig.crowd_frame==0 and crowd_rig.crowd_mesh_swaps==swaps_before,crowd_kind+" external VAT ownership suppresses mesh swaps but advances phase")
		crowd_rig.set_crowd_external_pose(false)
		check(crowd_part.mesh==crowd_rig._crowd_mesh(0) and crowd_rig.crowd_mesh_swaps==swaps_before+1,crowd_kind+" external VAT fallback restores current mesh")
		crowd_rig.set_crowd_external_pose(true)
		var parked_body: Transform3D = crowd_rig.body.global_transform
		var parked_local: Transform3D = crowd_rig.crowd_saved_body_transform
		var proxy_before: Vector3 = crowd_part.global_position
		crowd_enemy.position += Vector3(2.0,0.3,-1.0)
		check(crowd_rig.crowd_body_parked and crowd_rig.body.top_level and crowd_rig.body.global_transform.is_equal_approx(parked_body) and crowd_part.global_position.is_equal_approx(proxy_before+Vector3(2.0,0.3,-1.0)),crowd_kind+" hidden hierarchy stays stationary while proxy follows actor")
		var expected_body: Transform3D = crowd_rig.global_transform*parked_local
		check(crowd_rig._restore_crowd_rig() and crowd_rig.body.visible and not crowd_part.visible and not crowd_rig.crowd_active and not crowd_rig.crowd_external_pose,crowd_kind+" restores articulated geometry")
		check(not crowd_rig.body.top_level and not crowd_rig.crowd_body_parked and crowd_rig.body.global_position.is_equal_approx(expected_body.origin) and crowd_rig.body.scale.is_equal_approx(parked_local.basis.get_scale()),crowd_kind+" restored hierarchy inherits current world position and local scale")
		check(crowd_enemy.collision_layer==saved_collision_layer and crowd_enemy.collision_mask==saved_collision_mask,crowd_kind+" collision configuration is unchanged")
		crowd_enemy.queue_free()
		crowd_twin.queue_free()
	# Exercise real state transitions using a ranked synthetic population.
	# Ranking entries reuse existing actors to avoid loading 160 extra rigs.
	var crowd_ranked: Array = []
	for i in range(280):
		var rank_index := i if i<48 else 48+posmod(i-48,budget_rigs.size()-48)
		var ranked_rig: Node3D = budget_rigs[rank_index]
		crowd_ranked.append([float(i),i,ranked_rig])
	budget_rigs[0]._assign_pose_budget(crowd_ranked)
	var crowd_priority_rig: Node3D = budget_rigs[60]
	var crowd_protected_ok := true
	for i in range(48):
		crowd_protected_ok = crowd_protected_ok and not budget_rigs[i].crowd_preferred
	check(crowd_protected_ok and crowd_priority_rig.crowd_preferred,"large population preserves 48 priority rigs and selects crowd proxies")
	# Real attack/hurt callbacks with ranking frozen for this short test.
	var crowd_priority_actor: CharacterBody3D = crowd_priority_rig.actor
	crowd_priority_actor.active = true
	crowd_priority_actor.position = middle
	crowd_priority_actor.sprite.play("walk_south")
	crowd_priority_rig.set_physics_process(true)
	camera.get_viewport().set_meta(&"_voxel_infected_budget_stamp",Engine.get_physics_frames())
	camera.get_viewport().set_meta(&"_voxel_budget_camera",camera.get_instance_id())
	crowd_priority_rig._physics_process(1.0/60.0)
	check(crowd_priority_rig.crowd_active,"ordinary walking enters compact representation")
	var crowd_body_start: int = crowd_priority_rig.body_pose_updates
	var crowd_ray_start: int = crowd_priority_rig.terrain_ray_count
	crowd_priority_rig._physics_process(1.0/60.0)
	check(crowd_priority_rig.body_pose_updates==crowd_body_start and crowd_priority_rig.terrain_ray_count==crowd_ray_start,"proxy path bypasses full poses and terrain rays")
	var camera_reuses_before: int = crowd_priority_rig.crowd_camera_reuses
	crowd_priority_rig.crowd_camera_id = camera.get_instance_id()
	crowd_priority_rig.crowd_camera_stamp = Engine.get_physics_frames()
	crowd_priority_rig.crowd_camera_tier = 2
	crowd_priority_rig.impact_latched = true
	crowd_priority_rig.impact_direction = Vector3.RIGHT
	crowd_priority_rig._physics_process(1.0/60.0)
	check(crowd_priority_rig.crowd_camera_reuses==camera_reuses_before+1 and crowd_priority_rig.animation_lod==2,"compact proxy reuses current ranking camera sample")
	check(not crowd_priority_rig.impact_latched and crowd_priority_rig.impact_direction==Vector3.ZERO,"ordinary proxy locomotion clears old impact latch")
	crowd_priority_rig.crowd_camera_stamp = Engine.get_physics_frames()-6
	var live_tier: int = crowd_priority_rig._camera_animation_lod(camera)
	crowd_priority_rig._physics_process(1.0/60.0)
	check(crowd_priority_rig.animation_lod==live_tier and crowd_priority_rig.crowd_camera_reuses==camera_reuses_before+1,"expired ranking sample falls back to live projection")
	crowd_priority_rig.crowd_camera_stamp = Engine.get_physics_frames()
	crowd_priority_rig.crowd_camera_id = -1
	crowd_priority_rig._physics_process(1.0/60.0)
	check(crowd_priority_rig.crowd_camera_reuses==camera_reuses_before+1,"different camera identity invalidates sample")
	crowd_priority_rig.crowd_camera_id = camera.get_instance_id()
	crowd_priority_actor.sprite.play("attack_south")
	crowd_priority_actor.attack_time = 0.6
	crowd_priority_rig._physics_process(1.0/60.0)
	check(not crowd_priority_rig.crowd_active and crowd_priority_rig.body.visible and crowd_priority_rig.body_pose_updates>crowd_body_start and crowd_priority_rig.crowd_camera_reuses==camera_reuses_before+1,"attack restores articulated rig immediately with live camera")
	crowd_priority_actor.sprite.play("walk_south")
	crowd_priority_actor.attack_time = 0.0
	var recovery_start: int = crowd_priority_rig.body_pose_updates
	var recovered_smoothly := true
	for tick in range(7):
		crowd_priority_rig._physics_process(1.0/60.0)
		recovered_smoothly = recovered_smoothly and not crowd_priority_rig.crowd_active and crowd_priority_rig.body.visible and crowd_priority_rig.body_pose_updates==recovery_start+tick+1
	check(recovered_smoothly,"combat recovery keeps seven articulated updates before proxy demotion")
	crowd_priority_rig._physics_process(1.0/60.0)
	check(crowd_priority_rig.crowd_active and crowd_priority_rig.combat_recovery_remaining==0.0,"completed recovery releases full rig on eighth tick")
	crowd_priority_actor.sprite.play("attack_south")
	crowd_priority_actor.attack_time = 0.6
	crowd_priority_rig._physics_process(1.0/60.0)
	crowd_priority_actor.sprite.play("walk_south")
	crowd_priority_rig._physics_process(1.0/60.0)
	crowd_priority_actor.sprite.play("attack_south")
	crowd_priority_actor.attack_time = 0.6
	crowd_priority_rig._physics_process(1.0/60.0)
	check(not crowd_priority_rig.crowd_active and is_equal_approx(crowd_priority_rig.combat_recovery_remaining,crowd_priority_rig.COMBAT_RECOVERY_HOLD),"new attack immediately refreshes recovery window")
	crowd_priority_actor.active = false
	crowd_priority_rig._physics_process(1.0/60.0)
	check(not crowd_priority_rig.crowd_active and crowd_priority_rig.collapse_progress>0.0,"death restores collapse animation immediately")
	crowd_priority_rig.set_physics_process(false)
	print("INFECTED RESULT ",JSON.stringify({"checks":checks,"failed":failures}))
	# Standard conclusion marker for the central regression parser.
	print("RESULT ",JSON.stringify({"checks":checks,"passed":passed_labels,"failed":failures}))
	quit(0 if failures.is_empty() else 1)
