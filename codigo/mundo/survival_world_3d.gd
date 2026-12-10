extends "res://codigo/mundo/isometric_world_3d.gd"

const SURVIVOR := preload("res://codigo/jogador/survival_actor_3d.gd")
const HUD_SCRIPT := preload("res://codigo/interface/survival_hud.gd")
const SAVE_PATH := "user://santa_luz_campaign_v2.json"
var session
var hud: CanvasLayer
var paused := false
var districts := {
	"residential": {"title": "RESIDENCIAL", "spawn": Vector3(-6, 0, 5), "danger": "baixo–médio"},
	"clinic": {"title": "CLÍNICA", "spawn": Vector3(2, 0, 4), "danger": "alto / rastejantes"},
	"industrial": {"title": "INDUSTRIAL", "spawn": Vector3(10, 0, 10), "danger": "alto / corredores"}
}
var magazine := 4
var reload_remaining := 0.0
var shot_cooldown := 0.0
var last_noise_radius := 0.0
var aim_screen := Vector2.ZERO
var mouse_aiming := false
var tracer: MeshInstance3D
var tracer_time := 0.0
var night_overlay: ColorRect
var damage_overlay: ColorRect
var damage_time := 0.0
var warned_dusk := false
var find_progress := 0.0
var generated_finds := 0
var dead_infected: Array[String] = []
var aim_marker: MeshInstance3D
var stamina := 100.0
var dodge_remaining := 0.0
var dodge_direction := Vector3.ZERO
var melee: Node
var _melee_impact_armed := false
var _blocked_attack_frame := -2
var _last_shot_input_frame := -2
var special_rng := RandomNumberGenerator.new()
var special_spawned := false
var exploration
var map_panel: Control
var skills_panel: Panel
var map_open := false
var skills_open := false
var new_run_armed := false
# Prompt sampling never caches actual interaction results.
const LOOT_PROMPT_INTERVAL := 0.1
var _loot_prompt_remaining := 0.0
var _district_signs: Array[Label3D] = []
var _map_draw_state: Array = []
var _hud_draw_state: Array = []
var _lighting_rig_id := 0
var _lighting_minute := -1.0
var _pointer_projection_state: Array = []
var _pointer_ground_point = null

func _ready() -> void:
	session = load("res://codigo/sistema/campaign_session.gd").new()
	exploration = load("res://codigo/mundo/exploration_map.gd").new()
	_build_environment()
	_build_arena()
	actors = Node3D.new()
	actors.name = "Actors"
	add_child(actors)
	player = SURVIVOR.new()
	player.name = "Survivor"
	player.is_player = true
	player.position = BASE + Vector3(1.5, 0, 1)
	actors.add_child(player)
	_add_infected(Vector3(-3, 0, 0), "walker")
	_add_infected(Vector3(-6, 0, -2), "walker")
	_add_infected(Vector3(4, 0, -2), "crawler")
	_add_infected(Vector3(6, 0, 1), "crawler")
	_add_infected(Vector3(9, 0, 1), "runner")
	_add_infected(Vector3(12, 0, 5), "walker")
	_build_resources()
	_build_district_signs()
	_build_camera()
	_build_hud()
	melee = preload("res://codigo/combate/survival_melee.gd").new()
	melee.world = self
	add_child(melee)
	special_rng.randomize()
	exploration.visit(player.position)
	_update_hud()
	_show_notice("Uma única porta. Explore a pé; não há missão nem quantidade mínima para voltar.")

func _add_infected(at: Vector3, kind: String) -> void:
	var actor := SURVIVOR.new()
	actor.name = kind.capitalize()
	actor.actor_kind = "infected"
	actor.is_player = false
	actor.infected_type = kind
	actor.position = at
	actor.set_meta("id", "%s_%d" % [kind, actors.get_child_count()])
	enemies.append(actor)
	actors.add_child(actor)

func find_infected(kind: String):
	for enemy in enemies:
		if _enemy_can_impact(enemy) and enemy.infected_type == kind:
			return enemy
	return null

func is_home() -> bool:
	return session.in_shelter

func _player_can_act() -> bool:
	return is_instance_valid(player) and not player.is_queued_for_deletion() and player.active and player.health > 0 and not session.permadead

func controls_blocked() -> bool:
	return is_home() or finished or simulation_paused() or not _player_can_act()

func simulation_paused() -> bool:
	return paused or skills_open

func start_outing(_district := "residential") -> void:
	if not is_home() or finished or simulation_paused() or not _player_can_act():
		return
	_clear_player_actions()
	session.begin_outing()
	while session.stash.ammo > 0 and session.inventory.ammo < 4 and session.bag_count() < session.capacity:
		session.stash.ammo -= 1
		session.inventory.ammo += 1
	player.position = BASE + Vector3(2, 0, 1.8)
	player.immunity = 0.5
	damage_time = 0.0
	damage_overlay.color.a = 0.0
	_follow_camera(0.0)
	if mouse_aiming:
		_update_pointer_aim()
	_show_notice("Saída pela porta • mundo contínuo. %s. Volte quando quiser." % conditions_text())
	_maybe_spawn_special()
	_update_hud()

func sight_range(_kind: String) -> float:
	return 6.5 + (2.0 if session.is_night() else 0.0) + (1.2 if session.condition_index == 2 else 0.0)

func current_district() -> String:
	return "residential" if player.position.x < -1 else "clinic" if player.position.x < 7 else "industrial"

func district_name() -> String:
	return districts[current_district()].title

func conditions_text() -> String:
	return ["Calmo", "Vento • ruídos abafados", "Agitados • visão ampliada"][session.condition_index]

func ammo_count() -> int:
	return session.inventory.ammo

func stamina_limit() -> float:
	# Reserves below half reduce effort capacity first, not current health.
	return 50.0 + clampf(minf(session.hunger, session.thirst), 0.0, 50.0)

func sprint_requested() -> bool:
	return Input.is_key_pressed(KEY_SHIFT) and not Input.is_key_pressed(KEY_CTRL) and Input.get_vector("move_left", "move_right", "move_up", "move_down").length_squared() > 0

func can_sprint() -> bool:
	return not player_action_locked() and not _melee_impact_armed and not player.sprint_exhausted and stamina > 0 and player.attack_time <= 0 and player.stun_time <= 0 and reload_remaining <= 0 and dodge_remaining <= 0

func provisions_blocked() -> bool:
	return _melee_impact_armed or (sprint_requested() and can_sprint()) or player.attack_time > 0 or player.attack_pending or Input.is_action_pressed("attack") or Input.is_action_just_pressed("attack") or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or reload_remaining > 0 or shot_cooldown > 0 or dodge_remaining > 0 or player.stun_time > 0 or melee.mode != "idle"

