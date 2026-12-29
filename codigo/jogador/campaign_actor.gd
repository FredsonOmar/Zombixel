extends "res://codigo/jogador/survival_actor_3d.gd"
## Context is the parent of Actors, not a hard-coded scene root.
var controlled_locally: bool = true
var network_input: Dictionary = {}
var last_attacker: CharacterBody3D

func receive_melee(amount: int) -> void:
	take_damage(amount)
	if not active:
		return
	balance_damage += 1
	var resistance: int = 4 if infected_type == "special" else 3 if infected_type == "runner" else 2 if infected_type == "crawler" else 1
	if balance_damage >= resistance:
		knock_down(0.35 if infected_type == "special" else 3.5)

var crouching: bool = false
var footstep_remaining: float = 0.0
var attack_windup: float = 0.7
var charge_direction: Vector3 = Vector3.ZERO
var investigation_arrived: bool = false
var investigation_noise_strength: float = 0.0
var investigation_scan_time: float = 0.0
var _search_last_sighting := false
var _noise_turn_pending := false
const STEP_HEIGHT: float = 0.28
const InfectedSteering = preload("res://codigo/inimigos/infected_steering_3d.gd")
var infected_steering = InfectedSteering.new()
const InfectedCombat = preload("res://codigo/inimigos/infected_combat_profile.gd")
var attack_profile: Dictionary
var attack_target: CharacterBody3D
var attack_recovery: float = 0.0
const InfectedHorde = preload("res://codigo/inimigos/infected_horde_3d.gd")
var infected_horde = InfectedHorde.new()
const InfectedIntensity = preload("res://codigo/inimigos/infected_intensity_3d.gd")
const VoxelSurvivorVisual = preload("res://codigo/jogador/voxel_survivor_visual.gd")
const VoxelInfectedVisual = preload("res://codigo/jogador/voxel_infected_visual.gd")
var voxel_visual: Node3D
# Weak presentation reference only; never keeps a defeated actor alive.
var finish_support_target: WeakRef
# Local visual-only contact certificate. Never serialized to snapshots.
var visual_floor_tick := -1
var visual_floor_position := Vector3.ZERO
var visual_floor_normal := Vector3.ZERO
var visual_floor_shape: CollisionShape3D

func _record_visual_floor_contact() -> void:
	visual_floor_tick = -1
	visual_floor_position = global_position
	visual_floor_normal = Vector3.ZERO
	visual_floor_shape = null
	if not is_on_floor():
		visual_floor_tick = Engine.get_physics_frames()
		return
	var normal := get_floor_normal()
	# Reject contact with other characters. A snap without a reported
	# world slide collision must fall back to the original ray probe.
	for i in range(get_slide_collision_count()):
		var slide := get_slide_collision(i)
		for j in range(slide.get_collision_count()):
			var collider := slide.get_collider(j) as CollisionObject3D
			if is_instance_valid(collider) and (collider.collision_layer&1)!=0 and slide.get_normal(j).dot(normal)>0.9999:
				visual_floor_normal = normal
				# Explicit opt-in: the level author certifies an unobstructed
				# top face. Untagged geometry always uses the ray fallback.
				if collider is StaticBody3D and collider.get_meta(&"visual_clear_top",false)==true:
					visual_floor_shape = slide.get_collider_shape(j) as CollisionShape3D
				visual_floor_tick = Engine.get_physics_frames()
				return
var legacy_infected_extras: Array[Sprite3D] = []
var legacy_weapon_layers := 1
var legacy_weapon_shadow := GeometryInstance3D.SHADOW_CASTING_SETTING_ON
var status_cue: Label3D
var feedback_detailed := false

# The original label's text and visibility remain the replicated contract.
# Rendering policy is local, so the client's F1 setting cannot change snapshots.
func refresh_infected_feedback(detailed: bool) -> void:
	feedback_detailed = detailed
	if is_player or not is_instance_valid(status):
		return
	var show_name := detailed and active and status.visible and infected_type!="special" and not attack_pending and alert_state!="confirm" and knockdown_time<=0.0
	var target_layers := 1 if show_name else 0
	if status.layers!=target_layers:
		status.layers = target_layers
	var alpha := 1.0 if show_name else 0.0
	if status.modulate.a!=alpha:
		status.modulate.a = alpha
	if status.outline_modulate.a!=alpha:
		status.outline_modulate.a = alpha
	if not is_instance_valid(status_cue):
		return
	var cue := ""
	var tint := Color.WHITE
	var height := 0.95 if infected_type=="crawler" else 1.60
	if active and status.visible:
		if knockdown_time>0.0:
			cue = "E"
			tint = Color("#eee5c6")
			height = 0.48
		elif attack_pending:
			cue = "!"
			tint = Color("#ff9b82")
		elif alert_state=="confirm":
			cue = "?"
			tint = Color("#ffe0a1")
	if status_cue.text!=cue:
		status_cue.text = cue
	if status_cue.modulate!=tint:
		status_cue.modulate = tint
	if status_cue.position.y!=height:
		status_cue.position.y = height
	if status_cue.visible==cue.is_empty():
		status_cue.visible = not cue.is_empty()

func _ready() -> void:
	super._ready()
	floor_snap_length = 0.3
	floor_constant_speed = true
	if is_player:
		health = int(ceil(home.session.health))
	else:
		attack_profile = InfectedCombat.for_type(infected_type)
		# Special infected have two legacy claw billboards.
		for child in get_children():
			if child is Sprite3D:
				legacy_infected_extras.append(child)
	set_voxel_visual(true)
	if not is_player:
		status.pixel_size = 0.0045
		status.outline_size = 5
		if infected_type!="special":
			status_cue = Label3D.new()
			status_cue.name = "CombatCue"
			status_cue.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			status_cue.font_size = 32
			status_cue.pixel_size = 0.0075
			status_cue.outline_size = 6
			status_cue.outline_modulate = Color("#191815")
			status_cue.visible = false
			add_child(status_cue)
		refresh_infected_feedback(false)

