extends "res://testes/campaign_combat_full_checks.gd"

const STEP := 1.0 / 60.0
const ActorScript = preload("res://codigo/jogador/campaign_actor.gd")

class Probe extends "res://codigo/sistema/expedition_campaign.gd":
	var injuries := 0
	func _show_notice(text: String) -> void:
		if text.begins_with("Ferido"):
			injuries += 1
		super._show_notice(text)

func _run() -> void:
	for wall in [false, true]:
		await _pair(wall)
	await done() # RESULT JSON from base

func _pair(wall: bool) -> void:
	var host := Probe.new()
	host.automatic_persistence = false
	host.local_identity = "B"
	host.campaign = load("res://codigo/sistema/campaign_state.gd").new()
	host.campaign.setup(42)
	game = load("res://codigo/sistema/campaign_avatar_context.gd").new()
	game.controller = host
	game.enemy_context = true
	root.add_child(game)
	for id in ["A", "B"]:
		var record: Dictionary = host.campaign.add_player(id)
		record.session.health = 100.0
		var ctx = load("res://codigo/sistema/campaign_avatar_context.gd").new()
		ctx.controller = host
		ctx.identity = id
		host.contexts[id] = ctx
		game.add_child(ctx)
		ctx.combat = load("res://codigo/combate/campaign_combat.gd").new()
		ctx.combat.world = ctx
		ctx.add_child(ctx.combat)
		var group := Node3D.new()
		ctx.add_child(group)
		ctx.player = ActorScript.new()
		ctx.player.controlled_locally = false
		record.position = Vector3(0.1, 0, 0) if id == "A" else Vector3(1, 0, 1.6)
		ctx.player.position = record.position
		group.add_child(ctx.player)
		ctx.player.set_physics_process(false)
		host.survivors[id] = ctx.player
	var a = host.survivors["A"]
	var b = host.survivors["B"]
	game.identity = "A"
	game.player = a
	game.combat = host.contexts["A"].combat
	var actors := Node3D.new()
	game.add_child(actors)
	var runner = ActorScript.new()
	runner.is_player = false
	runner.actor_kind = "infected"
	runner.infected_type = "runner"
	runner.position = Vector3.RIGHT
	actors.add_child(runner)
	runner.set_physics_process(false)
	runner.alert_state = "chase"
	runner.aim_at(game.player.position)
	box(Vector3(0, -0.5, 0), Vector3(6, 1, 6))
	if wall:
		box(Vector3(1, 1, 0.45), Vector3(0.5, 2, 0.1))
	runner.chase_speed = 0.0
	host.enemies.append(runner)
	await frames(2)

	var label := "FLASH " if wall else "CLEAR "
	var starts := 0
	var bad := -1
	for tick in range(32):
		if tick in [28, 29, 30]:
			a.position = Vector3(-0.2, 0, 0)
			b.position = Vector3(1, 0, 0.9) if tick == 29 else Vector3(1.9, 0, 0)
			host.campaign.players["A"].position = a.position
			host.campaign.players["B"].position = b.position
			await frames(2)
		host._select_enemy_target()
		var target := "A" if tick < 28 else "B"
		var hidden_now := wall and tick == 29
		var visible_before: bool = runner.can_see_player()
		var pending_before: bool = runner.attack_pending
		var time_before: float = runner.attack_time
		runner._physics_process(STEP)
		if not pending_before and runner.attack_pending:
			starts += 1
		# A committed strike cannot migrate from A to B, even in clear sight.
		var hits := 0
		var da: float = runner.position.distance_to(a.position)
		var db: float = runner.position.distance_to(b.position)
		var valid: bool = game.identity == target and game.player == host.survivors[target] and game.combat == host.contexts[target].combat
		valid = valid and visible_before != hidden_now and runner.can_see_player() == visible_before
		valid = valid and runner.position.distance_to(Vector3.RIGHT) < 0.001 and starts == 1
		valid = valid and absf(da - (0.9 if tick < 28 else 1.2)) < 0.001 and absf(db - (1.6 if tick < 28 else 0.9)) < 0.001
		valid = valid and a.health == 100 and host.campaign.players["A"].session.health == 100
		valid = valid and b.health == 100 - 12 * hits and host.campaign.players["B"].session.health == b.health and host.injuries == hits
		valid = valid and runner.attack_pending == (tick < 29) and runner.cooldown > 0.0
		if not valid and bad == -1:
			bad = tick
		print(label, "tick=", tick, " target=", game.identity, " visible=", visible_before, " A=", a.health, " B=", b.health, " da=", da, " db=", db, " notices=", host.injuries, " pending=", runner.attack_pending, " valid=", valid)
		if tick == 0:
			check(valid and not pending_before, label + "arm A")
		if tick == 28:
			check(valid and runner.attack_time > 0.12 and runner.attack_time - STEP <= 0.12, label + "B visible")
		if tick == 29:
			check(valid and pending_before and time_before > 0.12 and runner.attack_time <= 0.12, label + "consume")
			check(valid and not host.notice_text.begins_with("Ferido"), label + "feedback")
		if tick in [30, 31]:
			check(valid and not pending_before and visible_before, label + "no replay %d" % tick)
		await physics_frame
	check(bad == -1, label + "first_bad=%d" % bad)
	game.queue_free()
	await process_frame
	game = null
	host.free()
