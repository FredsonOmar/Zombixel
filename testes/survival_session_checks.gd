extends SceneTree

class LootProbe extends "res://codigo/mundo/survival_world_3d.gd":
	var availability_checks := 0
	var ray_allocations := 0
	func _new_loot_ray(origin: Vector3, target: Vector3) -> PhysicsRayQueryParameters3D:
		ray_allocations += 1
		return super._new_loot_ray(origin, target)
	func _loot_available(item: Node3D) -> bool:
		availability_checks += 1
		return super._loot_available(item)

class HudProbe extends "res://codigo/interface/survival_hud.gd":
	var refresh_count := 0
	func refresh() -> void:
		refresh_count += 1
		super.refresh()

class LightProbe extends RefCounted:
	var updates := 0
	var last_minute := -1.0
	func set_time(minute: float) -> void:
		updates += 1
		last_minute = minute

class PointerProbe extends "res://codigo/mundo/survival_world_3d.gd":
	var projections := 0
	func _project_pointer_ground():
		projections += 1
		return super._project_pointer_ground()

class EnemyProbe extends "res://codigo/mundo/survival_world_3d.gd":
	var membership_checks := 0
	func _enemy_can_impact(enemy: CharacterBody3D) -> bool:
		membership_checks += 1
		return super._enemy_can_impact(enemy)

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	if "--task23-benchmark" in OS.get_cmdline_user_args():
		call_deferred("_run_prototype_benchmark")
	else:
		call_deferred("_run")

func check(value: bool, label: String) -> void:
	if value:
		passed.append(label)
		print("PASS ", label)
	else:
		failed.append(label)
		print("FAIL ", label)

func _finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _run() -> void:
	if not FileAccess.file_exists("res://codigo/sistema/survival_session.gd"):
		check(false, "survival session feature exists")
		_finish()
		return
	var script = load("res://codigo/sistema/survival_session.gd")
	var session = script.new()
	session.begin_outing()
	check(session.collect("first-food", "food"), "outing collects a stable food pickup")
	session.return_home()
	check(session.in_shelter and session.bag_count() == 0 and session.stash.food == 3,
		"return home deposits expedition loot")
	check(not session.collect("first-food", "food"), "deposited pickup remains collected")
	_test_survival(script)
	_test_tick_thresholds(script)
	_test_shelter_rates(script)
	_test_crafting(script)
	_test_inventory_guards(script)
	_test_return_ammo(script)
	_test_persistence(script)
	_test_dictionary_checkpoint(script)
	await _test_world_reload()
	await _test_world_interaction()
	await _test_buffered_interaction()
	await _test_interaction_physics_delivery()
	await _test_buffered_combat()
	await _test_combat_physics_delivery()
	await _test_camera_aim()
	await _test_pointer_projection_precision()
	await _test_enemy_impact_guards()
	await _test_dodge_damage()
	await _test_combat_interruptions()
	await _test_stamina_capacity_transitions()
	await _test_special_damage()
	await _test_special_spawn_lifecycle()
	await _test_consumable_feedback()
	await _test_provision_rest_integration()
	await _test_notice_priority()
	await _test_workshop_world()
	await _test_workshop_precision()
	await _test_combat_timers()
	await _test_tracer_lifecycle()
	await _test_map_redraw()
	await _test_hud_refresh_cost()
	await _test_scene_refresh_cost()
	await _test_camera_fixed_basis()
	await _test_isometric_interaction()
	await _test_melee_commitment()
	await _test_melee_targets()
	await _test_melee_retiring_targets()
	await _test_enemy_lookup_cost()
	await _test_shot_targets()
	await _test_shot_retiring_targets()
	await _test_action_state_guards()
	await _test_checkpoint_roundtrip()
	await _test_checkpoint_orphan_actors()
	await _test_checkpoint_repeated_load()
	await _test_terminal_restart()
	await _test_recovery_input()
	await _test_shelter_camera_transition()
	await _test_modal_combat()
	await _test_modal_attack_edges()
	await _test_simultaneous_combat_edges()
	await _test_contextual_combat()
	await _test_contextual_lifecycle()
	await _test_loot_selection()
	await _test_loot_query_cost()
	await _test_loot_ray_reuse()
	await _test_noise_guards()
	await _test_find_generation()
	await _test_find_history_limit()
	_finish()

func _test_world_reload() -> void:
	var packed := load("res://cenas/prototipos/survival_prototype.tscn") as PackedScene
	var world = packed.instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.start_outing()
	world.magazine = 1
	world.session.inventory.ammo = 2
	for state in ["windup", "recovery", "stun"]:
		world.player.attack_pending = state == "windup"
		world.player.attack_time = 0.3 if state == "recovery" else 0.0
		world.player.stun_time = 0.2 if state == "stun" else 0.0
		world.begin_reload()
		check(world.reload_remaining == 0.0 and world.magazine == 1 and world.session.inventory.ammo == 2,
			"reload cannot start during " + state)
		world.reload_remaining = 0.0
	world.player.attack_pending = false
	world.player.attack_time = 0.0
	world.player.stun_time = 0.0
	world.begin_reload()
	var remaining: float = world.reload_remaining
	world.begin_reload()
	check(remaining > 0.0 and world.reload_remaining == remaining and world.magazine == 1
		and world.session.inventory.ammo == 2, "valid reload starts once without consuming reserve")
	world.stamina = 100.0
	world.request_dodge()
	check(world.reload_remaining == 0.0 and world.magazine == 1 and world.session.inventory.ammo == 2,
		"cancelled reload conserves reserve and magazine")
	world.dodge_remaining = 0.0
	world.begin_reload()
	world._physics_process(world.reload_remaining + 0.01)
	check(world.reload_remaining == 0.0 and world.magazine == 3 and world.session.inventory.ammo == 0,
		"partial reload transfers only available rounds")
	world._physics_process(0.1)
	check(world.magazine == 3 and world.session.inventory.ammo == 0, "completed reload cannot transfer twice")
	# A rejected action must leave ammunition, wear and stamina untouched.
	for state in ["windup", "recovery"]:
		world.player.attack_pending = state == "windup"
		world.player.attack_time = 0.3 if state == "recovery" else 0.0
		world.shot_cooldown = 0.0
		world.magazine = 3
		world.session.firearm_durability = 100.0
		world.stamina = 100.0
		world.shoot()
		if state == "windup":
			check(world.magazine == 3 and world.session.firearm_durability == 100.0
				and world.shot_cooldown == 0.0, "shot cannot overlap pending melee impact")
		else:
			check(world.magazine == 2 and world.session.firearm_durability == 95.0
				and world.shot_cooldown > 0.0, "shot remains available after melee impact")
		check(not world.begin_melee_swing() and world.stamina == 100.0,
			"duplicate melee cannot spend stamina during " + state)
	world.player.attack_pending = false
	world.player.attack_time = 0.0
	world.player.stun_time = 0.2
	world.stamina = 100.0
	world.request_dodge()
	check(world.dodge_remaining == 0.0 and world.stamina == 100.0, "stun rejects dodge without spending stamina")
	world.player.stun_time = 0.0
	world.dodge_remaining = 0.0
	world.stamina = 100.0
	world.player.attack_pending = true
	world.player.attack_time = 0.3
	world.request_dodge()
	check(world.dodge_remaining > 0.0 and world.stamina == 75.0 and not world.player.attack_pending
		and world.player.attack_time == 0.0, "valid dodge deliberately cancels pending melee")
	world.dodge_remaining = 0.0
	world.shot_cooldown = 0.0
	world.magazine = 3
	world.session.firearm_durability = 100.0
	world.shoot()
	check(world.magazine == 2 and world.session.firearm_durability == 95.0,
		"normal shot resumes after actions clear")
	# Recovery accrues only after the last world-owned action timer expires.
	for timer in ["dodge_remaining", "shot_cooldown", "reload_remaining"]:
		for steps in [1, 4]:
			world.stamina = 50.0
			world.session.hunger = 100.0
			world.session.thirst = 100.0
			world.dodge_remaining = 0.0
			world.shot_cooldown = 0.0
			world.reload_remaining = 0.0
			world.set(timer, 0.125)
			for i in range(steps):
				world._physics_process(0.25 / steps)
			check(is_equal_approx(world.stamina, 51.75), "recovery excludes %s duration with %d steps" % [timer, steps])
	world.stamina = 50.0
	world.player.attack_pending = true
	world.regenerate_stamina(1.0)
	check(world.stamina == 50.0, "pending melee impact blocks vigor recovery")
	world.player.attack_pending = false
	world.stamina = 50.0
	world.regenerate_stamina(-1.0)
	check(world.stamina == 50.0, "negative recovery delta cannot consume vigor")
	world.regenerate_stamina(1.0)
	check(world.stamina == 64.0, "idle recovery resumes at fourteen vigor per second")
	world.session.hunger = 0.0
	world.regenerate_stamina(1.0)
	check(world.stamina == 50.0, "depleted needs clamp recovery to current vigor limit")
	world.queue_free()
	await process_frame

func _test_world_interaction() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var target = world.pickups[1]
	world.player.position = target.position + Vector3(0, 0, 0.5)
	await physics_frame
	check(world.nearest_loot() == target, "interaction fixture has reachable resource")
	world.session.inventory.water = world.session.capacity - world.session.bag_count()
	var before: Dictionary = world.session.inventory.duplicate()
	var press := InputEventKey.new()
	press.physical_keycode = KEY_F
	press.pressed = true
	var release := press.duplicate() as InputEventKey
	release.pressed = false
	world._unhandled_input(press)
	world._unhandled_input(release)
	world._physics_process(0.016)
	check(world.session.inventory == before and target.visible and not world.session.collected.has(target.get_meta("id"))
		and world.hint_label.text.contains("cheia"), "short interaction press reaches full bag feedback")
	world.session.inventory.water -= 1
	world._physics_process(0.016)
	check(target.visible, "full bag rejection does not retry automatically")
	var echo := press.duplicate() as InputEventKey
	echo.echo = true
	world._unhandled_input(echo)
	world._physics_process(0.016)
	check(target.visible, "held interaction key does not retry automatically")
	world._unhandled_input(press)
	world.toggle_map()
	world.toggle_map()
	world._physics_process(0.016)
	check(target.visible, "opening map cancels queued interaction")
	world.paused = true
	world._unhandled_input(press)
	world.paused = false
	world._physics_process(0.016)
	check(target.visible, "paused interaction does not execute after resume")
	world._unhandled_input(press)
	world._unhandled_input(release)
	world._physics_process(0.016)
	check(not target.visible and world.session.bag_count() == world.session.capacity, "next short press collects once")
	world._physics_process(0.016)
	check(world.session.bag_count() == world.session.capacity, "consumed interaction cannot repeat next tick")
	world.queue_free()
	await process_frame

func _test_buffered_interaction() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var item = world.pickups[0]
	world.player.position = item.position + Vector3(0, 0, 0.5)
	await physics_frame
	var press := InputEventKey.new()
	press.keycode = KEY_F
	press.physical_keycode = KEY_F
	press.pressed = true
	var release := press.duplicate() as InputEventKey
	release.pressed = false
	var before: int = world.session.bag_count()
	# Deliver both events before a physics step, independent of render cadence.
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	check(world._interact_requested and not Input.is_action_pressed("interact"), "buffered tap delivers a queued interaction even after release")
	world._physics_process(0.016)
	check(not item.visible and world.session.bag_count() == before + 1, "delivered buffered tap collects exactly once")
	world._physics_process(0.016)
	check(world.session.bag_count() == before + 1 and not world._interact_requested, "next physics step does not repeat buffered tap")
	var second = world.pickups[1]
	world.player.position = second.position + Vector3(0, 0, 0.5)
	await physics_frame
	world.toggle_map()
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	world.toggle_map()
	world._physics_process(0.016)
	check(second.visible and not world._interact_requested, "buffered tap delivered in map does not leak into gameplay")
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	world._physics_process(0.016)
	check(not second.visible and world.session.bag_count() == before + 2, "fresh buffered tap works after closing map")
	world.queue_free()
	await process_frame

# Input.parse_input_event can defer delivery until an idle frame, while
# physics_frame may run several times before that frame at low render FPS.
func _test_interaction_physics_delivery() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var first = world.pickups[0]
	var second = world.pickups[1]
	var before: int = world.session.bag_count()
	var press := InputEventKey.new()
	press.keycode = KEY_F
	press.physical_keycode = KEY_F
	press.pressed = true
	var release := press.duplicate() as InputEventKey
	release.pressed = false
	world.player.position = first.position + Vector3(0, 0, 0.5)
	await physics_frame
	await physics_frame
	world.set_physics_process(true)
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	check(world._interact_requested, "flushed short tap reaches production event handler before physics")
	await physics_frame
	await physics_frame
	check(not first.visible and world.session.bag_count() == before + 1, "actual physics step collects flushed short tap exactly once")
	await physics_frame
	await physics_frame
	check(world.session.bag_count() == before + 1 and not world._interact_requested, "subsequent actual physics steps do not duplicate pickup")
	world.player.position = second.position + Vector3(0, 0, 0.5)
	await physics_frame
	await physics_frame
	world.toggle_map()
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	world.toggle_map()
	await physics_frame
	await physics_frame
	check(second.visible and world.session.bag_count() == before + 1, "delivered map tap stays blocked across actual physics steps")
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	await physics_frame
	await physics_frame
	check(not second.visible and world.session.bag_count() == before + 2, "fresh tap after closing map reaches actual physics")
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	await physics_frame
	await physics_frame
	Input.parse_input_event(press)
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	await physics_frame
	await physics_frame
	check(world.is_home() and world.session.bag_count() == 0, "flushed tap deposits cargo in actual physics step")
	world.queue_free()
	await process_frame

func _test_buffered_combat() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	var east = world.enemies[0]
	var north = world.enemies[1]
	east.position = Vector3(1, 0, 8)
	north.position = Vector3(0, 0, 7)
	world.player.aim_at(north.position)
	await physics_frame
	await physics_frame
	var east_hp: int = east.health
	var north_hp: int = north.health
	var motion := InputEventMouseMotion.new()
	motion.position = world.camera.unproject_position(east.position)
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.position = motion.position
	click.pressed = true
	var release := click.duplicate() as InputEventMouseButton
	release.pressed = false
	root.push_input(motion, true)
	root.push_input(click, true)
	root.push_input(release, true)
	check(east.health == east_hp - 35 and north.health == north_hp, "same-frame pointer movement and click hits new aim rather than previous direction")
	check(world.magazine == 3 and world.session.firearm_durability == 95, "short mouse click pays exactly one shot")
	root.push_input(click, true)
	root.push_input(release, true)
	check(world.magazine == 3 and world.session.firearm_durability == 95, "second click during cooldown cannot repeat shot")
	world.shot_cooldown = 0.0
	world.toggle_map()
	root.push_input(click, true)
	root.push_input(release, true)
	world.toggle_map()
	world._physics_process(0.016)
	check(world.magazine == 3, "mouse click blocked by map cannot leak into next physics frame")
	world.queue_free()
	await process_frame

