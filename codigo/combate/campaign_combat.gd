extends Node
## One combat owner per survivor/context. World ticks this node explicitly.
var world: Node3D
var observed_owner: CharacterBody3D
var owner_context_invalidated: bool = false
var authority_action_invalidated: bool = false
var inactive_action_invalidated: bool = false
var action_session_id: int = 0
var session_action_invalidated: bool = false
var effect_session_id: int = 0
var effect_context_invalidated: bool = false
var effect_inactive_invalidated: bool = false
var magazine: int = 4
var reload_remaining: float = 0.0
const MELEE_RELOAD_HINT := "Golpe bloqueado durante recarga"
var _melee_reload_hint_shown := false
var shot_cooldown: float = 0.0
var dodge_remaining: float = 0.0
var dodge_direction: Vector3 = Vector3.ZERO
var mode: String = "idle"
var counter_remaining: float = 0.0
var spread: float = 0.0
var swing_remaining: float = 0.0
var swing_pending: bool = false
var swing_kind: String = "normal"
var melee_cooldown: float = 0.0
var heavy_recovery: bool = false
var effort_remaining: float = 0.0
var charge_elapsed: float = 0.0
var charge_light_refund: float = 0.0
var melee_pose_owned: bool = false
var melee_pose_requested: bool = false
var melee_pose_sprite: AnimatedSprite3D
var counter_target_retired: bool = false
var counter_target: CharacterBody3D:
	set(value):
		counter_target = value
		counter_target_retired = false
var swing_target_retired: bool = false
var swing_target: CharacterBody3D:
	set(value):
		swing_target = value
		swing_target_retired = false
var dodge_elapsed: float = 0.0
var dodge_feedback_shown: bool = false
var dodge_counter_granted: bool = false
var dodge_counter_window: float = 0.0
var action_target_retired: bool = false
var action_target: CharacterBody3D:
	set(value):
		action_target = value
		action_target_retired = false
var action_remaining: float = 0.0
var struggle_presses: int = 0
var melee_weapon_id: String = ""
var melee_binding_invalidated: bool = false
var committed_melee_wear_scale: float = 1.0
var reload_weapon_id: String = ""
var reload_binding_invalidated: bool = false
var feedback_text: String = ""
var feedback_remaining: float = 0.0
var feedback_session_id: int = 0
var feedback_context_invalidated: bool = false
var impact_fx: MeshInstance3D
var impact_fx_remaining: float = 0.0
var impact_fx_duration: float = 0.0
var impact_fx_size: float = 0.0
var impact_fx_follows_owner: bool = false
var shot_trail: MeshInstance3D
var shot_trail_remaining: float = 0.0
const TIMER_EPSILON: float = 0.0000001
const HEAVY_CHARGE_DURATION: float = 0.4
const DURABILITY_EPSILON: float = 0.0000001
const CRITICAL_DURABILITY: float = 15.0
const CROUCHED_SPREAD_SCALE: float = 0.75
const SHOT_TRAIL_DURATION: float = 0.10
const SHOT_POSE_DURATION: float = 0.12
var shot_pose_remaining: float = 0.0
var shot_pose_direction: Vector3 = Vector3.ZERO
var reload_pose_duration: float = 0.0
var firearm_pose_sprite: AnimatedSprite3D
var firearm_pose_origin: Vector3 = Vector3.ZERO
const SFX_LIGHT = preload("res://assets/weapons/sfx/melee_light.wav")
const SFX_HEAVY = preload("res://assets/weapons/sfx/melee_heavy.wav")
const SFX_COUNTER = preload("res://assets/weapons/sfx/melee_counter.wav")
const SFX_MISS = preload("res://assets/weapons/sfx/melee_miss.wav")
const SFX_SHOT = preload("res://assets/weapons/sfx/firearm_shot.wav")
const SFX_RELOAD = preload("res://assets/weapons/sfx/reload_click.wav")
const SFX_SHOT_FLESH = preload("res://assets/weapons/sfx/shot_impact_flesh.wav")
const SFX_SHOT_SURFACE = preload("res://assets/weapons/sfx/shot_impact_surface.wav")
const SFX_RELOAD_OPEN = preload("res://assets/weapons/sfx/reload_open.wav")
const SFX_DODGE = preload("res://assets/weapons/sfx/dodge_evade.wav")
const SFX_PERFECT = preload("res://assets/weapons/sfx/dodge_perfect.wav")
const SFX_PUSH = preload("res://assets/weapons/sfx/push_contact.wav")
const SFX_EXECUTION = preload("res://assets/weapons/sfx/execution_finish.wav")
var combat_audio: AudioStreamPlayer3D
var contact_audio: AudioStreamPlayer3D
var handling_audio: AudioStreamPlayer3D

# Resolved effects can outlive their action, but not their owning session.
func _effect_session_changed() -> bool:
	return effect_session_id != 0 and (not is_instance_valid(world.session) or world.session.get_instance_id() != effect_session_id)

func _retire_inactive_effects() -> void:
	effect_inactive_invalidated = false
	_stop_sound()
	if impact_fx_follows_owner:
		_hide_impact()

func _sync_effect_session() -> void:
	if effect_inactive_invalidated:
		_retire_inactive_effects()
	if effect_context_invalidated or _effect_session_changed():
		effect_context_invalidated = false
		_hide_impact()
		_hide_shot_trail()
		_stop_sound()
	effect_session_id = world.session.get_instance_id() if is_instance_valid(world.session) else 0

# Both simulation and rendering must retire resolved presentation before
# their pause gates, without releasing a newly committed action's pose.
func _reconcile_effect_context() -> void:
	if not effect_inactive_invalidated and not effect_context_invalidated and not _effect_session_changed():
		return
	if not _has_pending_action():
		_release_firearm_pose()
	_sync_effect_session()

## Separate reusable voices keep the shot, contact and reload handling from cutting each other off.
## Cosmetic sound is independent of the AI's authoritative noise radius.
func _play_cue(voice: AudioStreamPlayer3D, node_name: String, stream: AudioStream, point: Vector3, volume: float) -> AudioStreamPlayer3D:
	if not _owner_context_ready() or not world.authoritative or not world.player.active:
		return voice
	_sync_effect_session()
	if not is_instance_valid(voice):
		voice = AudioStreamPlayer3D.new()
		voice.name = node_name
		voice.top_level = true
		# Match the elevated isometric camera without changing the world listener.
		# Keep inverse-distance attenuation and panning for resolved contact points.
		voice.unit_size = 20.0
		voice.max_distance = 64.0
		voice.volume_db = volume
		add_child(voice)
	voice.stop()
	voice.stream = stream
	voice.global_position = point
	# A pooled voice can alternate between impacts and other effects.
	voice.pitch_scale = 1.0
	if world.player.controlled_locally and stream in [SFX_LIGHT, SFX_HEAVY, SFX_COUNTER, SFX_SHOT_FLESH, SFX_SHOT_SURFACE, SFX_PUSH, SFX_EXECUTION]:
		var campaign_node := world.get_parent()
		var cues := campaign_node.get_node_or_null("AcousticCues") if campaign_node != null else null
		if cues != null and cues.has_method("impact_pitch") and campaign_node.network != null and not campaign_node.network.active:
			voice.pitch_scale = cues.impact_pitch(stream)
	voice.play()
	set_process(true)
	return voice

func _play_sound(stream: AudioStream, point: Vector3) -> void:
	combat_audio = _play_cue(combat_audio, "CombatAudio", stream, point, -8.0)

func _clear_voice(voice: AudioStreamPlayer3D) -> void:
	if is_instance_valid(voice):
		voice.stop()
		voice.stream = null
	_refresh_presentation_processing()

func _voice_has_stream(voice: AudioStreamPlayer3D) -> bool:
	return is_instance_valid(voice) and voice.stream != null

func _prune_finished_audio() -> void:
	# Use actual playback state, not the paused or accelerated simulation clock.
	for voice in [combat_audio, contact_audio, handling_audio]:
		if _voice_has_stream(voice) and not voice.playing:
			_clear_voice(voice)

func _sync_audio_positions() -> void:
	# Handling and movement cues originate on the survivor. Keep resolved
	# shots and contacts at the event position, even if the actor moves.
	var origin: Vector3 = world.player.global_position
	if _voice_has_stream(handling_audio):
		handling_audio.global_position = origin + Vector3.UP * 0.4
	if _voice_has_stream(combat_audio):
		if combat_audio.stream == SFX_MISS:
			combat_audio.global_position = origin + Vector3.UP * 0.4
		elif combat_audio.stream == SFX_DODGE or combat_audio.stream == SFX_PERFECT:
			combat_audio.global_position = origin + Vector3.UP * 0.5

func _stop_sound() -> void:
	_clear_voice(combat_audio)
	_clear_voice(contact_audio)
	_clear_voice(handling_audio)

func _bind_owner() -> void:
	if is_instance_valid(world) and is_instance_valid(world.player):
		observed_owner = world.player
		observed_owner.tree_exiting.connect(_owner_exiting)

func _unbind_owner() -> void:
	if is_instance_valid(observed_owner) and observed_owner.tree_exiting.is_connected(_owner_exiting):
		observed_owner.tree_exiting.disconnect(_owner_exiting)
	observed_owner = null

func _sync_owner_binding() -> void:
	if is_instance_valid(world.player) and world.player == observed_owner:
		return
	if not is_instance_valid(world.player) and not is_instance_valid(observed_owner):
		return
	# Retire the old actor's actions before accepting input for its replacement.
	_cancel_retired_actions()
	_unbind_owner()
	_bind_owner()

func _enter_tree() -> void:
	_bind_owner()

func _ready() -> void:
	set_process(false)

func _has_pending_action() -> bool:
	return mode != "idle" or swing_remaining > 0.0 or reload_remaining > 0.0 or dodge_remaining > 0.0 or counter_remaining > 0.0

# Once observed, a session handoff retires the pending action even if the
# original session returns before simulation reconciliation.
func _pending_session_changed() -> bool:
	# A read may observe a temporary handoff after the action has resolved.
	# Latch presentation invalidation independently of pending gameplay.
	if _owner_context_ready():
		if _effect_session_changed():
			effect_context_invalidated = true
		if _feedback_session_changed():
			feedback_context_invalidated = true
	if session_action_invalidated:
		return true
	if action_session_id == 0 or not _has_pending_action() or not _owner_context_ready():
		return false
	var current = world.session
	session_action_invalidated = not is_instance_valid(current) or current.get_instance_id() != action_session_id
	return session_action_invalidated

# Observe incapacitation without advancing an action from a HUD/render read.
# A later revival cannot resurrect an action seen on an inactive owner.
func _observe_inactive_owner() -> bool:
	if _owner_context_ready() and not world.player.active:
		if _has_pending_action():
			inactive_action_invalidated = true
		if feedback_remaining > 0.0:
			feedback_context_invalidated = true
		if effect_session_id != 0:
			effect_inactive_invalidated = true
	return inactive_action_invalidated

func _observe_replica() -> bool:
	if not is_instance_valid(world):
		return true
	if world.authoritative:
		return false
	# Only record invalidation here; replicas must not mutate gameplay state.
	if effect_session_id != 0:
		effect_context_invalidated = true
	if feedback_remaining > 0.0:
		feedback_context_invalidated = true
	if _has_pending_action():
		authority_action_invalidated = true
	return true

