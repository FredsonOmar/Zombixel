extends Node3D
## One actor's view of shared authority; never substitutes another survivor's session.
var controller: Node3D
var identity := ""
var enemy_context := false
var combat: Node
var player: CharacterBody3D

var session:
	get:
		return controller.campaign.players[identity].session
var enemies:
	get:
		return controller.combat_targets()
var camera:
	get:
		return controller.camera
var authoritative: bool:
	get:
		return controller.authoritative
var map_open: bool:
	get:
		return controller.map_open if identity == controller.local_identity else controller.remote_panels.get(identity, "") == "map"
var skills_open: bool:
	get:
		return controller.skills_open
var paused: bool:
	get:
		return controller.paused
var finished: bool:
	get:
		return controller.campaign.ended or (not enemy_context and controller.campaign.players[identity].status != "active")
var stamina: float:
	get:
		return session.stamina
	set(value):
		session.stamina = value
var dodge_remaining: float:
	get:
		return combat.dodge_remaining if combat != null else 0.0
var dodge_direction: Vector3:
	get:
		return combat.dodge_direction if combat != null else Vector3.ZERO
var reload_remaining: float:
	get:
		return combat.reload_remaining if combat != null else 0.0

func flood_mobility(foot: Vector3) -> float:
	if controller.network.active or controller.environment_stream==null:
		return 1.0
	return controller.environment_stream.flood_mobility(foot)

func simulation_paused() -> bool:
	return controller.simulation_paused()

func controls_blocked() -> bool:
	var record: Dictionary = controller.campaign.players[identity]
	if enemy_context:
		return simulation_paused() or controller.campaign.ended
	var panel_open: bool = not str(controller.remote_panels.get(identity, "")).is_empty()
	if identity == controller.local_identity and controller.hud != null:
		panel_open = not controller.hud.active_tab.is_empty()
	return simulation_paused() or panel_open or record.status != "active" or record.sleeping or not str(record.carried_by).is_empty() or controller.campaign.ended

func player_action_locked() -> bool:
	return controls_blocked() or map_open or (identity == controller.local_identity and not controller.hud.active_tab.is_empty())

func is_home() -> bool:
	return false if enemy_context else session.in_shelter

func target_crouched() -> bool:
	if not is_instance_valid(player) or player.has_meta("ally_id"): return false
	return player.is_crouching()

func skill_active(id: String) -> bool:
	return session.has_skill(id)

func sight_range(_kind: String) -> float:
	var minute: float = controller.campaign.minute
	var ordinary: float = 6.5 + (2.0 if minute >= 1080 or minute < 360 else 0.0) + (1.2 if controller.condition_index() == 2 else 0.0)
	return ordinary * controller.campaign.sleep_exposure(identity)

func emit_noise(origin: Vector3, radius: float) -> void:
	controller.emit_noise(origin, radius)

func _show_notice(text: String) -> void:
	if identity == controller.local_identity:
		controller._show_notice(text)

func damage_enemy(enemy: CharacterBody3D, amount: int) -> void:
	controller.damage_enemy(enemy, amount, identity)

func on_player_damaged(amount: float) -> void:
	controller.receive_damage(identity, amount)

func player_died() -> void:
	controller.sync_actor(identity)

func enemy_attack(enemy: CharacterBody3D) -> void:
	if is_instance_valid(player) and player.has_meta("ally_id"):
		controller.receive_ally_damage(str(player.get_meta("ally_id")), 20 if enemy.infected_type == "special" else 12)
		return
	if combat != null and combat.receive_attack(enemy, 20 if enemy.infected_type == "special" else 12):
		return
	controller.receive_damage(identity, 20 if enemy.infected_type == "special" else 12)
	if enemy.infected_type == "special" and session.has_method("try_infect"):
		session.try_infect(controller.rng.randf())

func damage_flash() -> void:
	controller.receive_damage(identity, maxf(0.0, session.health - player.health))

func stamina_limit() -> float:
	return session.stamina_limit()

func can_sprint() -> bool:
	return not player_action_locked() and session.stamina > 0 and combat.dodge_remaining <= 0 and combat.reload_remaining <= 0

func sprint_requested() -> bool:
	return Input.is_key_pressed(KEY_SHIFT) and Input.get_vector("move_left", "move_right", "move_up", "move_down").length_squared() > 0
