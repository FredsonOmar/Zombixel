extends "res://codigo/mundo/isometric_world_3d.gd"
const CampaignSnapshotCodec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")
const CampaignReplication = preload("res://codigo/sistema/campaign_replication.gd")
const CampaignIdentity = preload("res://codigo/sistema/campaign_identity.gd")
const CHECKPOINT_BACKUP_SUFFIX := ".backup.json"
const CHECKPOINT_PENDING_SUFFIX := ".pending.json"
const CHECKPOINT_CATALOG_SUFFIX := ".catalog.json"
const CHECKPOINT_FAVORITE_SUFFIX := ".favorite.json"
const CHECKPOINT_MAX_BYTES := 33554432
const CHECKPOINT_HISTORY_MARKER := ".history-"
const CHECKPOINT_HISTORY_LIMIT := 3
const AUTOSAVE_INTERVAL := 120.0
const AUTOSAVE_UNSAFE_RECHECK := 5.0
const AUTOSAVE_RETRY_INTERVAL := 30.0
const COOP_CHECKPOINT_DELAY := 0.5
const STARTUP_SKIP_META := "zombixel_skip_resume_once"
## Integrated presentation of the host-owned campaign. Legacy scenes stay unchanged.
var seed_override: int = 0
var automatic_persistence: bool = true
@export var start_in_developer_mode: bool = false
var _developer_mode: bool = false
var _normal_campaign
var _normal_infected: Dictionary = {}
var _normal_taken: Dictionary = {}
var _normal_magazines: Dictionary = {}
var _normal_persistence: bool = false
var _credentials_load_pending: bool = false
var _normal_enemy_contexts: Array[Node] = []
var _normal_enemies: Array[CharacterBody3D] = []
var campaign
var session
var combat: Node
var hud: CanvasLayer
var network: Node
var voice: Node
var environment_stream: Node3D
var local_identity: String = ""
var authoritative: bool = true
var map_open: bool = false
var skills_open: bool = false
var paused: bool = false
var notice_text: String = ""
var contexts: Dictionary = {}
var survivors: Dictionary = {}
var enemy_context: Node3D
var container_nodes: Dictionary = {}
var bag_nodes: Dictionary = {}
var barrier_nodes: Dictionary = {}
var weapon_nodes: Dictionary = {}
var infected_state: Dictionary = {}
var rng := RandomNumberGenerator.new()
var snapshot_clock: float = 0.0
var observation_clock: float = 0.0
var checkpoint_path: String = ""
var pending_checkpoint: String = ""
var dark_overlay: ColorRect
var dusk_warned: bool = false
var pressed_attack: bool = false
var remote_commands: Dictionary = {}
var saved_credentials: Dictionary = {}
## Device-private reconnect credentials; never copied into snapshots or invitations.
## Tests opt out before _ready, or explicitly redirect this to an isolated fixture.
var credentials_path: String = "user://private/campaign_client_credentials_v1.json"
var remote_panels: Dictionary = {}
var taken_weapons: Dictionary = {}
var load_dialog: FileDialog
var checkpoint_browser: ConfirmationDialog
var checkpoint_list: ItemList
var checkpoint_details: Label
var checkpoint_details_scroll: ScrollContainer
var checkpoint_stats_button: Button
var _checkpoint_stats_expanded: bool = false
var checkpoint_name_edit: LineEdit
var checkpoint_archive_toggle: Button
var checkpoint_favorite_button: Button
var _checkpoint_browser_open: bool = false
var _checkpoint_browser_from_startup: bool = false
var _checkpoint_browser_paths: Array[String] = []
var resume_dialog: ConfirmationDialog
var resume_directory: String = "user://"
var _startup_resume_path: String = ""
var _startup_recovery_queue: Array[String] = []
var _startup_choice_pending: bool = false
var _close_checkpoint_saved: bool = false
var _autosave_remaining: float = AUTOSAVE_INTERVAL
var _autosave_terminal_saved: bool = false
var _coop_checkpoint_remaining: float = -1.0
var _pending_checkpoint_reasons: Dictionary = {}
const MILESTONE_LABELS := {"shelter": "abrigo", "hospital": "hospital", "cure_found": "cura encontrada", "cure_used": "infecção curada"}
var _checkpoint_history_error: Error = OK
var _shelter_feedback: Dictionary = {}
var _remote_shelter_context: Dictionary = {}
var allies
var ally_runtime: Node3D
var _normal_allies
var _remote_ally_context: Dictionary = {}
var _ally_feedback: Dictionary = {}

func _ready() -> void:
	var requested_persistence: bool = automatic_persistence
	_credentials_load_pending = start_in_developer_mode and requested_persistence
	if start_in_developer_mode: automatic_persistence = false
	var credentials_error: Error = load_saved_credentials()
	rng.randomize()
	local_identity = Crypto.new().generate_random_bytes(16).hex_encode()
	campaign = load("res://codigo/sistema/campaign_state.gd").new()
	campaign.setup(seed_override)
	campaign.threat_at = threat_at
	campaign.noise = emit_noise
	_bind_shelter_callbacks()
	campaign.add_player(local_identity)
	checkpoint_path = _new_checkpoint_path(local_identity)
	allies = load("res://codigo/sistema/ally_travel_state.gd").new()
	allies.setup(campaign.layout, campaign.players.keys())
	allies.active_owner = _ally_owner_ready
	_build_environment()
	environment_stream = load("res://codigo/sistema/streamed_environment.gd").new()
	environment_stream.layout = campaign.layout
	add_child(environment_stream)
	actors = Node3D.new()
	actors.name = "Presentation"
	add_child(actors)
	network = load("res://codigo/sistema/campaign_network.gd").new()
	add_child(network)
	network.local_identity = local_identity
	network.peer_joined.connect(_peer_joined)
	network.peer_left.connect(_peer_left)
	network.command_received.connect(_network_command)
	network.snapshot_received.connect(_snapshot)
	network.session_closed.connect(_session_closed)
	network.error_occurred.connect(_show_notice)
	network.voice_received.connect(_voice_request)
	network.voice_playback.connect(_voice_playback)
	network.identity_ready.connect(_identity_ready)
	voice = load("res://codigo/sistema/campaign_voice.gd").new()
	voice.transport = network
	add_child(voice)
	_spawn_survivors()
	enemy_context = load("res://codigo/sistema/campaign_avatar_context.gd").new()
	enemy_context.name = "InfectedContext"
	enemy_context.controller = self
	enemy_context.identity = local_identity
	enemy_context.player = player
	enemy_context.combat = combat
	var enemy_actors := Node3D.new()
	enemy_actors.name = "Actors"
	enemy_context.add_child(enemy_actors)
	add_child(enemy_context)
	_build_camera()
	camera.far = 300.0
	hud = load("res://codigo/interface/full_campaign_hud.gd").new()
	hud.world = self
	add_child(hud)
	hud.panels_changed.connect(_panels_changed)
	load_dialog = FileDialog.new()
	load_dialog.access = FileDialog.ACCESS_USERDATA
	load_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	load_dialog.filters = PackedStringArray(["*_v3.json, *.backup.json, *.history-*.json, *.favorite.json ; Campanhas e recuperação", "*.json ; Outros checkpoints compatíveis"])
	load_dialog.title = "Carregar campanha — saves anteriores são preservados"
	load_dialog.file_selected.connect(_checkpoint_file_selected)
	load_dialog.canceled.connect(_checkpoint_file_canceled)
	hud.add_child(load_dialog)
	var effects := CanvasLayer.new()
	effects.layer = 1
	add_child(effects)
	dark_overlay = ColorRect.new()
	dark_overlay.size = Vector2(640, 360)
	dark_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dark_overlay.color = Color(0.015, 0.025, 0.09, 0)
	effects.add_child(dark_overlay)
	_reset_ally_runtime()
	refresh_stream(true)
	_show_notice("Sem abrigo. Verifique um prédio, elimine os infectados e coloque uma cama. [H] Abrigo")
	if start_in_developer_mode:
		set_developer_mode(true)
		_normal_persistence = requested_persistence
	if credentials_error != OK:
		_show_notice("Não foi possível ler credenciais privadas: " + error_string(credentials_error))
	get_tree().auto_accept_quit = false
	_refresh_world_labels()
	var skip_resume: bool = get_tree().has_meta(STARTUP_SKIP_META)
	if skip_resume: get_tree().remove_meta(STARTUP_SKIP_META)
	if not skip_resume and automatic_persistence and not _developer_mode:
		_offer_startup_resume()

func local_record() -> Dictionary:
	return campaign.players[local_identity]

func is_developer_mode() -> bool:
	return _developer_mode

## A detached sandbox: test unlocks never mutate or save the normal campaign.
func set_developer_mode(enabled: bool) -> bool:
	if _startup_choice_pending or _checkpoint_browser_open: return false
	if enabled == _developer_mode: return true
	if not authoritative or network.active:
		_show_notice("DEV disponível apenas em solo; encerre a conexão primeiro.")
		return false
	if enabled:
		if campaign.ended or session.permadead:
			_show_notice("Inicie outra campanha antes de ativar DEV neste sobrevivente.")
			return false
		var sandbox = load("res://codigo/sistema/campaign_state.gd").new()
		if sandbox.apply_dict(campaign.to_dict()) != OK:
			_show_notice("Não foi possível criar o sandbox DEV: estado inválido.")
			return false
		_normal_campaign = campaign
		_normal_infected = _encode_enemy_state().duplicate(true)
		_normal_allies = allies
		var sandbox_allies = load("res://codigo/sistema/ally_travel_state.gd").new()
		if not sandbox_allies.from_dict(allies.to_dict(), sandbox.layout, sandbox.players.keys()):
			_show_notice("Não foi possível isolar aliados no sandbox DEV.")
			return false
		allies = sandbox_allies
		allies.active_owner = _ally_owner_ready
		_normal_taken = taken_weapons.duplicate(true)
		_normal_magazines.clear()
		for id: String in contexts: _normal_magazines[id] = contexts[id].combat.magazine
		_normal_persistence = automatic_persistence
		automatic_persistence = false
		campaign = sandbox
		_developer_mode = true
	else:
		if _credentials_load_pending:
			automatic_persistence = true
			var credentials_error: Error = load_saved_credentials()
			automatic_persistence = false
			if credentials_error != OK:
				_show_notice("Falha ao restaurar credenciais; DEV mantido: " + error_string(credentials_error))
				return false
			_credentials_load_pending = false
		campaign = _normal_campaign
		_normal_campaign = null
		allies = _normal_allies
		_normal_allies = null
		infected_state = _normal_infected.duplicate(true)
		for id: String in infected_state:
			var point: Array = infected_state[id].position
			infected_state[id].position = Vector3(point[0], point[1], point[2])
		taken_weapons = _normal_taken.duplicate(true)
		automatic_persistence = _normal_persistence
		_developer_mode = false
	campaign.threat_at = threat_at
	campaign.noise = emit_noise
	_bind_shelter_callbacks()
	if enabled:
		# Freeze the actual normal actors, including threats already within the
		# no-new-spawn radius. Their AI/attack transients remain untouched.
		_normal_enemies.assign(enemies)
		for enemy: CharacterBody3D in enemies:
			var context: Node = enemy.get_parent().get_parent()
			_normal_enemy_contexts.append(context)
			remove_child(context)
	else:
		for enemy: CharacterBody3D in enemies: enemy.get_parent().get_parent().queue_free()
	enemies.clear()
	if enabled: infected_state.clear()
	_spawn_survivors()
	for id: String in survivors:
		survivors[id].position = campaign.players[id].position
		survivors[id].velocity = Vector3.ZERO
		sync_actor(id)
	combat.reset()
	if enabled:
		_developer_unlock()
	else:
		for id: String in contexts: contexts[id].combat.magazine = int(_normal_magazines.get(id, 0))
		for context: Node in _normal_enemy_contexts: add_child(context)
		enemies.assign(_normal_enemies)
		_normal_enemy_contexts.clear()
		_normal_enemies.clear()
	paused = false
	finished = campaign.ended
	pressed_attack = false
	remote_panels.clear()
	_reset_ally_runtime()
	hud.close_panels()
	enemy_context.player = player
	enemy_context.combat = combat
	environment_stream.layout = campaign.layout
	_clear_world_props()
	refresh_stream(true)
	_show_notice("DEV • F1 detalhes • F2 normal • F6 reabastecer" if enabled else "Modo normal restaurado • F2 DEV")
	return true

func _developer_unlock() -> void:
	for id: String in session.SKILLS: session.skills[id] = true
	# Unlock a real building only in this detached DEV campaign, never fabricate
	# a normal-game recipe or relax its inspection / bed activation gates.
	if campaign.shelter.is_empty():
		var origin: Vector3 = local_record().position
		var chosen: Dictionary = {}
		for plan: Dictionary in campaign.layout.buildings:
			if plan.type != "house": continue
			if chosen.is_empty() or origin.distance_to(plan.position) < origin.distance_to(chosen.position): chosen = plan
		var found := false
		if not chosen.is_empty():
			for room: Dictionary in chosen.rooms: campaign.set_position(local_identity, campaign.layout.room_position(chosen, room))
			for kind: String in session.inventory: session.inventory[kind] = 0
			session.inventory.bed = 1
			for room: Dictionary in chosen.rooms:
				var site: Vector3 = campaign.layout.room_position(chosen, room)
				campaign.set_position(local_identity, site)
				if campaign.place_bed(local_identity, site):
					found = campaign.activate_shelter(local_identity, chosen.id)
					break
		campaign.set_position(local_identity, origin)
		if not found: _show_notice("DEV: não foi possível ativar o prédio de teste como abrigo.")
	if not campaign.shelter.is_empty():
		campaign.shelter.storage_level = 3
		campaign._sync_shelter()
		for kind: String in session.stash: session.stash[kind] = 0
		session.stash.scrap = 40
		for kind: String in session.KINDS:
			if kind != "scrap": session.stash[kind] = 3
	developer_restock()
	if allies != null and not allies.records.has("dev_travel_ally"):
		register_existing_ally("dev_travel_ally", "Aliada • visual provisório DEV", local_identity, player.position + Vector3(1.8, 0, 0))

func developer_restock() -> void:
	if not _developer_mode or not authoritative or network.active or session.permadead or local_record().status != "active": return
	for kind: String in session.inventory: session.inventory[kind] = 0
	for kind: String in ["map", "radio", "medicine", "cure"]: session.inventory[kind] = 1
	session.inventory.food = 2
	session.inventory.water = 2
	session.inventory.ammo = 4
	for kind: String in ["melee", "firearm"]:
		if not session.has_weapon(kind): session.replace_weapon(kind)
		session.weapons[kind].durability = 100.0
		session.weapons[kind].handling = 1
	session.radio_charge = 100.0
	combat.magazine = 4
	_show_notice("DEV • equipamento e suprimentos repostos.")
	hud.refresh()

func _refresh_world_labels() -> void:
	if hud == null: return
	var detailed: bool = hud.get("details_visible") == true
	for label: Label3D in environment_stream.find_children("*", "Label3D", true, false):
		label.modulate.a = 1.0 if detailed else 0.0
	for node: Node3D in container_nodes.values():
		for label: Label3D in node.find_children("*", "Label3D", true, false):
			label.modulate.a = 1.0 if detailed or node.position.distance_to(player.position) < 2.5 else 0.0
	for enemy: CharacterBody3D in enemies:
		enemy.status.modulate.a = 1.0 if detailed or enemy.attack_pending or enemy.alert_state == "confirm" or enemy.knockdown_time > 0 else 0.0

func _exit_tree() -> void:
	# Detached normal enemies are owned by this sandbox, not the SceneTree.
	for context: Node in _normal_enemy_contexts:
		if is_instance_valid(context): context.free()
	_normal_enemy_contexts.clear()
	_normal_enemies.clear()

func _spawn_survivors() -> void:
	for identity: String in campaign.players:
		var record: Dictionary = campaign.players[identity]
		var waypoint_callback: Callable = _waypoints_changed.bind(identity)
		if not record.map.waypoints_changed.is_connected(waypoint_callback):
			record.map.waypoints_changed.connect(waypoint_callback)
		if not contexts.has(identity):
			var context := load("res://codigo/sistema/campaign_avatar_context.gd").new() as Node3D
			context.name = "Survivor_" + identity
			context.controller = self
			context.identity = identity
			var group := Node3D.new()
			group.name = "Actors"
			context.add_child(group)
			var actor := load("res://codigo/jogador/campaign_actor.gd").new() as CharacterBody3D
			actor.is_player = true
			actor.controlled_locally = identity == local_identity and authoritative
			actor.position = record.position
			group.add_child(actor)
			context.player = actor
			var owner := load("res://codigo/combate/campaign_combat.gd").new() as Node
			owner.world = context
			if not record.session.has_weapon("firearm"):
				owner.magazine = 0
			context.combat = owner
			context.add_child(owner)
			contexts[identity] = context
			survivors[identity] = actor
			add_child(context)
		if identity == local_identity:
			session = record.session
			player = survivors[identity]
			combat = contexts[identity].combat
			sync_actor(identity)