func _owner_exiting() -> void:
	if not _observe_replica():
		_cancel_retired_actions()
	else:
		_clear_presentation()

func _exit_tree() -> void:
	# No subsequent tick is guaranteed, and a reattached node must not
	# complete actions committed before its removal.
	if not _observe_replica():
		_cancel_retired_actions()
	else:
		_clear_presentation()
	_unbind_owner()

func _cancel_retired_actions() -> void:
	# Keep committed recovery and aim penalties; retirement or incapacitation is not a refund.
	var recovery := melee_cooldown
	var heavy := heavy_recovery
	var shot := shot_cooldown
	var effort := effort_remaining
	var aim := spread
	if mode != "idle" or reload_remaining > 0.0:
		effort = maxf(effort, 0.6)
	reset(false)
	if is_instance_valid(observed_owner):
		observed_owner.attack_pending = false
		observed_owner.attack_time = 0.0
	melee_cooldown = recovery
	heavy_recovery = heavy
	shot_cooldown = shot
	effort_remaining = effort
	spread = aim

## One reusable, cosmetic burst per combat owner. No physics or global hit-stop.
func _show_impact(point: Vector3, color: Color, size_value: float, duration: float, follows_owner: bool = false) -> void:
	if not _owner_context_ready() or not world.authoritative or not world.player.active:
		return
	_sync_effect_session()
	if not is_instance_valid(impact_fx):
		impact_fx = MeshInstance3D.new()
		impact_fx.name = "ContactBurst"
		var mesh := ImmediateMesh.new()
		mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in range(8):
			mesh.surface_add_vertex(Vector3.ZERO)
			for j in [i, i + 1]:
				var angle: float = float(j) * TAU / 8.0
				var radius: float = 0.5 if j % 2 == 0 else 0.14
				mesh.surface_add_vertex(Vector3(cos(angle), sin(angle), 0.0) * radius)
		mesh.surface_end()
		impact_fx.mesh = mesh
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		material.billboard_keep_scale = true
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		impact_fx.material_override = material
		impact_fx.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		impact_fx.top_level = true
		add_child(impact_fx)
	impact_fx.global_position = point
	impact_fx.scale = Vector3.ONE * size_value
	impact_fx.material_override.albedo_color = color
	impact_fx_duration = duration
	impact_fx_remaining = duration
	impact_fx_size = size_value
	impact_fx_follows_owner = follows_owner
	impact_fx.show()
	set_process(true)

func _refresh_presentation_processing() -> void:
	var audio_pending: bool = _voice_has_stream(combat_audio) or _voice_has_stream(contact_audio) or _voice_has_stream(handling_audio)
	set_process(impact_fx_remaining > 0.0 or shot_trail_remaining > 0.0 or _firearm_pose_pending() or is_instance_valid(firearm_pose_sprite) or melee_pose_requested or melee_pose_owned or audio_pending)

func _hide_impact() -> void:
	impact_fx_follows_owner = false
	impact_fx_remaining = 0.0
	if is_instance_valid(impact_fx):
		impact_fx.hide()
	_refresh_presentation_processing()

## A cosmetic trace of the resolved ray, never a second projectile or collision query.
func _show_shot_trail(origin: Vector3, endpoint: Vector3) -> void:
	if not _owner_context_ready() or not world.authoritative or not world.player.active:
		return
	_sync_effect_session()
	var length_value: float = origin.distance_to(endpoint)
	if length_value <= 0.001:
		_hide_shot_trail()
		return
	if not is_instance_valid(shot_trail):
		shot_trail = MeshInstance3D.new()
		shot_trail.name = "ShotTrail"
		var mesh := BoxMesh.new()
		mesh.size = Vector3.ONE
		shot_trail.mesh = mesh
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		shot_trail.material_override = material
		shot_trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		shot_trail.top_level = true
		add_child(shot_trail)
	shot_trail.global_position = (origin + endpoint) * 0.5
	shot_trail.scale = Vector3.ONE
	shot_trail.look_at(endpoint)
	shot_trail.scale = Vector3(0.022, 0.022, length_value)
	shot_trail.material_override.albedo_color = Color(1.0, 0.84, 0.38, 0.85)
	shot_trail_remaining = SHOT_TRAIL_DURATION
	shot_trail.show()
	set_process(true)

func _hide_shot_trail() -> void:
	shot_trail_remaining = 0.0
	if is_instance_valid(shot_trail):
		shot_trail.hide()
	_refresh_presentation_processing()

## The atlas has no firearm clips. Offset only the visual sprite, never the body.
func _firearm_pose_pending() -> bool:
	return shot_pose_remaining > 0.0 or (reload_remaining > 0.0 and reload_pose_duration > 0.0)

func _detach_firearm_pose() -> void:
	if is_instance_valid(firearm_pose_sprite):
		firearm_pose_sprite.position = firearm_pose_origin
	firearm_pose_sprite = null

func _release_firearm_pose() -> void:
	_detach_firearm_pose()
	shot_pose_remaining = 0.0
	reload_pose_duration = 0.0
	_refresh_presentation_processing()

func _sync_firearm_pose() -> void:
	if not _available() or mode != "idle" or swing_remaining > 0.0 or dodge_remaining > 0.0:
		_release_firearm_pose()
		return
	if not _firearm_pose_pending():
		_release_firearm_pose()
		return
	# A missing or retiring sprite is not an interrupted combat action.
	var sprite = world.player.sprite
	if not _node_present(sprite):
		_detach_firearm_pose()
		_refresh_presentation_processing()
		return
	var offset := Vector3.ZERO
	if reload_remaining > 0.0 and reload_pose_duration > 0.0:
		var progress: float = clampf(1.0 - reload_remaining / reload_pose_duration, 0.0, 1.0)
		offset.y = -0.065 * sin(progress * PI)
	elif shot_pose_remaining > 0.0:
		offset = -shot_pose_direction * 0.085 * pow(shot_pose_remaining / SHOT_POSE_DURATION, 2.0)
	else:
		_release_firearm_pose()
		return
	if firearm_pose_sprite != sprite:
		_detach_firearm_pose()
		firearm_pose_sprite = sprite
		firearm_pose_origin = firearm_pose_sprite.position
	firearm_pose_sprite.position = firearm_pose_origin + offset
	set_process(true)

# A new resolved non-firearm action supersedes the previous contact.
# Do not clear it on rejected input or merely during anticipation.
func _replace_contact_presentation() -> void:
	_sync_effect_session()
	_hide_impact()
	_hide_shot_trail()
	_clear_voice(contact_audio)

func _clear_presentation() -> void:
	if feedback_context_invalidated:
		_clear_feedback()
	effect_session_id = 0
	effect_context_invalidated = false
	effect_inactive_invalidated = false
	_release_melee_pose()
	_release_firearm_pose()
	_hide_impact()
	_hide_shot_trail()
	_stop_sound()

# An inactive survivor owns no live pose, movement cue or HUD outcome.
# Resolved world-space impacts keep their independent visual lifetime.
func _clear_inactive_owner_presentation() -> void:
	_clear_feedback()
	_release_melee_pose()
	_release_firearm_pose()
	_retire_inactive_effects()

func _process(delta: float) -> void:
	if _observe_replica() or authority_action_invalidated or not _owner_context_ready() or _pending_session_changed():
		_clear_presentation()
		return
	if feedback_context_invalidated or _feedback_session_changed():
		_clear_feedback()
	_reconcile_effect_context()
	_observe_equipment_bindings()
	_observe_target_bindings()
	_retire_invalid_equipment_presentation()
	if _observe_inactive_owner() and world.player.active:
		_clear_presentation()
		return
	if not is_instance_valid(world.player) or not world.player.active:
		_clear_inactive_owner_presentation()
	else:
		_prune_finished_audio()
		_sync_audio_positions()
		# Actor physics can change the directional clip after the combat tick.
		# Reassert the authoritative frame before rendering, without advancing time.
		if not world.simulation_paused():
			if melee_pose_requested:
				_sync_melee_pose()
			if _firearm_pose_pending() or is_instance_valid(firearm_pose_sprite):
				_sync_firearm_pose()
	# Presentation expires even if the owner dies or the simulation pauses.
	impact_fx_remaining = _timer_after(impact_fx_remaining, delta)
	if impact_fx_remaining <= 0.0 or not is_instance_valid(impact_fx):
		_hide_impact()
	else:
		if impact_fx_follows_owner and world.player.active:
			impact_fx.global_position = world.player.global_position + Vector3.UP * 0.5
		var progress: float = 1.0 - impact_fx_remaining / impact_fx_duration
		impact_fx.scale = Vector3.ONE * impact_fx_size * (1.0 + 0.35 * progress)
		var color: Color = impact_fx.material_override.albedo_color
		color.a = 1.0 - progress
		impact_fx.material_override.albedo_color = color
	shot_trail_remaining = _timer_after(shot_trail_remaining, delta)
	if shot_trail_remaining <= 0.0 or not is_instance_valid(shot_trail):
		_hide_shot_trail()
	else:
		var trail_color: Color = shot_trail.material_override.albedo_color
		trail_color.a = 0.85 * shot_trail_remaining / SHOT_TRAIL_DURATION
		shot_trail.material_override.albedo_color = trail_color

func _contact_point(target: CharacterBody3D) -> Vector3:
	var point: Vector3 = target.global_position + Vector3.UP * 0.5
	# Place the burst just in front of the target, not behind its sprite.
	var toward: Vector3 = world.player.global_position - target.global_position
	toward.y = 0.0
	return point + toward.normalized() * 0.12

## The existing six-frame atlas has anticipation at frame 1 and contact at 2–3.
## Drive only melee poses from the authoritative action clock, not sprite playback.
func _set_melee_pose(frame_index: int) -> void:
	if _firearm_pose_pending() or is_instance_valid(firearm_pose_sprite):
		_release_firearm_pose()
	var actor = world.player
	if not actor.active or actor.stun_time > 0.0:
		_release_melee_pose()
		return
	melee_pose_requested = true
	var sprite = actor.sprite
	if not _node_present(sprite) or sprite.sprite_frames == null:
		_detach_melee_pose()
		_refresh_presentation_processing()
		return
	if melee_pose_sprite != sprite:
		_detach_melee_pose()
	actor.animate_actor("attack", actor.facing)
	if not str(sprite.animation).begins_with("attack_") or sprite.sprite_frames.get_frame_count(sprite.animation) <= frame_index:
		_detach_melee_pose()
		_refresh_presentation_processing()
		return
	if sprite.is_playing():
		sprite.pause()
	if sprite.frame != frame_index or sprite.frame_progress != 0.0:
		sprite.set_frame_and_progress(frame_index, 0.0)
	melee_pose_sprite = sprite
	melee_pose_owned = true
	_refresh_presentation_processing()

func _detach_melee_pose() -> void:
	if is_instance_valid(melee_pose_sprite) and str(melee_pose_sprite.animation).begins_with("attack_"):
		melee_pose_sprite.play()
	melee_pose_sprite = null
	melee_pose_owned = false

