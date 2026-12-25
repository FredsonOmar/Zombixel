extends SceneTree

const Codec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")
const Replication = preload("res://codigo/sistema/campaign_replication.gd")

class MapModel extends RefCounted:
	var document: Dictionary
	func to_dict() -> Dictionary:
		return document

class Enemy extends CharacterBody3D:
	var infected_type: String = "walker"
	var health: float = 50.0
	var active: bool = true
	var knockdown_time: float = 0.0
	var stun_time: float = 0.0
	var attack_pending: bool = false
	var attack_time: float = 0.0
	var alert_state: String = "idle"
	var aim_direction: Vector3 = Vector3.RIGHT
	var facing: int = 1
	var sprite: AnimatedSprite3D
	var status: Label3D

var passed: Array[String] = []
var failed: Array[String] = []

func check(condition: bool, message: String) -> void:
	if condition:
		passed.append(message)
	else:
		failed.append(message)
	print(("PASS " if condition else "FAIL ") + message)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var timing_probe := CharacterBody3D.new()
	Codec._remote_timing(timing_probe, 1000)
	Codec._remote_timing(timing_probe, 1020)
	var regular := Codec._remote_timing(timing_probe, 1150)
	check(is_equal_approx(regular.interval, 150.0) and is_zero_approx(regular.variation), "coalesced packet does not shorten the next cadence sample")
	check(regular.gap == 130, "prediction keeps the actual time since the last packet")
	Codec._remote_timing(timing_probe, 1170)
	var fast := Codec._remote_timing(timing_probe, 1190)
	check(is_equal_approx(fast.interval, 111.5) and fast.gap == 20, "rapid arrivals accumulate into a usable timing sample")
	Codec._remote_timing(timing_probe, 2000)
	var resumed := Codec._remote_timing(timing_probe, 2150)
	check(is_equal_approx(resumed.interval, 150.0) and is_zero_approx(resumed.variation), "long pause resets the cadence sample clock")
	timing_probe.free()
	var model := MapModel.new()
	model.document = {"cells": [1, 2, 3], "name": "small"}
	check(Codec.map_snapshot_payload(model) == model.document, "small map snapshots remain plain dictionaries")
	model.document = {"cells": [], "padding": ""}
	for i in range(12000):
		model.document.cells.append(i)
	var payload: Dictionary = Codec.map_snapshot_payload(model)
	check(payload.get("codec") == "map-deflate-json-v1", "large map snapshots use the existing compression contract")
	var decoded_map: Dictionary = Codec.map_snapshot_document(payload)
	check(decoded_map.cells.size() == model.document.cells.size() and decoded_map.cells[11999] == 11999, "compressed map snapshots round-trip exactly")
	check(Codec.map_snapshot_document({"cells": [1]}).cells == [1], "plain map snapshots still load")
	check(Codec.map_snapshot_document(null).is_empty(), "non-dictionary map payload is rejected")
	check(Codec.map_snapshot_document({"codec": "unknown"}).is_empty(), "unknown map codec is rejected")
	var invalid: Dictionary = payload.duplicate()
	invalid.size = -1
	check(Codec.map_snapshot_document(invalid).is_empty(), "negative map size is rejected")

	var enemy := Enemy.new()
	enemy.set_meta("id", "host-enemy")
	enemy.position = Vector3(4, 0, -7)
	enemy.velocity = Vector3(1, 2, 3)
	enemy.sprite = AnimatedSprite3D.new()
	enemy.sprite.sprite_frames = SpriteFrames.new()
	for animation: String in ["idle_south", "walk_south"]:
		enemy.sprite.sprite_frames.add_animation(animation)
		enemy.sprite.sprite_frames.add_frame(animation, PlaceholderTexture2D.new(), 0, 2)
	enemy.sprite.play("walk_south")
	enemy.sprite.set_frame_and_progress(1, 0.25)
	enemy.sprite.position = Vector3(0.5, 1.0, 0.0)
	enemy.sprite.modulate = Color(0.2, 0.4, 0.6, 0.8)
	enemy.status = Label3D.new()
	enemy.status.text = "alert"
	enemy.status.visible = true
	enemy.add_child(enemy.sprite)
	enemy.add_child(enemy.status)
	var snapshot: Dictionary = Codec.enemy_snapshot(enemy)
	check(snapshot.id == "host-enemy" and snapshot.position == enemy.position, "enemy snapshot preserves identity and host position")
	check(is_equal_approx(snapshot.tint[0], 0.2) and is_equal_approx(snapshot.tint[1], 0.4) and is_equal_approx(snapshot.tint[2], 0.6) and is_equal_approx(snapshot.tint[3], 0.8) and snapshot.animation == "walk_south" and int(snapshot.frame) == enemy.sprite.frame, "enemy snapshot preserves appearance and animation")
	var restored := Enemy.new()
	restored.sprite = AnimatedSprite3D.new()
	restored.sprite.sprite_frames = enemy.sprite.sprite_frames
	restored.status = Label3D.new()
	restored.status.position.y = 1.5
	restored.infected_type = "special"
	restored.add_child(restored.sprite)
	restored.add_child(restored.status)
	Codec.apply_enemy_snapshot(restored, snapshot)
	check(restored.position == enemy.position and restored.sprite.modulate == enemy.sprite.modulate and restored.status.text == "alert", "enemy snapshot restores host presentation")
	check(restored.sprite.animation == "walk_south" and restored.sprite.frame == int(snapshot.frame) and is_equal_approx(restored.sprite.frame_progress, enemy.sprite.frame_progress), "enemy snapshot restores exact animation timing")
	check(not restored.is_physics_processing() and restored.status.visible, "enemy snapshot restores client authority and status visibility")
	var fallback: Dictionary = snapshot.duplicate()
	fallback.animation = "missing"
	restored.sprite.play("idle_south")
	Codec.apply_enemy_snapshot(restored, fallback)
	check(restored.sprite.animation == "idle_south", "missing enemy animation preserves the previous presentation")
	fallback.erase("status_visible")
	Codec.apply_enemy_snapshot(restored, fallback)
	check(not restored.status.visible, "special enemy status defaults to hidden")

	var record: Dictionary = {"identity": "ab".repeat(16), "token": "cd".repeat(32)}
	check(Codec.credential_data_valid({"127.0.0.1:7777": record}), "valid endpoint credentials are accepted")
	check(not Codec.credential_data_valid({"localhost:7777": record}), "non-IP credentials are rejected")
	check(not Codec.credential_data_valid({"127.0.0.1:70000": record}), "out-of-range credential ports are rejected")
	check(not Codec.credential_data_valid({"127.0.0.1:07777": record}), "non-canonical credential ports are rejected")
	check(not Codec.credential_data_valid({"127.0.0.1:7777": {"identity": "ab", "token": record.token}}), "short credential identities are rejected")
	_check_recipient_projection()
	_check_entity_batch()
	_check_spatial_batch()
	_check_remote_blend(restored, snapshot)
	_check_adaptive_blend(restored, snapshot)
	var floor := _test_world_box(Vector3(4, -0.25, -7), Vector3(20, 0.5, 20))
	await physics_frame
	await physics_frame
	_check_prediction(restored, snapshot)
	await _check_obstacle_prediction(restored, snapshot, floor)
	await _check_visual_budget(restored, snapshot)
	await _check_visual_admission(restored, snapshot)
	await _check_redundant_snapshots(restored, snapshot)
	enemy.free()
	restored.free()
	print("RESULT ", JSON.stringify({"failed": failed, "passed": passed}))
	quit(1 if not failed.is_empty() else 0)