func _deliver_physical_key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func _test_combat_physics_delivery() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	var origin := Vector3(-1, 0, 5)
	world.player.position = origin
	await physics_frame
	await physics_frame
	_deliver_physical_key(KEY_D, true)
	for i in range(20):
		await physics_frame
	_deliver_physical_key(KEY_D, false)
	await physics_frame
	await physics_frame
	var walked: float = world.player.position.distance_to(origin)
	check(walked > 0.7 and world.player.sprite.animation == "idle_east", "delivered movement press and release update real physics and animation")
	world.player.position = origin
	world.stamina = 100.0
	_deliver_physical_key(KEY_SHIFT, true)
	_deliver_physical_key(KEY_D, true)
	for i in range(20):
		await physics_frame
	_deliver_physical_key(KEY_D, false)
	_deliver_physical_key(KEY_SHIFT, false)
	await physics_frame
	await physics_frame
	check(world.player.position.distance_to(origin) > walked * 1.35 and world.stamina < 99.0 and world.last_noise_radius >= 5.0, "delivered sprint costs vigor and moves faster at actual physics cadence")
	var stopped: Vector3 = world.player.position
	for i in range(4):
		await physics_frame
	check(world.player.position.distance_to(stopped) < 0.01 and not world.player.sprinting, "delivered release leaves no stale movement or sprint")
	world.player.position = Vector3(0, 0, 8)
	var target = world.enemies[0]
	target.position = Vector3(1, 0, 8)
	world.player.aim_at(target.position)
	world.stamina = 100.0
	await physics_frame
	await physics_frame
	var hp: int = target.health
	_deliver_physical_key(KEY_SPACE, true)
	await physics_frame
	await physics_frame
	_deliver_physical_key(KEY_SPACE, false)
	check(world.player.attack_pending and world.stamina == 88.0 and target.health == hp, "delivered melee press starts one paid windup with no instant damage")
	for i in range(16):
		await physics_frame
	check(target.health == hp - 25 and world.session.melee_durability == 96.0, "real actor physics resolves exactly one melee impact")
	for i in range(30):
		await physics_frame
	check(target.health == hp - 25 and world.session.melee_durability == 96.0 and not world.player.attack_pending, "released attack does not repeat after recovery")
	world.queue_free()
	await process_frame

func _test_camera_aim() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	world._follow_camera(0.016)
	var east = world.enemies[0]
	var north = world.enemies[1]
	east.position = Vector3(2, 0, 8)
	north.position = Vector3(1, 0, 7)
	await physics_frame
	await physics_frame
	world.mouse_aiming = true
	world.aim_screen = world.camera.unproject_position(Vector3(1, 0, 8))
	world._update_pointer_aim()
	world.player.position = Vector3(1, 0, 8)
	world._physics_process(0.016)
	var projected: Vector2 = world.camera.unproject_position(world.aim_marker.position - Vector3(0, 0.025, 0))
	check(projected.distance_to(world.aim_screen) < 0.1, "aim marker remains under pointer after camera follows player")
	check(world.player.aim_direction.dot(Vector3.RIGHT) > 0.98, "camera tracking preserves relative pointer direction")
	var hp_east: int = east.health
	var hp_north: int = north.health
	world.aim_screen = world.camera.unproject_position(north.position)
	check(world.begin_melee_swing(), "pointer melee fixture starts swing")
	world.player_attack(world.player, Vector2.RIGHT)
	check(north.health == hp_north - 25 and east.health == hp_east, "melee impact uses latest pointer even before next world tick")
	world.queue_free()
	await process_frame

func _test_pointer_projection_precision() -> void:
	var world := PointerProbe.new()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.position = Vector3(0, 0, 8)
	world._follow_camera(0.0)
	world.mouse_aiming = true
	world.aim_screen = world.camera.unproject_position(Vector3(2, 0, 8))
	world._update_pointer_aim()
	var initial := world.projections
	for i in range(120):
		world._update_pointer_aim()
	check(world.projections == initial + 120 and world.camera.unproject_position(world.aim_marker.position - Vector3(0, 0.025, 0)).distance_to(world.aim_screen) < 0.1, "120 direct pointer projections preserve alignment")
	world.player.aim_at(Vector3(-1, 0, 8))
	world._update_pointer_aim()
	check(world.projections == initial + 121 and world.player.aim_direction.dot(Vector3.RIGHT) > 0.98, "direct projection restores externally changed aim direction")
	world.player.position += Vector3(0, 0, 0.5)
	world._update_pointer_aim()
	var expected: Vector3 = (Vector3(2, 0, 8) - world.player.global_position).normalized()
	check(world.projections == initial + 122 and world.player.aim_direction.dot(expected) > 0.98, "direct projection tracks player movement before camera follows")
	initial = world.projections
	world._follow_camera(0.0)
	world._update_pointer_aim()
	check(world.projections == initial + 1 and world.camera.unproject_position(world.aim_marker.position - Vector3(0, 0.025, 0)).distance_to(world.aim_screen) < 0.1, "camera movement preserves pointer alignment")
	initial = world.projections
	world.aim_screen += Vector2(20, 10)
	world._update_pointer_aim()
	check(world.projections == initial + 1, "pointer motion projects current cursor")
	initial = world.projections
	world.camera.size *= 0.8
	world._update_pointer_aim()
	check(world.projections == initial + 1 and world.camera.unproject_position(world.aim_marker.position - Vector3(0, 0.025, 0)).distance_to(world.aim_screen) < 0.1, "camera zoom preserves pointer alignment")
	initial = world.projections
	world.camera.h_offset += 0.5
	world._update_pointer_aim()
	check(world.projections == initial + 1, "camera offset projects current cursor")
	world.queue_free()
	await process_frame

func _test_enemy_impact_guards() -> void:
	for scene in ["survival_prototype", "isometric_3d"]:
		var world = load("res://cenas/prototipos/%s.tscn" % scene).instantiate()
		root.add_child(world)
		world.set_physics_process(false)
		world.player.set_physics_process(false)
		var survival: bool = scene == "survival_prototype"
		if survival:
			world.special_rng.seed = 42
			world.start_outing()
		for enemy in world.enemies:
			enemy.set_physics_process(false)
			enemy.position = Vector3(12, 0, 10)
		world.player.position = Vector3(0, 0, 8)
		var enemy = world.enemies[0]
		enemy.position = Vector3(0.8, 0, 8)
		await physics_frame
		await physics_frame
		var hp: int = world.player.health
		var enemy_hp: int = enemy.health
		if survival:
			world.player.immunity = 0.0
			enemy.stun_time = 0.2
			world.enemy_attack(enemy)
			check(world.player.health == hp, "stunned infected cannot resolve stale impact")
			enemy.stun_time = 0.0
			world.player.health = hp
			world.session.health = hp
			world.player.immunity = 0.0
		enemy.health = 0
		world.enemy_attack(enemy)
		check(world.player.health == hp, scene + " zero-health infected cannot deliver impact")
		enemy.health = enemy_hp
		world.player.health = hp
		if survival:
			world.session.health = hp
			world.player.immunity = 0.0
		world.enemy_attack(enemy)
		check(world.player.health == hp - (12 if survival else 10), scene + " valid nearby enemy retains expected damage")
		world.player.health = hp
		if survival:
			world.session.health = hp
			world.player.immunity = 0.0
		enemy.queue_free()
		world.enemy_attack(enemy)
		check(world.player.health == hp, scene + " queued removal cannot deliver stale impact")
		world.queue_free()
		await process_frame

func _test_dodge_damage() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	world._follow_camera(0.016)
	var enemy = world.enemies[0]
	enemy.position = Vector3(0.8, 0, 8)
	await physics_frame
	await physics_frame
	world.player.aim_at(Vector3(-1, 0, 8))
	world.mouse_aiming = true
	world.aim_screen = world.camera.unproject_position(Vector3(1, 0, 8))
	world.stamina = 100.0
	world.request_dodge()
	check(world.dodge_direction.dot(Vector3.RIGHT) > 0.98 and world.stamina == 75.0, "dodge without movement uses latest pointer direction")
	var hp: int = world.player.health
	world.player.immunity = 0.3
	world.enemy_attack(enemy)
	check(world.player.health == hp and world.dodge_remaining > 0.0 and world.stamina == 75.0, "immune hit does not interrupt dodge or spend additional stamina")
	world.player.immunity = 0.0
	world.player.velocity = Vector3.RIGHT * 9.5
	world.enemy_attack(enemy)
	check(world.player.health == hp - 12 and world.player.stun_time > 0.0, "dodge remains vulnerable when hit within reach")
	check(world.dodge_remaining == 0.0 and world.dodge_direction == Vector3.ZERO and world.player.velocity == Vector3.ZERO and world.stamina == 75.0, "actual hit cancels dodge motion without refunding stamina")
	var wounded: int = world.player.health
	var immunity: float = world.player.immunity
	var damage: float = world.damage_time
	world.enemy_attack(enemy)
	check(world.player.health == wounded and world.player.immunity == immunity and world.damage_time == damage, "consecutive immune impact does not refresh hit timers")
	world.request_dodge()
	check(world.dodge_remaining == 0.0 and world.stamina == 75.0, "stun prevents another dodge immediately after impact")
	world.player.stun_time = 0.0
	world.player.immunity = 0.0
	world.request_dodge()
	check(world.dodge_remaining > 0.0 and world.stamina == 50.0, "fresh dodge resumes after hit stun expires")
	world.queue_free()
	await process_frame

func _test_combat_interruptions() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.position = Vector3(0, 0, 8)
	world.stamina = 30.0
	world.player.sprinting = true
	world.player.velocity = Vector3.RIGHT * 5.0
	world.player.immunity = 0.0
	world.player.take_damage(10)
	check(not world.player.sprinting and world.player.velocity == Vector3.ZERO and world.stamina == 30.0, "actual hit immediately stops sprint without refunding vigor")
	world.magazine = 1
	world.session.inventory.ammo = 2
	world.begin_reload()
	world.shoot()
	check(not world.begin_melee_swing() and world.reload_remaining == 0.0 and world.magazine == 1 and world.stamina == 30.0, "stun rejects new combat actions without spending resources")
	world.player.stun_time = 0.0
	world.player.immunity = 0.0
	world.begin_reload()
	var remaining: float = world.reload_remaining
	world.player.take_damage(10)
	check(remaining > 0.0 and world.reload_remaining == remaining, "nonlethal damage preserves vulnerable reload")
	world._physics_process(remaining + 0.01)
	check(world.magazine == 3 and world.session.inventory.ammo == 0, "reload still completes after nonlethal interruption")
	world.player.stun_time = 0.0
	world.magazine = 1
	world.session.inventory.ammo = 2
	world.begin_reload()
	world.session.firearm_durability = 0.0
	world._physics_process(world.reload_remaining + 0.01)
	check(world.reload_remaining == 0.0 and world.magazine == 1 and world.session.inventory.ammo == 2, "broken firearm cancels pending reload without consuming reserve")
	world.session.firearm_durability = 100.0
	world.magazine = 1
	world.session.inventory.ammo = 2
	world.begin_reload()
	world.player.active = false
	world._physics_process(world.reload_remaining + 0.01)
	check(world.reload_remaining == 0.0 and world.magazine == 1 and world.session.inventory.ammo == 2, "inactive actor cannot complete pending reload")
	world.player.active = true
	world.stamina = 30.0
	world.player.sprinting = true
	world.request_dodge()
	check(world.dodge_remaining > 0.0 and not world.player.sprinting and world.stamina == 5.0, "dodge immediately replaces sprint and spends vigor once")
	world.dodge_remaining = 0.0
	check(not world.begin_melee_swing() and world.stamina == 5.0, "exhausted survivor cannot commit new melee")
	world.queue_free()
	await process_frame

func _test_stamina_capacity_transitions() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.session.hunger = 50.0
	world.session.thirst = 50.0
	world.stamina = 100.0
	world._physics_process(1.0)
	check(is_equal_approx(world.stamina, world.stamina_limit()) and world.stamina < 100.0, "needs reduce maximum vigor immediately in same world tick")
	world.session.hunger = 100.0
	world.session.thirst = 100.0
	world.stamina = 40.0
	world.paused = true
	world.regenerate_stamina(1.0)
	check(world.stamina == 40.0, "direct recovery respects paused simulation")
	world.paused = false
	world.toggle_skills()
	world.regenerate_stamina(1.0)
	check(world.stamina == 40.0, "direct recovery respects skills freeze")
	world.toggle_skills()
	world.stamina = 40.0
	world.player.sprinting = true
	world.player.sprint_exhausted = true
	world.toggle_map()
	check(not world.player.sprinting and world.player.sprint_exhausted, "map stops sprint without clearing exhaustion latch")
	world.regenerate_stamina(0.5)
	check(world.stamina == 47.0, "open map allows immediate stationary vigor recovery")
	world.toggle_map()
	world.stamina = 25.0
	world.request_dodge()
	check(world.stamina == 0.0 and world.dodge_remaining > 0.0, "exact dodge cost reaches zero without negative vigor")
	world.dodge_remaining = 0.0
	world.stamina = 12.0
	check(world.begin_melee_swing() and world.stamina == 0.0, "exact melee cost reaches zero without negative vigor")
	world.queue_free()
	await process_frame

func _test_special_damage() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	var special = world.find_infected("special")
	if special == null:
		special = world.spawn_special(Vector3(1, 0, 8))
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	special.position = Vector3(0.8, 0, 8)
	await physics_frame
	await physics_frame
	# Select a deterministic infectious roll without relying on a particular engine RNG version.
	var rng := RandomNumberGenerator.new()
	var seed_value := 0
	for candidate in range(100):
		rng.seed = candidate
		if rng.randf() < 0.35:
			seed_value = candidate
			break
	world.special_rng.seed = seed_value
	world.session.health = 80.75
	world.player.health = 80
	world.player.immunity = 0.3
	var state: int = world.special_rng.state
	world.enemy_attack(special)
	check(world.session.health == 80.75 and world.session.infection == 0.0 and world.special_rng.state == state, "immune special hit neither damages nor rolls infection")
	world.player.immunity = 0.0
	world.enemy_attack(special)
	check(world.player.health == 60 and is_equal_approx(world.session.health, 60.75) and world.session.infection == 1.0, "infectious damage preserves fractional health and starts infection")
	world.session.inventory.cure = 1
	world.consume("cure")
	check(world.session.infection == 0.0 and world.session.immunity_minutes == 4320.0, "cure clears infection and grants three days of immunity")
	world.player.immunity = 0.0
	world.special_rng.seed = seed_value
	world.enemy_attack(special)
	check(world.player.health == 40 and is_equal_approx(world.session.health, 40.75) and world.session.infection == 0.0, "cure immunity blocks reinfection but not damage or fractional health")
	world.session.immunity_minutes = 0.0
	world.player.immunity = 0.0
	world.special_rng.seed = seed_value
	world.session.health = 10.75
	world.player.health = 10
	state = world.special_rng.state
	world.enemy_attack(special)
	check(world.finished and world.is_home() and not world.session.permadead and world.session.infection == 0.0 and world.special_rng.state == state, "fatal uninfected bite resolves ordinary death without posthumous infection roll")
	world.recover_at_home()
	check(world.player.active and world.player.health == 30 and world.session.health == 30.0, "ordinary special-hit death restores the established rescue health")
	world.queue_free()
	await process_frame