func set_voxel_visual(enabled: bool) -> void:
	# The same sprite remains the animation clock and fallback presentation.
	if not is_instance_valid(sprite):
		return
	if enabled and voxel_visual == null:
		if is_player:
			voxel_visual = VoxelSurvivorVisual.new()
			voxel_visual.name = "VoxelSurvivor"
		else:
			voxel_visual = VoxelInfectedVisual.new()
			voxel_visual.name = "VoxelInfected"
			voxel_visual.infected_kind = infected_type
			var appearance_seed := str(get_meta("id","")).hash()
			voxel_visual.appearance_variant = posmod(appearance_seed,3)
			voxel_visual.outfit_variant = posmod(floori(float(appearance_seed)/3.0),4)
		voxel_visual.actor = self
		add_child(voxel_visual)
		if weapon != null:
			legacy_weapon_layers = weapon.layers
			legacy_weapon_shadow = weapon.cast_shadow
	if voxel_visual != null:
		voxel_visual.visible = enabled
		voxel_visual.set_physics_process(enabled)
		if not enabled:
			voxel_visual.reset_terrain_contact()
			voxel_visual.reset_secondary_motion()
	sprite.visible = not enabled
	for extra in legacy_infected_extras:
		extra.visible = not enabled
	var contact_shadow := get_node_or_null("GroundingShadow") as Node3D
	if contact_shadow != null:
		contact_shadow.visible = not enabled
	if weapon != null:
		weapon.layers = 0 if enabled else legacy_weapon_layers
		weapon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if enabled else legacy_weapon_shadow

func voxel_melee_equipped() -> bool:
	return home != null and home.session.has_weapon("melee")

func voxel_dodge_pose() -> Vector4:
	if home == null or home.player != self or home.combat == null or not active or stun_time>0.0 or home.combat.dodge_remaining<=0.0:
		return Vector4.ZERO
	var direction: Vector3 = home.combat.dodge_direction
	return Vector4(direction.x,direction.y,direction.z,clampf(home.combat.dodge_remaining/0.28,0.0,1.0))

func voxel_hurt_phase(fallback: float) -> float:
	if home != null and home.player == self and stun_time>0.0:
		return clampf(1.0-stun_time/0.22,0.0,1.0)
	return fallback

func voxel_context_action_pose() -> Vector2:
	# Presentation-only: x identifies action, y is normalized progress.
	if home == null or home.player != self or home.combat == null or not active or stun_time>0.0:
		return Vector2.ZERO
	if home.combat.reload_remaining>0.0:
		return Vector2(1.0,clampf(1.0-home.combat.reload_remaining/maxf(home.session.reload_duration(),0.001),0.0,1.0))
	if home.combat.mode=="finish" and home.combat.action_remaining>0.0:
		return Vector2(2.0,clampf(1.0-home.combat.action_remaining/maxf(home.session.execution_duration(),0.001),0.0,1.0))
	return Vector2.ZERO

func voxel_finish_visual_distance() -> float:
	if home == null or home.player != self or home.combat.mode!="finish" or not is_instance_valid(home.combat.action_target):
		return 1.0
	var offset: Vector3 = home.combat.action_target.global_position-global_position
	return Vector2(offset.x,offset.z).length()

func voxel_finish_visual_anchor() -> Node3D:
	if home == null or home.player != self or not active or stun_time>0.0 or home.combat.mode!="finish" or home.combat.action_remaining<=0.0:
		return null
	var target = home.combat.action_target
	if not is_instance_valid(target) or not target.active or not is_instance_valid(target.voxel_visual) or not target.voxel_visual.visible:
		return null
	return target.voxel_visual.torso

func voxel_finish_visual_bounds() -> Array[AABB]:
	var bounds: Array[AABB] = []
	if home == null or home.player != self or not active:
		finish_support_target = null
		return bounds
	var anchor := voxel_finish_visual_anchor()
	if is_instance_valid(anchor):
		finish_support_target = weakref(home.combat.action_target)
	var support_actor = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(support_actor) or not support_actor.active or not is_instance_valid(support_actor.voxel_visual) or not support_actor.voxel_visual.visible:
		finish_support_target = null
		return bounds
	var target = support_actor.voxel_visual
	# Retain the occupied support area through cancellation and visual rise.
	# Release on disappearance, distance, or completed standing transition.
	if support_actor.global_position.distance_to(global_position)>2.0 or (support_actor.knockdown_time<=0.0 and target.collapse_progress<=0.0):
		finish_support_target = null
		return bounds
	for part: MeshInstance3D in target.enemy_meshes:
		if is_instance_valid(part) and part.is_visible_in_tree():
			bounds.append(part.global_transform*part.get_aabb())
	return bounds