func simulation_paused() -> bool:
	# Skill consultation is a host-owned pause. Inventory/map never stop the world.
	if _startup_choice_pending or _checkpoint_browser_open or paused or skills_open or remote_panels.values().has("skills") or not authoritative: return true
	# Initial offline solo is connected too; only an explicitly vacated campaign
	# sleeps. Actor contexts consult this same gate before physics/combat/AI.
	for record: Dictionary in campaign.players.values():
		if record.get("connected", true): return false
	return true

func controls_blocked() -> bool:
	return simulation_paused() or campaign.ended or local_record().status != "active" or local_record().sleeping

func is_home() -> bool:
	return session.in_shelter

func _panels_changed(tab: String) -> void:
	if tab == "map" and not session.has_map():
		hud.close_panels()
		_show_notice("Fabrique e carregue um mapa: papel e lápis ou caneta, no menu Criação.")
		return
	skills_open = tab == "skills"
	map_open = tab == "map"
	if not authoritative and network.active:
		network.submit({"op": "panel", "tab": tab})
	if not tab.is_empty():
		player.velocity = Vector3.ZERO
		combat.interrupt()

func _physics_process(delta: float) -> void:
	if campaign == null or player == null:
		return
	if authoritative and not simulation_paused():
		for identity: String in survivors:
			var record: Dictionary = campaign.players[identity]
			var actor: CharacterBody3D = survivors[identity]
			if record.status == "active" and str(record.carried_by).is_empty():
				campaign.set_position(identity, actor.position)
				# Cartography follows actual physical samples, not the slower streaming
				# cadence (a sprint can cross an entire 2m section in 0.4 seconds).
				if record.session.has_map(): record.map.visit(record.position)
			contexts[identity].combat.tick(delta)
			if record.status == "active":
				var owner: Node = contexts[identity].combat
				if not owner.provisions_blocked():
					record.session.stamina = minf(record.session.stamina_limit(), record.session.stamina + record.session.recovery_rate(actor.velocity.length() > 0.2) * delta)
				if record.connected and record.input.get("revive", false) and not str(record.revive_target).is_empty():
					campaign.hold_revive(identity, record.revive_target, delta)
		campaign.tick(delta)
		allies.ended = campaign.ended
		ally_runtime.tick(delta)
		for identity: String in survivors:
			sync_actor(identity)
		_select_enemy_target()
		_damage_closed_entries(delta)
		# A newly terminal campaign should be persisted immediately, once.
		if campaign.ended and not finished and not _autosave_terminal_saved:
			_autosave_remaining = 0.0
		finished = campaign.ended
		observation_clock -= delta
		if observation_clock <= 0:
			observation_clock = 0.4
			_observe_nearby()
			refresh_stream()
			snapshot_clock = 0
		if network.active and network.is_host:
			snapshot_clock -= delta
			if snapshot_clock <= 0:
				snapshot_clock = 0.15
				_publish_snapshots()
	if not authoritative and network.active:
		snapshot_clock -= delta
		if snapshot_clock <= 0:
			snapshot_clock = 0.05
			var movement: Vector2 = Vector2.ZERO if not hud.active_tab.is_empty() else Input.get_vector("move_left", "move_right", "move_up", "move_down")
			network.submit({"op": "input", "move": movement, "sprint": Input.is_key_pressed(KEY_SHIFT), "crouch": Input.is_key_pressed(KEY_CTRL), "aim": player.aim_direction})
	# Terminal state takes priority over a delayed roster checkpoint.
	if campaign.ended and not _autosave_terminal_saved and _autosave_remaining <= 0.0:
		_tick_autosave(delta)
	else:
		_tick_coop_checkpoint(delta)
		if _coop_checkpoint_remaining < 0.0: _tick_autosave(delta)
	_follow_camera(delta)
	_update_grass_contact(delta)
	scene_lighting.set_time(campaign.minute)
	if dark_overlay != null:
		dark_overlay.color.a = 0.0
	if not dusk_warned and campaign.minute >= 1020 and campaign.minute < 1080:
		dusk_warned = true
		_show_notice("Vai escurecer em menos de uma hora. Visibilidade menor; infectados mais atentos.")
	if campaign.minute < 1020:
		dusk_warned = false
	hud.refresh()

func _update_grass_contact(delta: float) -> void:
	if environment_stream == null or paused or skills_open or remote_panels.values().has("skills"):
		return
	var samples: Array[Dictionary] = []
	for identity: String in survivors:
		var actor: CharacterBody3D = survivors[identity]
		if not is_instance_valid(actor) or not actor.active or not actor.is_inside_tree():
			continue
		for child: Node in actor.get_children():
			if child is CollisionShape3D and child.shape is CapsuleShape3D and not child.disabled:
				var shape: CapsuleShape3D = child.shape
				var scale_: Vector3 = child.global_basis.get_scale().abs()
				var height_: float = shape.height * scale_.y
				var foot: Vector3 = child.global_position - Vector3.UP * height_ * 0.5
				samples.append({"foot": foot, "radius": shape.radius * maxf(scale_.x, scale_.z), "height": height_, "velocity": actor.velocity})
				break
	environment_stream.advance_grass(delta, samples)

func sync_actor(identity: String) -> void:
	if not survivors.has(identity):
		return
	var actor: CharacterBody3D = survivors[identity]
	var record: Dictionary = campaign.players[identity]
	if authoritative and not record.session.has_weapon("firearm"):
		contexts[identity].combat.magazine = 0
	actor.health = int(ceil(record.session.health))
	actor.active = record.status == "active" and not record.session.permadead
	if record.status != "active" or record.sleeping or not str(record.carried_by).is_empty() or actor.position.distance_to(record.position) > 4:
		actor.position = record.position
		actor.velocity = Vector3.ZERO
	if actor.active and actor.sprite.rotation.z != 0:
		actor.sprite.rotation.z = 0
	elif not actor.active:
		actor.sprite.rotation.z = PI / 2

func _unhandled_input(event: InputEvent) -> void:
	if campaign == null or _startup_choice_pending or _checkpoint_browser_open:
		return
	if event is InputEventMouseMotion:
		var ray_from: Vector3 = camera.project_ray_origin(event.position)
		var normal: Vector3 = camera.project_ray_normal(event.position)
		var point = Plane(Vector3.UP, player.position.y).intersects_ray(ray_from, normal)
		if point != null:
			player.aim_at(point)
	if event is InputEventMouseButton and event.pressed and hud.active_tab.is_empty():
		if event.button_index == MOUSE_BUTTON_LEFT:
			command({"op": "shoot"})
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			command({"op": "push"})
	if event.is_action_pressed("attack") and not event.is_echo() and hud.active_tab.is_empty():
		pressed_attack = true
		command({"op": "attack"})
	elif event.is_action_released("attack"):
		pressed_attack = false
		command({"op": "release"})
	if event is InputEventKey and not event.echo:
		if event.keycode in [KEY_V, KEY_B]:
			voice.radio = event.keycode == KEY_B
			voice.transmitting = event.pressed and network.active and (not voice.radio or session.radio_on)
		if event.keycode == KEY_F:
			local_record().input["revive"] = event.pressed
			if not event.pressed:
				command({"op": "cancel_revive"})
		if not event.pressed:
			return
		match event.keycode:
			KEY_F1:
				hud.toggle_details()
				_refresh_world_labels()
			KEY_F2: set_developer_mode(not _developer_mode)
			KEY_F6: developer_restock()
			KEY_M: hud.close_panels() if map_open else hud.show_tab("map")
			KEY_K: hud.close_panels() if skills_open else hud.show_tab("skills")
			KEY_I: hud.close_panels() if hud.active_tab == "inventory" else hud.show_tab("inventory")
			KEY_O: hud.show_tab("network")
			KEY_ESCAPE:
				if not hud.active_tab.is_empty(): hud.close_panels()
				elif not network.active: paused = not paused
			KEY_1: consume("food")
			KEY_2: consume("water")
			KEY_3: consume("medicine")
			KEY_4: consume("cure")
			KEY_R: command({"op": "reload"})
			KEY_Q: command({"op": "dodge"})
			KEY_E: command({"op": "context"})
			KEY_F: command({"op": "interact"})
			KEY_H: hud.close_panels() if hud.active_tab == "shelter" else hud.show_tab("shelter")
			KEY_J: hud.close_panels() if hud.active_tab == "allies" else hud.show_tab("allies")
			KEY_T: command({"op": "sleep"})
			KEY_G: command({"op": "barricade"})
			KEY_L: command({"op": "close_entry"})
			KEY_C: command({"op": "carry"})
			KEY_ENTER: command({"op": "respawn"})
			KEY_F5:
				var error: Error = save_campaign(checkpoint_path)
				_show_notice(_checkpoint_success_notice("Campanha salva.") if error == OK else "Não foi possível salvar: " + error_string(error))
			KEY_F9:
				_open_checkpoint_browser()
			KEY_N:
				if campaign.ended and not network.active:
					if pending_checkpoint == "new":
						if _prepare_new_campaign():
							get_tree().set_meta(STARTUP_SKIP_META, true)
							var error: Error = get_tree().reload_current_scene()
							if error != OK:
								get_tree().remove_meta(STARTUP_SKIP_META)
								_show_notice("Falha ao iniciar campanha: " + error_string(error))
					else:
						pending_checkpoint = "new"
						_show_notice("[N] de novo inicia OUTRA campanha; esta permanece no checkpoint.")

func command(payload: Dictionary) -> void:
	if _startup_choice_pending or _checkpoint_browser_open: return
	if authoritative:
		_apply_command(local_identity, payload)
	elif network.active:
		network.submit(payload)

func _waypoints_changed(identity: String) -> void:
	if identity != local_identity or authoritative or not network.active: return
	var record: Dictionary = campaign.players[identity]
	if not record.session.has_map(): return
	network.submit({"op": "waypoints", "points": record.map.waypoints.duplicate(), "active": record.map.active_destination})

func _apply_command(identity: String, payload: Dictionary) -> void:
	if not authoritative or not campaign.players.has(identity) or not contexts.has(identity):
		return
	var record: Dictionary = campaign.players[identity]
	var actor: CharacterBody3D = survivors[identity]
	var owner: Node = contexts[identity].combat
	var op: String = str(payload.get("op", ""))
	if op == "minimap_orientation":
		campaign.set_minimap_orientation(identity, payload.get("rotates"))
		return
	if op == "waypoints":
		campaign.update_waypoints(identity, payload.get("points"), payload.get("active", -1))
		return
	if op == "panel":
		var tab: String = str(payload.get("tab", ""))
		if tab == "map" and not record.session.has_map(): return
		if tab in ["", "inventory", "skills", "map", "network", "stock", "workshop", "craft", "settings", "shelter", "allies"]:
			remote_panels[identity] = tab
			actor.network_input = {"move": Vector2.ZERO}
			if not tab.is_empty():
				actor.velocity = Vector3.ZERO
				owner.interrupt()
		return
	# Releases are cancellations, not gameplay actions. They must be accepted even
	# after a pause/status transition, or a held rescue can resume without its key.
	if op == "cancel_revive":
		record.input["revive"] = false
		campaign.cancel_revive(identity)
		return
	if op == "respawn":
		campaign.respawn(identity)
		sync_actor(identity)
		return
	if op == "input":
		var movement = payload.get("move", Vector2.ZERO)
		var aim = payload.get("aim", Vector3.FORWARD)
		if movement is Vector2 and movement.is_finite() and aim is Vector3 and aim.is_finite() and aim.length() <= 1.1:
			actor.network_input = {"move": movement.limit_length(1), "sprint": payload.get("sprint", false) == true, "crouch": payload.get("crouch", false) == true, "aim": aim}
		return
	if record.status != "active" or campaign.ended or paused:
		return
	if (skills_open or remote_panels.values().has("skills")) and op not in ["buy", "study"]:
		return
	if op in ["attack", "shoot", "push", "reload", "dodge", "context", "interact", "build", "sleep", "barricade", "close_entry", "carry"] and contexts[identity].controls_blocked() and not (op == "sleep" and record.sleeping):
		return
	match op:
		"ally":
			_handle_ally_action(identity, str(payload.get("action", "")), str(payload.get("ally_id", "")))
		"craft_bed", "place_bed", "pickup_bed", "activate_shelter", "abandon_shelter", "reinforce_entry", "repair_barricade":
			if not record.connected or record.sleeping or not str(record.carried_by).is_empty(): return
			_handle_shelter_action(identity, op)
		"craft_map":
			var made: bool = record.session.add_item("map") == 1 if _developer_mode else record.session.craft_map()
			if identity == local_identity:
				_show_notice("Mapa fabricado e guardado na mochila." if made else "Mapa: carregue papel e um lápis ou caneta; são consumidos na fabricação.")
		"attack": owner.attack_pressed()
		"release": owner.attack_released()
		"shoot": owner.shoot()
		"push": owner.push()
		"reload": owner.reload()
		"dodge": owner.dodge()
		"context": owner.contextual()
		"consume":
			var kind: String = str(payload.get("kind", ""))
			if kind in ["food", "water"] and (owner.provisions_blocked() or (identity == local_identity and (pressed_attack or Input.is_action_just_pressed("attack")))):
				if identity == local_identity: _show_notice("Comida/água: caminhe ou pare, fora do combate.")
			elif record.session.consume(kind):
				sync_actor(identity)
				if kind == "cure": _queue_milestone_checkpoint("cure_used")
		"interact": _interact(identity)
		"build":
			_handle_shelter_action(identity, "activate_shelter")
		"sleep":
			if record.sleeping: campaign.stop_sleep(identity)
			else: _show_notice("Dormindo até a próxima manhã; ameaças interrompem." if campaign.start_sleep(identity) else "Local ameaçado ou bloqueado para acampar.")
		"barricade": _barricade(identity)
		"close_entry": _close_entry(identity)
		"carry":
			var carrying := false
			for other: Dictionary in campaign.players.values():
				if other.carried_by == identity: carrying = true
			if carrying: campaign.drop_carried(identity)
			else:
				var nearest: String = _nearest_ally(identity)
				if not nearest.is_empty(): campaign.carry(identity, nearest)
		"deposit": record.session.confirm_deposit(payload.get("selection", {}))
		"withdraw": record.session.withdraw_item(str(payload.get("kind", "")), 1)
		"expand":
			if record.session.expand_storage():
				campaign.shelter.storage_level = record.session.storage_level
				for other: Dictionary in campaign.players.values(): other.session.storage_level = record.session.storage_level
		"repair":
			var kind: String = str(payload.get("kind", ""))
			if _developer_mode and record.session.has_weapon(kind): record.session.weapons[kind].durability = 100.0
			else: record.session.repair_weapon(kind)
		"upgrade":
			var kind: String = str(payload.get("kind", ""))
			if _developer_mode and record.session.has_weapon(kind): record.session.weapons[kind].handling = 1
			else: record.session.upgrade_handling(kind)
		"buy": record.session.buy_skill(str(payload.get("id", "")))
		"study": record.session.study_manual(str(payload.get("kind", "")))
		"radio": record.session.set_radio_on(not record.session.radio_on)
		"transfer": campaign.transfer(identity, _nearest_ally(identity), str(payload.get("kind", "")), 1)
	hud.refresh()

func consume(kind: String) -> void: command({"op": "consume", "kind": kind})
func craft_map() -> void: command({"op": "craft_map"})
func set_minimap_orientation(rotates: bool) -> void: command({"op": "minimap_orientation", "rotates": rotates})
func repair(kind: String) -> void: command({"op": "repair", "kind": kind})
func upgrade(kind: String) -> void: command({"op": "upgrade", "kind": kind})
func buy_skill(id: String) -> void: command({"op": "buy", "id": id})
func study_manual(kind: String) -> void: command({"op": "study", "kind": kind})
func expand_storage() -> void: command({"op": "expand"})
func toggle_radio() -> void: command({"op": "radio"})
func transfer_nearest(kind: String) -> void: command({"op": "transfer", "kind": kind})
func withdraw(kind: String) -> void: command({"op": "withdraw", "kind": kind})
func confirm_deposit(selection: Dictionary) -> void:
	command({"op": "deposit", "selection": selection})
	_show_notice("Transferência confirmada; excedentes permanecem na mochila.")