func _test_special_spawn_lifecycle() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var original_count: int = world.enemies.size()
	var rejected = world.spawn_special(Vector3(4, 0, 8))
	check(rejected == null and not world.special_spawned and world.enemies.size() == original_count, "shelter cannot spawn special outside expedition")
	if rejected != null:
		world.enemies.erase(rejected)
		rejected.free()
		world.special_spawned = false
	world.start_outing()
	world.paused = true
	rejected = world.spawn_special(Vector3(4, 0, 8))
	check(rejected == null and not world.special_spawned, "paused simulation cannot spawn special")
	if rejected != null:
		world.enemies.erase(rejected)
		rejected.free()
		world.special_spawned = false
	world.paused = false
	for position in [Vector3(-4, 0, 8), Vector3(17, 0, 8), Vector3(4, 19, 8)]:
		rejected = world.spawn_special(position)
		check(rejected == null and not world.special_spawned and world.enemies.size() == original_count, "invalid spawn position rejected: %s" % position)
		if rejected != null:
			world.enemies.erase(rejected)
			rejected.free()
			world.special_spawned = false
	var special = world.spawn_special(Vector3(4, 0, 8))
	check(special != null and world.special_spawned and special.get_meta("id") == "special_rare" and world.enemies.size() == original_count + 1, "valid special spawn owns exactly one stable ID")
	special.set_physics_process(false)
	check(world.spawn_special(Vector3(13, 0, 2)) == null, "duplicate special spawn rejected")
	special.health = 0
	check(world.find_infected("special") == null, "infected lookup excludes zero-health actor before removal")
	world._remove_if_dead(special)
	check(world.special_spawned and world.dead_infected.count("special_rare") == 1 and world.spawn_special(Vector3(4, 0, 8)) == null, "special cannot respawn after death")
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	var path := "res://output/validation/task23-special-v52.json"
	if not FileAccess.file_exists(path) and not FileAccess.file_exists(path + ".tmp"):
		check(world.save_game(path) == OK and world.load_game(path) == OK and world.special_spawned and world.dead_infected.count("special_rare") == 1, "checkpoint preserves dead special singleton history")
		world.special_rng.seed = 42
		world.start_outing()
		check(world.spawn_special(Vector3(4, 0, 8)) == null and world.find_infected("special") == null, "loaded dead special never respawns")
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(path)
	else:
		check(false, "special checkpoint test refuses existing fixture")
	world.queue_free()
	await process_frame

func _test_consumable_feedback() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.session.stash.cure = 2
	world.session.stash.medicine = 2
	world.session.health = 99.5
	world.player.health = 99
	world.consume("medicine")
	check(world.session.health == 100.0 and world.player.health == 100 and world.session.stash.medicine == 1, "medicine heals fractional deficit from shelter stock")
	world.consume("medicine")
	check(world.session.stash.medicine == 1, "full health preserves remaining medicine")
	world.consume("cure")
	check(world.session.stash.cure == 2 and world.hint_label.text.contains("preservada"), "healthy survivor receives accurate unnecessary cure feedback")
	world.session.infection = 2.5
	world.consume("cure")
	check(world.session.infection == 0.0 and world.session.stash.cure == 1 and world.session.immunity_minutes == 4320.0 and world.hint_label.text.contains("3 dias"), "successful cure explicitly reports duration of protection")
	world.session.infection = 10.0
	world.session.immunity_minutes = 0.0
	world.session.health = 0.0
	world.player.health = 0
	world.player.active = false
	world.consume("medicine")
	world.consume("cure")
	check(world.session.health == 0.0 and world.session.infection == 10.0 and world.session.stash.medicine == 1 and world.session.stash.cure == 1, "inactive zero-health actor cannot consume resources before defeat resolves")
	world.queue_free()
	await process_frame

func _test_provision_rest_integration() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.active = false
	world.toggle_rest()
	check(not world.session.resting, "inactive shelter actor cannot start rest")
	world.session.resting = false
	world.player.active = true
	world.session.health = 60.25
	world.player.health = 60
	world.session.infection = 2.0
	world.toggle_rest()
	check(world.session.resting and world.hint_label.text.to_lower().contains("infec"), "infected rest warns natural healing is unavailable")
	world._physics_process(1.0)
	check(is_equal_approx(world.session.health, 60.15) and world.player.health == 60, "infected rest preserves fractional health loss instead of healing")
	world.session.stash.cure = 1
	world.consume("cure")
	world._physics_process(1.0)
	check(world.session.resting and is_equal_approx(world.session.health, 62.15) and world.player.health == 62, "cure restores gradual shelter healing without resetting rest")
	world.toggle_rest()
	world.session.hunger = 20.0
	world.session.thirst = 30.0
	world.stamina = 40.0
	world.session.stash.food = 1
	world.session.stash.water = 1
	world.consume("food")
	check(world.session.hunger == 55.0 and world.stamina_limit() == 80.0 and world.stamina == 40.0 and world.session.stash.food == 0, "food raises effort capacity without instantly restoring vigor")
	world.consume("water")
	check(world.session.thirst == 70.0 and world.stamina_limit() == 100.0 and world.stamina == 40.0 and world.session.stash.water == 0, "water restores remaining capacity without free vigor")
	world.regenerate_stamina(0.5)
	check(world.stamina == 47.0, "restored capacity still requires ordinary recovery time")
	world.start_outing()
	world.session.hunger = 20.0
	world.session.inventory.food = 1
	world.session.inventory.medicine = 1
	world.session.health = 60.25
	world.player.health = 60
	check(world.begin_melee_swing(), "provision integration commits melee")
	world.consume("food")
	check(world.session.inventory.food == 1 and world.session.hunger == 20.0, "committed melee preserves blocked food")
	world.consume("medicine")
	check(world.session.inventory.medicine == 0 and is_equal_approx(world.session.health, 95.25) and world.player.health == 95, "portable medicine remains usable in combat with fractional health intact")
	world.queue_free()
	await process_frame

func _test_notice_priority() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.notice_time = 0.0
	world._update_hud()
	check(world.hud.help_label.text.contains(world.hint_label.text), "shelter help mirrors current prompt in same refresh")
	world.start_outing()
	world.player.position = Vector3(0, 0, 8)
	world.session.minute = 17 * 60 + 10
	world.warned_dusk = false
	world.player.immunity = 0.0
	world.player.take_damage(10)
	world._physics_process(0.016)
	check(world.hint_label.text.contains("Ferido") and not world.warned_dusk, "dusk warning cannot overwrite active damage feedback")
	world._physics_process(0.4)
	world._physics_process(0.016)
	check(world.warned_dusk and world.hint_label.text.contains("escurecer"), "deferred dusk warning appears after damage overlay expires")
	world.session.minute = 16 * 60
	world._physics_process(0.016)
	check(not world.warned_dusk, "daytime resets dusk warning for next cycle")
	world.session.hunger = 0.0
	world.session.thirst = 0.0
	world.notice_time = 0.0
	world._update_hud()
	check(world.hint_label.text.contains("FOME") and world.hint_label.text.contains("SEDE"), "critical needs display persistent combined warning")
	world._show_notice("COMBAT PRIORITY")
	world._update_hud()
	check(world.hint_label.text == "COMBAT PRIORITY", "critical needs do not overwrite explicit combat notice")
	world.session.hunger = 60.0
	world.session.thirst = 60.0
	world.notice_time = 0.0
	world._update_hud()
	check(not world.hint_label.text.contains("FOME") and not world.hint_label.text.contains("COMBAT PRIORITY"), "recovered needs clear expired warning immediately")
	world.session.health = 0.001
	world.player.health = 1
	world.session.infection = 99.999
	world.session.minute = 17 * 60 + 10
	world.warned_dusk = false
	world._physics_process(1.0)
	check(world.finished and world.session.permadead and not world.warned_dusk and not world.hint_label.text.contains("escurecer"), "terminal infection notice outranks dusk in same tick")
	world.queue_free()
	await process_frame

func _test_workshop_world() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.session.stash.scrap = 8
	world.session.firearm_durability = 0.0
	world.session.melee_durability = 40.0
	world.player.active = false
	world.repair("firearm")
	world.upgrade()
	check(world.session.stash.scrap == 8 and world.session.firearm_durability == 0.0 and world.session.handling_level == 0, "inactive actor cannot spend workshop resources")
	world.player.active = true
	world.session.stash.scrap = 8
	world.session.firearm_durability = 0.0
	world.session.handling_level = 0
	world.repair("firearm")
	check(world.session.stash.scrap == 6 and world.session.firearm_durability == 100.0 and world.session.melee_durability == 40.0, "normal workshop repairs only requested weapon for two scrap")
	world.repair("firearm")
	check(world.session.stash.scrap == 6 and world.hint_label.text.contains("preservada"), "full weapon preserves scrap with accurate feedback")
	world.session.stash.manual_workshop = 1
	check(world.session.study_manual("manual_workshop"), "workshop manual enables discounted repair")
	world.repair("melee")
	check(world.session.stash.scrap == 5 and world.session.melee_durability == 100.0 and world.hint_label.text.contains("-1"), "discounted repair reports actual single scrap cost")
	world.upgrade()
	check(world.session.handling_level == 1 and world.session.stash.scrap == 1 and is_equal_approx(world.session.reload_duration(), 1.5), "handling upgrade charges four scrap and reduces reload")
	world.upgrade()
	check(world.session.stash.scrap == 1 and world.hint_label.text.contains("adquirida"), "owned upgrade reports ownership without additional spending")
	world.start_outing()
	world.session.stash.scrap = 8
	world.session.firearm_durability = 0.0
	world.repair("firearm")
	check(world.session.firearm_durability == 0.0 and world.session.stash.scrap == 8, "repair outside shelter leaves stock untouched")
	world.magazine = 0
	world.session.inventory.ammo = 2
	world.begin_reload()
	check(world.reload_remaining == 0.0 and world.session.inventory.ammo == 2 and world.hint_label.text.contains("quebrada"), "broken firearm refuses reload with accurate reason")
	world.queue_free()
	await process_frame

func _test_workshop_precision() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.session.xp = 30
	check(world.session.buy_skill("workshop_1") and world.session.buy_skill("workshop_2"), "workshop precision fixture acquires both skills")
	world.session.stash.scrap = 4
	world.upgrade()
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	await physics_frame
	await physics_frame
	world.session.melee_durability = 32.0
	var swings := 0
	for i in range(10):
		world.stamina = 100.0
		if world.begin_melee_swing():
			swings += 1
			world.player_attack(world.player, Vector2.RIGHT)
	check(swings == 10 and world.session.melee_durability == 0.0 and not world.can_melee(), "ten discounted 3.2 wear swings exhaust exactly 32 durability")
	world.stamina = 100.0
	check(not world.begin_melee_swing() and world.stamina == 100.0, "roundoff residue cannot fund an extra melee swing")
	world.session.firearm_durability = 4.0
	world.magazine = 2
	world.shoot()
	check(world.session.firearm_durability == 0.0 and world.magazine == 1, "discounted firearm wear exhausts four durability exactly")
	world.shot_cooldown = 0.0
	world.shoot()
	check(world.magazine == 1, "broken discounted firearm cannot shoot again")
	world.session.firearm_durability = 100.0
	world.magazine = 0
	world.session.inventory.ammo = 3
	world.begin_reload()
	check(is_equal_approx(world.reload_remaining, 1.275), "handling and workshop reload multipliers stack to 1.275 seconds")
	for i in range(50):
		world._physics_process(0.025)
	check(world.magazine == 0 and world.session.inventory.ammo == 3 and world.reload_remaining > 0.0, "fractional reload never transfers ammunition early")
	world._physics_process(0.025)
	check(world.reload_remaining == 0.0 and world.magazine == 3 and world.session.inventory.ammo == 0, "fractional reload completes on exact interval despite roundoff")
	world._physics_process(0.025)
	check(world.magazine == 3 and world.session.inventory.ammo == 0, "completed fractional reload cannot transfer twice")
	world.queue_free()
	await process_frame

func _test_combat_timers() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.stamina = 50.0
	world.dodge_remaining = 0.18
	world.dodge_direction = Vector3.RIGHT
	world.shot_cooldown = 0.45
	world.damage_time = 0.3
	world.tracer_time = 0.3
	for i in range(27):
		world._physics_process(0.18 / 27.0)
	check(world.dodge_remaining == 0.0 and world.dodge_direction == Vector3.ZERO, "exact dodge duration clears timer and direction")
	check(is_equal_approx(world.stamina, 50.0), "overlapping shot cooldown prevents dodge-expiry recovery")
	world.dodge_remaining = 0.0
	world.dodge_direction = Vector3.ZERO
	world.shot_cooldown = 0.45
	world.damage_time = 0.3
	world.tracer_time = 0.3
	for i in range(3):
		world._physics_process(0.1)
	check(world.damage_time == 0.0 and world.damage_overlay.color.a == 0.0 and world.tracer_time == 0.0, "expired visual timers reach exact zero")
	world.shot_cooldown = 0.45
	for i in range(3):
		world._physics_process(0.15)
	check(world.shot_cooldown == 0.0, "shot cooldown expires exactly after three equal steps")
	world.stamina = 50.0
	world.dodge_remaining = 0.18
	world.dodge_direction = Vector3.RIGHT
	world.toggle_map()
	check(world.dodge_remaining == 0.0 and world.dodge_direction == Vector3.ZERO, "map interruption clears complete dodge state")
	world.toggle_map()
	world.shot_cooldown = 0.45
	world.damage_time = 0.3
	world.find_progress = 10.0
	world._physics_process(-0.1)
	check(world.shot_cooldown == 0.45 and world.damage_time == 0.3 and world.find_progress == 10.0, "invalid negative tick cannot extend combat timers")
	world.queue_free()
	await process_frame

func _test_tracer_lifecycle() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	world.player.aim_at(Vector3(1, 0, 8))
	await physics_frame
	await physics_frame
	world.shoot()
	var first = world.tracer
	var mesh = first.mesh
	var material = first.material_override
	check(first.visible and world.tracer_time == 0.09, "valid shot immediately shows tracer")
	world.paused = true
	world._physics_process(0.2)
	check(first.visible and world.tracer_time == 0.09, "pause freezes active tracer lifetime")
	world.paused = false
	world._physics_process(0.09)
	check(not first.visible and not first.is_queued_for_deletion() and world.tracer_time == 0.0, "expired tracer hides immediately and remains reusable")
	world.shot_cooldown = 0.0
	world.player.aim_at(Vector3(0, 0, 7))
	world.shoot()
	check(world.tracer == first and world.tracer.mesh == mesh and world.tracer.material_override == material and world.tracer.visible, "next shot reuses tracer node mesh and material")
	check(world.tracer.mesh.get_surface_count() == 1 and world.tracer_time == 0.09, "reused tracer replaces previous geometry and refreshes lifetime")
	world.shot_cooldown = 0.0
	world.shoot()
	check(world.tracer == first and first.visible and not first.is_queued_for_deletion(), "consecutive shot replaces active tracer without duplicate node")
	var active = world.tracer
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	check(world.is_home() and not is_instance_valid(world.tracer) and not active.visible and active.is_queued_for_deletion(), "shelter transition hides and releases tracer immediately")
	world.queue_free()
	await process_frame

func _test_map_redraw() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.position = Vector3(0, 0, 8)
	var redraws := [0]
	world.map_panel.draw.connect(func(): redraws[0] += 1)
	world.toggle_map()
	await process_frame
	await process_frame
	var initial: int = redraws[0]
	check(initial > 0 and world.map_panel.player_position == Vector2(0, 8), "opening map draws current player marker")
	for i in range(6):
		world._update_hud()
		await process_frame
	check(redraws[0] == initial, "unchanged open map avoids redundant redraws")
	world.player.position = Vector3(1, 0, 8)
	world._update_hud()
	await process_frame
	await process_frame
	check(redraws[0] > initial and world.map_panel.player_position == Vector2(1, 8), "player movement immediately invalidates map rendering")
	initial = redraws[0]
	world.exploration.visit(Vector3(3, 0, -3.5))
	world._update_hud()
	await process_frame
	await process_frame
	check(redraws[0] > initial, "new exploration knowledge invalidates map rendering")
	initial = redraws[0]
	world.exploration.set_waypoint(Vector2(2, 8))
	world._update_hud()
	await process_frame
	await process_frame
	check(redraws[0] > initial, "waypoint change invalidates map rendering")
	initial = redraws[0]
	world.exploration.clear_waypoint()
	world._update_hud()
	await process_frame
	await process_frame
	check(redraws[0] > initial, "waypoint removal invalidates map rendering")
	world.toggle_map()
	world.player.position = Vector3(2, 0, 8)
	world.toggle_map()
	await process_frame
	await process_frame
	check(world.map_panel.player_position == Vector2(2, 8), "reopened map immediately updates player position")
	world.queue_free()
	await process_frame