func _release_melee_pose() -> void:
	if not melee_pose_requested and not melee_pose_owned:
		return
	melee_pose_requested = false
	_detach_melee_pose()
	_refresh_presentation_processing()

func _sync_melee_pose() -> void:
	if mode == "charge":
		_set_melee_pose(1 if charge_elapsed >= 0.10 - TIMER_EPSILON else 0)
	else:
		_sync_swing_pose()

func _sync_swing_pose() -> void:
	if swing_remaining <= 0.0:
		_release_melee_pose()
		charge_elapsed = 0.0
	elif swing_pending:
		_set_melee_pose(1 if charge_elapsed >= 0.10 - TIMER_EPSILON or swing_remaining <= 0.29 + TIMER_EPSILON else 0)
	else:
		_set_melee_pose(clampi(2 + int((0.20 - swing_remaining) / 0.05), 2, 5))

func reset(clear_actor: bool = true) -> void:
	owner_context_invalidated = false
	authority_action_invalidated = false
	inactive_action_invalidated = false
	action_session_id = 0
	session_action_invalidated = false
	effect_session_id = 0
	effect_context_invalidated = false
	effect_inactive_invalidated = false
	_release_firearm_pose()
	_release_melee_pose()
	mode = "idle"
	reload_remaining = 0.0
	shot_cooldown = 0.0
	dodge_remaining = 0.0
	dodge_direction = Vector3.ZERO
	counter_remaining = 0.0
	swing_remaining = 0.0
	swing_pending = false
	melee_cooldown = 0.0
	heavy_recovery = false
	effort_remaining = 0.0
	spread = 0.0
	charge_elapsed = 0.0
	charge_light_refund = 0.0
	dodge_elapsed = 0.0
	dodge_feedback_shown = false
	dodge_counter_granted = false
	dodge_counter_window = 0.0
	counter_target = null
	swing_target = null
	action_target = null
	action_remaining = 0.0
	struggle_presses = 0
	melee_binding_invalidated = false
	melee_weapon_id = ""
	committed_melee_wear_scale = 1.0
	reload_binding_invalidated = false
	reload_weapon_id = ""
	_clear_feedback()
	_hide_impact()
	_hide_shot_trail()
	_stop_sound()
	if clear_actor and is_instance_valid(world) and is_instance_valid(world.player):
		world.player.attack_pending = false
		world.player.attack_time = 0.0

func _clear_feedback() -> void:
	feedback_context_invalidated = false
	feedback_session_id = 0
	feedback_text = ""
	feedback_remaining = 0.0

func _feedback(message: String) -> void:
	feedback_context_invalidated = false
	feedback_session_id = world.session.get_instance_id() if is_instance_valid(world) and is_instance_valid(world.session) else 0
	feedback_text = message
	feedback_remaining = 0.75

# HUD reads must not retire or mutate gameplay state.
func _feedback_session_changed() -> bool:
	return feedback_session_id != 0 and (not is_instance_valid(world) or not is_instance_valid(world.session) or world.session.get_instance_id() != feedback_session_id)

func _feedback_visible() -> bool:
	return feedback_remaining > 0.0 and not feedback_context_invalidated and not _feedback_session_changed()

func _node_present(node) -> bool:
	if not is_instance_valid(node) or not node.is_inside_tree():
		return false
	# Descendants are still individually valid until their queued parent is freed.
	var ancestor: Node = node
	while ancestor != null:
		if ancestor.is_queued_for_deletion():
			return false
		ancestor = ancestor.get_parent()
	return true

func _owner_present() -> bool:
	var present: bool = _node_present(self) and _node_present(world) and _node_present(world.player) and world.player == observed_owner
	# A mismatch observed by input or rendering must remain retired even
	# when the original actor returns before the next authoritative tick.
	if not present and (_has_pending_action() or feedback_remaining > 0.0 or is_processing()):
		owner_context_invalidated = true
	return present

func _owner_context_ready() -> bool:
	return _owner_present() and not owner_context_invalidated

func _available() -> bool:
	if _observe_replica() or authority_action_invalidated or _observe_inactive_owner() or not _owner_context_ready() or _pending_session_changed():
		return false
	_observe_equipment_bindings()
	_observe_target_bindings()
	return world.player.active and not world.map_open and not world.controls_blocked() and not (world.has_method("player_action_locked") and world.player_action_locked()) and world.player.stun_time <= 0.0

## Pending actions belong to the equipped instance, not merely its weapon class.
func _weapon_id(kind: String) -> String:
	if not world.session.has_weapon(kind):
		return ""
	return str(world.session.weapons[kind].get("id", ""))

func _same_weapon(kind: String, expected: String) -> bool:
	var matches: bool = not expected.is_empty() and _weapon_id(kind) == expected
	# Once observed, a weapon mismatch retires this committed binding.
	# Returning the original item must not resurrect the pending action.
	if kind == "melee":
		melee_binding_invalidated = melee_binding_invalidated or not matches
		return not melee_binding_invalidated
	if kind == "firearm":
		reload_binding_invalidated = reload_binding_invalidated or not matches
		return not reload_binding_invalidated
	return matches

func _observe_equipment_bindings() -> void:
	if reload_remaining > 0.0:
		_same_weapon("firearm", reload_weapon_id)
	_melee_binding_invalid()

# Invalidated presentation can be retired independently of action clocks.
# A previous resolved shot retains its own report, contact and trace.
func _retire_invalid_equipment_presentation() -> void:
	if reload_remaining > 0.0 and reload_binding_invalidated:
		_release_firearm_pose()
		_clear_voice(handling_audio)
	if _melee_binding_invalid():
		_release_melee_pose()

func _equipment_binding_hint() -> String:
	if reload_remaining > 0.0 and not _same_weapon("firearm", reload_weapon_id):
		return "Recarga indisponível • arma alterada"
	if _melee_binding_invalid():
		return ("Execução" if mode in ["finish", "stealth"] else "Golpe") + " indisponível • arma alterada"
	return ""

func _melee_binding_invalid() -> bool:
	# A resolved impact and a live struggle no longer depend on the weapon.
	return (mode in ["charge", "finish", "stealth"] or swing_pending) and not _same_weapon("melee", melee_weapon_id)

func _pay(action: String) -> bool:
	var cost: float = world.session.effort_cost(action)
	if world.session.stamina < cost:
		var message := "Sem vigor para esta ação"
		if action == "dodge" and world.player.controlled_locally:
			var controller := world.get("controller") as Node
			var network := controller.get("network") as Node if is_instance_valid(controller) else null
			if is_instance_valid(network) and not network.active:
				message = "Sem vigor para esquivar"
		_feedback(message)
		world._show_notice(message + ".")
		return false
	action_session_id = world.session.get_instance_id()
	world.session.stamina -= cost
	_extend_effort_recovery()
	return true

## A new action must never shorten an existing recovery penalty.
func _extend_effort_recovery(duration: float = 0.6) -> void:
	effort_remaining = maxf(effort_remaining, duration)

func provisions_blocked() -> bool:
	# Provisions and regeneration are authoritative simulation operations.
	# Unlike combat inputs, ordinary inventory panels must permit provisions.
	if _observe_replica() or authority_action_invalidated or _observe_inactive_owner() or not _owner_context_ready() or _pending_session_changed() or world.simulation_paused():
		return true
	# The actor owns the stun clock, independently of committed effort.
	return not world.player.active or world.player.stun_time > 0.0 or mode != "idle" or swing_remaining > 0.0 or effort_remaining > 0.0 or dodge_remaining > 0.0 or reload_remaining > 0.0 or shot_cooldown > 0.0 or world.player.sprinting

# A counter opportunity belongs to the dodge, not to a later committed action.
func _discard_counter() -> void:
	counter_remaining = 0.0
	counter_target = null

func attack_pressed() -> void:
	if not _available() or mode != "idle" or melee_cooldown > 0.0 or swing_remaining > 0.0:
		return
	if reload_remaining > 0.0:
		if _melee_reload_hint_shown or reload_binding_invalidated or not world.player.controlled_locally:
			return
		var controller := world.get("controller") as Node
		var network := controller.get("network") as Node if is_instance_valid(controller) else null
		if not is_instance_valid(network) or network.active or not controller.has_method("is_developer_mode") or controller.is_developer_mode():
			return
		if dodge_remaining <= 0.0 and world.session.has_weapon("melee"):
			_melee_reload_hint_shown = true
			_feedback(MELEE_RELOAD_HINT)
		return
	if dodge_remaining > 0.0 or not world.session.has_weapon("melee"):
		return
	if counter_remaining > 0.0 and _bound_counter_present() and _can_counter(counter_target):
		if _pay("attack"):
			swing_target = counter_target
			_start_swing("counter")
		return
	var downed = _target()
	if is_instance_valid(downed) and downed.infected_type != "special" and downed.knockdown_time > 0.0:
		_begin_execution(downed, "finish")
		return
	if world.session.has_skill("combat_heavy") and world.session.stamina >= world.session.effort_cost("heavy"):
		if _pay("heavy"):
			_discard_counter()
			# Reserve the heavy cost up front; a valid quick release settles at light cost.
			charge_light_refund = maxf(0.0, world.session.effort_cost("heavy") - world.session.effort_cost("attack"))
			_clear_feedback()
			mode = "charge"
			melee_binding_invalidated = false
			melee_weapon_id = _weapon_id("melee")
			charge_elapsed = 0.0
			world.player.attack_time = 0.6
			_set_melee_pose(0)
		return
	if _pay("attack"):
		_start_swing("normal")

func attack_released() -> void:
	if _observe_replica() or authority_action_invalidated or _observe_inactive_owner() or not _owner_context_ready() or _pending_session_changed() or mode != "charge":
		return
	if _available() and _same_weapon("melee", melee_weapon_id):
		mode = "idle"
		var heavy: bool = _heavy_ready()
		if not heavy:
			world.session.stamina = minf(world.session.stamina_limit(), world.session.stamina + charge_light_refund)
		charge_light_refund = 0.0
		_start_swing("heavy" if heavy else "normal")
	else:
		interrupt()
	# Keep the raised pose until the released swing completes.

func _start_swing(kind: String) -> void:
	_discard_counter()
	melee_binding_invalidated = false
	melee_weapon_id = _weapon_id("melee")
	swing_kind = kind
	# Like recovery and effort, conservation is fixed when the swing commits.
	committed_melee_wear_scale = _wear_scale(kind)
	swing_remaining = 0.38
	swing_pending = true
	_clear_feedback()
	var base_recovery: float = world.session.melee_recovery_duration() if world.session.has_method("melee_recovery_duration") else 0.55
	heavy_recovery = kind == "heavy"
	melee_cooldown = base_recovery + (0.30 if heavy_recovery else 0.0)
	# Recovery begins at release, not at the start of a potentially long hold.
	_extend_effort_recovery(maxf(0.6, melee_cooldown))
	world.player.attack_time = swing_remaining
	world.player.attack_pending = true
	_sync_swing_pose()
	_emit_action_noise(3.5)

func _emit_action_noise(radius: float) -> void:
	var noise_scale: float = world.session.noise_scale(_crouched()) if world.session.has_method("noise_scale") else (0.8 if _crouched() and world.session.has_skill("stealth_1") else 1.0)
	world.emit_noise(world.player.global_position, radius * noise_scale)