func regenerate_stamina(delta: float) -> void:
	if not is_finite(delta) or delta <= 0.0 or simulation_paused() or not _player_can_act():
		return
	stamina = minf(stamina, stamina_limit())
	if _melee_impact_armed or player.sprinting or player.attack_pending or player.attack_time > 0 or player.stun_time > 0 or melee.mode != "idle":
		return
	# These timers have not advanced yet. Recover only after all have expired.
	var recovery_seconds := maxf(0.0, delta - maxf(dodge_remaining, maxf(shot_cooldown, reload_remaining)))
	var moving := Input.get_vector("move_left", "move_right", "move_up", "move_down").length_squared() > 0 and not controls_blocked() and not map_open
	stamina = minf(stamina_limit(), stamina + recovery_seconds * (7.0 if moving else 14.0))

func begin_melee_swing() -> bool:
	# Actor polls the global edge even if a modal consumed its event.
	# A successful immediate shot wins over an uncommitted melee edge in the
	# same input window, without locking melee for the entire shot cooldown.
	if Input.is_action_just_pressed("attack") and Engine.get_physics_frames() <= maxi(_blocked_attack_frame, _last_shot_input_frame) + 1:
		return false
	if player_action_locked() or dodge_remaining > 0 or player.stun_time > 0 or player.attack_pending or player.attack_time > 0 or _melee_impact_armed or not can_melee():
		return false
	if stamina < 12.0:
		_show_notice("Sem vigor para golpear. Caminhe ou pare para recuperar.")
		return false
	stamina -= 12.0
	_melee_impact_armed = true
	return true

func can_melee() -> bool:
	if session.melee_durability <= 0:
		_show_notice("Pé de cabra quebrado. Repare na oficina do abrigo.")
		return false
	return not controls_blocked() and reload_remaining <= 0

func emit_noise(origin: Vector3, radius: float) -> void:
	if controls_blocked() or not origin.is_finite() or not is_finite(radius) or radius <= 0.0:
		return
	last_noise_radius = radius
	var effective := radius * (0.7 if session.condition_index == 1 else 1.0) * (1.2 if session.is_night() else 1.0)
	if skill_active("stealth_1"):
		effective *= 0.8
	var height := Vector3(0, 0.45, 0)
	var range_squared := effective * effective
	var query: PhysicsRayQueryParameters3D
	var space := get_world_3d().direct_space_state
	for enemy in enemies:
		# Confirmed pursuit ignores noise; dead and retiring actors cannot listen.
		if not is_instance_valid(enemy) or not enemy.active or enemy.health <= 0 or enemy.is_queued_for_deletion() or enemy.get_parent() != actors or enemy.alert_state == "chase":
			continue
		var at: Vector3 = enemy.global_position
		if at.distance_squared_to(origin) > range_squared:
			continue
		# Reuse the query for all eligible listeners in this emission.
		if query == null:
			query = PhysicsRayQueryParameters3D.create(origin + height, at + height, 1)
			query.hit_from_inside = true
		else:
			query.to = at + height
		var audible := effective
		# Occlusion muffles sound rather than making solid scenery soundproof.
		if not space.intersect_ray(query).is_empty():
			audible *= 0.6
		enemy.hear_noise(origin, audible)

func player_attack(attacker: CharacterBody3D, _direction: Vector2) -> void:
	# Frozen simulation must not consume the paid impact.
	if simulation_paused():
		return
	# The paid swing owns exactly one impact, regardless of callback timing.
	if not _melee_impact_armed or attacker != player or not is_instance_valid(attacker) or player.attack_pending:
		return
	_melee_impact_armed = false
	if player_action_locked() or not player.active or player.stun_time > 0.0 or dodge_remaining > 0.0 or reload_remaining > 0.0 or session.melee_durability <= 0.0:
		return
	if mouse_aiming:
		_update_pointer_aim()
	session.melee_durability = _subtract_to_zero(session.melee_durability, weapon_wear(4))
	emit_noise(attacker.global_position, 9)
	for enemy in _sweep_targets(attacker.global_position, attacker.aim_direction, 0.25, false):
		enemy.receive_melee(30 if skill_active("combat_1") else 25)
		_remove_if_dead(enemy)

func _remove_if_dead(enemy: CharacterBody3D) -> void:
	if not is_instance_valid(enemy) or enemy not in enemies or enemy.health > 0:
		return
	var id := str(enemy.get_meta("id"))
	enemies.erase(enemy)
	enemy.queue_free()
	if not dead_infected.has(id):
		dead_infected.append(id)
		session.award_xp("combat", 1)
		_show_notice("Infectado eliminado")

func enemy_attack(enemy: CharacterBody3D) -> void:
	if not controls_blocked() and is_instance_valid(player) and player.active and _enemy_can_impact(enemy) and enemy.knockdown_time <= 0.0 and enemy.stun_time <= 0.0:
		# Contextual struggle attacks can resolve slightly farther away than normal melee.
		if enemy.global_position.distance_to(player.global_position) > 1.65:
			return
		var height := Vector3(0, 0.45, 0)
		var query := PhysicsRayQueryParameters3D.create(enemy.global_position + height, player.global_position + height, 1)
		query.hit_from_inside = true
		if not get_world_3d().direct_space_state.intersect_ray(query).is_empty():
			return
		var before: int = player.health
		player.take_damage(20 if enemy.infected_type == "special" else 18 if enemy.infected_type == "runner" else 12)
		if enemy.infected_type == "special" and player.health < before and player.active:
			if session.try_infect(special_rng.randf()):
				_show_notice("INFECÇÃO detectada. Procure a cura rara na clínica.")
		_update_hud()

func damage_flash() -> void:
	_melee_impact_armed = false
	player.sprinting = false
	player.velocity = Vector3.ZERO
	dodge_remaining = 0.0
	dodge_direction = Vector3.ZERO
	damage_time = 0.3
	damage_overlay.color.a = damage_time * 0.8
	# Whole-HP actor damage must not discard the fractional model remainder.
	session.health = minf(100.0, float(player.health) + fposmod(session.health, 1.0)) if player.health > 0 else 0.0
	if melee != null:
		melee.interrupt()
	_show_notice("Ferido! Afaste-se antes do próximo golpe.")

func begin_reload() -> void:
	if player_action_locked() or reload_remaining > 0 or magazine >= 4 or dodge_remaining > 0:
		return
	# Do not overlap a new reload with a committed melee action or hit stun.
	if _melee_impact_armed or player.attack_pending or player.attack_time > 0 or player.stun_time > 0:
		return
	if session.firearm_durability <= 0:
		_show_notice("Pistola quebrada. Repare na oficina do abrigo.")
		return
	if ammo_count() <= 0:
		_show_notice("Sem munição de reserva")
		return
	reload_remaining = session.reload_duration()
	_show_notice("RECARREGANDO — você continua vulnerável")