func _test_hud_refresh_cost() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var original = world.hud
	var probe := HudProbe.new()
	probe.world = world
	world.add_child(probe)
	world.hud = probe
	world.hint_label = probe.notice_label
	original.queue_free()
	world.notice_time = 0.0
	world._update_hud()
	var initial := probe.refresh_count
	for i in range(120):
		world._update_hud()
	check(initial == 1 and probe.refresh_count == initial, "120 unchanged HUD samples do not repeat full refresh")
	world.session.hunger = 99.25
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.food_bar.value < 100.0, "fractional need change refreshes bar immediately")
	initial = probe.refresh_count
	var previous_food: float = probe.food_bar.value
	world.session.hunger = 99.1
	world._update_hud()
	check(probe.refresh_count == initial and probe.food_bar.value < previous_food, "sub-percent food drain updates bar without full HUD refresh")
	world.session.thirst = 99.8
	world._update_hud()
	initial = probe.refresh_count
	var previous_water: float = probe.water_bar.value
	world.session.thirst = 99.6
	world._update_hud()
	check(probe.refresh_count == initial and probe.water_bar.value < previous_water, "sub-percent water drain updates bar without full HUD refresh")
	world.session.hunger = 98.9
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.needs_label.text.contains("098"), "integer food boundary updates HUD text immediately")
	initial = probe.refresh_count
	world.session.stash.food += 1
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.home_stock.text.contains("Comida 3"), "in-place stash mutation invalidates HUD")
	initial = probe.refresh_count
	world._show_notice("SHELTER NOTICE")
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.help_label.text.contains("SHELTER NOTICE"), "shelter notice refreshes help immediately")
	initial = probe.refresh_count
	world.paused = true
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.pause_panel.visible and not probe.home_panel.visible, "pause invalidates HUD visibility")
	world.paused = false
	world.special_rng.seed = 42
	world.start_outing()
	check(not probe.home_panel.visible and probe.bag_panel.visible, "outing refreshes visible panels")
	initial = probe.refresh_count
	world.session.inventory.water += 1
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.bag_label.text.contains("1"), "inventory mutation refreshes backpack")
	initial = probe.refresh_count
	world.magazine = 1
	world.reload_remaining = 1.5
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.gear_label.text.contains("RECARGA 1.5s"), "reload changes refresh gear immediately")
	initial = probe.refresh_count
	world.reload_remaining = 1.49
	world._update_hud()
	check(probe.refresh_count == initial and probe.gear_label.text.contains("RECARGA 1.5s"), "unchanged rounded reload text skips full refresh")
	world.reload_remaining = 0.01
	world._update_hud()
	check(probe.gear_label.text.contains("RECARGA 0.0s"), "positive reload remains distinct from completed reload")
	world.reload_remaining = 0.0
	world._update_hud()
	check(probe.gear_label.text.contains("PRONTA"), "zero reload immediately displays readiness")
	var inventory: Dictionary = world.session.inventory
	var keys := inventory.keys()
	var values := inventory.values()
	keys[0] = "water"
	keys[1] = "food"
	var replacement: Dictionary = {}
	for i in range(keys.size()):
		replacement[keys[i]] = values[i]
	var old_bag: String = probe.bag_label.text
	initial = probe.refresh_count
	world.session.inventory = replacement
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.bag_label.text != old_bag, "inventory replacement with identical value order but different keys refreshes backpack")
	initial = probe.refresh_count
	var equivalent: Dictionary = {}
	keys.reverse()
	for key in keys:
		equivalent[key] = replacement[key]
	world.session.inventory = equivalent
	world._update_hud()
	check(probe.refresh_count == initial, "equivalent inventory with different insertion order skips refresh")
	var stock: Dictionary = world.session.stash
	keys = stock.keys()
	values = stock.values()
	keys[0] = "water"
	keys[1] = "food"
	replacement = {}
	for i in range(keys.size()):
		replacement[keys[i]] = values[i]
	var old_stock: String = probe.home_stock.text
	initial = probe.refresh_count
	world.session.stash = replacement
	world._update_hud()
	check(probe.refresh_count == initial + 1 and probe.home_stock.text != old_stock, "stash replacement with identical value order but different keys refreshes stock")
	world.queue_free()
	await process_frame

func _test_scene_refresh_cost() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var light := LightProbe.new()
	world.scene_lighting = light
	world.session.minute = 960.0
	world._sync_environment()
	for i in range(120):
		world.session.minute = 960.0 + float(i) / 121.0
		world._sync_environment()
	check(light.updates == 1 and light.last_minute == 960.0, "120 same-minute updates avoid redundant lighting calls")
	world.session.minute = 961.0
	world._sync_environment()
	check(light.updates == 2 and light.last_minute == 961.0, "new minute immediately updates lighting")
	var replacement := LightProbe.new()
	world.scene_lighting = replacement
	world._sync_environment()
	check(replacement.updates == 1 and replacement.last_minute == 961.0, "replacement lighting rig receives same-minute snapshot")
	world.session.minute = 1080.0
	world._sync_environment()
	check(world.night_overlay.color.a == 0.0, "night shelter remains free of danger overlay")
	world.special_rng.seed = 42
	world.start_outing()
	check(is_equal_approx(world.night_overlay.color.a, 0.32), "night departure updates danger overlay without minute change")
	world._follow_camera(0.0)
	var expected: Transform3D = world.camera.global_transform
	var initial: int = Time.get_ticks_usec()
	for i in range(1200):
		world._follow_camera(0.0)
	print("SCENE_CAMERA_STATIC_US ", Time.get_ticks_usec() - initial)
	check(world.camera.global_transform.is_equal_approx(expected), "stationary camera preserves exact framing across repeated calls")
	world.camera.position += Vector3(1, 0, 0)
	world._follow_camera(0.0)
	check(world.camera.global_transform.is_equal_approx(expected), "external camera displacement invalidates cached framing")
	world.player.position += Vector3(0.5, 0, 0)
	world._follow_camera(0.0)
	check(world.camera.global_position.is_equal_approx(expected.origin + Vector3(0.5, 0, 0)), "moving player immediately updates camera")
	var sign = world._district_signs[1]
	var id: String = sign.get_meta("poi")
	world.exploration.discovered.erase(id)
	world._update_hud()
	check(not sign.visible, "undiscovered district sign remains hidden")
	world.exploration.discovered[id] = true
	world._update_hud()
	check(sign.visible, "district discovery updates sign immediately")
	world.queue_free()
	await process_frame

func _test_camera_fixed_basis() -> void:
	var camera_helper = preload("res://codigo/apresentacao/camera_isometrica.gd")
	for scene in ["survival_prototype", "isometric_3d"]:
		var world = load("res://cenas/prototipos/%s.tscn" % scene).instantiate()
		root.add_child(world)
		world.set_physics_process(false)
		world.player.set_physics_process(false)
		for enemy in world.enemies:
			enemy.set_physics_process(false)
		var reference := Camera3D.new()
		world.add_child(reference)
		reference.current = false
		var matches := true
		for at in [Vector3(0, 0, 8), Vector3(-7.25, 0, 3.1), Vector3(14.8, 0.4, -12.3)]:
			world.player.position = at
			camera_helper.follow(reference, world.player)
			world._follow_camera(0.0)
			matches = matches and world.camera.global_transform.is_equal_approx(reference.global_transform)
		check(matches, scene + " fixed camera basis matches original framing at multiple positions")
		world.camera.rotate_y(0.5)
		world._follow_camera(0.0)
		check(world.camera.global_transform.is_equal_approx(reference.global_transform), scene + " external camera rotation is corrected")
		world.camera.get_parent().position += Vector3(1, 0, -1)
		world._follow_camera(0.0)
		check(world.camera.global_transform.is_equal_approx(reference.global_transform), scene + " translated camera rig retains world-space framing")
		world.queue_free()
		await process_frame

func _test_isometric_interaction() -> void:
	var world = load("res://cenas/prototipos/isometric_3d.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var item = world.pickups[0]
	world.player.position = item.position + Vector3(0, 0, 0.5)
	await physics_frame
	check(world.nearest_loot() == item, "isometric interaction fixture is reachable")
	var press := InputEventKey.new()
	press.physical_keycode = KEY_F
	press.pressed = true
	var release := press.duplicate() as InputEventKey
	release.pressed = false
	world._unhandled_input(press)
	world._unhandled_input(release)
	world._physics_process(0.016)
	check(world.player.supplies == 1 and bool(item.get_meta("collected")), "isometric short press collects once")
	world._physics_process(0.016)
	check(world.player.supplies == 1, "isometric next tick does not repeat interaction")
	var next = world.pickups[1]
	world.player.position = next.position + Vector3(0, 0, 0.5)
	var echo := press.duplicate() as InputEventKey
	echo.echo = true
	world._unhandled_input(echo)
	world._physics_process(0.016)
	check(not bool(next.get_meta("collected")), "isometric held key cannot collect next resource")
	world._unhandled_input(press)
	world._finish(false)
	world._physics_process(0.016)
	check(not bool(next.get_meta("collected")) and world.finished and not world.won, "isometric defeat discards queued interaction")
	world.queue_free()
	await process_frame

func _test_melee_commitment() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.position = Vector3(0, 0, 8)
	var enemy = world.enemies[0]
	enemy.position = world.player.position + Vector3(1, 0, 0)
	world.player.aim_at(enemy.position)
	await physics_frame
	var hp: int = enemy.health
	world.player_attack(world.player, Vector2.RIGHT)
	check(enemy.health == hp and world.session.melee_durability == 100.0, "uncommitted melee callback cannot spend durability or damage")
	world.stamina = 100.0
	check(world.begin_melee_swing() and world.stamina == 88.0, "committed melee spends vigor once")
	world.player_attack(enemy, Vector2.RIGHT)
	check(world.session.melee_durability == 100.0 and enemy.health == hp, "foreign actor cannot resolve player swing")
	world.player_attack(world.player, Vector2.RIGHT)
	check(world.session.melee_durability == 96.0 and enemy.health == hp - 25, "committed impact resolves once")
	world.player_attack(world.player, Vector2.RIGHT)
	check(world.session.melee_durability == 96.0 and enemy.health == hp - 25, "duplicate impact cannot spend durability or damage")
	world.stamina = 100.0
	check(world.begin_melee_swing(), "next melee may commit")
	world.request_dodge()
	world.dodge_remaining = 0.0
	world.player_attack(world.player, Vector2.RIGHT)
	check(world.session.melee_durability == 96.0, "cancelled melee cannot resolve after dodge ends")
	check(world.begin_melee_swing(), "melee may commit after dodge")
	world.toggle_map()
	world.toggle_map()
	world.player_attack(world.player, Vector2.RIGHT)
	check(world.session.melee_durability == 96.0, "map cancels stale melee impact")
	world.stamina = 100.0
	check(world.begin_melee_swing(), "melee may commit after map closes")
	world.player.immunity = 0.0
	world.player.take_damage(1)
	world.player.stun_time = 0.0
	world.player_attack(world.player, Vector2.RIGHT)
	check(world.session.melee_durability == 96.0, "hit cancels stale melee impact")
	world.queue_free()
	await process_frame

func _test_melee_targets() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	world.player.aim_at(Vector3(1, 0, 8))
	var first = world.enemies[0]
	var second = world.enemies[1]
	var blocked = world.enemies[2]
	var stale = world.enemies[3]
	first.position = Vector3(1, 0, 8)
	second.position = Vector3(1, 0, 8.4)
	blocked.position = Vector3(1, 0, 7.5)
	stale.position = Vector3(0.8, 0, 8.8)
	stale.health = 0
	stale.active = false
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.2, 1.2, 0.2)
	shape.shape = box
	wall.add_child(shape)
	world.add_child(wall)
	wall.position = Vector3(0.5, 0.4, 7.75)
	await physics_frame
	var hp1: int = first.health
	var hp2: int = second.health
	var hp3: int = blocked.health
	var xp: int = world.session.xp
	check(world.begin_melee_swing(), "multi-target swing starts")
	world.player_attack(world.player, Vector2.RIGHT)
	check(first.health == hp1 - 25 and second.health == hp2 - 25, "one sweep hits both reachable targets")
	check(blocked.health == hp3, "sweep does not hit through wall")
	check(world.session.xp == xp and not world.dead_infected.has(str(stale.get_meta("id"))), "inactive dead target cannot award a new kill")
	check(world.session.melee_durability == 96.0, "multi-target sweep pays one durability cost")
	wall.position = world.player.position + Vector3(0, 0.4, 0)
	await physics_frame
	var hp_after: int = first.health
	check(world.begin_melee_swing(), "second sweep starts")
	world.player_attack(world.player, Vector2.RIGHT)
	check(first.health == hp_after, "sweep starting inside solid geometry cannot hit through it")
	world.queue_free()
	await process_frame

func _test_melee_retiring_targets() -> void:
	for scene in ["survival_prototype", "isometric_3d"]:
		var world = load("res://cenas/prototipos/%s.tscn" % scene).instantiate()
		root.add_child(world)
		world.set_physics_process(false)
		world.player.set_physics_process(false)
		var survival: bool = scene == "survival_prototype"
		if survival:
			world.special_rng.seed = 42
			world.start_outing()
		for enemy in world.enemies:
			enemy.set_physics_process(false)
			enemy.position = Vector3(12, 0, 10)
		world.player.position = Vector3(0, 0, 8)
		if survival:
			world.player.aim_at(Vector3(1, 0, 8))
		var retiring = world.enemies[0]
		var dead = world.enemies[1]
		var live = world.enemies[2]
		retiring.position = Vector3(1, 0, 8)
		dead.position = Vector3(1, 0, 8.4)
		live.position = Vector3(1, 0, 7.6)
		await physics_frame
		await physics_frame
		var retiring_hp: int = retiring.health
		var live_hp: int = live.health
		retiring.queue_free()
		dead.health = 0
		if survival:
			check(world.begin_melee_swing(), "retiring-target fixture commits swing")
		world.player_attack(world.player, Vector2.ONE)
		check(retiring.health == retiring_hp, scene + " queued target cannot receive melee damage")
		check(world.enemies.has(dead) and dead.active, scene + " zero-health target cannot be killed twice")
		check(live.health == live_hp - 25, scene + " valid adjacent target still receives sweep damage")
		world.queue_free()
		await process_frame

func _test_enemy_lookup_cost() -> void:
	var world := EnemyProbe.new()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var first = world.enemies[0]
	var second = world.enemies[1]
	var third = world.enemies[2]
	world.membership_checks = 0
	check(world.find_infected("missing") == null and world.membership_checks == 0, "missing type scans existing members without repeated membership tests")
	world.membership_checks = 0
	check(world.find_infected("walker") == first and world.membership_checks == 0, "type lookup preserves first valid actor without membership rescan")
	first.health = 0
	check(world.find_infected("walker") == second, "type lookup skips dead first actor")
	second.queue_free()
	check(world.find_infected("walker") == world.enemies[5], "type lookup skips queued actor and preserves order")
	world.actors.remove_child(third)
	world.add_child(third)
	check(world.find_infected("crawler") == world.enemies[3], "type lookup skips reparented actors")
	world.enemies.erase(third)
	check(not world._enemy_can_impact(third), "external impact still validates membership")
	world.queue_free()
	await process_frame

