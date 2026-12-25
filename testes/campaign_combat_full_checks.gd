extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []
var game

class CountingCombat extends "res://codigo/combate/campaign_combat.gd":
	var line_checks: Array = []
	var blocked_targets: Array = []
	func _clear_line(candidate: CharacterBody3D) -> bool:
		line_checks.append(candidate)
		return not candidate in blocked_targets

class SessionFixture extends RefCounted:
	var stamina: float = 100.0
	var health: float = 100.0
	var skills: Dictionary = {}
	var inventory: Dictionary = {"ammo": 12}
	var weapons: Dictionary = {"melee": {"id": "melee-1", "durability": 100.0, "handling": 0}, "firearm": {"id": "firearm-2", "durability": 100.0, "handling": 0}}
	func has_skill(id: String) -> bool: return bool(skills.get(id, false))
	func has_weapon(kind: String) -> bool: return not weapons[kind].is_empty()
	func weapon_durability(kind: String) -> float: return float(weapons[kind].get("durability", 0.0))
	func damage_weapon(kind: String, amount: float) -> bool:
		if not has_weapon(kind): return false
		weapons[kind]["durability"] = maxf(0.0, weapon_durability(kind) - amount)
		if weapon_durability(kind) <= 0.0:
			weapons[kind] = {}
			return true
		return false
	func effort_cost(action: String) -> float:
		return float({"attack": 10.0, "heavy": 24.0, "push": 15.0, "dodge": 18.0, "sprint": 18.0}.get(action, 10.0)) * (0.6 if action == "push" and has_skill("combat_push") else 1.0)
	func stamina_limit() -> float: return 100.0
	func recovery_rate(moving: bool) -> float: return 7.0 if moving else 18.0
	func mobility_scale() -> float: return 1.0
	func reload_duration() -> float: return 2.2
	func award_xp(_source: String, _amount: int = 1) -> void: pass
	func execution_duration() -> float: return 0.65 if has_skill("combat_special") else 1.0
	func stealth_execution_duration() -> float: return 0.7 if has_skill("stealth_special") else 1.1
	func weapon_wear_scale(action: String = "normal") -> float:
		return (0.8 if has_skill("workshop_1") else 1.0) * (0.5 if action == "normal" and has_skill("combat_wear") else 1.0)

class WorldFixture extends Node3D:
	var session = SessionFixture.new()
	var player
	var enemies: Array = []
	var combat
	var camera: Camera3D
	var finished: bool = false
	var inventory_open: bool = false
	var map_open: bool = false
	var skills_open: bool = false
	var paused: bool = false
	var authoritative: bool = true
	var last_noise_radius: float = 0.0
	var notice: String = ""
	var damages: int = 0
	var deaths: int = 0
	func controls_blocked() -> bool: return finished or inventory_open or skills_open or paused
	func simulation_paused() -> bool: return paused or skills_open
	func emit_noise(origin: Vector3, radius: float) -> void:
		last_noise_radius = radius
		for enemy in enemies: enemy.hear_noise(origin, radius)
	func _show_notice(text: String) -> void: notice = text
	func damage_enemy(enemy, amount: int) -> void:
		enemy.take_damage(amount)
		if not enemy.active: enemies.erase(enemy)
	func on_player_damaged(amount: int) -> void:
		damages += 1
		session.health = maxf(0.0, session.health - amount)
		combat.interrupt()
	func player_action_locked() -> bool: return controls_blocked()
	func enemy_attack(attacker) -> void:
		if not combat.receive_attack(attacker, 12): player.take_damage(12)
	func player_died() -> void: deaths += 1

func _initialize() -> void: call_deferred("_run")
func check(ok: bool, message: String) -> void:
	print(("PASS " if ok else "FAIL ") + message)
	if ok: passed.append(message)
	else: failed.append(message)
func frames(count: int) -> void:
	for _i in range(count): await physics_frame
func done() -> void:
	if is_instance_valid(game): game.queue_free()
	await process_frame
	# Fixed-fps gameplay runs faster than the real-time audio mixer.
	# Let it release stopped playback resources before engine shutdown.
	for _i in range(6):
		OS.delay_msec(50)
		await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
func enemy(at: Vector3, kind: String = "walker"):
	var actor = load("res://codigo/jogador/campaign_actor.gd").new()
	actor.is_player = false
	actor.actor_kind = "infected"
	actor.infected_type = kind
	actor.position = at
	game.get_node("Actors").add_child(actor)
	actor.set_physics_process(false)
	game.enemies.append(actor)
	return actor
func _run() -> void:
	create_timer(45).timeout.connect(func(): print("FAIL watchdog campaign combat"); quit(1))
	check(ResourceLoader.exists("res://codigo/combate/campaign_combat.gd") and ResourceLoader.exists("res://codigo/jogador/campaign_actor.gd"), "campaign combat and actor implementation exist")
	if not failed.is_empty():
		await done()
		return
	game = WorldFixture.new()
	root.add_child(game)
	var actors := Node3D.new()
	actors.name = "Actors"
	game.add_child(actors)
	game.player = load("res://codigo/jogador/campaign_actor.gd").new()
	actors.add_child(game.player)
	game.player.set_physics_process(false)
	game.combat = load("res://codigo/combate/campaign_combat.gd").new()
	game.combat.world = game
	game.add_child(game.combat)
	var target = enemy(Vector3(1, 0, 0))
	game.player.aim_at(target.position)
	game.combat.attack_pressed()
	check(target.health == target.max_health and game.combat.provisions_blocked(), "normal attack exposes a real windup and blocks provisions")
	game.combat.tick(0.20)
	check(target.health == target.max_health - 25, "normal swing applies one timed impact")
	game.combat.tick(1.0)
	check(target.health == target.max_health - 25 and game.session.weapon_durability("melee") < 100, "one normal attack wears weapon and cannot repeat damage")
	game.combat.reset()
	target.position = Vector3(10, 0, 0)
	var wear: float = game.session.weapon_durability("melee")
	game.combat.attack_pressed()
	game.combat.tick(1.0)
	check(game.session.weapon_durability("melee") < wear, "missed normal swing still wears weapon after reset")
	check(game.combat.has_method("shoot") and game.combat.has_method("reload"), "firearm exposes shoot and vulnerable reload")
	if not failed.is_empty():
		await done()
		return
	game.combat.reset()
	target.position = Vector3(3, 0, 0)
	target.health = 100
	target.active = true
	game.player.aim_at(target.position)
	await frames(2)
	game.combat.shoot()
	check(target.health == 65 and game.combat.magazine == 3 and game.last_noise_radius >= 25, "raycast shot hits once with fixed damage ammo and loud noise")
	game.combat.shoot()
	check(target.health == 65 and game.combat.magazine == 3, "shot cooldown prevents duplicate damage and ammo use")
	game.combat.tick(1.0)
	game.combat.reload()
	check(game.combat.reload_remaining > 0 and game.combat.provisions_blocked(), "reload takes time and blocks provisions")
	var ammo: int = game.session.inventory.ammo
	game.player.take_damage(1)
	game.combat.tick(3.0)
	check(game.combat.magazine == 3 and game.session.inventory.ammo == ammo and game.combat.reload_remaining == 0, "damage cancels reload without consuming ammunition")
	game.player.stun_time = 0
	game.combat.reload()
	game.combat.tick(3.0)
	check(game.combat.magazine == 4 and game.session.inventory.ammo == ammo - 1, "completed reload transfers only missing rounds")
	game.combat.reset()
	game.player.velocity = Vector3.ZERO
	game.combat.tick(1.0)
	var still: float = game.combat.spread
	game.player.velocity = Vector3(2, 0, 0)
	game.combat.tick(1.0)
	var moving: float = game.combat.spread
	game.player.sprinting = true
	game.combat.tick(1.0)
	check(still > 0 and moving > still and game.combat.spread > moving * 2, "dispersion distinguishes standing walking and running")
	game.player.sprinting = false
	game.session.skills.combat_move = true
	game.combat.tick(1.0)
	check(game.combat.spread < moving, "moving precision skill improves walking dispersion")
	game.player.velocity = Vector3.ZERO
	game.session.skills.combat_still = true
	game.combat.tick(1.0)
	check(game.combat.spread < still, "standing stability skill improves only standing dispersion")
	game.combat.reset()
	game.combat.shoot()
	var recoil: float = game.combat.spread
	game.combat.tick(0.1)
	var recovered: float = game.combat.spread
	game.combat.reset()
	game.session.skills.combat_recover = true
	game.combat.shoot()
	game.combat.tick(0.1)
	check(recoil > recovered and game.combat.spread < recovered and game.last_noise_radius == 32 and game.combat.magazine == 2, "recovery skill reduces recoil recovery time without quieter shots or extra ammo")
	check(game.combat.has_method("dodge") and game.combat.has_method("push") and game.combat.has_method("receive_attack"), "combat provides dodge counter and push entrypoints")
	if not failed.is_empty():
		await done()
		return
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_counter": true}
	target.health = 100
	target.active = true
	if not target in game.enemies: game.enemies.append(target)
	target.position = Vector3(1, 0, 0)
	target.attack_pending = true
	target.attack_time = 0.3
	game.combat.dodge()
	check(game.combat.receive_attack(target, 12) and game.combat.counter_remaining > 0, "perfect dodge avoids impact and opens counter window")
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(target.health == 75 and target.knockdown_time > 0 and not target.attack_pending and game.combat.counter_remaining == 0, "normal attack consumes perfect counter interrupts and downs walker")
	game.combat.reset()
	game.session.stamina = 100
	var special = enemy(Vector3(1, 0, 0), "special")
	target.position = Vector3(10, 0, 0)
	special.attack_pending = true
	special.attack_time = 0.4
	game.combat.dodge()
	game.combat.receive_attack(special, 20)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(special.health == 115 and not special.attack_pending and special.knockdown_time <= 0.4, "counter only briefly interrupts special")
	game.combat.reset()
	game.session.stamina = 100
	special.knockdown_time = 0
	special.attack_pending = false
	special.stun_time = 0
	game.combat.push()
	check(special.knockdown_time == 0 and special.stun_time == 0, "push outside special telegraph does not interrupt")
	game.combat.tick(1.0)
	special.attack_pending = true
	special.attack_time = 0.4
	game.combat.push()
	check(not special.attack_pending and special.knockdown_time > 0 and special.knockdown_time <= 0.4, "timed push interrupts special charge briefly")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills.combat_heavy = true
	special.health = 140
	special.knockdown_time = 0
	var stamina_before: float = game.session.stamina
	wear = game.session.weapon_durability("melee")
	game.combat.attack_pressed()
	check(game.combat.mode == "charge" and game.session.stamina < stamina_before - 10 and special.health == 140, "heavy hold pays extra vigor before any damage")
	game.combat.tick(0.6)
	game.player.take_damage(1)
	game.combat.attack_released()
	game.combat.tick(1.0)
	check(special.health == 140 and game.session.weapon_durability("melee") == wear and game.session.stamina < stamina_before, "damage cancels heavy without refund damage or wear")
	game.player.stun_time = 0
	game.combat.reset()
	game.session.stamina = 100
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	check(special.health == 140, "heavy release still has visible impact windup")
	special.attack_pending = true
	special.attack_time = 0.4
	game.combat.tick(0.2)
	check(special.health < 115 and game.session.weapon_durability("melee") < wear - 4 and not special.attack_pending, "released heavy hits wears extra and interrupts telegraphed charge")
	game.combat.reset()
	game.session.stamina = 100
	special.position = Vector3(10, 0, 0)
	wear = game.session.weapon_durability("melee")
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	game.combat.tick(1.0)
	check(game.session.weapon_durability("melee") == wear, "missed heavy does not wear weapon")
	check(game.combat.has_method("contextual"), "contextual execution and struggle entrypoint exists")
	if not failed.is_empty():
		await done()
		return
	game.combat.reset()
	game.session.stamina = 100
	target.position = Vector3(1, 0, 0)
	target.knock_down(3.5)
	game.combat.attack_pressed()
	check(game.combat.mode == "finish" and target.active, "normal attack contextualizes a downed walker instead of preparing heavy")
	wear = game.session.weapon_durability("melee")
	game.combat.tick(0.5)
	check(target.active and game.combat.mode == "finish", "ground execution requires uninterrupted progress")
	game.combat.tick(1.0)
	check(not target.active and game.session.weapon_durability("melee") < wear - 4 and game.last_noise_radius < 4, "completed ground execution kills quietly and wears extra")
	game.combat.reset()
	game.session.stamina = 100
	special.position = Vector3(1, 0, 0)
	special.knock_down(0.3)
	var special_health: int = special.health
	game.combat.contextual()
	check(game.combat.mode == "idle" and special.health == special_health, "downed special can never be contextually executed")
	special.position = Vector3(10, 0, 0)
	var quiet = enemy(Vector3(1, 0, 0))
	quiet.aim_direction = Vector3.RIGHT
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	game.combat.contextual()
	check(game.combat.mode == "stealth" and quiet.active, "crouched approach from behind begins timed stealth")
	game.combat.tick(2.0)
	check(not quiet.active and game.last_noise_radius < 4, "completed stealth execution is quiet")
	game.combat.reset()
	game.session.stamina = 100
	quiet = enemy(Vector3(1, 0, 0))
	quiet.aim_direction = Vector3.RIGHT
	game.combat.contextual()
	game.combat.interrupt()
	check(game.combat.mode == "struggle" and game.last_noise_radius >= 10 and quiet.active, "interrupted stealth is noisy and creates struggle rather than instant kill")
	game.map_open = true
	game.combat.interrupt()
	check(game.combat.mode == "struggle", "opening map cannot escape a struggle")
	game.map_open = false
	for _i in range(5): game.combat.contextual()
	check(game.combat.mode == "idle" and quiet.active and quiet.knockdown_time > 0, "repeated context presses win struggle by downing without execution")
	game.combat.reset()
	game.session.stamina = 100
	quiet.knockdown_time = 0
	quiet.alert_state = "idle"
	game.combat.contextual()
	game.combat.interrupt()
	game.combat.tick(4.0)
	check(game.combat.mode == "idle" and game.combat.melee_cooldown > 0 and quiet.active, "struggle timeout releases actor with attack penalty")
	game.combat.reset()
	check(game.combat.mode == "idle" and not game.combat.swing_pending and game.combat.counter_remaining == 0 and game.combat.reload_remaining == 0, "reset clears interrupted actions without executing pending work")
	await weapon_identity_checks()
	await impact_response_checks()
	await recoil_and_recovery_checks()
	await actor_checks()
	await counter_commitment_checks()
	await directional_pose_checks()
	await firearm_sprite_lifecycle_checks()
	await melee_sprite_lifecycle_checks()
	await combat_exit_checks()
	await combat_reentry_checks()
	await owner_binding_checks()
	await temporary_owner_binding_checks()
	await authority_handoff_checks()
	await session_handoff_checks()
	await temporary_session_handoff_checks()
	await committed_skill_checks()
	await counter_skill_commitment_checks()
	crouched_aim_checks()
	aim_meter_checks()
	shot_readiness_checks()
	durability_hint_checks()
	await vigor_hint_checks()
	await compact_prompt_checks()
	await melee_contact_balance_checks()
	await firearm_contact_balance_checks()
	await overlapping_control_recovery_checks()
	await unavailable_execution_checks()
	await struggle_rescue_checks()
	await stealth_fall_checks()
	await incapacitated_owner_checks()
	await stunned_recovery_checks()
	await provisions_authority_checks()
	await blocked_panel_hint_checks()
	await equipment_hint_checks()
	await temporary_equipment_checks()
	await invalid_equipment_presentation_checks()
	reload_interruption_cause_checks()
	await pending_target_hint_checks()
	await temporary_target_retirement_checks()
	await dodge_notice_checks()
	await recovery_hint_checks()
	await action_countdown_checks()
	await charge_counter_countdown_checks()
	await simultaneous_hint_checks()
	await consecutive_contact_checks()
	await reload_audio_transition_checks()
	await resisted_push_audio_checks()
	await spatial_audio_checks()
	await inactive_presentation_checks()
	await revived_pending_action_checks()
	await revived_resolved_presentation_checks()
	await resolved_session_presentation_checks()
	await temporary_session_effect_checks()
	await session_tick_effect_checks()
	await session_feedback_checks()
	await authority_feedback_checks()
	await authority_effect_handoff_checks()
	await queued_group_checks()
	await queued_target_checks()
	queued_owner_checks()
	await done()

func weapon_identity_checks() -> void:
	for old in game.enemies.duplicate(): old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.combat.reset()
	game.player.position = Vector3.ZERO
	game.player.stun_time = 0
	game.player.velocity = Vector3.ZERO
	game.session.skills = {}
	game.session.stamina = 100
	game.session.weapons.melee = {"id": "melee-3", "durability": 100.0, "handling": 0}
	var target = enemy(Vector3(1, 0, 0))
	game.player.aim_at(target.position)
	game.combat.attack_pressed()
	game.session.weapons.melee = {}
	game.combat.tick(0.2)
	check(target.health == target.max_health and not game.combat.swing_pending and game.player.attack_time == 0.0, "removed melee weapon cancels pending impact and animation")

	game.combat.reset()
	game.session.weapons.melee = {"id": "melee-4", "durability": 100.0, "handling": 0}
	game.combat.attack_pressed()
	game.session.weapons.melee = {"id": "melee-5", "durability": 100.0, "handling": 0}
	game.combat.tick(0.2)
	check(target.health == target.max_health and game.session.weapon_durability("melee") == 100.0, "replacement cannot inherit a prepared swing or its wear")
	game.combat.tick(1.0)
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(target.health == target.max_health - 25 and game.session.weapon_durability("melee") == 96.0, "replacement can initiate a fresh paid swing")

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills.combat_heavy = true
	target.knockdown_time = 0
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.session.weapons.melee = {"id": "melee-6", "durability": 100.0, "handling": 0}
	game.combat.attack_released()
	game.combat.tick(0.2)
	check(game.combat.mode == "idle" and target.health == target.max_health - 25 and game.player.attack_time == 0.0, "weapon replacement just before heavy release clears charge and animation")
	game.combat.reset()
	game.session.stamina = 100
	target.knock_down(3.5)
	game.combat.attack_pressed()
	check(game.combat.mode == "finish", "ground execution begins with original weapon")
	game.session.weapons.melee = {"id": "melee-7", "durability": 100.0, "handling": 0}
	game.combat.tick(2.0)
	check(target.active and game.combat.mode == "idle" and game.session.weapon_durability("melee") == 100.0, "replacing melee weapon during execution cannot kill or wear replacement")

	game.combat.reset()
	game.session.inventory.ammo = 8
	game.combat.magazine = 2
	game.combat.reload()
	game.combat.tick(0.5)
	game.session.weapons.firearm = {"id": "firearm-8", "durability": 100.0, "handling": 0}
	game.combat.tick(3.0)
	check(game.combat.reload_remaining == 0 and game.combat.magazine == 2 and game.session.inventory.ammo == 8, "replacement cancels reload without transferring rounds")
	game.combat.reload()
	game.combat.tick(3.0)
	check(game.combat.magazine == 4 and game.session.inventory.ammo == 6, "fresh reload transfers only missing rounds")
	game.combat.magazine = 1
	game.combat.reload()
	game.session.inventory.ammo = 1
	game.combat.tick(3.0)
	check(game.combat.magazine == 2 and game.session.inventory.ammo == 0, "reload rechecks available ammunition at completion")
	game.session.inventory.ammo = 5
	game.combat.reload()
	game.combat.magazine = 4
	game.combat.tick(3.0)
	check(game.combat.magazine == 4 and game.session.inventory.ammo == 5, "reload never manufactures ammunition when magazine fills externally")
	game.combat.magazine = 2
	game.combat.reload()
	game.combat.reset()
	game.combat.tick(3.0)
	check(game.combat.magazine == 2 and game.session.inventory.ammo == 5 and game.combat.reload_remaining == 0, "reset cancels pending reload without transferring rounds")

func impact_response_checks() -> void:
	for old in game.enemies.duplicate(): old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.player.position = Vector3.ZERO
	game.player.stun_time = 0
	game.player.velocity = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.session.skills = {"combat_heavy": true}
	var reactions: Dictionary = {}
	for kind: String in ["runner", "crawler", "special"]:
		game.combat.reset()
		game.session.stamina = 100
		game.session.weapons.melee = {"id": "impact-test", "durability": 100.0, "handling": 0}
		var victim = enemy(Vector3(1, 0, 0), kind)
		# A stock crawler dies to a heavy hit; raise fixture health only to test a surviving reaction.
		if kind == "crawler":
			victim.max_health = 100
			victim.health = 100
		game.combat.attack_pressed()
		game.combat.tick(0.5)
		game.combat.attack_released()
		check(victim.health == victim.max_health and victim.stun_time == 0.0, "heavy preparation never staggers " + kind)
		game.combat.tick(0.2)
		reactions[kind] = victim.stun_time
		check(victim.health == victim.max_health - 55 and victim.knockdown_time == 0.0, "standing heavy hit preserves damage and balance threshold for " + kind)
		game.combat.tick(0.5)
		check(victim.health == victim.max_health - 55, "heavy impact does not repeat on " + kind)
		victim.queue_free()
		game.enemies.clear()
		await frames(2)
	check(reactions.runner > 0.22 and reactions.crawler > reactions.runner and reactions.special == 0.0, "heavy stagger differentiates runner crawler and resistant special")
	game.combat.reset()
	game.session.stamina = 100
	var fragile = enemy(Vector3(1, 0, 0), "crawler")
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	game.combat.tick(0.2)
	check(not fragile.active and fragile.health == 0 and not fragile in game.enemies, "lethal heavy removes stock crawler without a second impact")
	fragile.queue_free()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_counter": true}
	var attacker = enemy(Vector3(1.2, 0, 0), "runner")
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.3)
	var bystander = enemy(Vector3(0.7, 0, 0))
	game.combat.attack_pressed()
	check(game.combat.swing_kind == "counter" and game.combat.counter_remaining == 0, "nearer bystander cannot steal an aimed counter")
	game.combat.tick(0.2)
	check(attacker.health == attacker.max_health - 25 and attacker.knockdown_time > 0.0 and bystander.health == bystander.max_health, "counter hits only original attacker even with closer enemy")

	game.combat.reset()
	game.session.stamina = 100
	attacker.knockdown_time = 0
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	attacker.position = Vector3(3, 0, 0)
	var attacker_health: int = attacker.health
	game.combat.tick(0.2)
	check(attacker.health == attacker_health and bystander.health == bystander.max_health, "counter misses safely if original attacker leaves reach")

	game.combat.reset()
	game.session.stamina = 100
	attacker.position = Vector3(1.2, 0, 0)
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	attacker.position = Vector3(-1, 0, 0)
	game.combat.tick(0.2)
	check(attacker.health == attacker_health and bystander.health == bystander.max_health, "counter rechecks facing at impact")

	game.combat.reset()
	game.session.stamina = 100
	attacker.position = Vector3(1.2, 0, 0)
	bystander.position = Vector3(5, 0, 0)
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	check(game.combat.swing_kind == "counter" and game.combat.swing_pending, "counter is committed before a new obstruction")
	var wall := box(Vector3(0.6, 0.5, 0), Vector3(0.2, 1, 2))
	await frames(2)
	game.combat.tick(0.2)
	check(attacker.health == attacker_health, "counter cannot strike through a wall appearing during windup")
	wall.queue_free()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	bystander.position = Vector3(0.7, 0, 0)
	bystander.knock_down(5.0)
	game.combat.push()
	check(bystander.knockdown_time == 5.0, "push never shortens an existing knockdown")

	game.combat.reset()
	game.session.stamina = 100
	bystander.position = Vector3(5, 0, 0)
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	game.enemies.erase(attacker)
	game.combat.tick(0.2)
	check(attacker.health == attacker_health and not game.combat.swing_pending, "counter cannot damage a removed but still live actor")

	game.enemies.append(attacker)
	game.combat.reset()
	game.session.stamina = 100
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	game.enemies.erase(attacker)
	attacker.queue_free()
	await frames(2)
	game.combat.tick(0.2)
	check(not game.combat.swing_pending and bystander.health == bystander.max_health, "freed counter target safely resolves as a miss")

func recoil_and_recovery_checks() -> void:
	# Earlier fixtures retain defeated actors for assertions; clear their bodies too.
	for old in game.get_node("Actors").get_children():
		if old != game.player: old.queue_free()
	game.enemies.clear()
	await frames(2)
	var floor_body := box(Vector3(0, -0.5, 0), Vector3(20, 1, 20))
	game.player.position = Vector3.ZERO
	game.player.stun_time = 0
	game.player.aim_at(Vector3.RIGHT)
	game.session.skills = {}
	game.session.stamina = 100
	game.session.weapons.melee = {"id": "recoil-test", "durability": 100.0, "handling": 0}
	game.combat.reset()
	var victim = enemy(Vector3(1, 0, 0), "runner")
	await frames(2)
	var origin: Vector3 = victim.position
	game.combat.attack_pressed()
	game.combat.tick(0.1)
	check(victim.position == origin and victim.health == victim.max_health, "normal windup cannot move a target before contact")
	game.combat.tick(0.1)
	var normal_distance: float = victim.position.x - origin.x
	check(normal_distance > 0.05 and normal_distance < 0.2 and absf(victim.position.z) < 0.01 and absf(victim.position.y) < 0.02, "normal impact produces small horizontal recoil away from player")
	var normal_cooldown: float = game.combat.melee_cooldown
	var after: Vector3 = victim.position
	game.combat.tick(1.0)
	check(victim.position == after and victim.health == victim.max_health - 25, "recoil and damage occur once rather than every recovery tick")
	victim.position = origin
	victim.health = victim.max_health
	victim.stun_time = 0
	victim.balance_damage = 0
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_heavy": true}
	await frames(2)
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	game.combat.tick(0.1)
	check(victim.position == origin and victim.health == victim.max_health, "heavy charge and release windup do not displace target")
	game.paused = true
	game.combat.tick(1.0)
	check(victim.position == origin and game.combat.swing_pending, "pause freezes pending impact and recoil")
	game.paused = false
	game.combat.tick(0.1)
	var heavy_distance: float = victim.position.x - origin.x
	check(heavy_distance > normal_distance + 0.1 and heavy_distance < 0.5 and victim.health == victim.max_health - 55, "heavy impact displaces farther without changing damage")
	check(game.combat.melee_cooldown > normal_cooldown + 0.2, "heavy recovery lasts longer than normal recovery")
	game.combat.tick(0.4)
	var stamina: float = game.session.stamina
	game.combat.dodge()
	game.combat.push()
	game.combat.attack_pressed()
	check(game.combat.mode == "idle" and game.combat.dodge_remaining == 0.0 and game.session.stamina == stamina and game.combat.provisions_blocked(), "heavy recovery prevents immediate dodge push attack and vigor regeneration")
	game.combat.tick(0.4)
	game.combat.dodge()
	check(game.combat.dodge_remaining > 0.0 and game.session.stamina < stamina, "completed heavy recovery allows a new paid action")
	victim.queue_free()
	game.enemies.clear()
	await frames(2)

	var distances: Dictionary = {}
	for kind: String in ["walker", "crawler"]:
		game.combat.reset()
		game.session.stamina = 100
		var diagonal := Vector3(0.8, 0, 0.6)
		victim = enemy(diagonal, kind)
		# Both stock enemies die to a heavy hit; test surviving displacement.
		victim.max_health = 100
		victim.health = 100
		game.player.aim_at(diagonal)
		await frames(2)
		game.combat.attack_pressed()
		game.combat.tick(0.5)
		game.combat.attack_released()
		game.combat.tick(0.2)
		var displacement: Vector3 = victim.position - diagonal
		distances[kind] = displacement.dot(diagonal)
		check(distances[kind] > 0.1 and (displacement - diagonal * distances[kind]).length() < 0.02 and victim.health == 45, "heavy recoil follows actual horizontal contact direction for " + kind)
		victim.queue_free()
		game.enemies.clear()
		await frames(2)
	check(heavy_distance > distances.walker and distances.walker > distances.crawler, "runner yields more than walker and low crawler yields least")

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_counter": true}
	game.player.aim_at(Vector3.RIGHT)
	victim = enemy(Vector3(1, 0, 0), "runner")
	await frames(2)
	game.combat.dodge()
	game.combat.receive_attack(victim, 12)
	game.combat.tick(0.3)
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	var counter_distance: float = victim.position.x - 1.0
	check(counter_distance > normal_distance and counter_distance < heavy_distance and victim.health == victim.max_health - 25, "counter recoil sits between normal and heavy without changing damage")
	victim.queue_free()
	game.enemies.clear()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_heavy": true}
	victim = enemy(Vector3(1, 0, 0), "runner")
	var wall := box(Vector3(1.42, 0.5, 0), Vector3(0.12, 1, 2))
	await frames(2)
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	game.combat.tick(0.2)
	check(victim.position.x > 1.03 and victim.position.x < 1.14 and absf(victim.position.y) < 0.02 and victim.health == victim.max_health - 55, "heavy recoil stops at a real wall behind target without losing damage")
	wall.queue_free()
	victim.queue_free()
	game.enemies.clear()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {}
	victim = enemy(Vector3(1, 0, 0))
	var neighbor = enemy(Vector3(1.6, 0, 0))
	await frames(2)
	var neighbor_origin: Vector3 = neighbor.position
	game.combat.push()
	check(victim.position.x > 1.03 and victim.position.x < 1.14 and neighbor.position == neighbor_origin and neighbor.health == neighbor.max_health, "push recoil stops against another infected without moving or damaging it")
	check(victim.health == victim.max_health and victim.knockdown_time > 0.0, "push retains non-damaging knockdown")
	# An existing overlap must not convert horizontal recoil into a vertical launch.
	game.combat.reset()
	game.session.stamina = 100
	victim.position = Vector3(1, 0, 0)
	neighbor.position = victim.position
	await frames(2)
	game.combat.push()
	var bounded := true
	for body in [victim, neighbor]:
		bounded = bounded and absf(body.position.y) < 0.02 and absf(body.position.z) < 0.02 and body.position.x >= 1.0 and body.position.x <= 1.321
	check(bounded, "overlapping bodies cannot turn recoil into a launch or excessive displacement")
	victim.queue_free()
	neighbor.queue_free()
	game.enemies.clear()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_heavy": true}
	victim = enemy(Vector3(1, 0, 0), "special")
	await frames(2)
	origin = victim.position
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	victim.attack_pending = true
	victim.attack_time = 0.2
	game.combat.tick(0.2)
	check(victim.position == origin and victim.attack_pending and victim.health == victim.max_health - 55, "special resists displacement and late lunge is not cancelled")
	victim.queue_free()
	game.enemies.clear()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	victim = enemy(Vector3(1, 0, 0), "crawler")
	await frames(2)
	origin = victim.position
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	game.combat.tick(0.2)
	check(not victim.active and victim.position == origin, "lethal impact does not move a dead actor")
	victim.queue_free()
	game.enemies.clear()
	await frames(2)

	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {}
	victim = enemy(Vector3(1, 0, 0), "runner")
	await frames(2)
	origin = victim.position
	game.combat.attack_pressed()
	game.authoritative = false
	game.combat.tick(1.0)
	game.combat.push()
	check(victim.position == origin and victim.health == victim.max_health and game.combat.swing_pending, "replica cannot apply pending impact or push recoil")
	game.authoritative = true
	game.combat.reset()
	game.combat.tick(1.0)
	check(victim.position == origin and victim.health == victim.max_health and not game.combat.swing_pending, "reset discards pending impact and recoil")
	victim.queue_free()
	game.enemies.clear()
	floor_body.queue_free()
	await frames(2)

func box(at: Vector3, size_value: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = at
	var shape := CollisionShape3D.new()
	var volume := BoxShape3D.new()
	volume.size = size_value
	shape.shape = volume
	body.add_child(shape)
	game.add_child(body)
	return body

func actor_checks() -> void:
	for old in game.enemies.duplicate(): old.queue_free()
	game.enemies.clear()
	await frames(2)
	box(Vector3(0, -0.5, 0), Vector3(120, 1, 120))
	game.player.position = Vector3.ZERO
	game.player.velocity = Vector3.ZERO
	game.player.network_input = {}
	game.session.health = 83.4
	game.player.health = 84
	game.player.active = true
	game.player.take_damage(7)
	check(is_equal_approx(game.session.health, 76.4) and game.player.health == 77, "actor delegates health subtraction once to session owner and uses ceil")
	game.player.stun_time = 0
	var walker = enemy(Vector3(0.8, 0, 0))
	game.player.network_input = {"crouch": false}
	walker._physics_process(0.05)
	check(walker.attack_pending and walker.attack_time > 0.2 and game.session.health == 76.4, "walker starts visible windup with no immediate damage")
	for _i in range(12): walker._physics_process(0.06)
	check(game.session.health < 76.4 and not walker.attack_pending, "walker commits one attack only after windup")
	walker.active = false
	walker.position = Vector3(30, 0, 0)
	var runner = enemy(Vector3(3, 0, 0), "runner")
	runner._physics_process(0.1)
	check(runner.alert_state == "confirm" and runner.confirm_time > 0 and runner.velocity.length() < 0.1, "runner first confirms visual target before sprinting")
	for _i in range(6): runner._physics_process(0.1)
	check(runner.alert_state == "chase" and Vector2(runner.velocity.x, runner.velocity.z).length() > 3.0, "runner chases quickly after confirmation")
	runner.active = false
	runner.position = Vector3(30, 0, 0)
	var crawler = enemy(Vector3(0.7, 0, 0), "crawler")
	crawler._physics_process(0.05)
	check(crawler.attack_pending and crawler.sprite.scale.y < 0.6, "crawler has low pixel silhouette and timed close attack")
	crawler.active = false
	crawler.position = Vector3(30, 0, 0)
	var creature = enemy(Vector3(1.5, 0, 0), "special")
	creature._physics_process(0.05)
	check(creature.attack_pending and creature.attack_time > 0.3 and not creature.status.visible and creature.status.text.is_empty(), "special telegraphs with pose not a label or sound")
	creature.knock_down(5.0)
	check(creature.knockdown_time <= 0.4, "special knockdown is capped to brief interruption")
	for old in game.enemies.duplicate(): old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.player.stun_time = 0
	game.player.position = Vector3(40, 2, 0)
	game.player.velocity = Vector3.ZERO
	game.player.controlled_locally = false
	game.player.network_input = {"move": Vector2.ZERO, "sprint": false, "crouch": false, "aim": Vector3.RIGHT}
	game.player.set_physics_process(true)
	await frames(90)
	check(game.player.is_on_floor() and absf(game.player.position.y) < 0.05, "gravity lands actor on real physical floor")
	game.session.stamina = 100
	game.player.network_input = {"move": Vector2(0.7071, 0.7071), "sprint": true, "crouch": false, "aim": Vector3.RIGHT}
	await frames(20)
	check(game.player.sprinting and game.session.stamina < 100 and game.player.aim_direction.dot(Vector3.RIGHT) > 0.99, "host remote dictionary drives sprint aim and session vigor")
	game.map_open = true
	var map_origin: Vector3 = game.player.position
	await frames(20)
	check(game.player.position.distance_to(map_origin) < 0.1 and not game.player.sprinting, "map locks local motion without pausing simulation")
	game.map_open = false
	game.player.network_input = {}
	game.player.position = Vector3(40, 0.02, 10)
	game.player.velocity = Vector3.ZERO
	for i in range(6): box(Vector3(41 + i * 0.5, (i + 1) * 0.1 - 0.5, 10), Vector3(0.5, 1.0, 2.0))
	await frames(10)
	game.player.network_input = {"move": Vector2(0.7071, 0.7071), "sprint": false, "crouch": false, "aim": Vector3.RIGHT}
	var highest: float = 0.0
	for _i in range(90):
		await physics_frame
		highest = maxf(highest, game.player.position.y)
	check(game.player.position.x > 43 and highest > 0.5, "physical stair traversal climbs successive low risers")
	game.player.network_input = {}
	game.player.set_physics_process(false)
	await boundary_checks()

func boundary_checks() -> void:
	game.combat.reset()
	game.session.stamina = 100
	game.player.stun_time = 0
	game.map_open = true
	game.combat.attack_pressed()
	game.combat.shoot()
	game.combat.reload()
	game.combat.dodge()
	game.combat.push()
	check(game.combat.mode == "idle" and game.combat.swing_remaining == 0 and game.combat.reload_remaining == 0 and game.combat.dodge_remaining == 0 and game.session.stamina == 100, "map blocks all combat commands while remaining vulnerable")
	game.map_open = false
	game.combat.reset()
	game.player.position = Vector3(0, 0, 20)
	game.player.network_input = {}
	game.player.velocity = Vector3.ZERO
	game.player.stun_time = 0
	game.player.controlled_locally = true
	var press := InputEventAction.new()
	press.action = "attack"
	press.pressed = true
	Input.parse_input_event(press)
	await frames(2)
	game.player._physics_process(0.016)
	check(not game.combat.swing_pending and not game.player.attack_pending, "actor never duplicates world combat input")
	press.pressed = false
	Input.parse_input_event(press)
	game.player.controlled_locally = false
	game.player.aim_at(game.player.position + Vector3.RIGHT)
	var wall := box(Vector3(1.5, 0.5, 20), Vector3(0.3, 1, 3))
	var blocked = enemy(Vector3(3, 0, 20))
	await frames(2)
	game.combat.magazine = 4
	game.combat.shoot()
	check(blocked.health == blocked.max_health and game.combat.magazine == 3, "static wall safely blocks shots without typed collider errors")
	wall.queue_free()
	blocked.queue_free()
	game.enemies.clear()
	await frames(2)
	game.combat.reset()
	var exhausted_magazine: int = game.combat.magazine
	game.authoritative = false
	game.player.network_input = {"move": Vector2.ONE, "sprint": true}
	var frozen: Vector3 = game.player.position
	game.player._physics_process(1.0)
	game.combat.shoot()
	game.combat.attack_pressed()
	check(game.player.position == frozen and game.combat.magazine == exhausted_magazine and not game.combat.swing_pending, "non-authoritative replicas cannot move damage or spend ammunition")
	game.authoritative = true
	await full_session_checks()

func full_session_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.player.health = 100
	game.player.stun_time = 0
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.combat.reset()
	var victim = enemy(Vector3(1, 0, 0))
	var basic_push_cost: float = game.session.effort_cost("push")
	game.combat.push()
	check(victim.knockdown_time > 0 and is_equal_approx(game.session.stamina, 100 - basic_push_cost), "real session pays push cost and walker falls")
	game.session.skills.combat_push = true
	game.session.stamina = 100
	game.combat.reset()
	victim.position = Vector3(8, 0, 0)
	for kind: String in ["runner", "crawler"]:
		var other = enemy(Vector3(1, 0, 0), kind)
		game.combat.reset()
		game.combat.push()
		check(other.knockdown_time > 0 and game.session.effort_cost("push") < basic_push_cost, "real skilled push handles " + kind + " with reduced vigor")
		other.position = Vector3(8, 0, 0)
	game.session.stamina = 100
	game.combat.reset()
	victim.position = Vector3(1, 0, 0)
	victim.knock_down(3.5)
	game.session.skills.combat_special = true
	game.combat.contextual()
	check(is_equal_approx(game.combat.action_remaining, game.session.execution_duration()), "combat manual uses real session execution duration")
	game.combat.tick(game.session.execution_duration() + 0.01)
	check(not victim.active, "combat manual execution really completes at advertised duration")
	game.combat.reset()
	victim = enemy(Vector3(1, 0, 0))
	victim.aim_direction = Vector3.RIGHT
	game.player.network_input = {"crouch": true}
	game.session.skills.stealth_special = true
	game.combat.contextual()
	check(is_equal_approx(game.combat.action_remaining, game.session.stealth_execution_duration()), "stealth manual uses real session stealth duration")
	game.combat.tick(game.session.stealth_execution_duration() + 0.01)
	check(not victim.active, "stealth manual execution really completes at advertised duration")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"workshop_1": true}
	var before_wear: float = game.session.weapon_durability("melee")
	game.player.network_input = {}
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(is_equal_approx(before_wear - game.session.weapon_durability("melee"), 4.0 * game.session.weapon_wear_scale("normal")), "real workshop conservation scales actual melee wear")
	game.combat.reset()
	game.session.stamina = 100
	game.player.sprinting = true
	game.player.velocity = Vector3.RIGHT * 5.0
	game.combat.shoot()
	check(game.combat.spread >= 0.5, "shoot immediately uses running dispersion even before another combat tick")
	game.player.sprinting = false
	game.player.velocity = Vector3.ZERO
	game.combat.reset()
	game.session.skills = {"combat_heavy": true}
	game.combat.attack_pressed()
	check(game.combat.prompt().contains("Solte") and game.combat.provisions_blocked(), "heavy preparation exposes release cue and blocks provisions")
	game.combat.interrupt()
	game.session.skills = {}
	game.session.stamina = 100
	victim = enemy(Vector3(1, 0, 0))
	victim.knock_down(3.5)
	game.combat.contextual()
	check(game.combat.prompt().contains("Finalizando"), "execution prompt reports ongoing vulnerable action")
	game.combat.interrupt()
	check(victim.active and game.last_noise_radius >= 10, "interrupted ground execution is noisy and cannot kill")
	game.combat.reset()
	victim.position = Vector3(8, 0, 0)
	var late = enemy(Vector3(1, 0, 0), "special")
	late.attack_pending = true
	late.attack_time = 0.2
	game.session.stamina = 100
	game.combat.push()
	check(late.attack_pending and late.knockdown_time == 0, "late push cannot cancel an already released special lunge")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_heavy": true}
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.combat.attack_released()
	late.attack_pending = true
	late.attack_time = 0.2
	game.combat.tick(0.2)
	check(late.health < late.max_health and late.attack_pending and late.knockdown_time == 0, "heavy outside special visual preparation damages without guaranteed interruption")
	late.position = Vector3(8, 0, 0)
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {}
	game.player.network_input = {"crouch": true, "move": Vector2.RIGHT}
	var sneaking_speed: float = game.player._player_motion().length()
	game.session.skills.stealth_1 = true
	check(is_equal_approx(game.player._player_motion().length(), sneaking_speed), "stealth skill does not increase crouched movement speed")
	game.combat.attack_pressed()
	check(game.last_noise_radius < 3.5, "stealth noise reduction applies to crouched non-firearm combat")
	game.combat.reset()
	game.player.network_input = {"crouch": false}
	game.combat.attack_pressed()
	check(game.last_noise_radius == 3.5, "standing combat cannot use crouched stealth noise reduction")
	game.combat.reset()
	game.player.network_input = {"crouch": true}
	game.combat.magazine = 4
	game.combat.shoot()
	check(game.last_noise_radius == 32, "crouched stealth skill never suppresses firearm noise")
	var home_health: float = game.session.health
	game.session.in_shelter = true
	game.player.take_damage(5)
	check(is_equal_approx(game.session.health, home_health - 5), "shelter or return point never grants actor invulnerability")
	await feedback_checks()

