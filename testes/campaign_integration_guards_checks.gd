extends SceneTree
## Real campaign integration guards. All files are explicit isolated-copy fixtures.
var passed: Array[String] = []
var failed: Array[String] = []
var game
const CREDENTIAL_FIXTURE := "res://output/validation/device-credentials-v1.json"

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok: passed.append(text)
	else: failed.append(text)

func write_json(path: String, value: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(value, "", true, true))
	file.close()

func _run() -> void:
	create_timer(80).timeout.connect(func(): push_error("CAMPAIGN GUARDS TIMEOUT"); quit(1))
	game = load("res://codigo/sistema/expedition_campaign.gd").new()
	game.automatic_persistence = false
	check(game.has_method("load_saved_credentials") and game.has_method("save_saved_credentials"), "client reconnect credentials have an explicit versioned private device store")
	if failed.is_empty():
		_credentials()
	var context = load("res://codigo/sistema/campaign_avatar_context.gd").new()
	context.controller = game
	context.identity = "remote-fixture"
	game.local_identity = "local-fixture"
	var panel_session = load("res://codigo/sistema/full_session.gd").new()
	check(panel_session.add_item("paper", 1) == 1 and panel_session.add_item("pencil", 1) == 1 and panel_session.craft_map(), "detached remote panel fixture carries a real crafted map rather than bypassing physical access")
	game.session = panel_session
	# Detached data fixtures exercise the actual context getters, not a replacement
	# campaign script. Full save/load authority is exercised with CampaignState below.
	game.campaign = {"players": {context.identity: {"session": panel_session, "status": "active", "sleeping": false, "carried_by": ""}}, "ended": false}
	game.remote_panels[context.identity] = "map"
	check(context.map_open, "remote avatar context reads the host-owned map panel instead of trusting client zero movement")
	for tab: String in ["map", "inventory", "network", "stock", "workshop", "skills"]:
		game.remote_panels[context.identity] = tab
		check(context.controls_blocked() and context.player_action_locked(), "host-owned remote " + tab + " panel blocks both avatar locomotion and combat availability")
	game.remote_panels[context.identity] = ""
	check(not context.controls_blocked(), "closing a remote panel restores host-owned movement authority")
	game.campaign.players[context.identity].carried_by = game.local_identity
	check(context.controls_blocked(), "a conscious carried survivor cannot locomote independently from the carrier")
	check(game.has_method("condition_index"), "shared weather phase is derived from saved seed and elapsed campaign time")
	if game.has_method("condition_index"):
		_weather(context)
	context.free()
	check(game.has_method("_clear_world_props"), "campaign replacement has one complete presentation cleanup path")
	if game.has_method("_clear_world_props"):
		game.actors = Node3D.new()
		var shelter := Node3D.new()
		shelter.name = "BuiltShelter"
		game.actors.add_child(shelter)
		for dictionary: Dictionary in [game.container_nodes, game.weapon_nodes, game.barrier_nodes, game.bag_nodes]:
			var prop := Node3D.new()
			game.actors.add_child(prop)
			dictionary["stale-fixture"] = prop
		game.actors.add_child(Node3D.new())
		game._clear_world_props()
		check(game.actors.get_child_count() == 0 and game.container_nodes.is_empty() and game.weapon_nodes.is_empty() and game.barrier_nodes.is_empty() and game.bag_nodes.is_empty(), "cleanup removes shelter all indexed props and unindexed stale items without retaining live colliders")
		game.actors.free()
	check(game.has_method("_validate_private_data"), "entire private sidecar is validated detached before campaign replacement")
	if game.has_method("_validate_private_data"):
		_sidecar_validation()
	await _entry_presentations()
	_snapshot_presentations()
	game.free()
	check(ResourceLoader.exists("res://codigo/sistema/campaign_state.gd"), "real CampaignState is available for save/load runtime guards")
	if ResourceLoader.exists("res://codigo/sistema/campaign_state.gd"):
		await _runtime_guards()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _credentials() -> void:
	game.credentials_path = CREDENTIAL_FIXTURE
	var fixture: Dictionary = {"127.0.0.1:27970": {"identity": "a".repeat(32), "token": "b".repeat(64)}}
	game.saved_credentials = fixture.duplicate(true)
	check(game.save_saved_credentials() == OK and not FileAccess.file_exists(CREDENTIAL_FIXTURE), "automatic_persistence false suppresses credential writes including explicit persistence calls")
	write_json(CREDENTIAL_FIXTURE, {"version": 1, "credentials": fixture})
	game.saved_credentials.clear()
	check(game.load_saved_credentials() == OK and game.saved_credentials.is_empty(), "automatic_persistence false suppresses reads even when an explicit credential fixture exists")
	game.automatic_persistence = true
	check(game.load_saved_credentials() == OK and game.saved_credentials == fixture, "versioned fixture restores only its scoped client reconnect credentials")
	game.saved_credentials["127.0.0.1:27971"] = {"identity": "c".repeat(32), "token": "d".repeat(64)}
	check(game.save_saved_credentials() == OK, "private client credentials can be persisted to an explicitly scoped fixture")
	var restarted = load("res://codigo/sistema/expedition_campaign.gd").new()
	restarted.credentials_path = CREDENTIAL_FIXTURE
	restarted.automatic_persistence = true
	check(restarted.load_saved_credentials() == OK and restarted.saved_credentials == game.saved_credentials, "new application instance reloads the saved reconnect identity and token without a campaign save")
	var before: Dictionary = restarted.saved_credentials.duplicate(true)
	write_json(CREDENTIAL_FIXTURE, {"version": 2, "credentials": fixture})
	check(restarted.load_saved_credentials() == ERR_INVALID_DATA and restarted.saved_credentials == before, "unknown credential-store version is rejected without changing live credentials")
	write_json(CREDENTIAL_FIXTURE, {"version": 1, "credentials": {"127.0.0.1:27970": {"identity": "a".repeat(32), "token": "invalid"}}})
	check(restarted.load_saved_credentials() == ERR_INVALID_DATA and restarted.saved_credentials == before, "malformed credential data is rejected atomically without exposing token contents")
	var archive: Dictionary = {"127.0.0.1:27970": {"identity": "e".repeat(32), "token": "f".repeat(64)}, "127.0.0.1:27972": {"identity": "a".repeat(32), "token": "b".repeat(64)}}
	var merged: Dictionary = restarted._merge_checkpoint_credentials(archive)
	check(merged.size() == 3 and merged["127.0.0.1:27970"] == before["127.0.0.1:27970"] and merged["127.0.0.1:27971"] == before["127.0.0.1:27971"] and merged["127.0.0.1:27972"] == archive["127.0.0.1:27972"], "older campaign credentials fill missing endpoints without replacing newer device identities")
	check(restarted.saved_credentials == before, "credential merge does not mutate device store during construction")
	merged["127.0.0.1:27972"].token = "0".repeat(64)
	check(archive["127.0.0.1:27972"].token == "b".repeat(64), "recovered credentials are detached from archive data")
	restarted.free()
	DirAccess.remove_absolute(CREDENTIAL_FIXTURE)