func voxel_finish_predicted_bounds() -> Array[AABB]:
	# Approximate early rise envelopes from the current articulated mesh.
	# This predicts rigid pelvis motion, not future joint IK or physics.
	# Only the tracked finish target is sampled, in a short preparation window.
	var result: Array[AABB] = []
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(target) or not target.active or not is_instance_valid(target.voxel_visual):
		return result
	if target.knockdown_time>0.40 or global_position.distance_to(target.global_position)>0.75:
		return result
	var rig = target.voxel_visual
	if rig.infected_kind=="crawler" or not rig.visible or rig.collapse_progress<0.55 or rig.impact_direction.length_squared()<0.001:
		return result
	var basis: Basis = rig.body.global_basis
	var fall: Vector3 = basis.inverse()*rig.impact_direction
	fall.y = 0.0
	fall = fall.normalized()
	var away: Vector3 = basis.inverse()*(target.global_position-global_position)
	away.y = 0.0
	if fall.length_squared()<0.001 or away.length_squared()<0.001:
		return result
	away = away.normalized()
	var turn := clampf(fall.signed_angle_to(away,Vector3.UP),-1.85,1.85) if fall.dot(away)<-0.3 else 0.0
	if rig.rise_clearance_latched:
		turn = rig.rise_clearance_turn
	var inverse: Transform3D = rig.pelvis.global_transform.affine_inverse()
	for future in [0.08,0.16,0.25]:
		if future<=1.0-rig.collapse_progress:
			continue
		var direction := fall.rotated(Vector3.UP,turn*pow(smoothstep(0.0,0.45,future),0.55))
		var rotation := Basis(Vector3(direction.z,0,-direction.x),PI*0.5*smoothstep(0.0,1.0,1.0-future))
		var predicted: Transform3D = rig.body.global_transform*Transform3D(rotation,rig.pelvis.position)
		var sample: Array[AABB] = []
		var bottom := INF
		for part: MeshInstance3D in rig.enemy_meshes:
			if is_instance_valid(part) and part.is_visible_in_tree():
				var box := (predicted*inverse*part.global_transform)*part.get_aabb()
				bottom = minf(bottom,box.position.y)
				sample.append(box)
		for box in sample:
			box.position.y += target.global_position.y-bottom+0.003
			if box.position.y<global_position.y+0.16:
				result.append(box)
	return result

func voxel_finish_support_rising() -> bool:
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	return is_instance_valid(target) and target.active and target.knockdown_time<=0.0 and is_instance_valid(target.voxel_visual) and target.voxel_visual.collapse_progress>0.0

func voxel_finish_upper_clearance() -> Vector3:
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(target) or not target.active or not is_instance_valid(target.voxel_visual):
		return Vector3.ZERO
	if target.knockdown_time>0.18 or (target.knockdown_time<=0.0 and target.voxel_visual.collapse_progress<=0.0):
		return Vector3.ZERO
	var away: Vector3 = global_position-target.global_position
	away.y = 0.0
	var distance := away.length()
	if distance<0.001 or distance>1.1:
		return Vector3.ZERO
	var weight := 1.0-smoothstep(0.55,1.1,distance)
	if target.knockdown_time>0.0:
		weight *= 1.0-smoothstep(0.0,0.18,target.knockdown_time)
	else:
		weight *= smoothstep(0.0,0.22,target.voxel_visual.collapse_progress)
	return away.normalized()*weight

func voxel_finish_uphill_weight() -> float:
	# Height difference also matters across flat stair treads.
	if not is_on_floor():
		return 0.0
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(target):
		return 0.0
	return smoothstep(0.01,0.08,target.global_position.y-global_position.y)

func voxel_finish_arm_clearance_mix() -> float:
	# Close head-first recovery needs a tucked elbow rather than the
	# extended retreat used for other recovery directions.
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(target) or not is_instance_valid(target.voxel_visual):
		return 0.0
	var away: Vector3 = target.global_position-global_position
	away.y = 0.0
	var distance := away.length()
	if distance<0.001:
		return 0.0
	var toward: float = -target.voxel_visual.impact_direction.dot(away.normalized())
	return smoothstep(0.3,0.8,toward)*(1.0-smoothstep(0.55,0.75,distance))

func voxel_finish_arm_clearance_side() -> float:
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(target) or not is_instance_valid(target.voxel_visual) or not is_instance_valid(voxel_visual):
		return 0.0
	var rig = target.voxel_visual
	var away: Vector3 = target.global_position-global_position
	away.y = 0.0
	if away.length_squared()<0.000001:
		return 0.0
	# Predict the initial head sweep in the same frame as the rise animation.
	var basis: Basis = rig.body.global_basis
	var fall: Vector3 = basis.inverse()*rig.impact_direction
	fall.y = 0.0
	var safe: Vector3 = basis.inverse()*away.normalized()
	safe.y = 0.0
	if fall.length_squared()<0.001 or safe.length_squared()<0.001:
		return 0.0
	fall = fall.normalized()
	var turn: float = rig.rise_clearance_turn if rig.rise_clearance_latched else clampf(fall.signed_angle_to(safe.normalized(),Vector3.UP),-1.85,1.85)
	var sweep: Vector3 = voxel_visual.body.global_basis.inverse()*(basis*fall.rotated(Vector3.UP,turn*0.30))
	return signf(sweep.x)

func voxel_finish_support_prebrace() -> bool:
	# When the head fell away, the legs sweep toward us during recovery.
	var target = finish_support_target.get_ref() if finish_support_target != null else null
	if not is_instance_valid(target) or not target.active or not is_instance_valid(target.voxel_visual):
		return false
	if target.knockdown_time>0.35 or (target.knockdown_time<=0.0 and target.voxel_visual.collapse_progress<=0.0):
		return false
	var away: Vector3 = target.global_position-global_position
	away.y = 0.0
	return away.length()<0.75 and away.length_squared()>0.001 and target.voxel_visual.impact_direction.dot(away.normalized())>0.65

func voxel_rise_arm_bounds() -> Array[AABB]:
	var result: Array[AABB] = []
	if voxel_rise_clearance_direction()==Vector3.ZERO:
		return result
	var player = home.player
	if not is_instance_valid(player.voxel_visual):
		return result
	var rig = player.voxel_visual
	for i in range(2):
		for mesh: MeshInstance3D in [rig.shoulders[i].get_node("Sleeve"),rig.forearms[i].get_node("Forearm"),rig.hands[i].get_node("Glove")]:
			result.append(mesh.global_transform*mesh.get_aabb())
	return result