func _test_shot_targets() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	world.player.aim_at(Vector3(1, 0, 8))
	var first = world.enemies[0]
	var second = world.enemies[1]
	first.position = Vector3(1, 0, 8)
	second.position = Vector3(2, 0, 8)
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.2, 1.2, 0.3)
	shape.shape = box
	wall.add_child(shape)
	world.add_child(wall)
	wall.position = world.player.position + Vector3(0, 0.43, 0)
	await physics_frame
	var hp: int = first.health
	var hp2: int = second.health
	var xp: int = world.session.xp
	world.shoot()
	check(first.health == hp and second.health == hp2, "shot originating inside solid geometry cannot reach enemies")
	check(world.magazine == 3 and world.session.firearm_durability == 95.0, "blocked shot pays one ammunition and wear cost")
	wall.position = Vector3(-8, 0.4, 8)
	await physics_frame
	first.health = 0
	first.active = false
	world.shot_cooldown = 0.0
	world.shoot()
	check(world.session.xp == xp and not world.dead_infected.has(str(first.get_meta("id"))), "shot against inactive corpse cannot award kill")
	check(second.health == hp2, "first collider stops shot rather than hitting through it")
	first.position = Vector3(12, 0, 10)
	await physics_frame
	second.health = 30
	var id: String = str(second.get_meta("id"))
	world.shot_cooldown = 0.0
	world.shoot()
	check(second.health == 0 and not world.enemies.has(second) and world.dead_infected.count(id) == 1 and world.session.xp == xp + 1, "live lethal shot records one kill and one XP")
	world._remove_if_dead(second)
	check(world.dead_infected.count(id) == 1 and world.session.xp == xp + 1, "repeated removal does not duplicate kill or XP")
	var duplicate = world.enemies[2]
	duplicate.set_meta("id", id)
	duplicate.health = 0
	world._remove_if_dead(duplicate)
	check(not world.enemies.has(duplicate) and world.dead_infected.count(id) == 1 and world.session.xp == xp + 1, "duplicate enemy ID cannot award a second kill")
	world.queue_free()
	await process_frame

func _test_shot_retiring_targets() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	world.player.aim_at(Vector3(1, 0, 8))
	var retiring = world.enemies[0]
	var live = world.enemies[1]
	retiring.position = Vector3(1, 0, 8)
	live.position = Vector3(2, 0, 8)
	await physics_frame
	await physics_frame
	var hp: int = retiring.health
	var live_hp: int = live.health
	var xp: int = world.session.xp
	retiring.queue_free()
	world.shoot()
	check(retiring.health == hp and live.health == live_hp and world.session.xp == xp, "retiring collider blocks shot without damage or XP")
	var vertices: PackedVector3Array = world.tracer.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	check(vertices.size() == 2 and vertices[0].is_equal_approx(Vector3(0, 0.43, 8)) and vertices[1].x > 0.0 and vertices[1].x < 1.0, "tracer terminates at first retiring collider")
	check(world.magazine == 3 and world.session.firearm_durability == 95.0, "blocked retiring collider still costs one shot")
	await process_frame
	await physics_frame
	world.shot_cooldown = 0.0
	world.shoot()
	check(live.health == live_hp - 35 and world.magazine == 2, "next shot reaches live target after retiring collider disappears")
	world.shot_cooldown = 0.0
	world.player.active = false
	var bullets: int = world.magazine
	var durability: float = world.session.firearm_durability
	world.shoot()
	check(world.magazine == bullets and world.session.firearm_durability == durability and world.shot_cooldown == 0.0, "inactive survivor cannot spend ammunition or weapon durability")
	world.player.active = true
	world.player.health = 0
	world.shoot()
	check(world.magazine == bullets and world.session.firearm_durability == durability, "zero-health survivor cannot fire before defeat transition")
	world.queue_free()
	await process_frame

func _test_action_state_guards() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.magazine = 1
	world.session.inventory.ammo = 2
	world.stamina = 100.0
	world.player.active = false
	check(world.player_action_locked() and not world.can_sprint(), "inactive survivor locks movement actions")
	check(not world.begin_melee_swing() and world.stamina == 100.0, "inactive survivor cannot commit melee")
	world.begin_reload()
	check(world.reload_remaining == 0.0, "inactive survivor cannot begin reload")
	world.request_dodge()
	check(world.dodge_remaining == 0.0 and world.stamina == 100.0, "inactive survivor cannot spend dodge stamina")
	world.player.active = true
	world.reload_remaining = 0.0
	world.dodge_remaining = 0.0
	world._melee_impact_armed = false
	world.stamina = 100.0
	check(world.begin_melee_swing(), "live survivor commits melee")
	world.begin_reload()
	check(world.reload_remaining == 0.0, "armed melee blocks reload before actor callback")
	world.reload_remaining = 0.0
	world.shoot()
	check(world.magazine == 1 and world.shot_cooldown == 0.0, "armed melee blocks shot before actor callback")
	check(not world.can_sprint() and world.provisions_blocked(), "armed melee blocks sprint and provisions before actor callback")
	world.regenerate_stamina(0.5)
	check(world.stamina == 88.0, "armed melee cannot regenerate stamina before impact")
	world.request_dodge()
	check(not world._melee_impact_armed and world.dodge_remaining > 0.0, "dodge deliberately cancels armed melee")
	world.queue_free()
	await process_frame

func _test_checkpoint_roundtrip() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var target = world.enemies[0]
	var target_id: String = str(target.get_meta("id"))
	target.health = 0
	world._remove_if_dead(target)
	world.session.collect("r_food_0", "food")
	world._add_new_find()
	world.session.collect("find_0", "water")
	world.magazine = 2
	world.session.inventory.ammo = 1
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	var path := "res://output/validation/task23-roundtrip-v26.json"
	if FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path) or FileAccess.file_exists(path + ".tmp") or DirAccess.dir_exists_absolute(path + ".tmp"):
		check(false, "checkpoint test refuses existing fixtures")
		world.queue_free()
		return
	var saved: bool = world.save_game(path) == OK
	check(saved, "checkpoint saves magazine loot and kill state together")
	if not saved:
		world.queue_free()
		return
	var original := FileAccess.get_file_as_string(path)
	var before: Dictionary = world.session.to_dict()
	var dead: Array = world.dead_infected.duplicate()
	world.magazine = 0
	world.session.stash.ammo = 0
	world.session.collected.clear()
	check(world.load_game(path) == OK and world.magazine == 2 and world.session.to_dict() == before and world.dead_infected == dead, "checkpoint round trip restores exact ammo resource and kill state")
	var resurrected := false
	for enemy in world.enemies:
		resurrected = resurrected or enemy.get_meta("id") == target_id
	check(not resurrected and world.dead_infected.count(target_id) == 1, "eliminated actor remains absent after load")
	var food_visible := true
	var find_visible := false
	for item in world.pickups:
		if item.get_meta("id") == "r_food_0":
			food_visible = item.visible
		if item.get_meta("id") == "find_0":
			find_visible = true
	check(not food_visible and not find_visible, "collected static and generated resources remain depleted")
	var stale = world.enemies[0]
	stale.free()
	var rejected: bool = world.save_game(path) == ERR_INVALID_DATA
	check(rejected and FileAccess.get_file_as_string(path) == original and not FileAccess.file_exists(path + ".tmp"), "stale actor reference cannot corrupt committed checkpoint")
	var stale_pickup = world.pickups[0]
	stale_pickup.free()
	check(world.load_game(path) == OK and world.session.to_dict() == before and world.enemies.size() + world.dead_infected.size() == 6 and world.pickups.size() == 16, "committed checkpoint repairs stale actor and pickup references after failed save")
	DirAccess.remove_absolute(path)
	world.queue_free()
	await process_frame

func _test_checkpoint_orphan_actors() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	var path := "res://output/validation/task23-orphan-actors-v53.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		check(false, "orphan actor fixture refuses existing checkpoint")
		world.queue_free()
		return
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var target = world.enemies[0]
	target.health = 23
	target.position = Vector3(1, 0, 8)
	var id: String = target.get_meta("id")
	var item = world.pickups[0]
	var item_id: String = item.get_meta("id")
	var original_count: int = world.actors.get_child_count()
	var saved: bool = world.save_game(path) == OK
	check(saved, "orphan actor fixture saves canonical world")
	if not saved:
		world.queue_free()
		return
	target.alert_state = "chase"
	target.attack_pending = true
	target.attack_time = 0.4
	target.memory_time = 4.0
	target.velocity = Vector3.RIGHT
	world.enemies.erase(target)
	world.pickups.erase(item)
	var unrelated := Node3D.new()
	world.actors.add_child(unrelated)
	check(world.load_game(path) == OK, "checkpoint recovers untracked actors and resources")
	var matching := 0
	var matching_pickups := 0
	var restored: CharacterBody3D
	for child in world.actors.get_children():
		if child.get_meta("id", "") == id:
			matching += 1
			restored = child
		if child.get_meta("id", "") == item_id:
			matching_pickups += 1
	check(matching == 1 and matching_pickups == 1 and world.actors.get_child_count() == original_count + 1, "load leaves one physical instance per saved ID")
	check(target.get_parent() == null and target.is_queued_for_deletion() and item.get_parent() == null and item.is_queued_for_deletion(), "orphan nodes detach before deferred deletion")
	check(restored != null and restored != target and restored.health == 23 and restored.position == Vector3(1, 0, 8) and restored.alert_state == "idle" and not restored.attack_pending and restored.memory_time == 0.0, "restored infected retains health and position but no pursuit")
	check(unrelated.get_parent() == world.actors and not unrelated.is_queued_for_deletion(), "unrelated child is preserved during checkpoint cleanup")
	DirAccess.remove_absolute(path)
	world.queue_free()
	await process_frame

func _test_checkpoint_repeated_load() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	var path := "res://output/validation/task23-repeated-load-v54.json"
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".tmp"):
		check(false, "repeated load fixture refuses existing checkpoint")
		world.queue_free()
		return
	world.session.hunger = 20.0
	world.session.thirst = 30.0
	world.magazine = 2
	var saved: bool = world.save_game(path) == OK
	check(saved, "repeated load fixture saves depleted survivor")
	if not saved:
		world.queue_free()
		return
	var count: int = world.actors.get_child_count()
	var retired: Array = []
	var stable := true
	for index in range(3):
		retired.append_array(world.enemies)
		retired.append_array(world.pickups)
		world.session.hunger = 100.0
		world.session.thirst = 100.0
		world.stamina = 100.0
		world.last_noise_radius = 25.0
		world._show_notice("STALE COMBAT NOTICE")
		world._show_tracer(Vector3.ZERO, Vector3.RIGHT)
		world.magazine = 0
		var result: int = world.load_game(path)
		stable = stable and result == OK and world.actors.get_child_count() == count and world.magazine == 2
	check(stable, "three same-frame loads preserve canonical child count and magazine")
	var detached := true
	for node in retired:
		detached = detached and node.get_parent() == null and node.is_queued_for_deletion()
	check(detached, "all superseded actor and resource nodes are detached immediately")
	check(world.stamina == 70.0 and world.stamina <= world.stamina_limit(), "loaded needs clamp vigor before next physics tick")
	check(world.last_noise_radius == 0.0 and world.notice_time == 0.0 and not world.hint_label.text.contains("STALE"), "loaded session clears previous encounter noise and notice")
	check(not is_instance_valid(world.tracer) and world.tracer_time == 0.0, "repeated load releases active tracer")
	await process_frame
	var freed := true
	for node in retired:
		freed = freed and not is_instance_valid(node)
	check(freed, "superseded nodes are freed after frame boundary")
	DirAccess.remove_absolute(path)
	world.queue_free()
	await process_frame

func _test_terminal_restart() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.session.xp = 17
	world.session.skills["combat_1"] = true
	world.session.infection = 100.0
	world.session.health = 0.0
	world.session.permadead = true
	world.permanent_end()
	var press := InputEventKey.new()
	press.keycode = KEY_N
	press.pressed = true
	world._unhandled_input(press)
	check(not world.new_run_armed and world.finished and world.session.permadead, "embedded terminal prototype cannot arm a reload of another scene")
	world.new_run_armed = false
	current_scene = world
	press.keycode = 0
	press.physical_keycode = KEY_N
	world._unhandled_input(press)
	check(world.new_run_armed and current_scene == world, "physical N arms terminal restart without replacing scene")
	var echo := press.duplicate() as InputEventKey
	echo.echo = true
	world._unhandled_input(echo)
	check(current_scene == world and world.new_run_armed, "held restart key cannot confirm new run")
	var release := press.duplicate() as InputEventKey
	release.pressed = false
	world._unhandled_input(release)
	world._unhandled_input(press)
	# SceneTree clears current_scene until the deferred replacement is ready.
	if current_scene == null:
		await scene_changed
	var fresh = current_scene
	check(is_instance_valid(fresh) and fresh != world, "confirmed restart replaces the terminal scene")
	if is_instance_valid(fresh) and fresh != world:
		check(not fresh.finished and not fresh.session.permadead and fresh.session.xp == 0 and fresh.session.skills.is_empty() and fresh.magazine == 4 and fresh.dead_infected.is_empty() and fresh.session.collected.is_empty(), "new run starts with clean progression ammunition and resources")
	else:
		check(false, "new run starts with clean progression ammunition and resources")
	if is_instance_valid(fresh):
		current_scene = null
		fresh.queue_free()
	await process_frame

func _test_recovery_input() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.immunity = 0.0
	world.player.take_damage(1000)
	check(world.finished and not world.session.permadead, "ordinary defeat fixture is recoverable")
	var enter := InputEventKey.new()
	enter.physical_keycode = KEY_ENTER
	enter.pressed = true
	world._unhandled_input(enter)
	check(not world.finished and world.is_home() and world.player.active and world.player.health == 30, "physical Enter restores ordinary defeat at shelter")
	var echo := enter.duplicate() as InputEventKey
	echo.echo = true
	world._unhandled_input(echo)
	check(world.is_home(), "held Enter does not immediately depart after rescue")
	world.player.position += Vector3(0.1, 0, 0)
	var before: Vector3 = world.player.position
	world.player.immunity = 0.3
	world.recover_at_home()
	check(world.player.position == before and world.player.immunity == 0.3, "duplicate recovery cannot reset living shelter actor")
	world._unhandled_input(enter)
	check(not world.is_home() and world.player.active and not world.finished, "next physical Enter starts expedition")
	var food := InputEventKey.new()
	food.physical_keycode = KEY_1
	food.pressed = true
	world.session.inventory.food = 1
	world.session.hunger = 20.0
	world._unhandled_input(food)
	check(world.session.inventory.food == 0 and world.session.hunger > 50.0, "physical provision key works after recovery")
	world.queue_free()
	await process_frame

func _test_shelter_camera_transition() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var home_position: Vector3 = world.player.position
	world.player.active = false
	world.start_outing()
	check(world.is_home() and world.player.position == home_position, "inactive shelter actor cannot depart")
	world.player.active = true
	if not world.is_home():
		world.session.return_home()
		world.player.position = home_position
	world._follow_camera(0.0)
	world.last_noise_radius = 25.0
	world.damage_time = 0.3
	world.damage_overlay.color.a = 0.24
	world.stamina = 60.0
	world.mouse_aiming = true
	world.aim_screen = world.camera.unproject_position(home_position + Vector3.RIGHT)
	world.start_outing()
	var offset := Vector3(10, 16, 9.8)
	check(world.camera.global_position.is_equal_approx(world.player.global_position + offset), "departure updates camera in the same call")
	var projected: Vector2 = world.camera.unproject_position(world.aim_marker.position - Vector3(0, 0.025, 0))
	check(projected.distance_to(world.aim_screen) < 0.1 and world.player.aim_direction.dot(Vector3.RIGHT) > 0.98, "departure synchronizes pointer aim with new camera position")
	check(world.last_noise_radius == 0.0 and world.damage_time == 0.0 and world.damage_overlay.color.a == 0.0 and world.stamina == 60.0, "departure clears encounter feedback without refunding vigor")
	world.player.position = world.BASE + Vector3(0, 0, 0.6)
	world.interact_nearest()
	check(world.is_home() and world.camera.global_position.is_equal_approx(world.player.global_position + offset), "shelter entry immediately tracks survivor position")
	world.start_outing()
	world.player.position = Vector3(12, 0, 10)
	world._follow_camera(0.0)
	world.player.immunity = 0.0
	world.player.take_damage(1000)
	world.recover_at_home()
	check(world.is_home() and world.player.active and world.camera.global_position.is_equal_approx(world.player.global_position + offset), "ordinary rescue immediately tracks restored shelter position")
	world.queue_free()
	await process_frame