func shoot() -> void:
	if player_action_locked() or reload_remaining > 0 or shot_cooldown > 0 or player.stun_time > 0 or dodge_remaining > 0 or player.attack_pending or _melee_impact_armed:
		return
	if session.firearm_durability <= 0:
		_show_notice("Pistola quebrada. Repare na oficina do abrigo.")
		return
	if magazine <= 0:
		_show_notice("Carregador vazio. [R] Recarregar")
		return
	magazine -= 1
	session.firearm_durability = _subtract_to_zero(session.firearm_durability, weapon_wear(5))
	shot_cooldown = 0.45
	emit_noise(player.global_position, 25)
	var origin := player.global_position + Vector3(0, 0.43, 0)
	var end: Vector3 = origin + player.aim_direction * 16.0
	var query := PhysicsRayQueryParameters3D.create(origin, end, 1 | 4)
	query.hit_from_inside = true
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		end = hit.position
		var target = hit.collider
		if is_instance_valid(target) and target is CharacterBody3D and _enemy_can_impact(target):
			target.take_damage(35)
			_remove_if_dead(target)
	_show_tracer(origin, end)

func _show_tracer(origin: Vector3, destination: Vector3) -> void:
	# Reuse one mesh and material for the current encounter.
	if not is_instance_valid(tracer) or tracer.is_queued_for_deletion():
		if is_instance_valid(tracer):
			tracer.hide()
		tracer = MeshInstance3D.new()
		tracer.mesh = ImmediateMesh.new()
		var material := _material(Color("#f8d892"))
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		tracer.material_override = material
		add_child(tracer)
	var line := tracer.mesh as ImmediateMesh
	line.clear_surfaces()
	line.surface_begin(Mesh.PRIMITIVE_LINES)
	line.surface_add_vertex(origin)
	line.surface_add_vertex(destination)
	line.surface_end()
	tracer.show()
	tracer_time = 0.09

## Reset only transient actions; ammunition, stamina and progression stay owned by the session/world.
func _clear_player_actions() -> void:
	last_noise_radius = 0.0
	_melee_impact_armed = false
	_interact_requested = false
	_loot_prompt_remaining = 0.0
	reload_remaining = 0.0
	shot_cooldown = 0.0
	dodge_remaining = 0.0
	dodge_direction = Vector3.ZERO
	player.velocity = Vector3.ZERO
	player.attack_pending = false
	player.attack_time = 0.0
	player.cooldown = 0.0
	player.stun_time = 0.0
	player.immunity = 0.0
	player.sprinting = false
	player.sprint_exhausted = false
	player.sprint_noise = 0.0
	if melee != null:
		melee.reset()
	tracer_time = 0.0
	if is_instance_valid(tracer):
		tracer.hide()
		tracer.queue_free()
	tracer = null

## The safehouse ends an encounter without respawning or healing infected.
func _clear_enemy_actions() -> void:
	for enemy in enemies:
		if not is_instance_valid(enemy):
			continue
		enemy.alert_state = "idle"
		enemy.attack_pending = false
		enemy.attack_time = 0.0
		enemy.confirm_time = 0.0
		enemy.memory_time = 0.0
		enemy.investigation_target = enemy.global_position
		enemy.velocity = Vector3.ZERO

func player_died() -> void:
	if finished:
		return
	paused = false
	finished = true
	player.active = false
	player.health = 0
	session.die()
	_clear_player_actions()
	_clear_enemy_actions()
	if session.permadead:
		permanent_end()
		return
	map_open = false
	skills_open = false
	map_panel.visible = false
	skills_panel.visible = false
	magazine = 0
	ending_panel.visible = true
	ending_panel.get_node("EndingText").text = "VOCÊ MORREU\nCarga perdida. Depósito seguro.\n[Enter] Voltar ao abrigo"
	_show_notice("Itens carregados perdidos. XP, habilidades e infecção preservados.")
	_update_hud()

func recover_at_home() -> void:
	if not finished or session.permadead or not is_home():
		return
	_restore_shelter_actor()

func _restore_shelter_actor() -> void:
	_clear_player_actions()
	finished = false
	ending_panel.visible = false
	player.active = true
	player.health = _display_health()
	player.position = BASE + Vector3(1.5, 0, 1)
	_follow_camera(0.0)
	damage_time = 0.0
	damage_overlay.color.a = 0.0
	_update_hud()

func _display_health() -> int:
	# Keep the existing whole-HP display, but zero must mean actual death.
	return maxi(1, int(session.health)) if session.health > 0.0 else 0

func _sync_health_from_actor() -> void:
	# The actor displays whole HP; matching values must not erase model precision.
	if player.health != _display_health():
		session.health = player.health

func _loot_available(item: Node3D) -> bool:
	return super._loot_available(item) and item.has_meta("id") and item.has_meta("kind") and not session.collected.has(str(item.get_meta("id")))

func interact_nearest() -> void:
	if player_action_locked():
		return
	if player.global_position.distance_to(BASE) < 2:
		_sync_health_from_actor()
		session.return_home()
		_clear_player_actions()
		_clear_enemy_actions()
		_follow_camera(0.0)
		damage_time = 0.0
		damage_overlay.color.a = 0.0
		_update_hud()
		_show_notice("Carga depositada. Abrigo seguro: descanse, repare ou saia novamente.")
		return
	var item := nearest_loot()
	if item == null:
		return
	if not session.collect(str(item.get_meta("id")), str(item.get_meta("kind"))):
		_show_notice("Mochila cheia. Consuma algo ou volte ao abrigo.")
		return
	item.set_meta("collected", true)
	item.visible = false
	_show_notice("Recolhido: %s • Mochila %d/%d" % [item.get_meta("label"), session.bag_count(), session.capacity])
	# Dynamic finds persist through collected IDs, not hidden scene nodes.
	if str(item.get_meta("id")).begins_with("find_"):
		pickups.erase(item)
		item.queue_free()

