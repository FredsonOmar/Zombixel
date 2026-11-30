extends Node
## Contextual melee actions share one explicit owner and never grant invulnerability.
var world: Node3D
var mode := "idle"
var target: CharacterBody3D
var remaining := 0.0
var duration := 1.0
var struggle_progress := 0.0

func reset() -> void:
	mode = "idle"
	target = null
	remaining = 0
	struggle_progress = 0

func prompt() -> String:
	match mode:
		"struggle": return "[E] APERTE REPETIDAMENTE • disputa %d%%" % (struggle_progress * 100)
		"stealth": return "EXECUÇÃO FURTIVA • %.1fs • vulnerável" % remaining
		"finish": return "FINALIZAÇÃO NO CHÃO • %.1fs • vulnerável" % remaining
	return "[Ctrl] Agachar • [E] Executar por trás / finalizar caído • [Q] Esquiva"

func press() -> void:
	if mode == "struggle":
		struggle_progress = minf(1, struggle_progress + 0.19)
		if struggle_progress >= 1:
			if is_instance_valid(target):
				target.knock_down(4)
			reset()
			world._show_notice("Disputa vencida. Infectado caído: [E] finalizar.")
		return
	if mode != "idle" or world.controls_blocked() or world.reload_remaining > 0 or not world.can_melee() or world.player.stun_time > 0:
		return
	var nearest: CharacterBody3D
	var distance := 1.35
	for enemy in world.enemies:
		var separation: float = enemy.position.distance_to(world.player.position)
		if separation < distance:
			distance = separation
			nearest = enemy
	if nearest == null:
		world._show_notice("Aproxime-se por trás agachado ou de um infectado caído.")
		return
	var query := PhysicsRayQueryParameters3D.create(world.player.position + Vector3(0, 0.4, 0), nearest.position + Vector3(0, 0.4, 0), 1)
	if not world.get_world_3d().direct_space_state.intersect_ray(query).is_empty():
		return
	if nearest.knockdown_time > 0:
		mode = "finish"
		duration = 0.65 if world.skill_active("combat_special") else 1.0
	elif Input.is_key_pressed(KEY_CTRL) and nearest.alert_state != "chase" and nearest.aim_direction.dot((world.player.position - nearest.position).normalized()) < -0.45:
		mode = "stealth"
		duration = 0.7 if world.skill_active("stealth_special") else 1.1
	else:
		world._show_notice("Ele já percebeu você. Derrube-o ou aproxime-se por trás agachado.")
		return
	target = nearest
	remaining = duration
	world.player.attack_pending = false
	world.player.attack_time = 0
	world.player.aim_at(target.position)

func interrupt() -> void:
	if mode == "stealth" and is_instance_valid(target) and target.active:
		mode = "struggle"
		remaining = 3.0
		struggle_progress = 0.32
		target.attack_pending = false
		target.attack_time = 0
		world._show_notice("Execução interrompida! Aperte [E] repetidamente.")
	elif mode == "finish":
		reset()
		world._show_notice("Finalização interrompida pelo golpe recebido.")

func tick(delta: float) -> void:
	if mode == "idle":
		return
	if not is_instance_valid(target) or not target.active or target not in world.enemies:
		reset()
		return
	if target.position.distance_to(world.player.position) > 1.65:
		reset()
		return
	if mode == "stealth" and target.alert_state == "chase":
		interrupt()
		return
	remaining = maxf(0, remaining - delta)
	world.player.animate_actor("attack" if mode != "struggle" else "hurt", world.player.facing)
	if mode == "struggle":
		struggle_progress = maxf(0, struggle_progress - delta * 0.12)
		if remaining <= 0:
			var attacker := target
			reset()
			world.player.immunity = 0
			world.enemy_attack(attacker)
			world._show_notice("Disputa perdida. Afaste-se!")
	elif remaining <= 0:
		world.session.melee_durability = maxf(0, world.session.melee_durability - world.weapon_wear(8))
		target.take_damage(target.health)
		world._remove_if_dead(target)
		reset()
		world._show_notice("Finalização concluída.")