func _interact(identity: String) -> void:
	var npc: String = _nearest_npc_ally(identity)
	if not npc.is_empty():
		if identity == local_identity: hud.show_tab("allies")
		else: _ally_feedback[identity] = "Converse com " + str(allies.records[npc].name) + " em Aliados [J]."
		return
	var record: Dictionary = campaign.players[identity]
	if record.session.in_shelter:
		campaign.leave_shelter(identity)
		if identity == local_identity: hud.close_panels()
		return
	if not campaign.shelter.is_empty() and (record.position.distance_to(campaign.shelter.position) < 3 or str(_shelter_building(identity).get("id", "")) == campaign.shelter.get("building", "__legacy__")):
		if campaign.enter_shelter(identity) and identity == local_identity: hud.show_tab("stock")
		return
	var ally: String = _nearest_ally(identity)
	if not ally.is_empty() and campaign.players[ally].status == "downed":
		record.input["revive"] = true
		campaign.begin_revive(identity, ally)
		return
	for bag_id: String in campaign.bags:
		if record.position.distance_to(campaign.bags[bag_id].position) < 2:
			campaign.recover_bag(identity, bag_id)
			return
	for id: String in weapon_nodes:
		var item: Node3D = weapon_nodes[id]
		if is_instance_valid(item) and item.position.distance_to(record.position) < 2:
			record.session.replace_weapon(str(item.get_meta("kind")))
			item.queue_free()
			taken_weapons[id] = true
			weapon_nodes.erase(id)
			return
	var nearest := ""
	var best: float = 2.5
	for id: String in container_nodes:
		var item: Node3D = container_nodes[id]
		var distance: float = item.position.distance_to(record.position)
		if distance < best:
			best = distance
			nearest = id
	if nearest != "":
		var result: Dictionary = campaign.loot(identity, nearest)
		if int(result.get("taken", {}).get("cure", 0)) > 0: _queue_milestone_checkpoint("cure_found")
		if identity == local_identity: _show_notice("Vasculhado. %s • excedentes ficam no contêiner." % str(result.get("taken", {})))

func _bind_shelter_callbacks() -> void:
	if campaign.has_method("shelter_status"):
		campaign.building_threat = _building_has_infected
		campaign.entry_under_attack = _entry_under_attack

func _building_contains(building: Dictionary, point: Vector3) -> bool:
	var local := Vector2(point.x - building.position.x, point.z - building.position.z)
	return Rect2(-building.size * 0.5, building.size).has_point(local) and point.y >= building.position.y - 0.75 and point.y < building.position.y + int(building.floors) * 3.2

func _building_has_infected(id: String) -> bool:
	var building: Dictionary = {}
	for plan: Dictionary in campaign.layout.buildings:
		if plan.id == id:
			building = plan
			break
	if building.is_empty(): return true
	var loaded: Dictionary = {}
	for enemy: CharacterBody3D in enemies:
		if not is_instance_valid(enemy): continue
		loaded[str(enemy.get_meta("id", ""))] = true
		if enemy.active and enemy.health > 0 and _building_contains(building, enemy.position): return true
	# Streamed-out bodies are still authoritative; do not clear a building only
	# because its actor presentation is not currently resident.
	for key: String in infected_state:
		if loaded.has(key): continue
		var saved: Dictionary = infected_state[key]
		if saved.get("dead", false) or int(saved.get("health", 0)) <= 0: continue
		var point: Variant = saved.get("position")
		if point is Array and point.size() == 3: point = Vector3(point[0], point[1], point[2])
		if point is Vector3 and _building_contains(building, point): return true
	return false

func _entry_under_attack(id: String) -> bool:
	if not campaign.barricades.has(id) or not campaign.barricades[id].closed: return false
	var at: Vector3 = campaign.barricades[id].position
	var loaded: Dictionary = {}
	for enemy: CharacterBody3D in enemies:
		if not is_instance_valid(enemy): continue
		loaded[str(enemy.get_meta("id", ""))] = true
		# Attack recovery is part of the same assault, not a free repair window.
		if enemy.active and enemy.health > 0 and enemy.stun_time <= 0 and enemy.knockdown_time <= 0 and enemy.position.distance_to(at) <= 1.5:
			return true
	# Streaming/reload latency must not create a repair window for a saved threat.
	for key: String in infected_state:
		if loaded.has(key): continue
		var saved: Dictionary = infected_state[key]
		if saved.get("dead", false) or int(saved.get("health", 0)) <= 0: continue
		var point: Variant = saved.get("position")
		if point is Array and point.size() == 3: point = Vector3(point[0], point[1], point[2])
		if point is Vector3 and point.distance_to(at) <= 1.5: return true
	return false

func _shelter_building(identity: String) -> Dictionary:
	if not campaign.players.has(identity): return {}
	return campaign.layout.building_at(Vector2(campaign.players[identity].position.x, campaign.players[identity].position.z))

func _bed_target(identity: String) -> Vector3:
	var direction: Vector3 = survivors[identity].aim_direction
	direction.y = 0
	if direction.length_squared() < 0.01: direction = Vector3.FORWARD
	return campaign.players[identity].position + direction.normalized() * 1.5

func shelter_context() -> Dictionary:
	return _shelter_context_for(local_identity) if authoritative else _remote_shelter_context.duplicate(true)

func _shelter_context_for(identity: String) -> Dictionary:
	var record: Dictionary = campaign.players[identity]
	var building: Dictionary = _shelter_building(identity)
	var id: String = str(building.get("id", ""))
	var state: Dictionary = campaign.shelter_status(identity, id)
	state.building = id
	state.title = str(building.get("title", "Fora de um prédio"))
	state.bed_count = record.session.inventory.get("bed", 0)
	state.bed_recipe = campaign.construction_rules.bed.duplicate(true)
	state.repair_recipe = campaign.construction_rules.repair.duplicate(true)
	state.can_craft_bed = record.session.can_craft_bed(state.bed_recipe) or (_developer_mode and record.session.bag_count() < record.session.capacity)
	var available: bool = record.connected and record.status == "active" and not record.session.permadead and not record.sleeping and str(record.carried_by).is_empty()
	state.can_place = available and not id.is_empty() and not campaign.beds.has(id) and int(state.bed_count) > 0
	state.can_pickup = available and campaign.beds.has(id) and not state.get("active", false) and record.session.bag_count() < record.session.capacity and campaign._near(record.position, campaign.beds[id].position)
	state.stash_count = record.session.stash_count()
	state.shared_active_title = "Nenhum"
	if not campaign.shelter.is_empty():
		state.shared_active_title = "Abrigo anterior preservado"
		for plan: Dictionary in campaign.layout.buildings:
			if plan.id == campaign.shelter.get("building", ""): state.shared_active_title = plan.title
	state.can_abandon = available and record.session.in_shelter and not campaign.shelter.is_empty() and campaign._near(record.position, campaign.shelter.position) and record.session.stash_count() == 0 and (campaign.shelter.get("legacy", false) or record.session.bag_count() < record.session.capacity)
	var entry: Dictionary = _nearest_entry(identity)
	state.entry_id = str(entry.get("id", ""))
	var barrier: Dictionary = campaign.barricades.get(state.entry_id, {})
	state.entry_health = float(barrier.get("health", 0))
	state.entry_reinforced = barrier.get("reinforced", false)
	state.entry_attacked = _entry_under_attack(state.entry_id)
	state.barricade_recipe = campaign.construction_rules.barricade.duplicate(true)
	state.can_reinforce = available and not entry.is_empty() and not state.entry_reinforced and _can_pay_construction(record.session, state.barricade_recipe)
	state.can_repair = available and state.entry_reinforced and state.entry_health < 100 and not state.entry_attacked and _can_pay_construction(record.session, state.repair_recipe)
	state.can_activate = available and state.get("can_activate", false)
	state.reason = _shelter_reason(str(state.get("reason", "")))
	if _shelter_feedback.has(identity): state.reason = str(_shelter_feedback[identity]) + " " + state.reason
	return state

func _shelter_reason(reason: String) -> String:
	return {"invalid_building": "Entre em um prédio para verificar seus cômodos e colocar uma cama.", "invalid_actor": "Sobrevivente indisponível para construir ou ativar abrigo.", "active": "Abrigo compartilhado ativo; as entradas sem reforço continuam vulneráveis.", "shared_shelter_exists": "A equipe já tem um abrigo ativo. Esvazie o depósito e conclua o abandono antes de trocar.", "rooms_unchecked": "Verifique todos os cômodos deste prédio antes de ativar o abrigo.", "bed_required": "Fabrique e coloque uma cama neste prédio antes de ativar o abrigo.", "threat_unknown": "A verificação de infectados ainda não está disponível; ativação bloqueada.", "infected": "Ainda há infectados no prédio. Elimine todos antes de ativar o abrigo.", "too_far": "Aproxime-se da cama colocada para ativar este abrigo.", "ready": "Prédio verificado, sem infectados e com cama: abrigo pronto para ativar."}.get(reason, "Verifique o prédio e as condições de ativação.")

func _can_pay_construction(owner, recipe: Dictionary) -> bool:
	if recipe.is_empty(): return false
	for kind: Variant in recipe:
		if not owner.KINDS.has(kind) or not _bounded_integer(recipe[kind], 1, 9007199254740991) or int(owner.inventory.get(kind, 0)) < int(recipe[kind]): return false
	return true

func shelter_action(action: String) -> void:
	command({"op": action})

func _handle_shelter_action(identity: String, action: String) -> void:
	var record: Dictionary = campaign.players[identity]
	var building: Dictionary = _shelter_building(identity)
	var id: String = str(building.get("id", ""))
	var ok := false
	var message := ""
	match action:
		"craft_bed":
			ok = record.session.add_item("bed") == 1 if _developer_mode else record.session.craft_bed(campaign.construction_rules.bed)
			message = "Cama fabricada e guardada na mochila." if ok else "Receita da cama ainda não definida." if campaign.construction_rules.bed.is_empty() else "Cama: materiais ou espaço insuficientes."
		"place_bed":
			ok = campaign.place_bed(identity, _bed_target(identity))
			message = "Cama colocada no prédio." if ok else "Carregue uma cama e mire um piso livre dentro do prédio."
		"pickup_bed":
			ok = campaign.pickup_bed(identity, id)
			message = "Cama recolhida." if ok else "Aproxime-se da cama; para recolher a cama ativa, esvazie e abandone o abrigo."
		"activate_shelter":
			ok = campaign.activate_shelter(identity, id)
			if ok: _queue_milestone_checkpoint("shelter")
			message = "Abrigo da equipe ativado. Reforçar entradas é opcional." if ok else _shelter_reason(str(campaign.shelter_status(identity, id).get("reason", "")))
		"abandon_shelter":
			ok = campaign.abandon_shelter(identity)
			message = "Abrigo abandonado; cama devolvida, barricadas preservadas." if ok else "Retire todos os itens do depósito, entre no abrigo e reserve espaço para devolver a cama."
		"reinforce_entry", "repair_barricade":
			var entry: Dictionary = _nearest_entry(identity)
			if not entry.is_empty():
				ok = campaign.set_barricade(identity, entry.id, entry.entrance) if action == "reinforce_entry" else campaign.repair_barricade(identity, entry.id)
			message = "Entrada reforçada." if ok and action == "reinforce_entry" else "Barricada reparada." if ok else "Receita de reparo ainda não definida." if action == "repair_barricade" and campaign.construction_rules.repair.is_empty() else "Entrada sob ataque: elimine ou afaste os atacantes antes de reparar." if not entry.is_empty() and _entry_under_attack(entry.id) else "Aproxime-se da entrada; confira materiais e dano da barricada."
	_shelter_feedback[identity] = message
	if identity == local_identity: _show_notice(message)
	_refresh_shared_props()

func _ally_owner_ready(identity: String) -> bool:
	if not campaign.players.has(identity) or campaign.ended: return false
	var record: Dictionary = campaign.players[identity]
	return record.connected and record.status == "active" and not record.session.permadead and not record.sleeping and str(record.carried_by).is_empty()

func _reset_ally_runtime() -> void:
	if is_instance_valid(ally_runtime): ally_runtime.free()
	ally_runtime = load("res://codigo/sistema/ally_travel_runtime.gd").new()
	ally_runtime.name = "AllyTravel"
	ally_runtime.world = self
	ally_runtime.state = allies
	add_child(ally_runtime)
	ally_runtime.refresh()

## Adapter for an already-existing NPC, not a recruitment mechanic or normal spawn.
func register_existing_ally(id: String, title: String, owner: String, point: Vector3) -> bool:
	if not authoritative or not _ally_owner_ready(owner): return false
	if not allies.from_dict(allies.to_dict(), campaign.layout, campaign.players.keys()): return false
	var registered: bool = allies.register_ally(id, title, owner, point)
	if registered: ally_runtime.refresh()
	return registered

func _npc_reachable(identity: String, point: Vector3, reach: float = 2.5) -> bool:
	if not _ally_owner_ready(identity): return false
	var origin: Vector3 = campaign.players[identity].position
	if origin.distance_to(point) > reach: return false
	var height := Vector3(0, 0.45, 0)
	var query := PhysicsRayQueryParameters3D.create(origin + height, point + height, 1)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func _nearest_npc_ally(identity: String) -> String:
	if allies == null: return ""
	var nearest := ""
	var distance := 2.5
	for id: String in allies.records:
		var record: Dictionary = allies.records[id]
		if record.owner != identity or record.state == "dead" or not _npc_reachable(identity, record.position): continue
		var span: float = campaign.players[identity].position.distance_to(record.position)
		if span < distance:
			nearest = id
			distance = span
	return nearest

func ally_context() -> Dictionary:
	return _ally_context_for(local_identity) if authoritative else _remote_ally_context.duplicate(true)

func _ally_context_for(identity: String) -> Dictionary:
	var result: Dictionary = {"rows": [], "message": str(_ally_feedback.get(identity, "")), "has_shelter": not campaign.shelter.is_empty(), "events_enabled": allies.config.enabled}
	var labels := {"following": "Acompanhando o grupo", "to_shelter": "Viajando sozinho ao abrigo", "waiting": "Esperando no abrigo", "returning": "Voltando sozinho ao grupo", "trapped": "SOS • encurralado por infectados", "kidnapped": "SOS • sequestrado por humanos hostis", "dead": "Morto"}
	for id: String in allies.records:
		var record: Dictionary = allies.records[id]
		if record.owner != identity: continue
		var nearby: bool = _npc_reachable(identity, record.position)
		var ready: bool = _ally_owner_ready(identity)
		var event: Dictionary = record.event
		var approximate := ""
		if not event.is_empty():
			var point: Vector3 = event.approx_position
			approximate = "Rádio • localização aproximada: X %.0f / Z %.0f (raio ~%.0f m)" % [point.x, point.z, float(allies.config.approx_radius)]
		result.rows.append({"id": id, "name": record.name, "state": record.state, "status": labels.get(record.state, record.state), "nearby": nearby,
			"can_send": ready and nearby and not campaign.shelter.is_empty() and record.state in ["following", "returning"],
			"can_call_local": ready and nearby and record.state == "waiting",
			"can_call_radio": ready and record.state == "waiting" and campaign.players[identity].session.radio_ready(),
			"can_rescue": ready and not campaign.shelter.is_empty() and ally_runtime.can_rescue(id, identity),
			"approx": approximate, "remaining": float(event.get("remaining", 0.0))})
	return result

func ally_action(action: String, id: String) -> void:
	command({"op": "ally", "action": action, "ally_id": id})

func ally_shelter_point() -> Vector3:
	if campaign.shelter.is_empty(): return Vector3.ZERO
	var id: String = str(campaign.shelter.get("building", ""))
	for building: Dictionary in campaign.layout.buildings:
		if building.id == id:
			# Waiting is inside the shelter building, not on top of its bed.
			return building.entrance + Vector3(0, 0, -1.8)
	return campaign.shelter.position