func _clear_line(enemy: CharacterBody3D) -> bool:
	var height := Vector3(0.0, 0.4, 0.0)
	var ray := PhysicsRayQueryParameters3D.create(world.player.global_position + height, enemy.global_position + height, 1)
	# A ray starting inside a solid obstacle must not allow contact through it.
	ray.hit_from_inside = true
	return world.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

func _live_target(candidate) -> bool:
	# queue_free leaves a valid object and collider until the end of the frame.
	return is_instance_valid(candidate) and candidate is CharacterBody3D and _node_present(candidate) and candidate.active

# Negative scores reject a candidate before the line-of-sight query.
func _target_score(candidate, max_distance: float, facing: bool) -> float:
	if not _live_target(candidate):
		return -1.0
	var offset: Vector3 = candidate.global_position - world.player.global_position
	if absf(offset.y) > 0.9:
		return -1.0
	var distance := offset.length()
	if distance > max_distance:
		return -1.0
	if not facing:
		return distance
	var flat := Vector3(offset.x, 0.0, offset.z)
	if flat.length() <= 0.1:
		return distance
	var alignment: float = world.player.aim_direction.dot(flat.normalized())
	if alignment < 0.25:
		return -1.0
	return distance + 0.65 * (1.0 - clampf(alignment, 0.0, 1.0))

func _within_reach(candidate, max_distance: float, facing: bool) -> bool:
	return _target_score(candidate, max_distance, facing) >= 0.0

func _can_target(candidate, max_distance: float = 1.45, facing: bool = true) -> bool:
	return _within_reach(candidate, max_distance, facing) and _clear_line(candidate)

func _counter_target_present(candidate) -> bool:
	return _live_target(candidate) and candidate in world.enemies

# Observe only committed identities, not temporary distance, aim or occlusion.
# An observed departure cannot be undone by returning the same actor before resolution.
func _observe_target_bindings() -> void:
	if counter_remaining > 0.0 and not _counter_target_present(counter_target):
		counter_target_retired = true
	if swing_pending and swing_kind == "counter" and not _counter_target_present(swing_target):
		swing_target_retired = true
	if mode in ["finish", "stealth", "struggle"] and not _counter_target_present(action_target):
		action_target_retired = true

func _bound_counter_present() -> bool:
	return not counter_target_retired and _counter_target_present(counter_target)

func _bound_swing_present() -> bool:
	return not swing_target_retired and _counter_target_present(swing_target)

func _can_counter(candidate) -> bool:
	return _counter_target_present(candidate) and _can_target(candidate)

func _target(max_distance: float = 1.45, facing: bool = true, context_only: bool = false):
	var selected: CharacterBody3D = null
	var best_score: float = INF
	for candidate in world.enemies:
		var score := _target_score(candidate, max_distance, facing)
		if score < 0.0:
			continue
		if context_only and (candidate.infected_type == "special" or (candidate.knockdown_time <= 0.0 and not _can_stealth(candidate))):
			continue
		# Only a candidate that can beat the visible best needs a physics query.
		if score < best_score or (score == best_score and is_instance_valid(selected) and candidate.get_instance_id() < selected.get_instance_id()):
			if _clear_line(candidate):
				selected = candidate
				best_score = score
	return selected

func _down_at_least(target: CharacterBody3D, duration: float) -> void:
	if target.knockdown_time < duration:
		target.knock_down(duration)
	# Campaign infected already receive 0.3s of attack recovery after a fall.
	# When a longer stun overlaps that fall, preserve the same recovery after
	# the final disabling effect ends. Never shorten a committed cooldown.
	if target.knockdown_time > 0.0 and target.infected_type in ["walker", "runner", "crawler", "special"]:
		target.cooldown = maxf(target.cooldown, maxf(target.knockdown_time, target.stun_time) + 0.3)

## A short swept displacement at contact, not an ongoing velocity or teleport.
## Only ordinary infected yield; specials retain their existing interruption rules.
func _recoil(target: CharacterBody3D, distance: float) -> void:
	if not target.active:
		return
	var scale_value: float
	match target.infected_type:
		"walker": scale_value = 1.0
		"runner": scale_value = 1.2
		"crawler": scale_value = 0.7
		_: return
	var away: Vector3 = target.global_position - world.player.global_position
	away.y = 0.0
	if away.length_squared() < 0.0001:
		return
	var direction := away.normalized()
	var motion := direction * distance * scale_value
	# A sweep can include penetration recovery if bodies already overlap.
	# Leave that to normal actor physics instead of launching or pushing sideways.
	var preview := target.move_and_collide(motion, true, 0.001, true)
	if preview != null:
		var travel := preview.get_travel()
		var forward := travel.dot(direction)
		if forward <= 0.0 or forward > motion.length() + 0.001 or (travel - direction * forward).length() > 0.005:
			return
	# The actor's existing collision mask stops motion at walls and other bodies.
	target.move_and_collide(motion, false, 0.001, true)

func _wear_scale(action: String) -> float:
	return world.session.weapon_wear_scale(action) if world.session.has_method("weapon_wear_scale") else (0.8 if world.session.has_skill("workshop_1") else 1.0) * (0.5 if action == "normal" and world.session.has_skill("combat_wear") else 1.0)

func _critical_durability(value: float) -> bool:
	return value <= CRITICAL_DURABILITY + DURABILITY_EPSILON

func _wear(kind: String, amount: float, scale_value: float) -> void:
	var previous: float = world.session.weapon_durability(kind)
	var resolved_wear: float = amount * scale_value
	# Fractional conservation bonuses must not leave a usable rounding residue.
	if previous > resolved_wear and previous - resolved_wear <= DURABILITY_EPSILON:
		resolved_wear = previous
	var broke: bool = world.session.damage_weapon(kind, resolved_wear)
	var label: String = "Arma de fogo" if kind == "firearm" else "Arma corpo a corpo"
	if broke:
		if kind == "firearm":
			# Discard loaded rounds immediately, before any replacement can be equipped.
			magazine = 0
		world._show_notice(label + " destruída. Substitua-a; não pode ser reparada.")
	elif previous > CRITICAL_DURABILITY + DURABILITY_EPSILON and _critical_durability(world.session.weapon_durability(kind)):
		world._show_notice(label + " perto de quebrar.")

func _impact() -> void:
	_replace_contact_presentation()
	swing_pending = false
	world.player.attack_pending = false
	var target: CharacterBody3D
	if swing_kind == "counter":
		# The attacker that opened the window owns this swing, even in a crowd.
		target = swing_target if _bound_swing_present() and _can_counter(swing_target) else null
	else:
		target = _target()
	var label: String = "Golpe pesado" if swing_kind == "heavy" else "Contra-ataque" if swing_kind == "counter" else "Golpe leve"
	if swing_kind != "heavy" or is_instance_valid(target):
		_wear("melee", 9.0 if swing_kind == "heavy" else 4.0, committed_melee_wear_scale)
	committed_melee_wear_scale = 1.0
	if is_instance_valid(target):
		var contact := _contact_point(target)
		var telegraphed: bool = target.attack_pending and (target.infected_type != "special" or target.attack_time > 0.24)
		# The actor's base hit reaction may replace a longer existing stun or
		# knockdown. A new contact must never help an enemy recover sooner.
		var prior_stun: float = target.stun_time
		var prior_down: float = target.knockdown_time
		var health_before_contact: int = target.health
		target.receive_melee(55 if swing_kind == "heavy" else 25)
		if target.health >= health_before_contact:
			_feedback(label + " • Errou")
			_play_sound(SFX_MISS, world.player.global_position + Vector3.UP * 0.4)
			swing_target = null
			return
		_feedback(label + " • Acerto")
		_play_sound(SFX_HEAVY if swing_kind == "heavy" else SFX_COUNTER if swing_kind == "counter" else SFX_LIGHT, contact)
		match swing_kind:
			"heavy": _show_impact(contact, Color(1.0, 0.55, 0.18), 0.55, 0.24)
			"counter": _show_impact(contact, Color(0.55, 0.9, 1.0), 0.42, 0.20)
			_: _show_impact(contact, Color(1.0, 0.92, 0.65), 0.32, 0.16)
		if target.active:
			target.stun_time = maxf(target.stun_time, prior_stun)
			_down_at_least(target, prior_down)
		if target.active and swing_kind == "counter":
			_down_at_least(target, 0.3 if target.infected_type == "special" else 3.5 if target.infected_type == "walker" else 0.8)
		elif target.active and swing_kind == "heavy":
			if telegraphed:
				_down_at_least(target, 0.35 if target.infected_type == "special" else 2.5)
			elif target.knockdown_time <= 0.0:
				# Heavier hits give a longer hurt pose without bypassing balance resistance.
				match target.infected_type:
					"runner": target.stun_time = maxf(target.stun_time, 0.42)
					"crawler": target.stun_time = maxf(target.stun_time, 0.55)
		if target.active:
			_recoil(target, 0.30 if swing_kind == "heavy" else 0.18 if swing_kind == "counter" else 0.10)
		else:
			_feedback(label + " • Abate")
			world.damage_enemy(target, 0)
	else:
		_feedback(label + " • Errou")
		_play_sound(SFX_MISS, world.player.global_position + Vector3.UP * 0.4)
	swing_target = null

func _base_spread() -> float:
	var moving: bool = Vector2(world.player.velocity.x, world.player.velocity.z).length() > 0.1
	# Dodging is rapid movement even before the actor updates its velocity.
	var rapid_motion: bool = world.player.sprinting or dodge_remaining > 0.0
	var floor_spread: float
	if world.session.has_method("aim_spread_scale"):
		floor_spread = (0.095 if moving or rapid_motion else 0.025) * world.session.aim_spread_scale(moving or rapid_motion, rapid_motion)
	elif rapid_motion:
		floor_spread = 0.42
	elif moving:
		floor_spread = 0.065 if world.session.has_skill("combat_move") else 0.13
	else:
		floor_spread = 0.012 if world.session.has_skill("combat_still") else 0.025
	# Use the applied actor posture, not a request that may not have reached physics.
	# A crouch lowers the settling floor, never the rapid-motion penalty or accumulated recoil.
	return floor_spread * CROUCHED_SPREAD_SCALE if world.player.crouching and not rapid_motion else floor_spread

## Normalize sub-microsecond rounding residue without changing gameplay durations.
func _timer_after(remaining: float, delta: float) -> float:
	var next: float = remaining - delta
	return 0.0 if next <= TIMER_EPSILON else next

# Display a positive countdown until the authoritative timer actually expires.
func _display_seconds(remaining: float) -> float:
	return maxf(0.1, ceilf(remaining * 10.0 - TIMER_EPSILON) / 10.0) if remaining > 0.0 else 0.0

func _heavy_ready() -> bool:
	return charge_elapsed >= HEAVY_CHARGE_DURATION - TIMER_EPSILON

func _charge_hint() -> String:
	if _heavy_ready():
		return "golpe pesado pronto"
	return "preparando golpe pesado %.1fs" % _display_seconds(HEAVY_CHARGE_DURATION - charge_elapsed)

func _counter_window_hint() -> String:
	return "Janela %.1fs" % _display_seconds(counter_remaining)