func _weather(context: Node3D) -> void:
	game.campaign = load("res://codigo/sistema/campaign_state.gd").new()
	game.campaign.setup(812)
	game.campaign.add_player(context.identity)
	game.campaign.elapsed_minutes = 0.0
	game.campaign.minute = 960.0
	game.campaign.players[context.identity].session = load("res://codigo/sistema/full_session.gd").new()
	var phases: Array[int] = []
	for phase: int in range(3):
		game.campaign.elapsed_minutes = float(phase * 360)
		phases.append(game.condition_index())
	check(phases.has(0) and phases.has(1) and phases.has(2), "each shared six-hour phase cycles calm wind and agitated conditions without local random rolls")
	game.campaign.elapsed_minutes = 0.0
	var first: int = game.condition_index()
	game.campaign.elapsed_minutes = 359.99
	check(game.condition_index() == first, "conditions remain stable inside the same six-hour continuous-world phase")
	for phase: int in range(3):
		game.campaign.elapsed_minutes = float(phase * 360)
		game.campaign.minute = 960.0
		var expected: float = 7.7 if game.condition_index() == 2 else 6.5
		check(is_equal_approx(context.sight_range("walker"), expected), "agitated phase expands actual avatar-context enemy sight by 1.2 metres phase " + str(phase))
		game.campaign.minute = 1080.0
		check(is_equal_approx(context.sight_range("walker"), expected + 2.0), "night expands actual avatar-context enemy sight by another 2 metres phase " + str(phase))
	var group := Node3D.new()
	group.name = "Actors"
	context.add_child(group)
	var enemy = load("res://codigo/jogador/campaign_actor.gd").new()
	enemy.is_player = false
	enemy.set_physics_process(false)
	enemy.position = Vector3(8, 0, 0)
	group.add_child(enemy)
	root.add_child(context)
	game.enemies.append(enemy)
	for phase: int in range(3):
		game.campaign.elapsed_minutes = float(phase * 360)
		game.campaign.minute = 960.0
		enemy.alert_state = "idle"
		game.emit_noise(Vector3.ZERO, 10.0)
		check((enemy.alert_state == "investigate") == (game.condition_index() != 1), "actual infected hearing uses wind multiplier 0.7 for shared phase " + str(phase))
		game.campaign.minute = 1080.0
		enemy.alert_state = "idle"
		game.emit_noise(Vector3.ZERO, 10.0)
		check(enemy.alert_state == "investigate", "night hearing multiplier 1.2 composes with wind instead of changing the original action radius phase " + str(phase))
	for phase: int in range(3):
		game.campaign.elapsed_minutes = float(phase * 360)
		if game.condition_index() == 0: break
	game.campaign.minute = 960.0
	game.campaign.players[context.identity].session.skills["stealth_1"] = true
	enemy.position = Vector3(30, 0, 0)
	enemy.alert_state = "idle"
	game.emit_noise(Vector3.ZERO, 32.0)
	check(enemy.alert_state == "investigate", "stealth perks never reduce the production gunshot noise radius when shared weather is calm")
	game.enemies.clear()
	root.remove_child(context)