func _handle_ally_action(identity: String, action: String, id: String) -> void:
	if not _ally_owner_ready(identity): return
	var context: Dictionary = _ally_context_for(identity)
	var row: Dictionary = {}
	for candidate: Dictionary in context.rows:
		if candidate.id == id: row = candidate
	var permission: String = {"send": "can_send", "call_local": "can_call_local", "call_radio": "can_call_radio", "rescue": "can_rescue"}.get(action, "")
	if row.is_empty() or not row.get(permission, false):
		_ally_feedback[identity] = "Ordem indisponível: aproxime-se do aliado, confira o abrigo, o rádio e as ameaças."
		if identity == local_identity: _show_notice(_ally_feedback[identity])
		return
	var accepted := false
	match action:
		"send": accepted = allies.send(id, identity, ally_shelter_point())
		"call_local", "call_radio": accepted = allies.call_ally(id, identity, campaign.players[identity].position)
		"rescue": accepted = ally_runtime.rescue(id, identity)
	_ally_feedback[identity] = ("Resgatado: seguirá para o abrigo." if action == "rescue" else "Ordem recebida: viagem a pé iniciada.") if accepted else "Não foi possível concluir a ordem."
	if identity == local_identity: _show_notice(_ally_feedback[identity])
	ally_runtime.refresh()

func combat_targets() -> Array:
	var targets: Array = enemies.duplicate()
	if is_instance_valid(ally_runtime): targets.append_array(ally_runtime.hostiles)
	return targets

func receive_ally_damage(id: String, amount: float) -> void:
	if not authoritative or simulation_paused() or not allies.records.has(id): return
	allies.damage(id, amount)
	ally_runtime.refresh()

func _nearest_ally(identity: String) -> String:
	var nearest := ""
	var best: float = 2.8
	for other: String in campaign.players:
		if other == identity or campaign.players[other].status == "dead": continue
		var distance: float = campaign.players[identity].position.distance_to(campaign.players[other].position)
		if distance < best:
			best = distance
			nearest = other
	return nearest

func _nearest_entry(identity: String) -> Dictionary:
	var record: Dictionary = campaign.players[identity]
	var nearest: Dictionary = {}
	var best: float = 3.0
	for building: Dictionary in campaign.layout.buildings:
		var distance: float = record.position.distance_to(building.entrance)
		if distance < best:
			best = distance
			nearest = building
	return nearest

func _barricade(identity: String) -> void:
	var nearest: Dictionary = _nearest_entry(identity)
	if nearest.is_empty():
		_show_notice("Aproxime-se de uma entrada. [H] mostra recursos do reforço; construir faz ruído.")
	elif campaign.barricades.has(nearest.id) and campaign.barricades[nearest.id].get("reinforced", true):
		campaign.damage_barricade(nearest.id, 1000)
	else:
		campaign.set_barricade(identity, nearest.id, nearest.entrance)
	refresh_stream(true)

func _close_entry(identity: String) -> void:
	var nearest: Dictionary = _nearest_entry(identity)
	if nearest.is_empty():
		_show_notice("Aproxime-se de uma entrada. [L] abre/fecha sem sucata; [G] reforça.")
		return
	var closed: bool = campaign.barricades.get(nearest.id, {}).get("closed", false)
	if not campaign.set_entry_closed(identity, nearest.id, nearest.entrance, not closed):
		_show_notice("Remova o reforço com [G] antes de abrir esta entrada.")
	refresh_stream(true)

func _damage_closed_entries(delta: float) -> void:
	if not authoritative or simulation_paused() or campaign.ended or not is_finite(delta) or delta <= 0.0: return
	var removed := false
	for id: String in campaign.barricades.keys():
		var entry: Dictionary = campaign.barricades[id]
		if not entry.closed: continue
		for enemy: CharacterBody3D in enemies:
			if not is_instance_valid(enemy) or not enemy.active or enemy.cooldown > 0.0 or enemy.stun_time > 0.0 or enemy.knockdown_time > 0.0: continue
			if enemy.position.distance_to(entry.position) > 1.5: continue
			# A sustained obstruction takes 12 HP/s (special: 20), not one hit
			# per render frame. Recovery/knockdown prevents simultaneous attacks.
			campaign.damage_barricade(id, delta * (20.0 if enemy.infected_type == "special" else 12.0))
			if not campaign.barricades.has(id):
				removed = true
				break
	if removed: _refresh_shared_props()

func receive_damage(identity: String, amount: float) -> void:
	if not authoritative or not campaign.players.has(identity): return
	campaign.damage(identity, amount)
	contexts[identity].combat.interrupt()
	sync_actor(identity)
	if identity == local_identity: _show_notice("Ferido • ação interrompida. [F] aliado pode reanimar se você cair.")

func _select_enemy_target() -> void:
	for enemy: CharacterBody3D in enemies:
		var context: Node3D = enemy.get_parent().get_parent()
		var best: float = INF
		for identity: String in survivors:
			if campaign.players[identity].status != "active": continue
			var distance: float = enemy.position.distance_to(survivors[identity].position)
			if distance < best:
				best = distance
				context.identity = identity
				context.player = survivors[identity]
				context.combat = contexts[identity].combat
		if is_instance_valid(ally_runtime):
			for id: String in ally_runtime.nodes:
				var npc: CharacterBody3D = ally_runtime.nodes[id]
				if not is_instance_valid(npc) or not npc.active: continue
				var distance: float = enemy.position.distance_to(npc.position)
				if distance < best:
					best = distance
					context.identity = str(allies.records[id].owner)
					context.player = npc
					context.combat = null

func damage_enemy(enemy: CharacterBody3D, amount: int, identity: String = "") -> void:
	if authoritative and is_instance_valid(ally_runtime) and ally_runtime.hostiles.has(enemy):
		ally_runtime.damage_guard(enemy, amount, identity)
		return
	if not authoritative or not enemies.has(enemy): return
	if amount > 0: enemy.take_damage(amount)
	if enemy.health <= 0:
		if campaign.players.has(identity): campaign.players[identity].session.award_xp("combat", 1)
		infected_state[str(enemy.get_meta("id"))] = {"dead": true, "position": enemy.position, "health": 0, "kind": enemy.infected_type}
		enemies.erase(enemy)
		enemy.get_parent().get_parent().queue_free()

func emit_noise(origin: Vector3, radius: float) -> void:
	# Retained condition tuning; gunshot radius is never reduced by stealth perks.
	var effective: float = radius * (0.7 if condition_index() == 1 else 1.0) * (1.2 if campaign.minute >= 1080 or campaign.minute < 360 else 1.0)
	for enemy: CharacterBody3D in enemies:
		if is_instance_valid(enemy): enemy.hear_noise(origin, effective)
	if is_instance_valid(ally_runtime):
		for guard: CharacterBody3D in ally_runtime.hostiles:
			if is_instance_valid(guard): guard.hear_noise(origin, effective)

func condition_index() -> int:
	# Calm/wind/agitated rotate every six in-game hours in the continuous shared
	# world. Seed + elapsed time already persist and replicate; no local rerolls.
	return posmod(int(campaign.layout.seed_value) + int(floor(campaign.elapsed_minutes / 360.0)), 3)

func threat_at(position_value: Vector3) -> bool:
	for enemy: CharacterBody3D in enemies:
		if is_instance_valid(enemy) and enemy.active and enemy.position.distance_to(position_value) < 12:
			return true
	return false

func _observe_nearby() -> void:
	for identity: String in survivors:
		var record: Dictionary = campaign.players[identity]
		if record.status != "active": continue
		var knew_hospital: bool = record.session.exploration_rewards.has("poi:hospital")
		record.session.award_exploration(record.map.exploration_cell(record.position), record.map.nearby_poi_ids(record.position))
		if record.connected and not knew_hospital and record.session.exploration_rewards.has("poi:hospital"):
			_queue_milestone_checkpoint("hospital")
		if not record.session.has_map(): continue
		record.map.visit(record.position)
		var region: Dictionary = campaign.layout.region_at(Vector2(record.position.x, record.position.z))
		var activity: int = 0
		for enemy: CharacterBody3D in enemies:
			if enemy.position.distance_to(record.position) < 20: activity += 1
		record.map.observe_region(str(region.id), "%d infectados observados" % activity, campaign.elapsed_minutes)
		# Loot marks belong to the actual looter. Proximity only discovers POIs;
		# another survivor emptying a nearby box must not edit this player's map.

func refresh_stream(force: bool = false) -> void:
	if environment_stream == null: return
	if authoritative and environment_stream.has_method("refresh_many"):
		var points: Array[Vector3] = []
		for record: Dictionary in campaign.players.values(): points.append(record.position)
		var npc_points: Array[Vector3] = []
		if allies != null:
			for record: Dictionary in allies.records.values():
				if record.state != "dead": npc_points.append(record.position)
		environment_stream.refresh_with_allies(points, npc_points, force)
	else:
		environment_stream.refresh(player.position, force)
	var desired: Dictionary = {}
	var origin := Vector2(player.position.x, player.position.z)
	for id: String in campaign.containers:
		var record: Dictionary = campaign.get_personal_container(local_identity, id)
		if record.is_empty(): continue
		if not _near_survivor(record.position, 180): continue
		desired[id] = true
		if not container_nodes.has(id):
			var holder := Node3D.new()
			holder.position = record.position
			holder.set_meta("id", id)
			var wood := _material(Color("#8b7755"))
			_add_box(holder, "Container", Vector3(0, 0.04, 0), Vector3(0.7, 0.08, 0.5), wood)
			_add_box(holder, "Left", Vector3(-0.32, 0.27, 0), Vector3(0.06, 0.46, 0.5), wood)
			_add_box(holder, "Right", Vector3(0.32, 0.27, 0), Vector3(0.06, 0.46, 0.5), wood)
			_add_box(holder, "Front", Vector3(0, 0.27, -0.22), Vector3(0.58, 0.46, 0.06), wood)
			_add_box(holder, "Back", Vector3(0, 0.27, 0.22), Vector3(0.58, 0.46, 0.06), wood)
			var lid := Node3D.new()
			lid.name = "Lid"
			lid.position = Vector3(0, 0.52, 0.25)
			holder.add_child(lid)
			_add_box(lid, "Panel", Vector3(0, 0, -0.25), Vector3(0.72, 0.06, 0.52), wood)
			var contents := Node3D.new()
			contents.name = "Contents"
			holder.add_child(contents)
			var label := Label3D.new()
			label.text = "[F] " + str(record.kind).capitalize()
			label.position.y = 1.0
			label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			label.font_size = 24
			label.pixel_size = 0.007
			label.name = "Prompt"
			holder.add_child(label)
			actors.add_child(holder)
			container_nodes[id] = holder
		_update_container_presentation(container_nodes[id], record)

	for id: String in container_nodes.keys():
		if not desired.has(id):
			container_nodes[id].queue_free()
			container_nodes.erase(id)
	_refresh_shared_props()
	if authoritative: _stream_infected(origin)
	for id: String in weapon_nodes.keys():
		if not _near_survivor(weapon_nodes[id].position, 180):
			weapon_nodes[id].queue_free()
			weapon_nodes.erase(id)
	# All callers, including client snapshots and forced chunk replacement,
	# apply the presentation policy to newly streamed labels immediately.
	_refresh_world_labels()

func _update_container_presentation(holder: Node3D, record: Dictionary) -> void:
	var empty: bool = record.remaining.is_empty()
	holder.set_meta("empty", empty)
	holder.get_node("Lid").rotation_degrees.x = 108.0 if empty else 0.0
	var contents: Node3D = holder.get_node("Contents")
	contents.visible = not empty
	holder.get_node("Prompt").text = "[F] Vazio" if empty else "[F] " + str(record.kind).capitalize()
	var signature: String = JSON.stringify(record.remaining)
	if holder.get_meta("contents_signature", "") == signature: return
	holder.set_meta("contents_signature", signature)
	for child: Node in contents.get_children(): child.free()
	if empty: return
	_add_box(contents, "StoredSupplies", Vector3(0, 0.17, 0), Vector3(0.4, 0.2, 0.28), _material(Color("#525c47")))
	var item_index: int = 0
	for kind: String in ["paper", "pencil", "pen", "map"]:
		if int(record.remaining.get(kind, 0)) <= 0: continue
		var props: GDScript = load("res://codigo/mundo/cartography_props.gd")
		var prop: Node3D = props.create_prop(kind)
		if prop == null: continue
		contents.add_child(prop)
		prop.position = Vector3(0.58 + item_index * 0.13, 0.06, -0.08)
		item_index += 1

func _near_survivor(point: Vector3, radius: float) -> bool:
	if not authoritative:
		return point.distance_to(player.position) <= radius
	for record: Dictionary in campaign.players.values():
		if record.status != "dead" and record.position.distance_to(point) <= radius: return true
	return false

func _refresh_shared_props() -> void:
	if campaign is Object and campaign.has_method("shelter_status"): _refresh_shelter_beds()
	var previous_shelter: Node3D = actors.get_node_or_null("BuiltShelter")
	if previous_shelter != null and (campaign.shelter.is_empty() or previous_shelter.position != campaign.shelter.position):
		previous_shelter.free()
	if not campaign.shelter.is_empty() and not actors.has_node("BuiltShelter"):
		var shelter_node := Node3D.new()
		shelter_node.name = "BuiltShelter"
		shelter_node.position = campaign.shelter.position
		actors.add_child(shelter_node)
		if campaign.shelter.get("legacy", not campaign.shelter.has("building")):
			_add_box(shelter_node, "ShelterFloor", Vector3(0, 0.01, 0), Vector3(5, 0.1, 4), _material(Color("#806b4f")))
		_add_box(shelter_node, "Stash", Vector3(-1.6, 0.45, 0), Vector3(1, 0.9, 0.7), _material(Color("#647351")))
		_add_box(shelter_node, "Workbench", Vector3(1.5, 0.6, 0), Vector3(1.5, 1.2, 0.6), _material(Color("#786654")))
	for id: String in barrier_nodes.keys():
		if not campaign.barricades.has(id):
			barrier_nodes[id].free()
			barrier_nodes.erase(id)
	for id: String in campaign.barricades:
		var record: Dictionary = campaign.barricades[id]
		if barrier_nodes.has(id):
			if barrier_nodes[id].get_meta("entry_state", {}) == record: continue
			barrier_nodes[id].free()
			barrier_nodes.erase(id)
		var holder := Node3D.new()
		holder.position = record.position
		holder.set_meta("entry_state", record.duplicate(true))
		actors.add_child(holder)
		var reinforced: bool = record.get("reinforced", true)
		var tint := Color("#6c513a") if reinforced else Color("#82745c")
		if float(record.health) < 15.0: tint = tint.darkened(0.25)
		var closed: bool = record.closed
		_add_box(holder, "Barricade" if reinforced else "ClosedEntry", Vector3(0, 0.7, 0) if closed else Vector3(1.0, 0.7, 0.9), Vector3(2, 1.4, 0.25), _material(tint), closed)
		barrier_nodes[id] = holder
	for id: String in bag_nodes.keys():
		if not campaign.bags.has(id):
			bag_nodes[id].queue_free()
			bag_nodes.erase(id)
	for id: String in campaign.bags:
		var bag: Dictionary = campaign.bags[id]
		if bag_nodes.has(id):
			_update_bag_cartography(bag_nodes[id], bag.contents)
			continue
		var holder := Node3D.new()
		holder.position = bag.position
		actors.add_child(holder)
		var mesh := SphereMesh.new()
		mesh.radius = 0.3
		mesh.height = 0.4
		_add_mesh(holder, "DeathBag", mesh, Vector3(0, 0.2, 0), _material(Color("#75614d")))
		bag_nodes[id] = holder
		_update_bag_cartography(holder, bag.contents)

func _refresh_shelter_beds() -> void:
	var group: Node3D = actors.get_node_or_null("ShelterBeds")
	if group == null:
		group = Node3D.new()
		group.name = "ShelterBeds"
		actors.add_child(group)
	var desired: Dictionary = {}
	for id: String in campaign.beds:
		if not _near_survivor(campaign.beds[id].position, 180): continue
		desired[id] = true
		var node: Node3D = group.get_node_or_null(NodePath(id))
		if node != null and node.position == campaign.beds[id].position: continue
		if node != null: node.free()
		node = Node3D.new()
		node.name = id
		node.position = campaign.beds[id].position
		group.add_child(node)
		_build_shelter_bed_visual(node)
	for node: Node in group.get_children():
		if not desired.has(str(node.name)): node.free()

