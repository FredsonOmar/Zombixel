extends SceneTree

class CaptionFixture extends Node:
	var caption := ""

var passed: Array[String] = []
var failed: Array[String] = []

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	create_timer(100).timeout.connect(func(): push_error("DISCOVERY TIMEOUT"); quit(1))
	var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 17321
	root.add_child(game)
	for i in 4:
		await physics_frame
	game.set_physics_process(false)
	for enemy in game.enemies.duplicate():
		game.damage_enemy(enemy, 10000)
	var record: Dictionary = game.local_record()
	var s = record.session
	s.inventory.map = 0
	s.inventory.paper = 0
	record.position = game.campaign.layout.hospital.entrance
	game._observe_nearby()
	game.hud.refresh()
	var label: Label = game.hud.state_label
	check(label.visible and label.text.contains(game.campaign.layout.hospital.title) and label.text.contains("papel"), "first visit shows place and recipe")
	check(label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x <= label.size.x, "discovery fits base width")
	var xp: int = s.xp
	s.inventory.paper = 1
	s.inventory.pen = 1
	check(game.field_hint().contains("já dá"), "recipe ready")
	check(s.craft_map() and game.field_hint().contains("[M]"), "carried map replaces recipe")
	var cues = game.get_node_or_null("AcousticCues")
	if cues == null:
		cues = CaptionFixture.new()
		cues.name = "AcousticCues"
		game.add_child(cues)
	for message in ["Perseguição à esquerda", "Alerta à direita · som abafado", "Golpe à frente"]:
		cues.caption = message
		game.hud.refresh()
		check(label.visible and label.text == message, "priority " + message)
	game.hud.show_tab("inventory")
	game.hud.refresh()
	check(not label.visible, "inventory hides caption")
	game.hud.close_panels()
	game.paused = true
	game.hud.refresh()
	check(label.text.contains("PAUSA"), "pause overrides caption")
	game.paused = false
	cues.caption = ""
	game._discovery_owner = 0
	check(game.field_hint().is_empty(), "another session never inherits a hint")
	game._discovery_owner = s.get_instance_id()
	game._discovery_until = 0
	game._observe_nearby()
	game.hud.refresh()
	check(not label.visible and s.xp == xp, "repeat visit gives no prompt or extra reward")
	var box_id: String = game.campaign.containers.keys()[0]
	game.player.position = game.campaign.layout.containers[box_id].position
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream(true)
	check(game.container_nodes.has(box_id), "streamed container available")
	var holder: Node3D = game.container_nodes[box_id]
	var prompt: Label3D = holder.get_node("Prompt")
	var labels := {"medical": "Suprimentos médicos", "pantry": "Despensa", "toolbox": "Ferramentas", "other": "Vasculhar"}
	for kind in labels:
		game._update_container_presentation(holder, {"kind": kind, "remaining": {"water": 1}})
		check(prompt.text == "[F] " + str(labels[kind]), "localized container " + kind)
	game._update_container_presentation(holder, {"kind": "pantry", "remaining": {}})
	check(prompt.text == "[F] Vazio", "empty prompt")
	record.loot[box_id].remaining = {"water": 1}
	s.inventory.food += s.capacity - s.bag_count()
	game._interact(game.local_identity)
	check(game.notice_text.contains("Mochila cheia") and record.loot[box_id].remaining == {"water": 1}, "full bag leaves water in container")
	s.inventory.food = 0
	game._interact(game.local_identity)
	check(game.notice_text == "Vasculhado. Água ×1." and record.loot[box_id].remaining.is_empty(), "localized pickup")
	game._interact(game.local_identity)
	check(game.notice_text == "Contêiner vazio.", "empty container")
	check(game._loot_notice({"taken": {"unknown": 2}, "remaining": {"paper": 1}}) == "Vasculhado. Item sem nome ×2. Restam itens no contêiner.", "unknown item and partial pickup")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