func _sidecar_validation() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(812)
	var host_id := "a".repeat(32)
	var remote_id := "c".repeat(32)
	var candidate: Dictionary = {"layout": layout, "players": {host_id: {}, remote_id: {}}}
	var building: Dictionary = layout.buildings[0]
	var point: Vector3 = building.entrance + Vector3(7, 0, 7)
	var valid: Dictionary = {"version": 1, "identity": host_id, "registry": {remote_id: "d".repeat(64)}, "infected": {str(building.id) + "_guard": {"dead": false, "position": [point.x, point.y, point.z], "health": 50, "kind": "walker"}}, "credentials": {}, "taken_weapons": {}, "magazines": {host_id: 0, remote_id: 2}}
	game.network = load("res://codigo/sistema/campaign_network.gd").new()
	game.network.import_identity_registry({host_id: "f".repeat(64)})
	var previous: Dictionary = game.network.export_identity_registry()
	check(game._validate_private_data(valid, candidate) == OK, "complete versioned sidecar accepts empty and partial per-survivor magazines with valid infected state")
	var cases: Array[Dictionary] = []
	for field: String in ["identity", "registry", "infected", "credentials", "taken_weapons", "magazines"]:
		var malformed: Dictionary = valid.duplicate(true)
		malformed[field] = []
		cases.append({"label": field + " type", "data": malformed})
	var malformed: Dictionary = valid.duplicate(true)
	malformed.registry = {remote_id: "bad"}
	cases.append({"label": "registry digest", "data": malformed})
	malformed = valid.duplicate(true)
	malformed.identity = "b".repeat(32)
	cases.append({"label": "unowned identity", "data": malformed})
	malformed = valid.duplicate(true)
	malformed.infected.values()[0].position = [0, "invalid", 0]
	cases.append({"label": "infected vector", "data": malformed})
	malformed = valid.duplicate(true)
	malformed.infected.values()[0].health = -1
	cases.append({"label": "infected health", "data": malformed})
	malformed = valid.duplicate(true)
	malformed.infected.values()[0].kind = "invalid"
	cases.append({"label": "infected kind", "data": malformed})
	malformed = valid.duplicate(true)
	malformed.taken_weapons["unknown_weapon"] = true
	cases.append({"label": "unknown weapon find", "data": malformed})
	malformed = valid.duplicate(true)
	malformed.credentials = {"127.0.0.1:27970": {"identity": host_id, "token": "bad"}}
	cases.append({"label": "credential token", "data": malformed})
	for rounds in [-1, 5, 0.5, "0", true]:
		malformed = valid.duplicate(true)
		malformed.magazines[host_id] = rounds
		cases.append({"label": "invalid magazine value " + str(cases.size()), "data": malformed})
	malformed = valid.duplicate(true)
	malformed.magazines.erase(remote_id)
	cases.append({"label": "missing avatar magazine", "data": malformed})
	for case: Dictionary in cases:
		check(game._validate_private_data(case.data, candidate) == ERR_INVALID_DATA and game.network.export_identity_registry() == previous, "detached sidecar rejects " + str(case.label) + " without changing the live identity registry")
	game.network.free()

func _entry_presentations() -> void:
	game.actors = Node3D.new()
	root.add_child(game.actors)
	game.campaign = {"shelter": {}, "bags": {}, "barricades": {"entry-fixture": {"position": Vector3.ZERO, "health": 30.0, "closed": false, "reinforced": false}}}
	game._refresh_shared_props()
	await physics_frame
	await physics_frame
	check(not _entry_ray(Vector3.ZERO), "an open entry presentation never leaves an invisible blocking collider")
	game.campaign.barricades["entry-fixture"].closed = true
	game._refresh_shared_props()
	await physics_frame
	await physics_frame
	check(_entry_ray(Vector3.ZERO), "closing an existing entry rebuilds its actual blocking collider")
	var old: int = game.barrier_nodes["entry-fixture"].get_instance_id()
	game.campaign.barricades["entry-fixture"].health = 12.0
	game._refresh_shared_props()
	check(game.barrier_nodes["entry-fixture"].get_instance_id() != old and game.actors.get_child_count() == 1, "entry health updates replace presentation without accumulating stale barrier nodes")
	game.campaign.barricades["entry-fixture"].closed = false
	game._refresh_shared_props()
	await physics_frame
	await physics_frame
	check(not _entry_ray(Vector3.ZERO), "reopening an existing entry removes its previous physical obstruction")
	game.campaign.barricades.clear()
	game._refresh_shared_props()
	await process_frame
	check(game.barrier_nodes.is_empty() and game.actors.get_child_count() == 0, "destroyed or removed entry leaves neither indexed props nor abandoned colliders")
	game.actors.free()