func voxel_rise_boot_bounds() -> Array[AABB]:
	var result: Array[AABB] = []
	if voxel_rise_clearance_direction()==Vector3.ZERO:
		return result
	var player = home.player
	if not is_instance_valid(player.voxel_visual):
		return result
	for foot in player.voxel_visual.feet:
		var boot: MeshInstance3D = foot.get_node("Boot")
		result.append(boot.global_transform*boot.get_aabb())
	return result

func voxel_rise_clearance_direction() -> Vector3:
	# Only the recently interrupted finish target, not the entire crowd.
	if home==null or not active or not ("player" in home):
		return Vector3.ZERO
	var player = home.player
	if not is_instance_valid(player) or player==self or not ("finish_support_target" in player):
		return Vector3.ZERO
	if player.finish_support_target==null or player.finish_support_target.get_ref()!=self:
		return Vector3.ZERO
	var away: Vector3 = global_position-player.global_position
	away.y = 0.0
	if away.length()>1.1 or away.length_squared()<0.000001:
		return Vector3.ZERO
	return away.normalized()

func voxel_melee_pose_kind() -> String:
	# Only the survivor whose combat controller is represented by this rig.
	if home == null or home.player != self:
		return ""
	if home.combat.mode == "charge":
		return "charge"
	if home.combat.swing_remaining > 0.0:
		return str(home.combat.swing_kind)
	return ""

func voxel_attack_phase(fallback: float) -> float:
	if home != null and home.combat.swing_remaining > 0.0:
		# Presentation follows the existing combat timer and does not change it.
		return clampf(1.0-home.combat.swing_remaining/0.38,0.0,1.0)
	if home != null and home.combat.mode == "charge":
		return 0.22
	return fallback

func is_crouching() -> bool:
	return Input.is_key_pressed(KEY_CTRL) if controlled_locally else network_input.get("crouch", false) == true

func knock_down(seconds: float) -> void:
	super.knock_down(minf(seconds, 0.35) if infected_type == "special" else seconds)
	cooldown = maxf(cooldown, knockdown_time + 0.3)

func take_damage(amount: int) -> void:
	if not active or amount <= 0 or not home.authoritative:
		return
	if is_player:
		# Campaign owns health: never subtract here AND in its callback.
		home.combat.interrupt()
		home.on_player_damaged(amount)
		health = int(ceil(home.session.health))
		stun_time = 0.22
		attack_pending = false
		attack_time = 0.0
	else:
		health = maxi(0, health - amount)
		if infected_type != "special":
			stun_time = 0.22
			attack_pending = false
			attack_time = 0.0
		# Damage alone supplies no attacker position. Never pursue an old/default point.
		if can_see_player():
			_remember_visible_target()
			alert_state = "chase"
		elif alert_state == "idle":
			_begin_investigation(global_position, 0.0)
	if is_instance_valid(sprite):
		sprite.modulate = Color("#ff8d88")
	if health == 0:
		active = false
		attack_pending = false
		if is_player:
			home.player_died()

func can_see_player() -> bool:
	if not is_instance_valid(home.player) or not home.player.active:
		return false
	var offset: Vector3 = home.player.global_position - global_position
	if absf(offset.y) > 1.4:
		return false
	var sight: float = home.sight_range(infected_type) if home.has_method("sight_range") else 7.5
	var target_crouched: bool = home.target_crouched() if home.has_method("target_crouched") else home.player.is_crouching()
	if target_crouched:
		if offset.length() > 0.75 and aim_direction.dot(offset.normalized()) < 0.1:
			return false
		if home.session.has_skill("stealth_2"):
			sight *= 0.65
	if Vector2(offset.x, offset.z).length() > sight:
		return false
	var height := Vector3(0, 0.4, 0)
	var ray := PhysicsRayQueryParameters3D.create(global_position + height, home.player.global_position + height, 1)
	return get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

func _remember_visible_target() -> void:
	_search_last_sighting = false
	investigation_target = home.player.global_position
	memory_time = 4.0
	investigation_arrived = false
	investigation_noise_strength = 0.0
	investigation_scan_time = 0.0

func _begin_investigation(origin: Vector3, strength: float, last_sighting: bool = false) -> void:
	_noise_turn_pending = false
	_search_last_sighting = last_sighting
	alert_state = "investigate"
	investigation_target = origin
	investigation_arrived = false
	investigation_scan_time = 0.0
	investigation_noise_strength = strength
	# Use actual investigation speed, including crawlers. Bound unreachable trips.
	var distance: float = Vector2(global_position.x - origin.x, global_position.z - origin.z).length()
	memory_time = clampf(distance / minf(chase_speed, 0.85) * 1.5 + 6.0, 6.0, 90.0)

func hear_noise(origin: Vector3, radius: float) -> void:
	if not home.authoritative or not active or not origin.is_finite() or not is_finite(radius) or radius <= 0.0:
		return
	var distance: float = global_position.distance_to(origin)
	if distance > radius or alert_state in ["chase", "confirm"] or attack_pending:
		return
	# Remaining audible radius approximates stimulus strength. A quiet step
	# cannot immediately divert an infected already investigating a loud sound.
	var strength: float = radius - distance
	if alert_state == "investigate" and strength < investigation_noise_strength:
		return
	var refocus := not is_player and alert_state == "investigate" and (investigation_arrived or _noise_turn_pending)
	if refocus and not _search_last_sighting:
		var shift := origin - investigation_target
		shift.y = 0.0
		# Keep the scan and its remaining time for repeats at the same spot.
		if shift.length_squared() <= 0.02:
			return
	_begin_investigation(origin, strength)
	_noise_turn_pending = refocus

func receive_horde_alert(origin: Vector3) -> void:
	# An ally's alarm is only a local stimulus, not a shared player position.
	var scanning := alert_state == "investigate" and _search_last_sighting and investigation_arrived
	if is_player or not active or not home.authoritative or (alert_state != "idle" and not scanning) or attack_pending:
		return
	if infected_horde.can_receive(self, origin):
		_begin_investigation(origin, 1.0)