func _test_modal_combat() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	world.player.position = Vector3(0, 0, 8)
	var enemy = world.enemies[0]
	enemy.position = Vector3(1, 0, 8)
	world.player.aim_at(enemy.position)
	await physics_frame
	var escape := InputEventKey.new()
	escape.keycode = KEY_ESCAPE
	escape.pressed = true
	var hp: int = enemy.health
	check(world.begin_melee_swing(), "modal fixture commits melee")
	world._unhandled_input(escape)
	world.player_attack(world.player, Vector2.RIGHT)
	check(world._melee_impact_armed and enemy.health == hp and world.session.melee_durability == 100, "paused impact callback preserves committed swing")
	world._unhandled_input(escape)
	world.player_attack(world.player, Vector2.RIGHT)
	check(enemy.health == hp - 25 and world.session.melee_durability == 96, "resumed impact resolves exactly once")
	world.magazine = 1
	world.session.inventory.ammo = 2
	world.begin_reload()
	var remaining: float = world.reload_remaining
	world.toggle_skills()
	world._physics_process(remaining + 0.01)
	check(world.skills_open and world.reload_remaining == remaining and world.magazine == 1, "skills freezes committed reload")
	world.toggle_skills()
	world.toggle_map()
	world._physics_process(remaining + 0.01)
	check(world.map_open and world.magazine == 3 and world.session.inventory.ammo == 0, "live map allows existing reload to finish")
	world.toggle_map()
	world._unhandled_input(escape)
	world.player.immunity = 0.0
	world.player.take_damage(1000)
	check(world.finished and not world.paused and not world.hud.pause_panel.visible and world.ending_panel.visible, "ordinary defeat supersedes pause overlay")
	var enter := InputEventKey.new()
	enter.keycode = KEY_ENTER
	enter.pressed = true
	world._unhandled_input(enter)
	check(not world.finished and world.is_home() and world.player.active, "rescue command remains available after paused defeat")
	world._unhandled_input(escape)
	world.session.permadead = true
	world.session.health = 0.0
	world.permanent_end()
	check(world.finished and not world.paused and not world.hud.pause_panel.visible and world.ending_panel.visible, "terminal defeat supersedes pause overlay")
	world.queue_free()
	await process_frame

func _test_modal_attack_edges() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	await physics_frame
	await physics_frame
	for modal in [KEY_M, KEY_ESCAPE, KEY_K]:
		world.stamina = 100.0
		world.player.cooldown = 0.0
		_deliver_physical_key(modal, true)
		_deliver_physical_key(modal, false)
		check(world.player_action_locked(), "modal locks attack before physics: %s" % modal)
		_deliver_physical_key(KEY_SPACE, true)
		_deliver_physical_key(modal, true)
		_deliver_physical_key(modal, false)
		await physics_frame
		await physics_frame
		_deliver_physical_key(KEY_SPACE, false)
		check(not world.player.attack_pending and world.stamina == 100.0, "attack pressed in modal cannot leak after same-frame close: %s" % modal)
		world._clear_player_actions()
		await physics_frame
		await physics_frame
	world.stamina = 100.0
	_deliver_physical_key(KEY_SPACE, true)
	await physics_frame
	await physics_frame
	_deliver_physical_key(KEY_SPACE, false)
	check(world.player.attack_pending and world.stamina == 88.0, "fresh gameplay attack works after modal transitions")
	world.queue_free()
	await process_frame

func _deliver_shot(at: Vector2) -> void:
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.position = at
	click.pressed = true
	Input.parse_input_event(click)
	Input.flush_buffered_events()
	var release := click.duplicate() as InputEventMouseButton
	release.pressed = false
	Input.parse_input_event(release)
	Input.flush_buffered_events()

func _test_simultaneous_combat_edges() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	await physics_frame
	await physics_frame
	var aim: Vector2 = world.camera.unproject_position(Vector3(1, 0, 8))
	for melee_first in [true, false]:
		world._clear_player_actions()
		world.magazine = 4
		world.session.firearm_durability = 100.0
		world.session.melee_durability = 100.0
		world.stamina = 100.0
		if melee_first:
			_deliver_physical_key(KEY_SPACE, true)
		_deliver_shot(aim)
		if not melee_first:
			_deliver_physical_key(KEY_SPACE, true)
		await physics_frame
		await physics_frame
		_deliver_physical_key(KEY_SPACE, false)
		check(world.magazine == 3 and world.session.firearm_durability == 95.0 and world.stamina == 100.0 and not world.player.attack_pending, "same-step successful shot excludes new melee, melee first=%s" % melee_first)
		world._melee_impact_armed = false
		world.player.attack_pending = false
		world.player.attack_time = 0.0
		world.player.cooldown = 0.0
		world.stamina = 100.0
		await physics_frame
		await physics_frame
		_deliver_physical_key(KEY_SPACE, true)
		await physics_frame
		await physics_frame
		_deliver_physical_key(KEY_SPACE, false)
		check(world.player.attack_pending and world.stamina == 88.0 and world.shot_cooldown > 0.0, "fresh melee edge during shot recovery remains valid")
		world._clear_player_actions()
		await physics_frame
		await physics_frame
	world.magazine = 1
	world.session.inventory.ammo = 2
	world.stamina = 100.0
	_deliver_physical_key(KEY_R, true)
	_deliver_physical_key(KEY_R, false)
	_deliver_shot(aim)
	_deliver_physical_key(KEY_SPACE, true)
	await physics_frame
	await physics_frame
	_deliver_physical_key(KEY_SPACE, false)
	check(world.reload_remaining > 0.0 and world.magazine == 1 and world.stamina == 100.0 and not world.player.attack_pending, "committed reload excludes simultaneous shot and melee")
	_deliver_physical_key(KEY_Q, true)
	_deliver_physical_key(KEY_Q, false)
	check(world.dodge_remaining > 0.0 and world.reload_remaining == 0.0 and world.session.inventory.ammo == 2 and world.stamina == 75.0, "dodge cancels reload without consuming reserve")
	_deliver_shot(aim)
	check(world.magazine == 1, "active dodge rejects immediate shot")
	world.queue_free()
	await process_frame

func _test_contextual_combat() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	var target = world.enemies[0]
	target.position = Vector3(1, 0, 8)
	target.knock_down(4.0)
	var press := InputEventKey.new()
	press.keycode = KEY_E
	press.pressed = true
	await physics_frame
	world._unhandled_input(press)
	check(world.melee.mode == "finish", "contextual fixture starts grounded finisher")
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.2, 1.2, 0.3)
	shape.shape = box
	wall.add_child(shape)
	world.add_child(wall)
	wall.position = Vector3(0.5, 0.4, 8)
	await physics_frame
	var hp: int = target.health
	var dead_before: int = world.dead_infected.size()
	var other = world.enemies[1]
	world._physics_process(1.2)
	check(world.melee.mode == "idle" and target.health == hp and world.session.melee_durability == 100 and world.dead_infected.size() == dead_before, "new obstruction cancels finisher without damage wear or reward")
	wall.position = Vector3(-8, 0.4, 8)
	if is_instance_valid(target):
		target.position = Vector3(12, 0, 10)
	target = other
	world.session.melee_durability = 100.0
	await physics_frame
	world.melee.mode = "struggle"
	world.melee.target = target
	world.melee.remaining = 3.0
	world.melee.struggle_progress = 0.9
	target.position = Vector3(3, 0, 8)
	target.knockdown_time = 0.0
	world._unhandled_input(press)
	check(world.melee.mode == "idle" and target.knockdown_time == 0.0, "separated struggle target cannot be knocked down by stale press")
	target.position = Vector3(1, 0, 8)
	target.knock_down(4.0)
	await physics_frame
	world.stamina = 100.0
	world.request_dodge()
	world._unhandled_input(press)
	check(world.melee.mode == "idle" and world.dodge_remaining > 0, "contextual finisher cannot overlap dodge")
	world.dodge_remaining = 0.0
	world.melee.reset()
	world._unhandled_input(press)
	check(world.melee.mode == "finish", "valid finisher resumes after dodge")
	world._physics_process(1.2)
	check(not world.enemies.has(target) and world.session.melee_durability == 92.0, "unobstructed finisher retains normal damage and wear")
	world.queue_free()
	await process_frame

func _test_contextual_lifecycle() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	var target = world.enemies[0]
	target.position = Vector3(1, 0, 8)
	target.knock_down(4.0)
	var press := InputEventKey.new()
	press.keycode = KEY_E
	press.pressed = true
	await physics_frame
	await physics_frame
	var hp: int = target.health
	check(world.begin_melee_swing(), "contextual lifecycle fixture commits ordinary swing")
	world._unhandled_input(press)
	check(world.melee.mode == "idle" and world._melee_impact_armed, "contextual action cannot replace committed ordinary impact")
	world.melee.reset()
	world._melee_impact_armed = false
	world._unhandled_input(press)
	check(world.melee.mode == "finish", "valid contextual action begins after ordinary commitment clears")
	world.player.active = false
	world._physics_process(1.2)
	check(world.melee.mode == "idle" and target.health == hp and world.session.melee_durability == 100.0, "inactive survivor cannot complete contextual attack")
	world.player.active = true
	world.melee.reset()
	var broken_target = world.find_infected("crawler")
	broken_target.position = Vector3(1, 0, 8)
	broken_target.knock_down(4.0)
	var broken_hp: int = broken_target.health
	await physics_frame
	await physics_frame
	world.melee.mode = "finish"
	world.melee.target = broken_target
	world.melee.remaining = 0.1
	world.session.melee_durability = 0.0
	world._physics_process(0.2)
	check(world.melee.mode == "idle" and broken_target.health == broken_hp, "broken weapon cannot finish a committed execution")
	world.session.melee_durability = 100.0
	var retiring = world.find_infected("runner")
	retiring.position = Vector3(1, 0, 8)
	retiring.knockdown_time = 0.0
	await physics_frame
	await physics_frame
	world.melee.mode = "struggle"
	world.melee.target = retiring
	world.melee.remaining = 3.0
	world.melee.struggle_progress = 0.9
	retiring.queue_free()
	world._unhandled_input(press)
	check(world.melee.mode == "idle" and retiring.knockdown_time == 0.0, "queued target cannot receive stale struggle victory")
	world.queue_free()
	await process_frame

func _test_loot_selection() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	for item in world.pickups:
		item.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	var first = world.pickups[0]
	var second = world.pickups[1]
	first.position = Vector3(0.4, 0, 8)
	second.position = Vector3(0, 0, 9)
	await physics_frame
	check(world.nearest_loot() == first, "nearest accessible resource is selected")
	first.hide()
	check(world.nearest_loot() == second, "hidden resource cannot mask visible pickup")
	first.show()
	var id: String = str(first.get_meta("id"))
	world.session.collected[id] = true
	check(world.nearest_loot() == second, "session-depleted resource cannot mask fresh pickup")
	world.session.collected.erase(id)
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.1, 1.2, 0.2)
	collision.shape = box
	wall.add_child(collision)
	world.add_child(wall)
	wall.position = Vector3(0.2, 0.4, 8)
	await physics_frame
	check(world.nearest_loot() == second, "obstructed nearest resource does not mask accessible pickup")
	wall.position = Vector3(-8, 0.4, 8)
	await physics_frame
	first.queue_free()
	check(world.nearest_loot() == second, "queued deletion cannot mask fresh pickup")
	world.interact_nearest()
	check(not second.visible and world.session.collected.has(str(second.get_meta("id"))), "interaction collects fresh visible resource rather than stale candidate")
	world.queue_free()
	await process_frame

func _test_loot_query_cost() -> void:
	var world := LootProbe.new()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	for item in world.pickups:
		item.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	await physics_frame
	world.availability_checks = 0
	check(world.nearest_loot() == null and world.availability_checks == 0, "distant pickups require no availability checks")
	var first = world.pickups[0]
	var second = world.pickups[1]
	var third = world.pickups[2]
	first.position = Vector3(1, 0, 8)
	second.position = Vector3(0, 0, 8.5)
	third.position = Vector3(-0.5, 0, 8)
	world.availability_checks = 0
	check(world.nearest_loot() == second and world.availability_checks == 1, "closest accessible pickup needs one availability check and stable tie order")
	second.hide()
	world.availability_checks = 0
	check(world.nearest_loot() == third and world.availability_checks == 2, "unavailable closest pickup falls back to next closest")
	third.hide()
	first.position = Vector3(1.25, 0, 8)
	world.availability_checks = 0
	check(world.nearest_loot() == null and world.availability_checks == 2, "strict interaction radius excludes exact boundary")
	world.queue_free()
	await process_frame

func _test_loot_ray_reuse() -> void:
	var world := LootProbe.new()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	for item in world.pickups:
		item.position = Vector3(12, 0, 10)
	world.player.position = Vector3(0, 0, 8)
	var first = world.pickups[0]
	var second = world.pickups[1]
	var third = world.pickups[2]
	first.position = Vector3(0.4, 0, 8)
	second.position = Vector3(0.8, 0, 8)
	third.position = Vector3(0, 0, 9)
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.1, 1.2, 0.2)
	collision.shape = box
	wall.add_child(collision)
	world.add_child(wall)
	wall.position = Vector3(0.2, 0.4, 8)
	await physics_frame
	await physics_frame
	world.ray_allocations = 0
	world.availability_checks = 0
	check(world.nearest_loot() == third and world.availability_checks == 3, "two obstructed candidates fall back to third accessible pickup")
	check(world.ray_allocations == 1, "three candidate rays reuse one query allocation")
	third.hide()
	world.ray_allocations = 0
	check(world.nearest_loot() == null and world.ray_allocations == 1, "all obstructed candidates reuse one query without false collection")
	first.hide()
	second.hide()
	world.ray_allocations = 0
	check(world.nearest_loot() == null and world.ray_allocations == 0, "unavailable candidates allocate no ray")
	first.show()
	second.show()
	third.show()
	wall.position = Vector3(-8, 0.4, 8)
	await physics_frame
	await physics_frame
	world.ray_allocations = 0
	check(world.nearest_loot() == first and world.ray_allocations == 1, "moving obstacle is reflected by fresh query")
	world.interact_nearest()
	check(world.session.collected.has(str(first.get_meta("id"))) and not first.visible and second.visible and third.visible, "interaction collects only current nearest accessible resource")
	world.queue_free()
	await process_frame