func _build_shelter_bed_visual(holder: Node3D) -> void:
	# Locally authored prototype bed; no generated artwork or recipe assumption.
	var wood := _material(Color("#655442"))
	var fabric := _material(Color("#a49a7e"))
	_add_box(holder, "BedFrame", Vector3(0, 0.28, 0), Vector3(1, 0.15, 2), wood)
	_add_box(holder, "Mattress", Vector3(0, 0.43, 0), Vector3(0.94, 0.22, 1.9), fabric)
	_add_box(holder, "Pillow", Vector3(0, 0.59, -0.68), Vector3(0.72, 0.1, 0.38), _material(Color("#c8c2ad")))
	_add_box(holder, "Blanket", Vector3(0, 0.56, 0.3), Vector3(0.95, 0.06, 1.15), _material(Color("#617467")))
	for x: float in [-0.39, 0.39]:
		for z: float in [-0.84, 0.84]:
			_add_box(holder, "BedLeg", Vector3(x, 0.12, z), Vector3(0.12, 0.24, 0.12), wood)

func _update_bag_cartography(holder: Node3D, contents: Dictionary) -> void:
	var offset: int = 0
	for kind: String in ["map", "paper", "pencil", "pen"]:
		var existing: Node3D = holder.get_node_or_null("Cartography_" + kind)
		var present: bool = int(contents.get(kind, 0)) > 0
		if not present:
			if existing != null: existing.free()
			continue
		if existing == null:
			existing = load("res://codigo/mundo/cartography_props.gd").create_prop(kind)
			holder.add_child(existing)
		existing.position = Vector3(0.42 + offset * 0.12, 0.02, 0)
		offset += 1

func _stream_infected(_origin: Vector2) -> void:
	var focus_points: Array[Vector3] = []
	for record: Dictionary in campaign.players.values(): focus_points.append(record.position)
	if allies != null:
		for record: Dictionary in allies.records.values():
			if record.state != "dead": focus_points.append(record.position)
	for enemy: CharacterBody3D in enemies.duplicate():
		var close := false
		for point: Vector3 in focus_points:
			if point.distance_to(enemy.position) < 200: close = true
		if not close:
			infected_state[str(enemy.get_meta("id"))] = {"dead": false, "position": enemy.position, "health": enemy.health, "kind": enemy.infected_type}
			enemies.erase(enemy)
			enemy.get_parent().get_parent().queue_free()
	var count := 0
	for building: Dictionary in campaign.layout.buildings:
		var relevant: bool = _near_survivor(building.position, 160)
		if not relevant:
			for point: Vector3 in focus_points:
				if point.distance_to(building.position) <= 160: relevant = true
		if not relevant: continue
		var id: String = str(building.id) + "_guard"
		var exists := false
		for enemy: CharacterBody3D in enemies:
			if enemy.get_meta("id") == id: exists = true
		if exists or infected_state.get(id, {}).get("dead", false): continue
		var point: Vector3 = infected_state.get(id, {}).get("position", building.entrance + Vector3(7, 0, 7))
		# Only new spawns avoid survivors; persisted threats must survive reload/streaming.
		if not infected_state.has(id) and _near_survivor(point, 18): continue
		var kind: String = "crawler" if building.type == "clinic" else "runner" if building.type == "workshop" and hash(id) % 5 == 0 else "walker"
		if building.id in ["clinic_poi", "industrial_yard"] and abs(hash(str(campaign.layout.seed_value) + id)) % 25 == 0: kind = "special"
		_spawn_enemy_record(id, point, kind, int(infected_state.get(id, {}).get("health", 0)))
		count += 1
		if count >= 16: break
	# Reusable weapons are discrete shared finds, not repaired destroyed instances.
	for building: Dictionary in campaign.layout.buildings:
		if building.type != "workshop" or not _near_survivor(building.position, 100): continue
		var id: String = str(building.id) + "_weapon"
		if weapon_nodes.has(id) or taken_weapons.has(id): continue
		_spawn_weapon_record(id, building.entrance + Vector3(2, 0.2, 0), "firearm" if abs(hash(id)) % 3 == 0 else "melee")

func _spawn_weapon_record(id: String, point: Vector3, kind: String) -> void:
	if weapon_nodes.has(id): return
	var holder := Node3D.new()
	holder.position = point
	holder.set_meta("id", id)
	holder.set_meta("kind", kind)
	_add_box(holder, "WeaponFind", Vector3.ZERO, Vector3(0.65, 0.12, 0.15), _material(Color("#9b8c72")))
	actors.add_child(holder)
	weapon_nodes[id] = holder

func _spawn_enemy_record(id: String, point: Vector3, kind: String, health_value: int = 0) -> void:
	var context := load("res://codigo/sistema/campaign_avatar_context.gd").new() as Node3D
	context.controller = self
	context.enemy_context = true
	context.identity = local_identity
	context.player = player
	context.combat = combat
	var group := Node3D.new()
	group.name = "Actors"
	context.add_child(group)
	var enemy := load("res://codigo/jogador/campaign_actor.gd").new() as CharacterBody3D
	enemy.actor_kind = "infected"
	enemy.is_player = false
	enemy.infected_type = kind
	enemy.position = point
	enemy.set_meta("id", id)
	group.add_child(enemy)
	add_child(context)
	if health_value > 0: enemy.health = health_value
	enemies.append(enemy)

func _show_notice(text: String) -> void:
	notice_text = text
	if hud != null and hud.notice_label != null:
		# An explicit repeated action is new feedback even when its text matches.
		hud._show_notice(text)

func host_private(port: int, code: String) -> void:
	if _startup_choice_pending or _checkpoint_browser_open: return
	if _developer_mode:
		_show_notice("Volte ao modo normal com F2 antes de hospedar.")
		return
	if network.active: return
	network.local_identity = local_identity
	var error: Error = network.host(port, code)
	_show_notice("Sessão privada aberta; copie o convite. Máximo 8 no total." if error == OK else "Erro ao hospedar: " + error_string(error))

func join_private(address: String, port: int, code: String) -> void:
	if _startup_choice_pending or _checkpoint_browser_open: return
	if _developer_mode:
		_show_notice("Volte ao modo normal com F2 antes de entrar na rede.")
		return
	if network.active: return
	var own: Dictionary = saved_credentials.get(address + ":" + str(port), {})
	network.reconnect_token = str(own.get("token", ""))
	var error: Error = network.join(address, port, code, str(own.get("identity", "")))
	if error == OK:
		authoritative = false
		pending_checkpoint = address + ":" + str(port)
		_show_notice("Conectando ao anfitrião…")
	else: _show_notice("Conexão recusada: " + error_string(error))

func copy_invite(address: String) -> void:
	var invitation: String = network.invite(address)
	if not invitation.is_empty():
		DisplayServer.clipboard_set(invitation)
		_show_notice("Convite copiado. Compartilhe apenas com convidados; use rede confiável/VPN.")

func enable_microphone() -> void:
	var error: Error = voice.start_capture()
	_show_notice("Microfone habilitado. Segure [V] proximidade / [B] rádio." if error == OK else "Microfone indisponível: " + error_string(error))

func disconnect_session() -> void:
	if authoritative and automatic_persistence:
		var error: Error = save_campaign(checkpoint_path)
		if error != OK:
			_show_notice("Falha ao salvar; sessão permanece conectada: " + error_string(error))
			return
		_close_checkpoint_saved = true
	var had_transport: bool = network.active
	network.close_session()
	if not had_transport: _session_closed("Sessão encerrada")
	voice.stop_capture()

func _peer_joined(peer: int, identity: String) -> void:
	if not authoritative: return
	if not campaign.players.has(identity) and campaign.players.size() >= 8: return
	var newcomer: bool = not campaign.players.has(identity)
	var record: Dictionary = campaign.add_player(identity)
	if record.is_empty(): return
	# A late arrival is not a second initial solo kit. Reconnecting an existing
	# identity must preserve its actual equipment, including an empty backpack.
	if newcomer:
		for kind: String in record.session.inventory:
			record.session.inventory[kind] = 0
		record.session.weapons = {"melee": {}, "firearm": {}}
	campaign.set_connected(identity, true)
	_spawn_survivors()
	if peer != 1: _queue_coop_checkpoint()

func _peer_left(_peer: int, identity: String) -> void:
	remote_panels.erase(identity)
	remote_commands.erase(identity)
	if authoritative and campaign.players.has(identity):
		campaign.set_connected(identity, false)
		if survivors.has(identity):
			survivors[identity].network_input = {"move": Vector2.ZERO}
			survivors[identity].velocity = Vector3.ZERO
		_queue_coop_checkpoint()

func _identity_ready(identity: String) -> void:
	if authoritative: return
	local_identity = identity
	saved_credentials[pending_checkpoint] = network.get_local_credentials()
	var credentials_error: Error = save_saved_credentials()
	if credentials_error != OK:
		_show_notice("Não foi possível salvar credenciais privadas: " + error_string(credentials_error))
	# Replace the temporary offline protagonist, never merge its knowledge/items.
	var seed_value: int = campaign.layout.seed_value
	campaign.setup(seed_value, campaign.layout.generation_version)
	environment_stream.layout = campaign.layout
	campaign.add_player(local_identity)
	for node: Node in contexts.values(): node.queue_free()
	contexts.clear()
	survivors.clear()
	_spawn_survivors()
	enemy_context.identity = local_identity
	enemy_context.player = player
	enemy_context.combat = combat

func _network_command(peer_id: int, payload: Dictionary) -> void:
	if not authoritative or not network.peers.has(peer_id): return
	_apply_command(str(network.peers[peer_id]), payload)

## A campaign can contain older client reconnect credentials than this device.
## Local credentials win conflicts; checkpoint recovery only fills missing slots.
func _merge_checkpoint_credentials(archived: Dictionary) -> Dictionary:
	var merged: Dictionary = saved_credentials.duplicate(true)
	var endpoints: Array = archived.keys()
	endpoints.sort()
	for endpoint: String in endpoints:
		if merged.size() >= 1024: break
		if not merged.has(endpoint): merged[endpoint] = archived[endpoint].duplicate(true)
	return merged

func _credential_data_valid(data: Variant) -> bool:
	return CampaignIdentity.credential_data_valid(data)

func load_saved_credentials() -> Error:
	if not automatic_persistence: return OK
	if not FileAccess.file_exists(credentials_path): return OK
	var file := FileAccess.open(credentials_path, FileAccess.READ)
	if file == null: return FileAccess.get_open_error()
	if file.get_length() > 1048576:
		file.close()
		return ERR_INVALID_DATA
	var json := JSON.new()
	var parse_error: Error = json.parse(file.get_as_text())
	file.close()
	if parse_error != OK: return parse_error
	var parsed = json.data
	if not parsed is Dictionary or parsed.size() != 2 or parsed.get("version") != 1 or not _credential_data_valid(parsed.get("credentials")): return ERR_INVALID_DATA
	saved_credentials = parsed.credentials.duplicate(true)
	return OK

func save_saved_credentials() -> Error:
	if not automatic_persistence: return OK
	if not _credential_data_valid(saved_credentials): return ERR_INVALID_DATA
	var error: Error = DirAccess.make_dir_recursive_absolute(credentials_path.get_base_dir())
	if error != OK: return error
	return _write_checkpoint(credentials_path, JSON.stringify({"version": 1, "credentials": saved_credentials}, "", true, true))

func _publish_snapshots() -> void:
	for peer_id: int in network.peers:
		if peer_id == 1: continue
		var identity: String = network.peers[peer_id]
		if not campaign.players.has(identity): continue
		var state := CampaignReplication.build_for(campaign, identity, contexts[identity].combat.magazine)
		CampaignReplication.add_entities(state, campaign.players, survivors, enemies, weapon_nodes, taken_weapons)
		state.shelter_context = _shelter_context_for(identity)
		state.allies = allies.to_dict()
		state.ally_owners = campaign.players.keys()
		state.ally_context = _ally_context_for(identity)
		var error: Error = network.send_snapshot(peer_id, state)
		if error != OK: _show_notice("Falha na sincronização: " + error_string(error))

func _snapshot(state: Dictionary) -> void:
	if authoritative: return
	var header := CampaignReplication.read_header(state, local_identity, campaign.GENERATION_VERSION)
	if header.is_empty(): return
	var generation: int = header.generation
	if campaign.layout.seed_value != int(state.get("seed", 0)) or campaign.layout.generation_version != generation or not campaign.players.has(local_identity):
		campaign.setup(int(state.seed), generation)
		for node: Node in contexts.values(): node.queue_free()
		contexts.clear()
		survivors.clear()
		_clear_world_props()
		campaign.add_player(local_identity)
		environment_stream.layout = campaign.layout
		_spawn_survivors()
		enemy_context.identity = local_identity
		enemy_context.player = player
		enemy_context.combat = combat
	var ally_candidate := CampaignReplication.read_allies(state, campaign.layout, local_identity, network.peers.values())
	if ally_candidate == null or not CampaignReplication.apply_model(campaign, local_identity, state, header.map_document):
		return
	var record: Dictionary = local_record()
	_remote_shelter_context = state.get("shelter_context", {}).duplicate(true)
	_remote_ally_context = state.get("ally_context", {}).duplicate(true)
	allies = ally_candidate
	ally_runtime.state = allies
	ally_runtime.refresh()
	session = record.session
	combat.magazine = int(state.magazine)
	player.position = record.position
	player.controlled_locally = false
	sync_actor(local_identity)
	for id: String in contexts:
		if id != local_identity:
			contexts[id].visible = false
			survivors[id].set_physics_process(false)
			survivors[id].collision_layer = 0
	for incoming: Dictionary in state.survivors:
		if incoming.identity == local_identity: continue
		if not campaign.players.has(incoming.identity): campaign.add_player(incoming.identity)
		campaign.players[incoming.identity].position = incoming.position
		campaign.players[incoming.identity].status = incoming.status
		_spawn_survivors()
		contexts[incoming.identity].visible = true
		survivors[incoming.identity].position = incoming.position
		survivors[incoming.identity].collision_layer = 2
		survivors[incoming.identity].set_physics_process(false)
	var existing_infected: Dictionary = {}
	for enemy: CharacterBody3D in enemies: existing_infected[str(enemy.get_meta("id"))] = enemy
	var visible_infected: Dictionary = {}
	for incoming: Dictionary in state.infected:
		var id: String = str(incoming.id)
		visible_infected[id] = true
		if not existing_infected.has(id):
			_spawn_enemy_record(id, incoming.position, str(incoming.kind), int(incoming.health))
			existing_infected[id] = enemies.back()
		CampaignSnapshotCodec.apply_enemy_snapshot(existing_infected[id], incoming)
	for id: String in existing_infected:
		if not visible_infected.has(id):
			var enemy: CharacterBody3D = existing_infected[id]
			enemies.erase(enemy)
			enemy.get_parent().get_parent().queue_free()
	var visible_finds: Dictionary = {}
	for incoming: Dictionary in state.get("weapon_finds", []):
		var id: String = str(incoming.id)
		visible_finds[id] = true
		_spawn_weapon_record(id, incoming.position, str(incoming.kind))
	for id: String in weapon_nodes.keys():
		if not visible_finds.has(id):
			weapon_nodes[id].queue_free()
			weapon_nodes.erase(id)
	refresh_stream()

func _voice_request(peer_id: int, pcm: PackedByteArray, radio: bool) -> void:
	if not authoritative or not network.peers.has(peer_id): return
	var identity: String = network.peers[peer_id]
	if not campaign.authorize_voice(identity, radio, float(pcm.size()) / 48000.0): return
	var audience: Array[int] = []
	for target: int in network.peers:
		if target != peer_id and campaign.can_hear_voice(network.peers[target], identity, radio):
			audience.append(target)
	network.route_voice(peer_id, pcm, radio, audience)

func _voice_playback(peer_id: int, pcm: PackedByteArray, radio: bool) -> void:
	var gain: float = 1.0
	if not radio and network.peers.has(peer_id) and campaign.players.has(network.peers[peer_id]):
		var distance: float = player.position.distance_to(campaign.players[network.peers[peer_id]].position)
		gain = voice.proximity_gain(distance)
	voice.playback(peer_id, pcm, gain)

func _session_closed(reason: String) -> void:
	voice.stop_capture()
	var save_error: Error = OK
	if authoritative:
		for id: String in campaign.players: campaign.set_connected(id, false)
		if automatic_persistence and not _close_checkpoint_saved:
			save_error = save_campaign(checkpoint_path)
			if save_error != OK: _queue_coop_checkpoint()
	else:
		paused = true
	_close_checkpoint_saved = false
	_show_notice(reason + " • sessão encerrada, sem migração." + (" Falha ao salvar: " + error_string(save_error) if save_error != OK else ""))