func _check_remote_blend(replica: Enemy, initial: Dictionary) -> void:
	var shadow := Node3D.new()
	shadow.name = "GroundingShadow"
	shadow.position.y = 0.035
	replica.add_child(shadow)
	var claw := Sprite3D.new()
	claw.position = Vector3(0.42, 0.65, 0)
	replica.add_child(claw)
	root.add_child(replica)
	var state := initial.duplicate(true)
	Codec.apply_enemy_snapshot(replica, state)
	var start: Vector3 = replica.sprite.global_position
	state.position += Vector3(0.6, 0, 0)
	Codec.apply_enemy_snapshot(replica, state)
	check(replica.position == state.position and not replica.is_physics_processing(), "remote collision position is authoritative immediately")
	check(replica.sprite.global_position.is_equal_approx(start) and is_equal_approx(shadow.position.x, -0.6) and is_equal_approx(replica.status.position.x, -0.6) and is_equal_approx(replica.status.position.y, 1.5), "small movement keeps sprite shadow and label continuous")
	check(claw.position.is_equal_approx(Vector3(-0.18, 0.65, 0)), "special infected claws follow the same visual correction")
	if not replica.has_meta("coop_visual_blend"):
		check(false, "presentation tween exists")
		return
	var tween: Tween = replica.get_meta("coop_visual_blend")
	tween.custom_step(0.06)
	check(is_equal_approx(replica.sprite.global_position.x, start.x + 0.3), "halfway interpolation advances half the correction")
	var midway: Vector3 = replica.sprite.global_position
	state.position += Vector3(0.3, 0, 0)
	Codec.apply_enemy_snapshot(replica, state)
	check(not tween.is_valid() and replica.sprite.global_position.is_equal_approx(midway), "rapid replacement cancels old tween without visual jump")
	var next: Tween = replica.get_meta("coop_visual_blend")
	next.custom_step(0.13)
	check(replica.sprite.position.is_equal_approx(state.sprite_position) and is_zero_approx(shadow.position.x) and is_zero_approx(replica.status.position.x), "blend converges exactly without prediction drift")
	state.position += Vector3(10, 0, 0)
	Codec.apply_enemy_snapshot(replica, state)
	check(replica.sprite.position == state.sprite_position and not replica.has_meta("coop_visual_blend"), "large correction snaps without trailing across terrain")
	state.position += Vector3(0.3, 0, 0)
	state.knockdown_time = 3.0
	state.sprite_position.y = 0.28
	Codec.apply_enemy_snapshot(replica, state)
	check(replica.sprite.position == state.sprite_position and replica.knockdown_time == 3.0 and not replica.has_meta("coop_visual_blend"), "knockdown and pose apply immediately")
	state.knockdown_time = 0.0
	Codec.apply_enemy_snapshot(replica, state)
	state.position += Vector3(0.2, 1, 0)
	Codec.apply_enemy_snapshot(replica, state)
	check(replica.sprite.position == state.sprite_position and not replica.has_meta("coop_visual_blend"), "vertical level change snaps immediately")
	state.position += Vector3(0.2, 0, 0)
	state.attack_time = 0.2
	Codec.apply_enemy_snapshot(replica, state)
	check(replica.sprite.position == state.sprite_position and not replica.has_meta("coop_visual_blend"), "attack recovery never delays combat presentation")