func _test_noise_guards() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	world.special_rng.seed = 42
	world.start_outing()
	world.session.minute = 720.0
	world.session.condition_index = 0
	for enemy in world.enemies:
		enemy.set_physics_process(false)
		enemy.position = Vector3(12, 0, 10)
	var enemy = world.enemies[0]
	var origin := Vector3(0, 0, 8)
	enemy.position = origin + Vector3.RIGHT * 4.0
	await physics_frame
	await physics_frame
	var hp: int = enemy.health
	enemy.health = 0
	world.emit_noise(origin, 5.0)
	check(enemy.alert_state == "idle", "zero-health infected ignores noise before removal")
	enemy.health = hp
	enemy.alert_state = "idle"
	world.emit_noise(origin, 5.0)
	check(enemy.alert_state == "investigate" and enemy.investigation_target == origin and enemy.memory_time == 6.0, "unobstructed valid listener investigates at full range")
	enemy.alert_state = "chase"
	enemy.memory_time = 2.0
	world.emit_noise(origin + Vector3.RIGHT, 5.0)
	check(enemy.investigation_target == origin and enemy.memory_time == 2.0, "confirmed pursuit ignores unrelated sound without refreshing memory")
	enemy.alert_state = "idle"
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.2, 1.2, 1.0)
	collision.shape = shape
	wall.add_child(collision)
	world.add_child(wall)
	wall.position = origin + Vector3(2, 0.4, 0)
	await physics_frame
	await physics_frame
	world.emit_noise(origin, 5.0)
	check(enemy.alert_state == "idle", "obstacle muffles five-meter sound below four-meter separation")
	world.emit_noise(origin, 8.0)
	check(enemy.alert_state == "investigate", "louder sound remains audible through obstacle")
	wall.queue_free()
	await process_frame
	await physics_frame
	enemy.alert_state = "idle"
	world.session.condition_index = 1
	world.emit_noise(origin, 5.0)
	check(enemy.alert_state == "idle", "weather multiplier reduces sound range")
	world.session.minute = 0.0
	world.emit_noise(origin, 5.0)
	check(enemy.alert_state == "investigate", "night multiplier combines with weather")
	enemy.alert_state = "idle"
	world.session.xp = 8
	world.session.buy_skill("stealth_1")
	world.emit_noise(origin, 5.0)
	check(enemy.alert_state == "idle", "stealth skill stacks with weather and night range")
	enemy.queue_free()
	world.emit_noise(origin, 25.0)
	check(enemy.alert_state == "idle", "queued infected cannot receive stale sound event")
	world.queue_free()
	await process_frame

func _test_find_generation() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var static_count: int = world.pickups.size()
	world.session.resting = true
	world.find_progress = 120.0
	world._physics_process(480.0)
	check(world.generated_finds == 2 and is_equal_approx(world.find_progress, 120.0), "large resting tick crosses two find intervals without excess backlog")
	# Fill remaining slots even on the old implementation, isolating the cap test.
	for i in range(3):
		world._add_new_find()
	check(world.pickups.size() == static_count + 3, "three outstanding finds occupy their original slots")
	for i in range(static_count, world.pickups.size()):
		world.pickups[i].hide()
	world._add_new_find()
	check(world.generated_finds == 3, "hidden outstanding finds still reserve generation capacity")
	world.pickups[static_count].free()
	world._add_new_find()
	check(world.generated_finds == 3, "freed outstanding find cannot bypass historical generation cap")
	world.session.collected["find_1"] = true
	world._add_new_find()
	check(world.generated_finds == 3, "missing uncollected slot prevents overlapping deterministic generation")
	world.session.collected.erase("find_1")
	world.session.collected["find_0"] = true
	world._add_new_find()
	check(world.generated_finds == 4 and world.pickups.back().get_meta("id") == "find_3", "collected historical ID frees exactly one generation slot")
	world.find_progress = 359.0
	world._physics_process(1000.0)
	check(world.generated_finds == 4 and is_equal_approx(world.find_progress, 59.0), "saturated find generation discards elapsed intervals while retaining phase")
	check(world._valid_find_history({"generated_finds": world.generated_finds}, world.session.collected), "long tick preserves checkpoint find history invariant")
	world.queue_free()
	await process_frame

func _test_find_history_limit() -> void:
	var world = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	world.player.set_physics_process(false)
	for enemy in world.enemies:
		enemy.set_physics_process(false)
	var static_count: int = world.pickups.size()
	# Construct a near-limit history without waiting through hundreds of game days.
	for index in range(4093):
		world.session.collected["find_%d" % index] = true
	world.generated_finds = 4093
	var generated := true
	for index in range(4093, 4096):
		generated = world._add_new_find() and generated
	check(generated and world.generated_finds == 4096 and world.pickups.size() == static_count + 3, "near-limit history permits final three distinct finds")
	check(not world._add_new_find() and world.generated_finds == 4096, "generation stops exactly at checkpoint limit")
	var path := "res://output/validation/task23-find-limit-v33.json"
	if FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path) or FileAccess.file_exists(path + ".tmp") or DirAccess.dir_exists_absolute(path + ".tmp"):
		check(false, "find limit test refuses existing fixtures")
		world.queue_free()
		return
	var saved: bool = world.save_game(path) == OK
	check(saved, "full-length find history saves without truncation")
	if not saved:
		world.queue_free()
		return
	var original := FileAccess.get_file_as_string(path)
	check(world.load_game(path) == OK and world.generated_finds == 4096 and world.session.collected.size() == 4093 and world.pickups.size() == static_count + 3, "full-length checkpoint restores only uncollected nodes")
	var positions_ok := true
	for item in world.pickups:
		var id: String = str(item.get_meta("id"))
		if id.begins_with("find_"):
			positions_ok = positions_ok and item.position == world._find_position(int(id.trim_prefix("find_")))
	check(positions_ok, "long history retains deterministic positions")
	var document: Dictionary = JSON.parse_string(original)
	# All three missing IDs use the same physical slot modulo nine.
	for index in [4093, 4094, 4095]:
		document.session.base.state.collected["find_%d" % index] = true
	for index in [0, 9, 18]:
		document.session.base.state.collected.erase("find_%d" % index)
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(document))
	file.close()
	var before: Dictionary = world.session.to_dict()
	check(world.load_game(path) == ERR_INVALID_DATA and world.session.to_dict() == before and world.pickups.size() == static_count + 3, "overlapping outstanding find history is rejected atomically")
	DirAccess.remove_absolute(path)
	world.queue_free()
	await process_frame

func _test_tick_thresholds(script) -> void:
	for scenario in [{"hunger": 50.5, "thirst": 100.0, "expected": 41.25},
		{"hunger": 100.0, "thirst": 50.8, "expected": 41.25},
		{"hunger": 100.0, "thirst": 0.8, "expected": 36.0},
		{"hunger": 0.5, "thirst": 1.28, "expected": 36.0},
		{"hunger": 0.0, "thirst": 0.0, "expected": 32.0}]:
		var coarse = script.new()
		var fine = script.new()
		for model in [coarse, fine]:
			model.begin_outing()
			model.hunger = scenario.hunger
			model.thirst = scenario.thirst
			model.health = 40.0
		coarse.tick(10.0)
		for step in range(10):
			fine.tick(1.0)
		check(is_equal_approx(coarse.health, scenario.expected) and is_equal_approx(fine.health, scenario.expected),
			"threshold health independent of tick size at needs %s/%s" % [scenario.hunger, scenario.thirst])
		check(is_equal_approx(coarse.hunger, fine.hunger) and is_equal_approx(coarse.thirst, fine.thirst)
			and is_equal_approx(coarse.minute, fine.minute), "threshold tick preserves needs and clock at %s/%s" % [scenario.hunger, scenario.thirst])

func _test_shelter_rates(script) -> void:
	for scenario in [{"hunger": 0.0, "thirst": 100.0, "health": 99.0, "expected": 100.0},
		{"hunger": 100.0, "thirst": 0.0, "health": 90.0, "expected": 100.0},
		{"hunger": 0.0, "thirst": 0.0, "health": 50.0, "expected": 62.0},
		{"hunger": 100.0, "thirst": 100.0, "health": 90.0, "expected": 100.0}]:
		var coarse = script.new()
		var fine = script.new()
		for model in [coarse, fine]:
			model.begin_outing()
			model.return_home()
			model.hunger = scenario.hunger
			model.thirst = scenario.thirst
			model.health = scenario.health
			model.resting = true
		coarse.tick(10.0)
		for step in range(10):
			fine.tick(1.0)
		var label := "%s/%s/%s" % [scenario.hunger, scenario.thirst, scenario.health]
		check(is_equal_approx(coarse.health, scenario.expected) and is_equal_approx(fine.health, scenario.expected),
			"rest combines simultaneous health rates before clamping " + label)
		check(coarse.minute == 975.0 and fine.minute == 975.0 and coarse.hunger == scenario.hunger
			and fine.thirst == scenario.thirst, "rest preserves needs and advances clock " + label)
		coarse.begin_outing()
		check(not coarse.resting and not coarse.in_shelter and coarse.expedition == 2,
			"departure cancels rest and advances expedition " + label)
		coarse.return_home()
		check(coarse.in_shelter and not coarse.resting, "return does not resume rest " + label)
	var idle = script.new()
	idle.hunger = 0.0
	idle.health = 5.0
	idle.tick(10.0)
	check(idle.health == 0.0 and idle.minute == 960.0, "idle shelter preserves starvation and freezes clock")

func _test_inventory_guards(script) -> void:
	for model in [script, load("res://codigo/sistema/campaign_session.gd")]:
		var session = model.new()
		var label: String = model.resource_path.get_file()
		var before: Dictionary = session.to_dict()
		check(not session.consume("food") and not session.consume("water") and not session.consume("medicine") and session.to_dict() == before, label + " full vitals do not spend shelter resources")
		session.begin_outing()
		before = session.to_dict()
		session.begin_outing()
		check(session.to_dict() == before, label + " repeated departure cannot advance expedition conditions")
		for kind in ["food", "water", "medicine"]:
			session.collect("guard_" + kind, kind)
		before = session.to_dict()
		check(not session.consume("food") and not session.consume("water") and not session.consume("medicine") and session.to_dict() == before, label + " full vitals preserve carried provisions")
		session.hunger = 99.0
		check(session.consume("food") and session.hunger == 100.0 and session.inventory.food == 0, label + " partial need still consumes exactly one provision")
		session.return_home()
		before = session.to_dict()
		session.return_home()
		check(session.to_dict() == before and session.bag_count() == 0, label + " duplicate return cannot duplicate deposited items")

func _test_return_ammo(script) -> void:
	for model in [script, load("res://codigo/sistema/campaign_session.gd")]:
		var session = model.new()
		var label: String = model.resource_path.get_file()
		var initial_ammo: int = session.stash.ammo
		session.begin_outing()
		for i in range(8):
			check(session.collect("round-%d" % i, "ammo"), label + " collects round %d" % i)
		check(not session.collect("overflow-round", "ammo") and not session.collected.has("overflow-round"),
			label + " full bag does not reserve an uncollected round")
		session.return_home()
		check(session.inventory.ammo == 0 and session.stash.ammo == initial_ammo + 8,
			label + " return conserves all collected rounds")
		session.resting = true
		var before: Dictionary = session.to_dict()
		session.return_home()
		check(session.to_dict() == before, label + " duplicate return preserves active rest and ammo")
		session.begin_outing()
		check(not session.resting and session.expedition == 2, label + " only genuine departure cancels rest")
		check(not session.collect("round-0", "ammo") and session.collect("overflow-round", "ammo"),
			label + " deposited rounds stay collected while rejected round is available")
		session.return_home()
		check(session.stash.ammo == initial_ammo + 9 and session.bag_count() == 0,
			label + " repeated expedition conserves ammunition without duplication")

func _test_dictionary_checkpoint(script) -> void:
	var session = script.new()
	for method in ["to_dict", "apply_dict"]:
		if not session.has_method(method):
			check(false, "world checkpoint provides " + method)
			return
	session.begin_outing()
	session.collect("checkpoint-water", "water")
	session.firearm_durability = 28.5
	var document: Dictionary = session.to_dict()
	check(document.model == "survival_session" and document.version == 1
		and document.state == _state(session), "world checkpoint uses versioned model envelope")
	document.state.inventory.water = 7
	document.state.collected["detached"] = true
	check(session.inventory.water == 1 and not session.collected.has("detached"),
		"checkpoint dictionary is detached from live nested dictionaries")
	var restarted = script.new()
	check(restarted.apply_dict(session.to_dict()) == OK and _state(restarted) == _state(session),
		"world wrapper restores survival through validated dictionary API")
	var before := _state(restarted)
	var invalid: Dictionary = session.to_dict()
	invalid.state.health = "corrupt"
	check(restarted.apply_dict(invalid) == ERR_INVALID_DATA and _state(restarted) == before,
		"invalid world checkpoint cannot partially mutate model")
	invalid = session.to_dict()
	invalid.state.collected[123] = true
	check(restarted.apply_dict(invalid) == ERR_INVALID_DATA and _state(restarted) == before,
		"dictionary checkpoint rejects non-string stable ids")
	var detached: Dictionary = session.to_dict()
	restarted.apply_dict(detached)
	detached.state.inventory.water = 0
	check(restarted.inventory.water == 1, "applied checkpoint does not retain mutable aliases")

const SAVE_PATH := "res://output/validation/session-test-save.json"
const STATE_FIELDS := ["inventory", "stash", "capacity", "hunger", "thirst", "health", "minute",
	"in_shelter", "resting", "expedition", "condition_index", "collected",
	"firearm_durability", "melee_durability", "handling_level"]

func _state(session) -> Dictionary:
	var result: Dictionary = {}
	for field in STATE_FIELDS:
		var value = session.get(field)
		result[field] = value.duplicate(true) if value is Dictionary else value
	return result

func _write_fixture(text: String, path: String = SAVE_PATH) -> bool:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		check(false, "owned save fixture can be written")
		return false
	file.store_string(text)
	file.close()
	return true

func _reject_fixture(session, text: String, label: String) -> void:
	var before := _state(session)
	if _write_fixture(text):
		check(session.load_from(SAVE_PATH) != OK and _state(session) == before, label)