## Discover a logical primary even when an interruption left only its mirror
## or historical generations. Never mistake a journal for a playable save.
func _latest_campaign_path(directory_path: String) -> String:
	var directory := DirAccess.open(directory_path)
	if directory == null: return ""
	var latest := ""
	var newest: int = -1
	for name_: String in directory.get_files():
		var primary: String = _checkpoint_primary_name(name_)
		if not primary.begins_with("campaign_") or not primary.ends_with("_v3.json"): continue
		var path: String = directory_path.path_join(primary)
		if _read_campaign_metadata(path).archived: continue
		if _is_checkpoint_favorite(name_) and FileAccess.file_exists(path): continue
		var modified: int = FileAccess.get_modified_time(directory_path.path_join(name_))
		if modified > newest or (modified == newest and path > latest):
			latest = path
			newest = modified
	return latest

## Group versions by logical campaign, newest activity first. Metadata is read
## only for the selected entry, not every save in the directory.
func _checkpoint_catalog(directory_path: String) -> Array[String]:
	var directory := DirAccess.open(directory_path)
	var primaries: Dictionary = {}
	var result: Array[String] = []
	if directory == null: return result
	for name_: String in directory.get_files():
		var primary: String = _checkpoint_primary_name(name_)
		if not primary.begins_with("campaign_") or not primary.ends_with("_v3.json"): continue
		var modified: int = FileAccess.get_modified_time(directory_path.path_join(name_))
		primaries[primary] = maxi(int(primaries.get(primary, -1)), modified)
	var names: Array = primaries.keys()
	var ranks: Dictionary = {}
	for name_: String in names:
		var path: String = directory_path.path_join(name_)
		ranks[name_] = 2 if _read_campaign_metadata(path).archived else (0 if FileAccess.file_exists(path + CHECKPOINT_FAVORITE_SUFFIX) else 1)
	names.sort_custom(func(a, b):
		if ranks[a] != ranks[b]: return ranks[a] < ranks[b]
		return primaries[a] > primaries[b] if primaries[a] != primaries[b] else a > b)
	for name_: String in names:
		result.append_array(_startup_checkpoint_candidates(directory_path.path_join(name_)))
	return result

func _campaign_primary_path(path: String) -> String:
	return path.get_base_dir().path_join(_checkpoint_primary_name(path.get_file()))

func _read_campaign_metadata(primary: String) -> Dictionary:
	var defaults := {"version": 1, "name": "", "archived": false}
	var file := FileAccess.open(primary + CHECKPOINT_CATALOG_SUFFIX, FileAccess.READ)
	if file == null: return defaults
	if file.get_length() > 4096:
		file.close()
		return defaults
	var parser := JSON.new()
	var error: Error = parser.parse(file.get_as_text())
	file.close()
	if error != OK or not parser.data is Dictionary: return defaults
	var data: Dictionary = parser.data
	if data.size() != 3 or data.get("version") != 1 or not data.get("name") is String or not data.get("archived") is bool: return defaults
	if not _valid_campaign_name(data.name): return defaults
	return data

func _valid_campaign_name(value: String) -> bool:
	if value.length() > 40: return false
	for character: String in value:
		if character.unicode_at(0) < 32 or character.unicode_at(0) == 127: return false
	return true

func _set_campaign_metadata(path: String, title: String, archived: bool) -> Error:
	var primary: String = _campaign_primary_path(path)
	if not primary.get_file().begins_with("campaign_") or not primary.ends_with("_v3.json"): return ERR_INVALID_PARAMETER
	if not FileAccess.file_exists(path) or not _valid_campaign_name(title): return ERR_INVALID_PARAMETER
	return _write_checkpoint(primary + CHECKPOINT_CATALOG_SUFFIX, JSON.stringify({"version": 1, "name": title.strip_edges(), "archived": archived}))

## One detached protected generation per campaign. No overwrite or rotation.
func _protect_checkpoint(path: String) -> Error:
	var primary: String = _campaign_primary_path(path)
	if not primary.get_file().begins_with("campaign_") or not primary.ends_with("_v3.json"): return ERR_INVALID_PARAMETER
	var target: String = primary + CHECKPOINT_FAVORITE_SUFFIX
	if FileAccess.file_exists(target): return ERR_ALREADY_EXISTS
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null: return FileAccess.get_open_error()
	if file.get_length() > CHECKPOINT_MAX_BYTES:
		file.close()
		return ERR_INVALID_DATA
	var encoded: String = file.get_as_text()
	file.close()
	var parser := JSON.new()
	if parser.parse(encoded) != OK or not parser.data is Dictionary: return ERR_INVALID_DATA
	var document: Dictionary = parser.data
	# Legacy split sidecars cannot be copied safely as a single file.
	if document.get("model") != "campaign_checkpoint" or not _bounded_integer(document.get("version"), 1, 2) or not document.get("campaign") is Dictionary: return ERR_INVALID_DATA
	if document.size() != (5 if int(document.version) == 2 else 4): return ERR_INVALID_DATA
	var candidate = load("res://codigo/sistema/campaign_state.gd").new()
	if candidate.apply_dict(document.campaign) != OK or _validate_private_data(document.get("authority"), candidate) != OK: return ERR_INVALID_DATA
	if int(document.version) == 2:
		var ally_candidate = load("res://codigo/sistema/ally_travel_state.gd").new()
		if not ally_candidate.from_dict(document.get("allies"), candidate.layout, candidate.players.keys()): return ERR_INVALID_DATA
	return _write_checkpoint(target, encoded)

func _checkpoint_version_label(path: String) -> String:
	if _is_checkpoint_favorite(path): return "Protegido"
	if _is_checkpoint_backup(path): return "Backup"
	if _is_checkpoint_history(path): return "Histórico"
	return "Principal"

func _checkpoint_display_name(path: String) -> String:
	var primary: String = _checkpoint_primary_name(path.get_file())
	var metadata: Dictionary = _read_campaign_metadata(_campaign_primary_path(path))
	if not str(metadata.name).is_empty(): return str(metadata.name)
	var stamp: String = primary.substr(9, 19)
	if stamp.length() == 19:
		return stamp.substr(0, 10) + " " + stamp.substr(11).replace("-", ":")
	return primary.trim_suffix("_v3.json")

func _checkpoint_preview(path: String, detailed: bool = false) -> String:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null: return "Arquivo indisponível."
	if file.get_length() > CHECKPOINT_MAX_BYTES:
		file.close()
		return "Arquivo excede o limite de tamanho."
	var parser := JSON.new()
	var error: Error = parser.parse(file.get_as_text())
	file.close()
	if error != OK or not parser.data is Dictionary: return "Arquivo ilegível ou corrompido."
	var data: Dictionary = parser.data
	var model = data.get("campaign") if data.get("model") == "campaign_checkpoint" else data
	if not model is Dictionary or model.get("model") != "campaign_state": return "Formato não reconhecido."
	var players = model.get("players")
	var elapsed = model.get("elapsed_minutes")
	var shelter = model.get("shelter")
	var ended = model.get("ended")
	if not players is Dictionary or players.size() < 1 or players.size() > 8 or not (elapsed is float or elapsed is int) or not is_finite(float(elapsed)) or elapsed < 0 or not shelter is Dictionary or not ended is bool:
		return "Resumo inválido; a carga será recusada se o estado não for válido."
	if detailed: return _checkpoint_statistics(model)
	var active: int = 0
	for record in players.values():
		if record is Dictionary and record.get("status") == "active": active += 1
	var hours: float = float(elapsed) / 60.0
	var modified: String = Time.get_datetime_string_from_unix_time(FileAccess.get_modified_time(path)).replace("T", " ")
	return "%s • %s\n%s • Equipe: %d/%d ativos • %.1f h no jogo\n%s • %s\nAlterado: %s UTC\nResumo informativo; validação completa ao carregar." % [_checkpoint_version_label(path), _checkpoint_display_name(path), "Solo" if players.size() == 1 else "Cooperativa", active, players.size(), hours, "Abrigo ativo" if not shelter.is_empty() else "Sem abrigo", "Encerrada" if ended else "Em andamento", modified]

## Reconstruct only the selected saved campaign, never the live world. Model
## validation and migration keep these statistics meaningful for legacy saves.
## The private authority and ally envelope are still validated at actual load.
func _checkpoint_statistics(model: Dictionary) -> String:
	var candidate = load("res://codigo/sistema/campaign_state.gd").new()
	if candidate.apply_dict(model) != OK or candidate.players.is_empty():
		return "Estatísticas indisponíveis: estado da campanha inválido."
	var lines: Array[String] = []
	var records: Array = candidate.players.values()
	records.sort_custom(func(a, b): return int(a.return_index) < int(b.return_index))
	var counts := {"active": 0, "downed": 0, "waiting": 0, "dead": 0}
	var cells: Dictionary = {}
	var pois: Dictionary = {}
	var conditions := {"active": "Ativo", "downed": "Caído", "waiting": "Aguardando retorno", "dead": "Morto"}
	for record: Dictionary in records:
		counts[record.status] += 1
		for receipt: String in record.session.exploration_rewards:
			if receipt.begins_with("cell:"): cells[receipt] = true
			elif receipt.begins_with("poi:"): pois[receipt] = true
	lines.append("PROGRESSO DA CAMPANHA")
	lines.append("Tempo no mundo: %.1f h (%.1f dias de jogo)" % [candidate.elapsed_minutes / 60.0, candidate.elapsed_minutes / 1440.0])
	lines.append("Ativos: %d | Caídos: %d | Aguardando: %d | Mortos: %d" % [counts.active, counts.downed, counts.waiting, counts.dead])
	lines.append("Exploração da equipe (registros distintos): %d setores · %d pontos de interesse." % [cells.size(), pois.size()])
	lines.append("ABRIGO E INFRAESTRUTURA")
	if candidate.shelter.is_empty():
		lines.append("Sem abrigo ativo.")
	else:
		var owner = records[0].session
		lines.append("Abrigo ativo | Depósito: nível %d · %d/%d itens" % [int(candidate.shelter.storage_level) + 1, owner.stash_count(), owner.stash_capacity()])
	var reinforced: int = 0
	for entry: Dictionary in candidate.barricades.values():
		if entry.get("reinforced", true): reinforced += 1
	lines.append("No mundo: %d camas colocadas · %d entradas reforçadas" % [candidate.beds.size(), reinforced])
	for record: Dictionary in records:
		var survivor = record.session
		var personal_cells: int = 0
		var personal_pois: int = 0
		for receipt: String in survivor.exploration_rewards:
			if receipt.begins_with("cell:"): personal_cells += 1
			elif receipt.begins_with("poi:"): personal_pois += 1
		lines.append("")
		lines.append("SOBREVIVENTE %d — %s" % [int(record.return_index) + 1, conditions[record.status]])
		lines.append("Saúde %.0f%% · Saciedade %.0f%% · Hidratação %.0f%%" % [survivor.health, survivor.hunger, survivor.thirst])
		lines.append("Vigor %.0f%% · Infecção %.1f%%" % [survivor.stamina, survivor.infection])
		lines.append("XP disponível: %d · Habilidades: %d/%d" % [survivor.xp, survivor.skills.size(), survivor.SKILLS.size()])
		lines.append("Exploração registrada: %d setores · %d pontos de interesse" % [personal_cells, personal_pois])
		lines.append("Mochila: %d/%d itens" % [survivor.bag_count(), survivor.capacity])
	lines.append("")
	lines.append("Dados desta versão salva. Exploração conta registros existentes, inclusive sem mapa; saves antigos podem ter registros incompletos. A carga ainda valida o documento completo.")
	return "\n".join(lines)

func _open_checkpoint_browser(from_startup: bool = false) -> void:
	if _checkpoint_browser_open or not authoritative or network.active or _developer_mode: return
	if campaign.ended or session.permadead:
		_show_notice("Campanha encerrada. Inicie outra com N antes de carregar.")
		return
	if _startup_choice_pending and not from_startup: return
	if from_startup and not _startup_choice_pending: return
	_checkpoint_browser_from_startup = from_startup
	_checkpoint_browser_open = true
	if from_startup: resume_dialog.hide()
	if checkpoint_browser == null:
		checkpoint_browser = ConfirmationDialog.new()
		checkpoint_browser.title = "Campanhas salvas"
		checkpoint_browser.ok_button_text = "Carregar selecionado"
		checkpoint_browser.cancel_button_text = "Voltar"
		checkpoint_browser.dialog_hide_on_ok = false
		checkpoint_browser.add_button("Arquivos JSON…", true, "files")
		checkpoint_stats_button = checkpoint_browser.add_button("Estatísticas", true, "stats")
		checkpoint_browser.custom_action.connect(_checkpoint_browser_action)
		checkpoint_browser.confirmed.connect(_confirm_checkpoint_browser)
		checkpoint_browser.canceled.connect(_close_checkpoint_browser)
		var content := VBoxContainer.new()
		content.custom_minimum_size = Vector2(540, 245)
		checkpoint_browser.add_child(content)
		var intro := Label.new()
		intro.text = "Selecione uma campanha ou versão. Carregar substitui o estado em memória."
		intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		content.add_child(intro)
		checkpoint_list = ItemList.new()
		checkpoint_list.custom_minimum_size = Vector2(530, 115)
		checkpoint_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
		checkpoint_list.item_selected.connect(_checkpoint_browser_selected)
		content.add_child(checkpoint_list)
		checkpoint_details_scroll = ScrollContainer.new()
		checkpoint_details_scroll.custom_minimum_size = Vector2(530, 90)
		checkpoint_details_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		checkpoint_details_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
		content.add_child(checkpoint_details_scroll)
		checkpoint_details = Label.new()
		checkpoint_details.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		checkpoint_details.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		checkpoint_details_scroll.add_child(checkpoint_details)
		var actions := HBoxContainer.new()
		content.add_child(actions)
		checkpoint_name_edit = LineEdit.new()
		checkpoint_name_edit.placeholder_text = "Nome da campanha"
		checkpoint_name_edit.max_length = 40
		checkpoint_name_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		actions.add_child(checkpoint_name_edit)
		var rename_button := Button.new()
		rename_button.text = "Nomear"
		rename_button.pressed.connect(_rename_checkpoint_campaign)
		actions.add_child(rename_button)
		checkpoint_archive_toggle = Button.new()
		checkpoint_archive_toggle.text = "Arquivar"
		checkpoint_archive_toggle.pressed.connect(_toggle_checkpoint_archive)
		actions.add_child(checkpoint_archive_toggle)
		checkpoint_favorite_button = Button.new()
		checkpoint_favorite_button.text = "Proteger"
		checkpoint_favorite_button.pressed.connect(_favorite_checkpoint_selected)
		actions.add_child(checkpoint_favorite_button)
		hud.add_child(checkpoint_browser)
	_refresh_checkpoint_browser()
	checkpoint_browser.popup_centered(Vector2i(590, 340))

func _refresh_checkpoint_browser(preferred: String = "") -> void:
	_checkpoint_browser_paths = _checkpoint_catalog(resume_directory)
	checkpoint_list.clear()
	for path: String in _checkpoint_browser_paths:
		var version: String = _checkpoint_version_label(path)
		if _is_checkpoint_history(path):
			var token: String = path.get_file().substr(path.get_file().rfind(CHECKPOINT_HISTORY_MARKER) + CHECKPOINT_HISTORY_MARKER.length())
			version += " " + Time.get_datetime_string_from_unix_time(int(token.left(20)) / 1000).substr(11, 8)
		var primary: String = _campaign_primary_path(path)
		var prefix: String = "[Arquivo] " if _read_campaign_metadata(primary).archived else ("★ " if FileAccess.file_exists(primary + CHECKPOINT_FAVORITE_SUFFIX) else "")
		checkpoint_list.add_item("%s%s  |  %s  |  %s" % [prefix, _checkpoint_display_name(path), version, _checkpoint_primary_name(path.get_file()).substr(29, 8)])
	checkpoint_browser.get_ok_button().disabled = _checkpoint_browser_paths.is_empty()
	checkpoint_details.text = "Nenhuma campanha encontrada. Use Arquivos JSON para localizar outro checkpoint."
	checkpoint_archive_toggle.disabled = _checkpoint_browser_paths.is_empty()
	checkpoint_favorite_button.disabled = _checkpoint_browser_paths.is_empty()
	checkpoint_name_edit.editable = not _checkpoint_browser_paths.is_empty()
	checkpoint_stats_button.disabled = _checkpoint_browser_paths.is_empty()
	_checkpoint_stats_expanded = false
	checkpoint_stats_button.text = "Estatísticas"
	if not _checkpoint_browser_paths.is_empty():
		var index: int = maxi(0, _checkpoint_browser_paths.find(preferred))
		checkpoint_list.select(index)
		_checkpoint_browser_selected(index)

