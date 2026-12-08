extends SceneTree
## Real authority lifecycle and checkpoint fixtures; never user saves.
var passed: Array[String] = []
var failed: Array[String] = []
var game
const PATH := "res://output/validation/authority-lifecycle.json"

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok: passed.append(text)
	else: failed.append(text)

func _run() -> void:
	Engine.max_fps = 60
	create_timer(70).timeout.connect(func(): push_error("AUTHORITY LIFECYCLE TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.automatic_persistence = false
	game.seed_override = 812
	root.add_child(game)
	game.set_physics_process(false)
	for actor: CharacterBody3D in game.survivors.values(): actor.set_physics_process(false)
	for enemy: CharacterBody3D in game.enemies: enemy.set_physics_process(false)
	check(game.checkpoint_path.contains(game.local_identity) and game._new_checkpoint_path("a".repeat(32)) != game._new_checkpoint_path("b".repeat(32)), "independent new campaigns use identity-scoped checkpoint names even in the same second")
	check(not game._prepare_new_campaign(), "active campaign cannot enter the terminal restart path")
	check(game.save_campaign(PATH) == OK, "complete authority checkpoint initial creation succeeds")
	check(FileAccess.file_exists(PATH + game.CHECKPOINT_BACKUP_SUFFIX) and FileAccess.get_file_as_string(PATH) == FileAccess.get_file_as_string(PATH + game.CHECKPOINT_BACKUP_SUFFIX), "first generation creates an exact self-contained recovery copy")
	check(not FileAccess.file_exists(PATH + game.CHECKPOINT_PENDING_SUFFIX), "successful publication removes transaction intent")
	var document: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	check(document.get("model") == "campaign_checkpoint" and document.get("version") == 2 and document.get("campaign") is Dictionary and document.get("authority") is Dictionary and document.get("allies") is Dictionary and not FileAccess.file_exists(PATH + ".host.json"), "one versioned checkpoint contains campaign, allies and private authority in the same atomic generation")
	if document.get("authority") is Dictionary:
		game.session.inventory.ammo = 0
		game.combat.magazine = 0
		check(game.save_campaign(PATH) == OK, "atomic checkpoint replaces an existing complete generation")
		var previous: String = FileAccess.get_file_as_string(PATH)
		var backup: String = PATH + game.CHECKPOINT_BACKUP_SUFFIX
		check(FileAccess.get_file_as_string(backup) == previous, "replacement generation also updates the recovery copy byte for byte")
		game.session.inventory.ammo = 1
		DirAccess.remove_absolute(backup)
		DirAccess.make_dir_absolute(backup)
		check(game.save_campaign(PATH) != OK and FileAccess.get_file_as_string(PATH) == previous, "blocked recovery target aborts publication without altering the primary checkpoint")
		check(not game._read_checkpoint_intent(PATH).is_empty(), "interrupted mirror publication leaves a recoverable intent")
		DirAccess.remove_absolute(backup)
		game._write_checkpoint(backup, previous)
		check(game.save_campaign(PATH.get_base_dir()) != OK and FileAccess.get_file_as_string(PATH) == previous, "actual directory write failure preserves previous complete checkpoint bytes")
		game.combat.magazine = 99
		check(game.save_campaign(PATH) == ERR_INVALID_DATA and FileAccess.get_file_as_string(PATH) == previous, "invalid detached authority cannot publish half of a new generation")
		game.combat.magazine = 0
		check(game.load_campaign(PATH) == OK and game.session.inventory.ammo == 0 and game.combat.magazine == 0, "exact published target reloads matching campaign and authority without stale generation")
		var broken := FileAccess.open(PATH, FileAccess.WRITE)
		broken.store_string("{broken")
		broken.close()
		game.session.inventory.ammo = 1
		game._load_selected(PATH)
		check(game.session.inventory.ammo == 1 and game.notice_text.contains(".backup.json"), "corrupted primary leaves live progress unchanged and offers explicit recovery")
		game._load_selected(backup)
		check(game.session.inventory.ammo == 0 and game.combat.magazine == 0 and game.notice_text.contains("Backup recuperado"), "selected backup restores the exact campaign and private ammunition generation")
		check(game.checkpoint_path != PATH and game.checkpoint_path != backup and game.checkpoint_path.contains("_recovered_"), "recovery allocates a fresh save target without repointing at either source")
		check(FileAccess.get_file_as_string(PATH) == "{broken" and FileAccess.get_file_as_string(backup) == previous, "recovery preserves corrupted primary and validated backup bytes for inspection")
		check(game.save_campaign(backup) == ERR_INVALID_PARAMETER and FileAccess.get_file_as_string(backup) == previous, "explicit save to a recovery filename cannot replace its evidence")
		game._write_checkpoint(PATH, previous)
		game._write_checkpoint(backup, "{broken")
		game.session.inventory.ammo = 1
		check(game.load_campaign(backup) == ERR_PARSE_ERROR and game.session.inventory.ammo == 1, "corrupted backup also rejects without silently loading another generation")
		game._write_checkpoint(backup, previous)
		# A stale legacy sidecar is irrelevant to a self-contained envelope.
		var stale := FileAccess.open(PATH + ".host.json", FileAccess.WRITE)
		stale.store_string("{}"); stale.close()
		check(game.load_campaign(PATH) == OK, "new envelope never mixes an obsolete separate sidecar into its generation")
		DirAccess.remove_absolute(PATH + ".host.json")
	await _startup_resume_lifecycle()
	_catalog_organization_lifecycle()
	_checkpoint_statistics_lifecycle()
	await _coop_checkpoint_lifecycle()
	_history_lifecycle()
	_autosave_lifecycle()
	_milestone_lifecycle()
	_observation_xp()
	_magazine_lifecycle()
	await _disconnect_lifecycle()
	await _permanent_load_guard()
	for archive: String in game._checkpoint_history_paths(PATH): DirAccess.remove_absolute(archive)
	for path: String in [PATH, PATH + ".host.json", PATH + game.CHECKPOINT_BACKUP_SUFFIX, PATH + game.CHECKPOINT_PENDING_SUFFIX]:
		if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	game.free()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _startup_resume_lifecycle() -> void:
	var directory := "res://output/validation/startup-resume"
	DirAccess.make_dir_recursive_absolute(directory)
	var path: String = directory.path_join("campaign_2026-12-07T12-00-00_fixture_v3.json")
	var other: String = directory.path_join("unrelated.json")
	var original_ammo: int = game.session.inventory.ammo
	game.session.inventory.ammo = 3
	check(game.save_campaign(path) == OK, "startup fixture writes complete primary checkpoint")
	var original: String = FileAccess.get_file_as_string(path)
	var identity: String = game.local_identity
	game._write_checkpoint(other, "{}")
	check(game._latest_campaign_path(directory) == path, "startup discovery selects primary and ignores mirrors history and unrelated JSON")
	game.session.inventory.ammo = original_ammo
	var reopened = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	reopened.resume_directory = directory
	reopened.credentials_path = directory.path_join("credentials.json")
	reopened.seed_override = 812
	root.add_child(reopened)
	reopened.set_physics_process(false)
	check(not reopened.is_developer_mode() and reopened._startup_choice_pending and reopened.simulation_paused(), "normal startup offers explicit resume before simulation advances")
	check(reopened.local_identity != identity and reopened.save_campaign(path) == ERR_UNAUTHORIZED and FileAccess.get_file_as_string(path) == original, "pending choice cannot overwrite existing campaign or silently load it")
	reopened._open_checkpoint_browser(true)
	check(reopened._checkpoint_browser_open and reopened.simulation_paused() and reopened.checkpoint_list.item_count == 3, "startup catalog lists principal mirror and history while world stays frozen")
	check(reopened.checkpoint_details.text.contains("Equipe:") and not reopened.checkpoint_details.text.contains(identity), "catalog shows progression summary without raw identity")
	reopened._close_checkpoint_browser()
	check(not reopened._checkpoint_browser_open and reopened._startup_choice_pending, "canceling catalog preserves startup choice")
	await process_frame
	reopened._open_checkpoint_browser(true)
	reopened._load_from_checkpoint_browser(other)
	check(reopened._checkpoint_browser_open and reopened._startup_choice_pending and reopened.local_identity != identity, "invalid catalog load leaves startup world and identity untouched")
	reopened.checkpoint_list.select(0)
	reopened._confirm_checkpoint_browser()
	check(not reopened._checkpoint_browser_open, "successful catalog selection dismisses modal")
	check(not reopened._startup_choice_pending and reopened.local_identity == identity and reopened.session.inventory.ammo == 3 and reopened.checkpoint_path == path, "confirming continue restores saved identity inventory and primary path")
	check(FileAccess.get_file_as_string(path) == original, "resume itself does not rewrite the checkpoint")
	reopened.automatic_persistence = false
	reopened.free()
	await process_frame
	var fresh = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	fresh.resume_directory = directory
	fresh.credentials_path = directory.path_join("credentials.json")
	fresh.seed_override = 812
	root.add_child(fresh)
	fresh.set_physics_process(false)
	var fresh_identity: String = fresh.local_identity
	fresh.resume_dialog.hide()
	game._write_checkpoint(path, "{broken")
	fresh._resume_startup_campaign()
	check(fresh._startup_choice_pending and fresh.simulation_paused() and fresh.local_identity == fresh_identity, "failed startup resume keeps choice pending and fresh world frozen")
	check(fresh._startup_resume_path == path + game.CHECKPOINT_BACKUP_SUFFIX and fresh.resume_dialog.ok_button_text == "Tentar outra cópia", "corrupted primary offers mirror only after another explicit confirmation")
	game._write_checkpoint(path, original)
	await process_frame
	fresh.resume_dialog.hide()
	fresh._decline_startup_resume()
	check(not fresh._startup_choice_pending and not fresh.simulation_paused() and fresh.local_identity == fresh_identity and fresh_identity != identity and fresh.checkpoint_path != path, "new campaign choice preserves an independent identity and target")
	check(FileAccess.get_file_as_string(path) == original, "declining resume preserves previous save bytes")
	fresh.automatic_persistence = false
	fresh.free()
	# Emulate loss of power after mirror publication but before the primary.
	game.session.inventory.ammo = 4
	check(game.save_campaign(path) == OK, "interrupted generation fixture encodes a newer valid campaign")
	var newer: String = FileAccess.get_file_as_string(path)
	game.session.inventory.ammo = original_ammo
	var intent: Dictionary = {"version": 1, "bytes": newer.to_utf8_buffer().size(), "sha256": newer.sha256_text()}
	game._write_checkpoint(path + game.CHECKPOINT_PENDING_SUFFIX, JSON.stringify(intent))
	game._write_checkpoint(path, original)
	check(game._startup_checkpoint_candidates(path)[0] == path + game.CHECKPOINT_BACKUP_SUFFIX, "matching intent promotes the newer mirror over the older primary")
	var recovering = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	recovering.resume_directory = directory
	recovering.credentials_path = directory.path_join("credentials.json")
	recovering.seed_override = 812
	root.add_child(recovering)
	recovering.set_physics_process(false)
	check(recovering._startup_choice_pending and recovering.resume_dialog.ok_button_text == "Recuperar", "interrupted publication is offered explicitly during startup")
	recovering.resume_dialog.hide()
	recovering._resume_startup_campaign()
	check(not recovering._startup_choice_pending and recovering.session.inventory.ammo == 4 and recovering.checkpoint_path != path, "confirmed interrupted generation restores newest mirrored progress into a new target")
	check(FileAccess.get_file_as_string(path) == original and FileAccess.get_file_as_string(path + game.CHECKPOINT_BACKUP_SUFFIX) == newer, "recovery preserves both source generations")
	recovering.automatic_persistence = false
	recovering.free()
	DirAccess.remove_absolute(path)
	check(game._latest_campaign_path(directory) == path and game._startup_checkpoint_candidates(path)[0] == path + game.CHECKPOINT_BACKUP_SUFFIX, "startup still discovers an orphan mirror when the primary is missing")
	check(game._checkpoint_catalog(directory).has(path + game.CHECKPOINT_BACKUP_SUFFIX) and not game._checkpoint_catalog(directory).has(path + game.CHECKPOINT_PENDING_SUFFIX), "catalog retains orphan mirror but excludes journal")
	for archive: String in game._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	for file: String in [path, path + game.CHECKPOINT_BACKUP_SUFFIX, path + game.CHECKPOINT_PENDING_SUFFIX, other]:
		if FileAccess.file_exists(file): DirAccess.remove_absolute(file)
	check(game._latest_campaign_path(directory).is_empty(), "empty startup directory offers no saved campaign")
	DirAccess.remove_absolute(directory)
	await process_frame

func _catalog_organization_lifecycle() -> void:
	var directory := "res://output/validation/catalog-organization"
	DirAccess.make_dir_recursive_absolute(directory)
	var path := directory.path_join("campaign_2026-12-07T12-00-00_fixture_v3.json")
	var protected_path: String = path + game.CHECKPOINT_FAVORITE_SUFFIX
	var original_ammo: int = game.session.inventory.ammo
	check(game.save_campaign(path) == OK, "organization fixture writes complete campaign")
	var original: String = FileAccess.get_file_as_string(path)
	check(game._set_campaign_metadata(path, "Abrigo do Sul", false) == OK and game._checkpoint_display_name(path + game.CHECKPOINT_BACKUP_SUFFIX) == "Abrigo do Sul", "custom name applies to all campaign versions")
	check(game._set_campaign_metadata(path, "x".repeat(41), false) == ERR_INVALID_PARAMETER and game._checkpoint_display_name(path) == "Abrigo do Sul", "invalid title leaves metadata unchanged")
	check(game._protect_checkpoint(path) == OK and FileAccess.get_file_as_string(protected_path) == original, "protected copy is complete and byte-identical")
	check(game._protect_checkpoint(path) == ERR_ALREADY_EXISTS and game.save_campaign(protected_path) == ERR_INVALID_PARAMETER, "protected generation cannot be overwritten")
	check(game._checkpoint_preview(path).contains("Solo"), "solo checkpoint is identified")
	for i: int in range(5):
		game.session.inventory.ammo = i
		game.save_campaign(path)
	check(game._checkpoint_history_paths(path).size() == game.CHECKPOINT_HISTORY_LIMIT and FileAccess.get_file_as_string(protected_path) == original, "protected generation survives history rotation")
	check(game._set_campaign_metadata(path, "Abrigo do Sul", true) == OK and game._latest_campaign_path(directory).is_empty() and game._checkpoint_catalog(directory).has(protected_path), "archive hides automatic resume but preserves catalog access")
	check(game._set_campaign_metadata(path, "Abrigo do Sul", false) == OK and game._latest_campaign_path(directory) == path, "restore returns campaign to automatic resume")
	check(game._checkpoint_preview(protected_path).contains("Abrigo do Sul") and game._is_checkpoint_recovery(protected_path), "protected version remains a recoverable named checkpoint")
	game.session.inventory.ammo = original_ammo
	for archive: String in game._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	for file: String in [path, path + game.CHECKPOINT_BACKUP_SUFFIX, path + game.CHECKPOINT_PENDING_SUFFIX, path + game.CHECKPOINT_CATALOG_SUFFIX, protected_path]:
		if FileAccess.file_exists(file): DirAccess.remove_absolute(file)
	DirAccess.remove_absolute(directory)

func _checkpoint_statistics_lifecycle() -> void:
	var model = load("res://codigo/sistema/campaign_state.gd").new()
	model.setup(812)
	var first: Dictionary = model.add_player("a".repeat(32))
	var second: Dictionary = model.add_player("b".repeat(32))
	model.elapsed_minutes = 360.0
	for record: Dictionary in model.players.values():
		record.session.elapsed_minutes = model.elapsed_minutes
	first.session.health = 75.0
	first.session.infection = 20.0
	first.session.xp = 17
	var hospital: Array[String] = ["hospital"]
	var no_pois: Array[String] = []
	first.session.award_exploration("1,1", hospital)
	second.session.award_exploration("1,1", hospital)
	second.session.award_exploration("2,1", no_pois)
	var raw: Dictionary = model.to_dict()
	var before: String = JSON.stringify(raw)
	var stats: String = game._checkpoint_statistics(raw)
	check(stats.contains("6.0 h") and stats.contains("0.3 dias de jogo"), "statistics show elapsed game time rather than real playtime")
	check(stats.contains("Ativos: 2") and stats.contains("2 setores · 1 pontos"), "team exploration deduplicates shared receipts")
	check(stats.contains("Saúde 75%") and stats.contains("Infecção 20.0%") and stats.contains("XP disponível:"), "individual condition and available progression use saved model")
	check(stats.contains("SOBREVIVENTE 1") and stats.contains("SOBREVIVENTE 2") and not stats.contains("a".repeat(32)), "statistics distinguish survivors without exposing identities")
	check(stats.contains("Sem abrigo ativo") and JSON.stringify(raw) == before, "statistics do not mutate saved data")
	raw.players["a".repeat(32)].session.state.health = -100
	check(game._checkpoint_statistics(raw).contains("inválido"), "invalid model cannot produce detailed statistics")

func _coop_checkpoint_lifecycle() -> void:
	var world = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	world.automatic_persistence = false
	world.start_in_developer_mode = false
	world.seed_override = 812
	root.add_child(world)
	world.set_physics_process(false)
	var path := "res://output/validation/coop-checkpoint-lifecycle.json"
	world.checkpoint_path = path
	var guest := "a".repeat(32)
	var token_hash := "b".repeat(64)
	check(world.network.import_identity_registry({guest: token_hash}) == OK, "fixture installs an authenticated guest registry")
	world._peer_joined(2, guest)
	check(world._coop_checkpoint_remaining < 0.0, "persistence opt-out suppresses roster checkpoint")
	world.automatic_persistence = true
	world._peer_joined(2, guest)
	check(world._coop_checkpoint_remaining == world.COOP_CHECKPOINT_DELAY, "guest admission queues an authoritative checkpoint")
	world._tick_coop_checkpoint(0.25)
	world._peer_joined(2, guest)
	check(world._coop_checkpoint_remaining < world.COOP_CHECKPOINT_DELAY, "rapid roster changes coalesce without extending first deadline")
	var record: Dictionary = world.campaign.players[guest]
	record.session.inventory.ammo = 3
	record.session.replace_weapon("firearm")
	world.contexts[guest].combat.magazine = 2
	world.survivors[guest].network_input = {"move": Vector2.ONE}
	world.survivors[guest].velocity = Vector3.ONE
	world._peer_left(2, guest)
	check(not record.connected and record.input.is_empty() and world.survivors[guest].velocity == Vector3.ZERO, "guest departure clears input and motion but retains the individual record")
	world.paused = true
	world._tick_coop_checkpoint(world.COOP_CHECKPOINT_DELAY)
	var saved = JSON.parse_string(FileAccess.get_file_as_string(path))
	check(saved is Dictionary and saved.get("authority", {}).get("registry", {}).get(guest) == token_hash and saved.get("authority", {}).get("magazines", {}).get(guest) == 2, "paused host commits reconnect registry and actual guest magazine")
	check(saved is Dictionary and not saved.get("campaign", {}).get("players", {}).get(guest, {}).get("connected", true), "departure checkpoint records disconnected guest")
	check(world._coop_checkpoint_remaining < 0.0, "successful roster checkpoint clears pending work")
	world._peer_joined(2, guest)
	check(world.campaign.players[guest].session.inventory.ammo == 3 and world.contexts[guest].combat.magazine == 2, "reconnect retains guest inventory and magazine without granting a starter kit")
	world.checkpoint_path = path.get_base_dir()
	world._tick_coop_checkpoint(world.COOP_CHECKPOINT_DELAY)
	check(world._coop_checkpoint_remaining == world.AUTOSAVE_RETRY_INTERVAL and world.notice_text.contains("cooperativo"), "failed roster checkpoint reports error and schedules retry")
	world.checkpoint_path = path
	world._tick_coop_checkpoint(world.AUTOSAVE_RETRY_INTERVAL)
	check(world._coop_checkpoint_remaining < 0.0, "roster checkpoint retries while paused")
	world._peer_left(2, guest)
	check(world.save_campaign(path) == OK and world._coop_checkpoint_remaining < 0.0, "manual checkpoint consumes pending roster save")
	var host_id: String = world.local_identity
	world.automatic_persistence = false
	world.free()
	await process_frame
	var reopened = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	reopened.automatic_persistence = false
	reopened.start_in_developer_mode = false
	reopened.seed_override = 812
	root.add_child(reopened)
	reopened.set_physics_process(false)
	check(reopened.load_campaign(path) == OK and reopened.local_identity == host_id and reopened.network.export_identity_registry().get(guest) == token_hash, "reopened host restores authenticated reconnect registry")
	check(reopened.campaign.players.has(guest) and not reopened.campaign.players[guest].connected and reopened.contexts[guest].combat.magazine == 2, "reopened guest is offline with preserved magazine")
	reopened._peer_joined(2, guest)
	check(reopened.campaign.players[guest].session.inventory.ammo == 3 and reopened.contexts[guest].combat.magazine == 2, "guest resumes exact individual progression after host restart")
	var forged = JSON.parse_string(FileAccess.get_file_as_string(path))
	forged.authority.registry[host_id] = token_hash
	var bad: String = path + ".invalid.json"
	reopened._write_checkpoint(bad, JSON.stringify(forged))
	check(reopened.load_campaign(bad) == ERR_INVALID_DATA and reopened.local_identity == host_id, "invalid registry containing host identity is rejected before live mutation")
	for archive: String in reopened._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	for file: String in [path, path + reopened.CHECKPOINT_BACKUP_SUFFIX, path + reopened.CHECKPOINT_PENDING_SUFFIX, bad]:
		if FileAccess.file_exists(file): DirAccess.remove_absolute(file)
	reopened.free()
	await process_frame

func _history_lifecycle() -> void:
	var path := "res://output/validation/history-lifecycle.json"
	var unrelated: String = path + ".history-not-ours.json"
	var prior_path: String = game.checkpoint_path
	var previous_ammo: int = game.session.inventory.ammo
	game._write_checkpoint(unrelated, "unrelated")
	for amount: int in range(5):
		game.session.inventory.ammo = amount
		check(game.save_campaign(path) == OK and game._checkpoint_history_error == OK, "history generation %d publishes verified primary and archive" % amount)
	var history: Array[String] = game._checkpoint_history_paths(path)
	check(history.size() == game.CHECKPOINT_HISTORY_LIMIT, "history retains only three latest distinct generations")
	if history.size() == game.CHECKPOINT_HISTORY_LIMIT:
		var oldest: String = history[0]
		var latest: String = history.back()
		var original: String = FileAccess.get_file_as_string(oldest)
		check(FileAccess.get_file_as_string(latest) == FileAccess.get_file_as_string(path), "latest history matches verified primary bytes")
		check(game.save_campaign(path) == OK and game._checkpoint_history_paths(path) == history, "unchanged save does not consume an additional history generation")
		game._load_selected(oldest)
		check(game.session.inventory.ammo == 2 and game.notice_text.contains("Histórico recuperado"), "oldest retained generation restores earlier survivor inventory")
		check(game.checkpoint_path != oldest and game.checkpoint_path != path and game.checkpoint_path.contains("_recovered_"), "history recovery forks to a new target")
		check(game.save_campaign(oldest) == ERR_INVALID_PARAMETER and FileAccess.get_file_as_string(oldest) == original, "history source cannot be directly overwritten")
	check(FileAccess.get_file_as_string(unrelated) == "unrelated", "retention never deletes unrelated files sharing the primary prefix")
	for archive: String in game._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	for file: String in [path, path + game.CHECKPOINT_BACKUP_SUFFIX, unrelated]:
		if FileAccess.file_exists(file): DirAccess.remove_absolute(file)
	game.session.inventory.ammo = previous_ammo
	game.checkpoint_path = prior_path

func _autosave_lifecycle() -> void:
	var path := "res://output/validation/autosave-lifecycle.json"
	var prior_path: String = game.checkpoint_path
	game.checkpoint_path = path
	game._autosave_remaining = 1.0
	game._tick_autosave(2.0)
	check(not FileAccess.file_exists(path) and game._autosave_remaining == 1.0, "automatic persistence opt-out freezes autosave clock and disk writes")
	game.automatic_persistence = true
	game.paused = true
	game._tick_autosave(2.0)
	check(not FileAccess.file_exists(path) and game._autosave_remaining == 1.0, "paused simulation does not consume autosave interval")
	game.paused = false
	game.authoritative = false
	game._tick_autosave(2.0)
	check(not FileAccess.file_exists(path) and game._autosave_remaining == 1.0, "guest never writes authoritative autosave")
	game.authoritative = true
	game._developer_mode = true
	game._tick_autosave(2.0)
	check(not FileAccess.file_exists(path) and game._autosave_remaining == 1.0, "DEV cannot autosave even if persistence is erroneously enabled")
	game._developer_mode = false
	var own: Dictionary = game.local_record()
	var original_position: Vector3 = own.position
	# Find a threat-free legal position for the isolated timer fixture.
	for offset: Vector3 in [Vector3.ZERO, Vector3(30, 0, 0), Vector3(-30, 0, 0), Vector3(0, 0, 30), Vector3(0, 0, -30)]:
		var point: Vector3 = original_position + offset
		if game.campaign.layout.bounds.has_point(Vector2(point.x, point.z)) and not game.threat_at(point):
			own.position = point
			break
	game.combat.reload_remaining = 1.0
	game._tick_autosave(1.0)
	check(not FileAccess.file_exists(path) and game._autosave_remaining == game.AUTOSAVE_UNSAFE_RECHECK, "reload defers due checkpoint without retrying every frame")
	game.combat.reload_remaining = 0.0
	check(game._autosave_safe(), "quiet survivor allows periodic checkpoint")
	game._tick_autosave(game.AUTOSAVE_UNSAFE_RECHECK)
	check(FileAccess.file_exists(path) and FileAccess.file_exists(path + game.CHECKPOINT_BACKUP_SUFFIX) and game._autosave_remaining == game.AUTOSAVE_INTERVAL, "safe interval writes complete mirrored checkpoint and rearms timer")
	var previous: String = FileAccess.get_file_as_string(path)
	game._tick_autosave(1.0)
	check(FileAccess.get_file_as_string(path) == previous and game._autosave_remaining == game.AUTOSAVE_INTERVAL - 1.0, "next frame does not repeat completed checkpoint")
	game._autosave_remaining = 1.0
	check(game.save_campaign(path) == OK and game._autosave_remaining == game.AUTOSAVE_INTERVAL, "manual checkpoint postpones redundant automatic save")
	game.checkpoint_path = path.get_base_dir()
	game._autosave_remaining = 0.0
	game._tick_autosave(0.1)
	check(game._autosave_remaining == game.AUTOSAVE_RETRY_INTERVAL and game.notice_text.contains("Falha"), "failed autosave surfaces error and backs off")
	game.checkpoint_path = path
	game._tick_autosave(game.AUTOSAVE_RETRY_INTERVAL)
	check(game._autosave_remaining == game.AUTOSAVE_INTERVAL, "autosave retries after the failure interval and recovers")
	own.position = original_position
	game.automatic_persistence = false
	game.checkpoint_path = prior_path
	game._autosave_remaining = game.AUTOSAVE_INTERVAL
	for archive: String in game._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	for file: String in [path, path + game.CHECKPOINT_BACKUP_SUFFIX]:
		if FileAccess.file_exists(file): DirAccess.remove_absolute(file)

func _milestone_lifecycle() -> void:
	var path := "res://output/validation/milestone-lifecycle.json"
	var prior_path: String = game.checkpoint_path
	var original_inventory: Dictionary = game.session.inventory.duplicate(true)
	var original_infection: float = game.session.infection
	var original_immunity: float = game.session.immunity_minutes
	game.checkpoint_path = path
	game.automatic_persistence = true
	game.session.infection = 20.0
	game.session.immunity_minutes = 0.0
	game.session.inventory.cure = 0
	game.consume("cure")
	check(game._pending_checkpoint_reasons.is_empty(), "failed cure consumption never queues a milestone")
	game.session.inventory.cure = 1
	game.consume("cure")
	check(game.session.infection == 0.0 and game._pending_checkpoint_reasons.has("cure_used"), "successful real cure consumption queues a milestone")
	game._queue_milestone_checkpoint("shelter")
	game._queue_milestone_checkpoint("cure_found")
	game._queue_coop_checkpoint()
	check(game._pending_checkpoint_reasons.size() == 4 and game._priority_checkpoint_label().contains("equipe"), "progression and roster milestones coalesce into one checkpoint")
	game._tick_coop_checkpoint(game.COOP_CHECKPOINT_DELAY)
	var saved = JSON.parse_string(FileAccess.get_file_as_string(path))
	check(saved is Dictionary and game._pending_checkpoint_reasons.is_empty() and game._coop_checkpoint_remaining < 0.0 and game.notice_text.contains("marcos"), "priority checkpoint publishes full state and clears all milestone reasons")
	game.consume("cure")
	check(game._pending_checkpoint_reasons.is_empty(), "consuming cure again without infection cannot duplicate milestone")
	game._queue_milestone_checkpoint("hospital")
	game.checkpoint_path = path.get_base_dir()
	game._tick_coop_checkpoint(game.COOP_CHECKPOINT_DELAY)
	check(game._pending_checkpoint_reasons.has("hospital") and game._coop_checkpoint_remaining == game.AUTOSAVE_RETRY_INTERVAL, "write failure retains milestones for retry")
	game.checkpoint_path = path
	check(game.save_campaign(path) == OK and game._pending_checkpoint_reasons.is_empty(), "manual checkpoint satisfies pending milestones")
	game.automatic_persistence = false
	game.session.inventory = original_inventory
	game.session.infection = original_infection
	game.session.immunity_minutes = original_immunity
	game.checkpoint_path = prior_path
	for archive: String in game._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	for file: String in [path, path + game.CHECKPOINT_BACKUP_SUFFIX, path + game.CHECKPOINT_PENDING_SUFFIX]:
		if FileAccess.file_exists(file): DirAccess.remove_absolute(file)

func _observation_xp() -> void:
	var remote := "c".repeat(32)
	game._peer_joined(2, remote)
	var own: Dictionary = game.local_record()
	var other: Dictionary = game.campaign.players[remote]
	# Make the non-observer baseline quiet so only a genuine new discovery pays.
	other.map.visit(other.position)
	game._observe_nearby()
	var other_xp: int = other.session.xp
	var hospital: Dictionary = game.campaign.layout.hospital
	var room: Dictionary = hospital.rooms[0]
	var center: Vector2 = room.rect.get_center()
	var at: Vector3 = hospital.position + Vector3(center.x, int(room.floor) * 3.2, center.y)
	game.campaign.set_position(game.local_identity, at)
	game.player.position = at
	var probe = load("res://codigo/mundo/campaign_map.gd").new()
	probe.configure(game.campaign.layout)
	probe.apply_dict(own.map.to_dict())
	var cells: int = probe.visit(at)
	var new_pois: int = 0
	for id: String in probe.nearby_poi_ids(at):
		if not own.session.exploration_rewards.has("poi:" + id): new_pois += 1
	var before_xp: int = own.session.xp
	check(new_pois > 0, "POI XP fixture reaches an actual undiscovered generated hospital")
	game.automatic_persistence = true
	game._observe_nearby()
	check(game._pending_checkpoint_reasons.has("hospital"), "first real hospital discovery queues checkpoint even without paper map")
	game._pending_checkpoint_reasons.clear()
	game._coop_checkpoint_remaining = -1.0
	game._observe_nearby()
	check(game._pending_checkpoint_reasons.is_empty(), "reobserving known hospital does not queue another milestone")
	game.automatic_persistence = false
	check(not own.session.has_map() and own.session.xp == before_xp + cells * 2 + new_pois * 8 and other.session.xp == other_xp and not own.map.discovered.has("hospital"), "mapless observer earns unchanged physical exploration XP without recording the hospital or rewarding the other survivor")
	check(own.session.add_item("paper", 1) == 1 and own.session.add_item("pencil", 1) == 1, "observation XP fixture explicitly carries paper and pencil without exceeding twelve slots")
	game.command({"op": "craft_map"})
	check(own.session.has_map() and own.session.inventory.paper == 0 and own.session.inventory.pencil == 0 and own.session.bag_count() <= 12, "observer earns map access through the production physical recipe before discovery XP assertions")
	game._observe_nearby()
	check(own.session.xp == before_xp + cells * 2 + new_pois * 8 and other.session.xp == other_xp and own.map.discovered.has("hospital"), "later physical-map recording grants no duplicate eight-XP POI or two-XP cell reward and preserves individual progression")
	var awarded: int = own.session.xp
	game._observe_nearby()
	check(own.session.xp == awarded and other.session.xp == other_xp, "repeat observation of the same POI and cell awards no duplicate discovery XP")

func _permanent_load_guard() -> void:
	var isolated = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	isolated.start_in_developer_mode = false
	isolated.automatic_persistence = false
	isolated.seed_override = 812
	root.add_child(isolated)
	isolated.set_physics_process(false)
	var path := "res://output/validation/permanent-load-guard.json"
	var guest := "d".repeat(32)
	isolated._peer_joined(2, guest)
	check(isolated.save_campaign(path) == OK, "permanent-death fixture saves an earlier living party checkpoint")
	var record: Dictionary = isolated.campaign.players[guest]
	record.session.permadead = true
	record.session.health = 0.0
	record.status = "dead"
	var own_session = isolated.session
	check(isolated.load_campaign(path) == ERR_UNAUTHORIZED and isolated.session == own_session and isolated.campaign.players[guest].session.permadead, "earlier checkpoint cannot revive a permanently dead guest in the ongoing party")
	check(isolated.load_campaign(path + game.CHECKPOINT_BACKUP_SUFFIX) == ERR_UNAUTHORIZED and isolated.session == own_session, "backup recovery obeys the same live permanent-death guard as primary load")
	isolated.session.permadead = true
	isolated.session.health = 0.0
	isolated.local_record().status = "dead"
	isolated.campaign.ended = true
	check(isolated.load_campaign(path) == ERR_UNAUTHORIZED and isolated.campaign.ended and isolated.session.permadead, "ended campaign cannot restore living characters by loading an earlier checkpoint instead of starting another campaign")
	var previous: String = FileAccess.get_file_as_string(path)
	isolated.automatic_persistence = true
	isolated.checkpoint_path = path.get_base_dir()
	check(not isolated._prepare_new_campaign() and isolated.campaign.ended and FileAccess.get_file_as_string(path) == previous and isolated.notice_text.contains("salvar"), "failed terminal checkpoint blocks new campaign and preserves previous complete bytes")
	isolated.checkpoint_path = path
	check(isolated._prepare_new_campaign(), "terminal campaign permits restart only after successful final checkpoint")
	check(isolated._autosave_terminal_saved, "manual terminal save also prevents repeated automatic terminal saves")
	isolated._autosave_terminal_saved = false
	isolated._autosave_remaining = 0.0
	isolated._tick_autosave(0.1)
	check(isolated._autosave_terminal_saved and isolated.notice_text.contains("encerrada salva"), "due terminal checkpoint bypasses active danger checks and writes final state")
	isolated._autosave_remaining = 0.0
	isolated._tick_autosave(1.0)
	check(isolated._autosave_remaining == 0.0, "already persisted terminal campaign does not write again every frame")
	var terminal = JSON.parse_string(FileAccess.get_file_as_string(path))
	check(terminal is Dictionary and terminal.get("campaign", {}).get("ended", false) and terminal.get("campaign", {}).get("players", {}).get(guest, {}).get("status") == "dead", "final checkpoint records terminal party instead of leaving an earlier living generation")
	isolated.automatic_persistence = false
	isolated.checkpoint_path = path.get_base_dir()
	check(isolated._prepare_new_campaign(), "explicit persistence opt-out does not force a terminal disk write")
	isolated._developer_mode = true
	check(not isolated._prepare_new_campaign(), "terminal DEV sandbox cannot discard the normal campaign by restarting")
	for archive: String in isolated._checkpoint_history_paths(path): DirAccess.remove_absolute(archive)
	isolated.free()
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(path + game.CHECKPOINT_BACKUP_SUFFIX)
	await process_frame

func _magazine_lifecycle() -> void:
	var id := "c".repeat(32)
	var record: Dictionary = game.campaign.players[id]
	var owner: Node = game.contexts[id].combat
	record.session.replace_weapon("firearm")
	owner.magazine = 3
	game.receive_damage(id, 500)
	check(record.status == "downed" and owner.magazine == 3, "rescuable downed survivor retains its actual loaded rounds until full death")
	game.campaign.tick(16.0)
	game.sync_actor(id)
	check(not record.session.has_weapon("firearm") and owner.magazine == 0, "ordinary full death clears combat-owned loaded ammunition along with dropped weapons")
	record.session.replace_weapon("firearm")
	game.sync_actor(id)
	check(owner.magazine == 0, "replacement gun after full death cannot resurrect the previous magazine")
	owner.magazine = 2
	record.session.damage_weapon("firearm", 1000.0)
	game.sync_actor(id)
	check(owner.magazine == 0, "destroyed firearm also clears loaded ammunition before any replacement weapon")

func _disconnect_lifecycle() -> void:
	check(game.local_record().connected and not game.simulation_paused(), "initial offline solo survivor counts as connected and remains playable")
	var port: int = 33000 + int(Time.get_ticks_msec() % 1000)
	check(game.network.host(port, "lifecycle-fixture", "127.0.0.1") == OK, "authority lifecycle opens an actual private loopback host")
	game.automatic_persistence = true
	game.checkpoint_path = PATH.get_base_dir()
	game.disconnect_session()
	check(game.network.active and game.local_record().connected and game.notice_text.to_lower().contains("salvar"), "failed real checkpoint write aborts hosted disconnect and visibly preserves the live session")
	# Recover a failed implementation only so the remaining assertions can run.
	if not game.network.active:
		await create_timer(0.3).timeout
		game.network.host(port, "lifecycle-fixture", "127.0.0.1")
		game.campaign.set_connected(game.local_identity, true)
	game.checkpoint_path = PATH
	game.disconnect_session()
	check(not game.network.active and not game.local_record().connected and game.simulation_paused(), "successful save closes host and pauses the whole simulation after the last disconnect")
	var before: Vector3 = game.player.position
	var elapsed: float = game.campaign.elapsed_minutes
	var knowledge: Dictionary = game.local_record().map.to_dict()
	game.player.velocity = Vector3(5, 0, 0)
	game.player._physics_process(1.0)
	game.combat.swing_pending = true
	game.combat.swing_remaining = 0.5
	game._physics_process(1.0)
	check(game.player.position == before and game.campaign.elapsed_minutes == elapsed and game.combat.swing_remaining == 0.5 and game.local_record().map.to_dict() == knowledge, "no-connected pause freezes physical movement combat timers campaign time and observations together")
	OS.delay_msec(300)
	await process_frame
	await process_frame
	check(game.network.host(port, "lifecycle-fixture", "127.0.0.1") == OK, "closed host transport can reopen for callback failure coverage")
	game.campaign.set_connected(game.local_identity, true)
	game.checkpoint_path = PATH.get_base_dir()
	game.network.close_session()
	check(game.notice_text.to_lower().contains("salvar") and game.simulation_paused(), "transport close callback surfaces checkpoint failure instead of silently discarding it")
	game.automatic_persistence = false