func tick(delta: float) -> void:
	if _observe_replica():
		_clear_presentation()
		return
	var invalidated := authority_action_invalidated
	if invalidated:
		_cancel_retired_actions()
	if is_inside_tree() and not is_queued_for_deletion():
		_sync_owner_binding()
	# Retirement is not a combat interruption: never resolve a kill, struggle or reload.
	if not _owner_context_ready():
		_cancel_retired_actions()
		return
	if invalidated:
		_feedback("Ação interrompida • autoridade alterada")
		return
	if _pending_session_changed():
		_cancel_retired_actions()
		_feedback("Ação interrompida • sessão alterada")
		return
	if feedback_context_invalidated or _feedback_session_changed():
		_clear_feedback()
	_reconcile_effect_context()
	_observe_equipment_bindings()
	_observe_target_bindings()
	_retire_invalid_equipment_presentation()
	# Retirement is not ordinary simulation advancement: reconcile even
	# during pause, preserving committed resource and recovery state.
	if _observe_inactive_owner():
		_cancel_retired_actions()
		return
	if not world.player.active:
		_clear_inactive_owner_presentation()
	if world.simulation_paused():
		return
	feedback_remaining = _timer_after(feedback_remaining, delta)
	if feedback_remaining == 0.0:
		_clear_feedback()
	# A remote panel, stun or inactive owner can invalidate an action between inputs.
	# A live struggle still runs under panels; opening a menu is not an escape.
	if mode != "struggle" and not _available() and _has_pending_action():
		interrupt()
		return
	melee_cooldown = _timer_after(melee_cooldown, delta)
	if melee_cooldown <= 0.0:
		heavy_recovery = false
	var had_counter: bool = counter_remaining > 0.0
	counter_remaining = _timer_after(counter_remaining, delta)
	if counter_remaining <= 0.0 or not _bound_counter_present():
		if had_counter and feedback_remaining <= 0.0:
			_feedback("Esquiva perfeita • janela de contra-ataque encerrada")
		_discard_counter()
	# Preserve the rapid-motion floor for the portion of this tick spent dodging.
	var dodge_delta: float = minf(dodge_remaining, delta)
	var dodge_floor: float = _base_spread() if dodge_delta > 0.0 else 0.0
	dodge_remaining = _timer_after(dodge_remaining, delta)
	if dodge_remaining == 0.0:
		dodge_counter_window = 0.0
	dodge_elapsed += delta
	if mode == "charge":
		charge_elapsed += delta
		world.player.attack_time = 0.6
		if world.controls_blocked() or not world.player.active:
			interrupt()
		else:
			_sync_melee_pose()
	effort_remaining = _timer_after(effort_remaining, delta)
	shot_cooldown = _timer_after(shot_cooldown, delta)
	shot_pose_remaining = _timer_after(shot_pose_remaining, delta)
	var recovery: float = 0.3 * world.session.stability_recovery_scale() if world.session.has_method("stability_recovery_scale") else (0.65 if world.session.has_skill("combat_recover") else 0.3)
	var base_spread: float = _base_spread()
	# Movement worsens accuracy immediately; settling takes time.
	if dodge_delta > 0.0:
		spread = maxf(dodge_floor, spread - recovery * dodge_delta)
	spread = maxf(base_spread, spread - recovery * (delta - dodge_delta))
	if reload_remaining > 0.0:
		if not _same_weapon("firearm", reload_weapon_id):
			_cancel_reload("Recarga cancelada • arma alterada")
		else:
			reload_remaining = _timer_after(reload_remaining, delta)
			if reload_remaining == 0.0:
				var rounds: int = mini(maxi(0, 4 - magazine), maxi(0, int(world.session.inventory.get("ammo", 0))))
				if rounds > 0:
					magazine += rounds
					world.session.inventory.ammo -= rounds
					# Replace the opening cue on its own voice, without cutting
					# an earlier shot or losing the click to the next attack.
					handling_audio = _play_cue(handling_audio, "ReloadHandlingAudio", SFX_RELOAD, world.player.global_position + Vector3.UP * 0.4, -12.0)
					_feedback("Recarga concluída • %d/4" % magazine)
				else:
					_clear_voice(handling_audio)
					_feedback("Carregador cheio" if magazine >= 4 else "Sem munição de reserva")
				reload_binding_invalidated = false
				reload_weapon_id = ""
	if _melee_binding_invalid():
		interrupt()
	if swing_remaining > 0.0:
		swing_remaining = _timer_after(swing_remaining, delta)
		world.player.attack_time = swing_remaining
		if swing_pending and swing_remaining <= 0.20 + TIMER_EPSILON:
			_impact()
		_sync_swing_pose()
	_tick_execution(delta)
	if _firearm_pose_pending() or is_instance_valid(firearm_pose_sprite) or reload_pose_duration > 0.0:
		_sync_firearm_pose()
	elif is_processing():
		_refresh_presentation_processing()

func _crouched() -> bool:
	return Input.is_key_pressed(KEY_CTRL) if world.player.controlled_locally else world.player.network_input.get("crouch", false) == true

func contextual() -> void:
	if not _available():
		return
	if mode == "struggle":
		if _resolve_struggle_target():
			return
		struggle_presses += 1
		if struggle_presses >= 5:
			_replace_contact_presentation()
			var contact := _contact_point(action_target)
			_play_sound(SFX_PUSH, contact)
			_show_impact(contact, Color(0.8, 0.9, 1.0), 0.30, 0.14)
			_down_at_least(action_target, 2.5)
			_end_execution()
			melee_cooldown = 0.5
			_feedback("Disputa vencida • infectado derrubado")
		return
	if mode != "idle" or swing_remaining > 0.0 or melee_cooldown > 0.0 or reload_remaining > 0.0 or dodge_remaining > 0.0 or not world.session.has_weapon("melee"):
		return
	# Context input searches eligible executions; ordinary attacks retain aim priority.
	var target = _target(1.45, true, true)
	if not is_instance_valid(target):
		return
	if target.knockdown_time > 0.0:
		_begin_execution(target, "finish")
	elif _can_stealth(target):
		_begin_execution(target, "stealth")

func _can_stealth(target: CharacterBody3D) -> bool:
	if not _crouched() or target.alert_state in ["chase", "confirm"]:
		return false
	var behind: Vector3 = world.player.global_position - target.global_position
	behind.y = 0.0
	return target.aim_direction.dot(behind.normalized()) < -0.35

func _begin_execution(target: CharacterBody3D, kind: String) -> void:
	if not _pay("execution"):
		return
	_discard_counter()
	_release_firearm_pose()
	_clear_feedback()
	mode = kind
	melee_binding_invalidated = false
	melee_weapon_id = _weapon_id("melee")
	committed_melee_wear_scale = _wear_scale("other")
	action_target = target
	if kind == "finish":
		action_remaining = world.session.execution_duration() if world.session.has_method("execution_duration") else (0.65 if world.session.has_skill("combat_special") else 1.0)
	else:
		action_remaining = world.session.stealth_execution_duration() if world.session.has_method("stealth_execution_duration") else (0.7 if world.session.has_skill("stealth_special") else 1.1)
	world.player.attack_time = action_remaining
	target.attack_pending = false
	target.attack_time = 0.0
	target.stun_time = maxf(target.stun_time, action_remaining)

func _execution_target_present() -> bool:
	return not action_target_retired and _counter_target_present(action_target)

func _execution_target_valid() -> bool:
	return _execution_target_present() and action_target.infected_type != "special" and _can_target(action_target, 1.7, false)

func _end_execution() -> void:
	if mode in ["finish", "stealth", "struggle"]:
		_extend_effort_recovery()
	mode = "idle"
	action_target = null
	action_remaining = 0.0
	struggle_presses = 0
	melee_binding_invalidated = false
	melee_weapon_id = ""
	committed_melee_wear_scale = 1.0
	world.player.attack_time = 0.0
	world.player.attack_pending = false

# A teammate can end a struggle without the trapped survivor landing a hit.
# Check before counting input or resolving a timeout; never extend the fall.
func _resolve_struggle_target() -> bool:
	if mode != "struggle":
		return false
	if not _execution_target_valid():
		_end_execution()
		_feedback("Disputa encerrada • alvo indisponível")
		return true
	if action_target.knockdown_time > 0.0:
		_end_execution()
		melee_cooldown = maxf(melee_cooldown, 0.5)
		_feedback("Disputa encerrada • infectado já derrubado")
		return true
	return false

# A fall changes a standing stealth attempt into a new contextual opportunity.
# Do not silently convert the paid action into a kill or start a phantom struggle.
func _cancel_downed_stealth() -> bool:
	if mode != "stealth" or not _execution_target_present() or action_target.knockdown_time <= 0.0 or not _execution_target_valid():
		return false
	_end_execution()
	melee_cooldown = maxf(melee_cooldown, 0.5)
	_feedback("Execução furtiva interrompida • alvo derrubado")
	return true

func _tick_execution(delta: float) -> void:
	if mode not in ["finish", "stealth", "struggle"]:
		return
	if mode == "struggle":
		if _resolve_struggle_target():
			return
	elif not _execution_target_valid():
		interrupt()
		return
	if _cancel_downed_stealth():
		return
	if mode != "struggle" and world.controls_blocked():
		interrupt()
		return
	# Another survivor's hit can alert the victim before the stealth kill resolves.
	if mode == "stealth" and action_target.alert_state in ["chase", "confirm"]:
		interrupt()
		return
	action_remaining = _timer_after(action_remaining, delta)
	world.player.attack_time = action_remaining
	if action_remaining > 0.0:
		if mode != "struggle":
			# External hits can overwrite stun_time with a shorter stun.
			# Preserve only the remaining committed execution, not a fresh duration.
			action_target.stun_time = maxf(action_target.stun_time, action_remaining)
			action_target.attack_pending = false
			action_target.attack_time = 0.0
		return
	if mode == "struggle":
		_end_execution()
		melee_cooldown = 1.5
		_extend_effort_recovery(melee_cooldown)
		world._show_notice("Disputa perdida • recupere o equilíbrio.")
		_feedback("Disputa perdida")
		return
	var target: CharacterBody3D = action_target
	var kind: String = mode
	var wear_scale := committed_melee_wear_scale
	_end_execution()
	if is_instance_valid(target) and target.active and target.infected_type != "special" and world.session.has_weapon("melee"):
		_replace_contact_presentation()
		var contact := _contact_point(target)
		_play_sound(SFX_EXECUTION, contact)
		_show_impact(contact, Color(0.65, 0.9, 0.75) if kind == "stealth" else Color(1.0, 0.85, 0.65), 0.42, 0.20)
		_wear("melee", 8.0, wear_scale)
		world.damage_enemy(target, target.health)
		world.emit_noise(world.player.global_position, 1.8)
		_feedback("Execução furtiva • Abate" if kind == "stealth" else "Finalização • Abate")
	melee_cooldown = 0.5

func _shot_busy_reason() -> String:
	if mode != "idle":
		return "Tiro bloqueado durante ação"
	if heavy_recovery or swing_remaining > 0.0:
		return "Tiro bloqueado durante golpe"
	if reload_remaining > 0.0:
		return "Tiro bloqueado durante recarga"
	if dodge_remaining > 0.0:
		return "Tiro bloqueado durante esquiva"
	if shot_cooldown > 0.0:
		return "Próximo tiro %.1fs" % _display_seconds(shot_cooldown)
	return ""

