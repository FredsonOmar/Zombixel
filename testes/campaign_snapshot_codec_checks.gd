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
	var status: Label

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
	enemy.status = Label.new()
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
	restored.status = Label.new()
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
	enemy.free()
	restored.free()
	print("RESULT ", JSON.stringify({"failed": failed, "passed": passed}))
	quit(1 if not failed.is_empty() else 0)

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