var _bypass: Array[Vector3] = []
var _bypass_goal := Vector3.ZERO
var _corner_side := 0.0
var _corner_remaining := 0.0

# Probe a short, supported L around a low edge. Never move the body here.
func _edge_route(desired: Vector3, delta: float) -> Vector3:
	var raised := global_transform.translated(Vector3.UP * 0.015)
	var chasing := alert_state == "chase"
	var hit := KinematicCollision3D.new()
	var probe := desired * (chase_speed * delta + 0.015)
	var obstacle := chasing and test_move(raised, probe, hit) and hit.get_collider() is StaticBody3D and hit.get_normal().y < cos(floor_max_angle)
	if obstacle and _wide_step(probe):
		_bypass.clear()
		return desired
	if chasing and not _bypass.is_empty() and (_bypass_goal - global_position).dot(desired) <= 0.0:
		_bypass.clear()
	if _bypass.is_empty() and (obstacle or (not chasing and is_on_wall())):
		var front := -hit.get_normal() if obstacle else -get_wall_normal()
		front.y = 0.0
		front = front.normalized()
		if front.dot(desired) > 0.0 and test_move(raised, front * 0.12):
			var side := Vector3.UP.cross(front)
			if side.dot(desired) < 0:
				side = -side
			for sign_value: float in [1.0, -1.0]:
				var lateral := side * sign_value * 0.9 - front * 0.06
				var corner := raised.translated(lateral)
				var across := front * 0.95
				if test_move(raised, lateral) or test_move(corner, across):
					continue
				if not test_move(corner, Vector3.DOWN * 0.04) or not test_move(corner.translated(across), Vector3.DOWN * 0.04):
					continue
				_bypass_goal = investigation_target
				_bypass.append(corner.origin)
				_bypass.append(corner.origin + across)
				break
	while not _bypass.is_empty():
		var leg := _bypass[0] - global_position
		leg.y = 0
		if leg.length() < (maxf(0.025, chase_speed * delta * 0.65) if chasing else 0.025):
			_bypass.pop_front()
			continue
		var next := leg.normalized() * (probe.length() if chasing else 0.04)
		if test_move(raised, next) or not test_move(raised.translated(next), Vector3.DOWN * 0.04):
			_bypass.clear()
			break
		return leg.normalized()
	return Vector3.ZERO if obstacle else desired

func _enemy_direction(delta: float) -> Vector3:
	_corner_remaining = maxf(0.0, _corner_remaining - delta)
	var visible_target: bool = can_see_player()
	# Resolve sight before a nearby sound can change the field of view.
	var turn_to_noise := _noise_turn_pending
	_noise_turn_pending = false
	if not is_on_floor() or (visible_target and alert_state != "chase") or (not visible_target and (alert_state != "investigate" or investigation_target != _bypass_goal or memory_time <= delta)):
		_bypass.clear()
	if visible_target:
		_remember_visible_target()
		if infected_type == "runner" and alert_state != "chase":
			alert_state = "confirm"
			aim_at(investigation_target)
			confirm_time += delta
			if confirm_time < 0.55:
				return Vector3.ZERO
		alert_state = "chase"
		infected_horde.observe(self, true)
	else:
		infected_horde.observe(self, false)
		confirm_time = 0.0
		memory_time = maxf(0.0, memory_time - delta)
		investigation_noise_strength = maxf(0.0, investigation_noise_strength - delta * 2.0)
		if alert_state == "confirm" or memory_time == 0.0:
			if _search_last_sighting:
				_search_last_sighting = false
				investigation_arrived = false
				investigation_scan_time = 0.0
			alert_state = "idle"
		elif alert_state == "chase" and not attack_pending:
			# Last sighting is a fixed point, never the hidden survivor's current position.
			_begin_investigation(investigation_target, 0.0, true)
	if alert_state == "idle":
		infected_steering.reset()
		return Vector3.ZERO
	var offset: Vector3 = investigation_target - global_position
	offset.y = 0.0
	if visible_target and offset.length() <= float(attack_profile.reach) and cooldown <= 0.0 and not attack_pending:
		var director = InfectedIntensity.for_target(home.player)
		director.tick(home.player, delta)
		if not director.request(self, home.player):
			infected_steering.reset()
			return Vector3.ZERO
		attack_windup = float(attack_profile.windup)
		attack_time = attack_windup
		attack_pending = true
		cooldown = attack_windup + float(attack_profile.recovery)
		attack_target = home.player
		charge_direction = offset.normalized() if offset.length_squared() > 0.01 else aim_direction.normalized()
		aim_at(global_position + charge_direction)
		if charge_direction.length_squared() > 0.001:
			facing = Vector2(charge_direction.dot(Vector3(0.7071,0,-0.7071)),charge_direction.dot(Vector3(0.7071,0,0.7071)))
	if attack_pending:
		infected_steering.reset()
		return charge_direction * float(attack_profile.lunge) if attack_time <= 0.24 else Vector3.ZERO
	if attack_time > 0.0 or attack_recovery > 0.0:
		infected_steering.reset()
		return Vector3.ZERO
	if offset.length() < 0.35:
		infected_steering.reset()
		if not visible_target and alert_state == "investigate":
			if not investigation_arrived:
				investigation_arrived = true
				if turn_to_noise and not _search_last_sighting:
					aim_at(investigation_target)
				memory_time = minf(memory_time, 1.5 if _search_last_sighting else 6.0)
				investigation_noise_strength = 0.0
			var previous_scan := investigation_scan_time
			investigation_scan_time += delta
			if _search_last_sighting:
				var scan_controller := home.get("controller") as Node
				var scan_network := scan_controller.get("network") as Node if is_instance_valid(scan_controller) else null
				if home.authoritative and is_instance_valid(scan_network) and not scan_network.active:
					# Apply only this tick's arc, easing to rest at both bearings.
					var first := smoothstep(0.25, 0.5, investigation_scan_time) - smoothstep(0.25, 0.5, previous_scan)
					var second := smoothstep(0.5, 1.0, investigation_scan_time) - smoothstep(0.5, 1.0, previous_scan)
					var turn := (first - 2.0 * second) * PI / 4.0
					if turn != 0.0:
						aim_at(global_position + aim_direction.rotated(Vector3.UP, turn))
				elif investigation_scan_time >= 1.0 and previous_scan < 1.0:
					aim_at(global_position + aim_direction.rotated(Vector3.UP, -PI / 2.0))
				elif investigation_scan_time >= 0.5 and previous_scan < 0.5:
					aim_at(global_position + aim_direction.rotated(Vector3.UP, PI / 4.0))
			elif investigation_scan_time >= 0.75:
				investigation_scan_time -= 0.75
				aim_at(global_position + aim_direction.rotated(Vector3.UP, PI / 2.0))
		return Vector3.ZERO
	# During a confirmed sprint, probe the actual capsule before anticipating a wall.
	var desired: Vector3
	if visible_target and infected_type == "runner" and infected_steering.side == 0.0 and not is_on_wall():
		desired = offset.normalized()
	else:
		var controller := home.get("controller") as Node
		var network := controller.get("network") as Node if is_instance_valid(controller) else null
		var solo: bool = home.authoritative and is_instance_valid(network) and not network.active
		var preferred := _corner_side if solo and _corner_remaining > 0.0 else 0.0
		desired = infected_steering.direction(self, investigation_target, delta, preferred)
		if not solo or desired == Vector3.ZERO:
			_corner_remaining = 0.0
		elif infected_steering.side != 0.0:
			_corner_side = infected_steering.side
			_corner_remaining = 0.25
	desired = infected_horde.adjust(self, desired, infected_steering)
	if infected_type == "runner" and alert_state in ["investigate", "chase"] and is_on_floor():
		return _edge_route(desired, delta)
	return desired