func _test_persistence(script) -> void:
	var session = script.new()
	for method in ["save_to", "load_from"]:
		if not session.has_method(method):
			check(false, "explicit persistence provides " + method)
			return
	if FileAccess.file_exists(SAVE_PATH) or FileAccess.file_exists(SAVE_PATH + ".tmp"):
		check(false, "save test refuses to touch a pre-existing fixture")
		return
	check(session.load_from(SAVE_PATH) != OK and _state(session) == _state(script.new()),
		"missing explicit save reports error without changing fresh state")
	session.upgrade_handling()
	session.firearm_durability = 34.5
	session.melee_durability = 72.25
	session.begin_outing()
	session.collect("save-food", "food")
	session.collect("save-ammo", "ammo")
	session.hunger = 60.25
	session.thirst = 70.5
	session.health = 42.75
	session.tick(2.0)
	var expected := _state(session)
	check(session.save_to(SAVE_PATH) == OK and FileAccess.file_exists(SAVE_PATH)
		and not FileAccess.file_exists(SAVE_PATH + ".tmp"), "atomic save writes own fixture and removes temporary file")
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var saved_text := FileAccess.get_file_as_string(SAVE_PATH)
	var saved = JSON.parse_string(saved_text)
	if not saved is Dictionary or not saved.has("state"):
		check(false, "save has a versioned model state envelope")
		DirAccess.remove_absolute(SAVE_PATH)
		return
	check(saved.get("version") == 1 and saved.get("model") == "survival_session",
		"save schema identifies survival session version one")
	var restarted = script.new()
	check(restarted.expedition == 0 and restarted.handling_level == 0 and restarted.collected.is_empty(),
		"new model never auto-loads an existing save")
	check(restarted.load_from(SAVE_PATH) == OK and _state(restarted) == expected,
		"explicit reload restores every model field and fractional values")
	check(typeof(restarted.inventory.food) == TYPE_INT and typeof(restarted.stash.scrap) == TYPE_INT,
		"JSON reload restores integer resource counts")
	check(not restarted.collect("save-food", "food"), "reload preserves stable pickup deduplication")
	restarted.die()
	check(restarted.save_to(SAVE_PATH) == OK, "death state atomically replaces an existing save")
	var after_death = script.new()
	check(after_death.load_from(SAVE_PATH) == OK and _state(after_death) == _state(restarted)
		and after_death.bag_count() == 0 and after_death.health == 55.0
		and after_death.handling_level == 1 and after_death.collected.has("save-food"),
		"death then application restart preserves durable progression but not lost bag")
	after_death.begin_outing()
	after_death.collect("second-outing-scrap", "scrap")
	after_death.return_home()
	after_death.resting = true
	check(after_death.save_to(SAVE_PATH) == OK and restarted.load_from(SAVE_PATH) == OK
		and restarted.resting and restarted.stash.scrap == 1 and restarted.expedition == 2,
		"post-restart expedition deposit and shelter rest persist")
	# Rounding to the next minute can change daylight or produce an invalid 1440.
	for minute in [359.99999999999994, 1079.9999999999998, 1439.9999999999998]:
		var boundary = script.new()
		boundary.minute = minute
		var restored = script.new()
		check(boundary.save_to(SAVE_PATH) == OK and restored.load_from(SAVE_PATH) == OK
			and restored.minute == minute and restored.is_night() == boundary.is_night(),
			"save preserves time immediately before minute %d" % ceili(minute))
	_reject_fixture(restarted, "{", "truncated JSON is rejected transactionally")
	_reject_fixture(restarted, "[]", "non-object JSON is rejected transactionally")
	_reject_fixture(restarted, "{}", "unrelated JSON save is rejected transactionally")
	for field in ["version", "model", "state"]:
		var missing: Dictionary = saved.duplicate(true)
		missing.erase(field)
		_reject_fixture(restarted, JSON.stringify(missing), "missing envelope field " + field)
	var bad_version: Dictionary = saved.duplicate(true)
	bad_version.version = 2
	_reject_fixture(restarted, JSON.stringify(bad_version), "future schema version is rejected")
	var foreign_model: Dictionary = saved.duplicate(true)
	foreign_model.model = "another_game"
	_reject_fixture(restarted, JSON.stringify(foreign_model), "foreign model save is rejected")
	for field in STATE_FIELDS:
		var missing: Dictionary = saved.duplicate(true)
		missing.state.erase(field)
		_reject_fixture(restarted, JSON.stringify(missing), "missing state field " + field)
	var mutations := [
		["health", "100"], ["health", -1], ["health", 101], ["hunger", null],
		["thirst", true], ["minute", 1440], ["minute", -1], ["in_shelter", 1],
		["resting", "false"], ["capacity", 0], ["capacity", 9], ["expedition", -1],
		["expedition", 1.5], ["condition_index", 3], ["condition_index", 1],
		["handling_level", 2], ["firearm_durability", -1], ["melee_durability", 101],
		["inventory", []], ["stash", {"scrap": 0}], ["collected", []],
		["collected", {"save-food": false}], ["collected", {"": true}],
		["inventory", {"food": 9, "water": 0, "medicine": 0, "scrap": 0, "ammo": 0}],
		["inventory", {"food": 0.5, "water": 0, "medicine": 0, "scrap": 0, "ammo": 0}],
		["stash", {"food": 0, "water": 0, "medicine": 0, "scrap": -1, "ammo": 0}],
		["inventory", {"food": true, "water": 0, "medicine": 0, "scrap": 0, "ammo": 0}],
	]
	for index in range(mutations.size()):
		var invalid: Dictionary = saved.duplicate(true)
		invalid.state[mutations[index][0]] = mutations[index][1]
		_reject_fixture(restarted, JSON.stringify(invalid), "invalid field case %d %s" % [index, mutations[index][0]])
	var overflow_document: Dictionary = saved.duplicate(true)
	overflow_document.state.health = "__nonfinite__"
	var excessive_number := JSON.stringify(overflow_document).replace('"__nonfinite__"', "1e9999")
	check(excessive_number != JSON.stringify(saved), "non-finite fixture actually changes a numeric field")
	_reject_fixture(restarted, excessive_number, "non-finite JSON health is rejected")
	_write_fixture(saved_text)
	var before_bad_save := FileAccess.get_file_as_string(SAVE_PATH)
	restarted.health = NAN
	check(restarted.save_to(SAVE_PATH) != OK and FileAccess.get_file_as_string(SAVE_PATH) == before_bad_save,
		"invalid in-memory state cannot overwrite a valid save")
	restarted.health = 55.0
	_write_fixture("foreign temporary file", SAVE_PATH + ".tmp")
	check(restarted.save_to(SAVE_PATH) != OK and FileAccess.get_file_as_string(SAVE_PATH) == before_bad_save
		and FileAccess.get_file_as_string(SAVE_PATH + ".tmp") == "foreign temporary file",
		"pre-existing temporary file is preserved and save fails safely")
	check(DirAccess.remove_absolute(SAVE_PATH + ".tmp") == OK, "test removes only its own temporary fixture")
	check(restarted.save_to(SAVE_PATH + "/cannot-save.json") != OK,
		"save IO failure returns a non-success error")
	check(DirAccess.remove_absolute(SAVE_PATH) == OK and not FileAccess.file_exists(SAVE_PATH),
		"test cleans up only its owned isolated save fixture")

func _test_crafting(script) -> void:
	var session = script.new()
	for method in ["repair_weapon", "upgrade_handling", "reload_duration"]:
		if not session.has_method(method):
			check(false, "shelter progression provides " + method)
			return
	check(session.reload_duration() == 2.2, "untrained firearm reload takes 2.2 seconds")
	check(not session.repair_weapon("firearm") and not session.repair_weapon("melee")
		and not session.repair_weapon("unknown") and session.stash.scrap == 4,
		"full or unknown weapons cannot spend repair scrap")
	session.firearm_durability = 15.0
	session.melee_durability = 25.0
	session.begin_outing()
	check(not session.repair_weapon("firearm") and not session.upgrade_handling()
		and session.stash.scrap == 4 and session.firearm_durability == 15.0,
		"repairs and handling upgrades require shelter")
	session.return_home()
	check(session.repair_weapon("firearm") and session.firearm_durability == 100.0
		and session.melee_durability == 25.0 and session.stash.scrap == 2,
		"firearm repair costs two stash scrap and restores only firearm")
	check(session.repair_weapon("melee") and session.melee_durability == 100.0
		and session.stash.scrap == 0, "melee repair costs two stash scrap")
	session.firearm_durability = 0.0
	session.stash.scrap = 1
	session.inventory.scrap = 7
	check(not session.repair_weapon("firearm") and not session.upgrade_handling()
		and session.firearm_durability == 0.0 and session.stash.scrap == 1,
		"crafting cannot spend carried scrap or insufficient stash")
	session.deposit()
	check(session.upgrade_handling() and session.handling_level == 1
		and session.stash.scrap == 4 and session.reload_duration() == 1.5,
		"deposited scrap funds one handling upgrade and faster reload")
	check(not session.upgrade_handling() and session.stash.scrap == 4,
		"handling upgrade is one-time and cannot spend twice")
	session.die()
	check(session.handling_level == 1 and session.reload_duration() == 1.5
		and session.firearm_durability == 0.0, "death preserves upgraded reload and broken firearm")

func _test_survival(script) -> void:
	var session = script.new()
	for method in ["consume", "tick", "die", "is_night", "minutes_until_dark"]:
		if not session.has_method(method):
			check(false, "survival progression provides " + method)
			return
	check(session.inventory == {"food": 0, "water": 0, "medicine": 0, "scrap": 0, "ammo": 0}
		and session.stash == {"food": 2, "water": 2, "medicine": 1, "scrap": 4, "ammo": 6}
		and session.capacity == 8 and session.health == 100.0 and session.hunger == 100.0
		and session.thirst == 100.0 and session.minute == 960.0 and session.in_shelter
		and not session.resting and session.expedition == 0 and session.condition_index == 0
		and session.collected.is_empty() and session.firearm_durability == 100.0
		and session.melee_durability == 100.0 and session.handling_level == 0,
		"fresh model has exact survival defaults")
	check(not session.collect("bad-kind", "stone") and not session.collect("", "food")
		and session.collected.is_empty(), "invalid pickups do not reserve a stable id")
	for index in range(8):
		session.collect("ammo-%d" % index, "ammo")
	check(session.bag_count() == 8 and not session.collect("overflow", "food")
		and not session.collected.has("overflow"), "each ammo counts toward eight-item capacity")
	session.deposit()
	check(session.bag_count() == 0 and session.stash.ammo == 14,
		"deposit transfers every inventory item without loss")
	session.hunger = 80.0
	session.thirst = 70.0
	session.health = 80.0
	check(session.consume("food") and session.consume("water") and session.consume("medicine")
		and session.hunger == 100.0 and session.thirst == 100.0 and session.health == 100.0
		and session.stash.food == 1 and session.stash.water == 1 and session.stash.medicine == 0,
		"shelter consumes stash and caps each restored vital")
	check(not session.consume("medicine") and not session.consume("scrap")
		and not session.consume("ammo") and not session.consume("stone"),
		"absent and non-consumable resources cannot be consumed")
	session.hunger = 10.0
	session.thirst = 10.0
	session.health = 10.0
	session.consume("food")
	session.consume("water")
	session.stash.medicine = 1
	session.consume("medicine")
	check(session.hunger == 45.0 and session.thirst == 50.0 and session.health == 45.0,
		"food water and medicine restore exact amounts")
	session.hunger = 100.0
	session.thirst = 100.0
	session.health = 50.0
	session.tick(10.0)
	check(session.minute == 960.0 and session.health == 50.0 and session.hunger == 100.0
		and session.thirst == 100.0, "shelter idle freezes clock and vitals")
	session.resting = true
	session.tick(10.0)
	check(session.minute == 975.0 and session.health == 70.0 and session.hunger == 100.0
		and session.thirst == 100.0, "shelter rest advances time and heals without resource drain")
	session.begin_outing()
	check(not session.in_shelter and not session.resting and session.expedition == 1
		and session.condition_index == 0, "first outing resets rest and selects first condition")
	session.stash.medicine = 1
	check(not session.consume("medicine") and session.stash.medicine == 1,
		"outing cannot consume stash")
	session.collect("outside-food", "food")
	session.hunger = 20.0
	check(session.consume("food") and session.hunger == 55.0 and session.inventory.food == 0,
		"outing consumes carried food")
	session.hunger = 100.0
	session.tick(10.0)
	check(is_equal_approx(session.hunger, 99.0) and is_equal_approx(session.thirst, 98.4)
		and is_equal_approx(session.health, 72.5) and session.minute == 990.0,
		"outing advances clock drains needs and naturally heals")
	session.hunger = 50.0
	session.thirst = 100.0
	session.tick(1.0)
	check(session.health == 72.5, "natural healing requires both needs above fifty")
	session.hunger = 0.0
	session.thirst = 0.0
	session.tick(10.0)
	check(session.hunger == 0.0 and session.thirst == 0.0 and session.health == 64.5,
		"empty needs cause one combined starvation damage rate")
	session.health = 0.2
	session.tick(1.0)
	check(session.health == 0.0, "starvation clamps health at zero")
	session.minute = 1439.0
	session.tick(2.0)
	check(session.minute == 2.0 and session.is_night() and session.minutes_until_dark() == 0.0,
		"clock wraps at midnight and night reports no time until dark")
	for minute in [0.0, 359.9, 1080.0, 1439.0]:
		session.minute = minute
		check(session.is_night(), "night boundary %.1f" % minute)
	for minute in [360.0, 960.0, 1079.0]:
		session.minute = minute
		check(not session.is_night() and session.minutes_until_dark() == 1080.0 - minute,
			"daylight countdown %.1f" % minute)
	session.minute = 960.0
	session.tick(-1.0)
	session.tick(NAN)
	session.tick(INF)
	check(session.minute == 960.0 and session.health == 0.0,
		"invalid delta cannot rewind or corrupt survival state")
	session.firearm_durability = 37.0
	session.melee_durability = 42.0
	session.handling_level = 1
	session.collect("lost-scrap", "scrap")
	session.thirst = 70.0
	var before_stash: Dictionary = session.stash.duplicate()
	session.die()
	check(session.in_shelter and not session.resting and session.bag_count() == 0
		and session.health == 55.0 and session.hunger == 35.0 and session.thirst == 70.0,
		"death returns home clears bag and restores minimum needs")
	check(session.stash == before_stash and session.collected.has("lost-scrap")
		and session.firearm_durability == 37.0 and session.melee_durability == 42.0
		and session.handling_level == 1 and session.expedition == 1,
		"death preserves stash pickup history wear and upgrade progression")
	check(not session.collect("lost-scrap", "scrap"), "death cannot respawn already collected loot")
	for index in range(2, 6):
		session.begin_outing()
		check(session.expedition == index and session.condition_index == (index - 1) % 3,
			"expedition %d cycles conditions" % index)
		session.return_home()

# Optional headless microbenchmark: --script res://testes/survival_session_checks.gd -- --task23-benchmark
# Seven batches per scenario; timings are descriptive, not CI thresholds.
func _benchmark_measure(label: String, count: int, action: Callable) -> void:
	for i in range(300):
		action.call(i)
	var samples: Array[float] = []
	for sample in range(7):
		var start := Time.get_ticks_usec()
		for i in range(count):
			action.call(i)
		samples.append(float(Time.get_ticks_usec() - start) / count)
	samples.sort()
	print("BENCH ", label, " ", JSON.stringify(samples))

func _run_prototype_benchmark() -> void:
	var w = load("res://cenas/prototipos/survival_prototype.tscn").instantiate()
	root.add_child(w)
	w.set_physics_process(false)
	w.player.set_physics_process(false)
	w.special_rng.seed = 42
	for e in w.enemies:
		e.set_physics_process(false)
	_benchmark_measure("hud_shelter_static", 15000, func(_i): w._update_hud())
	_benchmark_measure("lighting_static", 20000, func(_i): w._sync_environment())
	w.start_outing()
	w.player.position = Vector3(0, 0, 8)
	w._follow_camera(0.0)
	w.mouse_aiming = true
	w.aim_screen = w.camera.unproject_position(Vector3(2, 0, 8))
	for e in w.enemies:
		e.position = Vector3(12, 0, 10)
	for p in w.pickups:
		p.position = Vector3(12, 0, 10)
	await physics_frame
	await physics_frame
	_benchmark_measure("hud_outing_changing", 10000, func(i):
		w.session.hunger = 90.0 - float(i % 500) * 0.001
		w.session.thirst = 90.0 - float(i % 500) * 0.002
		w._update_hud())
	_benchmark_measure("camera_static", 20000, func(_i): w._follow_camera(0.0))
	_benchmark_measure("camera_moving", 20000, func(i):
		w.player.position.x = float(i % 30) * 0.01
		w._follow_camera(0.0))
	w.player.position = Vector3(0, 0, 8)
	w._follow_camera(0.0)
	_benchmark_measure("pointer_static", 20000, func(_i): w._update_pointer_aim())
	_benchmark_measure("pointer_moving", 20000, func(i):
		w.aim_screen.x = 320.0 + float(i % 30)
		w._update_pointer_aim())
	_benchmark_measure("find_missing", 20000, func(_i): w.find_infected("missing"))
	_benchmark_measure("sweep_empty", 20000, func(_i): w._sweep_targets(w.player.position, Vector3.RIGHT, 0.25, false))
	_benchmark_measure("loot_empty", 10000, func(_i): w.nearest_loot())
	w.pickups[0].position = Vector3(0.4, 0, 8)
	w.pickups[1].position = Vector3(0.8, 0, 8)
	w.pickups[2].position = Vector3(0, 0, 9)
	var wall := StaticBody3D.new()
	wall.collision_layer = 1
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.1, 1.2, 0.2)
	collider.shape = shape
	wall.add_child(collider)
	w.add_child(wall)
	wall.position = Vector3(0.2, 0.4, 8)
	await physics_frame
	await physics_frame
	check(w.nearest_loot() == w.pickups[2], "benchmark fixture selects third unobstructed resource")
	_benchmark_measure("loot_blocked_two", 10000, func(_i): w.nearest_loot())
	check(w.camera.unproject_position(w.aim_marker.position - Vector3(0, 0.025, 0)).distance_to(w.aim_screen) < 0.1, "benchmark fixture retains pointer alignment")
	w.queue_free()
	await process_frame
	_finish()
