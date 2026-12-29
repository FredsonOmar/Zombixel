extends "res://testes/campaign_combat_full_checks.gd"

class ContactTarget extends "res://codigo/jogador/campaign_actor.gd":
	var reject := false
	var attempts := 0
	var premature := false
	func receive_melee(amount: int) -> void:
		attempts += 1
		var owner_combat = home.combat
		premature = owner_combat.feedback_text.contains("Acerto") or owner_combat.impact_fx_remaining > 0.0 or owner_combat.contacts > 0
		if not reject:
			super.receive_melee(amount)

class ContactCombat extends "res://codigo/combate/campaign_combat.gd":
	var contacts := 0
	func _play_sound(stream: AudioStream, point: Vector3) -> void:
		if stream in [SFX_LIGHT, SFX_HEAVY, SFX_COUNTER]:
			contacts += 1
		super._play_sound(stream, point)

func _run() -> void:
	create_timer(45).timeout.connect(func(): quit(2))
	game = WorldFixture.new()
	root.add_child(game)
	var actors := Node3D.new()
	actors.name = "Actors"
	game.add_child(actors)
	game.player = load("res://codigo/jogador/campaign_actor.gd").new()
	actors.add_child(game.player)
	game.player.set_physics_process(false)
	game.combat = ContactCombat.new()
	var c = game.combat
	c.world = game
	game.add_child(c)
	var other = enemy(Vector3(-1, 0, 0))
	for scenario in ["light", "heavy", "reject", "flash"]:
		c.reset()
		c.contacts = 0
		game.session.stamina = 100
		game.session.skills = {"combat_heavy": scenario == "heavy"}
		var victim := ContactTarget.new()
		victim.is_player = false
		victim.actor_kind = "infected"
		victim.infected_type = "runner"
		victim.position = Vector3.RIGHT
		victim.reject = scenario == "reject"
		actors.add_child(victim)
		victim.set_physics_process(false)
		game.enemies.append(victim)
		game.player.aim_at(Vector3.RIGHT)
		var before := victim.health
		c.attack_pressed()
		if scenario == "heavy":
			c.tick(0.5)
			c.attack_released()
		c.tick(0.17)
		check(c.swing_pending and c.contacts == 0 and victim.attempts == 0 and not burst_visible(), scenario + " windup")
		var wall: StaticBody3D
		if scenario == "flash":
			wall = box(Vector3(0.55, 0.5, 0), Vector3(0.12, 1, 1))
			await frames(2)
		c.tick(0.02)
		var amount := 55 if scenario == "heavy" else 25 if scenario == "light" else 0
		var count := 1 if amount > 0 else 0
		check(victim.health == before - amount and victim.attempts == (0 if wall else 1), scenario + " damage")
		check(not victim.premature, scenario + " no hit signal before damage")
		check(c.contacts == count and sound_is("melee_" + (scenario if count else "miss")), scenario + " sound")
		check(burst_visible() == (amount > 0) and c.feedback_text.contains("Acerto" if count else "Errou"), scenario + " burst and text")
		if wall:
			wall.queue_free()
			await frames(2)
		var contacts_at_impact: int = c.contacts
		c.tick(1.0)
		check(victim.health == before - amount and c.contacts == contacts_at_impact and other.health == other.max_health, scenario + " no late or transferred hit")
		if scenario == "flash":
			c.attack_pressed()
			c.tick(0.2)
			c.tick(1.0)
			check(victim.health == before - 25 and victim.attempts == 1 and c.contacts == 1 and other.health == other.max_health, "one new hit after exposure")
		game.enemies.erase(victim)
		victim.queue_free()
		await frames(2)
	await done()