func _attack_connects() -> bool:
	if not is_instance_valid(attack_target) or attack_target != home.player or not attack_target.active:
		return false
	var offset := attack_target.global_position - global_position
	return offset.length() < float(attack_profile.impact) and InfectedCombat.contains(charge_direction, offset, float(attack_profile.arc_dot)) and can_see_player()

func _player_motion() -> Vector3:
	sprinting = false
	crouching = is_crouching()
	if home.controls_blocked() or home.map_open or (home.has_method("player_action_locked") and home.player_action_locked()) or stun_time > 0.0:
		return Vector3.ZERO
	if home.combat.mode in ["finish", "stealth", "struggle"]:
		return Vector3.ZERO
	if not controlled_locally:
		var aim = network_input.get("aim", Vector3.ZERO)
		if aim is Vector3 and aim.is_finite() and Vector2(aim.x, aim.z).length_squared() > 0.001:
			aim_at(global_position + aim)
	var movement: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down") if controlled_locally else network_input.get("move", Vector2.ZERO)
	if not movement.is_finite():
		movement = Vector2.ZERO
	movement = movement.limit_length(1.0)
	var desired: Vector3 = world_to_walk(movement) * movement.length()
	var sprint_requested: bool = Input.is_key_pressed(KEY_SHIFT) if controlled_locally else network_input.get("sprint", false) == true
	if not sprint_requested or movement.length_squared() < 0.001:
		sprint_exhausted = false
	var speed: float = walk_speed * home.session.mobility_scale()
	if crouching:
		speed *= 0.5
	if home.combat.dodge_remaining > 0.0:
		return home.combat.dodge_direction * 9.5
	if home.combat.mode == "charge":
		speed *= 0.25
	elif home.combat.reload_remaining > 0.0 or home.combat.swing_remaining > 0.0:
		speed *= 0.4
	elif sprint_requested and not crouching and not sprint_exhausted and home.session.stamina > 0.0 and movement.length_squared() > 0.0:
		sprinting = true
		speed *= 1.65
	if is_on_floor() and home.has_method("flood_mobility"):
		speed*=home.flood_mobility(global_position)
	return desired * speed

# A rounded capsule first touches a step on its steep lip. Only ease
# the slope limit when a full foothold exists behind that same lip.
func _wide_step(motion: Vector3) -> bool:
	var hit := KinematicCollision3D.new()
	if not test_move(global_transform, motion, hit) or not hit.get_collider() is StaticBody3D:
		return false
	var normal := hit.get_normal()
	if normal.y >= cos(floor_max_angle) or normal.y < 0.5:
		return false
	var inward := -Vector3(normal.x, 0, normal.z).normalized()
	var point := hit.get_position() + inward * 0.48
	var from := Vector3(point.x, global_position.y + STEP_HEIGHT, point.z)
	var ray := PhysicsRayQueryParameters3D.create(from, from - Vector3.UP * STEP_HEIGHT, 1)
	var top := get_world_3d().direct_space_state.intersect_ray(ray)
	return not top.is_empty() and top.collider == hit.get_collider() and top.normal.y >= cos(floor_max_angle) and top.position.y > global_position.y + 0.005