func _checkpoint_browser_selected(index: int) -> void:
	if index < 0 or index >= _checkpoint_browser_paths.size(): return
	var path: String = _checkpoint_browser_paths[index]
	var primary: String = _campaign_primary_path(path)
	var metadata: Dictionary = _read_campaign_metadata(primary)
	_checkpoint_stats_expanded = false
	checkpoint_stats_button.text = "Estatísticas"
	checkpoint_details_scroll.scroll_vertical = 0
	checkpoint_details.text = _checkpoint_preview(path)
	checkpoint_name_edit.text = metadata.name
	checkpoint_archive_toggle.text = "Restaurar" if metadata.archived else "Arquivar"
	checkpoint_favorite_button.disabled = FileAccess.file_exists(primary + CHECKPOINT_FAVORITE_SUFFIX)

func _selected_checkpoint_path() -> String:
	var selected: PackedInt32Array = checkpoint_list.get_selected_items()
	if selected.is_empty() or selected[0] >= _checkpoint_browser_paths.size(): return ""
	return _checkpoint_browser_paths[selected[0]]

func _rename_checkpoint_campaign() -> void:
	var path: String = _selected_checkpoint_path()
	if path.is_empty(): return
	var error: Error = _set_campaign_metadata(path, checkpoint_name_edit.text, _read_campaign_metadata(_campaign_primary_path(path)).archived)
	if error == OK: _refresh_checkpoint_browser(path)
	else: checkpoint_details.text = "Não foi possível nomear: " + error_string(error)

func _toggle_checkpoint_archive() -> void:
	var path: String = _selected_checkpoint_path()
	if path.is_empty(): return
	var metadata: Dictionary = _read_campaign_metadata(_campaign_primary_path(path))
	var error: Error = _set_campaign_metadata(path, metadata.name, not metadata.archived)
	if error == OK: _refresh_checkpoint_browser(path)
	else: checkpoint_details.text = "Não foi possível organizar: " + error_string(error)

func _favorite_checkpoint_selected() -> void:
	var path: String = _selected_checkpoint_path()
	if path.is_empty(): return
	var error: Error = _protect_checkpoint(path)
	if error == OK: _refresh_checkpoint_browser(_campaign_primary_path(path) + CHECKPOINT_FAVORITE_SUFFIX)
	else: checkpoint_details.text = "Não foi possível proteger: " + error_string(error)

func _close_checkpoint_browser() -> void:
	_checkpoint_browser_open = false
	checkpoint_browser.hide()
	if _checkpoint_browser_from_startup and _startup_choice_pending:
		resume_dialog.popup_centered.call_deferred(Vector2i(465, 180))
	_checkpoint_browser_from_startup = false

func _checkpoint_browser_action(action: StringName) -> void:
	if not _checkpoint_browser_open: return
	if action == "stats":
		var path: String = _selected_checkpoint_path()
		if path.is_empty(): return
		_checkpoint_stats_expanded = not _checkpoint_stats_expanded
		checkpoint_stats_button.text = "Resumo" if _checkpoint_stats_expanded else "Estatísticas"
		checkpoint_details.text = _checkpoint_preview(path, _checkpoint_stats_expanded)
		checkpoint_details_scroll.scroll_vertical = 0
		return
	if action != "files": return
	checkpoint_browser.hide()
	load_dialog.popup_centered.call_deferred(Vector2i(600, 320))

func _checkpoint_file_canceled() -> void:
	if _checkpoint_browser_open:
		checkpoint_browser.popup_centered.call_deferred(Vector2i(590, 340))

func _checkpoint_file_selected(path: String) -> void:
	if not _checkpoint_browser_open: return
	_load_from_checkpoint_browser(path)
	if _checkpoint_browser_open:
		checkpoint_browser.popup_centered.call_deferred(Vector2i(590, 340))

func _confirm_checkpoint_browser() -> void:
	if not _checkpoint_browser_open: return
	var selected: PackedInt32Array = checkpoint_list.get_selected_items()
	if selected.is_empty(): return
	var index: int = selected[0]
	if index < 0 or index >= _checkpoint_browser_paths.size(): return
	_load_from_checkpoint_browser(_checkpoint_browser_paths[index])

func _load_from_checkpoint_browser(path: String) -> void:
	var was_pending: bool = _startup_choice_pending
	_startup_choice_pending = false
	var error: Error = _load_selected(path)
	if error == OK:
		_startup_resume_path = ""
		_startup_recovery_queue.clear()
		_close_checkpoint_browser()
	else:
		_startup_choice_pending = was_pending
		checkpoint_details.text = "Não foi possível carregar: " + error_string(error) + ". Selecione outra versão ou volte."

func _checkpoint_primary_name(name_: String) -> String:
	if _is_checkpoint_favorite(name_): return name_.left(name_.length() - CHECKPOINT_FAVORITE_SUFFIX.length())
	if _is_checkpoint_backup(name_): return name_.trim_suffix(CHECKPOINT_BACKUP_SUFFIX)
	if _is_checkpoint_history(name_): return name_.left(name_.rfind(CHECKPOINT_HISTORY_MARKER))
	return name_

func _checkpoint_matches_intent(path: String, intent: Dictionary) -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null: return false
	var matches_size: bool = file.get_length() == int(intent.bytes)
	file.close()
	return matches_size and FileAccess.get_sha256(path) == intent.sha256

## The intent only identifies the attempted generation; it cannot authorize
## loading. The ordinary detached campaign validation still applies.
func _read_checkpoint_intent(path: String) -> Dictionary:
	var file := FileAccess.open(path + CHECKPOINT_PENDING_SUFFIX, FileAccess.READ)
	if file == null: return {}
	if file.get_length() > 1024:
		file.close()
		return {}
	var json := JSON.new()
	var parse_error: Error = json.parse(file.get_as_text())
	file.close()
	if parse_error != OK: return {}
	var parsed = json.data
	if not parsed is Dictionary or parsed.size() != 3 or parsed.get("version") != 1: return {}
	var bytes = parsed.get("bytes")
	if not (bytes is int or bytes is float) or bytes <= 0 or bytes > CHECKPOINT_MAX_BYTES or floor(float(bytes)) != float(bytes): return {}
	var digest = parsed.get("sha256")
	if not digest is String or digest.length() != 64: return {}
	for digit: String in digest:
		if not "0123456789abcdef".contains(digit): return {}
	return parsed

func _startup_checkpoint_candidates(primary: String) -> Array[String]:
	var candidates: Array[String] = []
	var backup: String = primary + CHECKPOINT_BACKUP_SUFFIX
	var intent: Dictionary = _read_checkpoint_intent(primary)
	# A verified mirror of an interrupted newer generation takes precedence
	# over an older primary. Selection still requires explicit confirmation.
	if not intent.is_empty() and not _checkpoint_matches_intent(primary, intent) and _checkpoint_matches_intent(backup, intent):
		candidates.append(backup)
	if FileAccess.file_exists(primary): candidates.append(primary)
	if FileAccess.file_exists(backup) and not candidates.has(backup): candidates.append(backup)
	var history: Array[String] = _checkpoint_history_paths(primary)
	history.reverse()
	candidates.append_array(history)
	if FileAccess.file_exists(primary + CHECKPOINT_FAVORITE_SUFFIX): candidates.append(primary + CHECKPOINT_FAVORITE_SUFFIX)
	return candidates

func _offer_startup_resume() -> void:
	var primary: String = _latest_campaign_path(resume_directory)
	if primary.is_empty(): return
	_startup_recovery_queue = _startup_checkpoint_candidates(primary)
	if _startup_recovery_queue.is_empty(): return
	_startup_resume_path = _startup_recovery_queue.pop_front()
	_startup_choice_pending = true
	resume_dialog = ConfirmationDialog.new()
	resume_dialog.title = "Continuar campanha"
	resume_dialog.dialog_text = "Existe uma campanha salva neste dispositivo.\nDeseja retomar o último checkpoint ou iniciar outra campanha?\nOs saves anteriores serão preservados."
	resume_dialog.ok_button_text = "Continuar"
	if _is_checkpoint_recovery(_startup_resume_path):
		resume_dialog.dialog_text = "O checkpoint principal está ausente ou uma gravação pode ter sido interrompida.\nDeseja recuperar uma cópia disponível? Os arquivos originais serão preservados."
		resume_dialog.ok_button_text = "Recuperar"
	resume_dialog.cancel_button_text = "Nova campanha"
	resume_dialog.add_button("Escolher campanha", true, "catalog")
	resume_dialog.custom_action.connect(_startup_dialog_action)
	resume_dialog.confirmed.connect(_resume_startup_campaign)
	resume_dialog.canceled.connect(_decline_startup_resume)
	hud.add_child(resume_dialog)
	resume_dialog.popup_centered(Vector2i(465, 180))

func _startup_dialog_action(action: StringName) -> void:
	if action == "catalog": _open_checkpoint_browser(true)

func _resume_startup_campaign() -> void:
	if not _startup_choice_pending: return
	var path: String = _startup_resume_path
	_startup_choice_pending = false
	_startup_resume_path = ""
	var error: Error = _load_selected(path)
	if error == OK:
		_startup_recovery_queue.clear()
		return
	_startup_resume_path = path
	_startup_choice_pending = true
	if error in [ERR_PARSE_ERROR, ERR_INVALID_DATA, ERR_FILE_NOT_FOUND, ERR_FILE_CANT_OPEN, ERR_CANT_OPEN] and not _startup_recovery_queue.is_empty():
		_startup_resume_path = _startup_recovery_queue.pop_front()
		resume_dialog.dialog_text = "Não foi possível retomar a cópia anterior: " + error_string(error) + ".\nDeseja tentar a próxima cópia disponível? Ela pode conter progresso anterior."
		resume_dialog.ok_button_text = "Tentar outra cópia"
	else:
		resume_dialog.dialog_text = "Não foi possível retomar: " + error_string(error) + ".\nTente novamente ou escolha Nova campanha.\nOs arquivos anteriores permanecem disponíveis em F9."
		resume_dialog.ok_button_text = "Tentar novamente"
	resume_dialog.popup_centered.call_deferred(Vector2i(465, 180))

func _decline_startup_resume() -> void:
	if not _startup_choice_pending: return
	_startup_choice_pending = false
	_startup_resume_path = ""
	_startup_recovery_queue.clear()
	_show_notice("Nova campanha iniciada. Saves anteriores disponíveis em F9.")

## Independent runs must never share a target even if created in the same second.
func _new_checkpoint_path(identity: String) -> String:
	return "user://campaign_%s_%s_v3.json" % [Time.get_datetime_string_from_system().replace(":", "-"), identity]

## Do not discard a terminal authoritative campaign until its final save succeeds.
func _prepare_new_campaign() -> bool:
	if not campaign.ended or network.active: return false
	if _developer_mode:
		_show_notice("Volte ao modo normal com F2 antes de iniciar outra campanha.")
		return false
	if authoritative and automatic_persistence:
		var error: Error = save_campaign(checkpoint_path)
		if error != OK:
			_show_notice("Falha ao salvar a campanha encerrada: " + error_string(error) + ". Tente N novamente.")
			return false
	return true

## Safe checkpoints use the host-owned state of every connected survivor.
func _autosave_safe() -> bool:
	for identity: String in campaign.players:
		var record: Dictionary = campaign.players[identity]
		if not record.connected: continue
		if record.status == "downed" or not str(record.revive_target).is_empty(): return false
		if record.status != "active": continue
		if not contexts.has(identity) or threat_at(record.position): return false
		if contexts[identity].combat.provisions_blocked(): return false
	return true

## Roster changes and confirmed progression events share one priority queue.
## Milestones already represented by the model need no new save schema.
func _queue_coop_checkpoint() -> void:
	_queue_priority_checkpoint("coop")

func _queue_milestone_checkpoint(reason: String) -> void:
	if MILESTONE_LABELS.has(reason): _queue_priority_checkpoint(reason)

func _queue_priority_checkpoint(reason: String) -> void:
	if not authoritative or not automatic_persistence or _developer_mode or _startup_choice_pending: return
	_pending_checkpoint_reasons[reason] = true
	if _coop_checkpoint_remaining < 0.0:
		_coop_checkpoint_remaining = COOP_CHECKPOINT_DELAY

func _priority_checkpoint_label() -> String:
	var labels: Array[String] = []
	for reason: String in MILESTONE_LABELS:
		if _pending_checkpoint_reasons.has(reason): labels.append(MILESTONE_LABELS[reason])
	if labels.is_empty(): return "progresso cooperativo"
	if _pending_checkpoint_reasons.has("coop"): labels.append("equipe")
	return "marcos: " + ", ".join(labels)

func _tick_coop_checkpoint(delta: float) -> void:
	if _coop_checkpoint_remaining < 0.0: return
	if not authoritative or not automatic_persistence or _developer_mode or _startup_choice_pending or _checkpoint_browser_open: return
	if not is_finite(delta) or delta <= 0.0: return
	_coop_checkpoint_remaining = maxf(0.0, _coop_checkpoint_remaining - delta)
	if _coop_checkpoint_remaining > 0.0: return
	var label: String = _priority_checkpoint_label()
	var error: Error = save_campaign(checkpoint_path)
	if error != OK:
		_coop_checkpoint_remaining = AUTOSAVE_RETRY_INTERVAL
		_show_notice("Falha ao salvar " + label + ": " + error_string(error) + ". Nova tentativa automática.")
	else:
		_coop_checkpoint_remaining = -1.0
		_pending_checkpoint_reasons.clear()
		_show_notice(_checkpoint_success_notice("Checkpoint salvo — " + label + "."))

func _tick_autosave(delta: float) -> void:
	if _startup_choice_pending or not automatic_persistence or _developer_mode or not authoritative or campaign == null: return
	if not is_finite(delta) or delta <= 0.0: return
	if campaign.ended:
		if _autosave_terminal_saved: return
	elif simulation_paused(): return
	_autosave_remaining = maxf(0.0, _autosave_remaining - delta)
	if _autosave_remaining > 0.0: return
	if not campaign.ended and not _autosave_safe():
		_autosave_remaining = AUTOSAVE_UNSAFE_RECHECK
		return
	var error: Error = save_campaign(checkpoint_path)
	if error != OK:
		_autosave_remaining = AUTOSAVE_RETRY_INTERVAL
		_show_notice("Falha no salvamento automático: " + error_string(error) + ". Tentaremos novamente; F5 para salvar manualmente.")
	else:
		_show_notice(_checkpoint_success_notice("Campanha encerrada salva." if campaign.ended else "Salvamento automático concluído."))

func save_campaign(path: String) -> Error:
	_checkpoint_history_error = OK
	if _startup_choice_pending or _developer_mode: return ERR_UNAUTHORIZED
	if not authoritative: return ERR_UNAUTHORIZED
	var magazines: Dictionary = {}
	for id: String in campaign.players:
		if not contexts.has(id): return ERR_INVALID_DATA
		magazines[id] = contexts[id].combat.magazine
	# This versioned private sidecar is never published to connected clients.
	var sidecar: Dictionary = {"version": 1, "identity": local_identity, "registry": network.export_identity_registry(), "infected": _encode_enemy_state(), "credentials": saved_credentials, "taken_weapons": taken_weapons, "magazines": magazines}
	var document: Dictionary = {"model": "campaign_checkpoint", "version": 2, "campaign": campaign.to_dict(), "authority": sidecar, "allies": allies.to_dict()}
	var candidate = load("res://codigo/sistema/campaign_state.gd").new()
	if candidate.apply_dict(document.campaign) != OK or _validate_private_data(sidecar, candidate) != OK: return ERR_INVALID_DATA
	var ally_candidate = load("res://codigo/sistema/ally_travel_state.gd").new()
	if not ally_candidate.from_dict(document.allies, candidate.layout, candidate.players.keys()): return ERR_INVALID_DATA
	var encoded: String = JSON.stringify(document, "", true, true)
	var error: Error = _write_checkpoint_pair(path, encoded)
	if error == OK:
		_checkpoint_history_error = _archive_checkpoint(path, encoded)
		if _checkpoint_history_error != OK:
			push_warning("Checkpoint saved; history unavailable: " + error_string(_checkpoint_history_error))
		if path == checkpoint_path:
			_coop_checkpoint_remaining = -1.0
			_pending_checkpoint_reasons.clear()
			_autosave_remaining = AUTOSAVE_INTERVAL
			_autosave_terminal_saved = campaign.ended
	return error