func _physics_process(delta: float) -> void:
	if not is_finite(delta) or delta <= 0.0:
		return
	# Consume the event once in the physics step, even after a short press/release.
	var interact_requested := _interact_requested
	_interact_requested = false
	if simulation_paused():
		return
	if finished and not session.permadead:
		session.tick(delta)
		if session.permadead:
			permanent_end()
	if not finished:
		regenerate_stamina(delta)
	dodge_remaining = _subtract_to_zero(dodge_remaining, delta)
	if dodge_remaining == 0.0:
		dodge_direction = Vector3.ZERO
	if not finished and _validate_contextual_target():
		melee.tick(delta)
	notice_time = _subtract_to_zero(notice_time, delta)
	_loot_prompt_remaining = _subtract_to_zero(_loot_prompt_remaining, delta)
	shot_cooldown = _subtract_to_zero(shot_cooldown, delta)
	tracer_time = _subtract_to_zero(tracer_time, delta)
	if tracer_time <= 0 and is_instance_valid(tracer) and tracer.visible:
		tracer.hide()
	if reload_remaining > 0 and (controls_blocked() or session.firearm_durability <= 0.0):
		reload_remaining = 0.0
	if reload_remaining > 0:
		reload_remaining = _subtract_to_zero(reload_remaining, delta)
		if reload_remaining == 0:
			var rounds := mini(4 - magazine, ammo_count())
			session.inventory.ammo -= rounds
			magazine += rounds
	if not finished:
		_sync_health_from_actor()
		session.tick(delta)
		# Needs can lower the capacity during this very tick.
		stamina = minf(stamina, stamina_limit())
		player.health = _display_health()
		if session.permadead:
			permanent_end()
		elif session.health <= 0.0:
			player.active = false
			player_died()
		if not is_home() and not finished:
			var discovered_before: int = exploration.discovered.size()
			var new_cells: int = exploration.visit(player.position)
			if new_cells > 0:
				session.award_xp("explore", new_cells * 2)
			if exploration.discovered.size() > discovered_before:
				session.award_xp("discovery", (exploration.discovered.size() - discovered_before) * 8)
		if not finished and (not is_home() or session.resting):
			_advance_find_progress(delta)
		if not finished and damage_time <= 0.0 and melee.mode == "idle" and not session.is_night() and session.minutes_until_dark() <= 60 and not warned_dusk:
			warned_dusk = true
			_show_notice("Vai escurecer em menos de uma hora. À noite eles percebem você mais longe.")
		if session.minutes_until_dark() > 60:
			warned_dusk = false
	damage_time = _subtract_to_zero(damage_time, delta)
	damage_overlay.color.a = damage_time * 0.8
	if not player_action_locked() and interact_requested:
		interact_nearest()
	_follow_camera(delta)
	if not player_action_locked() and mouse_aiming:
		_update_pointer_aim()
	_update_hud()

## Use the shared lighting rig without changing its profile or rebuilding sky radiance every frame.
func _sync_environment() -> void:
	if scene_lighting != null:
		var minute := floorf(session.minute)
		var id := scene_lighting.get_instance_id()
		if id != _lighting_rig_id or minute != _lighting_minute:
			scene_lighting.set_time(minute)
			_lighting_rig_id = id
			_lighting_minute = minute
	# Keep the existing night danger cue separate from actual scene illumination.
	var alpha := 0.32 if session.is_night() and not is_home() else 0.0
	if not is_equal_approx(night_overlay.color.a, alpha):
		night_overlay.color.a = alpha

func _show_notice(message: String) -> void:
	_loot_prompt_remaining = 0.0
	super._show_notice(message)

func _update_hud() -> void:
	if hud == null:
		return
	_sync_environment()
	if map_panel != null and map_open:
		_refresh_exploration_map()
	else:
		_map_draw_state.clear()
	if skills_panel != null and skills_open:
		skills_panel.refresh()
	for sign in _district_signs:
		if is_instance_valid(sign):
			var discovered: bool = exploration.discovered.has(str(sign.get_meta("poi")))
			if sign.visible != discovered:
				sign.visible = discovered
	aim_marker.visible = not controls_blocked() and not map_open and mouse_aiming
	if notice_time <= 0 and not finished:
		if session.hunger <= 0.0 or session.thirst <= 0.0:
			_loot_prompt_remaining = 0.0
			var critical := "FOME E SEDE CRÍTICAS" if session.hunger <= 0.0 and session.thirst <= 0.0 else "FOME CRÍTICA" if session.hunger <= 0.0 else "SEDE CRÍTICA"
			hint_label.text = critical + (". [1/2] Consumir do depósito." if is_home() else ". [1/2] Consumir. [F] Interagir.")
		elif is_home():
			_loot_prompt_remaining = 0.0
			hint_label.text = "Descanso gradual. [1/2/3] Consumir do depósito. [Enter] Sair no residencial."
		elif player.position.distance_to(BASE) < 2:
			_loot_prompt_remaining = 0.0
			hint_label.text = "[F] Entrar no abrigo e depositar tudo — sem quantidade mínima"
		elif _loot_prompt_remaining <= 0.0 and not map_open:
			_loot_prompt_remaining = LOOT_PROMPT_INTERVAL
			var item := nearest_loot()
			if item != null:
				hint_label.text = "[F] Pegar " + str(item.get_meta("label"))
			else:
				hint_label.text = "EXPLORAÇÃO LIVRE • " + district_name() + " • Abrigo a %dm" % player.position.distance_to(BASE)
	if melee != null and melee.mode != "idle":
		_loot_prompt_remaining = 0.0
		hint_label.text = melee.prompt()
	# Shelter help mirrors the current notice, not the previous frame.
	_refresh_hud_controls()

func _refresh_hud_controls() -> void:
	# Keep continuous bar values exact; only cache integer clock displays.
	# Snapshot bag values rather than holding mutable dictionary references.
	var state: Array = [hud.get_instance_id(), session.get_instance_id(),
		player.health, session.hunger, session.thirst, stamina, session.infection,
		session.immunity_minutes, session.xp, magazine, reload_remaining,
		session.firearm_durability, session.melee_durability, int(session.minute),
		int(session.minutes_until_dark()), session.condition_index, current_district(),
		is_home(), finished, paused, skills_open, session.permadead, session.resting,
		session.expedition, session.handling_level, session.capacity,
		session.inventory.values(), session.stash.values(), skill_active("workshop_special"),
		hint_label.text if is_home() or finished else ""]
	if state == _hud_draw_state:
		return
	_hud_draw_state = state
	hud.refresh()

func _refresh_exploration_map() -> void:
	var at := Vector2(player.position.x, player.position.z)
	# Knowledge only grows during play; checkpoint loading replaces the model.
	# Include the model identity, marker and waypoint so reopening or loading
	# cannot retain an obsolete rendering even when knowledge counts match.
	var state: Array = [exploration.get_instance_id(), at, exploration.cell_size,
		exploration.visited.size(), exploration.discovered.size(),
		exploration.has_waypoint, exploration.waypoint]
	if state == _map_draw_state:
		return
	_map_draw_state = state
	map_panel.player_position = at
	map_panel.refresh()

func _project_pointer_ground():
	var origin := camera.project_ray_origin(aim_screen)
	var ray := camera.project_ray_normal(aim_screen)
	return Plane(Vector3.UP, 0).intersects_ray(origin, ray)