func _check_adaptive_blend(replica: Enemy, initial: Dictionary) -> void:
	if replica.has_meta("coop_snapshot_timing"):
		replica.remove_meta("coop_snapshot_timing")
	var state := initial.duplicate(true)
	# Keep the older codec test runnable for a meaningful red result.
	if not replica.has_meta("coop_visual_blend"):
		pass
	var codec_script = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	if not codec_script.has_method("_remote_timing"):
		check(false, "adaptive arrival timing API exists")
		return
	codec_script.apply_enemy_snapshot(replica, state, 1000)
	codec_script.apply_enemy_snapshot(replica, state, 1150)
	check(is_equal_approx(replica.get_meta("coop_snapshot_timing").seconds, 0.12), "regular 150ms cadence retains default interpolation")
	var start := replica.sprite.global_position
	state.position += Vector3(0.6, 0, 0)
	codec_script.apply_enemy_snapshot(replica, state, 1550)
	var timing: Dictionary = replica.get_meta("coop_snapshot_timing")
	var duration: float = timing.seconds
	check(duration > 0.12 and duration <= 0.30 and timing.variation > 0.0, "irregular arrival increases bounded presentation correction duration")
	check(replica.position == state.position and replica.sprite.global_position.is_equal_approx(start), "adaptive correction preserves immediate authoritative body and continuous render")
	if replica.has_meta("coop_visual_blend"):
		var tween: Tween = replica.get_meta("coop_visual_blend")
		tween.custom_step(duration * 0.5)
		check(is_equal_approx(replica.sprite.global_position.x, start.x + 0.3), "adaptive tween reaches half correction at half measured duration")
		var midway := replica.sprite.global_position
		codec_script.apply_enemy_snapshot(replica, state, 1555)
		check(replica.get_meta("coop_visual_blend") == tween and replica.sprite.global_position.is_equal_approx(midway), "duplicate position keeps existing correction instead of restarting")
		check(is_equal_approx(replica.get_meta("coop_snapshot_timing").seconds, duration), "coalesced arrivals do not distort timing estimator")
		tween.custom_step(duration)
		check(replica.sprite.position.is_equal_approx(state.sprite_position), "retained tween converges without extending correction")
	else:
		check(false, "adaptive presentation tween exists")
	state.position += Vector3(0.4, 0, 0)
	codec_script.apply_enemy_snapshot(replica, state, 2500)
	check(replica.get_meta("coop_snapshot_timing").reset and not replica.has_meta("coop_visual_blend") and replica.sprite.position == state.sprite_position, "long interruption resets estimator and snaps to fresh state")
	var t := 2500
	for i in range(8):
		t += 40
		codec_script.apply_enemy_snapshot(replica, state, t)
	var fast_duration: float = replica.get_meta("coop_snapshot_timing").seconds
	check(fast_duration >= 0.08 and fast_duration < 0.12, "rapid stable arrivals shorten correction with minimum floor")
	for i in range(8):
		t += 500
		codec_script.apply_enemy_snapshot(replica, state, t)
	check(is_equal_approx(replica.get_meta("coop_snapshot_timing").seconds, 0.30), "slow stable arrivals respect maximum correction duration")
	state.position += Vector3(0.3, 0, 0)
	state.health -= 5
	codec_script.apply_enemy_snapshot(replica, state, t + 150)
	check(not replica.has_meta("coop_visual_blend") and replica.health == state.health and replica.sprite.position == state.sprite_position, "damage transition bypasses adaptive interpolation")