# Local input sends one command per press. Repeated commands must not
# restart the same visible warning.
func _blocked_shot_feedback(message: String) -> void:
	if not _feedback_visible() or feedback_text != message:
		_feedback(message)

func shoot() -> void:
	if not _available() or not world.session.has_weapon("firearm"):
		return
	var busy: String = _shot_busy_reason()
	if not busy.is_empty():
		if reload_remaining > 0.0:
			_blocked_shot_feedback(busy)
		return
	if magazine <= 0:
		_blocked_shot_feedback("Carregador vazio • [R] Recarregar" if int(world.session.inventory.get("ammo", 0)) > 0 else "Sem munição • reserva esgotada")
		return
	_discard_counter()
	magazine -= 1
	shot_cooldown = 0.4
	shot_pose_remaining = SHOT_POSE_DURATION
	shot_pose_direction = Vector3(world.player.aim_direction.x, 0.0, world.player.aim_direction.z).normalized()
	_sync_firearm_pose()
	_extend_effort_recovery()
	var origin: Vector3 = world.player.global_position + Vector3(0.0, 0.4, 0.0)
	_play_sound(SFX_SHOT, origin)
	# The new ray owns the contact result, even when it misses.
	_hide_impact()
	_clear_voice(contact_audio)
	spread = maxf(spread, _base_spread())
	var direction: Vector3 = world.player.aim_direction.rotated(Vector3.UP, randf_range(-spread, spread))
	var query := PhysicsRayQueryParameters3D.create(origin, origin + direction * 40.0, 1 | 4)
	query.exclude = [world.player.get_rid()]
	query.hit_from_inside = true
	var hit: Dictionary = world.get_world_3d().direct_space_state.intersect_ray(query)
	_show_shot_trail(origin, hit.position if not hit.is_empty() else query.to)
	if not hit.is_empty() and hit.collider in world.enemies and _live_target(hit.collider):
		var target: CharacterBody3D = hit.collider
		contact_audio = _play_cue(contact_audio, "ShotContactAudio", SFX_SHOT_FLESH, hit.position, -12.0)
		_show_impact(hit.position + hit.normal * 0.025, Color(1.0, 0.92, 0.65), 0.28, 0.14)
		# Like melee, firearm contact must not shorten a surviving target's
		# existing control effects. Keep damage and kill accounting in the world.
		var prior_stun: float = target.stun_time
		var prior_down: float = target.knockdown_time
		world.damage_enemy(target, 35)
		if _live_target(target) and target in world.enemies:
			target.stun_time = maxf(target.stun_time, prior_stun)
			_down_at_least(target, prior_down)
		_feedback("Disparo • Abate" if not is_instance_valid(target) or not target.active else "Disparo • Acerto")
	elif not hit.is_empty():
		contact_audio = _play_cue(contact_audio, "ShotContactAudio", SFX_SHOT_SURFACE, hit.position, -12.0)
		_show_impact(hit.position + hit.normal * 0.025, Color(0.8, 0.85, 0.9), 0.22, 0.12)
		_feedback("Disparo • Obstáculo")
	else:
		_feedback("Disparo • Errou")
	spread = minf(0.75, spread + 0.18)
	_wear("firearm", 2.0, _wear_scale("other"))
	world.emit_noise(world.player.global_position, 32.0)

func _cancel_reload(message: String) -> void:
	reload_remaining = 0.0
	reload_binding_invalidated = false
	reload_weapon_id = ""
	_release_firearm_pose()
	_clear_voice(handling_audio)
	_extend_effort_recovery()
	_feedback(message)

func reload() -> void:
	if not _available() or mode != "idle" or heavy_recovery or reload_remaining > 0.0 or swing_remaining > 0.0 or dodge_remaining > 0.0:
		return
	if not world.session.has_weapon("firearm"):
		_feedback("Sem arma de fogo")
		return
	if magazine >= 4:
		_feedback("Carregador cheio")
		return
	if int(world.session.inventory.get("ammo", 0)) <= 0:
		_feedback("Sem munição de reserva")
		return
	_discard_counter()
	_clear_feedback()
	action_session_id = world.session.get_instance_id()
	reload_binding_invalidated = false
	reload_weapon_id = _weapon_id("firearm")
	reload_remaining = world.session.reload_duration()
	_melee_reload_hint_shown = false
	reload_pose_duration = reload_remaining
	shot_pose_remaining = 0.0
	_sync_firearm_pose()
	handling_audio = _play_cue(handling_audio, "ReloadHandlingAudio", SFX_RELOAD_OPEN, world.player.global_position + Vector3.UP * 0.4, -12.0)

func dodge() -> void:
	if not _available() or mode != "idle" or dodge_remaining > 0.0 or swing_remaining > 0.0 or reload_remaining > 0.0 or melee_cooldown > 0.0:
		return
	if not _pay("dodge"):
		return
	_release_firearm_pose()
	_clear_feedback()
	# A paid new dodge supersedes the previous uncommitted counter opportunity.
	_discard_counter()
	dodge_elapsed = 0.0
	dodge_feedback_shown = false
	dodge_counter_granted = false
	# The accepted dodge fixes its training bonus; later skill changes affect the next dodge.
	dodge_counter_window = world.session.counter_window_duration() if world.session.has_method("counter_window_duration") else (0.7 if world.session.has_skill("combat_counter") else 0.0)
	dodge_remaining = 0.28
	spread = maxf(spread, _base_spread())
	var moving: Vector3 = Vector3(world.player.velocity.x, 0.0, world.player.velocity.z)
	dodge_direction = moving.normalized() if moving.length() > 0.1 else -world.player.aim_direction
	melee_cooldown = 0.3

func receive_attack(enemy: CharacterBody3D, _amount: int) -> bool:
	# Called by the authoritative world BEFORE applying damage. This never subtracts health.
	if not _available():
		return false
	if dodge_remaining <= 0.0:
		return false
	if dodge_elapsed <= 0.14 + TIMER_EPSILON and dodge_counter_window > 0.0 and _counter_target_present(enemy):
		# Even if the first attacker disappears, this dodge cannot grant another window.
		if counter_remaining <= 0.0 and not dodge_counter_granted:
			dodge_counter_granted = true
			counter_remaining = dodge_counter_window
			counter_target = enemy
			_clear_feedback()
			_confirm_dodge(true)
			# Notices outlive the counter window. Confirm the event, not a
			# shortcut that is still locked by dodge recovery.
			world._show_notice("Esquiva perfeita • ataque evitado")
	elif not dodge_feedback_shown:
		_confirm_dodge(false)
		_feedback("Esquiva • Ataque evitado")
	return true

func _confirm_dodge(perfect: bool) -> void:
	# Confirm once, allowing only the first earned perfect counter to upgrade
	# an ordinary avoidance cue from an earlier, ineligible attacker.
	if dodge_feedback_shown and not perfect:
		return
	dodge_feedback_shown = true
	_replace_contact_presentation()
	var point: Vector3 = world.player.global_position + Vector3.UP * 0.5
	_play_sound(SFX_PERFECT if perfect else SFX_DODGE, point)
	_show_impact(point, Color(0.4, 0.95, 1.0) if perfect else Color(0.85, 0.9, 1.0), 0.44 if perfect else 0.26, 0.22 if perfect else 0.14, true)

func push() -> void:
	if not _available() or mode != "idle" or melee_cooldown > 0.0 or swing_remaining > 0.0 or dodge_remaining > 0.0 or reload_remaining > 0.0:
		return
	if not _pay("push"):
		return
	_discard_counter()
	_release_firearm_pose()
	_clear_feedback()
	_replace_contact_presentation()
	melee_cooldown = 0.55
	_emit_action_noise(4.0)
	var target = _target(1.6)
	if not is_instance_valid(target):
		_play_sound(SFX_MISS, world.player.global_position + Vector3.UP * 0.4)
		_feedback("Empurrão • Errou")
		return
	var successful: bool = target.infected_type != "special" or (target.attack_pending and target.attack_time > 0.24)
	if target.infected_type == "special":
		if successful:
			_down_at_least(target, 0.3)
			_feedback("Empurrão • Acerto")
		else:
			_feedback("Empurrão • Resistiu")
	elif target.infected_type == "walker":
		_down_at_least(target, 3.5)
	else:
		_down_at_least(target, 0.7)
	if target.infected_type != "special":
		_feedback("Empurrão • Acerto")
	if successful:
		var contact := _contact_point(target)
		_play_sound(SFX_PUSH, contact)
		_show_impact(contact, Color(0.8, 0.9, 1.0), 0.30, 0.14)
	elif _voice_has_stream(combat_audio) and combat_audio.stream != SFX_SHOT:
		# No new contact cue: retire stale melee/movement confirmation,
		# but let a resolved firearm report and independent handling finish.
		_clear_voice(combat_audio)
	_recoil(target, 0.32)

func interrupt() -> void:
	# Replica UI events may release local presentation, but never resolve actions.
	if _observe_replica() or authority_action_invalidated:
		_clear_presentation()
		return
	if not _owner_context_ready() or _pending_session_changed():
		_cancel_retired_actions()
		return
	# An incapacitated survivor cannot resolve a struggle, even if an ally
	# simultaneously downs the victim. Do not create noise or contact feedback.
	if _observe_inactive_owner():
		_cancel_retired_actions()
		return
	if not world.player.active:
		_clear_inactive_owner_presentation()
		return
	_observe_target_bindings()
	if (mode == "struggle" and _resolve_struggle_target()) or _cancel_downed_stealth():
		return
	# A held charge still requires recovery if interrupted after the initial cost timer.
	if mode == "charge":
		_extend_effort_recovery()
	var interrupted_reload: bool = reload_remaining > 0.0
	var interrupted_swing: bool = mode == "charge" or swing_pending
	var resolved_swing: bool = swing_remaining > 0.0 and not swing_pending
	var swing_notice: String = ""
	if interrupted_swing:
		var label: String = "Golpe em preparação" if mode == "charge" else ("Golpe pesado" if swing_kind == "heavy" else "Contra-ataque" if swing_kind == "counter" else "Golpe leve")
		swing_notice = label + (" • Interrompido" if _same_weapon("melee", melee_weapon_id) else " • Arma alterada")
	var had_action: bool = mode != "idle" or interrupted_reload or swing_remaining > 0.0 or dodge_remaining > 0.0 or counter_remaining > 0.0
	_release_firearm_pose()
	charge_light_refund = 0.0
	_release_melee_pose()
	# Neither duplicate callbacks nor an interrupted follow-through undo contact.
	if had_action and not resolved_swing:
		_clear_feedback()
	_hide_impact()
	_hide_shot_trail()
	_stop_sound()
	# An invalid equipment binding cancels the execution; it cannot create a struggle.
	if mode == "stealth" and _same_weapon("melee", melee_weapon_id) and _execution_target_valid() and world.player.active:
		mode = "struggle"
		action_remaining = 3.0
		struggle_presses = 0
		world.emit_noise(world.player.global_position, 12.0)
		world._show_notice("Disputa • pressione [E] repetidamente para escapar")
	elif mode != "struggle":
		var interrupted_execution: bool = mode in ["finish", "stealth"]
		var target_unavailable: bool = interrupted_execution and not _execution_target_present()
		var weapon_changed: bool = interrupted_execution and _melee_binding_invalid()
		# Another survivor may have already killed the victim, or its scene
		# may have retired. Do not invent a noisy struggle with an absent enemy.
		if interrupted_execution and not target_unavailable:
			world.emit_noise(world.player.global_position, 12.0)
		_end_execution()
		charge_elapsed = 0.0
		if interrupted_execution:
			_feedback("Execução interrompida • alvo indisponível" if target_unavailable else ("Execução interrompida • arma alterada" if weapon_changed else "Execução interrompida"))
	swing_target = null
	counter_remaining = 0.0
	counter_target = null
	dodge_remaining = 0.0
	dodge_counter_window = 0.0
	dodge_direction = Vector3.ZERO
	dodge_elapsed = 0.0
	if interrupted_reload:
		# Preserve a known equipment mismatch even when damage or a panel
		# reaches the interruption path before the regular reload tick.
		var weapon_changed: bool = not _same_weapon("firearm", reload_weapon_id)
		_cancel_reload("Recarga cancelada • arma alterada" if weapon_changed else "Recarga cancelada • ação interrompida")
	else:
		reload_remaining = 0.0
		reload_binding_invalidated = false
		reload_weapon_id = ""
	melee_binding_invalidated = false
	melee_weapon_id = ""
	committed_melee_wear_scale = 1.0
	swing_pending = false
	swing_remaining = 0.0
	world.player.attack_pending = false
	world.player.attack_time = action_remaining if mode == "struggle" else 0.0
	if interrupted_swing:
		_feedback(swing_notice)

