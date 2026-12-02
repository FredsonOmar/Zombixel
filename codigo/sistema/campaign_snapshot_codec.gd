extends RefCounted

const MAX_MAP_SNAPSHOT_BYTES: int = 16777216

static func _bounded_integer(value: Variant, minimum: int, maximum: int) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value >= minimum and value <= maximum and float(value) == floor(float(value))

static func map_snapshot_payload(model: RefCounted) -> Dictionary:
	var document: Dictionary = model.to_dict()
	if var_to_bytes(document).size() < 32768: return document
	var encoded: PackedByteArray = JSON.stringify(document, "", true, true).to_utf8_buffer()
	if encoded.size() > MAX_MAP_SNAPSHOT_BYTES:
		push_error("Conhecimento cartográfico excedeu o limite de sincronização descompactada.")
		return {}
	return {"codec": "map-deflate-json-v1", "size": encoded.size(), "bytes": encoded.compress(FileAccess.COMPRESSION_DEFLATE)}

static func map_snapshot_document(payload: Variant) -> Dictionary:
	if not payload is Dictionary: return {}
	if not payload.has("codec"): return payload
	if payload.size() != 3 or payload.codec != "map-deflate-json-v1" or not _bounded_integer(payload.get("size"), 1, MAX_MAP_SNAPSHOT_BYTES) or not payload.get("bytes") is PackedByteArray: return {}
	var decoded: PackedByteArray = payload.bytes.decompress(int(payload.size), FileAccess.COMPRESSION_DEFLATE)
	if decoded.size() != int(payload.size): return {}
	var parser := JSON.new()
	if parser.parse(decoded.get_string_from_utf8()) != OK or not parser.data is Dictionary: return {}
	return parser.data

static func enemy_snapshot(enemy: CharacterBody3D) -> Dictionary:
	# Transmit the actual host presentation, not a client approximation of AI.
	var tint: Color = enemy.sprite.modulate
	return {"id": enemy.get_meta("id"), "position": enemy.position, "kind": enemy.infected_type, "health": enemy.health, "active": enemy.active,
		"knockdown_time": enemy.knockdown_time, "stun_time": enemy.stun_time, "attack_pending": enemy.attack_pending, "attack_time": enemy.attack_time,
		"alert_state": enemy.alert_state, "aim_direction": enemy.aim_direction, "facing": enemy.facing, "velocity": enemy.velocity,
		"animation": str(enemy.sprite.animation), "frame": enemy.sprite.frame, "frame_progress": enemy.sprite.frame_progress,
		"sprite_position": enemy.sprite.position, "sprite_rotation": enemy.sprite.rotation.z, "tint": [tint.r, tint.g, tint.b, tint.a],
		"status": enemy.status.text, "status_visible": enemy.status.visible}

static func apply_enemy_snapshot(enemy: CharacterBody3D, incoming: Dictionary) -> void:
	enemy.set_physics_process(false)
	enemy.position = incoming.position
	enemy.health = int(incoming.health)
	enemy.active = incoming.get("active", enemy.health > 0)
	enemy.knockdown_time = incoming.get("knockdown_time", 0.0)
	enemy.stun_time = incoming.get("stun_time", 0.0)
	enemy.attack_pending = incoming.get("attack_pending", false)
	enemy.attack_time = incoming.get("attack_time", 0.0)
	enemy.alert_state = str(incoming.get("alert_state", "idle"))
	enemy.aim_direction = incoming.get("aim_direction", enemy.aim_direction)
	enemy.facing = incoming.get("facing", enemy.facing)
	enemy.velocity = incoming.get("velocity", Vector3.ZERO)
	var animation: String = str(incoming.get("animation", "idle_south"))
	if enemy.sprite.sprite_frames.has_animation(animation):
		if enemy.sprite.animation != animation: enemy.sprite.play(animation)
		enemy.sprite.set_frame_and_progress(int(incoming.get("frame", 0)), float(incoming.get("frame_progress", 0.0)))
	enemy.sprite.position = incoming.get("sprite_position", enemy.sprite.position)
	enemy.sprite.rotation.z = float(incoming.get("sprite_rotation", 0.0))
	var tint: Array = incoming.get("tint", [1.0, 1.0, 1.0, 1.0])
	enemy.sprite.modulate = Color(tint[0], tint[1], tint[2], tint[3])
	enemy.status.text = str(incoming.get("status", ""))
	enemy.status.visible = incoming.get("status_visible", enemy.infected_type != "special")

static func credential_data_valid(data: Variant) -> bool:
	if not data is Dictionary or data.size() > 1024: return false
	var validator = load("res://codigo/sistema/campaign_network.gd").new()
	var valid := true
	for endpoint in data:
		if not endpoint is String or endpoint.length() > 256:
			valid = false
			break
		var split: int = endpoint.rfind(":")
		var address: String = endpoint.substr(0, split) if split > 0 else ""
		var port: String = endpoint.substr(split + 1)
		var record = data[endpoint]
		if not address.is_valid_ip_address() or not port.is_valid_int() or str(port.to_int()) != port or port.to_int() < 1 or port.to_int() > 65535 or not record is Dictionary or record.size() != 2 or not validator._hex(record.get("identity"), 32) or not validator._hex(record.get("token"), 64):
			valid = false
			break
	validator.free()
	return valid