func feedback_checks() -> void:
	for actor in game.get_node("Actors").get_children():
		if actor != game.player:
			actor.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.player.position = Vector3.ZERO
	game.player.stun_time = 0
	game.player.network_input = {}
	game.player.aim_at(Vector3.RIGHT)
	game.combat.reset()
	var victim = enemy(Vector3.RIGHT)
	game.combat.attack_pressed()
	check(game.combat.prompt().contains("preparando impacto") and not game.combat.prompt().contains("Acerto"), "feedback distinguishes windup from confirmed impact")
	game.combat.tick(0.2)
	check(game.combat.prompt().contains("Golpe leve") and game.combat.prompt().contains("Acerto"), "normal contact reports actual hit")
	game.paused = true
	game.combat.tick(1.0)
	check(game.combat.prompt().contains("Acerto"), "paused simulation preserves combat feedback")
	game.paused = false
	game.combat.tick(0.8)
	check(not game.combat.prompt().contains("Acerto"), "contact feedback expires without repeating")
	game.combat.reset()
	victim.position = Vector3(8, 0, 0)
	game.session.stamina = 100
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(game.combat.prompt().contains("Errou"), "missed swing reports miss rather than hit")
	game.combat.interrupt()
	check(game.combat.prompt().contains("Errou"), "interruption preserves resolved miss feedback until expiry")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills.combat_heavy = true
	game.session.weapons.melee.handling = 1
	game.combat.attack_pressed()
	check(not game.combat.prompt().contains("pronto"), "heavy charge does not announce readiness early")
	game.combat.tick(0.4)
	check(game.combat.prompt().contains("pronto"), "heavy charge announces readiness at threshold")
	game.combat.attack_released()
	check(is_equal_approx(game.combat.melee_cooldown, game.session.melee_recovery_duration() + 0.30), "real melee handling upgrade shortens heavy recovery while preserving penalty")
	victim.position = Vector3.RIGHT
	victim.health = 10
	game.combat.tick(0.2)
	check(game.combat.prompt().contains("Golpe pesado") and game.combat.prompt().contains("Abate"), "heavy lethal contact reports kill")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {}
	game.combat.attack_pressed()
	check(is_equal_approx(game.combat.melee_cooldown, game.session.melee_recovery_duration()), "real melee handling upgrade shortens normal recovery")
	game.combat.tick(0.2)
	game.combat.reset()
	check(not game.combat.prompt().contains("Errou"), "reset removes prior feedback")
	game.session.stamina = 100
	var special = enemy(Vector3.RIGHT, "special")
	game.combat.push()
	check(game.combat.prompt().contains("Resistiu"), "special resistance is distinguished from successful push")
	special.queue_free()
	game.enemies.clear()
	victim.queue_free()
	await frames(2)
	game.combat.reset()
	game.combat.magazine = 4
	var wall := box(Vector3(1.5, 0.5, 0), Vector3(0.3, 1, 3))
	await frames(2)
	game.combat.shoot()
	check(game.combat.prompt().contains("Disparo") and game.combat.prompt().contains("Obst"), "shot blocked by wall reports obstruction")
	game.session.inventory.ammo = 12
	game.combat.reload()
	check(game.combat.prompt().contains("Recarregando") and not game.combat.prompt().contains("Obst"), "reload cue replaces old shot feedback")
	wall.queue_free()
	await frames(2)
	game.combat.reset()
	game.authoritative = false
	game.combat.shoot()
	check(not game.combat.prompt().contains("Disparo"), "replica cannot generate authoritative hit feedback")
	game.authoritative = true
	await impact_fx_checks()

func burst_visible() -> bool:
	var burst = game.combat.get_node_or_null("ContactBurst")
	return is_instance_valid(burst) and burst.visible

func impact_fx_checks() -> void:
	for actor in game.get_node("Actors").get_children():
		if actor != game.player:
			actor.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.combat.reset()
	var victim = enemy(Vector3.RIGHT, "runner")
	victim.health = 100
	game.combat.attack_pressed()
	check(not burst_visible(), "contact burst is absent during windup")
	game.combat.tick(0.2)
	var burst = game.combat.get_node_or_null("ContactBurst")
	check(burst_visible() and burst.global_position.distance_to(Vector3(0.88, 0.5, 0)) < 0.02, "normal hit creates a world-space burst at pre-recoil contact")
	var normal_size: float = burst.scale.x if is_instance_valid(burst) else 0.0
	var normal_color: Color = burst.material_override.albedo_color if is_instance_valid(burst) else Color.BLACK
	check(is_instance_valid(burst) and burst is MeshInstance3D and burst.get_child_count() == 0, "contact effect is a nonphysical mesh")
	if is_instance_valid(burst):
		game.combat._process(0.08)
	check(burst_visible() and burst.scale.x > normal_size and burst.material_override.albedo_color.a < 1.0, "burst expands and fades without a gameplay tick")
	game.paused = true
	if is_instance_valid(burst):
		game.combat._process(0.2)
	check(not burst_visible(), "burst expires even while gameplay is paused")
	check(game.combat.is_processing() and game.combat.melee_pose_owned, "expired burst keeps processing only for held melee pose")
	game.paused = false
	game.combat.tick(0.2)
	check(not game.combat.melee_pose_owned, "completed pose releases melee presentation")
	game.combat.get_node("CombatAudio").stop()
	game.combat._process(0.01)
	check(not game.combat.is_processing(), "completed pose and stopped audio disable idle presentation processing")
	game.combat.reset()
	game.session.stamina = 100
	victim.position = Vector3(8, 0, 0)
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(not burst_visible(), "missed melee creates no contact burst")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills.combat_heavy = true
	victim.position = Vector3.RIGHT
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.attack_released()
	check(not burst_visible(), "charged swing does not create premature contact")
	game.combat.tick(0.2)
	check(burst_visible() and burst == game.combat.get_node_or_null("ContactBurst") and burst.scale.x > normal_size and burst.material_override.albedo_color != normal_color, "heavy contact reuses the mesh with a larger distinct burst")
	if is_instance_valid(burst):
		game.combat._process(0.17)
	check(burst_visible(), "heavy burst persists longer than normal burst")
	game.combat.reset()
	check(not burst_visible(), "reset hides the contact burst")
	game.session.stamina = 100
	game.session.skills = {}
	victim.position = Vector3.RIGHT
	victim.health = 100
	victim.knockdown_time = 0.0
	game.combat.counter_target = victim
	game.combat.counter_remaining = 0.8
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(burst_visible() and burst.material_override.albedo_color.b > burst.material_override.albedo_color.r, "counter contact uses a cool-colored burst")
	game.combat.interrupt()
	check(not burst_visible(), "interrupt clears the burst")
	game.combat.reset()
	game.session.stamina = 100
	victim.position = Vector3.RIGHT
	game.combat.push()
	check(burst_visible(), "successful push creates contact feedback")
	check(sound_is("push_contact"), "successful push selects dedicated contact cue")
	game.combat.reset()
	victim.queue_free()
	game.enemies.clear()
	await frames(2)
	var special = enemy(Vector3.RIGHT, "special")
	game.session.stamina = 100
	game.combat.push()
	check(not burst_visible(), "resisted push does not show a successful contact burst")
	check(not sound_is("push_contact"), "resisted push has no false contact cue")
	game.combat.reset()
	special.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session.stamina = 100
	game.combat.push()
	check(sound_is("melee_miss") and not burst_visible(), "missed push plays air cue without contact burst")
	game.combat.reset()
	game.combat.magazine = 4
	var wall := box(Vector3(1.5, 0.5, 0), Vector3(0.3, 1, 3))
	await frames(2)
	game.combat.shoot()
	check(burst_visible() and absf(burst.global_position.x - 1.325) < 0.06, "blocked shot shows a burst at the actual wall intersection")
	var contact_audio = game.combat.get_node_or_null("ShotContactAudio")
	check(sound_is("firearm_shot") and sound_is("shot_impact_surface", "ShotContactAudio"), "wall impact layers distinct sound without replacing shot")
	check(is_instance_valid(contact_audio) and absf(contact_audio.global_position.x - 1.35) < 0.02, "wall impact audio uses resolved ray contact")
	var trail = game.combat.get_node_or_null("ShotTrail")
	check(is_instance_valid(trail) and trail.visible and absf(trail.to_global(Vector3(0, 0, -0.5)).x - 1.35) < 0.02, "shot trail ends at actual wall intersection")
	check(is_instance_valid(trail) and trail.to_global(Vector3(0, 0, 0.5)).distance_to(Vector3(0, 0.4, 0)) < 0.02, "shot trail starts at actual ray origin")
	check(is_instance_valid(trail) and trail is MeshInstance3D and trail.get_child_count() == 0, "shot trail has no physical projectile or collider")
	game.combat._process(0.05)
	check(is_instance_valid(trail) and trail.visible and trail.material_override.albedo_color.a < 0.6, "shot trail fades independently of gameplay tick")
	game.combat._process(0.06)
	check(is_instance_valid(trail) and not trail.visible and burst_visible() and game.combat.is_processing(), "short trail expires before contact burst")
	game.combat.reset()
	wall.queue_free()
	await frames(2)
	var shot_target = enemy(Vector3(3, 0, 0))
	await frames(2)
	game.combat.shoot()
	check(burst_visible() and shot_target.health == shot_target.max_health - 35, "confirmed shot creates a burst without changing firearm damage")
	check(sound_is("firearm_shot") and sound_is("shot_impact_flesh", "ShotContactAudio") and contact_audio == game.combat.get_node_or_null("ShotContactAudio"), "enemy impact selects distinct cue and reuses spatial voice")
	check(is_instance_valid(trail) and trail == game.combat.get_node_or_null("ShotTrail") and trail.visible and trail.to_global(Vector3(0, 0, -0.5)).distance_to(burst.global_position) < 0.04, "enemy shot reuses trail and matches contact point")
	game.authoritative = false
	if is_instance_valid(burst):
		game.combat._process(0.01)
	check(not burst_visible(), "loss of authority hides an existing burst")
	check(is_instance_valid(contact_audio) and contact_audio.stream == null and not sound_is("firearm_shot"), "authority loss clears shot and contact audio")
	check(is_instance_valid(trail) and not trail.visible and not game.combat.is_processing(), "loss of authority clears trail and presentation processing")
	game.combat.reset()
	game.combat.shoot()
	check(not burst_visible(), "replica cannot generate contact visuals")
	check(is_instance_valid(trail) and not trail.visible, "replica cannot create a shot trail")
	game.authoritative = true
	shot_target.queue_free()
	game.enemies.clear()
	await frames(2)
	game.combat.magazine = 4
	game.combat.shoot()
	check(is_instance_valid(trail) and trail.visible and absf(trail.scale.z - 40.0) < 0.02 and not burst_visible(), "miss displays full resolved ray without false contact")
	check(sound_is("firearm_shot") and is_instance_valid(contact_audio) and contact_audio.stream == null, "miss has shot audio without stale impact cue")
	game.paused = true
	game.combat._process(0.11)
	check(is_instance_valid(trail) and not trail.visible, "miss trail expires even during pause")
	game.paused = false
	game.combat.tick(0.12)
	check(not is_instance_valid(game.combat.firearm_pose_sprite), "recoil expires independently of shot audio")
	game.combat.get_node("CombatAudio").stop()
	game.combat._process(0.01)
	check(not game.combat.is_processing(), "presentation processing stops after trail recoil and audio expire")
	game.combat.shoot()
	check(is_instance_valid(trail) and not trail.visible and game.combat.magazine == 3, "cooldown rejection cannot display another trail")
	game.combat.tick(0.4)
	game.combat.shoot()
	game.combat.interrupt()
	check(is_instance_valid(trail) and not trail.visible, "interrupt clears shot trail")
	game.combat.reset()
	game.combat.magazine = 0
	game.combat.shoot()
	check(is_instance_valid(trail) and not trail.visible, "empty magazine never displays shot trail")
	await collision_origin_checks()
	await heavy_recovery_checks()

func collision_origin_checks() -> void:
	game.session = SessionFixture.new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	game.combat.reset()
	var wall := box(Vector3(0, 0.4, 0), Vector3(0.2, 0.8, 0.8))
	var victim = enemy(Vector3(1, 0, 0), "runner")
	await frames(2)
	check(not is_instance_valid(game.combat._target()), "melee ray starting inside solid wall rejects target")
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(victim.health == victim.max_health and game.combat.feedback_text.contains("Errou"), "embedded melee origin cannot damage through wall")
	game.combat.reset()
	game.session.stamina = 100
	game.combat.push()
	check(victim.knockdown_time == 0.0 and victim.position == Vector3.RIGHT, "embedded push origin cannot knock down or displace target")
	game.combat.reset()
	game.combat.magazine = 4
	game.combat.shoot()
	check(victim.health == victim.max_health and game.combat.magazine == 3 and game.combat.feedback_text.contains("Obstáculo"), "embedded firearm origin consumes shot at obstruction without damaging target")
	var trail = game.combat.get_node_or_null("ShotTrail")
	check(is_instance_valid(trail) and not trail.visible and burst_visible() and game.combat.impact_fx.global_position.distance_to(Vector3.UP * 0.4) < 0.02, "zero-distance obstruction has contact burst but no through-wall trail")
	wall.queue_free()
	await frames(2)
	game.combat.reset()
	victim.position = Vector3(0.1, 0, 0)
	await frames(2)
	game.combat.shoot()
	check(victim.health == victim.max_health - 35 and game.combat.feedback_text.contains("Acerto"), "point-blank shot detects live collider containing ray origin")
	game.combat.reset()
	victim.health = 35
	victim.position = Vector3.RIGHT
	await frames(2)
	game.combat.shoot()
	check(not victim.active and game.combat.feedback_text.contains("Abate"), "lethal firearm contact confirms kill")
	game.combat.reset()
	game.enemies.append(victim)
	await frames(2)
	game.combat.shoot()
	check(victim.health == 0 and game.combat.feedback_text.contains("Obstáculo") and not sound_is("shot_impact_flesh", "ShotContactAudio"), "inactive collider is not reported as a live infected hit")
	victim.queue_free()
	game.enemies.clear()
	game.combat.reset()
	await frames(2)

func heavy_recovery_checks() -> void:
	for actor in game.get_node("Actors").get_children():
		if actor != game.player:
			actor.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.session.skills.combat_heavy = true
	game.session.inventory.ammo = 12
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.combat.reset()
	game.combat.magazine = 3
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.attack_released()
	game.combat.tick(0.40)
	check(game.combat.swing_remaining == 0.0 and game.combat.melee_cooldown > 0.0, "heavy swing has a distinct post-animation recovery")
	check(game.combat.prompt().contains("Recuperando") and game.combat.prompt().contains("Errou"), "heavy recovery cue preserves confirmed miss")
	var wear: float = game.session.weapon_durability("firearm")
	game.combat.shoot()
	check(game.combat.magazine == 3 and game.combat.shot_cooldown == 0.0 and is_equal_approx(game.session.weapon_durability("firearm"), wear), "heavy recovery blocks shooting without spending ammo or wear")
	game.combat.reload()
	check(game.combat.reload_remaining == 0.0, "heavy recovery blocks starting reload")
	game.paused = true
	game.combat.tick(1.0)
	game.paused = false
	check(game.combat.melee_cooldown > 0.0, "pause does not consume heavy recovery")
	game.combat.tick(0.5)
	check(not game.combat.prompt().contains("Recuperando"), "heavy recovery cue expires at cooldown end")
	game.combat.shoot()
	check(game.combat.magazine == 2, "firearm becomes usable after heavy recovery")
	game.combat.tick(0.5)
	game.combat.reload()
	check(game.combat.reload_remaining > 0.0, "reload becomes usable after heavy recovery")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {"combat_heavy": true}
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.attack_released()
	game.combat.interrupt()
	game.combat.shoot()
	check(game.combat.magazine == 2, "interrupt cannot bypass committed heavy recovery")
	game.combat.reset()
	game.combat.shoot()
	check(game.combat.magazine == 1, "reset clears heavy recovery")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {}
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.shoot()
	check(game.combat.magazine == 0, "normal swing retains previous firearm transition timing")
	game.combat.reset()
	game.session.stamina = 100
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.reload()
	check(game.combat.reload_remaining > 0.0, "normal swing retains previous reload transition timing")
	await sound_checks()

func sound_is(cue: String, voice_name: String = "CombatAudio") -> bool:
	var audio = game.combat.get_node_or_null(voice_name)
	return is_instance_valid(audio) and audio.stream != null and audio.stream.resource_path.ends_with("/" + cue + ".wav")

func sound_checks() -> void:
	for actor in game.get_node("Actors").get_children():
		if actor != game.player:
			actor.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.combat.reset()
	var victim = enemy(Vector3.RIGHT, "runner")
	victim.health = 100
	game.combat.attack_pressed()
	check(not sound_is("melee_light"), "windup does not play confirmed light contact")
	game.combat.tick(0.2)
	var audio = game.combat.get_node_or_null("CombatAudio")
	check(sound_is("melee_light") and audio is AudioStreamPlayer3D and audio.global_position.distance_to(Vector3(0.88, 0.5, 0)) < 0.02, "light impact selects spatial contact sound before recoil")
	game.combat.reset()
	check(not is_instance_valid(audio) or not audio.playing, "reset stops combat audio")
	game.session.stamina = 100
	game.session.skills.combat_heavy = true
	victim.position = Vector3.RIGHT
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.attack_released()
	game.combat.tick(0.2)
	check(sound_is("melee_heavy") and audio == game.combat.get_node_or_null("CombatAudio"), "heavy hit selects distinct sound and reuses audio node")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills = {}
	victim.position = Vector3.RIGHT
	victim.health = 100
	victim.knockdown_time = 0
	game.combat.counter_target = victim
	game.combat.counter_remaining = 0.8
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(sound_is("melee_counter"), "counter selects its own sound")
	game.combat.reset()
	game.session.stamina = 100
	victim.position = Vector3(8, 0, 0)
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(sound_is("melee_miss"), "miss selects swing sound rather than contact")
	game.combat.reset()
	game.combat.magazine = 4
	game.combat.shoot()
	check(sound_is("firearm_shot") and game.last_noise_radius == 32 and game.combat.magazine == 3, "shot audio leaves gameplay noise and ammo unchanged")
	game.combat.reload()
	var handling = game.combat.get_node_or_null("ReloadHandlingAudio")
	check(sound_is("reload_open", "ReloadHandlingAudio") and sound_is("firearm_shot") and game.combat.magazine == 3, "reload start layers handling sound without cutting shot or transferring ammo")
	game.combat.interrupt()
	check(is_instance_valid(handling) and handling.stream == null, "interrupted reload clears handling sound")
	game.combat.tick(3.0)
	check(not sound_is("reload_click", "ReloadHandlingAudio") and game.combat.magazine == 3, "cancelled reload does not play completion sound")
	game.session.inventory.ammo = 12
	game.combat.reload()
	game.combat.tick(3.0)
	check(sound_is("reload_click", "ReloadHandlingAudio") and game.combat.magazine == 4, "completed reload selects mechanical click")
	check(is_instance_valid(handling) and handling == game.combat.get_node_or_null("ReloadHandlingAudio") and not sound_is("reload_open", "ReloadHandlingAudio"), "completed reload replaces opening cue and reuses voice")
	game.combat.reset()
	game.combat.reload()
	check(is_instance_valid(handling) and handling.stream == null, "full magazine rejects reload handling audio")
	game.combat.magazine = 2
	game.session.inventory.ammo = 2
	game.combat.reload()
	game.session.replace_weapon("firearm")
	game.combat.tick(0.1)
	check(is_instance_valid(handling) and handling.stream == null and not sound_is("reload_click", "ReloadHandlingAudio") and game.combat.magazine == 2, "weapon swap cancels reload audio without completion")
	game.combat.reload()
	game.session.inventory.ammo = 0
	game.combat.tick(3.0)
	check(is_instance_valid(handling) and handling.stream == null and not sound_is("reload_click", "ReloadHandlingAudio") and game.combat.magazine == 2, "empty reserve at completion never plays success cue")
	game.combat.reload()
	check(is_instance_valid(handling) and handling.stream == null, "empty reserve rejects opening cue")
	game.combat.magazine = 4
	game.combat.reset()
	game.authoritative = false
	game.combat.shoot()
	check(not sound_is("firearm_shot") and game.combat.magazine == 4, "replica does not generate authoritative shot audio")
	game.authoritative = true
	await audio_lifecycle_checks()
	await melee_pose_checks()

func audio_lifecycle_checks() -> void:
	game.combat.reset()
	game.session.stamina = 100.0
	game.player.aim_at(Vector3.RIGHT)
	game.combat.push()
	var voice = game.combat.get_node_or_null("CombatAudio")
	check(sound_is("melee_miss") and not burst_visible() and game.combat.is_processing(), "audio-only miss activates presentation lifecycle")
	game.paused = true
	game.combat._process(2.0)
	check(sound_is("melee_miss") and voice.playing, "accelerated presentation delta cannot cut actual playback")
	for i in range(30):
		OS.delay_msec(30)
		await process_frame
		if voice.stream == null:
			break
	check(voice.stream == null and not voice.playing and not game.combat.is_processing(), "natural audio completion releases stream and idle processing during pause")
	game.paused = false
	game.combat.reset()
	game.combat.magazine = 0
	game.session.inventory.ammo = 4
	game.combat.reload()
	game.combat.tick(3.0)
	var handling = game.combat.get_node_or_null("ReloadHandlingAudio")
	check(sound_is("reload_click", "ReloadHandlingAudio") and is_instance_valid(handling) and voice.stream == null and game.combat.is_processing(), "audio-only reload completion uses handling voice and keeps lifecycle active")
	game.authoritative = false
	await frames(3)
	check(handling.stream == null and not handling.playing and not game.combat.is_processing(), "authority loss clears audio-only completion without manual process")
	check(game.combat.magazine == 4 and game.session.inventory.ammo == 0, "audio cleanup preserves completed ammo transfer")
	game.authoritative = true
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.push()
	game.player.active = false
	await frames(3)
	check(voice.stream == null and not voice.playing and not game.combat.is_processing(), "inactive owner stops audio-only miss without simulation tick")
	game.player.active = true
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.push()
	check(sound_is("melee_miss") and voice == game.combat.get_node_or_null("CombatAudio"), "cleaned audio voice remains reusable")
	game.combat.interrupt()
	check(voice.stream == null and not game.combat.is_processing(), "interrupt immediately clears audio-only processing")
	game.combat.reset()

func melee_pose_checks() -> void:
	for actor in game.get_node("Actors").get_children():
		if actor != game.player:
			actor.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.combat.reset()
	var sprite: AnimatedSprite3D = game.player.sprite
	var victim = enemy(Vector3.RIGHT, "runner")
	victim.health = 100
	game.combat.attack_pressed()
	check(str(sprite.animation).begins_with("attack_") and sprite.frame == 0 and not sprite.is_playing(), "normal swing starts at controlled anticipation pose")
	game.combat.tick(0.10)
	check(sprite.frame == 1 and victim.health == 100, "raised weapon pose precedes damage")
	game.paused = true
	game.combat.tick(0.5)
	await frames(20)
	check(sprite.frame == 1 and victim.health == 100, "paused simulation holds anticipation frame")
	game.paused = false
	game.combat.tick(0.09)
	check(sprite.frame == 2 and victim.health == 75, "contact frame coincides with one damage event")
	game.combat.tick(0.10)
	check(sprite.frame == 4 and victim.health == 75, "follow-through advances without repeated damage")
	game.combat.tick(0.10)
	check(sprite.is_playing() and game.player.attack_time == 0.0, "completed swing releases animation playback")
	game.combat.reset()
	game.session.stamina = 100
	game.session.skills.combat_heavy = true
	game.combat.attack_pressed()
	game.combat.tick(0.45)
	await frames(20)
	check(sprite.frame == 1 and not sprite.is_playing() and game.combat.mode == "charge", "held heavy charge stays in anticipation instead of finishing attack animation")
	game.player.aim_at(Vector3.BACK)
	game.combat.tick(0.01)
	check(sprite.frame == 1 and str(sprite.animation).begins_with("attack_") and not sprite.is_playing(), "turning during charge retains the preparation frame")
	game.combat.attack_released()
	check(sprite.frame == 1 and game.combat.swing_kind == "heavy", "heavy release continues from held pose")
	game.combat.tick(0.016)
	check(sprite.frame == 1, "heavy release never rewinds the raised pose on the next tick")
	game.combat.interrupt()
	check(sprite.is_playing() and game.player.attack_time == 0.0, "interrupt releases controlled pose")
	game.combat.reset()
	game.session.stamina = 100
	game.combat.attack_pressed()
	game.combat.tick(0.15)
	game.combat.attack_released()
	check(sprite.frame == 1 and game.combat.swing_kind == "normal", "early charge release does not rewind anticipation")
	game.combat.tick(0.016)
	check(sprite.frame == 1, "early release retains raised pose on subsequent tick")
	game.combat.reset()
	check(sprite.is_playing(), "reset restores normal sprite playback")
	game.authoritative = false
	game.combat.attack_pressed()
	check(sprite.is_playing() and game.combat.mode == "idle", "replica does not acquire melee pose")
	game.authoritative = true
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	check(game.combat.melee_pose_owned and game.combat.is_processing(), "held melee pose keeps presentation lifecycle active")
	game.paused = true
	await frames(3)
	check(game.combat.melee_pose_owned and not sprite.is_playing(), "paused authoritative charge retains pose without ticking")
	game.authoritative = false
	await frames(3)
	check(not game.combat.melee_pose_owned and sprite.is_playing() and not game.combat.is_processing(), "authority loss automatically releases held melee pose even during pause")
	check(game.combat.mode == "charge" and game.combat.swing_remaining == 0.0, "presentation cleanup leaves pending gameplay state untouched")
	game.authoritative = true
	game.paused = false
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.player.active = false
	await frames(3)
	check(not game.combat.melee_pose_owned and sprite.is_playing() and not game.combat.is_processing(), "inactive owner releases held pose without simulation tick")
	game.player.active = true
	game.combat.reset()
	firearm_pose_checks()
	aim_stability_checks()

func firearm_pose_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.combat.reset()
	game.player.aim_at(Vector3.RIGHT)
	var sprite: AnimatedSprite3D = game.player.sprite
	var original: Vector3 = sprite.position
	var body: Vector3 = game.player.position
	game.combat.magazine = 4
	game.combat.shoot()
	check(is_equal_approx(sprite.position.x, original.x - 0.085) and game.player.position == body and game.player.attack_time == 0.0, "shot recoils visual sprite without moving body or starting melee animation")
	game.combat.tick(0.06)
	check(sprite.position.x > original.x - 0.085 and sprite.position.x < original.x, "shot recoil eases toward original pose")
	game.paused = true
	var held: Vector3 = sprite.position
	game.combat.tick(1.0)
	check(sprite.position == held, "global pause freezes firearm pose")
	game.paused = false
	game.combat.tick(0.07)
	check(sprite.position.is_equal_approx(original), "recoil restores original pose before next shot")
	game.combat.reset()
	game.combat.magazine = 0
	game.session.inventory.ammo = 12
	game.combat.reload()
	var duration: float = game.combat.reload_remaining
	game.combat.tick(duration * 0.5)
	check(is_equal_approx(sprite.position.y, original.y - 0.065) and game.combat.magazine == 0 and game.player.position == body, "reload midpoint dips sprite without early transfer or physical movement")
	game.combat.tick(duration * 0.5 + 0.01)
	check(sprite.position.is_equal_approx(original) and game.combat.magazine == 4 and game.session.inventory.ammo == 8, "completed reload restores pose and transfers rounds once")
	game.combat.magazine = 0
	game.combat.reload()
	game.combat.tick(0.5)
	game.session.replace_weapon("firearm")
	game.combat.tick(0.01)
	check(sprite.position.is_equal_approx(original) and game.combat.reload_remaining == 0.0 and game.session.inventory.ammo == 8, "weapon replacement restores reload pose without transfer")
	game.combat.reload()
	game.combat.tick(0.5)
	game.combat.interrupt()
	check(sprite.position.is_equal_approx(original) and game.combat.magazine == 0, "interrupt restores reload pose")
	game.combat.magazine = 4
	game.combat.shoot()
	game.combat.attack_pressed()
	check(sprite.position.is_equal_approx(original) and game.combat.swing_pending, "melee action immediately releases firearm recoil")
	game.combat.reset()
	game.combat.shoot()
	game.authoritative = false
	game.combat._process(0.01)
	check(sprite.position.is_equal_approx(original) and not game.combat.is_processing(), "authority loss releases firearm pose and effects")
	game.combat.reset()
	game.combat.shoot()
	check(sprite.position.is_equal_approx(original), "replica cannot acquire firearm pose")
	game.authoritative = true
	game.combat.reset()
	game.combat.magazine = 0
	game.combat.shoot()
	check(sprite.position.is_equal_approx(original), "empty shot never acquires recoil pose")
	game.combat.reset()

func aim_stability_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.combat.reset()
	game.player.network_input = {}
	game.player.crouching = false
	game.combat.magazine = 4
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.combat.tick(0.016)
	check(is_equal_approx(game.combat.spread, 0.025) and game.combat.prompt().contains("Mira firme"), "stationary accuracy floor and cue apply immediately")
	game.player.velocity = Vector3.RIGHT * 2.0
	game.combat.tick(0.016)
	check(is_equal_approx(game.combat.spread, 0.1425) and game.combat.prompt().contains("Mira instável"), "walking dispersion applies on first tick")
	game.player.sprinting = true
	check(game.combat.prompt().contains("Mira muito instável"), "aim cue reflects sprint even before next tick")
	game.combat.tick(0.016)
	check(is_equal_approx(game.combat.spread, 0.4275), "sprint dispersion applies on first tick")
	game.player.sprinting = false
	game.player.velocity = Vector3.ZERO
	game.combat.tick(0.1)
	check(is_equal_approx(game.combat.spread, 0.3975) and game.combat.prompt().contains("Mira muito instável"), "stopping does not instantly erase dispersion")
	game.paused = true
	game.combat.tick(1.0)
	check(is_equal_approx(game.combat.spread, 0.3975), "paused simulation does not recover aim")
	game.paused = false
	game.combat.tick(2.0)
	check(is_equal_approx(game.combat.spread, 0.025) and game.combat.prompt().contains("Mira firme"), "aim recovers to standing floor without overshoot")
	game.combat.shoot()
	check(is_equal_approx(game.combat.spread, 0.205) and game.combat.magazine == 3 and game.last_noise_radius == 32, "accepted shot preserves recoil ammunition and noise")
	game.combat.shoot()
	check(is_equal_approx(game.combat.spread, 0.205) and game.combat.magazine == 3, "blocked shot adds neither recoil nor ammo cost")
	game.combat.tick(0.8)
	check(game.combat.prompt().contains("Mira firme"), "aim cue returns after confirmed shot feedback expires")
	game.authoritative = false
	game.player.sprinting = true
	game.combat.tick(0.1)
	check(is_equal_approx(game.combat.spread, 0.025) and not game.combat.prompt().contains("Mira"), "replica does not claim unreplicated aim stability")
	game.authoritative = true
	game.player.sprinting = false
	game.combat.reset()
	resource_feedback_checks()

func resource_feedback_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.combat.reset()
	game.combat.magazine = 4
	game.session.inventory.ammo = 3
	game.combat.reload()
	check(game.combat.reload_remaining == 0.0 and game.combat.prompt().contains("Carregador cheio"), "full magazine explains rejected reload")
	game.combat.magazine = 0
	game.session.inventory.ammo = 0
	game.combat.reload()
	check(game.combat.reload_remaining == 0.0 and game.combat.prompt().contains("Sem munição"), "empty reserve explains rejected reload")
	game.combat.shoot()
	check(game.notice.contains("Sem munição") and game.combat.magazine == 0, "empty trigger does not suggest impossible reload")
	game.session.inventory.ammo = 2
	game.session.weapons.firearm.handling = 1
	game.session.skills.workshop_2 = true
	game.combat.reload()
	check(is_equal_approx(game.combat.reload_remaining, 1.275) and game.session.inventory.ammo == 2, "improved handling and workshop reduce real reload duration without prepayment")
	game.combat.tick(1.0)
	check(game.combat.magazine == 0 and game.session.inventory.ammo == 2, "partial reload does not transfer rounds early")
	game.combat.tick(0.3)
	check(game.combat.magazine == 2 and game.session.inventory.ammo == 0 and game.combat.prompt().contains("2/4"), "partial refill reports actual loaded rounds")
	game.session.inventory.ammo = 2
	game.combat.reload()
	game.session.inventory.ammo = 0
	game.combat.tick(2.0)
	check(game.combat.magazine == 2 and game.combat.prompt().contains("Sem munição"), "depleted reserve during reload reports no transfer")
	game.session.inventory.ammo = 3
	game.combat.reload()
	game.session.replace_weapon("firearm")
	game.combat.tick(3.0)
	check(game.combat.magazine == 2 and game.session.inventory.ammo == 3 and game.combat.prompt().contains("Recarga cancelada"), "weapon replacement reports cancelled reload without ammo loss")
	game.session.weapons.firearm.durability = 16.0
	game.session.skills = {}
	game.notice = ""
	game.combat.shoot()
	check(game.session.weapon_durability("firearm") == 14.0 and game.notice.contains("Arma de fogo perto"), "crossing critical durability identifies the worn firearm")
	game.combat.tick(0.5)
	game.notice = ""
	game.combat.shoot()
	check(game.session.weapon_durability("firearm") == 12.0 and game.notice.is_empty(), "critical wear does not repeat the same notice every shot")
	game.combat.tick(0.5)
	game.combat.magazine = 4
	game.session.weapons.firearm.durability = 1.0
	game.combat.shoot()
	check(not game.session.has_weapon("firearm") and game.combat.magazine == 0 and game.session.inventory.ammo == 3 and game.notice.contains("Arma de fogo destruída"), "destroyed firearm immediately loses loaded rounds but not reserve ammo")
	game.combat.reload()
	check(game.combat.prompt().contains("Sem arma de fogo"), "missing firearm explains rejected reload")
	game.session.replace_weapon("firearm")
	game.combat.tick(0.5)
	game.combat.shoot()
	check(game.combat.magazine == 0 and game.session.weapon_durability("firearm") == 100.0, "replacement cannot fire rounds from destroyed firearm")
	game.combat.reload()
	game.combat.tick(3.0)
	check(game.combat.magazine == 3 and game.session.inventory.ammo == 0, "replacement reload uses only remaining reserve ammo")
	game.combat.reset()
	game.authoritative = false
	game.combat.reload()
	check(game.combat.feedback_remaining == 0.0 and game.combat.magazine == 3, "replica cannot generate resource feedback or transfer rounds")
	game.authoritative = true
	defense_window_checks()