## Compact stability meter for the existing HUD label, without adding scene dependencies.
func _aim_hint() -> String:
	var floor_spread: float = _base_spread()
	var current_spread: float = maxf(spread, floor_spread)
	var status: String = "Mira firme" if current_spread <= 0.05 else ("Mira instável" if current_spread <= 0.18 else "Mira muito instável")
	var bars: int = 5 if current_spread <= 0.05 else (4 if current_spread <= 0.10 else (3 if current_spread <= 0.18 else (2 if current_spread <= 0.30 else 1)))
	var meter: String = "[" + "#".repeat(bars) + "-".repeat(5 - bars) + "]"
	return status + " " + meter + (" recuperando" if current_spread > floor_spread + TIMER_EPSILON else "")

func _effort_hint(action: String) -> String:
	return " (%.2f vigor)" % world.session.effort_cost(action)

func _vigor_suffix() -> String:
	var limit: float = world.session.stamina_limit()
	var current: float = world.session.stamina
	var status: String = " • recuperação de vigor bloqueada" if provisions_blocked() else ""
	return " • Vigor %.1f/%.1f" % [floorf(current * 10.0 + TIMER_EPSILON) / 10.0, floorf(limit * 10.0 + TIMER_EPSILON) / 10.0] + status

func _durability_suffix(critical_only: bool = false) -> String:
	var parts := PackedStringArray()
	for kind in ["melee", "firearm"]:
		if not world.session.has_weapon(kind):
			continue
		var value: float = world.session.weapon_durability(kind)
		if critical_only and not _critical_durability(value):
			continue
		# Round upward to a tenth so a usable weapon never displays zero.
		var displayed: float = clampf(ceilf((value - DURABILITY_EPSILON) * 10.0) / 10.0, 0.1, 100.0)
		var label: String = "Corpo a corpo" if kind == "melee" else "Fogo"
		parts.append(("%s %.1f%%" % [label, displayed]) + (" (crítica)" if _critical_durability(value) else ""))
	return " • " + " | ".join(parts) if not parts.is_empty() else ""

func _ammo_hint() -> String:
	return "Munição %d/4 + %d reserva" % [magazine, int(world.session.inventory.get("ammo", 0))]

func _shot_hint() -> String:
	var status: String = _shot_busy_reason()
	if status.is_empty():
		if magazine <= 0:
			status = "Tiro indisponível • [R] Recarregar" if int(world.session.inventory.get("ammo", 0)) > 0 else "Tiro indisponível • sem munição"
		else:
			status = "Tiro pronto"
	return status + " • " + _ammo_hint()

func _compact_shot_hint() -> String:
	# The empty count already explains why the shot is unavailable.
	if _shot_busy_reason().is_empty() and magazine <= 0:
		return ("[R] Recarregar" if int(world.session.inventory.get("ammo", 0)) > 0 else "Sem munição") + " • " + _ammo_hint()
	return _shot_hint()