func _check_prediction(replica: Enemy, initial: Dictionary) -> void:
	var codec = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	if not codec.has_method("_remote_prediction"):
		check(false, "bounded prediction API exists")
		return
	var timing := {"gap": 150, "variation": 0.0, "reset": false}
	var lead: Vector3 = codec._remote_prediction(Vector3(0.3, 0, 0), Vector3(2, 0, 0), Vector3(2, 0, 0), timing)
	check(lead.is_equal_approx(Vector3(0.12, 0, 0)), "consistent measured velocity predicts a short horizontal lead")
	check(codec._remote_prediction(Vector3(0.9, 0, 0), Vector3(6, 0, 0), Vector3(6, 0, 0), timing).is_equal_approx(Vector3(0.18, 0, 0)), "fast movement respects hard lead distance")
	check(codec._remote_prediction(Vector3.ZERO, Vector3.RIGHT, Vector3.RIGHT, timing) == Vector3.ZERO, "velocity alone cannot cause prediction against blocked movement")
	check(codec._remote_prediction(Vector3(0.3, 0, 0), Vector3.LEFT * 2, Vector3.RIGHT * 2, timing) == Vector3.ZERO, "direction reversal rejects extrapolation")
	check(codec._remote_prediction(Vector3(0.3, 0.1, 0), Vector3.RIGHT * 2, Vector3.RIGHT * 2, timing) == Vector3.ZERO, "vertical movement never extrapolates")
	check(codec._remote_prediction(Vector3(0.3, 0, 0), Vector3.RIGHT * 2, Vector3.RIGHT * 2, {"gap": 400, "variation": 100.0, "reset": false}) == Vector3.ZERO, "irregular or stale arrival rejects extrapolation")
	var state := initial.duplicate(true)
	state.velocity = Vector3(2, 0, 0)
	state.alert_state = "investigate"
	state.attack_time = 0.0
	state.attack_pending = false
	state.knockdown_time = 0.0
	state.stun_time = 0.0
	replica.remove_meta("coop_snapshot_timing")
	codec.apply_enemy_snapshot(replica, state, 10000)
	codec.apply_enemy_snapshot(replica, state, 10150)
	var start := replica.sprite.global_position
	state.position += Vector3(0.3, 0, 0)
	codec.apply_enemy_snapshot(replica, state, 10300)
	check(replica.position == state.position and replica.sprite.global_position.is_equal_approx(start), "prediction starts continuously without moving authoritative body")
	if not replica.has_meta("coop_visual_prediction") or not replica.has_meta("coop_visual_blend"):
		check(false, "stable motion creates bounded prediction tween")
		return
	var tween: Tween = replica.get_meta("coop_visual_blend")
	var duration: float = replica.get_meta("coop_snapshot_timing").seconds
	tween.custom_step(duration + 0.001)
	check(replica.sprite.position.is_equal_approx(state.sprite_position + lead), "visual lead reaches expected bounded offset")
	var shadow: Node3D = replica.get_node("GroundingShadow")
	check(is_equal_approx(shadow.position.x, lead.x) and is_equal_approx(replica.status.position.x, lead.x), "shadow and label track predicted visual lead")
	codec.apply_enemy_snapshot(replica, state, 10310)
	check(replica.get_meta("coop_visual_blend") == tween, "duplicate sample does not extend prediction deadline")
	tween.custom_step(0.2)
	check(replica.position == state.position and replica.sprite.position.is_equal_approx(state.sprite_position) and is_zero_approx(shadow.position.x), "prediction expires and returns to authority without another packet")
	state.position += Vector3(0.3, 0, 0)
	codec.apply_enemy_snapshot(replica, state, 10460)
	check(replica.has_meta("coop_visual_prediction"), "fresh consistent movement re-enables prediction")
	state.velocity = Vector3.ZERO
	codec.apply_enemy_snapshot(replica, state, 10470)
	check(not replica.has_meta("coop_visual_prediction"), "stop cancels outstanding prediction")
	state.velocity = Vector3(2, 0, 0)
	codec.apply_enemy_snapshot(replica, state, 10620)
	state.position += Vector3(0.3, 0, 0)
	state.attack_pending = true
	codec.apply_enemy_snapshot(replica, state, 10770)
	check(not replica.has_meta("coop_visual_prediction") and not replica.has_meta("coop_visual_blend") and replica.sprite.position == state.sprite_position, "attack cancels prediction and snaps immediately")

func _test_world_box(point: Vector3, dimensions: Vector3, layer: int = 1) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = layer
	body.collision_mask = 0
	body.position = point
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = dimensions
	shape.shape = box
	body.add_child(shape)
	root.add_child(body)
	return body