func defense_window_checks() -> void:
	game.session = SessionFixture.new()
	game.session.skills = {"combat_counter": true}
	game.combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	var first = enemy(Vector3(1.0, 0, 0))
	var second = enemy(Vector3(0, 0, 1.0))
	game.combat.dodge()
	check(game.combat.prompt().contains("Esquivando") and game.combat.dodge_direction == Vector3.LEFT, "dodge announces movement and keeps backward fallback")
	check(not burst_visible() and not sound_is("dodge_perfect"), "dodge attempt alone has no success cue")
	check(game.combat.receive_attack(first, 12) and game.combat.prompt().contains("prepare o contra-ataque"), "perfect dodge announces preparation before attack is available")
	check(sound_is("dodge_perfect") and burst_visible() and game.combat.impact_fx.global_position.distance_to(Vector3.UP * 0.5) < 0.02, "perfect dodge confirms at survivor position")
	game.combat._process(0.05)
	var fx_remaining: float = game.combat.impact_fx_remaining
	game.combat.tick(0.08)
	var remaining: float = game.combat.counter_remaining
	check(game.combat.receive_attack(second, 12) and game.combat.counter_target == first and is_equal_approx(game.combat.counter_remaining, remaining), "second avoided attacker cannot steal or extend counter window")
	check(sound_is("dodge_perfect") and is_equal_approx(game.combat.impact_fx_remaining, fx_remaining), "crowd cannot replay or refresh perfect dodge cue")
	game.combat.tick(0.1)
	check(game.combat.receive_attack(second, 12) and game.combat.counter_target == first, "late dodge still avoids damage without changing counter owner")
	check(sound_is("dodge_perfect") and not sound_is("dodge_evade"), "late avoided hit does not replace perfect cue")
	game.combat.tick(0.13)
	check(game.combat.prompt().contains("[Espaço] Contra-atacar"), "counter becomes available after dodge recovery")
	game.player.aim_direction = Vector3.LEFT
	check(game.combat.prompt().contains("mire no atacante"), "counter prompt explains facing requirement")
	game.player.aim_direction = Vector3.RIGHT
	game.combat.attack_pressed()
	check(game.combat.swing_kind == "counter" and game.combat.swing_target == first and game.combat.counter_target == null, "counter transfers first attacker into committed swing only once")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.dodge()
	game.combat.receive_attack(first, 12)
	game.combat.interrupt()
	check(game.combat.dodge_remaining == 0.0 and game.combat.dodge_direction == Vector3.ZERO and not game.combat.receive_attack(first, 12) and game.combat.counter_target == null, "interrupt removes dodge protection and counter ownership immediately")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.dodge()
	game.combat.receive_attack(first, 12)
	game.combat.tick(1.0)
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and not game.combat.receive_attack(first, 12), "expired window releases target and protection")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.dodge()
	game.combat.receive_attack(first, 12)
	game.enemies.erase(first)
	game.combat.tick(0.3)
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0, "removed attacker invalidates uncommitted counter")
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {}
	game.combat.dodge()
	check(game.combat.receive_attack(second, 12) and game.combat.counter_remaining == 0.0 and game.combat.prompt().contains("Ataque evitado"), "untrained dodge gives avoidance feedback without counter perk")
	check(sound_is("dodge_evade") and burst_visible() and is_equal_approx(game.combat.impact_fx_size, 0.26), "ordinary dodge uses smaller distinct confirmation")
	game.combat.reset()
	game.authoritative = false
	game.combat.dodge()
	check(not game.combat.receive_attack(second, 12) and game.combat.dodge_remaining == 0.0, "replica cannot create dodge protection")
	game.authoritative = true
	counter_skill_checks(first, second)
	execution_outcome_checks()

func counter_skill_checks(first: CharacterBody3D, second: CharacterBody3D) -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.session.skills = {"combat_counter": true}
	game.player.aim_direction = Vector3.BACK
	game.combat.reset()
	game.combat.dodge()
	check(game.combat.receive_attack(second, 12) and is_equal_approx(game.combat.counter_remaining, game.session.counter_window_duration()), "counter uses actual session skill duration")
	game.paused = true
	game.combat.tick(0.2)
	check(is_equal_approx(game.combat.counter_remaining, game.session.counter_window_duration()), "paused simulation preserves skill window")
	game.paused = false
	game.combat.tick(0.31)
	check(game.combat.counter_target == second and is_equal_approx(game.combat.counter_remaining, 0.39), "counter window counts down from session value through dodge recovery")
	game.combat.tick(0.40)
	check(game.combat.counter_remaining == 0.0 and game.combat.counter_target == null, "counter expires at session duration rather than old hardcoded duration")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.dodge()
	game.combat.receive_attack(second, 12)
	game.enemies.erase(second)
	game.enemies.append(first)
	game.combat.tick(0.05)
	check(game.combat.counter_remaining == 0.0 and game.combat.counter_target == null, "removed original attacker closes window during perfect dodge")
	check(game.combat.receive_attack(first, 12) and game.combat.counter_remaining == 0.0 and game.combat.counter_target == null, "same dodge cannot grant second counter after original attacker disappears")
	game.combat.tick(0.3)
	game.combat.dodge()
	check(game.combat.receive_attack(first, 12) and game.combat.counter_target == first and is_equal_approx(game.combat.counter_remaining, game.session.counter_window_duration()), "new dodge grants a fresh skill window")
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {}
	game.combat.dodge()
	check(game.combat.receive_attack(first, 12) and game.combat.counter_remaining == 0.0 and sound_is("dodge_evade"), "real session without skill avoids damage without granting counter")
	game.enemies.append(second)
	game.combat.reset()

func execution_outcome_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = SessionFixture.new()
	game.combat.reset()
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	game.player.aim_direction = Vector3.RIGHT
	var victim = enemy(Vector3(1, 0, 0))
	victim.aim_direction = Vector3.RIGHT
	game.combat.contextual()
	game.combat.tick(0.4)
	check(victim.active and game.combat.mode == "stealth", "stealth remains pending before completion")
	check(not sound_is("execution_finish") and not burst_visible(), "pending execution has no completion cue")
	var pending_time: float = game.combat.action_remaining
	var previous_noise: float = game.last_noise_radius
	var previous_notice: String = game.notice
	game.authoritative = false
	game.combat.interrupt()
	check(game.combat.mode == "stealth" and game.combat.action_target == victim and is_equal_approx(game.combat.action_remaining, pending_time), "replica interrupt cannot transition stealth to struggle")
	check(game.last_noise_radius == previous_noise and game.notice == previous_notice and victim.active, "replica interrupt emits no authoritative noise or notice")
	game.authoritative = true
	victim.position = Vector3(4, 0, 0)
	game.combat.tick(0.1)
	check(game.combat.mode == "idle" and victim.active and game.combat.action_target == null and game.combat.prompt().contains("interrompida"), "out of reach stealth cannot create phantom struggle")
	check(game.session.weapon_durability("melee") == 100.0 and game.player.attack_time == 0.0, "cancelled execution clears pose without weapon wear")
	check(not sound_is("execution_finish") and not burst_visible(), "cancelled execution has no false completion cue")
	game.combat.reset()
	game.session.stamina = 100.0
	victim.position = Vector3(1, 0, 0)
	victim.alert_state = "idle"
	var original_weapon: Dictionary = game.session.weapons.melee.duplicate(true)
	game.combat.contextual()
	game.session.weapons.melee = {"id": "replacement-stealth", "durability": 100.0, "handling": 0}
	game.combat.tick(0.1)
	check(game.combat.mode == "idle" and game.combat.action_target == null and game.combat.action_remaining == 0.0, "stealth weapon replacement cancels without phantom struggle")
	check(victim.active and game.session.weapon_durability("melee") == 100.0 and game.player.attack_time == 0.0 and game.combat.feedback_text.contains("interrompida"), "stealth replacement preserves target and replacement durability")
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.weapons.melee = original_weapon.duplicate(true)
	victim.alert_state = "idle"
	game.combat.contextual()
	game.session.weapons.melee = {}
	game.combat.interrupt()
	check(game.combat.mode == "idle" and game.combat.action_target == null and victim.active, "removed melee weapon cannot initiate struggle on interrupt")
	game.session.weapons.melee = original_weapon.duplicate(true)
	game.combat.reset()
	game.session.stamina = 100.0
	victim.alert_state = "idle"
	game.combat.contextual()
	game.combat.interrupt()
	game.combat.tick(0.4)
	game.combat.contextual()
	game.session.weapons.melee = {}
	game.combat.interrupt()
	check(game.combat.mode == "struggle" and is_equal_approx(game.combat.action_remaining, 2.6) and game.combat.struggle_presses == 1, "equipment removal cannot escape an already active struggle")
	game.session.weapons.melee = original_weapon.duplicate(true)
	game.combat.reset()
	game.session.stamina = 100.0
	victim.alert_state = "idle"
	game.player.network_input = {"crouch": false}
	game.combat.attack_pressed()
	game.combat.tick(0.1)
	var paid_stamina: float = game.session.stamina
	var remaining: float = game.combat.swing_remaining
	# Exercise the independent action guard even if recovery was already cleared.
	game.combat.melee_cooldown = 0.0
	game.combat.attack_pressed()
	check(is_equal_approx(game.session.stamina, paid_stamina) and is_equal_approx(game.combat.swing_remaining, remaining) and game.combat.swing_pending, "duplicate attack cannot replace an active swing even without cooldown")
	game.combat.reset()
	game.session.stamina = 100.0
	game.player.network_input = {"crouch": true}
	victim.position = Vector3(1, 0, 0)
	victim.alert_state = "idle"
	game.combat.contextual()
	game.combat.interrupt()
	check(game.combat.mode == "struggle" and game.player.attack_time == 3.0 and game.combat.prompt().contains("3.0s"), "struggle begins with pose and visible deadline")
	game.combat.tick(0.4)
	game.combat.contextual()
	check(game.combat.prompt().contains("1/5") and game.combat.prompt().contains("2.6s"), "struggle reports progress and remaining time")
	victim.stun_time = 3.5
	for _i in range(4): game.combat.contextual()
	check(game.combat.mode == "idle" and game.player.attack_time == 0.0 and game.combat.struggle_presses == 0 and victim.knockdown_time >= 2.5 and victim.stun_time >= 3.5 and game.combat.prompt().contains("Disputa vencida"), "winning struggle clears pose and preserves longer stun")
	check(sound_is("push_contact") and burst_visible(), "winning struggle confirms knockdown contact")
	check(is_equal_approx(game.combat.effort_remaining, 0.6), "winning struggle starts full effort recovery")
	game.combat.reset()
	game.session.stamina = 100.0
	victim.knockdown_time = 0.0
	victim.alert_state = "idle"
	game.combat.contextual()
	game.combat.interrupt()
	game.enemies.erase(victim)
	game.combat.tick(0.1)
	check(game.combat.mode == "idle" and game.combat.action_target == null and game.combat.prompt().contains("alvo indisponível"), "removed struggle target releases player immediately")
	game.enemies.append(victim)
	game.combat.reset()
	game.session.stamina = 100.0
	victim.alert_state = "idle"
	game.combat.contextual()
	game.combat.interrupt()
	game.combat.tick(3.1)
	check(game.combat.mode == "idle" and game.combat.melee_cooldown == 1.5 and game.combat.prompt().contains("Disputa perdida"), "timeout retains recovery penalty and reports loss")
	check(not sound_is("push_contact") and not burst_visible(), "lost struggle has no success cue")
	check(is_equal_approx(game.combat.effort_remaining, 1.5) and game.combat.provisions_blocked(), "lost struggle blocks vigor recovery for existing balance penalty")
	game.combat.magazine = 4
	game.player.aim_direction = Vector3.LEFT
	game.combat.shoot()
	check(game.combat.magazine == 3 and is_equal_approx(game.combat.effort_remaining, 1.5), "allowed firearm shot cannot shorten struggle recovery")
	game.combat.tick(0.7)
	check(game.combat.provisions_blocked() and is_equal_approx(game.combat.effort_remaining, 0.8), "struggle penalty survives shot recovery")
	game.combat.tick(0.81)
	check(not game.combat.provisions_blocked(), "struggle penalty expires normally")
	game.player.aim_direction = Vector3.RIGHT
	game.combat.reset()
	game.session.stamina = 100.0
	victim.knock_down(3.5)
	game.combat.contextual()
	game.combat.tick(1.1)
	check(not victim.active and game.combat.prompt().contains("Finalização") and game.combat.prompt().contains("Abate") and game.session.weapon_durability("melee") == 92.0 and game.last_noise_radius == 1.8, "confirmed finish reports kill with unchanged wear and noise")
	check(game.combat.melee_weapon_id.is_empty() and game.combat.action_target == null and game.player.attack_time == 0.0, "completed execution releases action binding and pose")
	check(sound_is("execution_finish") and burst_visible(), "confirmed finish plays contact sound")
	check(is_equal_approx(game.combat.effort_remaining, 0.6) and game.combat.provisions_blocked(), "finish starts full effort recovery after completion")
	game.combat.tick(0.59)
	check(game.combat.provisions_blocked(), "finish recovery remains until full interval")
	game.combat.tick(0.02)
	check(not game.combat.provisions_blocked(), "finish recovery releases provisions normally")
	game.combat.reset()
	game.session.stamina = 100.0
	victim = enemy(Vector3(1, 0, 0))
	victim.aim_direction = Vector3.RIGHT
	game.combat.contextual()
	game.combat.tick(1.2)
	check(not victim.active and game.combat.prompt().contains("Execução furtiva") and game.last_noise_radius == 1.8, "confirmed stealth reports distinct quiet kill")
	check(sound_is("execution_finish") and burst_visible() and game.combat.impact_fx.material_override.albedo_color.g > game.combat.impact_fx.material_override.albedo_color.r, "stealth finish has distinct visual confirmation")
	check(is_equal_approx(game.combat.effort_remaining, 0.6), "stealth completion starts full effort recovery")
	game.combat.reset()
	integration_guard_checks()

func integration_guard_checks() -> void:
	game.session = SessionFixture.new()
	game.player.stun_time = 0.0
	game.player.aim_direction = Vector3.RIGHT
	game.player.network_input = {}
	var victim = enemy(Vector3(1, 0, 0))
	game.combat.attack_pressed()
	game.map_open = true
	game.combat.tick(0.2)
	check(victim.health == victim.max_health and game.combat.swing_remaining == 0.0 and game.session.weapon_durability("melee") == 100.0, "panel opening cancels pending melee before contact")
	game.map_open = false
	game.combat.reset()
	game.combat.magazine = 0
	game.combat.reload()
	game.player.stun_time = 0.3
	game.combat.tick(3.0)
	check(game.combat.reload_remaining == 0.0 and game.combat.magazine == 0 and game.session.inventory.ammo == 12, "stun cancels pending reload before ammo transfer")
	game.player.stun_time = 0.0
	game.combat.reset()
	game.combat.dodge()
	game.map_open = true
	check(not game.combat.receive_attack(victim, 12), "blocked owner cannot avoid attack before next combat tick")
	game.combat.tick(0.01)
	check(game.combat.dodge_remaining == 0.0, "blocked owner loses pending dodge")
	game.map_open = false
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills.combat_heavy = true
	game.combat.attack_pressed()
	game.authoritative = false
	game.combat.attack_released()
	check(game.combat.mode == "charge" and game.combat.swing_remaining == 0.0, "replica release cannot mutate authoritative charge state")
	game.authoritative = true
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.paused = true
	game.combat.tick(1.0)
	check(game.combat.mode == "charge" and game.combat.charge_elapsed == 0.0, "global pause freezes charge rather than cancelling it")
	game.paused = false
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {}
	victim.knock_down(3.5)
	game.combat.contextual()
	var second := WorldFixture.new()
	game.add_child(second)
	second.enemies = game.enemies
	second.player = load("res://codigo/jogador/campaign_actor.gd").new()
	second.add_child(second.player)
	second.player.set_physics_process(false)
	second.player.position = Vector3(-0.1, 0, 0)
	second.player.aim_direction = Vector3.RIGHT
	second.combat = load("res://codigo/combate/campaign_combat.gd").new()
	second.combat.world = second
	second.add_child(second.combat)
	second.combat.contextual()
	check(game.combat.mode == "finish" and second.combat.mode == "finish", "two authoritative owners can begin independent actions on shared target")
	game.combat.tick(1.1)
	second.combat.tick(1.1)
	check(not victim.active and game.session.weapon_durability("melee") == 92.0 and second.session.weapon_durability("melee") == 100.0 and second.combat.mode == "idle", "shared target death cancels second execution without duplicate wear")
	check(game.last_noise_radius == 1.8 and second.last_noise_radius == 0.0, "only the completing survivor emits execution noise on shared victim")
	check(second.combat.feedback_text.contains("alvo indisponível") and second.player.attack_time == 0.0 and second.combat.effort_remaining >= 0.6, "second survivor reports unavailable victim and retains committed effort recovery")
	second.combat.magazine = 0
	second.combat.reload()
	second.combat.tick(3.0)
	check(second.combat.magazine == 4 and second.session.inventory.ammo == 8 and game.combat.magazine == 0 and game.session.inventory.ammo == 12, "independent combat owners never transfer another survivor's ammunition")
	second.combat.reset()
	second.queue_free()
	game.combat.reset()
	stamina_balance_checks()

func stamina_balance_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.session.skills = {"combat_heavy": true}
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	check(game.combat.mode == "charge" and is_equal_approx(game.session.stamina, 72.0), "heavy preparation reserves full real session cost")
	game.combat.tick(0.3)
	game.combat.attack_released()
	check(game.combat.swing_kind == "normal" and is_equal_approx(game.session.stamina, 88.0), "quick release with heavy skill pays only normal cost")
	game.combat.attack_released()
	check(is_equal_approx(game.session.stamina, 88.0), "duplicate release cannot refund twice")
	game.combat.tick(0.4)
	check(game.combat.provisions_blocked(), "quick release starts full effort recovery at release")
	game.combat.tick(0.21)
	check(not game.combat.provisions_blocked(), "effort recovery ends after normal interval")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.attack_released()
	check(game.combat.swing_kind == "heavy" and is_equal_approx(game.session.stamina, 72.0), "full charge retains heavy cost")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.interrupt()
	game.combat.attack_released()
	check(is_equal_approx(game.session.stamina, 72.0) and game.combat.mode == "idle", "interrupted charge forfeits reservation without later refund")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(1.0)
	game.map_open = true
	game.combat.attack_released()
	game.map_open = false
	check(game.combat.mode == "idle" and is_equal_approx(game.session.stamina, 72.0) and is_equal_approx(game.combat.effort_remaining, 0.6), "invalid release after long charge preserves cost and starts recovery")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.effort_remaining = 1.2
	game.combat.push()
	check(is_equal_approx(game.combat.effort_remaining, 1.2) and is_equal_approx(game.session.stamina, 82.0), "paid action never reduces a longer effort penalty")
	game.combat.reset()
	game.session.stamina = 15.0
	game.combat.attack_pressed()
	check(game.combat.swing_pending and game.combat.swing_kind == "normal" and is_equal_approx(game.session.stamina, 3.0), "low vigor still allows affordable normal attack")
	game.combat.reset()
	game.session.stamina = 5.0
	game.combat.attack_pressed()
	check(not game.combat.swing_pending and game.combat.mode == "idle" and is_equal_approx(game.session.stamina, 5.0), "insufficient normal vigor rejects attack without spending")
	game.combat.reset()
	game.session.skills.survival_effort = true
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.attack_released()
	check(is_equal_approx(game.session.stamina, 90.4), "survival effort perk applies to settled light cost")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.session.infection = 80.0
	game.session.stamina = 10.0
	game.combat.attack_released()
	check(is_equal_approx(game.session.stamina, game.session.stamina_limit()), "refund respects reduced stamina limit")
	game.combat.reset()
	target_priority_checks()

func target_priority_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = SessionFixture.new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	var aimed = enemy(Vector3(1.1, 0, 0))
	var side = enemy(Vector3(0.4, 0, 0.8))
	check(game.combat._target() == aimed, "aim alignment outweighs a slightly nearer peripheral target")
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(aimed.health == aimed.max_health - 25 and side.health == side.max_health, "normal impact hits aimed enemy instead of peripheral enemy")
	game.combat.reset()
	game.session.stamina = 100.0
	aimed.position = Vector3(1.1, 0, 0)
	game.combat.push()
	check(aimed.knockdown_time > 0.0 and side.knockdown_time == 0.0, "push follows same aimed target priority")
	game.combat.reset()
	game.session.stamina = 100.0
	aimed.position = Vector3(1.1, 0, 0)
	check(game.combat.prompt().contains("Finalizar"), "context prompt follows aimed downed target")
	game.combat.contextual()
	check(game.combat.mode == "finish" and game.combat.action_target == aimed, "contextual finish selects aimed downed enemy")
	game.combat.reset()
	aimed.knockdown_time = 0.0
	aimed.position = Vector3(1.46, 0, 0)
	check(game.combat._target() == side, "aim priority never extends normal reach")
	aimed.position = Vector3(0.4, 1.0, 0)
	check(game.combat._target() == side, "aim priority rejects vertical separation")
	aimed.position = Vector3(-0.5, 0, 0)
	check(game.combat._target() == side, "aim priority rejects targets behind player")
	check(game.combat._target(1.45, false) == aimed, "distance-only targeting includes a nearer enemy behind the player")
	aimed.position = Vector3(-0.05, 0, 0)
	check(game.combat._target() == aimed, "point-blank target keeps priority regardless of facing")
	aimed.position = Vector3(1.1, 0, 0)
	check(game.combat._target(1.45, false) == side, "distance-only selection retains nearest target")
	side.position = Vector3(1.1, 0, 0)
	var tied = game.combat._target()
	game.enemies.reverse()
	check(game.combat._target() == tied, "equal target scores are stable when enemy list order changes")
	game.enemies.erase(tied)
	check(game.combat._target() != tied and is_instance_valid(game.combat._target()), "removed target cannot be selected")
	game.combat.reset()
	action_prompt_checks()

func action_prompt_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": false}
	var victim = enemy(Vector3(1.0, 0, 0))
	victim.knockdown_time = 3.0
	var weapon: Dictionary = game.session.weapons.melee.duplicate(true)
	game.session.weapons.melee = {}
	check(game.combat.prompt().contains("sem arma corpo a corpo") and not game.combat.prompt().contains("[Espaço/E]"), "downed target does not advertise finish without melee weapon")
	game.session.weapons.melee = weapon
	game.session.stamina = 15.0
	check(game.combat.prompt().contains("sem vigor") and not game.combat.prompt().contains("[Espaço/E]"), "finish uses execution cost instead of light attack cost")
	game.combat.contextual()
	check(game.combat.mode == "idle" and is_equal_approx(game.session.stamina, 15.0) and game.combat.feedback_text.contains("Sem vigor"), "rejected execution reports reason without spending vigor")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.melee_cooldown = 0.2
	check(game.combat.prompt().contains("recuperando golpe") and not game.combat.prompt().contains("[Espaço/E]"), "finish waits for melee recovery")
	game.combat.tick(0.21)
	check(game.combat.prompt().contains("[Espaço/E] Finalizar"), "finish hint returns when recovery ends")
	game.map_open = true
	check(game.combat.prompt().contains("controles bloqueados") and not game.combat.prompt().contains("[Espaço/E]"), "blocked controls suppress finish shortcut")
	game.map_open = false
	victim.knockdown_time = 0.0
	victim.aim_direction = Vector3.RIGHT
	victim.alert_state = "idle"
	game.player.network_input = {"crouch": true}
	check(game.combat.prompt().contains("[E] Executar furtivamente"), "eligible stealth target advertises contextual action")
	victim.alert_state = "chase"
	check(not game.combat.prompt().contains("[E] Executar furtivamente"), "alerted target cannot advertise stealth")
	victim.alert_state = "idle"
	victim.aim_direction = Vector3.LEFT
	check(not game.combat.prompt().contains("[E] Executar furtivamente"), "front-facing target cannot advertise stealth")
	victim.aim_direction = Vector3.RIGHT
	game.combat.contextual()
	check(game.combat.mode == "stealth" and game.combat.action_target == victim, "stealth hint and actual input share eligibility")
	game.combat.reset()
	game.player.network_input = {"crouch": false}
	game.combat.counter_target = victim
	game.combat.counter_remaining = 0.4
	game.session.stamina = 5.0
	check(game.combat.prompt().contains("sem vigor") and not game.combat.prompt().contains("[Espaço] Contra-atacar"), "counter hint requires light attack vigor")
	game.combat.reset()
	victim.position = Vector3(20, 0, 0)
	game.combat.magazine = 4
	check((game.combat.prompt().contains("Golpe/Esquiva • sem vigor") or (game.combat.prompt().contains("Golpe • sem vigor") and game.combat.prompt().contains("Esquiva • sem vigor"))) and game.combat.prompt().contains("Carregador cheio"), "idle hints report low vigor and full magazine")
	game.session.stamina = 100.0
	game.combat.magazine = 2
	game.session.inventory.ammo = 0
	check(game.combat.prompt().contains("[Espaço] Golpear") and game.combat.prompt().contains("[Q] Esquiva") and game.combat.prompt().contains("Sem munição de reserva"), "idle hints restore affordable actions and explain empty reserve")
	game.session.inventory.ammo = 3
	check(game.combat.prompt().contains("[R] Recarregar"), "reload hint returns when reserve is available")
	game.combat.reset()
	timer_partition_checks()

func timer_partition_checks() -> void:
	game.session = SessionFixture.new()
	game.combat.reset()
	game.player.aim_direction = Vector3.RIGHT
	game.session.skills.combat_heavy = true
	game.combat.attack_pressed()
	for i in range(23):
		game.combat.tick(1.0 / 60.0)
	check(not game.combat.prompt().contains("golpe pesado pronto"), "charge is not ready one 60Hz tick early")
	game.combat.tick(1.0 / 60.0)
	check(game.combat.prompt().contains("golpe pesado pronto"), "24 ticks at 60Hz reach heavy readiness")
	game.combat.attack_released()
	check(game.combat.swing_kind == "heavy" and is_equal_approx(game.session.stamina, 76.0), "partitioned heavy charge settles at full heavy cost")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.399)
	game.combat.attack_released()
	check(game.combat.swing_kind == "normal" and is_equal_approx(game.session.stamina, 90.0), "meaningfully early release remains a light attack")
	game.combat.reset()
	game.combat.magazine = 0
	game.combat.reload()
	for i in range(131):
		game.combat.tick(1.0 / 60.0)
	check(game.combat.magazine == 0 and game.session.inventory.ammo == 12, "partitioned reload never transfers early")
	game.combat.tick(1.0 / 60.0)
	check(game.combat.reload_remaining == 0.0 and game.combat.magazine == 4 and game.session.inventory.ammo == 8, "132 ticks at 60Hz complete reload exactly once")
	game.combat.tick(1.0 / 60.0)
	check(game.session.inventory.ammo == 8, "next tick cannot duplicate reload transfer")
	game.combat.reset()
	game.combat.shoot()
	for i in range(24):
		game.combat.tick(1.0 / 60.0)
	check(game.combat.shot_cooldown == 0.0, "24 ticks at 60Hz expire firearm cooldown")
	game.combat.shoot()
	check(game.combat.magazine == 2, "next shot accepted at exact cadence boundary")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.push()
	for i in range(33):
		game.combat.tick(1.0 / 60.0)
	check(game.combat.melee_cooldown == 0.0, "33 ticks at 60Hz expire push cooldown")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.push()
	for i in range(6):
		game.combat.tick(0.1)
	check(game.combat.effort_remaining == 0.0 and not game.combat.provisions_blocked(), "six 100ms ticks release effort recovery exactly")
	game.combat.reset()
	game.session.stamina = 100.0
	var target = enemy(Vector3.RIGHT)
	target.knockdown_time = 3.5
	game.combat.contextual()
	for i in range(9):
		game.combat.tick(0.1)
	check(target.active and game.combat.mode == "finish", "partitioned execution remains pending before duration")
	game.combat.tick(0.1)
	check(not target.active and game.combat.mode == "idle" and is_equal_approx(game.session.weapon_durability("melee"), 92.0), "ten 100ms ticks resolve execution once")
	game.combat.tick(0.1)
	check(is_equal_approx(game.session.weapon_durability("melee"), 92.0), "execution wear cannot repeat on next tick")
	game.combat.reset()
	fractional_wear_checks()

func fractional_wear_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.session.skills = {"workshop_1": true, "combat_wear": true}
	game.combat.reset()
	game.combat.magazine = 4
	game.session.weapons.firearm.durability = 16.6
	game.notice = ""
	game.combat.shoot()
	check(is_equal_approx(game.session.weapon_durability("firearm"), 15.0) and game.notice.contains("Arma de fogo perto"), "fractional wear warns at mathematical critical threshold")
	game.combat.tick(0.4)
	game.notice = ""
	game.combat.shoot()
	check(is_equal_approx(game.session.weapon_durability("firearm"), 13.4) and game.notice.is_empty(), "fractional threshold warning does not repeat")
	game.combat.reset()
	game.session.weapons.firearm.durability = 8.0
	game.combat.magazine = 4
	game.session.inventory.ammo = 6
	for i in range(4):
		game.combat.shoot()
		game.combat.tick(0.4)
	check(game.session.has_weapon("firearm") and is_equal_approx(game.session.weapon_durability("firearm"), 1.6), "four conserved shots leave one usable shot")
	game.combat.reload()
	game.combat.tick(game.session.reload_duration())
	game.combat.shoot()
	check(not game.session.has_weapon("firearm") and game.combat.magazine == 0 and game.session.inventory.ammo == 2, "fifth conserved shot destroys firearm and discards loaded rounds")
	check(game.notice.contains("Arma de fogo destruída"), "fractional destruction emits correct notice")
	game.combat.tick(0.4)
	game.combat.shoot()
	check(game.combat.magazine == 0 and game.session.inventory.ammo == 2, "rounding residue cannot grant sixth shot")
	game.session.replace_weapon("firearm")
	check(game.session.weapon_durability("firearm") == 100.0 and game.combat.magazine == 0, "replacement starts intact without inheriting destroyed magazine")
	game.combat.reset()
	game.session.weapons.melee.durability = 8.0
	for i in range(4):
		game.session.stamina = 100.0
		game.combat.attack_pressed()
		game.combat.tick(0.6)
	check(game.session.has_weapon("melee") and is_equal_approx(game.session.weapon_durability("melee"), 1.6), "combined conservation skills apply to normal melee")
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.6)
	check(not game.session.has_weapon("melee") and game.notice.contains("Arma corpo a corpo destruída"), "fifth conserved light swing destroys melee weapon without residue")
	game.session.replace_weapon("melee")
	game.session.weapons.melee.durability = 1.601
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.6)
	check(game.session.has_weapon("melee") and is_equal_approx(game.session.weapon_durability("melee"), 0.001), "genuine positive durability survives fractional wear")
	game.combat.reset()
	crowd_context_checks()

func crowd_context_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.network_input = {"crouch": false}
	var standing = enemy(Vector3(0.7, 0, 0))
	var downed = enemy(Vector3(1.1, 0, 0.35))
	downed.knockdown_time = 3.5
	check(game.combat._target() == standing, "crowd retains ordinary aimed target")
	check(game.combat.prompt().contains("[E] Finalizar") and not game.combat.prompt().contains("[Espaço/E]"), "crowd advertises contextual finish without misleading space shortcut")
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(standing.health == standing.max_health - 25 and downed.health == downed.max_health and game.combat.mode == "idle", "space still strikes aimed standing infected")
	game.combat.reset()
	game.session.stamina = 100.0
	standing.position = Vector3(0.7, 0, 0)
	standing.knockdown_time = 0.0
	game.combat.contextual()
	check(game.combat.mode == "finish" and game.combat.action_target == downed, "context input selects eligible downed enemy despite standing neighbor")
	game.combat.reset()
	game.session.stamina = 100.0
	standing.position = Vector3(20, 0, 0)
	check(game.combat.prompt().contains("[Espaço/E] Finalizar"), "both shortcuts return when aimed target is downed")
	var special = enemy(Vector3(0.65, 0, 0), "special")
	special.knockdown_time = 0.3
	game.combat.contextual()
	check(game.combat.mode == "finish" and game.combat.action_target == downed, "special cannot mask an eligible contextual target")
	game.combat.reset()
	game.session.stamina = 100.0
	downed.position = Vector3(1.46, 0, 0)
	game.combat.contextual()
	check(game.combat.mode == "idle" and not game.combat.prompt().contains("Finalizar"), "context selection does not extend reach")
	downed.position = Vector3(-0.8, 0, 0)
	game.combat.contextual()
	check(game.combat.mode == "idle" and not game.combat.prompt().contains("Finalizar"), "context selection rejects targets behind player")
	downed.position = Vector3(1.1, 0, 0.35)
	downed.knockdown_time = 0.0
	downed.aim_direction = Vector3.RIGHT
	downed.alert_state = "idle"
	standing.position = Vector3(0.7, 0, 0)
	standing.alert_state = "chase"
	game.player.network_input = {"crouch": true}
	check(game.combat.prompt().contains("[E] Executar furtivamente"), "alerted and special neighbors do not mask eligible stealth target")
	game.combat.contextual()
	check(game.combat.mode == "stealth" and game.combat.action_target == downed, "stealth context follows eligible target in crowd")
	game.combat.reset()
	game.session.stamina = 100.0
	downed.alert_state = "confirm"
	game.combat.contextual()
	check(game.combat.mode == "idle" and not game.combat.prompt().contains("[E] Executar furtivamente"), "no stealth action when every nearby target is ineligible")
	game.player.network_input = {}
	game.combat.reset()
	execution_state_checks()

func execution_state_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = SessionFixture.new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	var victim = enemy(Vector3.RIGHT)
	victim.aim_direction = Vector3.RIGHT
	game.combat.contextual()
	game.combat.tick(0.2)
	# The crouched survivor behind the victim is otherwise outside its field of view.
	victim.aim_direction = Vector3.LEFT
	game.damage_enemy(victim, 5)
	victim.aim_direction = Vector3.RIGHT
	check(victim.active and victim.alert_state == "chase" and is_equal_approx(victim.stun_time, 0.22), "external damage really alerts victim and overwrites execution stun")
	game.combat.tick(0.9)
	check(game.combat.mode == "struggle" and game.combat.action_target == victim and game.combat.action_remaining == 3.0, "alerted stealth victim starts full struggle even at kill boundary")
	check(victim.active and victim.health == victim.max_health - 5 and game.session.weapon_durability("melee") == 100.0 and not sound_is("execution_finish"), "alert interruption cannot award quiet kill or wear")
	check(game.last_noise_radius == 12.0 and game.player.attack_time == 3.0, "alert interruption uses existing struggle noise and pose")
	game.combat.tick(0.4)
	check(game.combat.mode == "struggle" and is_equal_approx(game.combat.action_remaining, 2.6), "alerted struggle timer is not restarted on next tick")
	game.combat.reset()
	game.session.stamina = 100.0
	victim.alert_state = "idle"
	game.combat.contextual()
	victim.alert_state = "confirm"
	game.combat.tick(0.1)
	check(game.combat.mode == "struggle" and game.combat.action_remaining == 3.0, "confirmation state also interrupts stealth")
	game.combat.reset()
	game.session.stamina = 100.0
	game.player.network_input = {"crouch": false}
	victim.knockdown_time = 0.1
	game.combat.contextual()
	game.combat.tick(0.2)
	game.damage_enemy(victim, 5)
	victim.knockdown_time = 0.0
	victim.attack_pending = true
	victim.attack_time = 0.3
	game.combat.tick(0.1)
	check(game.combat.mode == "finish" and is_equal_approx(game.combat.action_remaining, 0.7) and is_equal_approx(victim.stun_time, 0.7), "committed finish retains remaining stun after external damage and natural knockdown expiry")
	check(not victim.attack_pending and victim.attack_time == 0.0, "pending finish prevents victim attack windup")
	victim.stun_time = 2.0
	game.combat.tick(0.1)
	check(victim.stun_time == 2.0, "execution never shortens longer external stun")
	game.combat.tick(0.6)
	check(not victim.active and game.combat.mode == "idle" and game.session.weapon_durability("melee") == 92.0 and game.last_noise_radius == 1.8, "committed finish completes once with existing wear and noise")
	game.combat.reset()
	game.session.stamina = 100.0
	victim = enemy(Vector3.RIGHT)
	victim.aim_direction = Vector3.RIGHT
	game.player.network_input = {"crouch": true}
	game.combat.contextual()
	victim.infected_type = "special"
	game.combat.tick(0.1)
	check(game.combat.mode == "idle" and game.combat.action_target == null and victim.active and game.session.weapon_durability("melee") == 92.0, "ineligible special state cancels pending execution without struggle or wear")
	game.player.network_input = {}
	game.combat.reset()
	repeated_dodge_checks()