func _try_step(delta: float) -> void:
	# Infected can wait for a physical contact before attempting a step.
	# The player's immediate step response remains unchanged.
	if not is_player and infected_type != "runner" and not is_on_wall():
		return
	var motion := Vector3(velocity.x, 0, velocity.z) * delta
	if not is_on_floor() or velocity.y > 0.1 or motion.length_squared() < 0.000001 or not test_move(global_transform, motion):
		return
	var raised: Transform3D = global_transform.translated(Vector3.UP * STEP_HEIGHT)
	if test_move(global_transform, Vector3.UP * STEP_HEIGHT) or test_move(raised, motion):
		return
	if not is_player and infected_type != "runner":
		# Sample the flat top ahead of the rounded capsule lip, not the edge normal.
		var probe := global_position + motion + motion.normalized() * 0.26
		var ray := PhysicsRayQueryParameters3D.create(probe + Vector3.UP * (STEP_HEIGHT + 0.02), probe - Vector3.UP * 0.02, 1)
		var top := get_world_3d().direct_space_state.intersect_ray(ray)
		if not top.is_empty() and top.normal.y >= cos(floor_max_angle):
			var lift: float = top.position.y - global_position.y + 0.005
			if lift > 0.005 + safe_margin + absf(velocity.y) * delta and lift <= STEP_HEIGHT and not test_move(global_transform, Vector3.UP * lift) and not test_move(global_transform.translated(Vector3.UP * lift), motion):
				global_position.y += lift
				velocity.y = 0.0
				return
	var landing := KinematicCollision3D.new()
	var advanced: Transform3D = raised.translated(motion)
	if not test_move(advanced, Vector3.DOWN * (STEP_HEIGHT + 0.02), landing):
		return
	if landing.get_normal().y < cos(floor_max_angle):
		return
	var destination: Vector3 = advanced.origin + landing.get_travel()
	var rise: float = destination.y - global_position.y
	if rise > 0.005 and rise <= STEP_HEIGHT:
		# Swept capsule checks prevent climbing walls or passing through ceilings.
		if is_player:
			global_position = destination
		else:
			global_position.y = destination.y
		velocity.y = 0.0

func _physics_process(delta: float) -> void:
	if home.simulation_paused() or not home.authoritative:
		return
	cooldown = maxf(0.0, cooldown - delta)
	stun_time = maxf(0.0, stun_time - delta)
	knockdown_time = maxf(0.0, knockdown_time - delta)
	if not is_player:
		attack_time = maxf(0.0, attack_time - delta)
		attack_recovery = maxf(0.0, attack_recovery - delta)
		infected_horde.tick(delta)
		if active and is_instance_valid(home.player) and home.player.has_meta(InfectedIntensity.META):
			InfectedIntensity.for_target(home.player).tick(home.player, delta)
		if not attack_pending:
			attack_target = null
	footstep_remaining = maxf(0.0, footstep_remaining - delta)
	var desired := Vector3.ZERO
	if active:
		if is_player:
			desired = _player_motion()
		elif knockdown_time <= 0.0 and stun_time <= 0.0:
			desired = _enemy_direction(delta) * (chase_speed if alert_state == "chase" else minf(chase_speed, 0.85))
			if desired.length_squared() > 0.01 and not attack_pending:
				aim_at(global_position + desired)
			if attack_pending and attack_time <= 0.12:
				attack_pending = false
				attack_recovery = float(attack_profile.pause)
				desired = Vector3.ZERO
				if _attack_connects():
					last_attacker = home.player
					if home.has_method("enemy_attack"):
						home.enemy_attack(self)
					elif not home.combat.receive_attack(self, 20 if infected_type == "special" else 12):
						home.player.take_damage(20 if infected_type == "special" else 12)
	velocity.x = desired.x
	velocity.z = desired.z
	velocity.y = -0.5 if is_on_floor() else maxf(-35.0, velocity.y - 18.0 * delta)
	var before: Vector3 = global_position
	var slope := floor_max_angle
	if not is_player and infected_type == "runner" and is_on_floor() and desired.length_squared() > 0.0 and _wide_step(desired * delta):
		floor_max_angle = PI / 3.0
	_try_step(delta)
	var stepped := is_player and global_position != before
	if stepped:
		velocity = Vector3.DOWN * 0.5
	move_and_slide()
	if stepped:
		velocity.x = desired.x
		velocity.z = desired.z
	floor_max_angle = slope
	if not is_player and is_instance_valid(voxel_visual) and voxel_visual.crowd_ground_enabled:
		_record_visual_floor_contact()
	var movement: Vector3 = global_position - before
	var moved: bool = Vector2(movement.x, movement.z).length() > 0.002
	if is_player:
		sprinting = sprinting and moved and stun_time <= 0.0
		if sprinting:
			home.session.stamina = maxf(0.0, home.session.stamina - home.session.effort_cost("sprint") * delta)
			if home.session.stamina <= 0.0:
				sprint_exhausted = true
				home._show_notice("Vigor esgotado. Solte a corrida para recuperar o fôlego.")
		if moved and footstep_remaining <= 0.0:
			footstep_remaining = 0.5 if sprinting else 0.7
			var radius: float = 6.0 if sprinting else (0.4 if home.session.has_skill("stealth_1") else 0.8) if crouching else 1.5
			home.emit_noise(global_position, radius)
	var state := locomotion_state(moved, is_player and sprinting, is_player and crouching)
	if attack_time > 0.0:
		state = "attack"
	if stun_time > 0.0 or knockdown_time > 0.0 or not active:
		state = "hurt"
	if is_instance_valid(sprite):
		var travel := Vector2(movement.x, movement.z)
		var reversing := sprite.speed_scale < 0.0
		animate_actor(state, facing, travel.length() / maxf(delta, 0.000001))
		if is_player and GAIT_SPEEDS.has(state):
			# Keep aim fixed. Hysteresis prevents flicker near a diagonal retreat.
			var alignment := travel.normalized().dot(Vector2(aim_direction.x, aim_direction.z))
			if alignment < (-0.4 if reversing else -0.6):
				sprite.speed_scale = -absf(sprite.speed_scale)
	if is_player:
		_present_survivor(state, Vector2(movement.x, movement.z), delta)
	if not is_player:
		sprite.rotation.z = PI / 2.0 if knockdown_time > 0.0 or not active else 0.0
		sprite.position.y = 0.28 if knockdown_time > 0.0 or not active else 0.9 if infected_type == "special" else 0.31 if infected_type == "crawler" else 0.61
		if infected_type == "special":
			sprite.position.x = charge_direction.x * (0.15 if attack_pending and attack_time > 0.24 else 0.0)
			sprite.position.z = charge_direction.z * (0.15 if attack_pending and attack_time > 0.24 else 0.0)
			status.text = ""
			status.visible = false
		else:
			status.text = "! GOLPE" if attack_pending else "! CONFIRMANDO" if alert_state == "confirm" else "CAÍDO • [Espaço/E] finalizar" if knockdown_time > 0.0 else ("CORREDOR" if infected_type == "runner" else "RASTEJANTE" if infected_type == "crawler" else "ANDARILHO")
	if not is_player:
		refresh_infected_feedback(feedback_detailed)
	if stun_time <= 0.0 and is_instance_valid(sprite):
		sprite.modulate = Color.WHITE if is_player else Color("#e4b4a0") if infected_type == "runner" else Color("#aab9cb") if infected_type == "crawler" else Color("#c0c8a6")
	if weapon != null:
		weapon.visible = active and attack_time <= 0.0 and home.session.has_weapon("melee")
		weapon.position = Vector3(aim_direction.x * 0.30, 0.48, aim_direction.z * 0.30)