func _check_obstacle_prediction(replica: Enemy, initial: Dictionary, floor: StaticBody3D) -> void:
	var codec = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	if not codec.has_method("_visual_path_clear"):
		check(false, "obstacle-aware prediction API exists")
		floor.free()
		return
	var state := initial.duplicate(true)
	state.velocity = Vector3(2, 0, 0)
	state.alert_state = "investigate"
	state.attack_pending = false
	state.attack_time = 0.0
	state.knockdown_time = 0.0
	state.stun_time = 0.0
	codec.apply_enemy_snapshot(replica, state, 20000)
	await physics_frame
	await physics_frame
	check(codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "flat supported free space permits visual prediction")
	var wall := _test_world_box(state.position + Vector3(0.36, 0.5, 0), Vector3(0.04, 1.0, 2.0))
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "capsule detects wall before visual lead crosses it")
	check(codec._visual_path_clear(replica, Vector3.ZERO, Vector3(-0.18, 0, 0), true), "clear direction remains available beside wall")
	var previous := state.duplicate(true)
	previous.position -= Vector3(0.3, 0, 0)
	codec.apply_enemy_snapshot(replica, previous, 20150)
	codec.apply_enemy_snapshot(replica, state, 20300)
	check(not replica.has_meta("coop_visual_prediction") and replica.position == state.position, "blocked lead is rejected without changing authority")
	if replica.has_meta("coop_visual_blend"):
		var tween: Tween = replica.get_meta("coop_visual_blend")
		tween.custom_step(0.4)
	check(replica.sprite.position.is_equal_approx(state.sprite_position), "blocked prediction still converges to authoritative pose")
	wall.free()
	# A wall between two confirmed positions must cancel the render correction.
	var divider := _test_world_box(state.position + Vector3(-0.5, 0.5, 0), Vector3(0.04, 1.0, 2.0))
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3(-1, 0, 0), Vector3.ZERO), "sweep detects obstacle between non-overlapping endpoints")
	previous.position = state.position - Vector3(1, 0, 0)
	codec.apply_enemy_snapshot(replica, previous, 21000)
	codec.apply_enemy_snapshot(replica, state, 21150)
	check(not replica.has_meta("coop_visual_blend") and replica.sprite.position == state.sprite_position, "obstructed correction snaps rather than sweeping through wall")
	divider.free()
	floor.free()
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "missing streamed ground disables speculative lead")
	var ledge := _test_world_box(state.position + Vector3(-0.45, -0.25, 0), Vector3(1.0, 0.5, 2.0))
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "prediction cannot leave known ground at ledge")
	ledge.free()
	await physics_frame
	await physics_frame
	var flat := _test_world_box(state.position + Vector3(0, -0.25, 0), Vector3(4, 0.5, 4))
	var actor := _test_world_box(state.position + Vector3(0.36, 0.5, 0), Vector3(0.04, 1, 2), 2)
	await physics_frame
	await physics_frame
	check(codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "other actor collision layers do not block static-world check")
	actor.free()
	flat.free()
	var lower := _test_world_box(state.position + Vector3(-0.45, -0.25, 0), Vector3(1.0, 0.5, 2.0))
	var upper := _test_world_box(state.position + Vector3(0.55, -0.40, 0), Vector3(1.0, 0.5, 2.0))
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "ground height discontinuity beyond tolerance rejects visual lead")
	lower.free()
	upper.free()

func _check_visual_budget(replica: Enemy, initial: Dictionary) -> void:
	var codec = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	if not codec.has_method("get_visual_query_stats"):
		check(false, "visual physics budget API exists")
		return
	var state := initial.duplicate(true)
	state.velocity = Vector3.ZERO
	state.attack_pending = false
	state.attack_time = 0.0
	state.knockdown_time = 0.0
	state.stun_time = 0.0
	codec.apply_enemy_snapshot(replica, state, 30000)
	var floor := _test_world_box(state.position + Vector3(0, -0.25, 0), Vector3(8, 0.5, 8))
	await physics_frame
	await physics_frame
	await process_frame
	await process_frame
	var start_stats: Dictionary = codec.get_visual_query_stats()
	check(start_stats.physics_queries == 0, "new render frame starts with empty query budget")
	var prediction_ok := 0
	for i in range(50):
		if codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true):
			prediction_ok += 1
	var correction_ok := 0
	for i in range(50):
		if codec._visual_path_clear(replica, Vector3(-0.3, 0, 0), Vector3.ZERO):
			correction_ok += 1
	var stats: Dictionary = codec.get_visual_query_stats()
	check(prediction_ok == 16 and stats.prediction_paths == 16 and stats.prediction_denied == 34, "prediction path quota limits bursts")
	check(correction_ok == 32 and stats.correction_paths == 32 and stats.correction_denied == 18, "ordinary corrections retain independent quota")
	check(stats.physics_queries == 288, "100 path requests make at most 288 physics queries")
	if stats.has("path_usec"):
		check(stats.path_usec > 0, "path timing measures actual collision query work")
	print("VISUAL_QUERY_BUDGET ", JSON.stringify(stats))
	stats.physics_queries = -1
	check(codec.get_visual_query_stats().physics_queries == 288, "query statistics are detached from internal counters")
	state.position += Vector3(0.3, 0, 0)
	codec.apply_enemy_snapshot(replica, state, 30150)
	check(replica.position == state.position and replica.sprite.position == state.sprite_position and not replica.has_meta("coop_visual_blend"), "exhausted correction budget falls back to exact authoritative pose")
	check(codec.get_visual_query_stats().physics_queries == 288, "exhausted budget performs no additional physics query")
	await process_frame
	await process_frame
	check(codec.get_visual_query_stats().physics_queries == 0 and codec.get_visual_query_stats().frame > start_stats.frame, "next frame replenishes both quotas")
	if stats.has("path_usec"):
		check(codec.get_visual_query_stats().path_usec == 0, "new render frame clears elapsed path work")
	check(codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "prediction resumes after budget reset")
	var wall := _test_world_box(state.position + Vector3(0.36, 0.5, 0), Vector3(0.04, 1, 2))
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "reused resources still query newly added wall")
	check(codec._visual_path_clear(replica, Vector3.ZERO, Vector3(-0.18, 0, 0), true), "previous blocked sweep does not contaminate next query")
	# Change the actual actor shape, then remove it. Scratch dimensions must
	# follow the current actor instead of inheriting the previous query.
	var shape_node := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.08
	shape.height = 0.8
	shape_node.shape = shape
	shape_node.position.y = 0.4
	replica.add_child(shape_node)
	await physics_frame
	await physics_frame
	check(codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "reused query respects smaller actor capsule")
	shape_node.free()
	await physics_frame
	await physics_frame
	check(not codec._visual_path_clear(replica, Vector3.ZERO, Vector3(0.18, 0, 0), true), "fallback capsule dimensions restore after actor shape removal")
	wall.free()
	floor.free()