## Publish a verified, self-contained recovery copy before replacing the primary.
## If the primary write fails, the recovery copy still contains the attempted
## generation. The caller receives the failure; no automatic rollback occurs.
func _write_checkpoint_pair(path: String, encoded: String) -> Error:
	if path.is_empty() or _is_checkpoint_recovery(path) or path.ends_with(CHECKPOINT_PENDING_SUFFIX) or path.to_lower().ends_with(CHECKPOINT_CATALOG_SUFFIX): return ERR_INVALID_PARAMETER
	var bytes: int = encoded.to_utf8_buffer().size()
	if DirAccess.dir_exists_absolute(path) or bytes > CHECKPOINT_MAX_BYTES: return ERR_FILE_CANT_WRITE
	# Persist a small intent first. A crash between mirror and primary publication
	# can then be recognized without guessing from filesystem timestamps.
	var intent: Dictionary = {"version": 1, "bytes": bytes, "sha256": encoded.sha256_text()}
	var pending: String = path + CHECKPOINT_PENDING_SUFFIX
	var error: Error = _write_checkpoint(pending, JSON.stringify(intent))
	if error != OK: return error
	error = _write_checkpoint(path + CHECKPOINT_BACKUP_SUFFIX, encoded)
	if error != OK: return error
	error = _write_checkpoint(path, encoded)
	if error != OK: return error
	var cleanup: Error = DirAccess.remove_absolute(pending)
	if cleanup != OK: push_warning("Checkpoint published; pending intent cleanup failed: " + error_string(cleanup))
	return OK

func _is_checkpoint_backup(path: String) -> bool:
	return path.to_lower().ends_with(CHECKPOINT_BACKUP_SUFFIX)

## History names are scoped to the exact primary filename and a fixed token.
func _is_checkpoint_history(path: String) -> bool:
	var name_: String = path.get_file()
	var index: int = name_.rfind(CHECKPOINT_HISTORY_MARKER)
	if index < 0 or not name_.ends_with(".json"): return false
	var token: String = name_.substr(index + CHECKPOINT_HISTORY_MARKER.length()).trim_suffix(".json")
	if token.length() != 37 or token.substr(20, 1) != "-": return false
	if not token.begins_with("00000"): return false
	for digit: String in token.left(20):
		if not "0123456789".contains(digit): return false
	for digit: String in token.right(16):
		if not "0123456789abcdef".contains(digit): return false
	return true

func _is_checkpoint_favorite(path: String) -> bool:
	return path.to_lower().ends_with(CHECKPOINT_FAVORITE_SUFFIX)

func _is_checkpoint_recovery(path: String) -> bool:
	return _is_checkpoint_backup(path) or _is_checkpoint_history(path) or _is_checkpoint_favorite(path)

func _checkpoint_history_paths(path: String) -> Array[String]:
	var result: Array[String] = []
	var directory := DirAccess.open(path.get_base_dir())
	if directory == null: return result
	var prefix: String = path.get_file() + CHECKPOINT_HISTORY_MARKER
	for name_: String in directory.get_files():
		if name_.begins_with(prefix) and _is_checkpoint_history(name_) and name_.length() == prefix.length() + 42:
			result.append(path.get_base_dir().path_join(name_))
	result.sort()
	return result

## Each history entry is a complete validated generation, never a delta.
## Do not prune until a new archive is written and read back successfully.
func _archive_checkpoint(path: String, encoded: String) -> Error:
	if path.is_empty() or _is_checkpoint_recovery(path): return ERR_INVALID_PARAMETER
	var history: Array[String] = _checkpoint_history_paths(path)
	# If an earlier retention cleanup failed, do not grow the archive further
	# until the already-published excess entries can be removed.
	while history.size() > CHECKPOINT_HISTORY_LIMIT:
		var cleanup_error: Error = DirAccess.remove_absolute(history.pop_front())
		if cleanup_error != OK: return cleanup_error
	var latest: String = history.back() if not history.is_empty() else ""
	if not latest.is_empty():
		var file := FileAccess.open(latest, FileAccess.READ)
		if file != null:
			var duplicate: bool = file.get_length() <= CHECKPOINT_MAX_BYTES and file.get_as_text() == encoded
			file.close()
			if duplicate: return OK
	var timestamp: int = int(Time.get_unix_time_from_system() * 1000.0)
	# Preserve ordering even when the system clock moves backwards.
	if not latest.is_empty():
		var token: String = latest.get_file().substr(path.get_file().length() + CHECKPOINT_HISTORY_MARKER.length())
		timestamp = maxi(timestamp, int(token.left(20)) + 1)
	var archive: String = path + CHECKPOINT_HISTORY_MARKER + "%020d-%s.json" % [timestamp, Crypto.new().generate_random_bytes(8).hex_encode()]
	var error: Error = _write_checkpoint(archive, encoded)
	if error != OK: return error
	history.append(archive)
	history.sort()
	while history.size() > CHECKPOINT_HISTORY_LIMIT:
		error = DirAccess.remove_absolute(history.pop_front())
		if error != OK: return error
	return OK

func _checkpoint_success_notice(message: String) -> String:
	if _checkpoint_history_error != OK:
		return message + " Histórico indisponível: " + error_string(_checkpoint_history_error)
	return message

func _write_checkpoint(path: String, encoded: String) -> Error:
	if path.is_empty(): return ERR_INVALID_PARAMETER
	if encoded.to_utf8_buffer().size() > CHECKPOINT_MAX_BYTES or DirAccess.dir_exists_absolute(path): return ERR_FILE_CANT_WRITE
	# One same-directory engine save-and-swap publishes both halves together.
	# Do not rename over an existing target: Windows removes that target first.
	OS.set_use_file_access_save_and_swap(true)
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null: return FileAccess.get_open_error()
	file.store_string(encoded)
	file.flush()
	var error: Error = file.get_error()
	file.close()
	if error != OK: return error
	var written := FileAccess.open(path, FileAccess.READ)
	if written == null: return FileAccess.get_open_error()
	var exact: String = written.get_as_text()
	written.close()
	return OK if exact == encoded else ERR_FILE_CANT_WRITE

func _encode_enemy_state() -> Dictionary:
	var data: Dictionary = infected_state.duplicate(true)
	for enemy: CharacterBody3D in enemies:
		data[str(enemy.get_meta("id"))] = {"dead": false, "position": [enemy.position.x, enemy.position.y, enemy.position.z], "health": enemy.health, "kind": enemy.infected_type}
	for id: String in data:
		if data[id].position is Vector3:
			var point: Vector3 = data[id].position
			data[id].position = [point.x, point.y, point.z]
	return data

func _clear_world_props() -> void:
	# Presentation is separate from the survivor contexts. Remove even unindexed
	# props (notably BuiltShelter) before rebuilding from the replacement campaign.
	for item: Node in actors.get_children(): item.free()
	container_nodes.clear()
	weapon_nodes.clear()
	barrier_nodes.clear()
	bag_nodes.clear()

func _bounded_integer(value: Variant, minimum: int, maximum: int) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= minimum and value <= maximum and float(value) == floor(float(value))

func _saved_point_valid(value: Variant, layout) -> bool:
	if not value is Array or value.size() != 3: return false
	for component in value:
		if not (component is int or component is float) or not is_finite(float(component)): return false
	return layout.bounds.has_point(Vector2(value[0], value[2])) and float(value[1]) >= -128.0 and float(value[1]) <= 512.0

func _validate_private_data(data: Variant, candidate) -> Error:
	if not data is Dictionary: return ERR_INVALID_DATA
	var versioned: bool = data.has("version")
	var fields: Array[String] = ["identity", "registry", "infected", "credentials", "taken_weapons"]
	if versioned:
		fields.append_array(["version", "magazines"])
		if not _bounded_integer(data.version, 1, 1): return ERR_INVALID_DATA
	if data.size() != fields.size(): return ERR_INVALID_DATA
	for field: String in fields:
		if not data.has(field): return ERR_INVALID_DATA
	var validator = load("res://codigo/sistema/campaign_network.gd").new()
	var valid: bool = validator._hex(data.identity, 32) and candidate.players.has(data.identity) and data.registry is Dictionary
	if valid:
		validator.local_identity = str(data.identity)
		valid = validator.import_identity_registry(data.registry) == OK
		for identity in data.registry:
			if not candidate.players.has(identity): valid = false
	validator.free()
	if not valid or not data.infected is Dictionary or not data.taken_weapons is Dictionary or not _credential_data_valid(data.credentials): return ERR_INVALID_DATA
	var infected_ids: Dictionary = {}
	var weapon_ids: Dictionary = {}
	for building: Dictionary in candidate.layout.buildings:
		infected_ids[str(building.id) + "_guard"] = true
		if building.type == "workshop": weapon_ids[str(building.id) + "_weapon"] = true
	for id in data.infected:
		var record = data.infected[id]
		if not id is String or not infected_ids.has(id) or not record is Dictionary or record.size() != 4: return ERR_INVALID_DATA
		if not record.get("dead") is bool or not record.get("kind") is String or not record.kind in ["walker", "runner", "crawler", "special"] or not _bounded_integer(record.get("health"), 0, 140) or not _saved_point_valid(record.get("position"), candidate.layout): return ERR_INVALID_DATA
		if (record.dead and record.health != 0) or (not record.dead and record.health <= 0): return ERR_INVALID_DATA
	for id in data.taken_weapons:
		if not id is String or not weapon_ids.has(id) or not data.taken_weapons[id] is bool or data.taken_weapons[id] != true: return ERR_INVALID_DATA
	if versioned:
		if not data.magazines is Dictionary or data.magazines.size() != candidate.players.size(): return ERR_INVALID_DATA
		for id in candidate.players:
			if not data.magazines.has(id) or not _bounded_integer(data.magazines[id], 0, 4): return ERR_INVALID_DATA
	return OK

func load_campaign(path: String) -> Error:
	if _startup_choice_pending or _developer_mode: return ERR_UNAUTHORIZED
	if network.active or not authoritative: return ERR_UNAUTHORIZED
	if campaign.ended or session.permadead: return ERR_UNAUTHORIZED
	var candidate = load("res://codigo/sistema/campaign_state.gd").new()
	if path.is_empty() or path.ends_with(CHECKPOINT_PENDING_SUFFIX) or path.to_lower().ends_with(CHECKPOINT_CATALOG_SUFFIX): return ERR_INVALID_PARAMETER
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null: return FileAccess.get_open_error()
	if file.get_length() > CHECKPOINT_MAX_BYTES:
		file.close()
		return ERR_INVALID_DATA
	var json := JSON.new()
	var parse_error: Error = json.parse(file.get_as_text())
	file.close()
	if parse_error != OK: return ERR_PARSE_ERROR
	if not json.data is Dictionary: return ERR_INVALID_DATA
	var document: Dictionary = json.data
	var identity := local_identity
	var private_data: Dictionary = {}
	var ally_candidate = load("res://codigo/sistema/ally_travel_state.gd").new()
	var error: Error
	if document.get("model") == "campaign_checkpoint":
		if not _bounded_integer(document.get("version"), 1, 2) or not document.get("campaign") is Dictionary: return ERR_INVALID_DATA
		if document.size() != (5 if int(document.version) == 2 else 4): return ERR_INVALID_DATA
		error = candidate.apply_dict(document.campaign)
		if error != OK: return error
		if _validate_private_data(document.get("authority"), candidate) != OK: return ERR_INVALID_DATA
		if int(document.version) == 2:
			if not ally_candidate.from_dict(document.get("allies"), candidate.layout, candidate.players.keys()): return ERR_INVALID_DATA
		else: ally_candidate.setup(candidate.layout, candidate.players.keys())
		private_data = document.authority
		identity = str(private_data.identity)
	else:
		error = candidate.apply_dict(document)
		if error != OK: return error
		ally_candidate.setup(candidate.layout, candidate.players.keys())
		if FileAccess.file_exists(path + ".host.json"):
			var parsed = JSON.parse_string(FileAccess.get_file_as_string(path + ".host.json"))
			if _validate_private_data(parsed, candidate) != OK: return ERR_INVALID_DATA
			private_data = parsed
			identity = str(parsed.identity)
		elif not candidate.players.has(identity):
			identity = str(candidate.players.keys()[0])
	# Reloading progress must not resurrect an identity already lost permanently
	# in this live campaign, including a guest while the host remains alive.
	for old_identity: String in campaign.players:
		if campaign.players[old_identity].session.permadead:
			if not candidate.players.has(old_identity) or not candidate.players[old_identity].session.permadead:
				return ERR_UNAUTHORIZED
	# Import is atomic itself and can still refuse an unclosed transport. Do this
	# before touching campaign, identities, actors, props or transient input state.
	var prior_network_identity: String = network.local_identity
	network.local_identity = identity
	error = network.import_identity_registry(private_data.get("registry", {}))
	if error != OK:
		network.local_identity = prior_network_identity
		return error
	campaign = candidate
	allies = ally_candidate
	allies.active_owner = _ally_owner_ready
	campaign.threat_at = threat_at
	campaign.noise = emit_noise
	_bind_shelter_callbacks()
	local_identity = identity
	for id: String in campaign.players:
		campaign.set_connected(id, id == local_identity)
		campaign.players[id].input.clear()
	for child: Node in contexts.values(): child.queue_free()
	contexts.clear()
	survivors.clear()
	for enemy: CharacterBody3D in enemies: enemy.get_parent().get_parent().queue_free()
	enemies.clear()
	infected_state.clear()
	for id: String in private_data.get("infected", {}):
		var record: Dictionary = private_data.infected[id]
		if record.position is Array and record.position.size() == 3:
			record.position = Vector3(record.position[0], record.position[1], record.position[2])
			infected_state[id] = record
	network.local_identity = local_identity
	saved_credentials = _merge_checkpoint_credentials(private_data.get("credentials", {}))
	taken_weapons = private_data.get("taken_weapons", {})
	_spawn_survivors()
	for id: String in contexts:
		contexts[id].combat.reset()
		# Legacy v3 saves did not record loaded rounds. Conservatively restore an
		# empty magazine rather than manufacturing the combat owner's initial four.
		contexts[id].combat.magazine = int(private_data.get("magazines", {}).get(id, 0))
	pressed_attack = false
	remote_commands.clear()
	remote_panels.clear()
	paused = false
	skills_open = false
	map_open = false
	pending_checkpoint = ""
	finished = campaign.ended
	hud.close_panels()
	enemy_context.identity = local_identity
	enemy_context.player = player
	enemy_context.combat = combat
	environment_stream.layout = campaign.layout
	_clear_world_props()
	refresh_stream(true)
	# A recovered run must not overwrite either the damaged original or the
	# recovery source. Keep the loaded identity, but allocate a fresh target.
	if _is_checkpoint_recovery(path):
		checkpoint_path = _new_checkpoint_path(local_identity + "_recovered_" + Crypto.new().generate_random_bytes(8).hex_encode())
	else:
		checkpoint_path = path
	_coop_checkpoint_remaining = -1.0
	_pending_checkpoint_reasons.clear()
	_autosave_remaining = AUTOSAVE_INTERVAL
	_autosave_terminal_saved = campaign.ended and not _is_checkpoint_recovery(path)
	_reset_ally_runtime()
	return OK

func _load_selected(path: String) -> Error:
	var error: Error = load_campaign(path)
	if error == OK:
		if _is_checkpoint_favorite(path):
			_show_notice("Versão protegida recuperada. Próximos saves usam outro arquivo.")
		elif _is_checkpoint_history(path):
			_show_notice("Histórico recuperado. Próximos saves usam outro arquivo; fontes preservadas.")
		else:
			_show_notice("Backup recuperado. Próximos saves usam outro arquivo; fontes preservadas." if _is_checkpoint_backup(path) else "Campanha carregada.")
	elif error in [ERR_PARSE_ERROR, ERR_INVALID_DATA, ERR_FILE_NOT_FOUND] and not _is_checkpoint_recovery(path) and (FileAccess.file_exists(path + CHECKPOINT_BACKUP_SUFFIX) or FileAccess.file_exists(path + CHECKPOINT_FAVORITE_SUFFIX) or not _checkpoint_history_paths(path).is_empty()):
		_show_notice("Checkpoint indisponível. Use F9 e selecione .backup.json, .history- ou uma versão protegida para recuperar.")
	else:
		_show_notice("Não foi possível carregar: " + error_string(error))
	return error

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		if _startup_choice_pending:
			get_tree().quit()
			return
		if authoritative and automatic_persistence:
			var error: Error = save_campaign(checkpoint_path)
			if error != OK:
				_show_notice("Falha ao salvar ao sair: " + error_string(error) + ". Tente F5 antes de fechar.")
				return
			_close_checkpoint_saved = true
		network.close_session()
		get_tree().quit()
