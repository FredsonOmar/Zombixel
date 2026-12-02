extends SceneTree
## Controlled runtime captures; not proof of the entire campaign traversal.
var game
var frame_paths: Array[String] = []
var durations_ms: Array[int] = []
var last_tick: int = 0
var motion_samples: Array[Dictionary] = []
var scene_views: Array[Dictionary] = []
var inspection_camera: Camera3D

func _initialize() -> void: call_deferred("_run")

func frames(count: int) -> void:
	for _i in range(count): await physics_frame

func capture(filename: String, motion: bool = false, camera_label: String = "unchanged gameplay camera") -> void:
	await process_frame
	RenderingServer.force_draw()
	var path: String = "res://output/validation/" + filename
	var error: Error = root.get_texture().get_image().save_png(path)
	if error != OK:
		push_error("CAMPAIGN CAPTURE FAILED " + error_string(error))
		quit(1)
	if motion:
		var tick: int = Engine.get_physics_frames()
		if last_tick > 0: durations_ms.append(maxi(1, roundi((tick - last_tick) * 1000.0 / 60.0)))
		last_tick = tick
		frame_paths.append(filename)
		var at: Vector3 = game.player.position
		motion_samples.append({"position": [at.x, at.y, at.z], "animation": str(game.player.sprite.animation), "frame": game.player.sprite.frame, "physics_tick": tick})
	else:
		scene_views.append({"file": filename, "camera": camera_label})

func inspect_from(at: Vector3, target: Vector3, orthogonal_size: float = 0.0) -> void:
	inspection_camera.projection = Camera3D.PROJECTION_ORTHOGONAL if orthogonal_size > 0 else Camera3D.PROJECTION_PERSPECTIVE
	inspection_camera.size = orthogonal_size if orthogonal_size > 0 else 10.0
	inspection_camera.fov = 65.0
	inspection_camera.global_position = at
	inspection_camera.look_at(target, Vector3.UP)
	inspection_camera.make_current()

func _run() -> void:
	create_timer(70).timeout.connect(func(): push_error("CAPTURE CAMPAIGN TIMEOUT"); quit(1))
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	root.mouse_passthrough = true
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode = false
	game.seed_override = 17321
	game.automatic_persistence = false
	root.add_child(game)
	game.hud.set_details_visible(true)
	current_scene = game
	await frames(12)
	await capture("full-return-point.png")
	# This controlled UI capture manufactures its own map; normal startup stays mapless.
	if game.session.has_map() or game.session.add_item("paper", 1) != 1 or game.session.add_item("pencil", 1) != 1:
		push_error("CAPTURE MAP FIXTURE FAILED: expected mapless startup and room for the real recipe")
		quit(1)
		return
	game.command({"op": "craft_map"})
	if not game.session.has_map() or game.session.inventory.paper != 0 or game.session.inventory.pencil != 0 or game.session.bag_count() > 12:
		push_error("CAPTURE MAP FIXTURE FAILED: production recipe did not create a legal carried map")
		quit(1)
		return
	game.hud.show_tab("map")
	await frames(3)
	if not game.map_open:
		push_error("CAPTURE MAP FIXTURE FAILED: crafted map did not authorize the production map panel")
		quit(1)
		return
	await capture("full-world-map.png")
	game.hud.show_tab("skills")
	await frames(3)
	await capture("full-skills.png")
	game.hud.close_panels()
	var hospital: Dictionary = game.campaign.layout.hospital
	# Only initial staging is teleported. Entry uses production physics below.
	game.player.position = hospital.entrance + Vector3(0, 0.1, 3)
	game.player.controlled_locally = false
	game.player.network_input = {}
	game.campaign.set_position(game.local_identity, game.player.position)
	game.refresh_stream(true)
	await frames(5)
	for enemy in game.enemies:
		enemy.set_physics_process(false)
	inspection_camera = Camera3D.new()
	inspection_camera.far = 400.0
	game.add_child(inspection_camera)
	game.hud.visible = false
	inspect_from(hospital.position + Vector3(62, 78, 85), hospital.position + Vector3(0, 3, 0), 85.0)
	await capture("full-hospital-overview-controlled.png", false, "controlled wide exterior inspection; HUD hidden, not gameplay framing")
	game.camera.make_current()
	game.hud.visible = true
	game._show_notice("CAPTURA: câmera normal • caminhada física pela entrada do hospital")
	await capture("full-hospital-exterior.png")
	var start: Vector3 = game.player.position
	game.command({"op": "input", "move": Vector2(0.7071, -0.7071), "aim": Vector3.FORWARD})
	for _i in range(32):
		await frames(8)
		for enemy in game.enemies:
			enemy.set_physics_process(false)
		await capture("full-motion-%02d.png" % frame_paths.size(), true)
	game.command({"op": "input", "move": Vector2.ZERO})
	await frames(5)
	var finish: Vector3 = game.player.position
	var room: Dictionary = game.campaign.layout.room_at(finish)
	if start.distance_to(finish) < 6.0 or not str(room.get("id", "")).begins_with("hall_"):
		push_error("CAPTURE ENTRY FAILED: start=%s finish=%s room=%s" % [start, finish, room])
		quit(1)
		return
	var building: Node3D = game.environment_stream.building_nodes.hospital
	if building.get_node("Roof").visible:
		push_error("CAPTURE ENTRY FAILED: runtime hospital cutaway did not activate")
		quit(1)
		return
	await capture("full-hospital-interior.png")
	game.hud.visible = false
	inspect_from(hospital.position + Vector3(0, 2.2, 19), hospital.position + Vector3(0, 1.1, -19))
	await capture("full-hospital-corridor-controlled.png", false, "controlled ground-floor corridor inspection inside actual streamed hospital; HUD hidden")
	game.camera.make_current()
	game.hud.visible = true
	game.hud.show_tab("inventory")
	await frames(2)
	await capture("full-inventory.png")
	game.hud.show_tab("network")
	await frames(2)
	await capture("full-private-session.png")
	durations_ms.append(160)
	var file := FileAccess.open("res://output/validation/full-motion.json", FileAccess.WRITE)
	if file == null:
		push_error("Capture manifest unavailable")
		quit(1)
		return
	file.store_string(JSON.stringify({"frames": frame_paths, "durations_ms": durations_ms, "samples": motion_samples, "views": scene_views, "distance_m": start.distance_to(finish), "entered_room": room.id, "source": "actual Godot campaign renderer; production movement command and collision", "limits": "initial staging teleport 3m outside hospital; nearby AI frozen; two explicitly named controlled inspection cameras; motion and UI use unchanged gameplay camera; no end-to-end campaign or human acceptance"}, "", true, true))
	file.close()
	print("CAPTURE COMPLETE ", frame_paths.size(), " runtime motion frames and ", scene_views.size(), " scene/UI views; physical entry ", start.distance_to(finish), "m into ", room.id)
	quit(0)