func _update_pointer_aim() -> void:
	# Cache only the camera-to-ground projection, never the actor's aim or a hit.
	var state: Array = [camera.get_instance_id(), camera.get_camera_transform(),
		camera.get_viewport().get_visible_rect(), aim_screen, camera.projection,
		camera.keep_aspect, camera.size, camera.fov, camera.near, camera.frustum_offset,
		camera.h_offset, camera.v_offset]
	if state != _pointer_projection_state:
		_pointer_projection_state = state
		_pointer_ground_point = _project_pointer_ground()
	if _pointer_ground_point != null:
		player.aim_at(_pointer_ground_point)
		var marker: Vector3 = _pointer_ground_point + Vector3(0, 0.025, 0)
		if aim_marker.position != marker:
			aim_marker.position = marker

# Observe attack edges before GUI consumption, without consuming other input.
func _input(event: InputEvent) -> void:
	if event.is_action_pressed("attack"):
		_blocked_attack_frame = Engine.get_physics_frames() if player_action_locked() else -2

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact"):
		if not player_action_locked():
			_interact_requested = true
		return
	if event is InputEventMouseMotion:
		aim_screen = event.position
		mouse_aiming = true
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not player_action_locked():
			aim_screen = event.position
			mouse_aiming = true
			_update_pointer_aim()
			var before := magazine
			shoot()
			if magazine < before:
				_last_shot_input_frame = Engine.get_physics_frames()
	if event is InputEventKey and event.pressed and not event.echo:
		var key: Key = event.keycode if event.keycode != 0 else event.physical_keycode
		if key == KEY_M:
			toggle_map()
			return
		if key == KEY_K:
			toggle_skills()
			return
		if key == KEY_ESCAPE and skills_open:
			toggle_skills()
			return
		if key == KEY_ESCAPE and map_open:
			toggle_map()
			return
		if key == KEY_N and finished and session.permadead:
			_request_new_run()
			return
		if simulation_paused() and key != KEY_ESCAPE:
			return
		if map_open:
			return
		if key == KEY_R:
			begin_reload()
		elif key == KEY_ENTER:
			if finished:
				recover_at_home()
			elif is_home():
				start_outing()
		elif key == KEY_ESCAPE:
			if not finished:
				paused = not paused
				if paused:
					_blocked_attack_frame = Engine.get_physics_frames()
				_interact_requested = false
				_update_hud()
		elif key == KEY_1:
			consume("food")
		elif key == KEY_2:
			consume("water")
		elif key == KEY_3:
			consume("medicine")
		elif key == KEY_4:
			consume("cure")
		elif key == KEY_T:
			toggle_rest()
		elif key == KEY_F5:
			manual_save()
		elif key == KEY_F9:
			manual_load()
		elif key == KEY_F8:
			manual_load(true)
		elif key == KEY_Q:
			request_dodge()
		elif key == KEY_E:
			if not controls_blocked() and not _melee_impact_armed and dodge_remaining <= 0.0 and _validate_contextual_target():
				melee.press()
				if melee.mode != "idle":
					_melee_impact_armed = false
					_validate_contextual_target()

func _validate_contextual_target() -> bool:
	if melee.mode == "idle":
		return true
	var target = melee.target
	if controls_blocked() or not _enemy_can_impact(target) or (melee.mode != "struggle" and session.melee_durability <= 0.0) or target.global_position.distance_to(player.global_position) > 1.65 or not _clear_combat_line(player.global_position, target.global_position):
		melee.reset()
		_show_notice("Combate interrompido: alvo indisponível ou obstruído.")
		return false
	return true

func _request_new_run() -> void:
	# Reloading is only safe when this prototype owns the current scene.
	var tree := get_tree()
	if tree == null or tree.current_scene != self or scene_file_path.is_empty():
		new_run_armed = false
		_show_notice("Não é possível reiniciar esta cena isolada.")
		return
	if not new_run_armed:
		new_run_armed = true
		ending_panel.get_node("EndingText").text = "INICIAR OUTRA PARTIDA?\nO progresso desta partida não será transferido.\n[N] Confirmar nova partida"
		return
	var error := tree.reload_current_scene()
	if error != OK:
		new_run_armed = false
		ending_panel.get_node("EndingText").text = "MORTE DEFINITIVA\n[N] Nova partida (confirmar duas vezes)"
		_show_notice("Não foi possível reiniciar: " + error_string(error))

func skill_active(id: String) -> bool:
	return session.has_skill(id) if session.has_method("has_skill") else false

# Suppress floating-point residue at an exhausted resource or expired timer.
func _subtract_to_zero(value: float, amount: float) -> float:
	var remaining := value - amount
	return remaining if remaining > 0.000000001 else 0.0

func weapon_wear(amount: float) -> float:
	return amount * (0.8 if skill_active("workshop_1") else 1.0)

func player_action_locked() -> bool:
	return controls_blocked() or map_open or (melee != null and melee.mode != "idle")

func toggle_map() -> void:
	if finished or simulation_paused() or is_home():
		return
	if not map_open and melee.mode != "idle":
		_show_notice("Conclua a ação de combate antes de abrir o mapa.")
		return
	map_open = not map_open
	if map_open:
		_blocked_attack_frame = Engine.get_physics_frames()
	_melee_impact_armed = false
	_interact_requested = false
	_loot_prompt_remaining = 0.0
	map_panel.visible = map_open
	player.sprinting = false
	player.attack_pending = false
	player.attack_time = 0
	player.velocity = Vector3.ZERO
	melee.reset()
	dodge_remaining = 0
	dodge_direction = Vector3.ZERO
	_update_hud()

func toggle_skills() -> void:
	if finished or paused:
		return
	if not skills_open and melee.mode != "idle":
		_show_notice("Conclua a ação de combate antes de abrir habilidades.")
		return
	skills_open = not skills_open
	if skills_open:
		_blocked_attack_frame = Engine.get_physics_frames()
	_interact_requested = false
	skills_panel.visible = skills_open
	map_open = false
	map_panel.visible = false
	skills_panel.refresh()
	_update_hud()

func buy_skill(id: String) -> void:
	if not skills_open or finished:
		return
	_show_notice("Habilidade adquirida e ativa." if session.buy_skill(id) else "Requisito ou XP insuficiente.")
	skills_panel.refresh()

func study_manual(kind: String) -> void:
	if not skills_open or finished:
		return
	_show_notice("Manual estudado: habilidade especial ativa, sem custo de XP." if session.study_manual(kind) else "Leve o manual ao abrigo para estudar.")
	skills_panel.refresh()