func _check_visual_admission(replica: Enemy, initial: Dictionary) -> void:
	var codec = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	if not codec.has_method("push_visual_admission"):
		check(false, "scoped visual admission API exists")
		return
	var state := initial.duplicate(true)
	state.velocity = Vector3.RIGHT * 2
	state.alert_state = "investigate"
	state.attack_pending = false
	state.attack_time = 0.0
	state.knockdown_time = 0.0
	state.stun_time = 0.0
	codec.apply_enemy_snapshot(replica, state, 40000)
	var floor := _test_world_box(state.position + Vector3(0, -0.25, 0), Vector3(8, 0.5, 8))
	await physics_frame
	await physics_frame
	await process_frame
	await process_frame
	var previous: Dictionary = codec.push_visual_admission({"correction": {}, "prediction": {}})
	state.position.x += 0.3
	codec.apply_enemy_snapshot(replica, state, 40150)
	check(replica.position == state.position and replica.sprite.position == state.sprite_position and codec.get_visual_query_stats().physics_queries == 0, "unselected actor receives exact state without collision queries")
	var outer: Dictionary = codec.push_visual_admission({"correction": {state.id: true}, "prediction": {}})
	state.position.x += 0.3
	codec.apply_enemy_snapshot(replica, state, 40300)
	check(replica.has_meta("coop_visual_blend") and not replica.has_meta("coop_visual_prediction") and codec.get_visual_query_stats().prediction_paths == 0, "correction-only actor cannot spend prediction quota")
	codec.restore_visual_admission(outer)
	check(not codec._visual_admitted(state, false), "nested admission restores outer dispatch scope")
	codec.restore_visual_admission(previous)
	check(codec._visual_admitted(state, false) and codec._visual_admitted(state, true), "standalone application is unaffected after scope restoration")
	var inner: Dictionary = codec.push_visual_admission({"correction": {state.id: true}, "prediction": {state.id: true}})
	if replica.has_meta("coop_visual_blend"):
		var tween: Tween = replica.get_meta("coop_visual_blend")
		tween.custom_step(0.5)
	state.position.x += 0.3
	codec.apply_enemy_snapshot(replica, state, 40450)
	check(replica.has_meta("coop_visual_prediction") and codec.get_visual_query_stats().prediction_paths == 2, "selected actor spends exactly two prediction path reservations")
	codec.restore_visual_admission(inner)
	floor.free()

func _check_redundant_snapshots(replica: Enemy, initial: Dictionary) -> void:
	var codec = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	if not codec.has_method("_visuals_settled"):
		check(false, "settled snapshot fast path exists")
		return
	var state := initial.duplicate(true)
	state.velocity = Vector3.ZERO
	state.attack_pending = false
	state.attack_time = 0.0
	state.stun_time = 0.0
	state.knockdown_time = 0.0
	codec.apply_enemy_snapshot(replica, state, 50000)
	await process_frame
	await process_frame
	# Settle the locally advancing animation once before measuring.
	codec.apply_enemy_snapshot(replica, state, 50150)
	var start: Dictionary = codec.get_visual_query_stats()
	for i in range(100):
		codec.apply_enemy_snapshot(replica, state, 50300 + i * 150)
	var result: Dictionary = codec.get_visual_query_stats()
	check(result.enemy_samples - start.enemy_samples == 100 and result.settled_skips - start.settled_skips == 100, "100 identical settled snapshots bypass visual target rebuild")
	check(result.field_writes == start.field_writes and result.animation_writes == start.animation_writes and result.visual_position_writes == start.visual_position_writes, "identical settled samples perform no redundant presentation or actor field writes")
	check(result.physics_queries == start.physics_queries, "settled snapshots require no obstacle queries")
	print("SETTLED_SNAPSHOT_WRITES ", JSON.stringify({"samples": result.enemy_samples - start.enemy_samples, "skipped": result.settled_skips - start.settled_skips, "field_writes": result.field_writes - start.field_writes, "animation_writes": result.animation_writes - start.animation_writes, "visual_position_writes": result.visual_position_writes - start.visual_position_writes}))
	# The wire state is unchanged, but the local replica may have drifted.
	replica.health -= 1
	replica.status.text = "local drift"
	replica.sprite.set_frame_and_progress(int(state.frame), 0.8)
	replica.set_physics_process(true)
	var shadow: Node3D = replica.get_node("GroundingShadow")
	shadow.position.x += 0.1
	codec.apply_enemy_snapshot(replica, state, 65300)
	check(replica.health == state.health and replica.status.text == state.status and not replica.is_physics_processing(), "unchanged wire state repairs local actor drift")
	check(is_equal_approx(replica.sprite.frame_progress, state.frame_progress), "unchanged wire state repairs local animation drift")
	check(is_zero_approx(shadow.position.x), "settled path detects and repairs attachment drift")
	var claw := Sprite3D.new()
	claw.position = Vector3(0.12, 0.8, 0)
	replica.add_child(claw)
	codec.apply_enemy_snapshot(replica, state, 65450)
	check(claw.has_meta("coop_base_position") and claw.position.is_equal_approx(Vector3(0.12, 0.8, 0)), "new attachment receives a base pose instead of being ignored")
	state.position.x += 0.3
	state.health -= 5
	state.attack_pending = true
	state.sprite_position.y -= 0.1
	state.status = "attack"
	codec.apply_enemy_snapshot(replica, state, 65600)
	check(replica.position == state.position and replica.health == state.health and replica.attack_pending and replica.sprite.position == state.sprite_position and replica.status.text == "attack", "changed combat and pose fields apply immediately after identical snapshots")
	claw.free()