func _update_weapon_pose() -> void:
	# The hidden sprite clocks the voxel rig but must not move the legacy weapon.
	if is_instance_valid(sprite) and sprite.visible:
		super._update_weapon_pose()

# Presentation only. An interchangeable rig can consume these channels without root motion.
signal presence_changed(pose: Dictionary)
var _breath_phase := 0.0
var _balance_phase := 0.0
var _rest_weight := 0.0
var _effort := 0.0
var _lean := Vector2.ZERO
var _previous_speed := Vector2.ZERO
var _duck := 0.0
var _attention := Vector3.ZERO

func voxel_crouch_weight() -> float:
	return smoothstep(0.0, 1.0, _duck)

func _breath_at(phase: float) -> float:
	var t := fposmod(phase, 1.0)
	return smoothstep(0.0, 0.58, t) if t < 0.58 else 1.0 - smoothstep(0.58, 1.0, t)

func _present_survivor(state: String, travel: Vector2, delta: float) -> void:
	var grounded := is_on_floor()
	var normal := get_floor_normal() if grounded else Vector3.UP
	var speed := travel / maxf(delta, 0.00001)
	var free := active and state in ["idle", "walk", "run", "crouch_idle", "crouch_walk"] and grounded
	var calm: bool = free and state == "idle" and home.combat.reload_remaining <= 0.0 and home.combat.swing_remaining <= 0.0 and home.combat.mode not in ["charge", "finish", "stealth", "struggle"] and home.combat.dodge_remaining <= 0.0
	if not active:
		_effort = 0.0
		_attention = Vector3.ZERO
		_breath_phase = 0.0
		_balance_phase = 0.0
	else:
		_effort = move_toward(_effort, 1.0 if sprinting else 0.0, delta * (1.4 if sprinting else 0.22))
		_breath_phase = fposmod(_breath_phase + delta / (3.6 - 1.5 * _effort + 0.15 * sin(_balance_phase)), 1.0)
		_balance_phase = fposmod(_balance_phase + TAU * delta / 7.3, TAU)
		_attention = aim_direction if _attention.is_zero_approx() else _attention.lerp(aim_direction, 1.0 - exp(-13.0 * delta)).normalized()
	_rest_weight = move_toward(_rest_weight, 1.0 if calm else 0.0, delta * 3.0) if free else 0.0
	_duck = move_toward(_duck, float(crouching), delta * 5.0) if free else 0.0
	var impulse := ((speed - _previous_speed) / maxf(walk_speed, 0.01)).limit_length()
	_lean = (_lean * exp(-9.0 * delta) + impulse).limit_length() if free else Vector2.ZERO
	_previous_speed = speed if free else Vector2.ZERO
	var chest := _rest_weight * _breath_at(_breath_phase - 0.04)
	var shift := _rest_weight * sin(_balance_phase) * (1.0 - _effort)
	if calm and _rest_weight > 0.5 and is_instance_valid(sprite) and sprite.visible and sprite.animation.begins_with("idle_"):
		# Vary the existing idle timing without moving the feet or scaling the atlas.
		sprite.speed_scale = 1.0 + _rest_weight * (0.32 * _effort + 0.16 * (2.0 * chest - 1.0) + 0.06 * shift)
	# Optional identity pivot at the waist, axes aligned with the actor. Never rotate the fall root.
	# Ease only the output so reversing mid-transition keeps the same progress.
	var duck_pose := voxel_crouch_weight()
	var torso := get_node_or_null("FallPivot/Presence") as Node3D
	var slope := Vector2(normal.x, normal.z).limit_length(0.5) if free else Vector2.ZERO
	if torso:
		torso.position = Vector3(0.012 * shift, 0.014 * chest - 0.16 * duck_pose, 0.0)
		var tilt := 0.065 * _lean + 0.12 * slope
		torso.rotation = Vector3(tilt.y, 0.0, -tilt.x - 0.018 * shift)
	presence_changed.emit({"state":state if active else "down", "grounded":grounded,
		"normal":normal, "travel":travel, "aim":_attention, "crouch":duck_pose, "lean":_lean,
		"abdomen":_rest_weight * _breath_at(_breath_phase), "chest":chest,
		"shoulders":_rest_weight * _breath_at(_breath_phase - 0.08), "balance":shift,
		"effort":_effort, "reload":active and home.combat.reload_remaining > 0.0})