func repeated_dodge_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.session.skills = {"combat_counter": true}
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	var first = enemy(Vector3(1.2, 0, 0.3))
	var second = enemy(Vector3(0.9, 0, 0))
	game.combat.dodge()
	game.combat.receive_attack(first, 12)
	game.combat.tick(0.31)
	var old_window: float = game.combat.counter_remaining
	check(old_window > 0.0 and game.combat.counter_target == first, "first dodge still owns a live counter after recovery")
	game.session.stamina = 0.0
	game.combat.dodge()
	check(game.combat.counter_target == first and game.combat.counter_remaining == old_window and game.combat.dodge_remaining == 0.0, "unaffordable dodge preserves prior counter opportunity")
	game.session.stamina = 100.0
	game.combat.dodge()
	check(game.combat.dodge_remaining > 0.0 and game.combat.counter_remaining == 0.0 and game.combat.counter_target == null, "accepted second dodge discards previous counter opportunity")
	check(game.combat.prompt().contains("Esquivando"), "new dodge does not advertise inherited perfect confirmation")
	game.combat.receive_attack(second, 12)
	check(game.combat.counter_target == second and is_equal_approx(game.combat.counter_remaining, game.session.counter_window_duration()), "second dodge earns fresh counter for its own attacker")
	game.combat.tick(0.31)
	game.combat.attack_pressed()
	check(game.combat.swing_kind == "counter" and game.combat.swing_target == second, "committed counter follows new dodge attacker")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.dodge()
	game.enemies.erase(first)
	check(game.combat.receive_attack(first, 12) and sound_is("dodge_evade") and game.combat.counter_target == null, "ineligible incoming attacker confirms ordinary avoidance only")
	game.combat.tick(0.04)
	var ordinary_feedback: float = game.combat.feedback_remaining
	game.combat.receive_attack(first, 12)
	check(is_equal_approx(game.combat.feedback_remaining, ordinary_feedback), "repeat ordinary avoidance does not refresh feedback")
	game.combat.receive_attack(second, 12)
	check(game.combat.counter_target == second and sound_is("dodge_perfect") and is_equal_approx(game.combat.impact_fx_size, 0.44), "first eligible perfect counter upgrades earlier ordinary cue")
	check(game.combat.feedback_text.is_empty(), "perfect confirmation clears earlier ordinary feedback")
	game.combat._process(0.03)
	var perfect_fx: float = game.combat.impact_fx_remaining
	game.combat.tick(0.15)
	game.combat.receive_attack(first, 12)
	check(game.combat.feedback_text.is_empty() and sound_is("dodge_perfect") and is_equal_approx(game.combat.impact_fx_remaining, perfect_fx), "late crowd attack cannot downgrade or replay perfect confirmation")
	game.enemies.append(first)
	game.combat.reset()
	dodge_aim_checks()

func dodge_aim_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	game.combat.reset()
	game.player.network_input = {}
	game.player.crouching = false
	game.combat.magazine = 4
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.aim_direction = Vector3.RIGHT
	game.combat.tick(0.016)
	game.session.stamina = 0.0
	game.combat.dodge()
	check(is_equal_approx(game.combat.spread, 0.025) and game.combat.dodge_remaining == 0.0, "rejected dodge does not disturb settled aim")
	game.session.stamina = 100.0
	game.combat.dodge()
	check(is_equal_approx(game.combat.spread, 0.4275), "accepted dodge immediately applies rapid motion floor before actor movement")
	game.combat.shoot()
	check(game.combat.magazine == 4 and is_equal_approx(game.combat.spread, 0.4275), "dodge blocks shot without extra recoil")
	game.combat.tick(0.14)
	check(is_equal_approx(game.combat.spread, 0.4275), "stationary collision during dodge cannot settle aim")
	game.paused = true
	game.combat.tick(0.5)
	check(is_equal_approx(game.combat.spread, 0.4275) and is_equal_approx(game.combat.dodge_remaining, 0.14), "pause preserves dodge dispersion and duration")
	game.paused = false
	game.combat.tick(0.14)
	check(game.combat.dodge_remaining == 0.0 and is_equal_approx(game.combat.spread, 0.4275), "aim remains unsettled at exact dodge expiry")
	game.combat.tick(0.1)
	var split_spread: float = game.combat.spread
	check(is_equal_approx(split_spread, 0.3975) and game.combat.prompt().contains("Mira muito instável"), "aim recovers gradually after dodge")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.dodge()
	game.combat.tick(0.38)
	check(is_equal_approx(game.combat.spread, split_spread), "combined tick recovers only time after dodge expiry")
	game.combat.shoot()
	check(game.combat.magazine == 3 and is_equal_approx(game.combat.spread, split_spread + 0.18), "first post-dodge shot retains residual dispersion and recoil")
	game.combat.reset()
	game.session.skills = {"combat_move": true, "combat_still": true, "combat_recover": true}
	game.session.stamina = 100.0
	game.combat.dodge()
	check(is_equal_approx(game.combat.spread, 0.4275), "stationary and walking perks do not bypass rapid motion floor")
	game.combat.tick(0.38)
	check(is_equal_approx(game.combat.spread, 0.3795), "stability recovery perk applies after dodge")
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	game.player._player_motion()
	game.player.velocity = Vector3.RIGHT * 0.5
	game.combat.tick(2.0)
	check(is_equal_approx(game.combat.spread, 0.0605625), "crouched movement settles to reduced walking skill floor")
	game.player.velocity = Vector3.ZERO
	game.combat.tick(1.0)
	check(is_equal_approx(game.combat.spread, 0.0103125), "stationary crouch reduces stationary skill floor")
	game.player.network_input = {}
	game.player._player_motion()
	game.combat.reset()
	reload_interrupt_checks()

func reload_interrupt_checks() -> void:
	game.session = SessionFixture.new()
	game.combat.reset()
	game.combat.magazine = 1
	game.player.health = 100
	game.player.stun_time = 0.0
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.combat.reload()
	game.combat.tick(2.1)
	var damage_count: int = game.damages
	game.player.take_damage(5)
	check(game.damages == damage_count + 1 and game.session.health == 95.0 and game.player.stun_time > 0.0, "actual damage callback interrupts reload once")
	check(game.combat.reload_remaining == 0.0 and game.combat.reload_weapon_id.is_empty() and game.combat.magazine == 1 and game.session.inventory.ammo == 12, "near complete reload cancellation preserves all rounds")
	check(game.combat.prompt().contains("Recarga cancelada") and game.combat.feedback_remaining == 0.75, "duplicate damage interruption preserves cancellation notice")
	check(not sound_is("reload_open", "ReloadHandlingAudio") and not sound_is("reload_click", "ReloadHandlingAudio") and not is_instance_valid(game.combat.firearm_pose_sprite), "cancellation releases reload audio and pose without completion cue")
	check(is_equal_approx(game.combat.effort_remaining, 0.6) and game.combat.provisions_blocked(), "interrupted reload starts effort recovery")
	game.combat.tick(0.1)
	var recovery: float = game.combat.effort_remaining
	var feedback: float = game.combat.feedback_remaining
	game.combat.interrupt()
	check(is_equal_approx(recovery, 0.5) and is_equal_approx(game.combat.effort_remaining, recovery) and is_equal_approx(game.combat.feedback_remaining, feedback) and game.combat.prompt().contains("Recarga cancelada"), "repeated interruption neither restarts recovery nor clears notice")
	game.combat.reload()
	game.combat.shoot()
	check(game.combat.reload_remaining == 0.0 and game.combat.magazine == 1, "damage stun still blocks firearm inputs")
	game.player.stun_time = 0.0
	game.combat.tick(0.5)
	check(not game.combat.provisions_blocked() and game.combat.effort_remaining == 0.0, "cancelled reload recovery expires normally")
	game.combat.reload()
	check(game.combat.reload_remaining == 2.2 and game.combat.feedback_text.is_empty(), "retry begins fresh reload and clears cancellation")
	game.combat.tick(2.2)
	check(game.combat.magazine == 4 and game.session.inventory.ammo == 9 and sound_is("reload_click", "ReloadHandlingAudio"), "retry completes only once with actual rounds")
	game.combat.reset()
	game.combat.magazine = 1
	game.combat.reload()
	game.combat.effort_remaining = 1.5
	game.session.weapons.firearm.id = "replacement"
	game.combat.tick(0.1)
	check(game.combat.reload_remaining == 0.0 and game.combat.magazine == 1 and game.session.inventory.ammo == 9 and game.combat.prompt().contains("arma alterada"), "weapon replacement uses shared cancellation without transfer")
	check(is_equal_approx(game.combat.effort_remaining, 1.4), "cancellation never shortens longer recovery")
	game.combat.reset()
	game.combat.reload()
	game.map_open = true
	game.combat.tick(0.1)
	check(game.combat.reload_remaining == 0.0 and game.combat.prompt().contains("Recarga cancelada") and is_equal_approx(game.combat.effort_remaining, 0.6), "blocked controls cancel reload with feedback and recovery")
	game.map_open = false
	game.combat.reset()
	game.player.health = 100
	game.player.stun_time = 0.0
	swing_interrupt_checks()

func swing_interrupt_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.session = SessionFixture.new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	var victim = enemy(Vector3.RIGHT, "runner")
	game.combat.attack_pressed()
	game.combat.tick(0.1)
	game.player.take_damage(5)
	check(game.combat.feedback_text == "Golpe leve • Interrompido" and game.combat.feedback_remaining == 0.75, "damage before contact reports interrupted light swing")
	check(not game.combat.swing_pending and game.combat.swing_remaining == 0.0 and victim.health == victim.max_health and game.session.weapon_durability("melee") == 100.0 and game.session.stamina == 90.0, "interrupted light swing spends committed stamina without damage or wear")
	game.combat.tick(0.1)
	var notice_time: float = game.combat.feedback_remaining
	game.combat.interrupt()
	check(is_equal_approx(notice_time, 0.65) and game.combat.feedback_remaining == notice_time and game.combat.feedback_text.contains("Interrompido"), "duplicate swing interruption preserves notice lifetime")
	game.player.stun_time = 0.0
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	var resolved_health: int = victim.health
	var resolved_wear: float = game.session.weapon_durability("melee")
	check(game.combat.swing_remaining > 0.0 and not game.combat.swing_pending and game.combat.feedback_text.contains("Acerto"), "contact resolves before follow-through ends")
	game.player.take_damage(5)
	check(game.combat.feedback_text == "Golpe leve • Acerto" and game.combat.feedback_remaining == 0.75 and game.combat.swing_remaining == 0.0, "damage after contact preserves confirmed hit")
	game.combat.tick(0.4)
	check(victim.health == resolved_health and game.session.weapon_durability("melee") == resolved_wear and is_equal_approx(game.combat.feedback_remaining, 0.35), "interrupted follow-through cannot repeat damage or wear")
	game.player.stun_time = 0.0
	game.combat.reset()
	victim.position = Vector3(20, 0, 0)
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	game.combat.interrupt()
	check(game.combat.feedback_text == "Golpe leve • Errou", "resolved miss remains a miss when follow-through is interrupted")
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills.combat_heavy = true
	game.combat.attack_pressed()
	game.combat.tick(0.5)
	game.session.weapons.melee.id = "replacement"
	game.combat.attack_released()
	check(game.combat.feedback_text == "Golpe em preparação • Arma alterada" and game.combat.mode == "idle" and game.session.stamina == 76.0, "weapon swap during charge reports cancellation without refund")
	game.combat.reset()
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.4)
	game.combat.attack_released()
	game.combat.interrupt()
	check(game.combat.feedback_text == "Golpe pesado • Interrompido" and game.combat.prompt().contains("Recuperando golpe pesado") and game.combat.heavy_recovery, "heavy cancellation preserves committed recovery and reports interruption")
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {"combat_counter": true}
	victim.position = Vector3.RIGHT
	victim.knockdown_time = 0.0
	game.combat.dodge()
	game.combat.receive_attack(victim, 12)
	game.combat.tick(0.31)
	game.combat.attack_pressed()
	check(game.combat.swing_kind == "counter" and game.combat.swing_pending, "counter windup committed for interruption scenario")
	game.combat.interrupt()
	check(game.combat.feedback_text == "Contra-ataque • Interrompido" and game.combat.counter_remaining == 0.0 and game.combat.swing_target == null, "interrupted counter cannot reuse consumed window")
	game.combat.reset()
	game.player.health = 100
	game.player.stun_time = 0.0

func _open_counter_for(attacker: CharacterBody3D) -> void:
	game.session = SessionFixture.new()
	game.session.skills = {"combat_counter": true}
	game.combat.reset()
	game.combat.magazine = 4
	game.player.aim_direction = Vector3.RIGHT
	attacker.knockdown_time = 0.0
	attacker.alert_state = "idle"
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.31)

func counter_commitment_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.player.position = Vector3.ZERO
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	game.player.network_input = {}
	var attacker = enemy(Vector3.RIGHT)
	await frames(2)
	_open_counter_for(attacker)
	var remaining: float = game.combat.counter_remaining
	check(remaining > 0.0 and game.combat.counter_target == attacker, "commitment scenario earns a live counter through actual dodge")
	game.combat.reload()
	check(game.combat.counter_target == attacker and game.combat.counter_remaining == remaining and game.combat.reload_remaining == 0.0, "full magazine reload attempt preserves counter")
	game.combat.magazine = 0
	game.combat.shoot()
	check(game.combat.counter_target == attacker and game.combat.counter_remaining == remaining and game.combat.magazine == 0, "empty trigger preserves counter")
	game.session.inventory.ammo = 0
	game.combat.reload()
	check(game.combat.counter_target == attacker and game.combat.counter_remaining == remaining and game.combat.reload_remaining == 0.0, "no reserve reload attempt preserves counter")
	game.session.stamina = 0.0
	game.combat.push()
	game.combat.attack_pressed()
	check(game.combat.counter_target == attacker and game.combat.counter_remaining == remaining and not game.combat.swing_pending, "unaffordable push and counter preserve opportunity")
	game.session.stamina = 100.0
	game.combat.contextual()
	check(game.combat.counter_target == attacker and game.combat.counter_remaining == remaining and game.combat.mode == "idle", "context input without eligible target preserves counter")
	game.combat.magazine = 4
	game.player.aim_direction = Vector3.LEFT
	game.combat.shoot()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.magazine == 3 and game.combat.prompt().contains("Disparo"), "committed shot discards counter and shows shot outcome")
	_open_counter_for(attacker)
	game.combat.magazine = 1
	game.combat.reload()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.reload_remaining == 2.2 and game.session.inventory.ammo == 12, "committed reload discards counter without early ammo transfer")
	game.combat.interrupt()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0, "cancelled reload cannot restore spent counter")
	_open_counter_for(attacker)
	game.player.aim_direction = Vector3.LEFT
	game.combat.push()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.prompt().contains("Empurrão") and game.session.stamina == 67.0, "committed push miss discards counter at normal cost")
	_open_counter_for(attacker)
	attacker.knockdown_time = 3.5
	game.session.stamina = 0.0
	game.combat.contextual()
	check(game.combat.counter_target == attacker and game.combat.counter_remaining > 0.0 and game.combat.mode == "idle", "unaffordable execution preserves counter")
	game.session.stamina = 100.0
	game.combat.contextual()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.mode == "finish" and game.combat.action_target == attacker, "committed execution consumes alternative counter opportunity")
	_open_counter_for(attacker)
	game.player.aim_direction = Vector3.LEFT
	game.combat.attack_pressed()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.swing_kind == "normal" and game.combat.swing_pending and game.combat.prompt().contains("preparando impacto"), "normal fallback swing discards unavailable counter and displays windup")
	_open_counter_for(attacker)
	game.session.skills.combat_heavy = true
	game.player.aim_direction = Vector3.LEFT
	game.combat.attack_pressed()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.mode == "charge" and game.session.stamina == 58.0, "committed charge consumes counter at existing heavy cost")
	_open_counter_for(attacker)
	game.combat.attack_pressed()
	check(game.combat.counter_target == null and game.combat.counter_remaining == 0.0 and game.combat.swing_kind == "counter" and game.combat.swing_target == attacker, "counter still transfers bound attacker into committed swing")
	game.combat.reset()

func directional_pose_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	game.combat.reset()
	game.player.position = Vector3.ZERO
	game.player.velocity = Vector3.ZERO
	game.player.stun_time = 0.0
	game.player.aim_at(Vector3.RIGHT)
	var right = enemy(Vector3.RIGHT, "runner")
	var left = enemy(Vector3.LEFT, "runner")
	await frames(2)
	var sprite: AnimatedSprite3D = game.player.sprite
	game.combat.attack_pressed()
	game.combat.tick(0.10)
	var initial_clip: StringName = sprite.animation
	var remaining: float = game.combat.swing_remaining
	# The actor's physics update can switch clips after the world combat tick.
	game.player.aim_at(Vector3.LEFT)
	game.player.animate_actor("attack", game.player.facing)
	check(sprite.animation != initial_clip and sprite.is_playing(), "actor direction update restarts a different directional clip")
	game.combat._process(0.016)
	check(sprite.frame == 1 and not sprite.is_playing() and sprite.frame_progress == 0.0, "presentation restores anticipation after directional clip restart")
	check(game.combat.swing_remaining == remaining and right.health == right.max_health and left.health == left.max_health, "presentation resync never advances windup or applies damage")
	game.combat.tick(0.09)
	check(left.health == left.max_health - 25 and right.health == right.max_health and sprite.frame == 2, "contact uses current aim and correct impact frame")
	game.player.aim_at(Vector3.RIGHT)
	game.player.animate_actor("attack", game.player.facing)
	game.combat._process(0.016)
	check(sprite.animation == initial_clip and sprite.frame == 2 and not sprite.is_playing(), "turning after contact restores impact frame without replay")
	game.combat.tick(0.10)
	game.player.aim_at(Vector3.LEFT)
	game.player.animate_actor("attack", game.player.facing)
	game.combat._process(0.016)
	check(sprite.frame == 4 and not sprite.is_playing() and left.health == left.max_health - 25 and right.health == right.max_health, "turning during follow-through preserves frame and single contact")
	game.paused = true
	remaining = game.combat.swing_remaining
	game.player.aim_at(Vector3.RIGHT)
	var paused_clip: StringName = sprite.animation
	game.combat._process(0.5)
	check(sprite.animation == paused_clip and sprite.frame == 4 and game.combat.swing_remaining == remaining, "paused presentation preserves committed pose and clock")
	game.paused = false
	game.combat._process(0.016)
	check(sprite.animation == initial_clip and sprite.frame == 4 and not sprite.is_playing(), "resuming presentation adopts current direction at same phase")
	game.combat.tick(0.10)
	check(sprite.is_playing() and not game.combat.melee_pose_owned, "finished swing releases pose after directional resync")
	game.combat.reset()
	game.session.skills.combat_heavy = true
	game.session.stamina = 100.0
	game.combat.attack_pressed()
	game.combat.tick(0.45)
	game.player.aim_at(Vector3.LEFT)
	game.player.animate_actor("attack", game.player.facing)
	game.combat._process(0.016)
	check(sprite.frame == 1 and not sprite.is_playing() and is_equal_approx(game.combat.charge_elapsed, 0.45), "held heavy charge restores raised frame without advancing charge")
	game.player.stun_time = 0.22
	game.player.animate_actor("hurt", game.player.facing)
	game.combat._process(0.016)
	check(str(sprite.animation).begins_with("hurt_") and not game.combat.melee_pose_owned and sprite.is_playing(), "hurt presentation overrides held attack pose before next combat tick")
	game.combat.tick(0.016)
	check(game.combat.mode == "idle" and not game.combat.melee_pose_owned, "next authoritative tick cancels interrupted charge")
	game.player.stun_time = 0.0
	game.combat.reset()

func firearm_sprite_lifecycle_checks() -> void:
	game.session = SessionFixture.new()
	game.combat.reset()
	game.combat.magazine = 4
	game.player.aim_at(Vector3.RIGHT)
	var sprite: AnimatedSprite3D = game.player.sprite
	var origin: Vector3 = sprite.position
	var body: Vector3 = game.player.position
	game.combat.shoot()
	game.combat.tick(0.03)
	var remaining: float = game.combat.shot_pose_remaining
	var offset: Vector3 = -Vector3.RIGHT * 0.085 * pow(remaining / 0.12, 2.0)
	game.player.aim_at(Vector3.LEFT)
	game.combat._process(0.016)
	check(sprite.position.is_equal_approx(origin + offset) and game.combat.shot_pose_remaining == remaining, "turning during recoil retains shot direction and simulation clock")
	var replacement: AnimatedSprite3D = sprite.duplicate() as AnimatedSprite3D
	var replacement_origin := Vector3(0.02, 0.72, -0.03)
	replacement.position = replacement_origin
	game.player.add_child(replacement)
	game.player.sprite = replacement
	game.combat._process(0.016)
	check(sprite.position.is_equal_approx(origin) and replacement.position.is_equal_approx(replacement_origin + offset), "render pass transfers recoil to replacement sprite at same phase")
	check(game.combat.magazine == 3 and game.player.position == body and game.combat.shot_pose_remaining == remaining, "sprite replacement never repeats shot or moves body")
	replacement.queue_free()
	game.combat._process(0.016)
	check(not is_instance_valid(game.combat.firearm_pose_sprite) and replacement.position.is_equal_approx(replacement_origin) and game.combat.shot_pose_remaining == remaining, "retiring sprite detaches without ending recoil")
	game.player.sprite = null
	await frames(2)
	game.combat.tick(0.03)
	check(is_equal_approx(game.combat.shot_pose_remaining, 0.06), "recoil clock advances while sprite is absent")
	game.player.sprite = sprite
	game.combat._process(0.016)
	check(sprite.position.is_equal_approx(origin - Vector3.RIGHT * 0.02125), "returning sprite resumes remaining recoil without restarting")
	game.combat.tick(0.06)
	check(sprite.position.is_equal_approx(origin) and game.combat.shot_pose_remaining == 0.0, "recoil finishes at original sprite position")
	game.combat.reset()
	game.combat.magazine = 1
	game.player.sprite = null
	game.combat.reload()
	game.combat._stop_sound()
	check(is_equal_approx(game.combat.reload_pose_duration, 2.2) and game.combat.is_processing(), "reload started without sprite retains presentation clock")
	game.combat.tick(1.1)
	game.player.sprite = sprite
	game.combat._process(0.016)
	check(sprite.position.is_equal_approx(origin - Vector3.UP * 0.065) and game.combat.magazine == 1 and game.session.inventory.ammo == 12, "sprite returns at reload midpoint without early ammo transfer")
	game.paused = true
	var held: Vector3 = sprite.position
	game.combat._process(0.5)
	game.combat.tick(0.5)
	check(sprite.position == held and is_equal_approx(game.combat.reload_remaining, 1.1), "pause freezes reacquired reload pose and progress")
	game.paused = false
	game.player.sprite = null
	game.combat._process(0.016)
	check(sprite.position.is_equal_approx(origin) and is_equal_approx(game.combat.reload_pose_duration, 2.2), "temporary sprite loss restores baseline without cancelling reload")
	game.combat.tick(1.1)
	check(game.combat.magazine == 4 and game.session.inventory.ammo == 9 and game.combat.reload_pose_duration == 0.0, "reload completes exactly once without sprite and clears presentation duration")
	game.player.sprite = sprite
	game.combat._process(0.016)
	check(sprite.position.is_equal_approx(origin) and not is_instance_valid(game.combat.firearm_pose_sprite), "completed reload cannot reacquire stale pose")
	game.combat.reset()

func melee_sprite_lifecycle_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	game.combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	var sprite: AnimatedSprite3D = game.player.sprite
	game.combat.attack_pressed()
	game.combat.tick(0.10)
	var remaining: float = game.combat.swing_remaining
	var replacement: AnimatedSprite3D = sprite.duplicate() as AnimatedSprite3D
	game.player.add_child(replacement)
	game.player.sprite = replacement
	game.combat._process(0.016)
	check(sprite.is_playing() and replacement.frame == 1 and not replacement.is_playing(), "replacement releases original melee sprite and holds current phase")
	check(game.combat.swing_remaining == remaining and victim.health == victim.max_health, "sprite handoff does not advance combat or deal damage")
	game.player.sprite = null
	game.combat._process(0.016)
	check(replacement.is_playing() and not game.combat.melee_pose_owned and game.combat.is_processing(), "missing melee sprite releases previous pose but keeps presentation pending")
	game.combat.tick(0.09)
	check(victim.health == victim.max_health - 25 and not game.combat.swing_pending, "contact resolves once even without a sprite")
	game.player.sprite = sprite
	game.combat._process(0.016)
	check(sprite.frame == 2 and not sprite.is_playing() and game.combat.melee_pose_owned, "returning melee sprite adopts resolved contact frame")
	game.combat.tick(0.10)
	game.player.sprite = replacement
	game.combat._process(0.016)
	check(sprite.is_playing() and replacement.frame == 4 and not replacement.is_playing() and victim.health == victim.max_health - 25, "follow-through transfers without repeating contact")
	replacement.queue_free()
	game.combat._process(0.016)
	check(replacement.is_playing() and not game.combat.melee_pose_owned, "queued melee sprite is released before deletion")
	game.player.sprite = null
	await frames(2)
	game.combat.tick(0.10)
	game.player.sprite = sprite
	game.combat._process(0.016)
	check(sprite.is_playing() and not game.combat.melee_pose_owned and game.combat.swing_remaining == 0.0, "finished swing cannot reacquire a stale pose")
	game.combat.reset()
	game.session.skills.combat_heavy = true
	game.session.stamina = 100.0
	game.player.sprite = null
	game.combat.attack_pressed()
	game.combat.tick(0.45)
	check(game.combat.mode == "charge" and game.combat.is_processing() and not game.combat.melee_pose_owned, "charge begun without sprite keeps visual request alive")
	game.player.sprite = sprite
	game.combat._process(0.016)
	check(sprite.frame == 1 and not sprite.is_playing() and is_equal_approx(game.combat.charge_elapsed, 0.45), "returning sprite restores charged pose without restarting charge")
	game.paused = true
	game.player.sprite = null
	game.authoritative = false
	game.combat._process(0.016)
	check(sprite.is_playing() and not game.combat.melee_pose_owned and not game.combat.is_processing(), "authority loss releases actual held sprite even if actor reference changes during pause")
	check(game.combat.mode == "charge" and is_equal_approx(game.combat.charge_elapsed, 0.45), "visual authority cleanup leaves committed gameplay state untouched")
	game.authoritative = true
	game.paused = false
	game.player.sprite = sprite
	game.combat.reset()

func combat_exit_checks() -> void:
	game.session = SessionFixture.new()
	game.combat.reset()
	game.player.aim_at(Vector3.RIGHT)
	var sprite: AnimatedSprite3D = game.player.sprite
	var combat = game.combat
	game.session.skills.combat_heavy = true
	combat.attack_pressed()
	combat.tick(0.45)
	combat._show_impact(Vector3.RIGHT, Color.WHITE, 0.3, 0.2)
	combat._show_shot_trail(Vector3.ZERO, Vector3.RIGHT)
	combat._play_sound(combat.SFX_LIGHT, Vector3.ZERO)
	check(not sprite.is_playing() and combat.impact_fx.visible and combat.shot_trail.visible and sound_is("melee_light"), "exit fixture holds pose burst trail and sound")
	game.paused = true
	game.remove_child(combat)
	check(sprite.is_playing() and not combat.melee_pose_owned, "removing combat node restores external actor pose without another frame")
	check(not combat.impact_fx.visible and combat.impact_fx_remaining == 0.0 and not combat.shot_trail.visible and combat.shot_trail_remaining == 0.0, "tree exit hides and clears active cosmetic meshes")
	check(combat.combat_audio.stream == null and not combat.combat_audio.playing and not combat.is_processing(), "tree exit releases sound resource and presentation processing")
	check(not combat._available() and combat.provisions_blocked(), "detached combat is unavailable even while owner remains in tree")
	game.paused = false
	combat.reset()
	game.add_child(combat)
	combat.magazine = 4
	combat.shoot()
	combat.tick(0.03)
	var origin: Vector3 = combat.firearm_pose_origin
	check(sprite.position != origin and combat.shot_pose_remaining > 0.0, "reattached combat can present a fresh recoil")
	game.remove_child(combat)
	check(sprite.position.is_equal_approx(origin) and combat.shot_pose_remaining == 0.0 and not is_instance_valid(combat.firearm_pose_sprite), "tree exit restores recoil origin immediately")
	combat.reset()
	game.add_child(combat)
	# A separate queued node must not act even before the engine frees it.
	var retiring = load("res://codigo/combate/campaign_combat.gd").new()
	retiring.world = game
	game.add_child(retiring)
	retiring.queue_free()
	var wear: float = game.session.weapon_durability("firearm")
	var stamina: float = game.session.stamina
	game.last_noise_radius = 0.0
	retiring.shoot()
	retiring.attack_pressed()
	check(retiring.magazine == 4 and game.session.weapon_durability("firearm") == wear and game.session.stamina == stamina and game.last_noise_radius == 0.0, "queued combat node rejects stale gameplay inputs")
	retiring._show_impact(Vector3.RIGHT, Color.WHITE, 0.3, 0.2)
	retiring._show_shot_trail(Vector3.ZERO, Vector3.RIGHT)
	retiring._play_sound(retiring.SFX_LIGHT, Vector3.ZERO)
	check(not is_instance_valid(retiring.impact_fx) and not is_instance_valid(retiring.shot_trail) and not is_instance_valid(retiring.combat_audio), "queued combat node cannot allocate new presentation effects")
	await frames(2)
	check(not is_instance_valid(retiring), "retiring combat node is freed normally")
	combat.reset()

func combat_reentry_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var actors: Node = game.player.get_parent()
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.magazine = 1
	combat.reload()
	combat.tick(2.1)
	game.paused = true
	actors.remove_child(game.player)
	actors.add_child(game.player)
	game.player.set_physics_process(false)
	check(combat.reload_remaining == 0.0 and combat.reload_weapon_id.is_empty() and combat.effort_remaining >= 0.6, "actor exit cancels reload immediately during pause")
	game.paused = false
	combat.tick(0.2)
	check(combat.magazine == 1 and game.session.inventory.ammo == 12, "reinserted actor cannot finish previous reload")
	combat.reset()
	game.session.skills.combat_heavy = true
	combat.attack_pressed()
	combat.tick(0.45)
	var stamina: float = game.session.stamina
	combat.attack_released()
	combat.tick(0.1)
	var recovery: float = combat.melee_cooldown
	var wear: float = game.session.weapon_durability("melee")
	game.remove_child(combat)
	game.add_child(combat)
	check(not combat.swing_pending and combat.swing_remaining == 0.0 and combat.heavy_recovery and combat.melee_cooldown == recovery, "combat reentry cancels swing while retaining heavy recovery")
	combat.tick(0.2)
	check(victim.health == victim.max_health and game.session.weapon_durability("melee") == wear and game.session.stamina == stamina, "reentry cannot resolve old swing or refund paid effort")
	combat.reset()
	victim.knockdown_time = 3.5
	combat.contextual()
	check(combat.mode == "finish" and combat.action_target == victim, "reentry scenario starts real execution")
	game.last_noise_radius = 0.0
	actors.remove_child(game.player)
	actors.add_child(game.player)
	game.player.set_physics_process(false)
	check(combat.mode == "idle" and combat.action_target == null and combat.action_remaining == 0.0, "actor exit cancels execution without struggle")
	combat.tick(2.0)
	check(victim.active and game.last_noise_radius == 0.0 and game.session.weapon_durability("melee") == wear, "reinserted actor cannot kill or emit execution noise")
	combat.reset()
	combat.magazine = 4
	combat.shoot()
	var shot: float = combat.shot_cooldown
	var aim: float = combat.spread
	actors.remove_child(game.player)
	actors.add_child(game.player)
	game.player.set_physics_process(false)
	check(combat.shot_cooldown == shot and combat.spread == aim and combat.magazine == 3, "actor reentry preserves shot recovery aim penalty and ammunition")
	combat.shoot()
	check(combat.magazine == 3, "actor reentry cannot bypass shot cooldown")
	combat.reset()
	combat.magazine = 1
	combat.reload()
	var remaining: float = combat.reload_remaining
	game.authoritative = false
	actors.remove_child(game.player)
	actors.add_child(game.player)
	game.player.set_physics_process(false)
	check(combat.reload_remaining == remaining and not is_instance_valid(combat.firearm_pose_sprite) and not sound_is("reload_open", "ReloadHandlingAudio"), "replica exit clears presentation without mutating authoritative action state")
	game.authoritative = true
	combat.reset()

func temporary_owner_binding_checks() -> void:
	var combat = game.combat
	var original = game.player
	var replacement = load("res://codigo/jogador/campaign_actor.gd").new()
	replacement.position = Vector3(5, 0, 0)
	original.get_parent().add_child(replacement)
	replacement.set_physics_process(false)
	for scenario: String in ["reload", "charge", "swing", "dodge", "shot", "notice"]:
		game.session = SessionFixture.new()
		game.player = original
		original.active = true
		original.stun_time = 0.0
		original.position = Vector3.ZERO
		original.aim_direction = Vector3.RIGHT
		combat.reset()
		combat.magazine = 2
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		match scenario:
			"reload":
				combat.reload()
			"charge":
				game.session.skills.combat_heavy = true
				combat.attack_pressed()
			"swing":
				combat.attack_pressed()
			"dodge":
				game.session.skills.combat_counter = true
				combat.dodge()
				combat.receive_attack(victim, 12)
			"shot":
				combat.shoot()
			"notice":
				game.session.inventory.ammo = 0
				combat.reload()
		var pending: bool = scenario in ["reload", "charge", "swing", "dodge"]
		check(combat._has_pending_action() == pending and (pending or not combat.feedback_text.is_empty()), "temporary owner fixture retains local state: " + scenario)
		var stamina: float = game.session.stamina
		var reserve: int = game.session.inventory.ammo
		var ammo: int = combat.magazine
		var health: int = victim.health
		var recovery: float = combat.melee_cooldown
		var shot_recovery: float = combat.shot_cooldown
		var old_mode: String = combat.mode
		var old_reload: float = combat.reload_remaining
		var old_swing: float = combat.swing_remaining
		var old_dodge: float = combat.dodge_remaining
		var old_feedback: String = combat.feedback_text
		game.player = replacement
		match scenario:
			"reload", "charge", "notice":
				check(combat.prompt().contains("personagem removido"), "temporary owner HUD detects mismatch: " + scenario)
			"swing", "shot":
				combat._process(0.01)
			_:
				check(not combat.receive_attack(victim, 12), "temporary owner input rejects stale immunity")
		check(combat.mode == old_mode and combat.reload_remaining == old_reload and combat.swing_remaining == old_swing and combat.dodge_remaining == old_dodge, "temporary owner observation never advances gameplay: " + scenario)
		game.player = original
		check(not combat._available() and combat.provisions_blocked() and combat.prompt().contains("sincroniza"), "restored owner awaits synchronization: " + scenario)
		combat.attack_released()
		check(not combat.receive_attack(victim, 12) and combat.mode == old_mode, "restored owner cannot settle retired action: " + scenario)
		game.paused = true
		replacement.attack_pending = true
		replacement.attack_time = 0.37
		combat.tick(3.5)
		check(not combat._has_pending_action() and combat.feedback_text.is_empty() and not burst_visible() and not combat._voice_has_stream(combat.combat_audio) and not combat._voice_has_stream(combat.handling_audio) and not is_instance_valid(combat.firearm_pose_sprite), "restored owner retires all old state during pause: " + scenario)
		check(combat.magazine == ammo and game.session.inventory.ammo == reserve and game.session.stamina == stamina and victim.health == health and combat.melee_cooldown == recovery and combat.shot_cooldown == shot_recovery, "owner retirement preserves committed resources and recovery: " + scenario)
		check(replacement.attack_pending and is_equal_approx(replacement.attack_time, 0.37) and combat.observed_owner == original, "temporary retirement preserves unrelated replacement state: " + scenario)
		game.paused = false
		check(combat._available(), "restored owner can start fresh action: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	replacement.queue_free()
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4
	await frames(2)

func owner_binding_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	var original = game.player
	var actors: Node = original.get_parent()
	original.position = Vector3.ZERO
	original.aim_at(Vector3.RIGHT)
	var replacement = load("res://codigo/jogador/campaign_actor.gd").new()
	replacement.position = Vector3(5, 0, 0)
	actors.add_child(replacement)
	replacement.set_physics_process(false)
	replacement.aim_at(Vector3.RIGHT)
	var victim = enemy(Vector3(6, 0, 0), "runner")
	await frames(2)
	combat.magazine = 1
	combat.reload()
	combat.tick(2.1)
	game.player = replacement
	check(not combat._available() and combat.provisions_blocked(), "unbound replacement cannot act before authoritative synchronization")
	game.paused = true
	combat._process(0.01)
	check(not is_instance_valid(combat.firearm_pose_sprite) and not sound_is("reload_open", "ReloadHandlingAudio"), "replacement mismatch releases old presentation even during pause")
	combat.tick(0.2)
	check(combat.reload_remaining == 0.0 and combat.magazine == 1 and game.session.inventory.ammo == 12 and combat.observed_owner == replacement, "authoritative tick rebinds owner and cancels old reload during pause")
	game.paused = false
	combat.reload()
	var remaining: float = combat.reload_remaining
	actors.remove_child(original)
	actors.add_child(original)
	original.set_physics_process(false)
	check(remaining > 0.0 and combat.reload_remaining == remaining, "old owner exit cannot cancel replacement action")
	actors.remove_child(replacement)
	actors.add_child(replacement)
	replacement.set_physics_process(false)
	check(combat.reload_remaining == 0.0 and combat.magazine == 1 and game.session.inventory.ammo == 12, "replacement exit is observed and cancels its own reload")
	combat.reset()
	game.player = original
	combat.tick(0.0)
	game.session.skills.combat_heavy = true
	combat.attack_pressed()
	combat.tick(0.45)
	combat.attack_released()
	var recovery: float = combat.melee_cooldown
	var stamina: float = game.session.stamina
	var wear: float = game.session.weapon_durability("melee")
	replacement.attack_time = 0.37
	replacement.attack_pending = true
	game.player = replacement
	combat.tick(0.2)
	check(not original.attack_pending and original.attack_time == 0.0 and original.sprite.is_playing(), "handoff releases old actor attack state and pose")
	check(replacement.attack_pending and is_equal_approx(replacement.attack_time, 0.37), "handoff does not clear replacement actor's unrelated attack state")
	check(victim.health == victim.max_health and game.session.weapon_durability("melee") == wear and game.session.stamina == stamina and not combat.swing_pending, "committed swing cannot transfer to replacement or refund effort")
	check(combat.heavy_recovery and is_equal_approx(combat.melee_cooldown, recovery - 0.2), "handoff retains committed heavy recovery")
	combat.reset()
	combat.magazine = 1
	combat.reload()
	remaining = combat.reload_remaining
	game.authoritative = false
	game.player = original
	combat.tick(0.2)
	combat._process(0.01)
	check(combat.reload_remaining == remaining and combat.observed_owner == replacement and not is_instance_valid(combat.firearm_pose_sprite), "replica mismatch clears presentation without rebinding gameplay")
	game.authoritative = true
	combat.tick(0.2)
	check(combat.observed_owner == original and combat.reload_remaining == 0.0 and combat.magazine == 1, "authoritative synchronization cancels replica-era stale reload")
	combat.reset()
	combat.magazine = 4
	replacement.queue_free()
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)