func _batch_enemy(id: String, point: Vector3) -> Enemy:
	var actor := Enemy.new()
	actor.set_meta("id", id)
	actor.position = point
	actor.sprite = AnimatedSprite3D.new()
	actor.sprite.sprite_frames = SpriteFrames.new()
	actor.status = Label3D.new()
	actor.add_child(actor.sprite)
	actor.add_child(actor.status)
	return actor

func _check_entity_batch() -> void:
	var replication = load("res://codigo/sistema/campaign_replication.gd")
	if not replication.has_method("prepare_entity_batch"):
		check(false, "shared entity capture API exists")
		return
	var enemies: Array[CharacterBody3D] = []
	for i in range(80):
		enemies.append(_batch_enemy("batch_%03d" % i, Vector3(i, 0, 0)))
	var distant := _batch_enemy("distant", Vector3(400, 0, 0))
	var boundary := _batch_enemy("boundary", Vector3(160, 0, 0))
	var invisible := _batch_enemy("invisible", Vector3(1000, 0, 0))
	enemies.append_array([distant, boundary, invisible])
	var survivors := {"alice": enemies[0], "bob": distant}
	# Visibility must follow campaign record positions, not render positions.
	var players := {"alice": {"position": Vector3.ZERO, "status": "alive"}, "bob": {"position": Vector3(400, 0, 0), "status": "alive"}}
	var weapons := {}
	for id in ["near", "far", "taken"]:
		var find := Node3D.new()
		find.set_meta("kind", "axe")
		find.position = Vector3(400, 0, 0) if id == "far" else Vector3(10, 0, 0)
		weapons[id] = find
	var taken := {"taken": true}
	var observers: Array[Vector3] = [Vector3.ZERO, Vector3(2, 0, 0), Vector3(4, 0, 0), Vector3(6, 0, 0), Vector3(8, 0, 0), Vector3(10, 0, 0), Vector3(400, 0, 0)]
	var batch: Dictionary = replication.prepare_entity_batch(observers, players, survivors, enemies, weapons, taken)
	check(batch.infected.size() == 82 and batch.survivors.size() == 2 and batch.weapon_finds.size() == 2, "capture includes only union of visible entities and untaken weapons")
	var projections: Array = []
	var legacy_captures := 0
	var equal := true
	for i in range(observers.size()):
		var expected := {"position": observers[i], "identity": str(i), "private": {"inventory": [i]}, "survivors": [], "infected": [], "weapon_finds": []}
		var actual := expected.duplicate(true)
		Replication.add_entities(expected, players, survivors, enemies, weapons, taken)
		legacy_captures += expected.infected.size()
		equal = equal and replication.add_prepared_entities(actual, batch) and var_to_bytes(actual) == var_to_bytes(expected)
		projections.append(actual)
	check(equal, "all seven prepared projections match individual capture byte for byte")
	check(legacy_captures > batch.infected.size() * 5, "overlapping observers reduce infected record captures by more than fivefold")
	print("ENTITY_BATCH_CAPTURE ", JSON.stringify({"observers": observers.size(), "individual": legacy_captures, "shared": batch.infected.size()}))
	var first: Dictionary = projections[0]
	var last: Dictionary = projections.back()
	check(first.infected.size() == 80 and last.infected.size() == 1 and last.infected[0].id == "distant", "distant and exact radius boundary entities stay excluded")
	check(first.weapon_finds.size() == 1 and first.weapon_finds[0].id == "near" and last.weapon_finds.size() == 1 and last.weapon_finds[0].id == "far", "weapon visibility stays recipient specific")
	first.infected[0].tint[0] = 0.125
	first.survivors[0].health = -1
	check(projections[1].infected[0].tint[0] != 0.125 and batch.infected[0].record.tint[0] != 0.125 and projections[1].survivors[0].health == 50, "recipient mutation cannot alter batch or other projections")
	check(first.private.inventory == [0] and last.private.inventory == [6] and not batch.has("private"), "batch does not contain or replace recipient private fields")
	enemies[0].health = 17
	var newer: Dictionary = replication.prepare_entity_batch(observers, players, survivors, enemies, weapons, taken)
	check(batch.infected[0].record.health == 50 and newer.infected[0].record.health == 17, "fresh batch observes changes without mutating earlier capture")
	var unknown := {"position": Vector3(500, 0, 0), "survivors": [], "infected": [], "weapon_finds": []}
	check(not replication.add_prepared_entities(unknown, batch) and unknown.infected.is_empty(), "unregistered observer cannot use an incomplete batch")
	var none: Array[Vector3] = []
	check(replication.prepare_entity_batch(none, players, survivors, enemies, weapons, taken).is_empty(), "empty observation batch rejected")
	for actor in enemies:
		actor.free()
	for find in weapons.values():
		find.free()