func permanent_end() -> void:
	paused = false
	finished = true
	player.active = false
	player.health = 0
	_clear_player_actions()
	_clear_enemy_actions()
	map_open = false
	skills_open = false
	map_panel.visible = false
	skills_panel.visible = false
	ending_panel.visible = true
	ending_panel.get_node("EndingText").text = "MORTE DEFINITIVA\nA infecção encerrou esta partida.\n[N] Nova partida (confirmar duas vezes)"
	_show_notice("A infecção encerrou esta partida; descanso e retorno não podem revivê-la.")
	_update_hud()

func request_dodge() -> void:
	if player_action_locked() or stamina < 25 or dodge_remaining > 0 or player.stun_time > 0:
		return
	var movement := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if movement.is_zero_approx() and mouse_aiming:
		_update_pointer_aim()
	dodge_direction = player.world_to_walk(movement) if movement.length() > 0 else player.aim_direction
	stamina -= 25
	player.sprinting = false
	dodge_remaining = 0.18
	_melee_impact_armed = false
	reload_remaining = 0
	player.attack_pending = false
	player.attack_time = 0
	_show_notice("Esquiva • -25 vigor")

func spawn_special(at: Vector3):
	# Spawns must be on the arena ground and belong to an active outing.
	if controls_blocked() or special_spawned or not at.is_finite() or not is_zero_approx(at.y) or at.x < -1 or not exploration.BOUNDS.has_point(Vector2(at.x, at.z)):
		return null
	_add_infected(at, "special")
	var enemy: CharacterBody3D = enemies.back()
	enemy.set_meta("id", "special_rare")
	special_spawned = true
	return enemy

func _maybe_spawn_special() -> void:
	if controls_blocked() or special_spawned or special_rng.randf() >= 0.04:
		return
	var spawn := Vector3(5, 0, -3.8) if special_rng.randf() < 0.5 else Vector3(13, 0, 2)
	if spawn.distance_to(player.position) >= 8:
		spawn_special(spawn)

func _build_hud() -> void:
	var effects := CanvasLayer.new()
	effects.layer = 1
	add_child(effects)
	night_overlay = ColorRect.new()
	night_overlay.size = Vector2(640, 360)
	night_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	night_overlay.color = Color(0.025, 0.045, 0.13, 0)
	effects.add_child(night_overlay)
	damage_overlay = ColorRect.new()
	damage_overlay.size = Vector2(640, 360)
	damage_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	damage_overlay.color = Color(0.6, 0.05, 0.02, 0)
	effects.add_child(damage_overlay)
	hud = HUD_SCRIPT.new()
	hud.world = self
	add_child(hud)
	hint_label = hud.notice_label
	var overlay := CanvasLayer.new()
	overlay.layer = 4
	add_child(overlay)
	map_panel = load("res://codigo/interface/exploration_map_panel.gd").new()
	map_panel.model = exploration
	map_panel.close_requested.connect(toggle_map)
	overlay.add_child(map_panel)
	skills_panel = preload("res://codigo/interface/survival_skills_panel.gd").new()
	skills_panel.world = self
	overlay.add_child(skills_panel)
	var ending_layer := CanvasLayer.new()
	ending_layer.layer = 3
	add_child(ending_layer)
	ending_panel = PanelContainer.new()
	ending_panel.position = Vector2(130, 118)
	ending_panel.size = Vector2(380, 120)
	ending_panel.visible = false
	ending_layer.add_child(ending_panel)
	var text := Label.new()
	text.name = "EndingText"
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	text.add_theme_font_size_override("font_size", 18)
	ending_panel.add_child(text)
	aim_marker = MeshInstance3D.new()
	var ring := TorusMesh.new()
	ring.inner_radius = 0.12
	ring.outer_radius = 0.15
	aim_marker.mesh = ring
	var material := _material(Color("#eed6a0"))
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	aim_marker.material_override = material
	add_child(aim_marker)

func _build_resources() -> void:
	_add_resource("r_food_0", "food", Vector3(-5, 0, 1))
	_add_resource("r_water_0", "water", Vector3(-4, 0, 2.5))
	_add_resource("r_food_1", "food", Vector3(-11, 0, 5))
	_add_resource("r_water_1", "water", Vector3(-6, 0, -3.5))
	_add_resource("c_med_0", "medicine", Vector3(2, 0, -3.5))
	_add_resource("c_med_1", "medicine", Vector3(5, 0, -4))
	_add_resource("c_med_2", "medicine", Vector3(6, 0, 3.5))
	_add_resource("i_scrap_0", "scrap", Vector3(9, 0, -3))
	_add_resource("i_scrap_1", "scrap", Vector3(12, 0, 1))
	_add_resource("i_scrap_2", "scrap", Vector3(13, 0, 8))
	_add_resource("i_ammo_0", "ammo", Vector3(10, 0, 4))
	_add_resource("manual_c_0", "manual_combat", Vector3(-2, 0, 4))
	_add_resource("manual_st_0", "manual_stealth", Vector3(-10, 0, 9))
	_add_resource("manual_su_0", "manual_survival", Vector3(3, 0, -4.3))
	_add_resource("manual_w_0", "manual_workshop", Vector3(12, 0, 11))
	_add_resource("clinic_cure_0", "cure", Vector3(5, 0, -4.6))

func _add_resource(id: String, kind: String, at: Vector3) -> void:
	var labels := {"food": "Enlatado", "water": "Água", "medicine": "Medicamento", "scrap": "Sucata", "ammo": "Munição"}
	var colors := {"food": "#d0a354", "water": "#7299a0", "medicine": "#c8c3a0", "scrap": "#a98268", "ammo": "#d5b779"}
	labels.merge({"cure": "Cura rara", "manual_combat": "Manual de combate", "manual_stealth": "Manual de furtividade", "manual_survival": "Manual de sobrevivência", "manual_workshop": "Manual de oficina"})
	colors.merge({"cure": "#86dca4", "manual_combat": "#d08770", "manual_stealth": "#9fb4a1", "manual_survival": "#c9bf7b", "manual_workshop": "#b5a0ce"})
	_spawn_loot(labels[kind], at, colors[kind])
	var item: Node3D = pickups.back()
	item.set_meta("id", id)
	item.set_meta("kind", kind)
	var taken: bool = session.collected.has(id)
	item.set_meta("collected", taken)
	item.visible = not taken
	var label := Label3D.new()
	label.text = labels[kind]
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.position.y = 0.7
	label.font_size = 24
	label.pixel_size = 0.01
	label.outline_size = 6
	item.add_child(label)