func authority_handoff_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.magazine = 1
	combat.reload()
	combat.tick(2.1)
	var remaining: float = combat.reload_remaining
	game.authoritative = false
	combat.tick(0.2)
	check(combat.reload_remaining == remaining and combat.magazine == 1 and game.session.inventory.ammo == 12, "replica tick preserves pending reload without transfer")
	check(not sound_is("reload_open", "ReloadHandlingAudio") and not is_instance_valid(combat.firearm_pose_sprite), "replica tick releases reload presentation")
	game.authoritative = true
	check(not combat._available() and combat.prompt().contains("sincronização"), "restored authority blocks input before stale action reconciliation")
	game.paused = true
	combat.tick(0.2)
	check(combat.reload_remaining == 0.0 and combat.magazine == 1 and game.session.inventory.ammo == 12 and combat.effort_remaining >= 0.6, "authority regain cancels stale reload even during pause")
	game.paused = false
	combat.reload()
	combat.tick(3.0)
	check(combat.magazine == 4 and game.session.inventory.ammo == 9, "fresh reload after authority regain transfers rounds once")
	combat.reset()
	game.session.skills.combat_heavy = true
	combat.attack_pressed()
	combat.tick(0.05)
	var stamina: float = game.session.stamina
	game.authoritative = false
	combat.attack_released()
	check(combat.mode == "charge" and game.session.stamina == stamina, "replica release preserves reserved heavy effort")
	game.authoritative = true
	combat.attack_released()
	check(combat.mode == "charge" and not combat.swing_pending and game.session.stamina == stamina, "stale release cannot settle charge or refund stamina before reconciliation")
	combat.tick(0.2)
	check(combat.mode == "idle" and combat.charge_elapsed == 0.0 and game.session.stamina == stamina and combat.effort_remaining >= 0.6, "authority regain cancels held charge without refund")
	combat.reset()
	game.session.stamina = 100.0
	combat.attack_pressed()
	combat.tick(0.45)
	combat.attack_released()
	var recovery: float = combat.melee_cooldown
	var wear: float = game.session.weapon_durability("melee")
	game.authoritative = false
	combat._process(0.01)
	game.authoritative = true
	combat.tick(0.2)
	check(victim.health == victim.max_health and game.session.weapon_durability("melee") == wear and not combat.swing_pending, "regained authority cannot apply previous swing impact")
	check(combat.heavy_recovery and combat.melee_cooldown == recovery, "authority reconciliation preserves committed heavy recovery")
	# Isolate later defense/execution scenarios from a failed heavy-impact check.
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.reset()
	game.session.skills.combat_counter = true
	game.session.stamina = 100.0
	combat.dodge()
	combat.receive_attack(victim, 12)
	check(combat.counter_target == victim, "authority fixture earns a counter opportunity")
	game.authoritative = false
	combat.interrupt()
	game.authoritative = true
	check(not combat.receive_attack(victim, 12), "stale dodge cannot avoid attacks before reconciliation")
	combat.tick(0.01)
	check(combat.dodge_remaining == 0.0 and combat.counter_remaining == 0.0 and combat.counter_target == null, "authority regain discards old dodge and counter")
	combat.reset()
	game.session.stamina = 100.0
	victim.knockdown_time = 3.5
	combat.contextual()
	check(combat.mode == "finish", "authority fixture starts execution")
	game.last_noise_radius = 0.0
	wear = game.session.weapon_durability("melee")
	game.authoritative = false
	combat.tick(2.0)
	game.authoritative = true
	combat.tick(2.0)
	check(combat.mode == "idle" and victim.active and game.session.weapon_durability("melee") == wear and game.last_noise_radius == 0.0, "authority regain cancels execution without kill wear or noise")
	combat.reset()
	combat.magazine = 4
	victim.queue_free()
	game.enemies.clear()
	await frames(2)