func _check_spatial_batch() -> void:
	var replication = load("res://codigo/sistema/campaign_replication.gd")
	if not replication.has_method("_observer_grid"):
		check(false, "spatial observer index exists")
		return
	var observers: Array[Vector3] = []
	var enemies: Array[CharacterBody3D] = []
	for i in range(7):
		var center := Vector3((i - 3) * 1200 - 1, 0, -161)
		observers.append(center)
		for j in range(40):
			enemies.append(_batch_enemy("cluster_%d_%d" % [i, j], center + Vector3(j * 3 - 60, 0, j % 8)))
		enemies.append(_batch_enemy("edge_%d" % i, center + Vector3(160, 0, 0)))
		enemies.append(_batch_enemy("height_%d" % i, center + Vector3(0, 161, 0)))
	for i in range(140):
		enemies.append(_batch_enemy("remote_%d" % i, Vector3(i * 15, 0, 4000)))
	var batch: Dictionary = replication.prepare_entity_batch(observers, {}, {}, enemies, {}, {})
	var legacy_checks := 0
	for enemy in enemies:
		for observer in observers:
			legacy_checks += 1
			if enemy.position.distance_squared_to(observer) < Replication.ACTOR_RADIUS_SQUARED:
				break
	legacy_checks += batch.infected.size() * observers.size()
	var exact := true
	for observer in observers:
		var expected := {"position": observer, "survivors": [], "infected": [], "weapon_finds": []}
		var actual := expected.duplicate(true)
		Replication.add_entities(expected, {}, {}, enemies, {}, {})
		exact = exact and replication.add_prepared_entities(actual, batch) and var_to_bytes(actual) == var_to_bytes(expected) and actual.infected.size() == 40
	check(exact, "spatial memberships match brute-force order and exact three-dimensional radius")
	check(batch.infected.size() == 280 and batch.spatial_stats.points == enemies.size(), "spatial capture excludes remote actors and strict radius boundaries")
	check(batch.spatial_stats.distance_checks < legacy_checks / 4, "dispersed horde uses less than one quarter of previous distance comparisons")
	print("SPATIAL_BATCH_WORK ", JSON.stringify({"entities": enemies.size(), "observers": observers.size(), "v21_checks": legacy_checks, "v22_checks": batch.spatial_stats.distance_checks, "cells": batch.spatial_stats.cells}))
	var same: Array[Vector3] = [observers[0], observers[0]]
	var duplicate_batch: Dictionary = replication.prepare_entity_batch(same, {}, {}, enemies, {}, {})
	check(duplicate_batch.membership[0] == duplicate_batch.membership[1] and duplicate_batch.infected.size() == 40, "duplicate observer positions preserve identical membership without duplicate captures")
	var huge := Vector3(200000000, 0, -200000000)
	var huge_observers: Array[Vector3] = [huge, observers[0]]
	var huge_actor := _batch_enemy("huge", huge)
	enemies.append(huge_actor)
	var fallback: Dictionary = replication.prepare_entity_batch(huge_observers, {}, {}, enemies, {}, {})
	var projected := {"position": huge, "survivors": [], "infected": [], "weapon_finds": []}
	check(fallback.spatial_stats.cells == 0 and replication.add_prepared_entities(projected, fallback) and projected.infected.size() == 1 and projected.infected[0].id == "huge", "extreme coordinates fall back to exact linear visibility")
	for actor in enemies:
		actor.free()

func _check_recipient_projection() -> void:
	var campaign = load("res://codigo/sistema/campaign_state.gd").new()
	campaign.setup(812)
	var owner_id := "a".repeat(32)
	var other_id := "b".repeat(32)
	var owner: Dictionary = campaign.add_player(owner_id)
	var other: Dictionary = campaign.add_player(other_id)
	owner.session.xp = 9
	other.session.xp = 25
	var box: String = campaign.layout.containers.keys()[0]
	campaign.set_position(owner_id, campaign.layout.containers[box].position)
	var snapshot := Replication.build_for(campaign, owner_id, 2)
	check(snapshot.identity == owner_id and snapshot.session.state.xp == 9 and snapshot.magazine == 2 and snapshot.personal_containers.has(box), "recipient projection includes only the owner's session and nearby private loot")
	if snapshot.personal_containers.has(box):
		snapshot.personal_containers[box].remaining.clear()
		check(not owner.loot[box].remaining.is_empty() and not other.loot[box].remaining.is_empty(), "changing projected loot leaves both players' live ledgers intact")
	check(Replication.read_header(snapshot, other_id, campaign.GENERATION_VERSION).is_empty() and not Replication.read_header(snapshot, owner_id, campaign.GENERATION_VERSION).is_empty(), "replica header accepts only its designated recipient")
	var declared_owners := [other_id]
	snapshot.ally_owners = declared_owners
	check(Replication.read_allies(snapshot, campaign.layout, owner_id, []) != null and declared_owners == [other_id], "legacy ally defaults include the recipient without changing the received owner list")