func _build_district_signs() -> void:
	for entry in [["RESIDENCIAL\nComida / água • baixo–médio", Vector3(-7, 0, -4.8), "residential"], ["CLÍNICA\nRemédios • alto", Vector3(3, 0, -4.8), "clinic"], ["PÁTIO INDUSTRIAL\nSucata • alto", Vector3(11, 0, -4.8), "industrial"], ["ABRIGO\n[F] Voltar quando quiser", BASE, "shelter"]]:
		var label := Label3D.new()
		label.name = "DistrictSign"
		label.text = entry[0]
		var point: Vector2 = exploration.POIS[entry[2]].position
		label.position = Vector3(point.x, 2.5, point.y)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.font_size = 32
		label.pixel_size = 0.015
		label.outline_size = 10
		label.set_meta("poi", entry[2])
		label.add_to_group("poi_signs")
		label.visible = false
		add_child(label)
		_district_signs.append(label)

func _advance_find_progress(delta: float) -> void:
	if not is_finite(delta) or delta <= 0.0:
		return
	var total := find_progress + delta * 1.5
	if not is_finite(total):
		return
	find_progress = fposmod(total, 360.0)
	# At most three finds can appear in one tick; blocked intervals do not accumulate.
	for i in range(int(minf(floorf(total / 360.0), 3.0))):
		if not _add_new_find():
			break

func _add_new_find() -> bool:
	if generated_finds >= 4096:
		return false
	# The saved history owns outstanding IDs, even if their visual nodes are hidden or lost.
	var at := _find_position(generated_finds)
	var outstanding := 0
	for index in range(generated_finds):
		if session.collected.has("find_%d" % index):
			continue
		outstanding += 1
		if outstanding >= 3 or _find_position(index).distance_to(at) < 0.6:
			return false
	# Keep deterministic checkpoint positions and prevent overlapping visible resources.
	for item in pickups:
		if is_instance_valid(item) and _loot_available(item) and item.position.distance_to(at) < 0.6:
			return false
	_spawn_find(generated_finds)
	generated_finds += 1
	_show_notice("Pequenos achados surgiram na região. Os locais saqueados continuam vazios.")
	return true

func _find_position(index: int) -> Vector3:
	var positions := [Vector3(-10, 0, 8), Vector3(1, 0, 7), Vector3(13, 0, 11)]
	return positions[index % 3] + Vector3((index / 3) % 3 * 0.45, 0, 0)

func _spawn_find(index: int) -> void:
	var kinds := ["water", "medicine", "scrap"]
	_add_resource("find_%d" % index, kinds[index % 3], _find_position(index))

func consume(kind: String) -> void:
	if finished or simulation_paused() or map_open or not _player_can_act():
		return
	if kind in ["food", "water"] and not is_home() and provisions_blocked():
		_show_notice("Comida/água: só caminhando ou parado, fora do combate.")
		return
	_sync_health_from_actor()
	if kind == "cure" and session.infection <= 0.0:
		_show_notice("Sem infecção ativa. Cura preservada.")
		_update_hud()
		return
	if (kind == "food" and session.hunger >= 100.0) or (kind == "water" and session.thirst >= 100.0) or (kind == "medicine" and session.health >= 100.0):
		_show_notice("Necessidade já satisfeita. Recurso preservado.")
		_update_hud()
		return
	if session.consume(kind):
		player.health = _display_health()
		if kind == "cure":
			_show_notice("Infecção curada. Proteção por 3 dias.")
		else:
			_show_notice("Consumido manualmente. Saúde e necessidades atualizadas.")
	else:
		_show_notice("Sem esse item no " + ("depósito." if is_home() else "inventário."))
	_update_hud()

func toggle_rest() -> void:
	if not is_home() or not _workshop_available():
		return
	session.resting = not session.resting
	if not session.resting:
		_show_notice("Descanso interrompido.")
	elif session.infection > 0.0:
		_show_notice("Descansando: infecção impede a cura natural. Use a cura rara.")
	else:
		_show_notice("Descansando: saúde sobe aos poucos e o horário avança.")
	_update_hud()

func _workshop_available() -> bool:
	return not finished and not simulation_paused() and not map_open and _player_can_act()

func repair(kind: String) -> void:
	if not _workshop_available():
		return
	if is_home() and kind in ["firearm", "melee"] and (session.firearm_durability if kind == "firearm" else session.melee_durability) >= 100.0:
		_show_notice("Arma em perfeito estado. Sucata preservada.")
		_update_hud()
		return
	var cost := 1 if skill_active("workshop_special") else 2
	_show_notice("Arma reparada. -%d sucata do depósito." % cost if session.repair_weapon(kind) else "Reparo exige abrigo, arma gasta e %d sucatas." % cost)
	_update_hud()

func upgrade() -> void:
	if not _workshop_available():
		return
	if is_home() and session.handling_level > 0:
		_show_notice("Melhoria já adquirida. Sucata preservada.")
		_update_hud()
		return
	_show_notice("Manuseio melhorado permanentemente: recarga mais rápida." if session.upgrade_handling() else "Melhoria exige 4 sucatas no depósito; só pode ser comprada uma vez.")
	_update_hud()

func manual_save() -> void:
	var error := save_game(SAVE_PATH)
	_show_notice("Abrigo salvo em checkpoint próprio (F9 para carregar)." if error == OK else "Não foi possível salvar: %s. Salve dentro do abrigo." % error_string(error))

func manual_load(legacy := false) -> void:
	var error := load_game("user://santa_luz_survival_v1.json" if legacy else SAVE_PATH)
	_show_notice("Checkpoint do abrigo carregado." if error == OK else "Não foi possível carregar: %s. Nada foi alterado." % error_string(error))

func save_game(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	if simulation_paused() or (not session.permadead and (not is_home() or finished)):
		return ERR_UNAUTHORIZED
	if not session.permadead:
		_sync_health_from_actor()
	var living: Array = []
	for enemy in enemies:
		if not is_instance_valid(enemy) or enemy.is_queued_for_deletion() or enemy.get_parent() != actors:
			return ERR_INVALID_DATA
		living.append({"id": enemy.get_meta("id"), "type": enemy.infected_type, "health": enemy.health,
			"position": [enemy.position.x, enemy.position.y, enemy.position.z]})
	var document := {"format": "santa-luz-survival", "version": 2, "session": session.to_dict(),
		"world": {"magazine": magazine, "dead": dead_infected, "living": living,
			"generated_finds": generated_finds, "find_progress": find_progress,
			"special_spawned": special_spawned, "exploration": exploration.to_dict()}}
	# Reject a checkpoint our own reader could not restore before touching the destination.
	if not session._valid_document(document.session) or not exploration._valid_document(document.world.exploration) or not _valid_world_checkpoint(document.world) or not _valid_find_history(document.world, session.collected):
		return ERR_INVALID_DATA
	if DirAccess.dir_exists_absolute(path):
		return ERR_ALREADY_EXISTS
	if FileAccess.file_exists(path):
		var old := JSON.new()
		if old.parse(FileAccess.get_file_as_string(path)) != OK or not old.data is Dictionary or old.data.get("format") != "santa-luz-survival" or not session._whole_between(old.data.get("version"), 1, 2):
			return ERR_ALREADY_EXISTS
	var temporary := path + ".tmp"
	if FileAccess.file_exists(temporary) or DirAccess.dir_exists_absolute(temporary):
		return ERR_ALREADY_EXISTS
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(document, "", true, true))
	file.flush()
	var error := file.get_error()
	file.close()
	if error == OK:
		error = DirAccess.rename_absolute(temporary, path)
	if error != OK:
		var cleanup := DirAccess.remove_absolute(temporary)
		if cleanup != OK:
			push_warning("Falha ao remover temporário do checkpoint: " + error_string(cleanup))
	return error