func temporary_session_handoff_checks() -> void:
	var combat = game.combat
	for scenario: String in ["reload", "charge", "swing", "dodge", "finish", "struggle"]:
		var original = SessionFixture.new()
		var replacement = SessionFixture.new()
		game.session = original
		game.player.active = true
		game.player.stun_time = 0.0
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.controlled_locally = false
		game.player.network_input = {"crouch": true}
		combat.reset()
		combat.magazine = 1
		var victim = enemy(Vector3.RIGHT, "runner")
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		match scenario:
			"reload":
				combat.reload()
			"charge":
				original.skills.combat_heavy = true
				combat.attack_pressed()
			"swing":
				combat.attack_pressed()
			"dodge":
				original.skills.combat_counter = true
				combat.dodge()
				combat.receive_attack(victim, 12)
			"finish":
				victim.knock_down(3.5)
				combat.contextual()
			"struggle":
				combat.contextual()
				combat.interrupt()
		check(combat._has_pending_action(), "temporary handoff fixture owns pending action: " + scenario)
		var stamina: float = original.stamina
		var ammo: int = combat.magazine
		var wear: float = original.weapon_durability("melee")
		var health: int = victim.health
		var recovery: float = combat.melee_cooldown
		var old_mode: String = combat.mode
		var old_reload: float = combat.reload_remaining
		var old_swing: float = combat.swing_remaining
		var old_dodge: float = combat.dodge_remaining
		game.session = replacement
		match scenario:
			"reload", "charge":
				check(combat.prompt().contains("sincroniza"), "temporary session HUD sees handoff: " + scenario)
			"swing", "finish":
				combat._process(0.01)
			_:
				check(not combat.receive_attack(victim, 12), "temporary session input cannot resolve old dodge: " + scenario)
		check(combat.mode == old_mode and combat.reload_remaining == old_reload and combat.swing_remaining == old_swing and combat.dodge_remaining == old_dodge, "temporary session observation does not advance gameplay: " + scenario)
		game.session = original
		check(not combat._available() and combat.provisions_blocked() and combat.prompt().contains("sincroniza"), "restored session cannot reuse invalidated action: " + scenario)
		combat.attack_released()
		combat.contextual()
		check(not combat.receive_attack(victim, 12) and combat.mode == old_mode, "restored session input cannot settle old action: " + scenario)
		game.paused = true
		combat.tick(3.5)
		check(not combat._has_pending_action() and combat.counter_target == null and combat.action_target == null and combat.feedback_text.contains("alterada"), "temporary session retirement reconciles during pause: " + scenario)
		check(combat.magazine == ammo and original.inventory.ammo == 12 and replacement.inventory.ammo == 12 and original.stamina == stamina and replacement.stamina == 100.0 and original.weapon_durability("melee") == wear and victim.health == health and combat.melee_cooldown == recovery, "temporary session retirement preserves both sessions and committed recovery: " + scenario)
		game.paused = false
		check(combat._available() and not combat._has_pending_action(), "restored session permits fresh actions after retirement: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func session_handoff_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	var original = SessionFixture.new()
	game.session = original
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.magazine = 1
	combat.reload()
	combat.tick(2.1)
	var replacement = SessionFixture.new()
	game.session = replacement
	check(not combat._available() and combat.prompt().contains("sincronização"), "replacement session blocks pending reload despite identical weapon id")
	game.paused = true
	combat._process(0.01)
	check(not sound_is("reload_open", "ReloadHandlingAudio") and not is_instance_valid(combat.firearm_pose_sprite), "session replacement releases reload presentation during pause")
	combat.tick(0.2)
	check(combat.reload_remaining == 0.0 and combat.magazine == 1 and original.inventory.ammo == 12 and replacement.inventory.ammo == 12, "session handoff cancels reload without spending either reserve")
	game.paused = false
	combat.reload()
	combat.tick(3.0)
	check(combat.magazine == 4 and replacement.inventory.ammo == 9 and original.inventory.ammo == 12, "fresh reload spends only replacement reserve")
	combat.reset()
	replacement.skills.combat_heavy = true
	combat.attack_pressed()
	combat.tick(0.15)
	var paid_stamina: float = replacement.stamina
	game.session = original
	original.stamina = 60.0
	combat.attack_released()
	check(original.stamina == 60.0 and replacement.stamina == paid_stamina and not combat.swing_pending, "quick release cannot refund heavy reservation into replacement session")
	combat.tick(0.2)
	check(combat.mode == "idle" and combat.effort_remaining >= 0.6 and original.stamina == 60.0, "session handoff retires charge and preserves effort recovery")
	combat.reset()
	original.skills.combat_heavy = true
	original.stamina = 100.0
	combat.attack_pressed()
	combat.tick(0.45)
	combat.attack_released()
	var recovery: float = combat.melee_cooldown
	game.session = replacement
	combat.tick(0.2)
	check(victim.health == victim.max_health and original.weapon_durability("melee") == 100.0 and replacement.weapon_durability("melee") == 100.0, "session handoff cannot apply stale heavy impact or weapon wear")
	check(combat.heavy_recovery and combat.melee_cooldown == recovery and not combat.swing_pending, "session handoff retains committed heavy recovery")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.reset()
	replacement.stamina = 100.0
	replacement.skills.combat_counter = true
	combat.dodge()
	combat.receive_attack(victim, 12)
	check(combat.counter_target == victim, "session fixture earns counter")
	game.session = original
	check(not combat.receive_attack(victim, 12), "replacement session cannot inherit dodge immunity")
	combat.tick(0.01)
	check(combat.counter_target == null and combat.counter_remaining == 0.0 and combat.dodge_remaining == 0.0, "session handoff discards old counter and dodge")
	combat.reset()
	original.stamina = 100.0
	victim.knockdown_time = 3.5
	combat.contextual()
	check(combat.mode == "finish", "session fixture begins execution")
	game.session = replacement
	game.last_noise_radius = 0.0
	var wear: float = replacement.weapon_durability("melee")
	combat.tick(2.0)
	check(victim.active and combat.mode == "idle" and replacement.weapon_durability("melee") == wear and game.last_noise_radius == 0.0, "session handoff cancels execution without kill wear or noise")
	combat.reset()
	combat.magazine = 4
	game.enemies.clear()
	victim.queue_free()
	await frames(2)

func committed_skill_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	game.session.skills = {"workshop_1": true, "combat_wear": true}
	combat.attack_pressed()
	game.session.skills.clear()
	combat.tick(0.2)
	check(is_equal_approx(game.session.weapon_durability("melee"), 98.4), "committed light miss retains conservation after skill removal")
	combat.reset()
	game.session.weapons.melee.durability = 100.0
	combat.attack_pressed()
	game.session.skills = {"workshop_1": true, "combat_wear": true}
	combat.tick(0.2)
	check(is_equal_approx(game.session.weapon_durability("melee"), 96.0), "new conservation skills cannot retroactively discount committed swing")
	combat.reset()
	combat.attack_pressed()
	combat.tick(0.2)
	check(is_equal_approx(game.session.weapon_durability("melee"), 94.4), "next swing uses newly acquired conservation skills")
	combat.reset()
	game.session.stamina = 100.0
	game.session.weapons.melee.durability = 100.0
	game.session.skills = {"combat_heavy": true}
	combat.attack_pressed()
	combat.tick(0.15)
	game.session.skills.workshop_1 = true
	game.session.skills.combat_wear = true
	combat.attack_released()
	game.session.skills.clear()
	combat.tick(0.2)
	check(is_equal_approx(game.session.weapon_durability("melee"), 98.4) and game.session.stamina == 90.0, "quick release commits light wear at release and settles original stamina reservation")
	combat.reset()
	game.session.stamina = 100.0
	game.session.weapons.melee.durability = 100.0
	game.session.skills = {"combat_heavy": true, "workshop_1": true}
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.attack_pressed()
	combat.tick(0.45)
	combat.attack_released()
	game.session.skills.clear()
	combat.tick(0.2)
	check(is_equal_approx(game.session.weapon_durability("melee"), 92.8) and victim.health < victim.max_health, "committed heavy impact retains workshop conservation")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	combat.reset()
	game.session.stamina = 100.0
	game.session.weapons.melee.durability = 100.0
	game.session.skills = {"workshop_1": true, "combat_special": true}
	victim = enemy(Vector3.RIGHT, "runner")
	victim.knockdown_time = 3.5
	await frames(2)
	combat.contextual()
	check(combat.mode == "finish" and is_equal_approx(combat.action_remaining, 0.65), "execution commits skill-adjusted duration")
	game.session.skills.clear()
	combat.tick(0.65)
	check(not victim.active and is_equal_approx(game.session.weapon_durability("melee"), 93.6), "execution retains committed duration and conservation after skill removal")
	combat.reset()
	game.session.stamina = 100.0
	game.session.weapons.melee.durability = 100.0
	game.session.skills = {"workshop_1": true, "combat_wear": true}
	combat.attack_pressed()
	combat.interrupt()
	game.session.skills.clear()
	combat.tick(1.0)
	check(game.session.weapon_durability("melee") == 100.0, "interrupted committed swing never spends reserved wear")
	combat.attack_pressed()
	combat.tick(0.2)
	check(game.session.weapon_durability("melee") == 96.0, "interrupted conservation does not leak into later swing")
	combat.reset()
	combat.magazine = 4
	await frames(2)

func counter_skill_commitment_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = load("res://codigo/sistema/full_session.gd").new()
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.velocity = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var attacker = enemy(Vector3.RIGHT)
	await frames(2)
	game.session.skills = {"combat_counter": true}
	combat.dodge()
	var duration: float = game.session.counter_window_duration()
	game.session.skills.clear()
	check(combat.receive_attack(attacker, 12) and is_equal_approx(combat.counter_remaining, duration) and sound_is("dodge_perfect"), "trained dodge retains committed counter duration after skill removal")
	combat.tick(0.31)
	check(combat.counter_target == attacker and is_equal_approx(combat.counter_remaining, duration - 0.31), "earned counter survives recovery without rechecking training")
	combat.reset()
	game.session.stamina = 100.0
	combat.dodge()
	game.session.skills.combat_counter = true
	check(combat.receive_attack(attacker, 12) and combat.counter_remaining == 0.0 and sound_is("dodge_evade"), "new training cannot upgrade an already committed untrained dodge")
	combat.tick(0.31)
	game.session.stamina = 100.0
	combat.dodge()
	check(combat.receive_attack(attacker, 12) and combat.counter_target == attacker and is_equal_approx(combat.counter_remaining, duration), "next dodge uses newly acquired counter training")
	combat.reset()
	game.session = SessionFixture.new()
	game.session.skills.combat_counter = true
	var weapon: Dictionary = game.session.weapons.melee.duplicate(true)
	game.session.weapons.melee = {}
	combat.dodge()
	combat.receive_attack(attacker, 12)
	check(combat.counter_target == attacker and combat.prompt().contains("sem arma corpo a corpo") and not game.notice.contains("[Espaço]"), "unarmed perfect dodge explains missing weapon instead of promising attack")
	combat.tick(0.31)
	var remaining: float = combat.counter_remaining
	var stamina: float = game.session.stamina
	combat.attack_pressed()
	check(not combat.swing_pending and combat.counter_remaining == remaining and game.session.stamina == stamina, "unarmed counter attempt preserves opportunity and stamina")
	game.session.weapons.melee = weapon
	check(combat.prompt().contains("[Espaço] Contra-atacar"), "equipping melee before commitment enables earned counter")
	combat.attack_pressed()
	check(combat.swing_pending and combat.swing_target == attacker and combat.prompt() == "Contra-ataque • preparando impacto", "committed counter has distinct anticipation hint")
	game.session.weapons.melee = {"id": "replacement-counter", "durability": 100.0, "handling": 0}
	combat.tick(0.2)
	check(attacker.health == attacker.max_health and game.session.weapon_durability("melee") == 100.0 and combat.counter_remaining == 0.0 and not combat.swing_pending, "equipment change after counter commitment cancels impact without restoring opportunity")
	combat.reset()
	game.session.stamina = 100.0
	combat.dodge()
	combat.interrupt()
	game.session.skills.clear()
	combat.dodge()
	check(not combat.receive_attack(attacker, 12) and combat.counter_remaining == 0.0, "interrupted dodge cannot grant stale counter during recovery")
	combat.tick(0.31)
	combat.dodge()
	check(combat.receive_attack(attacker, 12) and combat.counter_remaining == 0.0, "new untrained dodge cannot inherit interrupted training bonus")
	combat.reset()
	combat.magazine = 4
	game.enemies.clear()
	attacker.queue_free()
	await frames(2)

func crouched_aim_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 4
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	game.player.crouching = false
	game.player.sprinting = false
	game.player.velocity = Vector3.ZERO
	combat.tick(0.1)
	check(is_equal_approx(combat.spread, 0.025), "requested crouch alone does not change aim before actor applies posture")
	game.player._player_motion()
	combat.tick(0.1)
	check(game.player.crouching and is_equal_approx(combat.spread, 0.01875), "applied crouch lowers settled stationary dispersion")
	game.player.velocity = Vector3.RIGHT
	combat.tick(0.016)
	check(is_equal_approx(combat.spread, 0.106875), "crouched walking uses reduced movement dispersion immediately")
	game.session.skills.combat_move = true
	combat.tick(1.0)
	check(is_equal_approx(combat.spread, 0.0605625), "crouched movement combines with real movement accuracy skill")
	game.player.velocity = Vector3.ZERO
	game.session.skills.combat_still = true
	combat.tick(1.0)
	check(is_equal_approx(combat.spread, 0.0103125), "crouched stationary accuracy combines with stillness skill")
	combat.shoot()
	check(combat.magazine == 3 and is_equal_approx(combat.spread, 0.1903125), "crouched shot uses lower floor but full recoil and ammunition cost")
	game.paused = true
	combat.tick(0.5)
	check(is_equal_approx(combat.spread, 0.1903125), "crouched recoil does not settle during pause")
	game.paused = false
	combat.tick(0.1)
	check(is_equal_approx(combat.spread, 0.1603125), "crouched recoil settles at unchanged recovery rate")
	game.player.network_input = {}
	game.player._player_motion()
	combat.tick(1.0)
	check(is_equal_approx(combat.spread, 0.01375), "standing again restores stationary skill floor")
	game.session.skills.clear()
	game.player.network_input = {"crouch": true}
	game.player._player_motion()
	game.player.sprinting = true
	combat.tick(0.016)
	check(is_equal_approx(combat.spread, 0.4275), "rapid motion takes priority over crouched precision")
	game.player.sprinting = false
	combat.tick(0.1)
	check(is_equal_approx(combat.spread, 0.3975), "crouching after sprint does not erase accumulated instability")
	combat.tick(2.0)
	check(is_equal_approx(combat.spread, 0.01875), "settled aim eventually reaches crouched floor")
	combat.dodge()
	check(is_equal_approx(combat.spread, 0.4275), "crouched dodge retains full rapid motion penalty")
	combat.tick(0.28)
	check(is_equal_approx(combat.spread, 0.4275), "crouched dodge cannot settle before exact expiry")
	combat.tick(0.1)
	check(is_equal_approx(combat.spread, 0.3975), "crouched aim recovers only after dodge ends")
	combat.reset()
	game.session = SessionFixture.new()
	combat.tick(0.1)
	check(is_equal_approx(combat.spread, 0.01875), "fallback session uses same crouched precision scale")
	game.player.network_input = {}
	game.player._player_motion()
	combat.reset()
	combat.magazine = 4

func aim_meter_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 4
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.crouching = false
	combat.tick(0.1)
	check(combat.prompt(true).contains("Mira firme [#####]") and not combat.prompt(true).contains("recuperando"), "settled aim shows full stability meter")
	game.player.velocity = Vector3.RIGHT
	var before: float = combat.spread
	check(combat.prompt(true).contains("Mira instável [###--]") and combat.spread == before, "meter reflects immediate movement floor without mutating spread")
	game.session.skills.combat_move = true
	check(combat.prompt(true).contains("[####-]"), "movement training improves displayed stability tier")
	game.player.sprinting = true
	check(combat.prompt(true).contains("Mira muito instável [#----]"), "sprint displays lowest stability tier")
	combat.tick(0.016)
	game.player.sprinting = false
	game.player.velocity = Vector3.ZERO
	combat.tick(0.5)
	check(combat.prompt(true).contains("[##---] recuperando"), "settling from sprint restores meter progressively")
	combat.tick(0.5)
	check(combat.prompt(true).contains("[###--] recuperando"), "recovery crosses next stability tier")
	combat.tick(1.0)
	check(combat.prompt(true).contains("[#####]") and not combat.prompt(true).contains("recuperando"), "meter stops indicating recovery at posture floor")
	combat.shoot()
	check(combat.prompt(true).begins_with("Disparo") and combat.prompt(true).contains("[##---] recuperando"), "shot feedback remains first while recoil meter is visible")
	combat.tick(0.4)
	check(combat.prompt(true).begins_with("Disparo") and combat.prompt(true).contains("[####-] recuperando"), "meter updates during existing contact feedback")
	combat.reload()
	check(combat.prompt(true).begins_with("Recarregando") and not combat.prompt(true).contains("Mira"), "reload timing takes priority over stability meter")
	combat.interrupt()
	game.authoritative = false
	check(not combat.prompt(true).contains("Mira") and not combat.prompt(true).contains("[####"), "replica does not display unreplicated stability meter")
	game.authoritative = true
	combat.reset()
	game.session.weapons.firearm = {}
	check(not combat.prompt(true).contains("Mira"), "unarmed owner has no firearm stability meter")
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func shot_readiness_checks() -> void:
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 2
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.crouching = false
	check(combat.prompt(true).contains("Tiro pronto • Munição 2/4 + 12 reserva"), "ready firearm displays actual loaded and reserve rounds")
	combat.shoot()
	check(combat.prompt(true).begins_with("Disparo") and combat.prompt(true).contains("Próximo tiro 0.4s • Munição 1/4 + 12 reserva"), "shot outcome and cooldown coexist with updated ammo")
	var wear: float = game.session.weapon_durability("firearm")
	combat.shoot()
	check(combat.magazine == 1 and game.session.weapon_durability("firearm") == wear and combat.prompt(true).begins_with("Disparo"), "repeated trigger during cooldown preserves outcome and resources")
	combat.tick(0.35)
	check(combat.prompt(true).contains("Próximo tiro 0.1s") and not combat.prompt(true).contains("Tiro pronto"), "positive cooldown never displays zero seconds or premature readiness")
	combat.tick(0.05)
	check(combat.prompt(true).contains("Tiro pronto") and combat.prompt(true).begins_with("Disparo"), "exact cooldown expiry shows readiness before outcome expires")
	combat.shoot()
	combat.tick(0.4)
	check(combat.prompt(true).contains("Tiro indisponível • [R] Recarregar • Munição 0/4 + 12 reserva"), "empty magazine with reserve shows actionable reload hint")
	game.session.inventory.ammo = 0
	check(combat.prompt(true).contains("Tiro indisponível • sem munição • Munição 0/4 + 0 reserva"), "empty reserve immediately removes misleading reload suggestion")
	game.session.inventory.ammo = 2
	combat.reload()
	check(combat.prompt(true).begins_with("Recarregando") and combat.prompt(true).contains("Munição 0/4 + 2 reserva") and not combat.prompt(true).contains("Tiro pronto"), "reload shows actual rounds without premature transfer")
	combat.tick(2.2)
	check(combat.prompt(true).begins_with("Recarga concluída") and combat.prompt(true).contains("Tiro pronto • Munição 2/4 + 0 reserva"), "partial reload displays updated readiness and counts")
	combat.reset()
	combat.attack_pressed()
	combat.tick(0.2)
	combat.shoot()
	check(combat.magazine == 2 and not combat.prompt(true).contains("Tiro pronto"), "swing follow-through cannot advertise or accept a shot")
	combat.tick(0.4)
	check(combat.prompt(true).contains("Tiro pronto"), "ordinary melee recovery permits firearm after swing ends")
	game.paused = true
	check(not combat.prompt(true).contains("Tiro pronto"), "blocked controls suppress firearm readiness")
	game.paused = false
	combat.reset()
	game.authoritative = false
	check(not combat.prompt(true).contains("Munição 2/4") and not combat.prompt(true).contains("Tiro pronto"), "replica does not advertise unreplicated ammo or readiness")
	game.authoritative = true
	game.session.weapons.firearm = {}
	check(not combat.prompt(true).contains("Tiro pronto") and not combat.prompt(true).contains("Munição 2/4"), "missing firearm suppresses stale loaded count")
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func durability_hint_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 4
	game.session.skills = {"workshop_1": true, "combat_wear": true}
	game.session.weapons.melee.durability = 16.6
	game.session.weapons.firearm.durability = 16.6
	check(combat.prompt(true).contains("Corpo a corpo 16.6% | Fogo 16.6%") and not combat.prompt(true).contains("(crítica)"), "equipped weapon condition is displayed independently before critical wear")
	game.notice = ""
	combat.shoot()
	check(combat.prompt(true).begins_with("Disparo") and combat.prompt(true).contains("Fogo 15.0% (crítica)") and game.notice.contains("Arma de fogo perto"), "shot displays fractional wear and same threshold as warning")
	combat.tick(0.4)
	game.notice = ""
	combat.shoot()
	check(combat.prompt(true).contains("Fogo 13.4% (crítica)") and game.notice.is_empty(), "critical condition persists without repeating notice")
	combat.attack_pressed()
	combat.tick(0.2)
	check(combat.prompt(true).begins_with("Golpe leve") and combat.prompt(true).contains("Corpo a corpo 15.0% (crítica)"), "normal melee displays committed fractional wear during follow-through")
	combat.tick(0.4)
	game.session.weapons.firearm.durability = 0.02
	check(combat.prompt(true).contains("Fogo 0.1% (crítica)"), "usable fractional durability never displays zero")
	combat.shoot()
	check(not game.session.has_weapon("firearm") and combat.magazine == 0 and not combat.prompt(true).contains("Fogo 0.") and game.notice.contains("Arma de fogo destruída"), "destroyed firearm disappears from condition display immediately")
	game.session.replace_weapon("firearm")
	check(combat.prompt(true).contains("Fogo 100.0%") and combat.magazine == 0, "replacement shows intact condition without restoring lost rounds")
	game.session.shelter_built = true
	game.session.in_shelter = true
	game.session.stash.scrap = 100
	check(game.session.repair_weapon("melee") and combat.prompt(true).contains("Corpo a corpo 100.0% | Fogo 100.0%") and not combat.prompt(true).contains("(crítica)"), "repair removes critical marker immediately")
	game.session.inventory.ammo = 2
	combat.reload()
	check(combat.prompt(true).begins_with("Recarregando") and combat.prompt(true).contains("Fogo 100.0%"), "reload retains condition while prioritizing progress")
	combat.interrupt()
	game.authoritative = false
	check(not combat.prompt(true).contains("100.0%") and not combat.prompt(true).contains("(crítica)"), "replica does not expose local condition as authoritative")
	game.authoritative = true
	combat.reset()
	game.session.weapons.firearm = {}
	check(combat.prompt(true).contains("Corpo a corpo 100.0%") and not combat.prompt(true).contains("Fogo 100.0%"), "melee-only owner sees remaining equipment condition")
	game.session.weapons.melee = {}
	check(not combat.prompt(true).contains("100.0%") and combat.prompt(true).contains("Sem arma corpo a corpo"), "unarmed owner sees availability rather than stale durability")
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func vigor_hint_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 4
	game.player.sprinting = false
	game.player.velocity = Vector3.ZERO
	game.session.hunger = 100.0
	game.session.thirst = 100.0
	game.session.stamina = 100.0
	check(combat.prompt(true).contains("Vigor 100.0/100.0") and combat.prompt(true).contains("Golpear (12.00 vigor)") and combat.prompt(true).contains("Esquiva (22.00 vigor)") and combat.prompt(true).contains("Empurrão (18.00 vigor)"), "idle hint uses actual session costs and stamina")
	check(not combat.prompt(true).contains("/ pesado"), "untrained owner does not advertise heavy attack")
	game.session.skills = {"combat_heavy": true, "combat_push": true, "survival_effort": true}
	check(combat.prompt(true).contains("Golpear (9.60 vigor) / pesado (22.40 vigor)") and combat.prompt(true).contains("Esquiva (17.60 vigor)") and combat.prompt(true).contains("Empurrão (8.64 vigor)"), "skill-adjusted costs are displayed including combined fractional discounts")
	game.session.stamina = 12.0
	check(combat.prompt(true).contains("Golpear (9.60 vigor) / pesado • sem vigor (22.40 vigor)") and combat.prompt(true).contains("Esquiva • sem vigor (17.60 vigor)") and combat.prompt(true).contains("Empurrão (8.64 vigor)"), "low vigor distinguishes affordable light and push from unaffordable heavy and dodge")
	var before: float = game.session.stamina
	combat.prompt(true)
	check(game.session.stamina == before, "reading vigor hint never spends resources")
	combat.push()
	check(is_equal_approx(game.session.stamina, 3.36) and combat.prompt(true).begins_with("Empurrão") and combat.prompt(true).contains("Vigor 3.3/100.0") and combat.prompt(true).contains("recuperação de vigor bloqueada"), "paid push updates displayed vigor and recovery block")
	combat.tick(0.6)
	check(not combat.prompt(true).contains("recuperação de vigor bloqueada") and is_equal_approx(game.session.stamina, 3.36), "hint releases recovery block without granting stamina itself")
	combat.reset()
	game.session.hunger = 50.0
	game.session.thirst = 50.0
	game.session.infection = 35.0
	game.session.stamina = 15.0
	check(combat.prompt(true).contains("Vigor 15.0/47.5"), "vigor limit reflects partial hunger deficit and infection independently of thirst")
	game.player.sprinting = true
	check(combat.prompt(true).contains("recuperação de vigor bloqueada"), "sprinting blocks recovery indication even without pending combat")
	game.player.sprinting = false
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var victim = enemy(Vector3.RIGHT)
	victim.knockdown_time = 3.0
	await frames(2)
	check(combat.prompt(true).contains("Finalização indisponível • sem vigor (16.00 vigor)") and combat.prompt(true).contains("Vigor 15.0/47.5"), "contextual hint uses execution cost instead of light cost")
	game.session.stamina = 16.0
	check(combat.prompt(true).contains("Finalizar infectado caído (16.00 vigor)"), "execution becomes affordable at exact cost")
	victim.knockdown_time = 0.0
	combat.counter_target = victim
	combat.counter_remaining = 0.4
	game.session.stamina = 8.0
	check(combat.prompt(true).contains("Contra-ataque indisponível • sem vigor (9.60 vigor)"), "counter hint uses discounted light cost")
	combat.reset()
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.authoritative = false
	check(not combat.prompt(true).contains("Vigor ") and not combat.prompt(true).contains(" vigor)"), "replica suppresses unreplicated vigor and costs")
	game.authoritative = true
	game.session = SessionFixture.new()
	combat.reset()
	check(combat.prompt(true).contains("Golpear (10.00 vigor)") and combat.prompt(true).contains("Vigor 100.0/100.0"), "fixture session uses its own cost and limit rather than hardcoded campaign values")
	combat.magazine = 4

func prompt_width(value: String) -> float:
	return ThemeDB.fallback_font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x

func compact_prompt_checks() -> void:
	game.session = load("res://codigo/sistema/full_session.gd").new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 4
	game.session.skills = {"combat_heavy": true, "combat_push": true, "survival_effort": true}
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.crouching = false
	var compact: String = combat.prompt()
	var detailed: String = combat.prompt(true)
	check(prompt_width(compact) <= 590.0 and not compact.contains("\n"), "idle HUD fits one measured line with margin")
	check(compact.length() < detailed.length() and detailed.contains("pesado (22.40 vigor)"), "compact default omits optional detail while detailed mode preserves costs")
	check(compact.contains("Tiro pronto") and compact.contains("Munição 4/4") and compact.contains("[Espaço] Golpear") and compact.contains("[Q] Esquiva"), "idle compact line preserves readiness ammo and primary shortcuts")
	game.session.weapons.melee.durability = 14.0
	game.session.weapons.firearm.durability = 13.0
	game.session.stamina = 2.0
	combat.magazine = 0
	game.session.inventory.ammo = 12
	compact = combat.prompt()
	check(prompt_width(compact) <= 590.0 and compact.contains("[R] Recarregar") and compact.contains("Corpo a corpo 14.0% (crítica)") and compact.contains("Fogo 13.0% (crítica)"), "empty magazine and both critical weapons take priority within budget")
	check(compact.contains("Golpe/Esquiva • sem vigor"), "low stamina warnings are consolidated under competing priorities")
	combat.reload()
	compact = combat.prompt()
	check(prompt_width(compact) <= 590.0 and compact.begins_with("Recarregando") and compact.contains("Munição 0/4") and compact.contains("(crítica)") and not compact.contains("Tiro pronto"), "reload keeps progress and condition within budget")
	combat.tick(2.2)
	combat.shoot()
	compact = combat.prompt()
	check(prompt_width(compact) <= 590.0 and compact.begins_with("Disparo") and compact.contains("Próximo tiro") and compact.contains("(crítica)"), "shot outcome cooldown and critical wear fit together")
	combat.reset()
	game.session.stamina = 100.0
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	var victim = enemy(Vector3.RIGHT)
	victim.knockdown_time = 3.0
	await frames(2)
	combat._feedback("Disparo • Acerto")
	compact = combat.prompt()
	check(prompt_width(compact) <= 590.0 and compact.begins_with("[Espaço/E] Finalizar") and compact.contains("Disparo • Acerto"), "contextual shortcut outranks recent feedback without losing it")
	combat.reset()
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.session.weapons.melee = {}
	combat.melee_cooldown = 0.2
	compact = combat.prompt()
	check(compact.contains("Sem arma corpo a corpo") and not compact.contains("Golpe em recuperação"), "missing melee weapon outranks recovery hint")
	game.authoritative = false
	check(not combat.prompt().contains("Munição") and not combat.prompt(true).contains("Vigor "), "both prompt modes avoid replica resource claims")
	game.authoritative = true
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func melee_contact_balance_checks() -> void:
	for old in game.enemies.duplicate():
		if is_instance_valid(old):
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.active = true
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.reset()
	combat.attack_pressed()
	victim.stun_time = 0.9
	combat.tick(0.18)
	check(victim.health == victim.max_health - 25 and is_equal_approx(victim.stun_time, 0.9), "light contact preserves longer stun from another attack")
	check(game.session.weapon_durability("melee") == 96.0 and game.session.stamina == 90.0, "preserved stun does not change light damage cost or wear")
	combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {"combat_heavy": true}
	victim.position = Vector3.RIGHT
	victim.health = victim.max_health
	victim.stun_time = 0.85
	victim.balance_damage = 0
	combat.attack_pressed()
	combat.tick(0.4)
	combat.attack_released()
	combat.tick(0.18)
	check(victim.health == victim.max_health - 55 and is_equal_approx(victim.stun_time, 0.85), "heavy contact preserves longer stun instead of reducing it to heavy minimum")
	combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {"combat_counter": true}
	victim.position = Vector3.RIGHT
	victim.health = victim.max_health
	victim.stun_time = 0.7
	victim.balance_damage = 0
	combat.dodge()
	combat.receive_attack(victim, 12)
	combat.tick(0.31)
	combat.attack_pressed()
	combat.tick(0.18)
	check(victim.health == victim.max_health - 25 and is_equal_approx(victim.stun_time, 0.7) and victim.knockdown_time >= 0.8, "counter preserves prior stun and applies its own knockdown")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	var walker = enemy(Vector3.RIGHT)
	await frames(2)
	combat.reset()
	game.session.stamina = 100.0
	game.session.skills.clear()
	combat.attack_pressed()
	# A second survivor may down the victim after the swing has committed.
	walker.knock_down(5.0)
	combat.tick(0.18)
	check(walker.health == walker.max_health - 25 and is_equal_approx(walker.knockdown_time, 5.0), "light hit on newly downed walker never shortens existing knockdown")
	check(walker.cooldown >= 5.3 - 0.0001, "preserved knockdown retains enemy recovery")
	combat.reset()
	game.session.stamina = 100.0
	game.session.skills = {"combat_heavy": true}
	walker.position = Vector3(1.4, 0, 0)
	walker.knockdown_time = 0.0
	walker.health = walker.max_health
	combat.attack_pressed()
	combat.tick(0.4)
	combat.attack_released()
	walker.position = Vector3(1.46, 0, 0)
	var wear: float = game.session.weapon_durability("melee")
	combat.tick(0.18)
	check(walker.health == walker.max_health and game.session.weapon_durability("melee") == wear and combat.feedback_text.contains("Errou"), "heavy swing rechecks reach at contact and misses without wear")
	check(combat.heavy_recovery and combat.melee_cooldown > 0.0 and game.session.stamina == 76.0, "heavy miss still commits effort and recovery")
	combat.magazine = 4
	combat.shoot()
	combat.dodge()
	check(combat.magazine == 4 and combat.dodge_remaining == 0.0, "heavy miss remains vulnerable during recovery")
	combat.reset()
	game.session.stamina = 100.0
	walker.position = Vector3(1.44, 0, 0)
	# Stock walkers die to heavy damage; keep this fixture alive to test control.
	walker.max_health = 100
	walker.health = 100
	combat.attack_pressed()
	combat.tick(0.4)
	combat.attack_released()
	walker.knock_down(5.0)
	combat.tick(0.18)
	check(walker.health == walker.max_health - 55 and is_equal_approx(walker.knockdown_time, 5.0), "heavy within reach damages newly downed walker without shortening control")
	game.enemies.erase(walker)
	walker.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func firearm_contact_balance_checks() -> void:
	for old in game.enemies.duplicate():
		if is_instance_valid(old):
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.crouching = false
	game.player.stun_time = 0.0
	game.player.active = true
	for kind: String in ["walker", "runner", "crawler", "special"]:
		combat.reset()
		combat.magazine = 4
		game.session.weapons.firearm.durability = 100.0
		# The ray starts inside the collider, so random spread cannot affect this test.
		var victim = enemy(Vector3(0.1, 0, 0), kind)
		victim.max_health = 100
		victim.health = 100
		victim.stun_time = 0.85
		await frames(2)
		combat.shoot()
		check(victim.health == 65 and is_equal_approx(victim.stun_time, 0.85), "firearm contact preserves longer stun on " + kind)
		check(combat.magazine == 3 and game.session.weapon_durability("firearm") == 98.0 and combat.feedback_text.contains("Acerto"), "preserved firearm control keeps normal damage accounting on " + kind)
		combat.reset()
		victim.health = 100
		victim.stun_time = 0.05
		victim.attack_pending = true
		victim.attack_time = 0.4
		combat.shoot()
		if kind == "special":
			check(is_equal_approx(victim.stun_time, 0.05) and victim.attack_pending, "firearm does not add stun or interrupt resistant special")
		else:
			check(is_equal_approx(victim.stun_time, 0.22) and not victim.attack_pending, "firearm still applies normal hit reaction on " + kind)
		combat.reset()
		victim.health = 100
		victim.knock_down(0.3 if kind == "special" else 5.0)
		var prior_down: float = victim.knockdown_time
		victim.stun_time = 0.9
		combat.shoot()
		check(is_equal_approx(victim.knockdown_time, prior_down) and is_equal_approx(victim.stun_time, 0.9), "firearm preserves existing knockdown and stun on " + kind)
		combat.reset()
		victim.health = 35
		combat.shoot()
		check(not victim.active and victim.health == 0 and not victim in game.enemies and combat.feedback_text.contains("Abate"), "lethal shot retains world kill accounting on " + kind)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4
	var wall := box(Vector3(0.35, 0.4, 0), Vector3(0.2, 1, 2))
	var blocked = enemy(Vector3.RIGHT, "runner")
	blocked.stun_time = 0.9
	await frames(2)
	combat.shoot()
	check(blocked.health == blocked.max_health and is_equal_approx(blocked.stun_time, 0.9) and combat.feedback_text.contains("Obstáculo"), "blocked shot leaves enemy control state untouched")
	wall.queue_free()
	blocked.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func overlapping_control_recovery_checks() -> void:
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	combat.magazine = 4
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	var victim = enemy(Vector3(0.1, 0, 0), "runner")
	victim.max_health = 200
	victim.health = 200
	victim.stun_time = 1.4
	await frames(2)
	combat.push()
	check(is_equal_approx(victim.knockdown_time, 0.7) and is_equal_approx(victim.stun_time, 1.4) and is_equal_approx(victim.cooldown, 1.7), "push retains attack recovery after overlapping longer stun")
	combat.reset()
	victim.position = Vector3(0.1, 0, 0)
	victim.stun_time = 1.2
	victim.knock_down(0.5)
	victim.cooldown = 0.8
	await frames(2)
	combat.shoot()
	check(is_equal_approx(victim.cooldown, 1.5) and is_equal_approx(victim.knockdown_time, 0.5) and is_equal_approx(victim.stun_time, 1.2), "shot preserves recovery after longer stun on downed runner")
	combat.reset()
	victim.position = Vector3.RIGHT
	victim.knockdown_time = 0.0
	victim.stun_time = 1.1
	victim.cooldown = 0.0
	game.session.stamina = 100.0
	combat.attack_pressed()
	victim.knock_down(0.4)
	combat.tick(0.18)
	check(is_equal_approx(victim.cooldown, 1.4) and is_equal_approx(victim.stun_time, 1.1), "melee contact retains post-control recovery when enemy falls during swing")
	combat.reset()
	game.session.stamina = 100.0
	victim.position = Vector3.RIGHT
	victim.stun_time = 0.1
	victim.knock_down(2.0)
	victim.cooldown = 4.0
	combat.push()
	check(is_equal_approx(victim.knockdown_time, 2.0) and is_equal_approx(victim.cooldown, 4.0), "shorter push never shortens existing knockdown or attack cooldown")
	combat.reset()
	victim.position = Vector3(0.1, 0, 0)
	victim.knockdown_time = 0.0
	victim.stun_time = 0.9
	victim.cooldown = 0.1
	await frames(2)
	combat.shoot()
	check(is_equal_approx(victim.cooldown, 0.1) and is_equal_approx(victim.stun_time, 0.9), "standing stun does not gain new attack recovery penalty")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	var special = enemy(Vector3.RIGHT, "special")
	special.stun_time = 0.6
	special.attack_pending = true
	special.attack_time = 0.5
	await frames(2)
	combat.reset()
	game.session.stamina = 100.0
	combat.push()
	check(is_equal_approx(special.knockdown_time, 0.3) and is_equal_approx(special.cooldown, 0.9) and not special.attack_pending, "early special interruption keeps original fall cap and overlapping recovery")
	combat.reset()
	special.knockdown_time = 0.0
	special.stun_time = 0.0
	special.cooldown = 0.1
	special.attack_pending = true
	special.attack_time = 0.2
	combat.push()
	check(special.knockdown_time == 0.0 and is_equal_approx(special.cooldown, 0.1) and special.attack_pending, "resisted late special push adds no recovery")
	game.enemies.erase(special)
	special.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func unavailable_execution_checks() -> void:
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	for scenario: String in ["killed", "removed", "queued", "escaped"]:
		combat.reset()
		game.session.stamina = 100.0
		var victim = enemy(Vector3.RIGHT)
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		combat.contextual()
		check(combat.mode == "stealth", "stealth commits before external target change: " + scenario)
		combat.tick(0.2)
		game.last_noise_radius = 2.0
		match scenario:
			"killed": game.damage_enemy(victim, victim.health)
			"removed": game.enemies.erase(victim)
			"queued": victim.queue_free()
			"escaped": victim.position = Vector3(4, 0, 0)
		if scenario == "removed":
			combat.interrupt()
		else:
			combat.tick(1.0)
		check(combat.mode == "idle" and combat.action_target == null and game.player.attack_time == 0.0, "external target change clears execution pose: " + scenario)
		check(game.session.weapon_durability("melee") == 100.0 and game.session.stamina == 90.0 and not sound_is("execution_finish") and not burst_visible(), "external target change keeps cost but no wear or false kill cue: " + scenario)
		if scenario == "escaped":
			check(game.last_noise_radius == 12.0 and not combat.feedback_text.contains("alvo indisponível"), "living escaped victim retains noisy interruption")
		else:
			check(game.last_noise_radius == 2.0 and combat.feedback_text.contains("alvo indisponível"), "unavailable victim creates no phantom interruption noise: " + scenario)
		var previous_noise: float = game.last_noise_radius
		combat.interrupt()
		check(game.last_noise_radius == previous_noise, "duplicate interruption cannot emit extra noise: " + scenario)
		game.enemies.erase(victim)
		if not victim.is_queued_for_deletion():
			victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func struggle_rescue_checks() -> void:
	game.session = SessionFixture.new()
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	for route: String in ["tick", "input", "interrupt", "map", "pause", "dead"]:
		combat.reset()
		game.session.stamina = 100.0
		var victim = enemy(Vector3.RIGHT)
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		combat.contextual()
		combat.interrupt()
		for _i in range(4):
			combat.contextual()
		check(combat.mode == "struggle" and combat.struggle_presses == 4, "struggle awaits last press before rescue: " + route)
		if route == "dead":
			game.damage_enemy(victim, victim.health)
		else:
			victim.knock_down(0.7)
		game.last_noise_radius = 7.0
		match route:
			"input": combat.contextual()
			"interrupt", "dead": combat.interrupt()
			"map":
				game.map_open = true
				combat.tick(3.1)
				game.map_open = false
			"pause":
				game.paused = true
				combat.tick(3.1)
				check(combat.mode == "struggle" and combat.action_remaining == 3.0, "pause freezes struggle even when rescue is pending")
				game.paused = false
				combat.tick(0.01)
			_: combat.tick(3.1)
		check(combat.mode == "idle" and combat.action_target == null and combat.struggle_presses == 0 and game.player.attack_time == 0.0, "external rescue clears struggle and pose: " + route)
		check(combat.feedback_text.contains("Disputa encerrada") and not combat.feedback_text.contains("perdida") and not sound_is("push_contact") and not burst_visible(), "rescue has no false victory or timeout cue: " + route)
		check(game.session.stamina == 90.0 and game.session.weapon_durability("melee") == 100.0 and game.last_noise_radius == 7.0 and combat.effort_remaining >= 0.6, "rescue preserves cost and effort without extra noise or wear: " + route)
		if route != "dead":
			check(is_equal_approx(victim.knockdown_time, 0.7) and combat.melee_cooldown >= 0.5, "rescue preserves ally fall and prevents immediate execution: " + route)
			combat.contextual()
			check(combat.mode == "idle" and game.session.stamina == 90.0, "extra context press during rescue recovery cannot start execution: " + route)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func stealth_fall_checks() -> void:
	game.session = SessionFixture.new()
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": true}
	for route: String in ["quiet", "alerted", "interrupt", "map", "pause", "weapon"]:
		combat.reset()
		game.session = SessionFixture.new()
		var victim = enemy(Vector3.RIGHT)
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		combat.contextual()
		combat.tick(0.2)
		check(combat.mode == "stealth", "standing stealth committed before external fall: " + route)
		victim.knock_down(2.0)
		if route != "quiet":
			victim.alert_state = "chase"
		game.last_noise_radius = 7.0
		match route:
			"interrupt": combat.interrupt()
			"map":
				game.map_open = true
				combat.tick(1.0)
				game.map_open = false
			"pause":
				game.paused = true
				combat.tick(1.0)
				check(combat.mode == "stealth", "pause defers stealth cancellation")
				game.paused = false
				combat.tick(1.0)
			"weapon":
				game.session.weapons.melee.id = "replacement"
				combat.tick(1.0)
			_: combat.tick(1.0)
		check(combat.mode == "idle" and combat.action_target == null and game.player.attack_time == 0.0, "external fall cancels stealth before kill or struggle: " + route)
		check(victim.active and victim.health == victim.max_health and is_equal_approx(victim.knockdown_time, 2.0), "external fall preserves ally control and victim health: " + route)
		check(game.session.stamina == 90.0 and game.session.weapon_durability("melee") == 100.0 and game.last_noise_radius == 7.0, "stealth cancellation retains effort but no extra wear or noise: " + route)
		check(combat.feedback_text.contains("alvo derrubado") and not sound_is("execution_finish") and not burst_visible() and combat.effort_remaining >= 0.6, "stealth cancellation reports actual outcome without kill cue: " + route)
		combat.contextual()
		check(combat.mode == "idle" and combat.melee_cooldown >= 0.5 and game.session.stamina == 90.0, "stealth cancellation prevents accidental immediate finish: " + route)
		combat.tick(0.5)
		combat.contextual()
		check(combat.mode == "finish" and game.session.stamina == 80.0, "new explicit finish can commit after recovery: " + route)
		combat.tick(1.0)
		check(not victim.active and game.session.weapon_durability("melee") == 92.0 and game.last_noise_radius == 1.8, "explicit finish resolves once with normal cost: " + route)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func incapacitated_owner_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.controlled_locally = false
	for scenario: String in ["stealth_tick", "stealth_interrupt", "finish", "struggle_lethal", "struggle_rescue", "reload", "heavy"]:
		game.session = SessionFixture.new()
		game.player.active = true
		game.player.health = 100
		game.player.stun_time = 0.0
		game.player.network_input = {"crouch": true}
		combat.reset()
		combat.magazine = 1
		var victim = enemy(Vector3.RIGHT)
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		match scenario:
			"reload": combat.reload()
			"heavy":
				game.session.skills = {"combat_heavy": true}
				combat.attack_pressed()
				combat.tick(0.4)
				combat.attack_released()
			"finish":
				victim.knock_down(2.0)
				combat.contextual()
			_:
				combat.contextual()
				if scenario.begins_with("struggle"):
					combat.interrupt()
					combat.contextual()
		combat.tick(0.1)
		check(combat.mode != "idle" or combat.reload_remaining > 0.0 or combat.swing_pending, "action pending before incapacitation: " + scenario)
		var stamina: float = game.session.stamina
		var cooldown: float = combat.melee_cooldown
		var effort: float = combat.effort_remaining
		var heavy: bool = combat.heavy_recovery
		var aim: float = combat.spread
		game.last_noise_radius = 7.0
		if scenario == "struggle_lethal":
			game.player.take_damage(100)
			check(not game.player.active and game.session.health == 0.0, "actual lethal damage incapacitates survivor")
		else:
			game.player.active = false
		if scenario == "struggle_rescue":
			victim.knock_down(0.7)
		check(combat.prompt().contains("sobrevivente incapacitado"), "inactive HUD hides stale action: " + scenario)
		if scenario in ["stealth_interrupt", "struggle_rescue"]:
			combat.interrupt()
		else:
			combat.tick(3.1)
		check(combat.mode == "idle" and combat.action_target == null and combat.struggle_presses == 0 and combat.reload_remaining == 0.0 and combat.swing_remaining == 0.0 and game.player.attack_time == 0.0, "incapacitation clears pending action and pose: " + scenario)
		check(victim.active and victim.health == victim.max_health and game.last_noise_radius == 7.0 and not sound_is("execution_finish") and not burst_visible(), "incapacitation produces no phantom contact or noise: " + scenario)
		check(game.session.stamina == stamina and game.session.weapon_durability("melee") == 100.0 and combat.magazine == 1 and game.session.inventory.ammo == 12, "incapacitation never refunds effort or transfers ammo: " + scenario)
		check(is_equal_approx(combat.melee_cooldown, cooldown) and combat.heavy_recovery == heavy and is_equal_approx(combat.spread, aim) and combat.effort_remaining >= maxf(effort, 0.6) - 0.0001, "incapacitation retains committed recovery at cancellation boundary: " + scenario)
		var retained: float = combat.effort_remaining
		combat.interrupt()
		check(is_equal_approx(combat.effort_remaining, retained), "duplicate inactive callback does not restart recovery: " + scenario)
		combat.tick(4.0)
		check(combat.provisions_blocked(), "inactive survivor cannot recover vigor after timers expire: " + scenario)
		game.player.active = true
		game.player.health = 100
		game.player.stun_time = 0.0
		game.session.health = 100.0
		check(not combat.provisions_blocked() and combat.mode == "idle", "revived survivor has no stale action after recovery: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func stunned_recovery_checks() -> void:
	var combat = game.combat
	game.session = SessionFixture.new()
	game.player.active = true
	game.player.health = 100
	game.player.stun_time = 0.0
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.controlled_locally = false
	game.player.network_input = {}
	combat.reset()
	combat.magazine = 2
	game.session.stamina = 50.0
	game.player.take_damage(5)
	check(game.session.health == 95.0 and game.player.stun_time > 0.0 and combat.effort_remaining == 0.0, "idle damage sets actor stun without inventing combat effort")
	check(combat.provisions_blocked(), "idle stun blocks provisions and vigor regeneration")
	for detailed: bool in [false, true]:
		var hint: String = combat.prompt(detailed)
		check(hint.contains("Atordoado") and hint.contains("recuperação de vigor bloqueada") and not hint.contains("Tiro pronto") and not hint.contains("[Q]"), "stun HUD exposes recovery block without ready actions: " + str(detailed))
	combat.attack_pressed()
	combat.shoot()
	combat.reload()
	combat.dodge()
	combat.push()
	check(combat.magazine == 2 and combat.reload_remaining == 0.0 and combat.mode == "idle" and combat.swing_remaining == 0.0 and combat.dodge_remaining == 0.0 and game.session.stamina == 50.0, "idle stun rejects all paid combat actions")
	var actor_stun: float = game.player.stun_time
	combat.tick(1.0)
	check(game.player.stun_time == actor_stun and combat.provisions_blocked(), "combat tick does not advance actor-owned stun clock")
	game.player.stun_time = 0.0
	check(not combat.provisions_blocked() and combat.prompt().contains("Tiro pronto"), "stun expiry immediately restores idle readiness")
	combat.reload()
	game.player.take_damage(5)
	check(combat.prompt().contains("Atordoado") and combat.prompt().contains("Recarga cancelada") and combat.provisions_blocked(), "stun HUD retains reload cancellation outcome")
	game.player.stun_time = 0.0
	check(combat.provisions_blocked(), "stun expiry cannot bypass outstanding reload recovery")
	combat.tick(0.6)
	check(not combat.provisions_blocked() and combat.magazine == 2 and game.session.inventory.ammo == 12, "reload effort expires without transferring ammunition")
	combat.reset()
	combat.effort_remaining = 0.1
	game.player.stun_time = 0.3
	game.paused = true
	combat.tick(1.0)
	check(is_equal_approx(combat.effort_remaining, 0.1) and game.player.stun_time == 0.3 and combat.provisions_blocked(), "pause preserves independent effort and stun timers")
	game.paused = false
	combat.tick(0.1)
	check(combat.effort_remaining == 0.0 and combat.provisions_blocked(), "effort expiry cannot bypass longer stun")
	game.player.stun_time = 0.0
	check(not combat.provisions_blocked(), "both recovery gates release after expiry")
	var victim = enemy(Vector3.RIGHT)
	victim.aim_direction = Vector3.RIGHT
	game.player.network_input = {"crouch": true}
	await frames(2)
	combat.contextual()
	combat.interrupt()
	combat.contextual()
	game.player.take_damage(5)
	check(combat.mode == "struggle" and combat.struggle_presses == 1 and combat.prompt().contains("atordoado (1/5)") and not combat.prompt().contains("pressione [E]"), "stunned struggle shows progress without unavailable input shortcut")
	combat.contextual()
	combat.tick(0.2)
	check(combat.struggle_presses == 1 and is_equal_approx(combat.action_remaining, 2.8) and combat.provisions_blocked(), "stun blocks struggle input but does not freeze deadline")
	game.player.stun_time = 0.0
	check(combat.prompt().contains("pressione [E]") and combat.provisions_blocked(), "struggle shortcut returns after stun without enabling vigor recovery")
	for _i in range(4): combat.contextual()
	check(combat.mode == "idle" and combat.prompt().contains("Disputa vencida") and combat.provisions_blocked(), "resumed struggle completes normally with effort recovery")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func provisions_authority_checks() -> void:
	var combat = game.combat
	game.session = SessionFixture.new()
	game.player.active = true
	game.player.stun_time = 0.0
	game.player.sprinting = false
	game.player.velocity = Vector3.ZERO
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	combat.reset()
	combat.magazine = 1
	game.session.stamina = 50.0
	check(not combat.provisions_blocked(), "idle authoritative survivor may consume and recover")
	game.inventory_open = true
	check(not combat._available() and not combat.provisions_blocked(), "ordinary inventory panel blocks attacks but permits provisions")
	game.inventory_open = false
	game.map_open = true
	check(not combat._available() and not combat.provisions_blocked(), "non-pausing map preserves idle provisions")
	game.map_open = false
	for pause_kind: String in ["pause", "skills"]:
		game.paused = pause_kind == "pause"
		game.skills_open = pause_kind == "skills"
		check(combat.provisions_blocked(), "paused simulation blocks provisions: " + pause_kind)
		combat.tick(1.0)
		check(game.session.stamina == 50.0 and combat.effort_remaining == 0.0, "paused query does not invent recovery cost: " + pause_kind)
		game.paused = false
		game.skills_open = false
		check(not combat.provisions_blocked(), "idle provisions resume after simulation pause: " + pause_kind)
	game.authoritative = false
	check(combat.provisions_blocked() and not combat.authority_action_invalidated, "idle replica cannot authorize provisions or invalidate nonexistent action")
	game.authoritative = true
	check(not combat.provisions_blocked(), "idle authority regain permits provisions without reconciliation delay")
	combat.reload()
	var remaining: float = combat.reload_remaining
	game.authoritative = false
	check(combat.provisions_blocked() and combat.authority_action_invalidated, "provisions query observes authority loss during reload")
	check(combat.reload_remaining == remaining and combat.magazine == 1 and game.session.inventory.ammo == 12, "replica provisions query never mutates reload or ammunition")
	game.authoritative = true
	check(combat.provisions_blocked(), "restored authority blocks provisions before reconciliation")
	combat.tick(3.0)
	check(combat.reload_remaining == 0.0 and combat.magazine == 1 and game.session.inventory.ammo == 12 and combat.provisions_blocked(), "reconciliation cancels reload and preserves effort gate")
	combat.tick(0.6)
	check(not combat.provisions_blocked(), "provisions resume after cancelled reload recovery")
	var victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.reset()
	game.session.skills.combat_counter = true
	game.session.stamina = 100.0
	combat.dodge()
	combat.receive_attack(victim, 12)
	combat.tick(0.6)
	check(combat.counter_remaining > 0.0 and combat.effort_remaining == 0.0 and not combat.provisions_blocked(), "uncommitted counter alone does not prevent idle provisions")
	game.authoritative = false
	check(combat.provisions_blocked() and combat.authority_action_invalidated, "replica query invalidates uncommitted counter even without effort")
	game.authoritative = true
	check(combat.provisions_blocked(), "unreconciled counter cannot authorize provisions")
	combat.tick(0.01)
	check(combat.counter_remaining == 0.0 and not combat.provisions_blocked(), "counter reconciliation clears stale gate without new effort")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func blocked_panel_hint_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	for scenario: String in ["charge", "reload", "counter", "struggle", "finish", "heavy", "feedback"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 1
		game.player.network_input = {}
		var victim = enemy(Vector3.RIGHT, "runner")
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		match scenario:
			"charge", "heavy":
				game.session.skills.combat_heavy = true
				combat.attack_pressed()
				combat.tick(0.4)
				if scenario == "heavy":
					combat.attack_released()
			"reload": combat.reload()
			"counter":
				game.session.skills.combat_counter = true
				combat.dodge()
				combat.receive_attack(victim, 12)
			"struggle":
				game.player.network_input = {"crouch": true}
				combat.contextual()
				combat.interrupt()
				combat.contextual()
			"finish":
				victim.knock_down(2.0)
				combat.contextual()
			"feedback": combat.push()
		var old_mode: String = combat.mode
		var old_action: float = combat.action_remaining
		var old_reload: float = combat.reload_remaining
		var old_swing: float = combat.swing_remaining
		var old_stamina: float = game.session.stamina
		var old_feedback: String = combat.feedback_text
		for panel: String in ["inventory", "map", "pause", "skills"]:
			game.inventory_open = panel == "inventory"
			game.map_open = panel == "map"
			game.paused = panel == "pause"
			game.skills_open = panel == "skills"
			var hint: String = combat.prompt()
			var detailed: String = combat.prompt(true)
			check(hint.contains("controles bloqueados") and detailed.contains("controles bloqueados") and not hint.contains("Solte [Espaço]") and not hint.contains("pressione [E]") and not hint.contains("prepare o contra-ataque") and not detailed.contains("Tiro pronto"), "blocked panel suppresses unusable combat hints: " + scenario + "/" + panel)
			check(hint.contains("Combate pausado") == (panel in ["pause", "skills"]) and ThemeDB.fallback_font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x <= 590.0, "blocked HUD distinguishes pause and fits label: " + scenario + "/" + panel)
			if scenario == "struggle":
				check(hint.contains("Disputa (1/5)") and hint.contains("3.0s"), "blocked struggle retains progress and deadline: " + panel)
			if scenario == "heavy":
				check(hint.contains("Recuperando golpe pesado"), "blocked heavy HUD retains committed recovery: " + panel)
			if not old_feedback.is_empty():
				check(detailed.contains(old_feedback), "blocked detailed HUD retains confirmed feedback: " + scenario + "/" + panel)
			check(combat.mode == old_mode and combat.action_remaining == old_action and combat.reload_remaining == old_reload and combat.swing_remaining == old_swing and game.session.stamina == old_stamina and combat.feedback_text == old_feedback, "HUD query does not mutate pending action: " + scenario + "/" + panel)
		game.inventory_open = false
		game.map_open = false
		game.paused = false
		game.skills_open = false
		check(not combat.prompt().contains("controles bloqueados") and not combat.prompt().contains("Combate pausado"), "closing panel restores ordinary combat hint: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func reload_interruption_cause_checks() -> void:
	var combat = game.combat
	for scenario: String in ["direct", "damage", "map", "inventory", "stun", "restored", "ordinary"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 1
		game.player.active = true
		game.player.health = 100
		game.player.stun_time = 0.0
		game.player.sprinting = false
		combat.reload()
		combat.tick(0.1)
		combat.effort_remaining = 1.25
		check(combat.reload_remaining > 0.0, "interruption cause fixture has pending reload: " + scenario)
		var original: Dictionary = game.session.weapons.firearm.duplicate(true)
		if scenario != "ordinary":
			game.session.weapons.firearm = {}
		if scenario == "restored":
			combat.prompt()
			game.session.weapons.firearm = original
		match scenario:
			"damage":
				game.player.take_damage(5)
			"map":
				game.map_open = true
				combat.tick(0.1)
			"inventory":
				game.inventory_open = true
				combat.tick(0.1)
			"stun":
				game.player.stun_time = 0.5
				combat.tick(0.1)
			_:
				combat.interrupt()
		var reason: String = "ação interrompida" if scenario == "ordinary" else "arma alterada"
		check(combat.feedback_text.contains(reason) and combat.prompt(true).contains(reason), "reload cancellation retains actual equipment cause: " + scenario)
		check(combat.reload_remaining == 0.0 and combat.reload_weapon_id.is_empty() and combat.magazine == 1 and game.session.inventory.ammo == 12 and combat.effort_remaining == 1.25, "reload cause cancellation preserves resources and recovery: " + scenario)
		check(not sound_is("reload_open", "ReloadHandlingAudio") and not sound_is("reload_click", "ReloadHandlingAudio") and not is_instance_valid(combat.firearm_pose_sprite), "reload cause cancellation retires handling: " + scenario)
		var notice: String = combat.feedback_text
		combat.interrupt()
		check(combat.feedback_text == notice and combat.feedback_remaining == 0.75 and combat.effort_remaining == 1.25, "duplicate interruption preserves precise cancellation: " + scenario)
		game.map_open = false
		game.inventory_open = false
		game.player.stun_time = 0.0
		game.session.weapons.firearm = original
		combat.reload()
		combat.tick(2.2)
		check(combat.magazine == 4 and game.session.inventory.ammo == 9 and sound_is("reload_click", "ReloadHandlingAudio"), "fresh reload succeeds after combined interruption: " + scenario)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4
	game.player.health = 100

func invalid_equipment_presentation_checks() -> void:
	var combat = game.combat
	for scenario: String in ["reload_render", "reload_paused_render", "reload_paused_tick", "reload_input", "charge_render", "light_paused_render", "finish_paused_hud", "stealth_stun_hud"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 2
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		game.player.controlled_locally = false
		game.player.network_input = {"crouch": scenario == "stealth_stun_hud"}
		var victim = enemy(Vector3.RIGHT, "runner")
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		var firearm: bool = scenario.begins_with("reload")
		if firearm:
			combat.shoot()
			combat.reload()
			check(sound_is("firearm_shot") and sound_is("reload_open", "ReloadHandlingAudio") and is_instance_valid(combat.firearm_pose_sprite), "invalid equipment fixture retains independent shot and reload: " + scenario)
		else:
			match scenario:
				"charge_render":
					game.session.skills.combat_heavy = true
					combat.attack_pressed()
				"light_paused_render":
					combat.attack_pressed()
				"finish_paused_hud":
					victim.knock_down(3.5)
					combat.contextual()
				"stealth_stun_hud":
					combat.contextual()
			check(combat._has_pending_action(), "invalid equipment fixture has pending melee: " + scenario)
		var kind: String = "firearm" if firearm else "melee"
		var original: Dictionary = game.session.weapons[kind].duplicate(true)
		var health: int = victim.health
		var stamina: float = game.session.stamina
		var ammo: int = combat.magazine
		var reload_before: float = combat.reload_remaining
		var swing_before: float = combat.swing_remaining
		var action_before: float = combat.action_remaining
		var charge_before: float = combat.charge_elapsed
		var mode_before: String = combat.mode
		game.session.weapons[kind] = {}
		game.paused = scenario.contains("paused")
		game.player.stun_time = 0.5 if scenario == "stealth_stun_hud" else 0.0
		if scenario == "reload_input":
			combat.shoot()
		elif scenario == "reload_paused_tick":
			combat.tick(0.0)
		elif scenario.ends_with("render"):
			combat._process(0.0)
		else:
			check(combat.prompt().contains("arma alterada") and combat.prompt(true).contains("arma alterada") and not combat.prompt().contains("pendente"), "blocked HUD reports invalid equipment rather than stale progress: " + scenario)
		if scenario.ends_with("render") or scenario == "reload_paused_tick":
			if firearm:
				check(not is_instance_valid(combat.firearm_pose_sprite) and not sound_is("reload_open", "ReloadHandlingAudio") and sound_is("firearm_shot") and burst_visible() and combat.shot_trail.visible, "invalid reload presentation retires handling but preserves resolved shot: " + scenario)
			else:
				check(not combat.melee_pose_requested and not combat.melee_pose_owned, "invalid melee presentation releases stale pose: " + scenario)
		check(combat.mode == mode_before and combat.reload_remaining == reload_before and combat.swing_remaining == swing_before and combat.action_remaining == action_before and combat.charge_elapsed == charge_before and game.session.stamina == stamina, "equipment observation leaves gameplay frozen: " + scenario)
		game.session.weapons[kind] = original
		game.paused = false
		game.player.stun_time = 0.0
		check(combat.prompt().contains("arma alterada"), "equipment observation remains latched after return: " + scenario)
		combat.tick(3.0)
		check(not combat._has_pending_action() and combat.feedback_text.to_lower().contains("arma alterada") and combat.magazine == ammo and game.session.inventory.ammo == 12 and victim.health == health and game.session.stamina == stamina, "invalidated equipment cancels without new contact or transfer: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func temporary_equipment_checks() -> void:
	var combat = game.combat
	game.player.controlled_locally = false
	for scenario: String in ["reload", "charge", "light", "heavy", "finish", "stealth", "paused_reload"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 1
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		game.player.network_input = {"crouch": scenario == "stealth"}
		var victim = enemy(Vector3.RIGHT, "runner")
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		match scenario:
			"reload", "paused_reload":
				combat.reload()
			"charge", "heavy":
				game.session.skills.combat_heavy = true
				combat.attack_pressed()
				if scenario == "heavy":
					combat.tick(0.4)
					combat.attack_released()
			"light":
				combat.attack_pressed()
			"finish":
				victim.knock_down(3.5)
				combat.contextual()
			"stealth":
				combat.contextual()
		check(combat._has_pending_action(), "temporary equipment fixture has pending action: " + scenario)
		var kind: String = "firearm" if scenario.contains("reload") else "melee"
		var original: Dictionary = game.session.weapons[kind].duplicate(true)
		var stamina: float = game.session.stamina
		var health: int = victim.health
		var mode_before: String = combat.mode
		var reload_before: float = combat.reload_remaining
		var swing_before: float = combat.swing_remaining
		var action_before: float = combat.action_remaining
		game.session.weapons[kind] = {}
		game.paused = scenario == "paused_reload"
		combat.prompt()
		check(combat.mode == mode_before and combat.reload_remaining == reload_before and combat.swing_remaining == swing_before and combat.action_remaining == action_before, "temporary equipment observation never advances action: " + scenario)
		game.session.weapons[kind] = original
		game.paused = false
		check(combat.prompt().contains("arma alterada") and combat.prompt(true).contains("arma alterada"), "restored weapon never revives invalidated action hint: " + scenario)
		combat.attack_released()
		# Charge release may already cancel synchronously. Inspect the notice
		# at retirement, rather than advancing past its normal lifetime.
		if combat._has_pending_action():
			combat.tick(3.0)
		check(not combat._has_pending_action() and combat.mode == "idle" and combat.feedback_text.to_lower().contains("arma alterada"), "temporary equipment retirement reports cause: " + scenario)
		check(victim.health == health and victim.active and combat.magazine == 1 and game.session.inventory.ammo == 12 and game.session.stamina == stamina and game.session.weapon_durability(kind) == 100.0, "temporary equipment retirement never refunds or resolves: " + scenario)
		combat.tick(1.0)
		if kind == "firearm":
			combat.reload()
			combat.tick(3.0)
			check(combat.magazine == 4 and game.session.inventory.ammo == 9, "fresh restored firearm reload succeeds")
		else:
			victim.knockdown_time = 0.0
			game.session.skills.combat_heavy = false
			combat.attack_pressed()
			combat.tick(0.18)
			check(victim.health == health - 25, "fresh restored melee swing succeeds: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func equipment_hint_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	for scenario: String in ["charge", "light", "heavy", "finish", "stealth", "reload"]:
		for removal: bool in [false, true]:
			game.session = SessionFixture.new()
			combat.reset()
			combat.magazine = 1
			game.player.network_input = {}
			var victim = enemy(Vector3.RIGHT, "runner")
			victim.aim_direction = Vector3.RIGHT
			await frames(2)
			match scenario:
				"charge", "heavy":
					game.session.skills.combat_heavy = true
					combat.attack_pressed()
					combat.tick(0.4)
					if scenario == "heavy": combat.attack_released()
				"light": combat.attack_pressed()
				"finish":
					victim.knock_down(2.0)
					combat.contextual()
				"stealth":
					game.player.network_input = {"crouch": true}
					combat.contextual()
				"reload": combat.reload()
			var kind: String = "firearm" if scenario == "reload" else "melee"
			var other: String = "melee" if kind == "firearm" else "firearm"
			game.session.weapons[other].id = "unrelated-replacement"
			check(not combat.prompt().contains("arma alterada"), "unrelated equipment swap preserves valid action hint: " + scenario)
			var old_mode: String = combat.mode
			var old_swing: float = combat.swing_remaining
			var old_reload: float = combat.reload_remaining
			var old_stamina: float = game.session.stamina
			var old_action: float = combat.action_remaining
			var old_noise: float = game.last_noise_radius
			if removal:
				game.session.weapons[kind] = {}
			else:
				game.session.weapons[kind].id = "replacement"
			var hint: String = combat.prompt()
			var detailed: String = combat.prompt(true)
			check(hint.contains("indisponível • arma alterada") and detailed.contains("indisponível • arma alterada") and not hint.contains("Solte [Espaço]") and not hint.contains("Recarregando") and not hint.contains("preparando impacto"), "invalid equipment binding hides stale progress: " + scenario + "/" + str(removal))
			check(combat.mode == old_mode and combat.swing_remaining == old_swing and combat.reload_remaining == old_reload and combat.action_remaining == old_action and game.session.stamina == old_stamina and game.last_noise_radius == old_noise, "equipment HUD query never resolves pending action: " + scenario)
			combat.tick(3.0)
			check(combat.mode == "idle" and combat.swing_remaining == 0.0 and combat.reload_remaining == 0.0 and victim.health == victim.max_health and game.session.stamina == old_stamina and combat.magazine == 1 and game.session.inventory.ammo == 12, "invalid equipment cancels without damage, refund or ammo transfer: " + scenario)
			check(combat.feedback_text.to_lower().contains("arma alterada") and not sound_is("execution_finish"), "equipment cancellation reports actual cause: " + scenario)
			game.enemies.erase(victim)
			victim.queue_free()
			await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	var victim = enemy(Vector3.RIGHT, "runner")
	victim.aim_direction = Vector3.RIGHT
	game.player.network_input = {"crouch": true}
	await frames(2)
	combat.contextual()
	combat.interrupt()
	game.session.weapons.melee = {}
	check(combat.mode == "struggle" and combat.prompt().contains("pressione [E]") and not combat.prompt().contains("arma alterada"), "live struggle remains weapon independent")
	for _i in range(5): combat.contextual()
	check(combat.mode == "idle" and victim.knockdown_time >= 2.5, "unequipped survivor can still escape struggle")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	game.player.network_input = {}
	victim = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.attack_pressed()
	combat.tick(0.18)
	var outcome: String = combat.feedback_text
	var health: int = victim.health
	game.session.weapons.melee = {}
	check(not combat.swing_pending and combat.swing_remaining > 0.0 and combat.prompt().contains(outcome) and not combat.prompt().contains("arma alterada"), "equipment removal after contact preserves confirmed outcome")
	combat.tick(0.2)
	check(victim.health == health and combat.swing_remaining == 0.0 and combat.feedback_text == outcome, "resolved swing finishes without repeat contact")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func pending_target_hint_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	for scenario: String in ["finish", "stealth", "struggle", "counter_window", "counter_swing"]:
		for change: String in ["removed", "inactive", "queued", "distant", "downed"]:
			if change == "downed" and scenario.begins_with("counter"):
				continue
			game.session = SessionFixture.new()
			combat.reset()
			combat.magazine = 4
			game.player.network_input = {}
			var victim = enemy(Vector3.RIGHT, "runner")
			victim.aim_direction = Vector3.RIGHT
			await frames(2)
			if scenario.begins_with("counter"):
				game.session.skills.combat_counter = true
				combat.dodge()
				combat.receive_attack(victim, 12)
				if scenario == "counter_swing":
					combat.tick(0.31)
					combat.attack_pressed()
			else:
				if scenario == "finish":
					victim.knock_down(2.0)
				else:
					game.player.network_input = {"crouch": true}
				combat.contextual()
				if scenario == "struggle":
					combat.interrupt()
					combat.contextual()
			var old_mode: String = combat.mode
			var old_action: float = combat.action_remaining
			var old_swing: float = combat.swing_remaining
			var old_counter: float = combat.counter_remaining
			var old_stamina: float = game.session.stamina
			var old_noise: float = game.last_noise_radius
			var old_presses: int = combat.struggle_presses
			match change:
				"removed": game.enemies.erase(victim)
				"inactive": victim.active = false
				"queued": victim.queue_free()
				"distant": victim.position = Vector3.RIGHT * 3.0
				"downed": victim.knock_down(3.0)
			var expected: String = "atacante indisponível" if scenario.begins_with("counter") else "alvo indisponível"
			if change == "downed":
				expected = "Finalizando" if scenario == "finish" else "alvo já derrubado"
			elif change == "distant" and scenario.begins_with("counter"):
				expected = "aproxime-se e mire"
			var hint: String = combat.prompt()
			check(hint.contains(expected) and combat.prompt(true).contains(expected), "pending target hint reflects current eligibility: " + scenario + "/" + change)
			check(combat.mode == old_mode and combat.action_remaining == old_action and combat.swing_remaining == old_swing and combat.counter_remaining == old_counter and combat.struggle_presses == old_presses and game.session.stamina == old_stamina and game.last_noise_radius == old_noise, "target preview is read only: " + scenario + "/" + change)
			if scenario == "counter_swing" and change == "distant":
				victim.position = Vector3.RIGHT
				check(combat.prompt() == "Contra-ataque • preparando impacto", "counter anticipation resumes when original attacker returns")
			elif scenario == "counter_swing":
				combat.tick(0.2)
				check(victim.health == victim.max_health and combat.feedback_text.contains("Errou"), "committed counter retains miss and wear rules: " + change)
			elif scenario == "counter_window" and change != "distant":
				combat.tick(0.01)
				check(combat.counter_remaining == 0.0 and combat.counter_target == null, "unavailable window is cleared by tick: " + change)
			elif not scenario.begins_with("counter") and not (scenario == "finish" and change == "downed"):
				combat.tick(3.1)
				check(combat.mode == "idle" and combat.action_target == null and victim.health == victim.max_health, "execution preview does not alter cancellation outcome: " + scenario + "/" + change)
			game.enemies.erase(victim)
			if not victim.is_queued_for_deletion(): victim.queue_free()
			await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	game.player.network_input = {"crouch": true}
	var victim = enemy(Vector3.RIGHT, "runner")
	victim.aim_direction = Vector3.RIGHT
	await frames(2)
	combat.contextual()
	victim.alert_state = "chase"
	check(combat.prompt().contains("alvo alertado") and combat.mode == "stealth", "alerted victim preview does not prematurely start struggle")
	combat.tick(0.01)
	check(combat.mode == "struggle" and combat.prompt().contains("pressione [E]"), "alerted stealth still transitions to struggle on tick")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	game.player.network_input = {}
	combat.reset()
	combat.magazine = 4

func temporary_target_retirement_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	for scenario: String in ["finish", "stealth", "struggle", "counter_window", "counter_swing"]:
		for observer: String in ["hud", "paused_tick", "inactive_hud", "detached_hud"]:
			game.session = SessionFixture.new()
			combat.reset()
			game.player.network_input = {}
			var victim = enemy(Vector3.RIGHT, "runner")
			victim.aim_direction = Vector3.RIGHT
			await frames(2)
			if scenario.begins_with("counter"):
				game.session.skills.combat_counter = true
				combat.dodge()
				combat.receive_attack(victim, 12)
				combat.tick(0.31)
				if scenario == "counter_swing": combat.attack_pressed()
			else:
				if scenario == "finish": victim.knock_down(2.0)
				else: game.player.network_input = {"crouch": true}
				combat.contextual()
				if scenario == "struggle":
					combat.interrupt()
					for i in range(4): combat.contextual()
			var label: String = scenario + "/" + observer
			var old_mode: String = combat.mode
			var old_action: float = combat.action_remaining
			var old_swing: float = combat.swing_remaining
			var old_counter: float = combat.counter_remaining
			var old_stamina: float = game.session.stamina
			var old_noise: float = game.last_noise_radius
			var old_wear: float = game.session.weapon_durability("melee")
			var old_down: float = victim.knockdown_time
			check((combat.swing_pending and combat.swing_kind == "counter") if scenario == "counter_swing" else old_counter > 0.0 if scenario == "counter_window" else old_mode == scenario, "temporary target fixture commits expected action: " + label)
			var parent: Node = victim.get_parent()
			match observer:
				"inactive_hud": victim.active = false
				"detached_hud": parent.remove_child(victim)
				_: game.enemies.erase(victim)
			if observer != "paused_tick": combat.prompt()
			else:
				game.paused = true
				combat.tick(0.1)
				game.paused = false
			check(combat.mode == old_mode and combat.action_remaining == old_action and combat.swing_remaining == old_swing and combat.counter_remaining == old_counter and game.session.stamina == old_stamina and game.last_noise_radius == old_noise, "observed retirement preserves clocks and costs until resolution: " + label)
			match observer:
				"inactive_hud": victim.active = true
				"detached_hud":
					parent.add_child(victim)
					victim.set_physics_process(false)
				_: game.enemies.append(victim)
			check(combat.prompt().contains("indisponível") and combat.prompt(true).contains("indisponível"), "restored target cannot revive retired hint: " + label)
			var unavailable: String = "atacante indisponível" if scenario.begins_with("counter") else "alvo indisponível"
			for block: String in ["pause", "inventory", "stun"]:
				game.paused = block == "pause"
				game.inventory_open = block == "inventory"
				game.player.stun_time = 1.0 if block == "stun" else 0.0
				var compact: String = combat.prompt()
				var detailed: String = combat.prompt(true)
				var reason: String = "Atordoado" if block == "stun" else "controles bloqueados"
				check(compact.contains(unavailable) and detailed.contains(unavailable) and compact.contains(reason) and detailed.contains(reason), "blocked HUD retains retired target reason: " + label + "/" + block)
				check(not compact.contains("[E]") and not detailed.contains("[E]") and not compact.contains("Janela") and not detailed.contains("Janela") and ThemeDB.fallback_font.get_string_size(compact, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x <= 590.0, "blocked retired hint offers no obsolete input or timer: " + label + "/" + block)
			game.paused = false
			game.inventory_open = false
			game.player.stun_time = 0.0
			check(combat.mode == old_mode and combat.action_remaining == old_action and combat.swing_remaining == old_swing and combat.counter_remaining == old_counter and game.session.stamina == old_stamina and game.last_noise_radius == old_noise, "blocked previews preserve committed action: " + label)
			if scenario == "struggle": combat.contextual()
			else: combat.tick(3.1 if not scenario.begins_with("counter") else 0.2)
			check(victim.health == victim.max_health and victim.knockdown_time == old_down and not sound_is("execution_finish") and not sound_is("melee_counter") and not sound_is("push_contact"), "restored target receives no retired contact: " + label)
			check(combat.mode == "idle" and combat.action_target == null and combat.counter_target == null and not combat.swing_pending and game.session.stamina == old_stamina and game.last_noise_radius == old_noise, "retired action resolves without new cost or noise: " + label)
			check(game.session.weapon_durability("melee") == old_wear - (4.0 if scenario == "counter_swing" else 0.0), "retired target preserves committed miss wear only: " + label)
			combat.reset()
			game.session.stamina = 100.0
			game.session.skills.combat_counter = true
			combat.dodge()
			combat.receive_attack(victim, 12)
			check(combat.counter_remaining > 0.0 and combat.counter_target == victim and not combat.prompt().contains(unavailable), "new dodge can bind the returned live target: " + label)
			game.enemies.erase(victim)
			victim.queue_free()
			await frames(2)
	game.session = SessionFixture.new()
	game.player.network_input = {}
	combat.reset()
	combat.magazine = 4

func dodge_notice_checks() -> void:
	var combat = game.combat
	game.session = SessionFixture.new()
	game.session.skills.combat_counter = true
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	game.player.stun_time = 0.0
	combat.reset()
	var attacker = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	game.session.stamina = game.session.effort_cost("dodge")
	game.notice = ""
	combat.dodge()
	check(game.notice.is_empty() and combat.prompt().contains("Esquivando"), "dodge alone does not announce successful avoidance")
	combat.receive_attack(attacker, 12)
	var remaining: float = combat.counter_remaining
	check(game.notice == "Esquiva perfeita • ataque evitado" and not game.notice.contains("[Espaço]"), "persistent notice confirms event without prematurely advertising shortcut")
	check(combat.prompt().contains("sem vigor") and not combat.prompt().contains("prepare o contra-ataque"), "perfect dodge preparation requires enough vigor")
	combat.attack_pressed()
	check(not combat.swing_pending and combat.counter_remaining == remaining and game.session.stamina == 0.0, "rejected attack during dodge preserves earned opportunity")
	game.session.stamina = 100.0
	game.player.aim_direction = Vector3.LEFT
	check(combat.prompt().contains("mire no atacante") and not combat.prompt().contains("prepare o contra-ataque"), "dodge preparation reports facing restriction")
	game.player.aim_direction = Vector3.RIGHT
	check(combat.prompt().contains("prepare o contra-ataque"), "correct aim and sufficient vigor restore preparation hint")
	var weapon: Dictionary = game.session.weapons.melee.duplicate(true)
	game.session.weapons.melee = {}
	check(combat.prompt().contains("sem arma corpo a corpo") and game.notice == "Esquiva perfeita • ataque evitado", "equipment changes affect live hint but not historical notice")
	game.session.weapons.melee = weapon
	combat.tick(0.28)
	check(not combat.prompt().contains("[Espaço] Contra-atacar"), "dodge end still respects melee recovery")
	combat.tick(0.02)
	check(combat.prompt().contains("[Espaço] Contra-atacar"), "counter shortcut appears only after recovery")
	var stamina: float = game.session.stamina
	var health: int = attacker.health
	var durability: float = game.session.weapon_durability("melee")
	var noise: float = game.last_noise_radius
	var effect: float = combat.impact_fx_remaining
	combat.tick(combat.counter_remaining)
	check(combat.counter_remaining == 0.0 and combat.counter_target == null and combat.prompt().contains("janela de contra-ataque encerrada"), "expired window reports closure without stale shortcut")
	check(game.session.stamina == stamina and attacker.health == health and game.session.weapon_durability("melee") == durability and game.last_noise_radius == noise and combat.impact_fx_remaining == effect, "expiry feedback adds no gameplay cost or impact replay")
	combat.tick(0.75)
	check(not combat.prompt().contains("janela de contra-ataque encerrada"), "expiry feedback has bounded lifetime")
	combat.reset()
	combat.dodge()
	combat.receive_attack(attacker, 12)
	game.enemies.erase(attacker)
	combat.tick(0.01)
	check(combat.dodge_remaining > 0.0 and combat.counter_remaining == 0.0 and combat.prompt().contains("janela de contra-ataque encerrada"), "lost attacker preserves confirmed dodge outcome during remaining movement")
	var second = enemy(Vector3.RIGHT * 1.2, "runner")
	combat.receive_attack(second, 12)
	check(combat.counter_target == null and combat.prompt().contains("janela de contra-ataque encerrada"), "second attacker cannot reopen closed window")
	combat.reset()
	game.session.stamina = 100.0
	combat.dodge()
	combat.receive_attack(second, 12)
	combat.tick(0.31)
	game.session.stamina = 0.0
	combat.attack_pressed()
	var outcome: String = combat.feedback_text
	check(not outcome.is_empty(), "rejected counter reports insufficient effort")
	combat.tick(combat.counter_remaining)
	check(combat.feedback_text == outcome, "window expiry does not overwrite newer action failure")
	game.enemies.erase(second)
	second.queue_free()
	attacker.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func recovery_hint_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.network_input = {}
	for scenario: String in ["light_miss", "heavy_miss", "push_miss", "push_hit", "push_resisted"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 2
		var victim = null
		if scenario == "push_hit":
			victim = enemy(Vector3.RIGHT * 0.7, "walker")
		elif scenario == "push_resisted":
			victim = enemy(Vector3.RIGHT, "special")
		await frames(2)
		if scenario.begins_with("push"):
			combat.push()
		else:
			if scenario == "heavy_miss":
				game.session.skills.combat_heavy = true
			combat.attack_pressed()
			if scenario == "heavy_miss":
				combat.tick(0.4)
				combat.attack_released()
			combat.tick(0.18)
		var label: String = "Recuperando golpe pesado" if scenario == "heavy_miss" else "Recuperação corpo a corpo"
		var remaining: float = maxf(combat.melee_cooldown, combat.swing_remaining)
		var expected: String = "%s %.1fs" % [label, ceilf(remaining * 10.0 - 0.0000001) / 10.0]
		var outcome: String = combat.feedback_text
		var hint: String = combat.prompt()
		var detail: String = combat.prompt(true)
		check(hint.contains(expected) and detail.contains(expected) and hint.contains(outcome), "recovery countdown coexists with confirmed outcome: " + scenario)
		check(ThemeDB.fallback_font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x <= 590.0, "recovery hint fits existing HUD: " + scenario)
		var stamina: float = game.session.stamina
		combat.attack_pressed()
		combat.push()
		combat.dodge()
		check(game.session.stamina == stamina and maxf(combat.melee_cooldown, combat.swing_remaining) == remaining, "recovery hint matches blocked melee inputs: " + scenario)
		if scenario == "light_miss":
			check(detail.contains("Tiro bloqueado durante golpe") and not detail.contains("Tiro pronto"), "follow-through explicitly reports blocked shot")
			combat.tick(0.2)
			check(combat.prompt(true).contains("Tiro pronto") and combat.prompt(true).contains(label), "light follow-through ends before melee recovery and permits firearm")
		elif scenario.begins_with("push"):
			check(detail.contains("Tiro pronto"), "push recovery does not block firearm: " + scenario)
		remaining = maxf(combat.melee_cooldown, combat.swing_remaining)
		combat.tick(remaining - 0.01)
		check(combat.prompt(true).contains(label + " 0.1s") and not combat.prompt(true).contains(label + " 0.0s"), "positive recovery rounds up at boundary: " + scenario)
		combat.tick(0.01)
		check(not combat.prompt(true).contains(label) and combat.melee_cooldown == 0.0 and combat.swing_remaining == 0.0, "exact expiry removes recovery countdown: " + scenario)
		if is_instance_valid(victim):
			game.enemies.erase(victim)
			victim.queue_free()
			await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func action_countdown_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.controlled_locally = false
	for scenario: String in ["reload", "finish", "stealth", "struggle"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 1
		game.player.network_input = {}
		var victim = enemy(Vector3.RIGHT, "runner")
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		if scenario == "reload":
			combat.reload()
		else:
			if scenario == "finish":
				victim.knock_down(2.0)
			else:
				game.player.network_input = {"crouch": true}
			combat.contextual()
			if scenario == "struggle":
				combat.interrupt()
				combat.contextual()
		var remaining: float = combat.reload_remaining if scenario == "reload" else combat.action_remaining
		combat.tick(remaining - 0.14)
		check(combat.prompt().contains("0.2s") and combat.prompt(true).contains("0.2s"), "active countdown rounds up to next tenth: " + scenario)
		combat.tick(0.13)
		check(combat.prompt().contains("0.1s") and combat.prompt(true).contains("0.1s") and not combat.prompt().contains("0.0s"), "last positive interval remains visible: " + scenario)
		var health: int = victim.health
		var ammo: int = int(game.session.inventory.ammo)
		var stamina: float = game.session.stamina
		var durability: float = game.session.weapon_durability("melee")
		var last: float = combat.reload_remaining if scenario == "reload" else combat.action_remaining
		for panel: String in ["pause", "skills"]:
			game.paused = panel == "pause"
			game.skills_open = panel == "skills"
			var hint: String = combat.prompt()
			check(hint.contains("Combate pausado") and hint.contains("0.1s") and combat.prompt(true).contains("0.1s") and not hint.contains("pressione [E]"), "true pause retains frozen countdown without shortcut: " + scenario + "/" + panel)
			combat.tick(1.0)
			check((combat.reload_remaining if scenario == "reload" else combat.action_remaining) == last and combat.magazine == 1 and victim.health == health and game.session.stamina == stamina and game.session.weapon_durability("melee") == durability and int(game.session.inventory.ammo) == ammo, "pause and preview never resolve pending action: " + scenario + "/" + panel)
		game.paused = false
		game.skills_open = false
		if scenario == "struggle":
			game.player.stun_time = 0.2
			game.paused = true
			check(combat.prompt().contains("Combate pausado") and combat.prompt().contains("atordoado (1/5)") and combat.prompt().contains("0.1s"), "paused stun preserves struggle deadline and progress")
			game.paused = false
			check(combat.prompt().contains("atordoado (1/5)") and combat.prompt(true).contains("0.1s"), "live stun preserves positive struggle deadline")
			game.player.stun_time = 0.0
			game.inventory_open = true
			check(combat.prompt().contains("Disputa (1/5)") and combat.prompt().contains("0.1s") and not combat.prompt().contains("Combate pausado"), "ordinary inventory keeps live struggle deadline")
			game.inventory_open = false
		else:
			game.inventory_open = true
			check(not combat.prompt().contains("pendente") and not combat.prompt().contains("Combate pausado"), "ordinary panel does not imply frozen action: " + scenario)
			game.inventory_open = false
		combat.tick(last)
		if scenario == "reload":
			check(combat.reload_remaining == 0.0 and combat.magazine == 4 and int(game.session.inventory.ammo) == ammo - 3 and combat.feedback_text.contains("Recarga concluída"), "reload transfers rounds only at expiry")
		elif scenario == "struggle":
			check(combat.mode == "idle" and combat.feedback_text.contains("Disputa perdida") and victim.health == health, "struggle timeout still resolves normally")
		else:
			check(combat.mode == "idle" and not victim.active and game.session.weapon_durability("melee") == durability - 8.0, "execution resolves once at expiry: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	game.player.network_input = {}
	combat.reset()
	combat.magazine = 4

func charge_counter_countdown_checks() -> void:
	var combat = game.combat
	game.session = SessionFixture.new()
	game.session.skills.combat_heavy = true
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.network_input = {}
	combat.reset()
	combat.attack_pressed()
	var paid: float = game.session.stamina
	check(combat.prompt().contains("para golpe leve") and combat.prompt(true).contains("preparando golpe pesado 0.4s"), "charge displays initial remaining time and early release type")
	combat.tick(0.26)
	check(combat.prompt().contains("preparando golpe pesado 0.2s"), "charge rounds up remaining preparation")
	combat.tick(0.13)
	check(combat.prompt().contains("preparando golpe pesado 0.1s") and not combat.prompt().contains("golpe pesado pronto"), "charge remains unready at last positive interval")
	game.paused = true
	combat.tick(1.0)
	check(combat.prompt().contains("Combate pausado") and combat.prompt().contains("0.1s") and not combat.prompt().contains("Solte [Espaço]") and is_equal_approx(combat.charge_elapsed, 0.39) and game.session.stamina == paid, "paused charge displays frozen preparation without release command")
	game.paused = false
	combat.tick(0.01)
	check(combat.prompt().contains("golpe pesado pronto") and not combat.prompt().contains("0.0s") and not combat.prompt().contains("para golpe leve"), "charge readiness matches exact threshold")
	combat.tick(1.0)
	check(combat.prompt().contains("golpe pesado pronto") and game.session.stamina == paid, "holding ready charge does not add cost")
	combat.attack_released()
	check(combat.swing_kind == "heavy" and combat.swing_pending and game.session.stamina == paid, "ready charge commits heavy attack without extra cost")
	combat.reset()
	game.session.stamina = 100.0
	combat.attack_pressed()
	combat.tick(0.39)
	combat.attack_released()
	check(combat.swing_kind == "normal" and game.session.stamina == 100.0 - game.session.effort_cost("attack"), "early release still settles light attack cost")
	game.session = SessionFixture.new()
	game.session.skills.combat_counter = true
	combat.reset()
	var attacker = enemy(Vector3.RIGHT, "runner")
	await frames(2)
	combat.dodge()
	combat.receive_attack(attacker, 12)
	paid = game.session.stamina
	check(combat.prompt().contains("prepare o contra-ataque") and combat.prompt().contains("Janela 0.7s") and not combat.prompt().contains("[Espaço]"), "earned window shows full duration without premature shortcut")
	combat.tick(0.28)
	check(combat.prompt().contains("Recuperando esquiva 0.1s") and combat.prompt().contains("Janela 0.5s") and not combat.prompt().contains("[Espaço]"), "window and remaining recovery are distinct clocks")
	combat.tick(0.02)
	check(combat.prompt().contains("[Espaço] Contra-atacar") and combat.prompt().contains("Janela 0.4s"), "counter shortcut exposes usable remaining time")
	game.player.aim_direction = Vector3.LEFT
	check(combat.prompt().contains("mire no atacante") and combat.prompt().contains("Janela 0.4s"), "window persists while facing is invalid")
	game.player.aim_direction = Vector3.RIGHT
	game.session.stamina = 0.0
	check(combat.prompt().contains("sem vigor") and combat.prompt().contains("Janela 0.4s"), "window persists while vigor is insufficient")
	game.session.stamina = paid
	var weapon: Dictionary = game.session.weapons.melee.duplicate(true)
	game.session.weapons.melee = {}
	check(combat.prompt().contains("sem arma corpo a corpo") and combat.prompt().contains("Janela 0.4s"), "window persists while weapon is absent")
	game.session.weapons.melee = weapon
	combat.tick(0.39)
	check(combat.prompt().contains("Janela 0.1s") and combat.prompt(true).contains("Janela 0.1s") and not combat.prompt().contains("0.0s"), "counter last positive interval remains visible")
	game.skills_open = true
	combat.tick(1.0)
	check(combat.prompt().contains("Combate pausado") and combat.prompt().contains("Janela 0.1s") and not combat.prompt().contains("[Espaço]") and is_equal_approx(combat.counter_remaining, 0.01), "paused window retains deadline without shortcut")
	game.skills_open = false
	check(ThemeDB.fallback_font.get_string_size(combat.prompt(), HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x <= 590.0 and game.session.stamina == paid and combat.counter_target == attacker, "window hint fits HUD and never consumes opportunity")
	combat.attack_pressed()
	check(combat.swing_kind == "counter" and combat.swing_target == attacker and combat.counter_remaining == 0.0 and not combat.prompt().contains("Janela"), "committed counter consumes window once")
	combat.reset()
	game.session.stamina = 100.0
	combat.dodge()
	combat.receive_attack(attacker, 12)
	combat.tick(0.7)
	check(combat.counter_remaining == 0.0 and not combat.prompt().contains("Janela") and not combat.prompt().contains("[Espaço] Contra-atacar"), "expired window no longer advertises countdown")
	game.enemies.erase(attacker)
	attacker.queue_free()
	await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func simultaneous_hint_checks() -> void:
	var combat = game.combat
	game.session = SessionFixture.new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.network_input = {}
	combat.reset()
	combat.magazine = 2
	var victim = enemy(Vector3.RIGHT, "runner")
	victim.knock_down(3.0)
	await frames(2)
	game.session.weapons.melee.durability = 14.0
	game.session.weapons.firearm.durability = 13.0
	combat._feedback("Disparo • Acerto")
	var hint: String = combat.prompt()
	var detail: String = combat.prompt(true)
	check(hint.begins_with("[Espaço/E] Finalizar") and hint.contains("Tiro pronto") and detail.contains("Munição 2/4"), "contextual shortcut retains independent firearm readiness")
	check(hint.contains("Armas críticas: corpo a corpo e fogo") and prompt_width(hint) <= 590.0, "contextual HUD prioritizes both critical weapons within width")
	check(detail.contains("Disparo • Acerto") and detail.contains("Tiro pronto") and detail.contains("Corpo a corpo 14.0%") and detail.contains("Fogo 13.0%") and detail.contains("Vigor "), "detailed context preserves outcome and resources")
	combat.magazine = 0
	hint = combat.prompt()
	check(hint.contains("[R] Recarregar") and combat.prompt(true).contains("Munição 0/4") and hint.contains("Finalizar") and prompt_width(hint) <= 590.0, "empty firearm remains actionable beside execution")
	combat.magazine = 2
	combat.shot_cooldown = 0.2
	check(combat.prompt().contains("Próximo tiro 0.2s") and not combat.prompt().contains("Tiro pronto"), "context does not misrepresent firearm cooldown")
	combat.shot_cooldown = 0.0
	game.session.stamina = 0.0
	hint = combat.prompt()
	check(hint.contains("Finalização indisponível • sem vigor") and hint.contains("Tiro pronto") and not hint.contains("[Espaço/E]"), "insufficient execution vigor leaves firearm option visible")
	game.session.stamina = 100.0
	var melee: Dictionary = game.session.weapons.melee.duplicate(true)
	var firearm: Dictionary = game.session.weapons.firearm.duplicate(true)
	game.session.weapons.melee = {}
	hint = combat.prompt()
	check(hint.contains("sem arma corpo a corpo") and hint.contains("Tiro pronto") and hint.contains("Fogo 13.0%") and not hint.contains("Corpo a corpo 14.0%"), "missing melee does not hide firearm or show stale durability")
	game.session.weapons.melee = melee
	game.session.weapons.firearm = {}
	check(not combat.prompt().contains("Munição") and not combat.prompt(true).contains("Fogo 13.0%") and combat.prompt().contains("Finalizar"), "missing firearm removes its context information")
	game.session.weapons.firearm = firearm
	game.session.weapons.melee.durability = 100.0
	game.session.weapons.firearm.durability = 100.0
	hint = combat.prompt()
	check(hint.contains("Munição 2/4") and hint.contains("Disparo • Acerto") and not hint.contains("crítica") and prompt_width(hint) <= 590.0, "uncritical context keeps ammo and outcome in available space")
	game.session.weapons.melee.durability = 14.0
	game.session.weapons.firearm.durability = 13.0
	combat.melee_cooldown = 0.2
	hint = combat.prompt()
	check(hint.contains("recuperando golpe") and hint.contains("Recuperação corpo a corpo 0.2s") and hint.contains("Tiro pronto") and prompt_width(hint) <= 590.0, "context recovery and independent shot readiness coexist")
	check(combat.prompt(true).contains("Corpo a corpo 14.0%") and combat.prompt(true).contains("Disparo • Acerto"), "blocked context detailed mode retains critical condition and outcome")
	check(combat.magazine == 2 and combat.melee_cooldown == 0.2 and game.session.stamina == 100.0 and victim.active and combat.mode == "idle", "simultaneous previews do not commit actions")
	game.enemies.erase(victim)
	victim.queue_free()
	await frames(2)
	combat.reset()
	game.session.skills.combat_heavy = true
	combat.attack_pressed()
	combat.tick(0.4)
	combat.attack_released()
	combat.tick(0.18)
	hint = combat.prompt()
	detail = combat.prompt(true)
	check(hint.contains("Recuperando golpe pesado") and hint.contains("Tiro bloqueado") and hint.contains("Armas críticas: corpo a corpo e fogo") and prompt_width(hint) <= 590.0, "heavy recovery keeps firearm lock and critical warning visible")
	check(detail.contains("Tiro bloqueado durante golpe") and detail.contains("Munição 2/4") and detail.contains("Vigor ") and detail.contains("recuperação de vigor bloqueada"), "heavy recovery detailed mode includes actual ammo and vigor")
	combat.tick(combat.melee_cooldown)
	check(combat.prompt(true).contains("Tiro pronto") and not combat.prompt(true).contains("Recuperando golpe pesado"), "recovery expiry restores independent firearm readiness")
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func consecutive_contact_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.stun_time = 0.0
	game.player.network_input = {}
	for scenario: String in ["shot_miss", "shot_hit", "melee_miss", "melee_hit", "push_miss", "push_resist", "dodge", "finish"]:
		game.session = SessionFixture.new()
		game.session.skills.combat_counter = true
		combat.reset()
		combat.magazine = 4
		game.player.aim_direction = Vector3.RIGHT
		var victim = enemy(Vector3.RIGHT, "special" if scenario == "push_resist" else "runner")
		await frames(2)
		combat.shoot()
		var burst = combat.impact_fx
		var trail = combat.shot_trail
		check(burst_visible() and is_instance_valid(trail) and trail.visible and sound_is("shot_impact_flesh", "ShotContactAudio") and victim.health == victim.max_health - 35, "initial shot establishes actual contact: " + scenario)
		var old_position: Vector3 = burst.global_position
		var old_remaining: float = combat.impact_fx_remaining
		combat.shoot()
		check(burst_visible() and trail.visible and combat.impact_fx_remaining == old_remaining and combat.magazine == 3, "rejected second shot preserves prior presentation: " + scenario)
		# Advance simulation without a render frame: old presentation is
		# deliberately still alive when the next outcome is resolved.
		if scenario in ["shot_miss", "shot_hit"]:
			combat.tick(0.4)
			if scenario == "shot_miss":
				game.player.aim_direction = Vector3.LEFT
			combat.shoot()
			check(combat.magazine == 2 and combat.shot_trail == trail and trail.visible, "second shot reuses its ray mesh and consumes one round: " + scenario)
			if scenario == "shot_miss":
				check(not burst_visible() and combat.impact_fx_remaining == 0.0 and combat.feedback_text.contains("Errou") and not sound_is("shot_impact_flesh", "ShotContactAudio"), "miss clears previous shot contact without hiding new ray")
			else:
				check(burst_visible() and combat.impact_fx == burst and is_equal_approx(combat.impact_fx_remaining, 0.14) and victim.health == victim.max_health - 70, "second hit replaces contact and refreshes lifetime")
		elif scenario in ["melee_miss", "melee_hit"]:
			if scenario == "melee_miss":
				game.player.aim_direction = Vector3.LEFT
			combat.attack_pressed()
			check(burst_visible() and trail.visible and burst.global_position == old_position, "melee anticipation preserves earlier shot contact: " + scenario)
			combat.tick(0.18)
			check(not trail.visible and not sound_is("shot_impact_flesh", "ShotContactAudio") and combat.magazine == 3, "melee resolution retires earlier shot presentation: " + scenario)
			if scenario == "melee_miss":
				check(not burst_visible() and combat.feedback_text.contains("Errou") and victim.health == victim.max_health - 35, "melee miss has no stale success effect")
			else:
				check(burst_visible() and combat.impact_fx == burst and is_equal_approx(combat.impact_fx_size, 0.32) and victim.health == victim.max_health - 60, "melee hit reuses burst with correct size and damage")
		elif scenario in ["push_miss", "push_resist"]:
			if scenario == "push_miss":
				game.player.aim_direction = Vector3.LEFT
			combat.push()
			check(not burst_visible() and not trail.visible and not sound_is("shot_impact_flesh", "ShotContactAudio"), "unsuccessful push retires earlier shot contact: " + scenario)
			check(combat.feedback_text.contains("Errou" if scenario == "push_miss" else "Resistiu") and victim.health == victim.max_health - 35 and game.session.stamina == 85.0, "push preserves actual outcome and effort: " + scenario)
		elif scenario == "dodge":
			combat.dodge()
			check(burst_visible() and trail.visible, "unconfirmed dodge preserves previous actual contact")
			combat.receive_attack(victim, 12)
			check(burst_visible() and combat.impact_fx == burst and not trail.visible and not sound_is("shot_impact_flesh", "ShotContactAudio") and is_equal_approx(combat.impact_fx_size, 0.44) and combat.counter_target == victim, "confirmed dodge replaces shot with its own effect")
		else:
			victim.knock_down(3.0)
			combat.contextual()
			check(combat.mode == "finish" and burst_visible() and trail.visible, "pending finish preserves previous actual contact")
			combat.tick(combat.action_remaining)
			check(not victim.active and burst_visible() and combat.impact_fx == burst and not trail.visible and not sound_is("shot_impact_flesh", "ShotContactAudio") and sound_is("execution_finish"), "finished execution replaces earlier shot with kill cue")
		combat._process(0.5)
		check(not burst_visible() and not trail.visible and combat.impact_fx_remaining == 0.0 and combat.shot_trail_remaining == 0.0, "replacement effects still expire independently: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func resisted_push_audio_checks() -> void:
	var combat = game.combat
	for scenario: String in ["push", "melee", "miss", "shot"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 2
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		combat.reload()
		combat.tick(combat.reload_remaining)
		match scenario:
			"push":
				combat.push()
				combat.tick(combat.melee_cooldown)
			"melee":
				combat.attack_pressed()
				combat.tick(1.0)
			"miss":
				game.player.aim_direction = Vector3.LEFT
				combat.push()
				combat.tick(combat.melee_cooldown)
			"shot":
				combat.shoot()
		var voice = combat.combat_audio
		var prior = voice.stream
		var expected: String = {"push": "push_contact", "melee": "melee_light", "miss": "melee_miss", "shot": "firearm_shot"}[scenario]
		check(sound_is(expected) and sound_is("reload_click", "ReloadHandlingAudio"), "resistance fixture retains earlier distinct cues: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		var special = enemy(Vector3.RIGHT, "special")
		game.player.aim_direction = Vector3.RIGHT
		game.session.stamina = 100.0
		var ammo: int = combat.magazine
		combat.push()
		check(combat.feedback_text.contains("Resistiu") and not burst_visible() and special.health == special.max_health and game.session.stamina == 85.0 and combat.magazine == ammo, "resistance keeps real outcome and cost: " + scenario)
		check(voice.stream == (prior if scenario == "shot" else null), "resistance retires stale non-firearm cue without cutting prior shot: " + scenario)
		check(sound_is("reload_click", "ReloadHandlingAudio"), "resistance preserves independent reload confirmation: " + scenario)
		combat.reset()
		check(voice.stream == null and combat.handling_audio.stream == null, "reset clears reused voices after resistance: " + scenario)
		game.enemies.erase(special)
		special.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func reload_audio_transition_checks() -> void:
	var combat = game.combat
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.stun_time = 0.0
	game.player.network_input = {}
	for scenario: String in ["shot", "melee", "restart", "cancel", "no_ammo", "full", "natural_end"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 2
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		combat.shoot()
		var primary = combat.combat_audio
		var contact = combat.contact_audio
		combat.reload()
		var handling = combat.handling_audio
		check(sound_is("firearm_shot") and sound_is("shot_impact_flesh", "ShotContactAudio") and sound_is("reload_open", "ReloadHandlingAudio"), "reload opening layers three independent cues: " + scenario)
		check(combat.magazine == 1 and game.session.inventory.ammo == 12, "opening cue transfers no rounds: " + scenario)
		if scenario == "cancel":
			game.session.weapons.firearm.id = "replacement-firearm"
			combat.tick(0.1)
			check(handling.stream == null and combat.magazine == 1 and game.session.inventory.ammo == 12 and not sound_is("reload_click"), "weapon swap cancels handling without success cue")
			check(primary.stream == combat.SFX_SHOT and contact.stream == combat.SFX_SHOT_FLESH, "reload cancellation leaves earlier confirmed shot audio intact")
		elif scenario in ["no_ammo", "full"]:
			if scenario == "no_ammo":
				game.session.inventory.ammo = 0
			else:
				combat.magazine = 4
			combat.tick(combat.reload_remaining)
			check(handling.stream == null and sound_is("firearm_shot") and not sound_is("reload_click"), "zero transfer retires opening without click or cutting shot: " + scenario)
			check(combat.magazine == (1 if scenario == "no_ammo" else 4) and game.session.inventory.ammo == (0 if scenario == "no_ammo" else 12), "zero transfer preserves actual ammo: " + scenario)
		else:
			combat.tick(combat.reload_remaining)
			check(combat.magazine == 4 and game.session.inventory.ammo == 9, "completion transfers only missing rounds: " + scenario)
			check(combat.handling_audio == handling and sound_is("reload_click", "ReloadHandlingAudio") and not sound_is("reload_open", "ReloadHandlingAudio"), "completion replaces opening on reusable handling voice: " + scenario)
			check(combat.combat_audio == primary and sound_is("firearm_shot") and contact.stream == combat.SFX_SHOT_FLESH, "completion does not cut confirmed shot or contact: " + scenario)
			combat.reload()
			check(sound_is("reload_click", "ReloadHandlingAudio") and combat.reload_remaining == 0.0, "rejected full reload preserves confirmed click: " + scenario)
			if scenario == "shot":
				combat.shoot()
				check(sound_is("firearm_shot") and sound_is("reload_click", "ReloadHandlingAudio") and combat.magazine == 3, "next shot does not truncate reload click")
			elif scenario == "melee":
				combat.attack_pressed()
				combat.tick(0.18)
				check(sound_is("melee_light") and sound_is("reload_click", "ReloadHandlingAudio") and combat.magazine == 4, "next melee contact does not truncate reload click")
			elif scenario == "restart":
				combat.shoot()
				combat.reload()
				check(combat.handling_audio == handling and sound_is("reload_open", "ReloadHandlingAudio") and combat.magazine == 3, "new accepted reload replaces prior click on same voice")
				combat.interrupt()
				check(handling.stream == null and combat.magazine == 3 and game.session.inventory.ammo == 9, "interrupt stops new handling without duplicate transfer")
			else:
				game.paused = true
				for i in range(30):
					OS.delay_msec(30)
					await process_frame
					if handling.stream == null:
						break
				check(handling.stream == null and not handling.playing and combat.magazine == 4 and game.session.inventory.ammo == 9, "completed handling expires naturally during pause")
				game.paused = false
		combat.reset()
		check(handling.stream == null and primary.stream == null and contact.stream == null, "reset clears all independent voices: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func authority_effect_handoff_checks() -> void:
	var combat = game.combat
	for scenario: String in ["render", "tick", "paused", "input", "new_shot", "new_reload", "new_melee"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 2
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		combat.shoot()
		if scenario in ["new_shot", "new_reload", "new_melee"]:
			combat.reload()
			combat.tick(combat.reload_remaining)
		var primary = combat.combat_audio
		var contact = combat.contact_audio
		var handling = combat.handling_audio
		var burst = combat.impact_fx
		var trail = combat.shot_trail
		var ammo: int = combat.magazine
		var reserve: int = game.session.inventory.ammo
		var recovery: float = combat.shot_cooldown
		var health: int = victim.health
		check(not combat._has_pending_action() and burst.visible and trail.visible and sound_is("firearm_shot"), "authority effect fixture retains resolved shot: " + scenario)
		game.authoritative = false
		if scenario == "input":
			combat.shoot()
		else:
			combat.prompt()
		check(combat.magazine == ammo and game.session.inventory.ammo == reserve and victim.health == health and combat.shot_cooldown == recovery, "observed replica never mutates resolved gameplay: " + scenario)
		game.authoritative = true
		match scenario:
			"new_shot":
				combat.shoot()
				check(handling.stream == null and combat.combat_audio == primary and sound_is("firearm_shot") and burst.visible and trail.visible and combat.magazine == ammo - 1, "regained authority fresh shot replaces all retired cues")
				check(victim.health == health - 35 and is_instance_valid(combat.firearm_pose_sprite), "fresh authority shot keeps recoil and damage")
			"new_reload":
				combat.magazine = 2
				combat.reload()
				check(primary.stream == null and contact.stream == null and not burst.visible and not trail.visible and combat.handling_audio == handling and sound_is("reload_open", "ReloadHandlingAudio"), "regained authority reload removes retired shot presentation")
				check(combat.reload_remaining > 0.0 and is_instance_valid(combat.firearm_pose_sprite), "fresh authority reload keeps pose and pending transfer")
			"new_melee":
				combat.attack_pressed()
				combat._process(0.01)
				check(primary.stream == null and contact.stream == null and handling.stream == null and not burst.visible and not trail.visible and combat.swing_pending, "regained authority melee retires old cues without losing windup")
				combat.tick(0.18)
				check(sound_is("melee_light") and burst.visible and victim.health == health - 25, "fresh authority melee resolves normally")
			_:
				game.paused = scenario == "paused"
				if scenario == "tick" or scenario == "paused":
					combat.tick(0.0)
				else:
					combat._process(0.01)
				check(primary.stream == null and contact.stream == null and not burst.visible and not trail.visible and not is_instance_valid(combat.firearm_pose_sprite) and not combat.is_processing(), "regained authority retires resolved cosmetics: " + scenario)
				check(combat.magazine == ammo and combat.shot_cooldown == recovery and victim.health == health, "cosmetic cleanup retains shot recovery and damage: " + scenario)
				game.paused = false
		check(game.session.inventory.ammo == reserve, "authority effect handoff never transfers reserve: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func authority_feedback_checks() -> void:
	var combat = game.combat
	for scenario: String in ["preview", "tick", "render", "interrupt", "input", "notice_only"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 4
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		if scenario == "notice_only":
			combat.magazine = 2
			game.session.inventory.ammo = 0
			combat.reload()
		else:
			combat.shoot()
		var old_text: String = combat.feedback_text
		var old_remaining: float = combat.feedback_remaining
		var ammo: int = combat.magazine
		var reserve: int = game.session.inventory.ammo
		var cooldown: float = combat.shot_cooldown
		var stamina: float = game.session.stamina
		var health: int = victim.health
		check(not combat._has_pending_action() and not old_text.is_empty() and combat.prompt(true).contains(old_text), "authority feedback fixture resolves outcome: " + scenario)
		game.authoritative = false
		game.paused = scenario in ["preview", "notice_only"]
		match scenario:
			"tick":
				combat.tick(0.01)
			"render":
				combat._process(0.01)
			"interrupt":
				combat.interrupt()
			"input":
				combat.shoot()
		check(not combat.prompt().contains(old_text) and not combat.prompt(true).contains(old_text), "replica hides resolved local feedback: " + scenario)
		if scenario in ["preview", "notice_only"]:
			check(combat.feedback_text == old_text and combat.feedback_remaining == old_remaining, "replica HUD read preserves stored outcome: " + scenario)
		check(combat.magazine == ammo and game.session.inventory.ammo == reserve and combat.shot_cooldown == cooldown and game.session.stamina == stamina and victim.health == health, "replica never mutates committed gameplay: " + scenario)
		game.authoritative = true
		check(not combat.prompt().contains(old_text) and not combat.prompt(true).contains(old_text), "authority regain never resurrects retired feedback: " + scenario)
		combat.tick(0.0)
		check(combat.feedback_text.is_empty() and combat.feedback_remaining == 0.0 and combat.shot_cooldown == cooldown, "reconciliation clears feedback without resetting cooldown: " + scenario)
		game.paused = false
		combat.magazine = 4
		combat.reload()
		check(not combat.feedback_text.is_empty() and combat.prompt(true).contains(combat.feedback_text), "fresh authority reports new valid feedback: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func session_feedback_checks() -> void:
	var combat = game.combat
	for scenario: String in ["shot", "reload", "paused", "stunned", "context", "feedback_only"]:
		var original = SessionFixture.new()
		game.session = original
		combat.reset()
		combat.magazine = 4
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		match scenario:
			"reload":
				combat.magazine = 2
				combat.reload()
				combat.tick(combat.reload_remaining)
			"feedback_only":
				combat.magazine = 2
				original.inventory.ammo = 0
				combat.reload()
			_:
				combat.shoot()
		var old_text: String = combat.feedback_text
		var old_remaining: float = combat.feedback_remaining
		check(not old_text.is_empty() and old_remaining > 0.0 and combat.prompt(true).contains(old_text), "session feedback fixture exposes outcome: " + scenario)
		if scenario == "context":
			victim.knock_down(3.5)
		game.paused = scenario == "paused"
		game.player.stun_time = 0.5 if scenario == "stunned" else 0.0
		var replacement = SessionFixture.new()
		game.session = replacement
		check(not combat.prompt().contains(old_text) and not combat.prompt(true).contains(old_text), "HUD hides retired session outcome immediately: " + scenario)
		check(combat.feedback_text == old_text and combat.feedback_remaining == old_remaining, "session HUD preview remains read only: " + scenario)
		var ammo: int = combat.magazine
		combat.tick(0.01)
		check(combat.feedback_text.is_empty() and combat.feedback_remaining == 0.0 and combat.magazine == ammo and replacement.inventory.ammo == 12, "tick clears retired feedback even before pause gate: " + scenario)
		game.paused = false
		game.player.stun_time = 0.0
		combat.magazine = 4
		combat.reload()
		var new_text: String = combat.feedback_text
		check(not new_text.is_empty() and combat.prompt(true).contains(new_text), "new session produces current feedback: " + scenario)
		combat._process(0.01)
		check(combat.feedback_text == new_text and combat.prompt(true).contains(new_text), "old effect cleanup preserves new feedback: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func session_tick_effect_checks() -> void:
	var combat = game.combat
	for scenario: String in ["tick", "paused", "recoil", "paused_recoil", "melee", "same_session"]:
		var original = SessionFixture.new()
		game.session = original
		combat.reset()
		combat.magazine = 2
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		var sprite = game.player.sprite
		var base_position: Vector3 = sprite.position
		combat.shoot()
		var recoil_only: bool = scenario in ["recoil", "paused_recoil"]
		if not recoil_only:
			combat.reload()
			combat.tick(combat.reload_remaining)
		var burst = combat.impact_fx
		var trail = combat.shot_trail
		var ammo: int = combat.magazine
		var reserve: int = original.inventory.ammo
		var health: int = victim.health
		var cooldown: float = combat.shot_cooldown
		check(not combat._has_pending_action() and burst.visible and trail.visible and sound_is("firearm_shot"), "session tick fixture owns resolved effects: " + scenario)
		if recoil_only:
			check(is_instance_valid(combat.firearm_pose_sprite) and not sprite.position.is_equal_approx(base_position), "session tick fixture retains live recoil: " + scenario)
		else:
			check(sound_is("reload_click", "ReloadHandlingAudio"), "session tick fixture retains completed reload: " + scenario)
		var replacement = SessionFixture.new()
		if scenario != "same_session":
			game.session = replacement
		if scenario == "melee":
			combat.attack_pressed()
		game.paused = scenario in ["paused", "paused_recoil", "same_session"]
		combat.tick(0.0)
		if scenario == "same_session":
			check(burst.visible and trail.visible and sound_is("firearm_shot") and sound_is("reload_click", "ReloadHandlingAudio"), "same session pause preserves existing presentation")
		else:
			check(not burst.visible and not trail.visible and combat.combat_audio.stream == null and combat.contact_audio.stream == null and not sound_is("reload_click", "ReloadHandlingAudio"), "session tick clears retired presentation before any render: " + scenario)
			check(not is_instance_valid(combat.firearm_pose_sprite) and sprite.position.is_equal_approx(base_position), "session tick releases retired recoil: " + scenario)
			if scenario == "melee":
				check(combat.swing_pending and combat.melee_pose_requested and combat.is_processing(), "session tick retains new melee windup")
				combat.tick(0.18)
				check(victim.health == health - 25 and sound_is("melee_light") and burst.visible, "session tick preserves new melee contact")
			else:
				check(not combat.is_processing() and combat.shot_cooldown == cooldown and victim.health == health, "session tick leaves committed shot recovery and damage unchanged: " + scenario)
		check(combat.magazine == ammo and original.inventory.ammo == reserve and replacement.inventory.ammo == 12, "session tick never duplicates ammo transfer: " + scenario)
		game.paused = false
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func temporary_session_effect_checks() -> void:
	var combat = game.combat
	for scenario: String in ["tick", "render", "input", "new_shot", "new_reload", "notice"]:
		var original = SessionFixture.new()
		var replacement = SessionFixture.new()
		game.session = original
		combat.reset()
		combat.magazine = 2
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.stun_time = 0.0
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		if scenario == "notice":
			original.inventory.ammo = 0
			combat.reload()
		else:
			combat.shoot()
			if scenario in ["new_shot", "new_reload"]:
				combat.reload()
				combat.tick(combat.reload_remaining)
		var old_text: String = combat.feedback_text
		var old_remaining: float = combat.feedback_remaining
		var ammo: int = combat.magazine
		var reserve: int = original.inventory.ammo
		var health: int = victim.health
		var cooldown: float = combat.shot_cooldown
		check(not combat._has_pending_action() and not old_text.is_empty() and combat.prompt(true).contains(old_text), "temporary session effect fixture retains outcome: " + scenario)
		game.session = replacement
		if scenario == "input":
			game.player.stun_time = 0.5
			combat.shoot()
			game.player.stun_time = 0.0
		else:
			check(not combat.prompt().contains(old_text) and not combat.prompt(true).contains(old_text), "temporary session hides retired outcome: " + scenario)
		check(combat.feedback_text == old_text and combat.feedback_remaining == old_remaining, "temporary session observation preserves stored feedback: " + scenario)
		game.session = original
		if scenario == "notice":
			original.inventory.ammo = 12
			reserve = 12
		check(not combat.prompt().contains(old_text) and not combat.prompt(true).contains(old_text), "restored session never resurrects outcome: " + scenario)
		match scenario:
			"new_shot":
				combat.shoot()
				check(not sound_is("reload_click", "ReloadHandlingAudio") and sound_is("firearm_shot") and burst_visible() and combat.magazine == ammo - 1 and victim.health == health - 35, "restored session fresh shot retires old handling")
				check(is_instance_valid(combat.firearm_pose_sprite), "restored session new recoil survives cleanup")
			"new_reload":
				combat.magazine = 2
				combat.reload()
				check(not combat._voice_has_stream(combat.combat_audio) and not combat._voice_has_stream(combat.contact_audio) and not burst_visible() and not combat.shot_trail.visible and sound_is("reload_open", "ReloadHandlingAudio"), "restored session fresh reload retires old world effects")
				check(combat.reload_remaining > 0.0 and is_instance_valid(combat.firearm_pose_sprite), "restored session new reload survives cleanup")
			_:
				game.paused = true
				if scenario == "render":
					combat._process(0.01)
				else:
					combat.tick(0.0)
				check(combat.feedback_text.is_empty() and combat.feedback_remaining == 0.0 and not combat._voice_has_stream(combat.combat_audio) and not combat._voice_has_stream(combat.contact_audio) and not combat._voice_has_stream(combat.handling_audio) and not is_instance_valid(combat.firearm_pose_sprite) and not burst_visible() and not combat.is_processing(), "restored session clears all retired presentation during pause: " + scenario)
				check(combat.magazine == ammo and victim.health == health and combat.shot_cooldown == cooldown, "temporary session cleanup preserves committed shot: " + scenario)
				game.paused = false
		check(original.inventory.ammo == reserve and replacement.inventory.ammo == 12, "temporary session effect cleanup never transfers reserve: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func resolved_session_presentation_checks() -> void:
	var combat = game.combat
	for scenario: String in ["paused", "running", "new_reload", "new_shot", "new_melee"]:
		var original = SessionFixture.new()
		game.session = original
		combat.reset()
		combat.magazine = 2
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		combat.shoot()
		combat.reload()
		combat.tick(combat.reload_remaining)
		var primary = combat.combat_audio
		var contact = combat.contact_audio
		var handling = combat.handling_audio
		var burst = combat.impact_fx
		var trail = combat.shot_trail
		check(not combat._has_pending_action() and burst.visible and trail.visible and sound_is("reload_click", "ReloadHandlingAudio") and sound_is("firearm_shot"), "resolved session fixture retains cosmetics: " + scenario)
		var replacement = SessionFixture.new()
		game.session = replacement
		var health: int = victim.health
		match scenario:
			"paused", "running":
				game.paused = scenario == "paused"
				combat._process(0.01)
				check(primary.stream == null and contact.stream == null and handling.stream == null and not burst.visible and not trail.visible and not combat.is_processing(), "resolved session handoff clears old cosmetics: " + scenario)
				game.paused = false
			"new_reload":
				combat.magazine = 2
				combat.reload()
				check(primary.stream == null and contact.stream == null and not burst.visible and not trail.visible and combat.handling_audio == handling and sound_is("reload_open", "ReloadHandlingAudio") and combat.reload_remaining > 0.0, "fresh reload retires old session cues without cancelling new pose")
				check(is_instance_valid(combat.firearm_pose_sprite), "fresh reload keeps presentation pose")
			"new_shot":
				combat.shoot()
				check(handling.stream == null and combat.combat_audio == primary and sound_is("firearm_shot") and burst.visible and trail.visible and combat.magazine == 3, "fresh shot retires old reload cue and reuses meshes")
				check(victim.health == health - 35 and is_instance_valid(combat.firearm_pose_sprite), "fresh shot keeps damage and recoil")
			"new_melee":
				combat.attack_pressed()
				combat._process(0.01)
				check(primary.stream == null and contact.stream == null and handling.stream == null and not burst.visible and not trail.visible and combat.swing_pending, "fresh melee anticipation retires old session cosmetics")
				combat.tick(0.18)
				check(sound_is("melee_light") and burst.visible and victim.health == health - 25, "fresh melee still resolves normally")
		check(original.inventory.ammo == 9 and replacement.inventory.ammo == 12, "session cosmetics never transfer reserve ammo: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func revived_resolved_presentation_checks() -> void:
	var combat = game.combat
	for scenario: String in ["shot_tick", "shot_render", "reload", "notice", "new_shot", "new_reload", "new_notice"]:
		game.session = SessionFixture.new()
		game.player.active = true
		game.player.stun_time = 0.0
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		combat.reset()
		combat.magazine = 2
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		if scenario == "notice":
			game.session.inventory.ammo = 0
			combat.reload()
		else:
			combat.shoot()
			if scenario in ["reload", "new_shot", "new_reload", "new_notice"]:
				combat.reload()
				combat.tick(combat.reload_remaining)
		var old_text: String = combat.feedback_text
		var old_remaining: float = combat.feedback_remaining
		var ammo: int = combat.magazine
		var reserve: int = game.session.inventory.ammo
		var health: int = victim.health
		var cooldown: float = combat.shot_cooldown
		check(not combat._has_pending_action() and not old_text.is_empty() and combat.prompt(true).contains(old_text), "revival fixture retains resolved confirmation: " + scenario)
		game.player.active = false
		check(combat.prompt().contains("incapacitado") and combat.feedback_text == old_text and combat.feedback_remaining == old_remaining, "inactive preview observes without changing stored outcome: " + scenario)
		game.player.active = true
		if scenario == "notice":
			# A fresh supply removes the legitimate current no-ammo hint.
			game.session.inventory.ammo = 12
			reserve = 12
		check(not combat.prompt().contains(old_text) and not combat.prompt(true).contains(old_text), "revived HUD hides old resolved confirmation: " + scenario)
		match scenario:
			"new_shot":
				combat.shoot()
				check(not sound_is("reload_click", "ReloadHandlingAudio") and sound_is("firearm_shot") and burst_visible() and combat.magazine == ammo - 1 and victim.health == health - 35, "fresh revived shot replaces old handling while retaining new contact")
				check(is_instance_valid(combat.firearm_pose_sprite), "fresh revived shot retains its own recoil")
			"new_reload":
				combat.magazine = 2
				combat.reload()
				check(not combat._voice_has_stream(combat.combat_audio) and not combat._voice_has_stream(combat.contact_audio) and sound_is("reload_open", "ReloadHandlingAudio") and combat.reload_remaining > 0.0, "fresh revived reload removes old shot voices")
				check(is_instance_valid(combat.firearm_pose_sprite), "fresh revived reload retains its own pose")
			"new_notice":
				combat.reload()
				var fresh: String = combat.feedback_text
				combat._process(0.01)
				check(not fresh.is_empty() and fresh != old_text and combat.prompt(true).contains(fresh) and not combat._voice_has_stream(combat.handling_audio) and not combat._voice_has_stream(combat.combat_audio), "fresh revived notice survives retirement of old effects")
			_:
				game.paused = true
				if scenario == "shot_render":
					combat._process(0.01)
				else:
					combat.tick(0.0)
				check(combat.feedback_text.is_empty() and combat.feedback_remaining == 0.0 and not combat._voice_has_stream(combat.combat_audio) and not combat._voice_has_stream(combat.contact_audio) and not combat._voice_has_stream(combat.handling_audio) and not is_instance_valid(combat.firearm_pose_sprite), "revived update retires old confirmation and audio: " + scenario)
				check(combat.magazine == ammo and victim.health == health and combat.shot_cooldown == cooldown, "revived cleanup preserves committed gameplay: " + scenario)
				if scenario != "notice":
					check(burst_visible() and combat.shot_trail.visible, "revived cleanup leaves fixed world impact to expire: " + scenario)
				game.paused = false
		check(game.session.inventory.ammo == reserve, "revived presentation never transfers ammo: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func revived_pending_action_checks() -> void:
	var combat = game.combat
	for scenario: String in ["reload", "charge", "swing", "dodge", "finish", "struggle"]:
		game.session = SessionFixture.new()
		game.player.active = true
		game.player.health = 100
		game.player.stun_time = 0.0
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		game.player.controlled_locally = false
		game.player.network_input = {"crouch": true}
		combat.reset()
		combat.magazine = 1
		var victim = enemy(Vector3.RIGHT, "runner")
		victim.aim_direction = Vector3.RIGHT
		await frames(2)
		match scenario:
			"reload":
				combat.reload()
			"charge":
				game.session.skills.combat_heavy = true
				combat.attack_pressed()
			"swing":
				combat.attack_pressed()
			"dodge":
				game.session.skills.combat_counter = true
				combat.dodge()
				combat.receive_attack(victim, 12)
			"finish":
				victim.knock_down(3.5)
				combat.contextual()
			"struggle":
				combat.contextual()
				combat.interrupt()
		check(combat._has_pending_action(), "revival fixture has pending action: " + scenario)
		var stamina: float = game.session.stamina
		var recovery: float = combat.melee_cooldown
		var ammo: int = combat.magazine
		var reserve: int = game.session.inventory.ammo
		var wear: float = game.session.weapon_durability("melee")
		var health: int = victim.health
		var mode_before: String = combat.mode
		var reload_before: float = combat.reload_remaining
		var swing_before: float = combat.swing_remaining
		var dodge_before: float = combat.dodge_remaining
		game.player.active = false
		if scenario in ["reload", "charge"]:
			check(combat.prompt().contains("incapacitado"), "inactive HUD observes interruption: " + scenario)
		elif scenario in ["swing", "finish"]:
			combat._process(0.01)
		else:
			check(not combat.receive_attack(victim, 12), "inactive input rejects immunity: " + scenario)
		check(combat.mode == mode_before and combat.reload_remaining == reload_before and combat.swing_remaining == swing_before and combat.dodge_remaining == dodge_before, "inactive observation does not advance action: " + scenario)
		game.player.active = true
		check(not combat._available() and combat.provisions_blocked() and combat.prompt().contains("sincroniza"), "revived owner waits for retirement of old action: " + scenario)
		combat.attack_released()
		combat.contextual()
		check(not combat.receive_attack(victim, 12) and combat.mode == mode_before, "revived input cannot settle stale action: " + scenario)
		game.paused = true
		combat.tick(3.5)
		check(not combat._has_pending_action() and combat.mode == "idle" and combat.counter_target == null and combat.action_target == null, "revival reconciliation cancels stale action during pause: " + scenario)
		check(combat.magazine == ammo and game.session.inventory.ammo == reserve and game.session.stamina == stamina and game.session.weapon_durability("melee") == wear and victim.health == health and combat.melee_cooldown == recovery, "revival reconciliation preserves all committed costs: " + scenario)
		game.paused = false
		check(combat._available() and not combat._has_pending_action(), "revived survivor accepts fresh input after reconciliation: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.player.network_input = {}
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func inactive_presentation_checks() -> void:
	var combat = game.combat
	for scenario: String in ["dodge_render", "perfect_render", "dodge_paused_tick", "shot_render", "shot_paused_tick", "reload_paused_tick"]:
		game.session = SessionFixture.new()
		game.player.active = true
		game.player.stun_time = 0.0
		game.player.position = Vector3.ZERO
		game.player.aim_direction = Vector3.RIGHT
		combat.reset()
		combat.magazine = 2
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		var dodging: bool = scenario.contains("dodge") or scenario.contains("perfect")
		var reloading: bool = scenario == "reload_paused_tick"
		var rendering: bool = scenario.ends_with("render")
		if dodging:
			game.session.skills.combat_counter = scenario == "perfect_render"
			combat.dodge()
			combat.receive_attack(victim, 12)
		elif reloading:
			combat.reload()
			combat.tick(combat.reload_remaining)
		else:
			combat.shoot()
		var burst = combat.impact_fx
		var trail = combat.shot_trail
		var position_before: Vector3 = burst.global_position if is_instance_valid(burst) else Vector3.ZERO
		var ammo: int = combat.magazine
		var reserve: int = game.session.inventory.ammo
		var stamina: float = game.session.stamina
		var health: int = victim.health
		var recovery: float = combat.shot_cooldown
		var dodge_time: float = combat.dodge_remaining
		check(sound_is("reload_click", "ReloadHandlingAudio") if reloading else burst_visible(), "inactive presentation fixture confirms event: " + scenario)
		game.player.active = false
		game.paused = true
		if rendering:
			combat._process(0.01)
		else:
			combat.tick(0.0)
		check(not combat._voice_has_stream(combat.combat_audio) and not combat._voice_has_stream(combat.contact_audio) and not combat._voice_has_stream(combat.handling_audio) and not is_instance_valid(combat.firearm_pose_sprite), "inactive presentation retires audio and recoil before pause gate: " + scenario)
		check(combat.feedback_text.is_empty() and combat.feedback_remaining == 0.0, "inactive presentation retires old HUD confirmation: " + scenario)
		if dodging:
			check(not burst.visible and not combat.impact_fx_follows_owner, "inactive owner loses survivor-bound dodge burst: " + scenario)
			if rendering:
				check(combat.dodge_remaining == dodge_time, "inactive render never advances dodge gameplay")
				combat.tick(0.0)
			check(not combat._has_pending_action() and combat.counter_target == null, "inactive tick retires dodge even while paused: " + scenario)
		elif not reloading:
			check(burst.visible and trail.visible and burst.global_position.is_equal_approx(position_before), "resolved world impact retains independent lifetime: " + scenario)
		check(combat.magazine == ammo and game.session.inventory.ammo == reserve and game.session.stamina == stamina and victim.health == health and combat.shot_cooldown == recovery, "inactive cleanup preserves committed resources and damage: " + scenario)
		game.player.active = true
		game.paused = false
		combat._process(0.5)
		check(not burst_visible() and not combat.is_processing() and combat.feedback_text.is_empty(), "revived owner cannot resurrect retired presentation: " + scenario)
		combat.reset()
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func spatial_audio_checks() -> void:
	var combat = game.combat
	var player = game.player
	player.stun_time = 0.0
	player.network_input = {}
	for scenario: String in ["reload", "miss", "dodge", "perfect", "melee", "push"]:
		game.session = SessionFixture.new()
		combat.reset()
		combat.magazine = 4
		player.position = Vector3.ZERO
		player.aim_direction = Vector3.RIGHT
		var victim = enemy(Vector3.RIGHT, "runner")
		await frames(2)
		match scenario:
			"reload":
				combat.shoot()
				combat.reload()
			"miss":
				player.aim_direction = Vector3.LEFT
				combat.attack_pressed()
				combat.tick(0.18)
			"dodge", "perfect":
				game.session.skills.combat_counter = scenario == "perfect"
				combat.dodge()
				combat.receive_attack(victim, 12)
			"melee":
				combat.attack_pressed()
				combat.tick(0.18)
			"push":
				combat.push()
		var voice = combat.combat_audio
		var expected: String = {"reload": "firearm_shot", "miss": "melee_miss", "dodge": "dodge_evade", "perfect": "dodge_perfect", "melee": "melee_light", "push": "push_contact"}[scenario]
		check(sound_is(expected), "spatial test starts actual cue: " + scenario)
		check(is_equal_approx(voice.unit_size, 20.0) and is_equal_approx(voice.max_distance, 64.0) and voice.attenuation_model == AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE and voice.panning_strength > 0.0 and is_equal_approx(voice.volume_db, -8.0), "combat voice uses isometric attenuation without losing spatial direction: " + scenario)
		var original: Vector3 = voice.global_position
		var burst = combat.impact_fx
		var burst_origin: Vector3 = burst.global_position if is_instance_valid(burst) else Vector3.ZERO
		var contact_origin: Vector3 = combat.contact_audio.global_position if is_instance_valid(combat.contact_audio) else Vector3.ZERO
		var noise: float = game.last_noise_radius
		var stamina: float = game.session.stamina
		var ammo: int = combat.magazine
		var remaining: float = combat.reload_remaining
		player.position = Vector3(2.0, 0.0, -3.0)
		victim.position += Vector3.FORWARD
		combat._process(0.01)
		var follows: bool = scenario in ["miss", "dodge", "perfect"]
		var offset: float = 0.4 if scenario == "miss" else 0.5
		var expected_position: Vector3 = player.global_position + Vector3.UP * offset if follows else original
		check(sound_is(expected) and voice.global_position.is_equal_approx(expected_position), "movement preserves correct spatial source: " + scenario)
		check(game.last_noise_radius == noise and game.session.stamina == stamina and combat.magazine == ammo and combat.reload_remaining == remaining, "spatial presentation does not change gameplay: " + scenario)
		if scenario != "miss":
			var follows_burst: bool = scenario in ["dodge", "perfect"]
			var expected_burst: Vector3 = player.global_position + Vector3.UP * 0.5 if follows_burst else burst_origin
			check(is_instance_valid(burst) and burst.visible and burst.global_position.is_equal_approx(expected_burst), "visual burst follows its own source: " + scenario)
			game.paused = true
			player.position += Vector3.LEFT
			combat._process(0.01)
			expected_burst = player.global_position + Vector3.UP * 0.5 if follows_burst else burst_origin
			check(burst.visible and burst.global_position.is_equal_approx(expected_burst), "paused burst preserves spatial source: " + scenario)
			game.paused = false
		if scenario == "reload":
			var handling = combat.handling_audio
			check(is_equal_approx(handling.unit_size, 20.0) and is_equal_approx(handling.max_distance, 64.0) and handling.attenuation_model == AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE and handling.panning_strength > 0.0 and is_equal_approx(handling.volume_db, -12.0), "reload voice uses same spatial calibration with original handling gain")
			var contact_voice = combat.contact_audio
			check(is_instance_valid(contact_voice) and is_equal_approx(contact_voice.unit_size, 20.0) and is_equal_approx(contact_voice.max_distance, 64.0) and contact_voice.attenuation_model == AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE and contact_voice.panning_strength > 0.0 and is_equal_approx(contact_voice.volume_db, -12.0), "contact voice uses same spatial calibration with original impact gain")
			check(sound_is("reload_open", "ReloadHandlingAudio") and handling.global_position.is_equal_approx(player.global_position + Vector3.UP * 0.4), "opening follows survivor while shot stays fixed")
			check(sound_is("shot_impact_flesh", "ShotContactAudio") and combat.contact_audio.global_position.is_equal_approx(contact_origin), "shot contact stays at resolved ray point")
			combat.tick(combat.reload_remaining)
			check(sound_is("reload_click", "ReloadHandlingAudio") and handling.global_position.is_equal_approx(player.global_position + Vector3.UP * 0.4), "completion starts at current survivor position")
			player.position += Vector3.RIGHT
			combat._process(0.01)
			check(sound_is("reload_click", "ReloadHandlingAudio") and handling.global_position.is_equal_approx(player.global_position + Vector3.UP * 0.4), "completion follows moving survivor")
			game.authoritative = false
			combat._process(0.01)
			check(handling.stream == null and voice.stream == null and combat.contact_audio.stream == null and combat.magazine == 4, "authority loss stops moving and fixed cues without changing ammo")
			game.authoritative = true
		combat.reset()
		var retired_position: Vector3 = voice.global_position
		player.position += Vector3.LEFT
		combat._process(0.01)
		check(voice.stream == null and voice.global_position.is_equal_approx(retired_position), "cleared voice no longer follows survivor: " + scenario)
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	player.position = Vector3.ZERO
	game.session = SessionFixture.new()
	combat.reset()
	combat.magazine = 4

func queued_group_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	var combat = game.combat
	combat.reset()
	game.player.position = Vector3.ZERO
	game.player.aim_at(Vector3.RIGHT)
	var actors: Node = game.player.get_parent()
	var group := Node3D.new()
	actors.add_child(group)
	var retiring = enemy(Vector3(0.7, 0, 0), "runner")
	retiring.reparent(group)
	var survivor = enemy(Vector3(1.2, 0, 0.2), "runner")
	await frames(2)
	group.queue_free()
	check(retiring.active and not retiring.is_queued_for_deletion() and retiring.is_inside_tree(), "queued parent leaves descendant individually live until frame ends")
	check(combat._target() == survivor, "enemy with queued ancestor cannot mask live target")
	combat.attack_pressed()
	combat.tick(0.2)
	check(retiring.health == retiring.max_health and survivor.health == survivor.max_health - 25, "melee ignores retiring subtree")
	game.enemies.erase(retiring)
	game.enemies.erase(survivor)
	survivor.queue_free()
	await frames(2)
	combat.reset()
	game.session.stamina = 100.0
	group = Node3D.new()
	actors.add_child(group)
	var victim = enemy(Vector3.RIGHT)
	victim.reparent(group)
	victim.knockdown_time = 3.5
	combat.contextual()
	var wear: float = game.session.weapon_durability("melee")
	group.queue_free()
	combat.tick(2.0)
	check(combat.mode == "idle" and victim.health == victim.max_health and game.session.weapon_durability("melee") == wear, "execution cancels when victim ancestor is queued")
	game.enemies.erase(victim)
	await frames(2)
	combat.reset()
	game.session.skills.combat_counter = true
	game.session.stamina = 100.0
	group = Node3D.new()
	actors.add_child(group)
	var attacker = enemy(Vector3.RIGHT)
	attacker.reparent(group)
	combat.dodge()
	combat.receive_attack(attacker, 12)
	check(combat.counter_target == attacker, "group fixture earns counter before retirement")
	group.queue_free()
	combat.tick(0.01)
	check(combat.counter_target == null and combat.counter_remaining == 0.0, "queued attacker ancestor expires counter")
	game.enemies.erase(attacker)
	await frames(2)
	combat.reset()
	combat.magazine = 4
	group = Node3D.new()
	actors.add_child(group)
	victim = enemy(Vector3(0.1, 0, 0), "runner")
	victim.reparent(group)
	await frames(2)
	group.queue_free()
	combat.shoot()
	check(victim.health == victim.max_health and combat.magazine == 3 and sound_is("shot_impact_surface", "ShotContactAudio"), "retiring subtree collider stops shot without live damage")
	game.enemies.erase(victim)
	await frames(2)
	combat.reset()
	group = Node3D.new()
	actors.add_child(group)
	game.player.reparent(group)
	game.player.set_physics_process(false)
	combat.magazine = 1
	combat.reload()
	combat.tick(2.1)
	group.queue_free()
	check(not combat._available() and combat.provisions_blocked() and combat.prompt().contains("personagem removido"), "queued owner ancestor blocks combat and provisions before deletion")
	game.paused = true
	combat._process(0.01)
	check(not is_instance_valid(combat.firearm_pose_sprite) and not sound_is("reload_open", "ReloadHandlingAudio"), "queued owner ancestor clears presentation during pause")
	combat.tick(0.2)
	check(combat.reload_remaining == 0.0 and combat.magazine == 1 and game.session.inventory.ammo == 12, "queued owner ancestor cancels reload without transfer")
	game.paused = false
	game.player.reparent(actors)
	game.player.set_physics_process(false)
	await frames(2)
	combat.reset()
	combat.magazine = 4

func queued_target_checks() -> void:
	for old in game.get_node("Actors").get_children():
		if old != game.player:
			old.queue_free()
	game.enemies.clear()
	await frames(2)
	game.session = SessionFixture.new()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.velocity = Vector3.ZERO
	game.player.sprinting = false
	game.player.controlled_locally = false
	game.player.network_input = {}
	game.combat.reset()
	var retiring = enemy(Vector3(0.7, 0, 0), "runner")
	var survivor = enemy(Vector3(1.2, 0, 0.2), "runner")
	retiring.queue_free()
	check(is_instance_valid(retiring) and retiring.active and retiring.is_queued_for_deletion(), "queued target remains active and valid until frame ends")
	check(game.combat._target() == survivor, "queued enemy cannot mask a live melee target")
	game.combat.attack_pressed()
	game.combat.tick(0.2)
	check(retiring.health == retiring.max_health and survivor.health == survivor.max_health - 25, "swing ignores queued target and hits eligible neighbor")
	game.enemies.erase(retiring)
	game.enemies.erase(survivor)
	survivor.queue_free()
	game.combat.reset()
	game.session.stamina = 100.0
	var victim = enemy(Vector3.RIGHT)
	victim.knockdown_time = 3.5
	game.combat.contextual()
	victim.queue_free()
	game.combat.tick(1.0)
	check(game.combat.mode == "idle" and game.combat.action_target == null and victim.health == victim.max_health and game.session.weapon_durability("melee") == 96.0, "queued execution victim cancels without kill or extra wear")
	game.enemies.erase(victim)
	game.combat.reset()
	game.session.stamina = 100.0
	game.session.skills.combat_counter = true
	var attacker = enemy(Vector3.RIGHT)
	attacker.queue_free()
	game.combat.dodge()
	check(game.combat.receive_attack(attacker, 12) and game.combat.counter_target == null and sound_is("dodge_evade"), "queued attacker grants no perfect counter")
	game.enemies.erase(attacker)
	game.combat.reset()
	game.session.stamina = 100.0
	attacker = enemy(Vector3.RIGHT)
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	attacker.queue_free()
	check(not game.combat.prompt().contains("prepare o contra-ataque"), "queued counter owner no longer advertised before tick")
	game.combat.tick(0.01)
	check(game.combat.counter_remaining == 0.0 and game.combat.counter_target == null, "queued counter owner expires immediately on tick")
	game.enemies.erase(attacker)
	game.combat.reset()
	game.session.stamina = 100.0
	attacker = enemy(Vector3.RIGHT)
	game.combat.dodge()
	game.combat.receive_attack(attacker, 12)
	game.combat.tick(0.31)
	game.combat.attack_pressed()
	attacker.queue_free()
	game.combat.tick(0.2)
	check(attacker.health == attacker.max_health and game.combat.feedback_text.contains("Errou"), "committed counter misses retiring attacker without retarget")
	game.enemies.erase(attacker)
	game.combat.reset()
	game.combat.magazine = 4
	await frames(2)
	victim = enemy(Vector3(0.1, 0, 0), "runner")
	await frames(2)
	victim.queue_free()
	game.combat.shoot()
	check(victim.health == victim.max_health and game.combat.magazine == 3 and game.combat.feedback_text.contains("Obstáculo") and sound_is("shot_impact_surface", "ShotContactAudio"), "queued collider stops shot as obstacle without live hit")
	game.enemies.erase(victim)
	game.combat.reset()
	await frames(2)
	target_query_checks()

func queued_owner_checks() -> void:
	game.session = SessionFixture.new()
	game.combat.reset()
	game.combat.magazine = 1
	game.player.stun_time = 0.0
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.network_input = {"crouch": true}
	game.combat.reload()
	game.combat.tick(2.1)
	check(game.combat.reload_remaining > 0.0 and is_instance_valid(game.combat.firearm_pose_sprite), "owner retirement scenario begins with pending reload")
	game.player.queue_free()
	check(not game.combat._available() and game.combat.prompt().contains("personagem removido"), "queued owner immediately loses combat availability and action prompt")
	game.paused = true
	game.combat._process(0.01)
	check(not is_instance_valid(game.combat.firearm_pose_sprite) and not sound_is("reload_open", "ReloadHandlingAudio") and not game.combat.is_processing(), "queued owner releases presentation even during pause")
	game.combat.tick(0.1)
	check(game.combat.reload_remaining == 0.0 and game.combat.reload_weapon_id.is_empty(), "retirement discards pending reload even while paused")
	game.paused = false
	game.combat.tick(3.0)
	check(game.combat.magazine == 1 and game.session.inventory.ammo == 12 and not sound_is("reload_click", "ReloadHandlingAudio"), "retired owner cannot complete ammunition transfer")
	game.combat.reset()
	game.combat.magazine = 4
	game.last_noise_radius = 0.0
	game.combat.shoot()
	check(game.combat.magazine == 4 and game.session.weapon_durability("firearm") == 100.0 and game.last_noise_radius == 0.0, "retired owner cannot fire or emit shot noise")
	game.combat.reset()
	var victim = enemy(Vector3.RIGHT)
	victim.aim_direction = Vector3.RIGHT
	game.combat.contextual()
	check(game.combat.mode == "idle" and game.combat.action_target == null and game.session.stamina == 100.0, "retired owner cannot begin stealth execution")
	# Simulate an already committed action at retirement without relying on new input.
	game.combat.mode = "stealth"
	game.combat.action_target = victim
	game.combat.action_remaining = 0.5
	game.combat.melee_weapon_id = "melee-1"
	game.last_noise_radius = 0.0
	game.combat.interrupt()
	check(game.combat.mode == "idle" and game.combat.action_target == null and game.last_noise_radius == 0.0 and victim.active, "retirement cancels committed stealth without struggle or noise")
	game.combat.reset()
	game.combat.mode = "finish"
	game.combat.action_target = victim
	game.combat.action_remaining = 0.1
	game.combat.melee_weapon_id = "melee-1"
	game.combat.tick(0.2)
	check(game.combat.mode == "idle" and victim.active and game.session.weapon_durability("melee") == 100.0, "retired owner cannot resolve committed finish")
	game.combat.reset()
	check(game.combat.provisions_blocked(), "retired owner cannot recover or consume provisions")

func target_query_checks() -> void:
	for old in game.enemies:
		if is_instance_valid(old):
			old.position = Vector3(20, 0, 0)
	game.enemies.clear()
	game.player.position = Vector3.ZERO
	game.player.aim_direction = Vector3.RIGHT
	game.player.controlled_locally = false
	game.player.network_input = {"crouch": false}
	var probe := CountingCombat.new()
	probe.world = game
	game.add_child(probe)
	var closest = enemy(Vector3(0.65, 0, 0))
	for i in range(12):
		enemy(Vector3(0.8 + i * 0.05, 0, 0))
	var next_best = game.enemies[1]
	var last = game.enemies.back()
	check(probe._target() == closest and probe.line_checks == [closest], "crowd best-first selection needs only one line query for thirteen candidates")
	probe.line_checks.clear()
	probe.blocked_targets = [closest]
	check(probe._target() == next_best and probe.line_checks == [closest, next_best], "blocked best candidate falls back to visible runner-up without redundant rays")
	probe.line_checks.clear()
	probe.blocked_targets.clear()
	game.enemies.reverse()
	check(probe._target() == closest, "reversed crowd order preserves best target")
	game.enemies.reverse()
	probe.line_checks.clear()
	closest.infected_type = "special"
	closest.knockdown_time = 0.3
	last.knockdown_time = 3.5
	check(probe._target(1.45, true, true) == last and probe.line_checks == [last], "context eligibility filters standing and special enemies before line queries")
	probe.line_checks.clear()
	probe.blocked_targets = [last]
	check(probe._target(1.45, true, true) == null and probe.line_checks == [last], "blocked contextual target is still rejected")
	probe.line_checks.clear()
	check(not probe._can_counter(last) and probe.line_checks == [last], "bound counter still checks its own line of sight")
	probe.line_checks.clear()
	last.position = Vector3(-1, 0, 0)
	check(not probe._can_counter(last) and probe.line_checks.is_empty(), "out-of-cone counter rejects before physics query")
	probe.blocked_targets.clear()
	probe.line_checks.clear()
	next_best.position = closest.position
	var tied = probe._target()
	game.enemies.reverse()
	check(probe._target() == tied, "optimized selection preserves deterministic score ties")
	probe.free()
	game.combat.reset()