func _entry_ray(point: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(point + Vector3(0, 0.7, -2), point + Vector3(0, 0.7, 2), 1)
	return not game.actors.get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func _snapshot_presentations() -> void:
	var layout = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(812)
	var own := "a".repeat(32)
	var remote := "c".repeat(32)
	game.local_identity = own
	game.authoritative = false
	game.campaign = load("res://codigo/sistema/campaign_state.gd").new()
	game.campaign.layout = layout
	for id: String in [own, remote]:
		game.campaign.add_player(id)
		game.campaign.players[id].position = layout.returns[0]
		var context = load("res://codigo/sistema/campaign_avatar_context.gd").new()
		context.controller = game
		context.identity = id
		var group := Node3D.new()
		group.name = "Actors"
		context.add_child(group)
		var actor = load("res://codigo/jogador/campaign_actor.gd").new()
		actor.is_player = true
		actor.position = layout.returns[0]
		actor.set_physics_process(false)
		group.add_child(actor)
		context.player = actor
		var owner = load("res://codigo/combate/campaign_combat.gd").new()
		owner.world = context
		context.combat = owner
		context.add_child(owner)
		root.add_child(context)
		game.contexts[id] = context
		game.survivors[id] = actor
	game.player = game.survivors[own]
	game.combat = game.contexts[own].combat
	# This detached presentation fixture still supplies the real current transport
	# and ally envelope; the earlier validation helper disposed its own transport.
	game.network = load("res://codigo/sistema/campaign_network.gd").new()
	game.add_child(game.network)
	game.allies = load("res://codigo/sistema/ally_travel_state.gd").new()
	game.allies.setup(layout, [own, remote])
	game._reset_ally_runtime()
	var state: Dictionary = {"seed": layout.seed_value, "identity": own, "minute": 960.0, "elapsed": 0.0, "ended": false, "session": game.campaign.players[own].session.to_dict(), "map": game.campaign.players[own].map.to_dict(), "position": layout.returns[0], "status": "active", "sleeping": false, "survivors": [{"identity": remote, "position": layout.returns[0] + Vector3(2, 0, 0), "health": 100, "status": "active"}], "infected": [], "shelter": {}, "bags": {}, "barricades": {}, "magazine": 0}
	state.allies = game.allies.to_dict()
	state.generation_version = layout.generation_version
	state.ally_owners = [own, remote]
	state.personal_containers = {} # No container presentation is staged in this actor fixture.
	game._snapshot(state)
	check(game.survivors[remote].is_visible_in_tree(), "nearby remote survivor is visible after an authoritative interest snapshot")
	check(game.combat.magazine == 0, "client HUD combat owner receives its own authoritative empty magazine instead of the default four rounds")
	state.survivors = []
	game._snapshot(state)
	check(not game.survivors[remote].is_visible_in_tree() and game.survivors[remote].collision_layer == 0, "next personalized snapshot hides absent remote presentations and their colliders")
	check(game.campaign.players.has(remote) and game.survivors.has(remote), "leaving client interest never deletes a persistent authoritative survivor record")
	state.survivors = [{"identity": remote, "position": layout.returns[0], "health": 100, "status": "active"}]
	state.magazine = 2
	game._snapshot(state)
	check(game.survivors[remote].is_visible_in_tree() and game.survivors[remote].collision_layer == 2 and game.combat.magazine == 2, "reentering snapshot interest restores the presentation and updates only the recipient magazine")
	for context: Node in game.contexts.values(): context.free()
	game.contexts.clear()
	game.survivors.clear()

func _runtime_guards() -> void:
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 812
	root.add_child(game)
	game.set_physics_process(false)
	for actor: CharacterBody3D in game.survivors.values(): actor.set_physics_process(false)
	for enemy: CharacterBody3D in game.enemies: enemy.set_physics_process(false)
	var own: String = game.local_identity
	var remote := "c".repeat(32)
	game.campaign.add_player(remote)
	game._spawn_survivors()
	game.survivors[remote].set_physics_process(false)
	game.combat.magazine = 0
	game.contexts[remote].combat.magazine = 2
	game.session.inventory.ammo = 0
	game.combat.reload_remaining = 1.0
	game.combat.swing_pending = true
	game.combat.mode = "charge"
	game.combat.dodge_remaining = 0.2
	game.pressed_attack = true
	game.local_record().input["revive"] = true
	game.remote_panels[remote] = "inventory"
	var path := "res://output/validation/campaign-guards-v3.json"
	check(game.save_campaign(path) == OK, "runtime saves an empty gun and independent remote magazine into an isolated campaign fixture")
	var envelope: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	var sidecar: Dictionary = envelope.authority
	check(sidecar.get("magazines") is Dictionary and sidecar.get("magazines", {}).get(own) == 0 and sidecar.get("magazines", {}).get(remote) == 2, "host-private checkpoint records magazine rounds for every avatar without exposing transient queued actions")
	game.combat.magazine = 4
	game.contexts[remote].combat.magazine = 4
	game.session.inventory.ammo = 5
	check(game.load_campaign(path) == OK and game.combat.magazine == 0 and game.contexts[remote].combat.magazine == 2 and game.session.inventory.ammo == 0, "save/load of an empty gun restores zero rounds and never grants the combat-owner default four rounds")
	check(game.combat.reload_remaining == 0.0 and not game.combat.swing_pending and game.combat.mode == "idle" and game.combat.dodge_remaining == 0.0 and not game.pressed_attack and not game.local_record().input.get("revive", false) and game.remote_panels.is_empty(), "loading clears held input reload swing dodge and panel transients instead of replaying queued actions")
	var durability: float = game.session.weapon_durability("firearm")
	game.combat.tick(3.0)
	game.combat.shoot()
	check(game.combat.magazine == 0 and game.session.inventory.ammo == 0 and game.session.weapon_durability("firearm") == durability, "post-load tick and empty-trigger action cannot duplicate ammunition or fire a free shot")
	var before: Dictionary = _live_signature()
	for field: String in ["identity", "registry", "infected", "credentials", "taken_weapons", "magazines"]:
		var broken: Dictionary = sidecar.duplicate(true)
		broken[field] = []
		var malformed_envelope: Dictionary = envelope.duplicate(true)
		malformed_envelope.authority = broken
		write_json(path, malformed_envelope)
		check(game.load_campaign(path) == ERR_INVALID_DATA and _live_signature() == before, "malformed " + field + " file preserves exact live campaign actors registry props and inputs before any mutation")
	write_json(path, envelope)
	# Legacy separate files retain the same strict no-mutation contract.
	var legacy_path := path + ".legacy.json"
	write_json(legacy_path, envelope.campaign)
	for field: String in ["identity", "registry", "infected", "credentials", "taken_weapons", "magazines"]:
		var broken: Dictionary = sidecar.duplicate(true)
		broken[field] = []
		write_json(legacy_path + ".host.json", broken)
		check(game.load_campaign(legacy_path) == ERR_INVALID_DATA and _live_signature() == before, "legacy malformed " + field + " sidecar preserves exact live campaign actors registry props and inputs")
	write_json(legacy_path + ".host.json", sidecar)
	check(game.load_campaign(legacy_path) == OK and game.combat.magazine == 0, "unchanged legacy campaign and separate authority files still load together")
	for file: String in [legacy_path, legacy_path + ".host.json"]: DirAccess.remove_absolute(file)
	await _far_interest(own, remote)
	_revive_and_carry_commands(own, remote)
	_remote_panel_commands(remote)
	_entry_commands(own)
	_replacement_visuals(own)
	_sleep_and_radio(own)
	for file: String in [path, path + ".host.json"]: DirAccess.remove_absolute(file)
	game.free()

func _live_signature() -> Dictionary:
	var actors: Dictionary = {}
	for id: String in game.survivors:
		var actor: CharacterBody3D = game.survivors[id]
		actors[id] = {"instance": actor.get_instance_id(), "context": game.contexts[id].get_instance_id(), "position": actor.position, "velocity": actor.velocity, "input": actor.network_input.duplicate(true), "magazine": game.contexts[id].combat.magazine}
	var props: Array[int] = []
	for node: Node in game.actors.get_children(): props.append(node.get_instance_id())
	return {"campaign": game.campaign.get_instance_id(), "state": game.campaign.to_dict().duplicate(true), "identity": game.local_identity, "network_identity": game.network.local_identity, "registry": game.network.export_identity_registry(), "credentials": game.saved_credentials.duplicate(true), "infected": game._encode_enemy_state(), "taken": game.taken_weapons.duplicate(true), "actors": actors, "props": props, "checkpoint": game.checkpoint_path, "pressed": game.pressed_attack, "panels": game.remote_panels.duplicate(true)}

func _revive_and_carry_commands(own: String, remote: String) -> void:
	game.campaign.set_connected(remote, true)
	var helper: Dictionary = game.campaign.players[own]
	var target: Dictionary = game.campaign.players[remote]
	game.survivors[remote].position = game.player.position + Vector3(1, 0, 0)
	game.campaign.set_position(remote, game.survivors[remote].position)
	game.receive_damage(remote, 500)
	helper.session.inventory.medicine = 1
	game.command({"op": "interact"})
	check(helper.input.get("revive", false) and helper.revive_target == remote, "production interaction starts a held rescue latch for the actual nearby downed ally")
	game._apply_command(remote, {"op": "panel", "tab": "skills"})
	game.command({"op": "cancel_revive"})
	check(not helper.input.get("revive", false) and helper.revive_target.is_empty() and helper.revive_progress == 0.0, "release during a remote skills pause always clears held rescue before the pause guard")
	game._apply_command(remote, {"op": "panel", "tab": ""})
	check(not game.simulation_paused(), "remote panel closure remains authorized while the shared skills pause is active")
	helper.input["revive"] = true
	helper.revive_target = remote
	game.paused = true
	game.command({"op": "cancel_revive"})
	check(not helper.input.get("revive", false) and helper.revive_target.is_empty(), "rescue release also clears its latch while the host is paused")
	game.paused = false
	target.status = "active"
	target.down_remaining = 0.0
	target.session.health = 50.0
	target.session.infection = 90.0
	target.session.inventory.cure = 1
	game.sync_actor(remote)
	game.command({"op": "carry"})
	check(target.carried_by == own and game.contexts[remote].controls_blocked(), "production carry attaches a conscious terminal ally and blocks independent locomotion")
	game._apply_command(remote, {"op": "consume", "kind": "cure"})
	check(target.session.infection == 0.0 and target.session.inventory.cure == 0 and target.carried_by == own, "carried conscious ally can still consume its own cure under host authority")
	game.command({"op": "carry"})
	check(target.carried_by.is_empty(), "repeating carry drops the already carried ally even while that ally is still nearest")

func _entry_commands(own: String) -> void:
	var building: Dictionary = game.campaign.layout.buildings[0]
	var id: String = building.id
	game.player.position = building.entrance + Vector3(0, 0, 0.8)
	game.campaign.set_position(own, game.player.position)
	game.session.inventory.scrap = 0
	game.command({"op": "close_entry"})
	check(game.campaign.barricades.has(id) and game.campaign.barricades.get(id, {}).get("closed", false) and not game.campaign.barricades.get(id, {}).get("reinforced", true) and game.session.inventory.scrap == 0, "production close-entry command closes a nearby real building at zero scrap without reinforcing it")
	game.command({"op": "close_entry"})
	check(game.campaign.barricades.has(id) and not game.campaign.barricades.get(id, {}).get("closed", true) and game.session.inventory.scrap == 0, "production close-entry command toggles an ordinary entry open without a resource charge")
	game.session.inventory.scrap = 1
	game.command({"op": "barricade"})
	check(game.campaign.barricades.has(id) and game.campaign.barricades.get(id, {}).get("reinforced", false) and game.campaign.barricades.get(id, {}).get("closed", false) and game.session.inventory.scrap == 0, "G reinforces an existing ordinary entry for exactly one carried scrap instead of deleting it")
	game.command({"op": "barricade"})
	check(not game.campaign.barricades.has(id) and game.session.inventory.scrap == 0, "G removes an existing reinforcement without consuming a second scrap or granting a refund")
	game.command({"op": "barricade"})
	check(not game.campaign.barricades.has(id) and game.session.inventory.scrap == 0, "repeated reinforcement commands cannot create a free barricade or double-spend an empty stack")
	check(game.has_method("_damage_closed_entries"), "host-owned infected simulation can damage actual closed entry barriers")
	if game.has_method("_damage_closed_entries"):
		game.campaign.set_entry_closed(own, id, building.entrance, true)
		for enemy: CharacterBody3D in game.enemies: enemy.get_parent().get_parent().queue_free()
		game.enemies.clear()
		game._spawn_enemy_record(id + "_guard", building.entrance + Vector3(0, 0, 1), "walker")
		game.enemies.back().set_physics_process(false)
		game._damage_closed_entries(1.0)
		check(game.campaign.barricades.has(id) and game.campaign.barricades[id].health < 30.0 and game.campaign.barricades[id].health > 0.0, "nearby active infected damages a closed entry over time rather than walking through a ghost barrier")
		game._damage_closed_entries(3.0)
		check(not game.campaign.barricades.has(id) and not game.barrier_nodes.has(id), "sustained infected entry damage destroys state and removes the blocking presentation")

func _remote_panel_commands(remote: String) -> void:
	var owner: Node = game.contexts[remote].combat
	var actor: CharacterBody3D = game.survivors[remote]
	# Dedicated panel fixture: earlier far-loot contents must not overflow the recipe.
	var panel_session = game.campaign.players[remote].session
	for kind: String in panel_session.inventory: panel_session.inventory[kind] = 0
	check(panel_session.add_item("paper", 1) == 1 and panel_session.add_item("pencil", 1) == 1, "remote panel command fixture reserves legal backpack slots for its real map recipe")
	game._apply_command(remote, {"op": "craft_map"})
	check(panel_session.has_map() and panel_session.inventory.paper == 0 and panel_session.inventory.pencil == 0 and panel_session.bag_count() <= 12, "remote map panel authority is exercised only after host-approved physical map crafting")
	for tab: String in ["inventory", "map", "network", "stock", "workshop", "skills"]:
		owner.reset()
		owner.swing_pending = true
		owner.swing_remaining = 0.3
		game._apply_command(remote, {"op": "panel", "tab": tab})
		check(not owner.swing_pending and owner.swing_remaining == 0.0, "opening host-owned remote " + tab + " panel interrupts a queued attack rather than executing it behind the UI")
		game._apply_command(remote, {"op": "input", "move": Vector2.RIGHT, "aim": Vector3.RIGHT})
		var stamina: float = game.campaign.players[remote].session.stamina
		game._apply_command(remote, {"op": "attack"})
		game._apply_command(remote, {"op": "sleep"})
		check(actor._player_motion() == Vector3.ZERO and not owner.swing_pending and game.campaign.players[remote].session.stamina == stamina and not game.campaign.players[remote].sleeping, "forged nonzero input and world-action commands cannot bypass the remote " + tab + " panel authority")
		game._apply_command(remote, {"op": "panel", "tab": ""})
		game.campaign.stop_sleep(remote)
	check(not game.contexts[remote].controls_blocked(), "remote closing commands remain accepted and restore controls after all modal panels")

func _far_interest(_own: String, remote: String) -> void:
	for actor: CharacterBody3D in game.survivors.values(): actor.set_physics_process(false)
	game.campaign.set_connected(remote, true)
	var workshop: Dictionary = {}
	for building: Dictionary in game.campaign.layout.buildings:
		if building.type == "workshop" and building.position.distance_to(game.player.position) > 500:
			workshop = building
			break
	check(not workshop.is_empty(), "far remote fixture uses a real workshop more than 500 metres from the host")
	if workshop.is_empty(): return
	game.survivors[remote].position = workshop.entrance + Vector3(2, 0, 0)
	game.campaign.set_position(remote, game.survivors[remote].position)
	game.refresh_stream(true)
	var container_id := ""
	for id: String in game.campaign.containers:
		var at: Vector3 = game.campaign.containers[id].position
		if at.distance_to(game.campaign.players[remote].position) < 150 and at.distance_to(game.player.position) > 180:
			container_id = id
			break
	check(not container_id.is_empty() and game.container_nodes.has(container_id), "far remote survivor interest streams real loot independently of the host's 180 metre radius")
	var weapon_id: String = str(workshop.id) + "_weapon"
	check(game.weapon_nodes.has(weapon_id), "far remote survivor interest streams real workshop weapon finds independently of the host")
	if game.weapon_nodes.has(weapon_id):
		var kind: String = game.weapon_nodes[weapon_id].get_meta("kind")
		game.campaign.players[remote].session.weapons[kind] = {}
		game._apply_command(remote, {"op": "interact"})
		check(game.taken_weapons.has(weapon_id) and game.campaign.players[remote].session.has_weapon(kind), "far remote interaction claims its own streamed shared weapon exactly once")
	if not container_id.is_empty():
		var record: Dictionary = game.campaign.players[remote]
		for kind: String in record.session.inventory: record.session.inventory[kind] = 0
		game.survivors[remote].position = game.campaign.containers[container_id].position
		game.campaign.set_position(remote, game.survivors[remote].position)
		game._apply_command(remote, {"op": "interact"})
		check(record.session.bag_count() > 0, "far remote production interaction can loot its nearby physical container instead of an empty host-only interest set")
	var far_enemy: CharacterBody3D
	for enemy: CharacterBody3D in game.enemies:
		enemy.set_physics_process(false)
		if enemy.position.distance_to(game.player.position) > 180 and enemy.position.distance_to(game.campaign.players[remote].position) < 200: far_enemy = enemy
	check(far_enemy != null, "far remote survivor interest spawns infected AI near that survivor rather than only near the host")
	game._select_enemy_target()
	if far_enemy != null:
		var context: Node3D = far_enemy.get_parent().get_parent()
		check(context.identity == remote, "far streamed infected targets the closest real remote survivor context")
		game.damage_enemy(far_enemy, 999, remote)
		await process_frame
		check(not is_instance_valid(context), "killing a streamed infected frees its whole private context instead of leaking empty actor groups")
	var old_contexts: Array[WeakRef] = []
	for enemy: CharacterBody3D in game.enemies: old_contexts.append(weakref(enemy.get_parent().get_parent()))
	game.survivors[remote].position = game.player.position + Vector3(1, 0, 0)
	game.campaign.set_position(remote, game.survivors[remote].position)
	game.refresh_stream(true)
	await process_frame
	var removed := true
	for reference: WeakRef in old_contexts:
		if reference.get_ref() != null: removed = false
	check(removed, "streaming away from the far remote interest frees all obsolete infected contexts without accumulation")

func _sleep_and_radio(own: String) -> void:
	for enemy: CharacterBody3D in game.enemies: enemy.active = false
	var interior := Vector3.ZERO
	var found := false
	for building: Dictionary in game.campaign.layout.buildings:
		for room: Dictionary in building.rooms:
			var center: Vector2 = room.rect.get_center()
			var at: Vector3 = building.position + Vector3(center.x, float(room.floor) * 3.2, center.y)
			if game.campaign._floor_free(at):
				interior = at
				found = true
				break
		if found: break
	check(found, "interior camping fixture uses a real unobstructed generated room floor")
	game.campaign.set_position(own, interior)
	game.player.position = interior
	var context: Node3D = game.contexts[own]
	var sight: float = context.sight_range("walker")
	check(game.campaign.start_sleep(own) and is_equal_approx(context.sight_range("walker"), sight * 0.35), "actual indoor camping exposure reduces enemy-context detection range while remaining vulnerable")
	game.campaign.stop_sleep(own)
	check(is_equal_approx(context.sight_range("walker"), sight), "waking restores the ordinary shared weather and night sight range")
	game.session.inventory.radio = 1
	game.session.radio_charge = 0.0
	game.session.radio_on = false
	game.command({"op": "radio"})
	check(not game.session.radio_on, "production radio toggle cannot enable an exhausted device outside the session model's authorization")
	game.session.radio_charge = 0.003
	game.command({"op": "radio"})
	check(game.session.radio_on, "production radio toggle enables a carried charged radio through the session model")
	var port: int = 32000 + int(Time.get_ticks_msec() % 1000)
	check(game.network.host(port, "guards-radio-fixture", "127.0.0.1") == OK, "radio authority fixture binds only a private loopback ENet host without microphone capture")
	var pcm := PackedByteArray()
	pcm.resize(960)
	game._voice_request(1, pcm, true)
	check(game.session.radio_charge == 0.0 and not game.session.radio_on, "host radio transmission uses bounded model drain and switches off exactly when charge reaches zero")
	game.network.close_session()

func _replacement_visuals(own: String) -> void:
	var path := "res://output/validation/campaign-guards-other-seed.json"
	var replacement = load("res://codigo/sistema/campaign_state.gd").new()
	replacement.setup(813)
	replacement.add_player(own)
	check(replacement.save_to(path) == OK, "replacement fixture saves a genuinely different generated campaign seed")
	write_json(path + ".host.json", {"version": 1, "identity": own, "registry": {}, "infected": {}, "credentials": {}, "taken_weapons": {}, "magazines": {own: 0}})
	var shelter := Node3D.new()
	shelter.name = "BuiltShelter"
	game.actors.add_child(shelter)
	for dictionary: Dictionary in [game.container_nodes, game.weapon_nodes, game.barrier_nodes, game.bag_nodes]:
		var stale := Node3D.new()
		game.actors.add_child(stale)
		dictionary["stale-replacement-fixture"] = stale
	var unindexed := Node3D.new()
	unindexed.name = "UnindexedStaleItem"
	game.actors.add_child(unindexed)
	var stale_props: Array[WeakRef] = []
	for node: Node in game.actors.get_children(): stale_props.append(weakref(node))
	var stale_chunks: Array[WeakRef] = []
	for node: Node in game.environment_stream.chunks.values(): stale_chunks.append(weakref(node))
	check(game.load_campaign(path) == OK and game.campaign.layout.seed_value == 813 and game.environment_stream.layout == game.campaign.layout and game.environment_stream._seed == 813, "successful runtime load force-rebuilds streamed environment against the new seed and layout source")
	var cleared := true
	for reference: WeakRef in stale_props + stale_chunks:
		if reference.get_ref() != null: cleared = false
	for dictionary: Dictionary in [game.container_nodes, game.weapon_nodes, game.barrier_nodes, game.bag_nodes]:
		if dictionary.has("stale-replacement-fixture"): cleared = false
	check(cleared and not game.actors.has_node("BuiltShelter") and not game.actors.has_node("UnindexedStaleItem"), "successful load removes all old shelter weapon barrier bag container and unindexed item nodes and old-seed chunk colliders")
	for file: String in [path, path + ".host.json"]: DirAccess.remove_absolute(file)