# The existing help label is 616px wide at 10px, clips text, and reserves
# its second line for movement shortcuts. Leave a margin for font variation.
func _compact_line(parts: Array) -> String:
	var line: String = ""
	for part: String in parts:
		if part.is_empty():
			continue
		var candidate: String = part if line.is_empty() else line + " • " + part
		if line.is_empty() or ThemeDB.fallback_font.get_string_size(candidate, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x <= 590.0:
			line = candidate
	return line

func _condition_hint() -> String:
	var critical: String = _durability_suffix(true).trim_prefix(" • ")
	return critical if not critical.is_empty() else _durability_suffix().trim_prefix(" • ")

func _compact_vigor_hint() -> String:
	return _vigor_suffix().trim_prefix(" • ")

func _melee_recovery_hint() -> String:
	# Both clocks gate melee, push, dodge and contextual execution.
	var remaining: float = maxf(melee_cooldown, swing_remaining)
	if remaining <= 0.0:
		return ""
	var label: String = "Recuperando golpe pesado" if heavy_recovery else "Recuperação corpo a corpo"
	return "%s %.1fs" % [label, _display_seconds(remaining)]

# Contextual opportunities must not hide independent firearm readiness or
# critical equipment warnings. Keep each optional item separate for the HUD.
func _context_prompt(status: String, detailed: bool, recovery: String = "") -> String:
	var outcome: String = feedback_text if _feedback_visible() else ""
	var has_firearm: bool = world.session.has_weapon("firearm")
	if detailed:
		var line: String = (outcome + " • " if not outcome.is_empty() else "") + status
		if not recovery.is_empty():
			line += " • " + recovery
		if has_firearm:
			line += " • " + _shot_hint()
		return line + _durability_suffix() + _vigor_suffix()
	var critical: String = _compact_critical_hint()
	var shot_status: String = _compact_shot_hint().trim_suffix(" • " + _ammo_hint()) if has_firearm else ""
	return _compact_line([status, recovery, outcome, shot_status, critical, _ammo_hint() if has_firearm else "", _compact_vigor_hint()])

func _compact_critical_hint() -> String:
	var critical: String = _durability_suffix(true).trim_prefix(" • ")
	# The compact line names both endangered weapons; detailed mode keeps
	# their exact percentages. This leaves space for the action and outcome.
	return "Armas críticas: corpo a corpo e fogo" if critical.contains(" | ") else critical

# Detailed output remains available to consumers with more presentation space.
# Read-only preview: the next authoritative tick/input owns resolution.
func _pending_target_hint() -> String:
	if mode in ["finish", "stealth", "struggle"]:
		var label: String = "Disputa" if mode == "struggle" else "Execução furtiva" if mode == "stealth" else "Finalização"
		if not _execution_target_valid():
			return label + " • alvo indisponível"
		if mode != "finish" and action_target.knockdown_time > 0.0:
			return label + " • alvo já derrubado"
		if mode == "stealth" and action_target.alert_state in ["chase", "confirm"]:
			return "Execução furtiva • alvo alertado"
	if counter_remaining > 0.0 and not _bound_counter_present():
		return "Contra-ataque indisponível • atacante indisponível"
	if swing_pending and swing_kind == "counter":
		if not _bound_swing_present():
			return "Contra-ataque em andamento • atacante indisponível"
		if not _can_counter(swing_target):
			return "Contra-ataque em andamento • aproxime-se e mire no atacante"
	return ""

# The scene HUD uses this when its panel-specific navigation replaces prompt().
# Observing a binding does not resolve combat or advance its clocks.
func retired_target_hint() -> String:
	if _observe_replica() or authority_action_invalidated or _observe_inactive_owner() or not _owner_context_ready() or _pending_session_changed():
		return ""
	_observe_target_bindings()
	return _retired_target_hint()

func _retired_target_hint() -> String:
	if (mode in ["finish", "stealth", "struggle"] and action_target_retired) or (counter_remaining > 0.0 and counter_target_retired) or (swing_pending and swing_kind == "counter" and swing_target_retired):
		return _pending_target_hint()
	return ""

func prompt(detailed: bool = false) -> String:
	_observe_replica()
	_observe_inactive_owner()
	if authority_action_invalidated:
		return "Combate aguardando sincronização"
	if not _owner_present():
		return "Combate indisponível • personagem removido"
	if owner_context_invalidated:
		return "Combate aguardando sincronização do personagem"
	if _pending_session_changed():
		return "Combate aguardando sincronização da sessão"
	if not world.player.active:
		return "Combate indisponível • sobrevivente incapacitado"
	if inactive_action_invalidated:
		return "Combate aguardando sincronização do sobrevivente"
	var equipment_hint: String = ""
	var retired_hint: String = ""
	if world.authoritative:
		_observe_equipment_bindings()
		_observe_target_bindings()
		equipment_hint = _equipment_binding_hint()
		# Blocked controls must not hide a known retired target or advertise its old progress.
		retired_hint = _retired_target_hint()
	if world.authoritative and world.player.stun_time > 0.0:
		var stun_hint: String = "Atordoado • ações bloqueadas"
		if mode == "struggle" and retired_hint.is_empty():
			stun_hint = "Disputa • atordoado (%d/5) • %.1fs" % [struggle_presses, _display_seconds(action_remaining)]
		if world.simulation_paused():
			stun_hint = "Combate pausado • " + stun_hint
		if not equipment_hint.is_empty():
			return stun_hint + " • " + equipment_hint + _vigor_suffix() if detailed else _compact_line([stun_hint, equipment_hint, _compact_vigor_hint()])
		if not retired_hint.is_empty():
			return stun_hint + " • " + retired_hint + _vigor_suffix() if detailed else _compact_line([stun_hint, retired_hint, _compact_vigor_hint()])
		var outcome: String = feedback_text if _feedback_visible() else ""
		if detailed:
			return stun_hint + (" • " + outcome if not outcome.is_empty() else "") + _vigor_suffix()
		return _compact_line([stun_hint, outcome, _compact_vigor_hint()])
	# Panels can lock input before the next authoritative tick cancels an
	# action. Never advertise a release, counter or struggle press meanwhile.
	if world.authoritative and not _available():
		var blocked_hint: String = "Combate pausado • controles bloqueados" if world.simulation_paused() else "Combate indisponível • controles bloqueados"
		var pending_hint: String = ""
		if not equipment_hint.is_empty():
			pending_hint = equipment_hint
		elif not retired_hint.is_empty():
			pending_hint = retired_hint
		elif mode == "struggle":
			pending_hint = "Disputa (%d/5) • %.1fs" % [struggle_presses, _display_seconds(action_remaining)]
		elif heavy_recovery:
			pending_hint = _melee_recovery_hint()
		elif world.simulation_paused():
			# These actions are frozen in a true pause, but ordinary panels
			# interrupt them. Do not advertise a usable input or a completion.
			if reload_remaining > 0.0:
				pending_hint = "Recarga pendente • %.1fs" % _display_seconds(reload_remaining)
			elif mode in ["finish", "stealth"]:
				var action_label: String = "Finalização pendente" if mode == "finish" else "Execução furtiva pendente"
				pending_hint = "%s • %.1fs" % [action_label, _display_seconds(action_remaining)]
			elif mode == "charge" and not _melee_binding_invalid():
				pending_hint = _charge_hint()
			elif counter_remaining > 0.0 and _bound_counter_present():
				pending_hint = "Contra-ataque • " + _counter_window_hint()
		var outcome: String = feedback_text if _feedback_visible() else ""
		if detailed:
			return blocked_hint + (" • " + pending_hint if not pending_hint.is_empty() else "") + (" • " + outcome if not outcome.is_empty() else "") + _vigor_suffix()
		return _compact_line([blocked_hint, pending_hint, outcome, _compact_vigor_hint()])
	# Equipment can change between the HUD refresh and the next combat tick.
	# Report the invalid binding without resolving or refunding the action here.
	if world.authoritative:
		if not equipment_hint.is_empty():
			return equipment_hint + _vigor_suffix() if detailed else _compact_line([equipment_hint, _compact_vigor_hint()])
		var target_hint: String = _pending_target_hint()
		if not target_hint.is_empty():
			return target_hint + _vigor_suffix() if detailed else _compact_line([target_hint, _compact_vigor_hint()])
	match mode:
		"charge":
			var release_hint: String = "Solte [Espaço]" if _heavy_ready() else "Solte [Espaço] para golpe leve"
			return release_hint + " • " + _charge_hint() + " • vulnerável"
		"finish": return "Finalizando • %.1fs • dano interrompe" % _display_seconds(action_remaining)
		"stealth": return "Execução furtiva • %.1fs • não faça barulho" % _display_seconds(action_remaining)
		"struggle": return "Disputa • pressione [E] repetidamente (%d/5) • %.1fs" % [struggle_presses, _display_seconds(action_remaining)]
	if reload_remaining > 0.0:
		var reload_status: String = "Recarregando • %.1fs • vulnerável" % _display_seconds(reload_remaining)
		if not _available() or not world.session.has_weapon("firearm"):
			return reload_status
		if _feedback_visible() and (feedback_text == _shot_busy_reason() or feedback_text == MELEE_RELOAD_HINT):
			reload_status += " • " + feedback_text
		if detailed:
			return reload_status + " • " + _ammo_hint() + _durability_suffix() + _vigor_suffix()
		return _compact_line([reload_status, _ammo_hint(), _condition_hint(), _compact_vigor_hint()])
	if dodge_remaining > 0.0:
		if counter_remaining > 0.0 and _bound_counter_present():
			var window: String = " • " + _counter_window_hint()
			if not world.session.has_weapon("melee"):
				return "Esquiva perfeita • sem arma corpo a corpo" + window
			if world.session.stamina < world.session.effort_cost("attack"):
				return "Esquiva perfeita • contra-ataque sem vigor" + _effort_hint("attack") + window
			if not _can_counter(counter_target):
				return "Esquiva perfeita • aproxime-se e mire no atacante" + window
			return "Esquiva perfeita • prepare o contra-ataque" + window
		return feedback_text if _feedback_visible() else "Esquivando"
	if counter_remaining > 0.0 and _bound_counter_present():
		var window: String = " • " + _counter_window_hint()
		if not world.session.has_weapon("melee"):
			return "Contra-ataque indisponível • sem arma corpo a corpo" + window
		if not _available():
			return "Contra-ataque indisponível • controles bloqueados"
		if melee_cooldown > 0.0 or swing_remaining > 0.0:
			return "Recuperando esquiva %.1fs" % _display_seconds(maxf(melee_cooldown, swing_remaining)) + window
		if world.session.stamina < world.session.effort_cost("attack"):
			var insufficient: String = "Contra-ataque indisponível • sem vigor" + _effort_hint("attack") + window
			return insufficient + _vigor_suffix() if detailed else _compact_line([insufficient, _compact_vigor_hint()])
		if not _can_counter(counter_target):
			return "Contra-ataque • aproxime-se e mire no atacante" + window
		var ready: String = "[Espaço] Contra-atacar" + _effort_hint("attack") + window
		return ready + _vigor_suffix() if detailed else _compact_line([ready, _compact_vigor_hint()])
	if swing_pending:
		var label: String = "Golpe pesado" if swing_kind == "heavy" else ("Contra-ataque" if swing_kind == "counter" else "Golpe")
		return label + " • preparando impacto"
	if heavy_recovery:
		var recovery: String = (feedback_text + " • " if _feedback_visible() else "") + _melee_recovery_hint()
		if not _available():
			return recovery
		var firearm_hint: String = _shot_hint() if world.session.has_weapon("firearm") else ""
		if detailed:
			return recovery + (" • " + firearm_hint if not firearm_hint.is_empty() else "") + _durability_suffix() + _vigor_suffix()
		var critical: String = _compact_critical_hint()
		# The preceding recovery already explains why the shot is blocked.
		var shot_status: String = "Tiro bloqueado" if not firearm_hint.is_empty() else ""
		return _compact_line([recovery, shot_status, critical, _ammo_hint() if not firearm_hint.is_empty() else "", _compact_vigor_hint(), _condition_hint() if critical.is_empty() else ""])
	if is_instance_valid(world) and is_instance_valid(world.player) and world.authoritative:
		var target = _target(1.45, true, true)
		if is_instance_valid(target):
			var downed: bool = target.knockdown_time > 0.0
			if downed or _can_stealth(target):
				var action: String = "Finalização" if downed else "Execução furtiva"
				if not _available():
					return action + " indisponível • controles bloqueados"
				if not world.session.has_weapon("melee"):
					return _context_prompt(action + " indisponível • sem arma corpo a corpo", detailed)
				if melee_cooldown > 0.0 or swing_remaining > 0.0:
					return _context_prompt(action + " indisponível • recuperando golpe", detailed, _melee_recovery_hint())
				var context_hint: String
				if world.session.stamina < world.session.effort_cost("execution"):
					context_hint = action + " indisponível • sem vigor"
				elif downed:
					# Space only finishes if the normal aim selection is also this target.
					context_hint = "[Espaço/E] Finalizar infectado caído" if _target() == target else "[E] Finalizar infectado caído"
				else:
					context_hint = "[E] Executar furtivamente"
				context_hint += _effort_hint("execution")
				return _context_prompt(context_hint, detailed)
	if _feedback_visible():
		# Keep contact feedback first, but expose recovery while the next shot settles.
		if _available():
			var has_firearm: bool = world.session.has_weapon("firearm")
			var recovery_hint: String = _melee_recovery_hint()
			var outcome: String = feedback_text + (" • " + recovery_hint if not recovery_hint.is_empty() else "")
			if detailed:
				if has_firearm:
					return outcome + " • " + _aim_hint() + " • " + _shot_hint() + _durability_suffix() + _vigor_suffix()
				return outcome + _durability_suffix() + _vigor_suffix()
			var critical: String = _durability_suffix(true).trim_prefix(" • ")
			return _compact_line([feedback_text, recovery_hint, _shot_hint() if has_firearm else "", critical, _aim_hint() if has_firearm and swing_remaining <= 0.0 else "", _compact_vigor_hint(), _condition_hint() if critical.is_empty() else ""])
		return feedback_text
	var controls: String = "[Espaço] Golpear • [E] Contexto • [Q] Esquiva • [R] Recarregar"
	if world.authoritative:
		if not _available():
			return "Combate indisponível • controles bloqueados"
		var attack_hint: String = "[Espaço] Golpear" if world.session.has_weapon("melee") else "Sem arma corpo a corpo"
		if world.session.has_weapon("melee") and world.session.stamina < world.session.effort_cost("attack"):
			attack_hint = "Golpe • sem vigor"
		var dodge_hint: String = "[Q] Esquiva" if world.session.stamina >= world.session.effort_cost("dodge") else "Esquiva • sem vigor"
		if melee_cooldown > 0.0 or swing_remaining > 0.0:
			if world.session.has_weapon("melee"):
				attack_hint = "Golpe em recuperação"
			dodge_hint = "Esquiva em recuperação • " + _melee_recovery_hint()
		var push_hint: String = "Empurrão" if world.session.stamina >= world.session.effort_cost("push") else "Empurrão • sem vigor"
		if melee_cooldown > 0.0 or swing_remaining > 0.0:
			push_hint = "Empurrão em recuperação"
		elif detailed:
			push_hint += _effort_hint("push")
			dodge_hint += _effort_hint("dodge")
			if world.session.has_weapon("melee"):
				attack_hint += _effort_hint("attack")
				if world.session.has_skill("combat_heavy"):
					attack_hint += " / pesado" + (" • sem vigor" if world.session.stamina < world.session.effort_cost("heavy") else "") + _effort_hint("heavy")
		var reload_hint: String = "[R] Recarregar"
		if not world.session.has_weapon("firearm"):
			reload_hint = "Sem arma de fogo"
		elif swing_remaining > 0.0:
			reload_hint = "Recarga indisponível durante golpe"
		elif magazine >= 4:
			reload_hint = "Carregador cheio"
		elif int(world.session.inventory.get("ammo", 0)) <= 0:
			reload_hint = "Sem munição de reserva"
		if not detailed:
			var has_firearm: bool = world.session.has_weapon("firearm")
			var critical: String = _durability_suffix(true).trim_prefix(" • ")
			# Keep actionable status ahead of optional precision/condition details.
			var aim: String = _aim_hint() if has_firearm else ""
			var unstable: bool = has_firearm and maxf(spread, _base_spread()) > 0.05
			var attack_low: bool = attack_hint.contains("sem vigor")
			var dodge_low: bool = dodge_hint.contains("sem vigor")
			var low_hint: String = "Golpe/Esquiva • sem vigor" if attack_low and dodge_low else (attack_hint if attack_low else (dodge_hint if dodge_low else ""))
			var reload_already_shown: bool = has_firearm and magazine <= 0 and int(world.session.inventory.get("ammo", 0)) > 0 and _shot_busy_reason().is_empty()
			return _compact_line([
				_compact_shot_hint() if has_firearm else "",
				critical, low_hint, aim if unstable else "",
				attack_hint if not attack_low else "",
				dodge_hint if not dodge_low else "",
				reload_hint if not reload_already_shown else "",
				aim if not unstable else "", _compact_vigor_hint(), push_hint,
				_condition_hint() if critical.is_empty() else ""
			])
		controls = attack_hint + " • " + dodge_hint + " • " + push_hint + " • " + reload_hint + _vigor_suffix()
	if world.authoritative:
		if world.session.has_weapon("firearm"):
			return _aim_hint() + " • " + _shot_hint() + _durability_suffix() + " • " + controls
		return controls + _durability_suffix()
	return controls
