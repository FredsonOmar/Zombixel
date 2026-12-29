extends SceneTree
const Steps = preload("res://codigo/apresentacao/audio/passos_campanha.gd")
const Profile = preload("res://dados/audio/perfil_passos.gd")
var passed := 0
var failed := 0

class Layout:
	var crossings: Array = [{"type": "bridge", "rect": Rect2(0, 0, 2, 2)}, {"type": "footbridge", "rect": Rect2(2, 0, 2, 2)}]
	var water: Array = [{"rect": Rect2(0, 0, 6, 2)}]
	var city := Rect2(10, 0, 5, 5)
	func chunk_key(_p: Vector2) -> Vector2i: return Vector2i.ZERO
	func chunk_data(_key: Vector2i) -> Dictionary:
		return {"roads": [{"a": Vector2(0, 5), "b": Vector2(6, 5), "width": 2.0}, {"a": Vector2(0, 9), "b": Vector2(6, 9), "width": 2.0, "type": "trail"}]}
	func biome_weights(p: Vector2) -> Vector3: return Vector3(1, 0, 0) if p.x < 0 else Vector3(0, 1, 0)

class Actor:
	extends CharacterBody3D
	var active := true
	var sprinting := false
	var crouching := false
	var walk_speed := 2.5

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if ok:
		passed += 1
		print("PASS ", label)
	else:
		failed += 1
		print("FAIL ", label)

func run() -> void:
	var layout := Layout.new()
	for pair in [[Vector2(1, 1), "concreto"], [Vector2(3, 1), "metal"], [Vector2(5, 1), "agua"], [Vector2(3, 5), "asfalto"], [Vector2(3, 9), "terra"], [Vector2(12, 3), "concreto"], [Vector2(-5, 5), "grama"], [Vector2(20, 20), "terra"]]:
		check(Steps.surface_at(pair[0], layout) == pair[1], "surface " + pair[1])
	check(Steps.surface_at(Vector2(1, 1), layout, "madeira") == "madeira", "explicit support wins")
	var track := {"position": Vector3.ZERO}
	check(not Steps.advance(track, Vector3.ZERO, 0.016, false, false), "standing")
	check(not Steps.advance(track, Vector3(0.4, 0, 0), 0.1, false, false), "partial stride")
	check(Steps.advance(track, Vector3(0.9, 0, 0), 0.1, false, false), "walk stride")
	check(not Steps.advance(track, Vector3(20, 0, 0), 0.1, false, false), "teleport resets")
	check(not Steps.advance(track, Vector3(20.9, 0, 0), 0.1, true, false), "longer running stride")
	check(Steps.advance(track, Vector3(21.2, 0, 0), 0.1, true, false), "running stride")
	check(not Steps.advance(track, Vector3(21.8, 1, 0), 0.1, false, false), "vertical jump resets")
	check(not Steps.advance(track, Vector3(21.8, 1, 0), 0.4, false, false), "idle resets")
	var sound := Steps.new()
	root.add_child(sound)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.current = true
	root.audio_listener_enable_3d = true
	check(AudioServer.get_bus_index(Profile.BUS) >= 0, "dedicated bus")
	check(sound.get_child_count() == Profile.POOL_SIZE, "bounded pool")
	for surface in Profile.SAMPLES:
		var samples: Array = Profile.SAMPLES[surface]
		check(samples.size() == 3 and samples[0] is AudioStreamWAV and samples[0].get_length() > 0.1, "three imported samples " + surface)
	var ground := StaticBody3D.new()
	ground.collision_layer = 1
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(10, 0.2, 10)
	shape.shape = box
	ground.position = Vector3(0, -0.1, 0)
	ground.add_child(shape)
	ground.set_meta("audio_surface", "madeira")
	root.add_child(ground)
	var actor := Actor.new()
	root.add_child(actor)
	await physics_frame
	var actors := {"a": actor}
	var records := {"a": {}}
	sound.update_survivors(actors, records, layout, Vector3.ZERO, 0.1, false, true)
	actor.position.x = 1.0
	sound.update_survivors(actors, records, layout, Vector3.ZERO, 0.1, false, true)
	check(sound._tracks["a"].get("surface") == "madeira", "actual ray and actor movement")
	sound.update_survivors(actors, records, layout, Vector3.ZERO, 0.1, true, true)
	check(sound._tracks.is_empty(), "pause clears actor tracks")
	for emitter in sound._pool:
		check(not emitter.playing, "pause silences " + emitter.name)
	records.a.status = "downed"
	actor.position.x += 0.9
	sound.update_survivors(actors, records, layout, Vector3.ZERO, 0.1, false, true)
	check(sound._tracks.is_empty(), "downed actor cannot accumulate steps")
	records.a.status = "active"
	sound.update_survivors(actors, records, layout, Vector3.ZERO, 0.1, false, true)
	check(not sound._tracks.a.has("surface"), "resume starts at rest")
	actor.position.x += 0.95
	sound.update_survivors(actors, records, layout, Vector3.ZERO, 0.1, false, true)
	check(sound._tracks.a.get("surface") == "madeira", "first complete stride after resume")
	for emitter in sound._pool: emitter.stop()
	actor.queue_free()
	ground.queue_free()
	var variant := {}
	check(sound._play_step(Vector3(2, 0, 0), "grama", false, false, variant), "play walk")
	var first: int = variant.variant
	check(sound._play_step(Vector3(2, 0, 0), "grama", true, false, variant) and variant.variant != first, "run and no repeat")
	check(sound._pool[1].volume_db > sound._pool[0].volume_db, "run louder")
	for i in range(Profile.POOL_SIZE - 2):
		sound._play_step(Vector3.ZERO, "terra", false, false, {})
	check(not sound._play_step(Vector3.ZERO, "terra", false, false, {}), "pool overflow drops")
	sound.queue_free()
	camera.queue_free()
	await process_frame
	OS.delay_msec(150)
	print("STEPS: %d passed, %d failed" % [passed, failed])
	quit(1 if failed else 0)