func load_game(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	if not is_home() or finished or simulation_paused() or session.permadead:
		return ERR_UNAUTHORIZED
	# A committed checkpoint always wins. Recover only a missing destination,
	# and never overwrite or discard an existing file to resolve an interruption.
	var temporary := path + ".tmp"
	var recovering := not FileAccess.file_exists(path) and not DirAccess.dir_exists_absolute(path) and FileAccess.file_exists(temporary)
	var source := temporary if recovering else path
	var file := FileAccess.open(source, FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	var json := JSON.new()
	var error := json.parse(file.get_as_text())
	file.close()
	if error != OK or not json.data is Dictionary:
		return ERR_INVALID_DATA
	var data: Dictionary = json.data
	if data.get("format") != "santa-luz-survival" or not session._whole_between(data.get("version"), 1, 2) or not data.get("session") is Dictionary or not data.get("world") is Dictionary:
		return ERR_INVALID_DATA
	var candidate = load("res://codigo/sistema/campaign_session.gd").new()
	if candidate.apply_dict(data.session) != OK or (not candidate.in_shelter and not candidate.permadead):
		return ERR_INVALID_DATA
	var state: Dictionary = data.world
	var mapped = load("res://codigo/mundo/exploration_map.gd").new()
	if data.version == 1:
		if state.size() != 5:
			return ERR_INVALID_DATA
		state = state.duplicate(true)
		state.special_spawned = false
		mapped.visit(BASE)
		state.exploration = mapped.to_dict()
	if not state.get("exploration") is Dictionary or mapped.apply_dict(state.exploration) != OK:
		return ERR_INVALID_DATA
	if not _valid_world_checkpoint(state) or not _valid_find_history(state, candidate.collected):
		return ERR_INVALID_DATA
	# Promote a fully validated orphan before changing the running game.
	if recovering:
		if FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path):
			return ERR_ALREADY_EXISTS
		var promotion := DirAccess.rename_absolute(temporary, path)
		if promotion != OK:
			return promotion
	# All validation precedes all mutation: a bad file cannot half-load a run.
	session = candidate
	exploration = mapped
	map_panel.model = exploration
	special_spawned = bool(state.special_spawned)
	magazine = int(state.magazine)
	dead_infected.assign(state.dead)
	generated_finds = int(state.generated_finds)
	find_progress = float(state.find_progress)
	# Recover orphan scene children as well as indexed actors. Detach old
	# colliders before rebuilding so a second load in this frame is safe.
	for child in actors.get_children():
		if child == player:
			continue
		if child is SURVIVOR or (child is Node3D and child.has_meta("id") and child.has_meta("kind")):
			actors.remove_child(child)
			child.queue_free()
	for enemy in enemies:
		if not is_instance_valid(enemy):
			continue
		if enemy.get_parent() == actors:
			actors.remove_child(enemy)
		enemy.queue_free()
	enemies.clear()
	for record in state.living:
		_add_infected(Vector3(record.position[0], record.position[1], record.position[2]), record.type)
		var enemy: CharacterBody3D = enemies.back()
		enemy.set_meta("id", record.id)
		enemy.health = int(record.health)
	for item in pickups:
		if not is_instance_valid(item):
			continue
		if item.get_parent() == actors:
			actors.remove_child(item)
		item.queue_free()
	pickups.clear()
	_build_resources()
	for index in range(generated_finds):
		if not session.collected.has("find_%d" % index):
			_spawn_find(index)
	# Vigor is transient, but must immediately respect the restored needs.
	stamina = clampf(stamina, 0.0, stamina_limit())
	last_noise_radius = 0.0
	notice_time = 0.0
	warned_dusk = false
	if session.permadead:
		permanent_end()
	else:
		_restore_shelter_actor()
	_update_hud()
	return OK

## Generated pickups have sequential stable IDs and at most three outstanding finds.
func _valid_find_history(state: Dictionary, collected: Dictionary) -> bool:
	var count: int = int(state.generated_finds)
	var taken := 0
	for id in collected:
		if not str(id).begins_with("find_"):
			continue
		var suffix: String = id.trim_prefix("find_")
		if not suffix.is_valid_int():
			return false
		var index := int(suffix)
		if index < 0 or index >= count or suffix != str(index):
			return false
		taken += 1
	if count - taken > 3:
		return false
	# The spawn rule also applies on restore: pending IDs must not overlap.
	var occupied: Array[Vector3] = []
	for index in range(count):
		if collected.has("find_%d" % index):
			continue
		var at := _find_position(index)
		for other in occupied:
			if other.distance_to(at) < 0.6:
				return false
		occupied.append(at)
	return true

func _valid_world_checkpoint(state: Dictionary) -> bool:
	if state.size() != 7 or typeof(state.get("special_spawned")) != TYPE_BOOL:
		return false
	if not session._whole_between(state.get("magazine"), 0, 4) or not session._whole_between(state.get("generated_finds"), 0, 4096) or not session._number_between(state.get("find_progress"), 0, 360):
		return false
	if not state.get("dead") is Array or not state.get("living") is Array or state.dead.size() + state.living.size() != (7 if state.special_spawned else 6):
		return false
	var known := {"walker_1": 50, "walker_2": 50, "crawler_3": 35, "crawler_4": 35, "runner_5": 75, "walker_6": 50}
	if state.special_spawned:
		known.special_rare = 140
	var seen: Dictionary = {}
	for id in state.dead:
		if not id is String or not known.has(id) or seen.has(id):
			return false
		seen[id] = true
	for record in state.living:
		if not record is Dictionary or record.size() != 4 or not record.get("id") is String or not known.has(record.id) or seen.has(record.id):
			return false
		if record.get("type") != record.id.get_slice("_", 0) or not session._whole_between(record.get("health"), 1, known[record.id]):
			return false
		if not record.get("position") is Array or record.position.size() != 3:
			return false
		for value in record.position:
			if not session._number_between(value, -18, 18):
				return false
		seen[record.id] = true
	return true
