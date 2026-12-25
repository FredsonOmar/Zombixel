extends Node
## Private, host-authoritative ENet transport. No world mutations or automatic saves.
## Eight persistent survivors per campaign: one host + seven guest registry slots.
## Disconnected guests retain their slot; only token-authenticated rejoin reuses it.
## host(port, code, bind_address="*"); tests MUST bind 127.0.0.1.
## join(..., identity="") reclaims ONLY with reconnect_token set to that player's
## saved token. Store get_local_credentials() privately on that client's device;
## host saves export_identity_registry() privately alongside the campaign. Neither
## belongs in snapshots/invites/logs. Import the registry before host(). Host local
## identity can be restored by setting local_identity before host().
## ENet is not encrypted: invitations/tokens require a trusted LAN/VPN; no Steam,
## NAT traversal, WAN relay or host migration is provided. Firewall/UDP forwarding
## is needed for direct WAN. Authentication does not secure hostile-network sniffing.
## voice_received on HOST is a routing REQUEST, never permission to play. The world
## validates distance/radio/charge, then calls route_voice(source,pcm,radio,audience).
## voice_playback is authorized local playback (also for the host). Clients receive
## voice_playback ONLY; voice_received is exclusively the host's uplink request.
## Never auto-relay voice_received.
## Public signal error_occurred(reason) surfaces asynchronous failures; methods
## return Error for synchronous failure. peer_left never destroys a survivor.
## Reference APIs: docs.godotengine.org/en/stable/classes/{class_enetmultiplayerpeer,
## class_scenemultiplayer,class_crypto}.html (checked against Godot 4.7.2).

signal peer_joined(peer_id: int, identity: String)
signal peer_left(peer_id: int, identity: String)
signal command_received(peer_id: int, command: Dictionary)
signal snapshot_received(state: Dictionary)
signal session_closed(reason: String)
signal voice_received(peer_id: int, pcm: PackedByteArray, radio: bool)
signal voice_playback(peer_id: int, pcm: PackedByteArray, radio: bool)
signal error_occurred(reason: String)
signal identity_ready(identity: String)
signal credentials_changed
signal reconnecting(attempt: int, delay_ms: int)
signal reconnected(identity: String)

const Identity = preload("res://codigo/sistema/campaign_identity.gd")
const SnapshotCodec = preload("res://codigo/sistema/campaign_snapshot_codec.gd")
const MAX_PLAYERS := 8
const MAX_COMMAND_BYTES := 4096
const MAX_SNAPSHOT_BYTES := 196608
const MAX_AUTH_BYTES := 2048
const MAX_PCM_BYTES := 960 # 20 ms, 24 kHz mono signed PCM16 little endian.
const AUTH_TIMEOUT := 3.0
const CONNECT_TIMEOUT := 7.0
const PROTOCOL := 14 # Exact differential vector components.
const SLOT_DIFF_FIXED := 2
const SLOT_DIFF_RUN := 3
const SLOT_VECTOR_DELTA := 13
const SLOT_RUN_BYTES := 8 # uint16 start, uint16 count, uint32 mask.
const SLOT_RUN_FORMAT := 1
# Value tags are protocol constants. Float32 is used only when lossless.
const SLOT_FALSE := 0
const SLOT_TRUE := 1
const SLOT_INT32 := 2
const SLOT_INT64 := 3
const SLOT_FLOAT32 := 4
const SLOT_FLOAT64 := 5
const SLOT_VECTOR2_32 := 6
const SLOT_VECTOR3_32 := 7
const SLOT_VECTOR2_64 := 8
const SLOT_VECTOR3_64 := 9
const SLOT_NIL := 10
const SLOT_VARINT := 11 # Zigzag, at most three payload bytes.
const SLOT_REPEAT := 12 # Repeat previous scalar, 3..255 extra copies.
const SLOT_HEADER_BYTES := 6 # uint16 baseline index + uint32 property mask.
const SLOT_BATCH_MAX_VALUES := 8192
# Protocol order is immutable. IDs are never included in this list.
const MASK_FIELDS := ["position", "health", "active", "knockdown_time", "stun_time", "attack_pending", "attack_time", "alert_state", "aim_direction", "facing", "velocity", "animation", "frame", "frame_progress", "sprite_position", "sprite_rotation", "tint", "status", "status_visible", "kind"]
const SNAPSHOT_COMPRESS_MIN_BYTES := 1024
const SNAPSHOT_COMPRESS_MIN_SAVINGS := 64
const SNAPSHOT_COMPRESS_RATIO := 0.90
const MAX_SNAPSHOT_PACKET_BYTES := MAX_SNAPSHOT_BYTES + 1024
const ENTITY_ID_FIELDS := {"infected": "id", "survivors": "identity", "weapon_finds": "id"}
const MAX_ENTITY_PATCH_RECORDS := 4096
const FULL_SNAPSHOT_INTERVAL_MS := 5000
const HOST_SNAPSHOT_FRAME_LIMIT := 2
const HOST_SNAPSHOT_SOFT_USEC := 2500
const SNAPSHOT_MAX_BYPASSES := 2
const SNAPSHOT_PRIORITY_WAIT_MS := 150
const SNAPSHOT_PRIORITY_RTT_MS := 60
const SNAPSHOT_PRIORITY_COST_MS := 60
const SNAPSHOT_CRITICAL_RADIUS_SQUARED := 1225.0
const SNAPSHOT_CRITICAL_SCAN_LIMIT := 512
const SNAPSHOT_CRITICAL_BOOST_MS := 1000
const SNAPSHOT_CRITICAL_ROWS_NORMAL := 4096
const SNAPSHOT_CRITICAL_ROWS_SLOW := 2048
const SNAPSHOT_CRITICAL_USEC_NORMAL := 1000
const SNAPSHOT_CRITICAL_USEC_SLOW := 500
const SNAPSHOT_CRITICAL_SLICE_ROWS := 64
const SNAPSHOT_CRITICAL_TURN_SLICES := 2
const SNAPSHOT_CRITICAL_URGENT_SLICES := 3
const SNAPSHOT_CRITICAL_URGENT_WINDOW_MS := 100
const SNAPSHOT_CRITICAL_ACK_PREPARE_LEAD_MS := 30
const SNAPSHOT_CRITICAL_ACK_PREPARE_GRACE_MS := 15
const SNAPSHOT_CRITICAL_ACK_PREPARE_MAX_MS := 300
const SNAPSHOT_CRITICAL_ACK_HISTORY_MIN := 3
const SNAPSHOT_CRITICAL_ACK_ERROR_MAX_MS := 30.0
const SNAPSHOT_CRITICAL_ACK_HISTORY_WEIGHT := 0.25
const SNAPSHOT_CRITICAL_ACK_LOW_STREAK := 3
const SNAPSHOT_CRITICAL_ACK_SKIP_OPPORTUNITIES := 4
const SNAPSHOT_CRITICAL_ACK_BACKOFF_MAX_LEVEL := 4
const SNAPSHOT_CRITICAL_ACK_RECOVERY_STREAK := 2
const SNAPSHOT_CRITICAL_ACK_MIN_PREPARE_ROWS := 8
const SNAPSHOT_CRITICAL_ACK_INDEX_FIRST_ROWS := 16
const SNAPSHOT_CRITICAL_NEAR_SQUARED := 100.0
const SNAPSHOT_CRITICAL_NEAR_FIRST_MIN := 64
const SNAPSHOT_CRITICAL_SPATIAL_SAMPLES := 8
const SNAPSHOT_CRITICAL_STRATEGY_REUSES := 3
const SNAPSHOT_CRITICAL_THREAT_REUSES := 3
const SNAPSHOT_CRITICAL_THREAT_CAP := 4
const SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS := 2
const SNAPSHOT_CRITICAL_THREAT_DIRECTION_CAP := 3
const SNAPSHOT_CRITICAL_THREAT_SCORE_CAP := 8
const SNAPSHOT_CRITICAL_THREAT_MAX_AGE_MS := 2000
const SNAPSHOT_CRITICAL_STRATEGY_MOVE_SQUARED := 4.0
const SNAPSHOT_CRITICAL_TIMERS := ["knockdown_time", "stun_time", "attack_time"]
const SNAPSHOT_COMPARE_MAX_BYTES := 65536
const SNAPSHOT_COMPARE_MIN_WIRE := 512
const SNAPSHOT_COMPARE_SOFT_USEC := 1500
const SNAPSHOT_COMPARE_MIN_SAVINGS := 64
const SNAPSHOT_LEARN_MISSES := 3
const SNAPSHOT_LEARN_MAX_SKIP := 15
const SNAPSHOT_LEARN_BASE_SKIP := 7
const HOST_SNAPSHOT_SLOW_FRAME_MS := 25.0
const PRESENTATION_NEAR_RADIUS := 35.0
const PRESENTATION_FAR_RADIUS := 80.0
const PRESENTATION_MOVING_MS := 300
const PRESENTATION_IDLE_MS := 600
# Client-only cosmetic load governor. V14's hard per-frame caps still apply.
const VISUAL_CORRECTION_LIMITS := [32, 20, 8]
const VISUAL_PREDICTION_LIMITS := [16, 8, 4]
const VISUAL_RECOVERY_SAMPLES := 4
const INPUT_CHANNEL := 3
const INPUT_TIMEOUT_MS := 650
const INPUT_RATE := 60
const QUALITY_SAMPLE_MS := 500
const SNAPSHOT_SLOW_MS := 250
const SNAPSHOT_POOR_MS := 500
# Application payload targets, not estimates of physical link capacity.
const SNAPSHOT_BYTE_TARGETS := [131072, 49152, 24576]
const SNAPSHOT_CAMPAIGN_MS := 150
const SNAPSHOT_BYTE_MAX_MS := 1500
const HOST_WIRE_TARGET := 393216 # 384 KiB/s application snapshots.
const HOST_WIRE_BURST := 65536
const HOST_WIRE_MIN_ADMISSION := 1024
const HOST_WIRE_MIN_TARGET := 98304
const HOST_WIRE_PEER_CEILING := 131072
const HOST_WIRE_RECOVERY_SAMPLES := 4
const HOST_WIRE_ACK_FRESH_MS := 2000
const HOST_SHARE_ACTIVE_MS := 2000
const HOST_SHARE_WEIGHTS := [4, 2, 1]
const HOST_DEMAND_MIN_SAMPLES := 3
const HOST_DEMAND_FLOOR := 4096
const HOST_DEMAND_HEADROOM := 1.25
const SNAPSHOT_STALL_MS := 1500
const QUALITY_RECOVERY_SAMPLES := 3
const RECONNECT_DELAYS_MS := [500, 1000, 2000, 4000]

var is_host := false
var active := false
var local_identity := ""
var reconnect_token := ""
var peers: Dictionary = {}
var last_error := ""
# Opt in only once the scene handles reconnecting/reconnected lifecycle signals.
var auto_reconnect := false
var _resume_address := ""
var _resume_port := 0
var _resume_host := ""
var _resume_identity := ""
var _resume_token_hash := ""
var _retrying := false
var _retry_attempt := 0
var _retry_at := 0
var _api: SceneMultiplayer
var _enet: ENetMultiplayerPeer
var _code := ""
var _port := 27970
var _registry: Dictionary = {} # identity -> SHA256(token) hex, not published.
var _challenges: Dictionary = {}
var _accepted: Dictionary = {}
var _pending_hashes: Dictionary = {} # New survivors commit only after auth completes.
var _rates: Dictionary = {}
# Per-recipient backpressure: at most one reliable snapshot in flight and one
# latest full state waiting. Commands and voice keep their separate channels.
var _snapshot_inflight: Dictionary = {}
var _snapshot_pending: Dictionary = {}
var _snapshot_queue_order: Dictionary = {}
var _snapshot_queue_since: Dictionary = {}
var _snapshot_queue_bypasses: Dictionary = {}
var _snapshot_queue_critical: Dictionary = {}
var _snapshot_critical_boost_at: Dictionary = {}
# Only immutable, host-owned sent/acknowledged states may be cached.
var _snapshot_critical_indexes: Dictionary = {}
var _snapshot_critical_deferred: Dictionary = {}
var _snapshot_critical_jobs: Dictionary = {}
# Ordering hints only; never cache a critical/noncritical result.
var _snapshot_critical_strategy: Dictionary = {}
var _snapshot_critical_threat: Dictionary = {}
var _critical_slices := 0
var _critical_resumes := 0
var _critical_ticket := 0
var _critical_last_turn := 0
var _critical_turns := 0
var _critical_turn_modes := {"short": 0, "normal": 0, "urgent": 0}
var _critical_estimate_refreshes := 0
var _critical_estimate_reuses := 0
var _critical_direct_dispatches := 0
var _critical_ack_pauses := 0
var _critical_ack_prepared: Dictionary = {}
var _critical_ack_history: Dictionary = {}
var _critical_ack_work: Dictionary = {}
var _critical_ack_efficiency: Dictionary = {}
var _critical_ack_prepare_frame := -1
var _critical_ack_prepare_slices := 0
var _critical_ack_prepare_rows := 0
var _critical_frame := -1
var _critical_rows := 0
var _critical_usec := 0
var _critical_scans := 0
var _critical_deferred_count := 0
var _snapshot_critical_stats := {"index_builds": 0, "indexed_rows": 0, "index_hits": 0, "no_nearby": 0, "actor_comparisons": 0, "medium_deferred": 0, "spatial_samples": 0, "direct_scans": 0, "near_first_scans": 0, "strategy_reuses": 0, "sample_priority_visits": 0, "threat_probes": 0, "threat_hits": 0, "threat_shift_probes": 0, "threat_shift_hits": 0, "threat_shared_hits": 0}
var _snapshot_build_cost: Dictionary = {}
var _snapshot_queue_serial := 0
var _host_snapshot_frame := -1
var _host_snapshot_count := 0
var _host_snapshot_usec := 0
var _host_frame_ms := 16.667
var _host_snapshot_peak := 0
var _host_snapshot_compared := false
var _snapshot_selection_history: Dictionary = {}
var _snapshot_selection_stats := {"comparisons": 0, "skipped": 0, "wins": 0, "bytes_saved": 0, "extra_usec": 0, "alternate_raw_bytes": 0}
var _snapshot_sequence := 0
var _snapshot_received_sequence := 0
var _snapshot_baseline: Dictionary = {}
var _snapshot_baseline_sequence: Dictionary = {}
var _snapshot_sent_state: Dictionary = {}
var _snapshot_sent_delta: Dictionary = {}
var _snapshot_full_at: Dictionary = {}
var _snapshot_received_state: Dictionary = {}
var _snapshot_reconstruction_stats := {"full": 0, "delta": 0, "deep_copies": 0, "shared_fields": 0}
var _delta_build_stats := {"builds": 0, "encodes": 0, "encoded_bytes": 0, "reused_sizes": 0, "fast_compares": 0}
var _visual_correction_age: Dictionary = {}
var _visual_prediction_age: Dictionary = {}
var _visual_load_level := 0
var _visual_recovery_samples := 0
var _visual_frame_ms := 16.667
var _visual_last_load: Dictionary = {}
var _snapshot_wire_stats: Dictionary = {}
var _snapshot_pose_refresh: Dictionary = {}
var _snapshot_exact_inflight: Dictionary = {}
var _snapshot_sent_at: Dictionary = {}
var _snapshot_next_send: Dictionary = {}
var _snapshot_bandwidth: Dictionary = {}
var _snapshot_repairs: Dictionary = {}
var _host_wire_credit := float(HOST_WIRE_BURST)
var _host_wire_refill_ms := -1
var _host_wire_bytes := 0
var _host_wire_packets := 0
var _host_wire_target := HOST_WIRE_TARGET
var _host_wire_shares: Dictionary = {}
var _host_wire_healthy_samples := 0
var _host_wire_bad_samples := 0
var _host_wire_policy := {"guests": 0, "sampled": 0, "pressured": 0, "severe": 0, "ceiling": HOST_WIRE_TARGET}
var _quality: Dictionary = {}
var _quality_next_sample := 0
var _input_sequence := 0
var _input_received: Dictionary = {}
var _input_pending: Dictionary = {}
var _input_deadlines: Dictionary = {}
var _input_aims: Dictionary = {}
var _joining := false
var _deadline := 0
var _closing := false
var _close_deadline := 0
var _crypto := Crypto.new()

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

func host(port: int = 27970, code: String = "", bind_address: String = "*") -> Error:
	if _enet != null:
		return _fail(ERR_ALREADY_IN_USE, "Session already open")
	if port < 1 or port > 65535 or code.length() > 128 or (bind_address != "*" and not bind_address.is_valid_ip_address()):
		return _fail(ERR_INVALID_PARAMETER, "Invalid host address, port or code")
	if not local_identity.is_empty() and (not _hex(local_identity, 32) or _registry.has(local_identity)):
		return _fail(ERR_INVALID_DATA, "Host identity must be valid and excluded from guest registry")
	_clear_reconnect()
	_code = code if not code.is_empty() else _random(12)
	_port = port
	_prepare(true)
	_enet.set_bind_ip(bind_address)
	var result := _enet.create_server(port, MAX_PLAYERS - 1, 4)
	if result != OK:
		_teardown()
		return _fail(result, "Cannot create ENet host")
	_api.multiplayer_peer = _enet
	is_host = true
	active = true
	if local_identity.is_empty():
		local_identity = _random(16)
	peers[1] = local_identity
	identity_ready.emit(local_identity)
	peer_joined.emit(1, local_identity)
	return OK

func join(address: String, port: int, code: String, identity: String = "") -> Error:
	if _enet != null:
		return _fail(ERR_ALREADY_IN_USE, "Session already open")
	if not address.is_valid_ip_address() or port < 1 or port > 65535 or code.is_empty() or code.length() > 128:
		return _fail(ERR_INVALID_PARAMETER, "An IP address, port and access code are required")
	if not identity.is_empty() and (not _hex(identity, 32) or not _hex(reconnect_token, 64)):
		return _fail(ERR_UNAUTHORIZED, "Saved survivor requires its own reconnect token")
	_clear_reconnect()
	_resume_address = address
	_resume_port = port
	local_identity = identity
	_code = code
	return _start_join(address, port)

func _start_join(address: String, port: int) -> Error:
	_prepare(false)
	var result := _enet.create_client(address, port, 4)
	if result != OK:
		_teardown()
		return _fail(result, "Cannot create ENet client")
	_api.multiplayer_peer = _enet
	_joining = true
	_deadline = Time.get_ticks_msec() + int(CONNECT_TIMEOUT * 1000)
	return OK

func _prepare(server: bool) -> void:
	is_host = server
	_closing = false
	_api = SceneMultiplayer.new()
	_api.root_path = get_path()
	_api.server_relay = false
	_api.allow_object_decoding = false
	_api.auth_timeout = AUTH_TIMEOUT
	_api.auth_callback = _authenticate
	_api.peer_authenticating.connect(_authenticating)
	_api.peer_authentication_failed.connect(_auth_failed)
	_api.peer_connected.connect(_connected)
	_api.peer_disconnected.connect(_disconnected)
	_api.peer_packet.connect(_packet)
	_api.connection_failed.connect(_connection_failed)
	_api.server_disconnected.connect(_server_left)
	_enet = ENetMultiplayerPeer.new()
	# Explicitly polled private API; no global SceneTree multiplayer replacement.

func _process(_delta: float) -> void:
	if _retrying and (not auto_reconnect or local_identity != _resume_identity or reconnect_token.sha256_text() != _resume_token_hash):
		_end("Automatic reconnection cancelled")
		return
	if _api == null:
		if _retrying and Time.get_ticks_msec() >= _retry_at:
			var result := _start_join(_resume_address, _resume_port)
			if result != OK and _retrying:
				_schedule_retry("Cannot reconnect")
		return
	var polled_api := _api
	if _closing and Time.get_ticks_msec() >= _close_deadline:
		_teardown()
		return
	if active and not _closing and is_finite(_delta) and _delta > 0.0:
		if is_host:
			_host_frame_ms = lerpf(_host_frame_ms, minf(_delta * 1000.0, 100.0), 0.15)
		else:
			_visual_frame_ms = lerpf(_visual_frame_ms, minf(_delta * 1000.0, 100.0), 0.15)
	var result := polled_api.poll()
	# Signals emitted during poll may synchronously replace the session.
	if polled_api != _api:
		return
	if result != OK:
		_fail(result, "ENet polling failed")
		_transport_lost(polled_api, "Network polling failed")
		return
	if _joining and Time.get_ticks_msec() >= _deadline:
		_fail(ERR_TIMEOUT, "Connection/authentication timed out or session full")
		_transport_lost(polled_api, "Connection timed out")
		return
	if is_host and active and not _closing:
		_flush_inputs(Time.get_ticks_msec())
	if polled_api == _api and active and not _closing:
		var now := Time.get_ticks_msec()
		if now >= _quality_next_sample:
			_quality_next_sample = now + QUALITY_SAMPLE_MS
			_sample_quality(now)
		if is_host:
			_flush_snapshots(now)

func _authenticating(id: int) -> void:
	if not is_host:
		return
	if _closing or peers.size() + _accepted.size() >= MAX_PLAYERS:
		_reject(id, "Session full")
		return
	var nonce := _random(32)
	_challenges[id] = nonce
	_auth_send(id, {"type": "challenge", "nonce": nonce, "version": PROTOCOL})

func _auth_send(id: int, data: Dictionary) -> void:
	data["version"] = PROTOCOL
	var result := _api.send_auth(id, JSON.stringify(data).to_utf8_buffer())
	if result != OK:
		_fail(result, "Authentication send failed")

func _authenticate(id: int, bytes: PackedByteArray) -> void:
	if bytes.size() > MAX_AUTH_BYTES:
		_reject(id, "Authentication packet too large")
		return
	var value = JSON.parse_string(bytes.get_string_from_utf8())
	if not value is Dictionary or value.get("version") != PROTOCOL:
		_reject(id, "Invalid authentication protocol")
		return
	var kind = value.get("type", "")
	if is_host:
		if kind != "proof" or not _challenges.has(id) or _accepted.has(id):
			_reject(id, "Unexpected authentication proof")
			return
		var nonce: String = _challenges[id]
		var identity = value.get("identity", "")
		if not identity is String or (identity != "" and not _hex(identity, 32)):
			_reject(id, "Invalid survivor identity")
			return
		var expected := _proof(_code.sha256_buffer(), nonce + ":code:" + identity)
		if not _secure_equal(expected, value.get("code_proof", "")):
			_reject(id, "Access code rejected")
			return
		var token := ""
		if identity != "":
			if not _registry.has(identity) or peers.values().has(identity) or _accepted.values().has(identity):
				_reject(id, "Survivor unavailable")
				return
			expected = _proof(String(_registry[identity]).hex_decode(), nonce + ":survivor:" + identity)
			if not _secure_equal(expected, value.get("identity_proof", "")):
				_reject(id, "Survivor token rejected")
				return
		else:
			if _registry.size() + _pending_hashes.size() >= MAX_PLAYERS - 1:
				_reject(id, "Campaign already has eight persistent survivors")
				return
			# Only the host chooses new identity; a name alone never reclaims one.
			identity = _random(16)
			token = _random(32)
			_pending_hashes[id] = token.sha256_text()
		_accepted[id] = identity
		_auth_send(id, {"type": "accepted", "identity": identity, "token": token, "host_identity": local_identity})
		var result := _api.complete_auth(id)
		if result != OK:
			_fail(result, "Host complete_auth failed")
	else:
		if id != 1:
			return
		if kind == "challenge":
			var nonce = value.get("nonce", "")
			if not nonce is String or not _hex(nonce, 64):
				_reject(id, "Invalid host challenge")
				return
			_auth_send(1, {"type": "proof", "identity": local_identity,
				"code_proof": _proof(_code.sha256_buffer(), nonce + ":code:" + local_identity),
				"identity_proof": _proof(reconnect_token.sha256_buffer(), nonce + ":survivor:" + local_identity)})
		elif kind == "accepted":
			var identity = value.get("identity", "")
			var token = value.get("token", "")
			var host_identity = value.get("host_identity", "")
			if not _hex(identity, 32) or not _hex(host_identity, 32) or (local_identity != "" and local_identity != identity) or (token != "" and not _hex(token, 64)) or (local_identity == "" and token == ""):
				_reject(id, "Invalid host acceptance")
				return
			if _retrying and (host_identity != _resume_host or token != ""):
				call_deferred("_end_if_current", _api, "Reconnect authority changed")
				return
			local_identity = identity
			if token != "":
				reconnect_token = token
			peers[1] = host_identity
			var result := _api.complete_auth(1)
			if result != OK:
				_fail(result, "Client complete_auth failed")
		elif kind == "rejected":
			var source := _api
			_fail(ERR_UNAUTHORIZED, str(value.get("reason", "Authentication rejected")))
			call_deferred("_end_if_current", source, "Authentication rejected")
		else:
			_reject(id, "Unexpected host authentication packet")

func _reject(id: int, reason: String) -> void:
	_fail(ERR_UNAUTHORIZED, reason)
	if _api != null and _api.get_authenticating_peers().has(id):
		_auth_send(id, {"type": "rejected", "reason": reason})
		_disconnect_later(id)

func _disconnect_later(id: int) -> void:
	var saved_api := _api
	await get_tree().create_timer(0.15).timeout
	if saved_api != null and saved_api == _api and (_api.get_authenticating_peers().has(id) or _api.get_peers().has(id)):
		_api.disconnect_peer(id)

func _auth_failed(id: int) -> void:
	_challenges.erase(id)
	_accepted.erase(id)
	_pending_hashes.erase(id)
	var source := _api
	var was_host := is_host
	_fail(ERR_UNAUTHORIZED, "Peer authentication failed or timed out")
	if not was_host:
		call_deferred("_end_if_current", source, "Authentication failed")

func _connected(id: int) -> void:
	if is_host:
		if not _accepted.has(id):
			_api.disconnect_peer(id)
			return
		peers[id] = _accepted[id]
		if _pending_hashes.has(id):
			_registry[peers[id]] = _pending_hashes[id]
			_pending_hashes.erase(id)
			credentials_changed.emit()
		_accepted.erase(id)
		_challenges.erase(id)
		peer_joined.emit(id, peers[id])
		_publish_roster()
	else:
		active = true
		_joining = false
		peers[_enet.get_unique_id()] = local_identity
		_resume_host = str(peers.get(1, ""))
		_resume_identity = local_identity
		_resume_token_hash = reconnect_token.sha256_text()
		var source := _api
		var resumed := _retrying
		_retrying = false
		_retry_attempt = 0
		_retry_at = 0
		if resumed:
			# Preserve the scene's existing local replica until the next full state.
			reconnected.emit(local_identity)
		else:
			identity_ready.emit(local_identity)
			if source != _api or not active:
				return
			credentials_changed.emit()
		if source == _api and active:
			peer_joined.emit(id, str(peers.get(id, "")))

func _disconnected(id: int) -> void:
	var identity: String = peers.get(id, "")
	peers.erase(id)
	_rates.erase(str(id) + ":command")
	_rates.erase(str(id) + ":voice")
	_snapshot_inflight.erase(id)
	_snapshot_pending.erase(id)
	_snapshot_queue_order.erase(id)
	_snapshot_queue_since.erase(id)
	_snapshot_queue_bypasses.erase(id)
	_snapshot_queue_critical.erase(id)
	_snapshot_critical_boost_at.erase(id)
	_snapshot_critical_indexes.erase(id)
	_snapshot_critical_deferred.erase(id)
	_snapshot_critical_jobs.erase(id)
	_snapshot_critical_strategy.erase(id)
	_snapshot_critical_threat.erase(id)
	_critical_ack_prepared.erase(id)
	_critical_ack_history.erase(id)
	_critical_ack_work.erase(id)
	_critical_ack_efficiency.erase(id)
	_snapshot_build_cost.erase(id)
	_snapshot_sent_at.erase(id)
	_snapshot_baseline.erase(id)
	_snapshot_baseline_sequence.erase(id)
	_snapshot_sent_state.erase(id)
	_snapshot_sent_delta.erase(id)
	_snapshot_full_at.erase(id)
	_snapshot_wire_stats.erase(id)
	_snapshot_selection_history.erase(id)
	_snapshot_pose_refresh.erase(id)
	_snapshot_exact_inflight.erase(id)
	_snapshot_next_send.erase(id)
	_snapshot_bandwidth.erase(id)
	_host_wire_shares.erase(id)
	_snapshot_repairs.erase(id)
	_quality.erase(id)
	_input_received.erase(id)
	_input_pending.erase(id)
	_input_deadlines.erase(id)
	_input_aims.erase(id)
	_rates.erase(str(id) + ":input")
	if identity != "":
		peer_left.emit(id, identity)
	if is_host and not _closing:
		_publish_roster()

func _connection_failed() -> void:
	var source := _api
	_fail(ERR_CANT_CONNECT, "ENet connection failed")
	call_deferred("_transport_lost", source, "Connection failed")

func _server_left() -> void:
	call_deferred("_transport_lost", _api, "Host disconnected; no migration")

func _publish_roster() -> void:
	for id in peers:
		if id != 1:
			_send(id, {"type": "roster", "peers": peers})

func submit(command: Dictionary) -> Error:
	if not active or _closing:
		return _fail(ERR_UNAVAILABLE, "No active session")
	if not _valid(command) or var_to_bytes(command).size() > MAX_COMMAND_BYTES:
		return _fail(ERR_INVALID_DATA, "Command too large or invalid")
	if is_host:
		command_received.emit(1, command.duplicate(true))
		return OK
	if command.get("op") == "input":
		var input := _normalized_input(command)
		if input.is_empty():
			return _fail(ERR_INVALID_DATA, "Invalid movement input")
		_input_sequence += 1
		return _send(1, {"type": "input", "sequence": _input_sequence, "data": input}, INPUT_CHANNEL, true)
	return _send(1, {"type": "command", "data": command})

func _normalized_input(command: Dictionary) -> Dictionary:
	var move: Variant = command.get("move", Vector2.ZERO)
	var aim: Variant = command.get("aim", Vector3.FORWARD)
	if command.get("op") != "input" or not move is Vector2 or not move.is_finite() or not aim is Vector3 or not aim.is_finite() or aim.length() > 1.1:
		return {}
	return {"op": "input", "move": move.limit_length(1.0), "aim": aim,
		"sprint": command.get("sprint", false) == true, "crouch": command.get("crouch", false) == true}

func _receive_input(id: int, packet: Dictionary) -> void:
	var sequence: Variant = packet.get("sequence")
	if not sequence is int or sequence <= 0 or not packet.get("data") is Dictionary:
		_fail(ERR_INVALID_DATA, "Invalid movement envelope")
		return
	if sequence <= int(_input_received.get(id, 0)):
		return
	if not _rate(id, "input", INPUT_RATE):
		return
	var input := _normalized_input(packet.data)
	if input.is_empty():
		_fail(ERR_INVALID_DATA, "Invalid movement input")
		return
	_input_received[id] = sequence
	_input_pending[id] = input

func _flush_inputs(now: int) -> void:
	# Consume at most the latest input per peer per poll, not every queued frame.
	var source := _api
	var pending := _input_pending
	_input_pending = {}
	for id in pending:
		if source != _api or not active or _closing:
			return
		if not peers.has(id):
			continue
		var input: Dictionary = pending[id]
		_input_aims[id] = input.aim
		_input_deadlines[id] = now + INPUT_TIMEOUT_MS
		command_received.emit(id, input)
	for id in _input_deadlines.keys():
		if source != _api or not active or _closing:
			return
		if not peers.has(id) or now < int(_input_deadlines[id]):
			continue
		_input_deadlines.erase(id)
		# Release movement and modifiers once, while retaining the last aim.
		command_received.emit(id, {"op": "input", "move": Vector2.ZERO,
			"sprint": false, "crouch": false, "aim": _input_aims.get(id, Vector3.FORWARD)})

func send_snapshot(peer_id: int, state: Dictionary) -> Error:
	# Personalized fog/session/chunks belong only to this authenticated recipient.
	if not active or not is_host or _closing:
		return _fail(ERR_UNAUTHORIZED, "Only active host publishes snapshots")
	if peer_id == 1 or not peers.has(peer_id):
		return _fail(ERR_INVALID_PARAMETER, "Snapshot recipient is not an authenticated client")
	if not _valid(state) or var_to_bytes(state).size() > MAX_SNAPSHOT_BYTES:
		return _fail(ERR_INVALID_DATA, "Snapshot too large or invalid")
	var now := Time.get_ticks_msec()
	# Older eligible work must not lose its turn to a new publication.
	if not _snapshot_pending.has(peer_id) and not _snapshot_has_eligible_pending(now) and not _snapshot_inflight.has(peer_id) and now >= int(_snapshot_next_send.get(peer_id, 0)) and _host_snapshot_slot_available() and _host_wire_admits(peer_id, now):
		return _send_snapshot_now(peer_id, state)
	_queue_snapshot(peer_id, state.duplicate(true))
	return OK

func _queue_snapshot(peer_id: int, owned_state: Dictionary) -> void:
	if not _snapshot_queue_order.has(peer_id):
		_snapshot_queue_serial += 1
		_snapshot_queue_order[peer_id] = _snapshot_queue_serial
		_snapshot_queue_since[peer_id] = Time.get_ticks_msec()
		_snapshot_queue_bypasses[peer_id] = 0
	_snapshot_pending[peer_id] = owned_state
	if _critical_ack_work.has(peer_id):
		_critical_ack_work[peer_id].unchanged = false
	var actors: Variant = owned_state.get("infected", [])
	if not actors is Array or actors.size() < SNAPSHOT_CRITICAL_NEAR_FIRST_MIN or actors.size() > SNAPSHOT_CRITICAL_SCAN_LIMIT or not owned_state.get("position") is Vector3:
		_snapshot_critical_strategy.erase(peer_id)
		_snapshot_critical_threat.erase(peer_id)
	# Discard only the superseded current cursor. A partial immutable
	# baseline index can still be completed by the replacement.
	_snapshot_critical_jobs.erase(peer_id)
	# Compare the newest queued state with the state already sent (or
	# acknowledged), not the obsolete state replaced in the queue.
	var previous: Dictionary = _snapshot_sent_state.get(peer_id, _snapshot_baseline.get(peer_id, {}))
	var cache: Dictionary = _snapshot_critical_indexes.get(peer_id, {})
	if not is_same(cache.get("baseline"), previous):
		_finish_critical_ack_work(peer_id, 0)
		cache = {"baseline": previous}
	if previous.is_empty():
		_snapshot_critical_indexes.erase(peer_id)
	else:
		_snapshot_critical_indexes[peer_id] = cache
	# Personal changes never wait for the optional entity scan budget.
	_snapshot_queue_critical[peer_id] = _critical_personal(previous, owned_state)
	if previous.is_empty() or _snapshot_queue_critical[peer_id] or not owned_state.get("position") is Vector3:
		_finish_critical_ack_work(peer_id, 0)
		_snapshot_critical_deferred.erase(peer_id)
		return
	# Keep an existing ticket when replacing the queued state. Scan only the
	# newest owned state, never an obsolete queued snapshot.
	if not _snapshot_critical_deferred.has(peer_id):
		_critical_ticket += 1
		_snapshot_critical_deferred[peer_id] = _critical_ticket
	# A sole normally due publication may leave on the next flush. Keep
	# its scan queued until dispatch is certain or another peer competes.
	if _critical_normal_only(Time.get_ticks_msec()) == 0:
		_drain_critical_scans()
	if _snapshot_critical_deferred.has(peer_id):
		_critical_deferred_count += 1

# Only one pending recipient means classification cannot change order.
# Do not infer that a normally due packet is already sendable.
func _critical_normal_only(now: int) -> int:
	if not active or not is_host or _closing or _snapshot_pending.size() != 1:
		return 0
	var id: int = _snapshot_pending.keys()[0]
	if not _snapshot_critical_deferred.has(id) or not peers.has(id) or _snapshot_inflight.has(id) or now < int(_snapshot_next_send.get(id, 0)):
		return 0
	return id

func _refresh_critical_budget() -> void:
	var frame := Engine.get_process_frames()
	if frame != _critical_frame:
		_critical_frame = frame
		_critical_rows = 0
		_critical_usec = 0
		_critical_scans = 0
		_critical_slices = 0

func _critical_row_limit() -> int:
	return SNAPSHOT_CRITICAL_ROWS_SLOW if _host_frame_ms >= HOST_SNAPSHOT_SLOW_FRAME_MS else SNAPSHOT_CRITICAL_ROWS_NORMAL

# Estimate remaining visits conservatively from the bounded scan state.
# It is a scheduling hint, not a replacement for the actual row budget.
func _critical_remaining_rows(job: Dictionary, cache: Dictionary) -> int:
	var rows := 0
	for phase in range(int(job.collection), 2):
		var collection: String = "survivors" if phase == 0 else "infected"
		var old: Variant = job.before.get(collection, [])
		var current: Variant = job.after.get(collection, [])
		if not old is Array or not current is Array or old.size() > SNAPSHOT_CRITICAL_SCAN_LIMIT or current.size() > SNAPSHOT_CRITICAL_SCAN_LIMIT:
			continue
		var same_phase: bool = phase == int(job.collection)
		var entry: Dictionary = cache.get(collection, {})
		if not is_same(entry.get("source"), old):
			entry = {}
		if same_phase and job.medium_phase:
			rows += maxi(0, job.medium.size() - int(job.cursor))
		else:
			rows += maxi(0, current.size() - (int(job.cursor) if same_phase else 0))
			if collection == "infected" and current.size() >= SNAPSHOT_CRITICAL_NEAR_FIRST_MIN:
				if _snapshot_critical_threat.has(job.get("peer_id", 0)) and (not same_phase or not job.get("threat_checked", false)):
					rows += SNAPSHOT_CRITICAL_THREAT_CAP * (1 + 2 * SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS)
				if not same_phase or not job.strategy_ready:
					rows += SNAPSHOT_CRITICAL_SPATIAL_SAMPLES - (int(job.sample_cursor) if same_phase else 0)
				if not same_phase or not job.strategy_ready or job.near_first:
					rows += current.size() if not same_phase else maxi(0, current.size() - int(job.cursor)) + job.medium.size()
		if not entry.get("complete", false) and not current.is_empty():
			rows += maxi(0, old.size() - int(entry.get("cursor", 0))) + 1
	return rows

# A conservative bound shrinks by actual visits while the scan phase
# remains unchanged. Recalculate at structural transitions and near the
# short-turn threshold, where a tighter estimate can change the decision.
func _critical_cached_turn_rows(job: Dictionary, cache: Dictionary) -> int:
	var rows: int = job.get("turn_remaining", -1)
	if rows < 0 or (rows > SNAPSHOT_CRITICAL_SLICE_ROWS and rows <= SNAPSHOT_CRITICAL_SLICE_ROWS * 2):
		rows = _critical_remaining_rows(job, cache)
		job.turn_remaining = rows
		_critical_estimate_refreshes += 1
	else:
		_critical_estimate_reuses += 1
	return rows

func _critical_turn_plan(id: int, job: Dictionary, cache: Dictionary, now: int, estimated_rows: int = -1) -> String:
	var rows := _critical_remaining_rows(job, cache) if estimated_rows < 0 else estimated_rows
	if rows <= SNAPSHOT_CRITICAL_SLICE_ROWS:
		return "short"
	# Only advance work that can plausibly benefit from early priority:
	# a pending ACK, cooldown, or already-due normal send cannot benefit.
	var due := int(_snapshot_next_send.get(id, 0))
	if due <= now or _snapshot_inflight.has(id) or now < int(_snapshot_critical_boost_at.get(id, 0)):
		return "normal"
	var earliest := int(_snapshot_bandwidth.get(id, {}).get("sent_at", now)) + maxi(SNAPSHOT_CAMPAIGN_MS, _snapshot_quality_interval(id))
	if earliest < due and earliest <= now + SNAPSHOT_CRITICAL_URGENT_WINDOW_MS:
		return "urgent"
	return "normal"

func _critical_turn_limit(mode: String) -> int:
	if mode == "short":
		return 1
	return SNAPSHOT_CRITICAL_URGENT_SLICES if mode == "urgent" else SNAPSHOT_CRITICAL_TURN_SLICES

# Learn only from exact ACKs observed by the host. The deviation is an
# EWMA of absolute prediction error, not a transport RTT measurement.
func _record_critical_ack_history(id: int, elapsed: int, now: int) -> void:
	if elapsed < 0 or elapsed >= SNAPSHOT_STALL_MS:
		_critical_ack_history.erase(id)
		return
	var history: Dictionary = _critical_ack_history.get(id, {})
	var last := int(history.get("at", -1))
	if history.is_empty() or now < last or now - last > HOST_WIRE_ACK_FRESH_MS:
		_critical_ack_history[id] = {"mean": float(elapsed), "error": 0.0, "samples": 1, "at": now}
		return
	var mean: float = history.mean
	history.error = lerpf(float(history.error), absf(float(elapsed) - mean), SNAPSHOT_CRITICAL_ACK_HISTORY_WEIGHT)
	history.mean = lerpf(mean, float(elapsed), SNAPSHOT_CRITICAL_ACK_HISTORY_WEIGHT)
	history.samples = mini(32, int(history.samples) + 1)
	history.at = now

func get_critical_ack_prediction(id: int) -> Dictionary:
	return _critical_ack_history.get(id, {}).duplicate()

# Track actual record visits, not estimated CPU savings. An unchanged
# completed job retains all its work; a replacement can retain only
# validated index rows it actually loads.
func _critical_ack_efficiency_for(id: int) -> Dictionary:
	if not _critical_ack_efficiency.has(id):
		_critical_ack_efficiency[id] = {"resolved": 0, "useful_rows": 0, "discarded_rows": 0, "low_streak": 0, "skip_remaining": 0, "skipped": 0, "skip_sequence": -1, "backoff_level": 0, "recovery_streak": 0}
	return _critical_ack_efficiency[id]

func get_critical_ack_efficiency(id: int) -> Dictionary:
	return _critical_ack_efficiency.get(id, {}).duplicate()

func _finish_critical_ack_work(id: int, useful: int) -> void:
	if not _critical_ack_work.has(id):
		return
	var work: Dictionary = _critical_ack_work[id]
	_critical_ack_work.erase(id)
	var cache: Dictionary = _snapshot_critical_indexes.get(id, {})
	for collection in ["survivors", "infected"]:
		if cache.has(collection):
			cache[collection].erase("prepared_rows")
	var rows: int = work.rows
	useful = clampi(useful, 0, rows)
	var efficiency := _critical_ack_efficiency_for(id)
	efficiency.resolved += 1
	efficiency.useful_rows += useful
	efficiency.discarded_rows += rows - useful
	if useful * 2 < rows:
		efficiency.low_streak += 1
		efficiency.recovery_streak = 0
		# After the first suspension, a failed probe immediately increases
		# backoff. Count opportunities, not frames or elapsed wall time.
		if efficiency.backoff_level > 0 or efficiency.low_streak >= SNAPSHOT_CRITICAL_ACK_LOW_STREAK:
			efficiency.backoff_level = mini(SNAPSHOT_CRITICAL_ACK_BACKOFF_MAX_LEVEL, int(efficiency.backoff_level) + 1)
			efficiency.skip_remaining = SNAPSHOT_CRITICAL_ACK_SKIP_OPPORTUNITIES << (int(efficiency.backoff_level) - 1)
			efficiency.low_streak = 0
	else:
		efficiency.low_streak = 0
		if efficiency.backoff_level > 0:
			efficiency.recovery_streak += 1
			if efficiency.recovery_streak >= SNAPSHOT_CRITICAL_ACK_RECOVERY_STREAK:
				efficiency.backoff_level -= 1
				efficiency.recovery_streak = 0

# Keep the normal classifier's quantum unchanged. Only speculative
# work gets smaller after poor outcomes; recovery gradually restores it.
func _critical_ack_prepare_limit(id: int) -> int:
	var efficiency: Dictionary = _critical_ack_efficiency.get(id, {})
	var level := clampi(int(efficiency.get("backoff_level", 0)), 0, SNAPSHOT_CRITICAL_ACK_BACKOFF_MAX_LEVEL)
	return maxi(SNAPSHOT_CRITICAL_ACK_MIN_PREPARE_ROWS, SNAPSHOT_CRITICAL_SLICE_ROWS >> level)

func _critical_ack_probe_allowed(id: int) -> bool:
	if not _critical_ack_efficiency.has(id):
		return true
	var efficiency: Dictionary = _critical_ack_efficiency[id]
	var sequence: int = _snapshot_inflight[id]
	if efficiency.skip_sequence == sequence:
		return false
	if efficiency.skip_remaining > 0:
		efficiency.skip_remaining -= 1
		efficiency.skipped += 1
		efficiency.skip_sequence = sequence
		return false
	return true

# A recent measured ACK is only an estimate, never permission to send.
# Speculate once per in-flight sequence, and only on healthy idle scan
# capacity in a narrow window around the last measured completion time.
func _critical_ack_prepare_candidate(id: int, now: int) -> bool:
	if _host_frame_ms >= HOST_SNAPSHOT_SLOW_FRAME_MS or _critical_ack_prepare_frame == _critical_frame:
		return false
	if not _snapshot_inflight.has(id) or not _snapshot_sent_at.has(id) or not _snapshot_sent_state.has(id):
		return false
	if _critical_ack_prepared.get(id) == _snapshot_inflight[id]:
		return false
	var quality: Dictionary = _quality.get(id, {})
	var history: Dictionary = _critical_ack_history.get(id, {})
	var measured_at := int(history.get("at", -1))
	var expected := roundi(float(history.get("mean", 0.0)))
	var error := float(history.get("error", INF))
	if int(history.get("samples", 0)) < SNAPSHOT_CRITICAL_ACK_HISTORY_MIN or error > SNAPSHOT_CRITICAL_ACK_ERROR_MAX_MS or measured_at < 0 or now < measured_at or now - measured_at > HOST_WIRE_ACK_FRESH_MS or expected <= 0 or expected > SNAPSHOT_CRITICAL_ACK_PREPARE_MAX_MS or int(quality.get("tier", 0)) >= 2:
		return false
	# Stable histories keep the full window. As uncertainty increases,
	# narrow the speculative opportunity instead of spending more CPU.
	var lead := maxi(5, SNAPSHOT_CRITICAL_ACK_PREPARE_LEAD_MS - roundi(error))
	var grace := maxi(0, SNAPSHOT_CRITICAL_ACK_PREPARE_GRACE_MS - roundi(error * 0.5))
	var age := now - int(_snapshot_sent_at[id])
	return age >= maxi(0, expected - lead) and age <= expected + grace

func _drain_critical_scans() -> void:
	_refresh_critical_budget()
	var row_limit := _critical_row_limit()
	var usec_limit := SNAPSHOT_CRITICAL_USEC_SLOW if _host_frame_ms >= HOST_SNAPSHOT_SLOW_FRAME_MS else SNAPSHOT_CRITICAL_USEC_NORMAL
	if _snapshot_critical_deferred.is_empty() or _critical_rows >= row_limit or (_critical_slices > 0 and _critical_usec >= usec_limit):
		return
	# Ready recipients always take precedence. When all are parked,
	# a single bounded speculative slice may prepare a likely near ACK.
	var now := Time.get_ticks_msec()
	var ids := []
	var candidates := []
	for id in _snapshot_critical_deferred:
		if _snapshot_inflight.has(id) and peers.has(id) and _snapshot_pending.has(id):
			_critical_ack_pauses += 1
			candidates.append(id)
			continue
		ids.append(id)
	var preparing := ids.is_empty()
	if preparing:
		for id in candidates:
			if _critical_ack_prepare_candidate(id, now) and _critical_ack_probe_allowed(id):
				ids.append(id)
	if ids.is_empty():
		return
	ids.sort_custom(func(a, b): return int(_snapshot_critical_deferred[a]) < int(_snapshot_critical_deferred[b]))
	# Rotate after the last served ticket, even across frames and repeated
	# publication calls. Coalescing keeps its ticket; completed work leaves.
	var cursor := 0
	for i in range(ids.size()):
		if int(_snapshot_critical_deferred[ids[i]]) > _critical_last_turn:
			cursor = i
			break
	while not ids.is_empty():
		if _critical_rows >= row_limit or (_critical_slices > 0 and _critical_usec >= usec_limit):
			break
		cursor %= ids.size()
		var id: int = ids[cursor]
		if not _snapshot_pending.has(id) or not peers.has(id):
			_finish_critical_ack_work(id, 0)
			_snapshot_critical_deferred.erase(id)
			_snapshot_critical_jobs.erase(id)
			ids.remove_at(cursor)
			continue
		var before: Dictionary = _snapshot_sent_state.get(id, _snapshot_baseline.get(id, {}))
		var after: Dictionary = _snapshot_pending[id]
		var cache: Dictionary = _snapshot_critical_indexes.get(id, {})
		if not is_same(cache.get("baseline"), before):
			_finish_critical_ack_work(id, 0)
			cache = {"baseline": before}
			_snapshot_critical_indexes[id] = cache
		var job: Dictionary = _snapshot_critical_jobs.get(id, {})
		if not is_same(job.get("before"), before) or not is_same(job.get("after"), after):
			job = _new_critical_job(before, after)
			job.peer_id = id
			_snapshot_critical_jobs[id] = job
			var personal_started := Time.get_ticks_usec()
			if before.is_empty() or _critical_personal(before, after):
				job.done = true
				job.critical = not before.is_empty()
			_critical_usec += Time.get_ticks_usec() - personal_started
		elif int(job.get("last_frame", -1)) != _critical_frame:
			_critical_resumes += 1
		job.last_frame = _critical_frame
		_critical_last_turn = int(_snapshot_critical_deferred[id])
		_critical_turns += 1
		var turn_slices := 0
		var mode := "short" if job.done else _critical_turn_plan(id, job, cache, now, _critical_cached_turn_rows(job, cache))
		_critical_turn_modes[mode] += 1
		var turn_limit := 1 if preparing else _critical_turn_limit(mode)
		var slice_rows := _critical_ack_prepare_limit(id) if preparing else SNAPSHOT_CRITICAL_SLICE_ROWS
		var rows_before := _critical_rows
		var index_sizes: Dictionary
		if preparing:
			index_sizes = {}
			for collection in ["survivors", "infected"]:
				index_sizes[collection] = cache.get(collection, {}).get("records", {}).size()
			_critical_ack_prepared[id] = _snapshot_inflight[id]
			_critical_ack_prepare_frame = _critical_frame
		while not job.done and turn_slices < turn_limit and _critical_rows < row_limit and (_critical_slices == 0 or _critical_usec < usec_limit):
			var allowance := mini(slice_rows, row_limit - _critical_rows)
			var started := Time.get_ticks_usec()
			_critical_rows += _critical_step(job, cache, allowance, preparing and slice_rows <= SNAPSHOT_CRITICAL_ACK_INDEX_FIRST_ROWS)
			_critical_usec += Time.get_ticks_usec() - started
			_critical_slices += 1
			turn_slices += 1
		if job.has("turn_remaining"):
			job.turn_remaining = maxi(0, int(job.turn_remaining) - (_critical_rows - rows_before))
		if preparing:
			var prepared_rows := _critical_rows - rows_before
			_critical_ack_prepare_slices += turn_slices
			_critical_ack_prepare_rows += prepared_rows
			if prepared_rows > 0:
				_finish_critical_ack_work(id, 0)
				_critical_ack_work[id] = {"rows": prepared_rows, "unchanged": true, "completed": job.done}
				for collection in ["survivors", "infected"]:
					if cache.has(collection):
						var added := maxi(0, cache[collection].records.size() - int(index_sizes[collection]))
						if added > 0:
							cache[collection].prepared_rows = added
		elif job.done and _critical_ack_work.has(id):
			var work: Dictionary = _critical_ack_work[id]
			_finish_critical_ack_work(id, int(work.rows) if work.unchanged else int(job.get("prepared_index_rows", 0)))
		if not job.done:
			if preparing:
				break
			cursor += 1
			continue
		_snapshot_queue_critical[id] = job.critical
		_critical_scans += 1
		_snapshot_critical_deferred.erase(id)
		_snapshot_critical_jobs.erase(id)
		ids.remove_at(cursor)
		if preparing:
			break

func get_critical_scan_budget() -> Dictionary:
	_refresh_critical_budget()
	return {"rows": _critical_rows, "limit": _critical_row_limit(), "usec": _critical_usec, "scans": _critical_scans, "deferred": _snapshot_critical_deferred.size(), "deferred_publications": _critical_deferred_count, "slices": _critical_slices, "resumes": _critical_resumes, "partial_jobs": _snapshot_critical_jobs.size(), "turns": _critical_turns, "last_turn": _critical_last_turn, "turn_modes": _critical_turn_modes.duplicate(), "estimate_refreshes": _critical_estimate_refreshes, "estimate_reuses": _critical_estimate_reuses, "direct_dispatches": _critical_direct_dispatches, "ack_pause_observations": _critical_ack_pauses, "ack_prepare_slices": _critical_ack_prepare_slices, "ack_prepare_rows": _critical_ack_prepare_rows}

func _critical_fields(before: Dictionary, after: Dictionary, fields: Array) -> bool:
	for field in fields:
		if before.has(field) and after.has(field) and before[field] != after[field]:
			return true
	return false

func _critical_health(before: Variant, after: Variant, threshold: float) -> bool:
	return (before is int or before is float) and (after is int or after is float) and (float(after) <= float(before) - threshold or (float(before) > 0.0 and float(after) <= 0.0))

func _critical_timer(before: Dictionary, after: Dictionary, key: String) -> bool:
	var old: Variant = before.get(key, 0.0)
	var next: Variant = after.get(key, 0.0)
	return (old is int or old is float) and (next is int or next is float) and (old > 0.0) != (next > 0.0)

func get_snapshot_critical_stats() -> Dictionary:
	return _snapshot_critical_stats.duplicate()

func _critical_snapshot(before: Dictionary, after: Dictionary, cache: Dictionary = {}) -> bool:
	return _critical_personal(before, after) or (not before.is_empty() and _critical_entities(before, after, cache))

func _critical_personal(before: Dictionary, after: Dictionary) -> bool:
	if before.is_empty():
		return false
	if _critical_fields(before, after, ["ended", "status", "sleeping", "magazine"]):
		return true
	var old_session: Variant = before.get("session", {})
	var new_session: Variant = after.get("session", {})
	if old_session is Dictionary and new_session is Dictionary:
		var old_base: Variant = old_session.get("base", {})
		var new_base: Variant = new_session.get("base", {})
		if old_base is Dictionary and new_base is Dictionary:
			var old_state: Variant = old_base.get("state", {})
			var new_state: Variant = new_base.get("state", {})
			if old_state is Dictionary and new_state is Dictionary:
				if _critical_health(old_state.get("health"), new_state.get("health"), 2.0) or _critical_fields(old_state, new_state, ["inventory", "stash", "in_shelter", "resting", "handling_level"]):
					return true
		var old_campaign: Variant = old_session.get("campaign", {})
		var new_campaign: Variant = new_session.get("campaign", {})
		if old_campaign is Dictionary and new_campaign is Dictionary and _critical_fields(old_campaign, new_campaign, ["permadead", "inventory", "stash", "skills"]):
			return true
	return false

func _critical_entities(before: Dictionary, after: Dictionary, cache: Dictionary) -> bool:
	var job := _new_critical_job(before, after)
	while not job.done:
		_critical_step(job, cache, SNAPSHOT_CRITICAL_SLICE_ROWS)
	return job.critical

func _new_critical_job(before: Dictionary, after: Dictionary) -> Dictionary:
	return {"before": before, "after": after, "collection": 0, "cursor": 0, "loaded": false, "indexing": false, "medium": [], "medium_phase": false, "sample_cursor": 0, "sample_near": 0, "sample_medium": 0, "sample_priority": [], "sample_priority_cursor": 0, "sample_skip_cursor": 0, "near_first": false, "strategy_ready": false, "done": not after.get("position") is Vector3, "critical": false}

func _critical_next_collection(job: Dictionary) -> void:
	job.erase("turn_remaining")
	job.collection += 1
	job.cursor = 0
	job.loaded = false
	job.indexing = false
	job.medium = []
	job.medium_phase = false
	job.sample_cursor = 0
	job.sample_near = 0
	job.sample_medium = 0
	job.sample_priority = []
	job.sample_priority_cursor = 0
	job.sample_skip_cursor = 0
	job.near_first = false
	job.strategy_ready = false
	job.erase("restore_order")
	job.erase("threat_checked")
	job.erase("threat_candidates")
	job.erase("threat_cursor")
	job.erase("threat_shift")
	job.erase("threat_shared_offset")
	job.erase("threat_priority")
	job.erase("priority_skip")
	job.done = job.collection >= 2

# Reuse is bounded and independent of the acknowledged state; it can
# change comparison order, but never skip an entity or reuse a result.
func _reuse_critical_strategy(job: Dictionary, count: int) -> bool:
	var id: int = job.get("peer_id", 0)
	if id == 0 or not _snapshot_critical_strategy.has(id):
		return false
	var hint: Dictionary = _snapshot_critical_strategy[id]
	var observer: Vector3 = job.after.position
	if hint.count != count or hint.remaining <= 0 or observer.distance_squared_to(hint.observer) > SNAPSHOT_CRITICAL_STRATEGY_MOVE_SQUARED:
		_snapshot_critical_strategy.erase(id)
		return false
	hint.remaining -= 1
	job.near_first = hint.near_first
	job.strategy_ready = true
	_snapshot_critical_stats.strategy_reuses += 1
	return true

func _remember_critical_strategy(job: Dictionary, count: int) -> void:
	var id: int = job.get("peer_id", 0)
	if id != 0:
		_snapshot_critical_strategy[id] = {"count": count, "observer": job.after.position, "near_first": job.near_first, "remaining": SNAPSHOT_CRITICAL_STRATEGY_REUSES}

# Four bounded hints per recipient. Prioritize recurrent detections,
# then recency. Slots are suggestions, never cached classifications.
func _critical_threat_rank(a: Dictionary, b: Dictionary) -> bool:
	if a.score != b.score:
		return a.score > b.score
	if a.at != b.at:
		return a.at > b.at
	return a.slot < b.slot

func _remember_critical_threat(job: Dictionary, actor: Dictionary, slot: int) -> void:
	var peer_id: int = job.get("peer_id", 0)
	if peer_id == 0 or not job.near_first:
		return
	var identity: Variant = actor.get("id")
	var point: Variant = actor.get("position")
	if not (identity is String or identity is StringName or identity is int) or not point is Vector3 or point.distance_squared_to(job.after.position) > SNAPSHOT_CRITICAL_NEAR_SQUARED:
		return
	var now := Time.get_ticks_msec()
	var hints: Array = _snapshot_critical_threat.get(peer_id, [])
	var score := 1
	var direction := 0
	var stride := 0
	for i in range(hints.size() - 1, -1, -1):
		var hint: Dictionary = hints[i]
		var age := now - int(hint.at)
		if hint.id == identity:
			if age >= 0 and age <= SNAPSHOT_CRITICAL_THREAT_MAX_AGE_MS:
				score = mini(SNAPSHOT_CRITICAL_THREAT_SCORE_CAP, int(hint.score) + 1)
				direction = int(hint.get("direction", 0))
				stride = int(hint.get("stride", 0))
			hints.remove_at(i)
		elif age < 0 or age > SNAPSHOT_CRITICAL_THREAT_MAX_AGE_MS or hint.remaining <= 0:
			hints.remove_at(i)
	hints.append({"id": identity, "slot": slot, "at": now, "remaining": SNAPSHOT_CRITICAL_THREAT_REUSES, "score": score, "direction": direction, "stride": stride})
	hints.sort_custom(_critical_threat_rank)
	if hints.size() > SNAPSHOT_CRITICAL_THREAT_CAP:
		hints.pop_back()
	_snapshot_critical_threat[peer_id] = hints

# A verified displacement of one actor can suggest a common list shift
# for the next actor in this same immutable publication. Keep slot zero
# first and preserve all four neighbors, even when the suggestion is wrong.
func _critical_threat_offset(hint: Dictionary, shift: int, shared: int) -> int:
	if shift == 0:
		return 0
	var preferred := 1 if int(hint.get("direction", 0)) > 0 else -1
	var wide_first := int(hint.get("stride", 0)) > 0
	if shared != 0 and absi(shared) <= SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS:
		if shift == 1:
			return shared
		var shared_distance := absi(shared)
		if wide_first:
			shared_distance = SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS + 1 - shared_distance
		var shared_rank := 2 * shared_distance - (1 if signi(shared) == preferred else 0)
		if shift <= shared_rank:
			shift -= 1
	var distance := (shift + 1) >> 1
	if wide_first:
		distance = SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS + 1 - distance
	return distance * (preferred if shift % 2 == 1 else -preferred)

func _probe_critical_threat(job: Dictionary, current: Array, allowance: int = 1) -> int:
	var peer_id: int = job.get("peer_id", 0)
	if not job.has("threat_candidates") and not _snapshot_critical_threat.has(peer_id):
		job.threat_checked = true
		return 0
	var hints: Array = _snapshot_critical_threat.get(peer_id, [])
	if not job.has("threat_candidates"):
		job.threat_candidates = hints.duplicate()
		job.threat_cursor = 0
		job.threat_priority = []
	var candidates: Array = job.threat_candidates
	var visits := 0
	var now := Time.get_ticks_msec()
	while int(job.threat_cursor) < candidates.size() and visits < allowance:
		var hint: Dictionary = candidates[job.threat_cursor]
		var shift: int = job.get("threat_shift", 0)
		var age := now - int(hint.at)
		if shift == 0:
			if age < 0 or age > SNAPSHOT_CRITICAL_THREAT_MAX_AGE_MS or hint.remaining <= 0 or int(hint.slot) < int(job.cursor):
				hints.erase(hint)
				job.threat_cursor += 1
				continue
			hint.remaining -= 1
		var offset := _critical_threat_offset(hint, shift, int(job.get("threat_shared_offset", 0)))
		var slot: int = int(hint.slot) + offset
		job.threat_shift = shift + 1
		var finished := shift >= 2 * SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS
		if slot >= int(job.cursor) and slot < current.size():
			visits += 1
			_snapshot_critical_stats.threat_probes += 1
			if shift > 0:
				_snapshot_critical_stats.threat_shift_probes += 1
			var actor: Variant = current[slot]
			if actor is Dictionary and actor.get("id") == hint.id:
				finished = true
				if actor.get("position") is Vector3 and actor.position.distance_squared_to(job.after.position) <= SNAPSHOT_CRITICAL_NEAR_SQUARED:
					hint.slot = slot
					if shift > 0 and shift == 1 and offset == int(job.get("threat_shared_offset", 0)):
						_snapshot_critical_stats.threat_shared_hits += 1
					job.threat_shared_offset = offset
					_snapshot_critical_stats.threat_hits += 1
					if shift > 0:
						_snapshot_critical_stats.threat_shift_hits += 1
						hint.direction = clampi(int(hint.get("direction", 0)) + (1 if offset > 0 else -1), -SNAPSHOT_CRITICAL_THREAT_DIRECTION_CAP, SNAPSHOT_CRITICAL_THREAT_DIRECTION_CAP)
						hint.stride = clampi(int(hint.get("stride", 0)) + (1 if absi(offset) == SNAPSHOT_CRITICAL_THREAT_SHIFT_RADIUS else -1), -SNAPSHOT_CRITICAL_THREAT_DIRECTION_CAP, SNAPSHOT_CRITICAL_THREAT_DIRECTION_CAP)
					job.threat_cursor += 1
					job.threat_shift = 0
					if not job.sample_priority.has(slot):
						job.threat_priority.append(slot)
						job.sample_priority.insert(int(job.sample_priority_cursor), slot)
						break
					continue
		if finished:
			hints.erase(hint)
			job.threat_cursor += 1
			job.threat_shift = 0
	if hints.is_empty():
		_snapshot_critical_threat.erase(peer_id)
	if int(job.threat_cursor) >= candidates.size():
		job.threat_checked = true
		if not job.threat_priority.is_empty():
			job.priority_skip = job.sample_priority.duplicate()
			job.priority_skip.sort()
	return visits

func _critical_threat_probe_pending(job: Dictionary) -> bool:
	return job.has("threat_candidates") and not job.get("threat_checked", false)

func _critical_threat_probe_ready(job: Dictionary) -> bool:
	return int(job.sample_priority_cursor) >= job.get("threat_priority", []).size()

# Each step consumes at most the supplied number of actual record visits.
# Partial indexes are validated completely before any match can be used.
func _critical_step(job: Dictionary, cache: Dictionary, allowance: int, index_first: bool = false) -> int:
	var visits := 0
	while not job.done and visits < allowance:
		var collection: String = ["survivors", "infected"][job.collection]
		var old: Variant = job.before.get(collection, [])
		var current: Variant = job.after.get(collection, [])
		if not old is Array or not current is Array or old.size() > SNAPSHOT_CRITICAL_SCAN_LIMIT or current.size() > SNAPSHOT_CRITICAL_SCAN_LIMIT:
			_critical_next_collection(job)
			continue
		var id_field := "identity" if collection == "survivors" else "id"
		# Restore the spatial strategy only after the tiny preparation.
		# The current cursor is the unprocessed suffix, not the whole array.
		# Never reset it or invalidate a partially constructed index.
		if job.get("restore_order", false) and not index_first and not job.indexing:
			job.erase("restore_order")
			if current.size() - int(job.cursor) >= SNAPSHOT_CRITICAL_NEAR_FIRST_MIN:
				job.strategy_ready = false
				job.erase("turn_remaining")
		# Probe a bounded, evenly spaced subset including both endpoints.
		# This selects ordering only; no candidate is excluded by sampling.
		if not job.strategy_ready:
			if collection != "infected" or current.size() < SNAPSHOT_CRITICAL_NEAR_FIRST_MIN:
				job.strategy_ready = true
			elif index_first and job.sample_cursor == 0:
				# Tiny speculative slices should reach a real nearby actor
				# before spending their budget on ordering samples. Direct
				# order is exact; never overwrite the learned spatial hint.
				job.strategy_ready = true
				job.near_first = false
				job.restore_order = true
				job.erase("turn_remaining")
				_snapshot_critical_stats.direct_scans += 1
			elif job.sample_cursor == 0 and _reuse_critical_strategy(job, current.size()):
				job.erase("turn_remaining")
				_snapshot_critical_stats["near_first_scans" if job.near_first else "direct_scans"] += 1
			else:
				var observer_sample: Vector3 = job.after.position
				var sample_start: int = job.cursor
				while job.sample_cursor < SNAPSHOT_CRITICAL_SPATIAL_SAMPLES and visits < allowance:
					var sample_index := sample_start + int(float(job.sample_cursor * (current.size() - 1 - sample_start)) / (SNAPSHOT_CRITICAL_SPATIAL_SAMPLES - 1))
					var sample: Variant = current[sample_index]
					job.sample_cursor += 1
					visits += 1
					_snapshot_critical_stats.spatial_samples += 1
					if sample is Dictionary:
						var point: Variant = sample.get("position")
						if point is Vector3:
							var distance: float = point.distance_squared_to(observer_sample)
							if distance <= SNAPSHOT_CRITICAL_NEAR_SQUARED:
								job.sample_near += 1
								job.sample_priority.append(sample_index)
							elif distance <= SNAPSHOT_CRITICAL_RADIUS_SQUARED:
								job.sample_medium += 1
				if job.sample_cursor < SNAPSHOT_CRITICAL_SPATIAL_SAMPLES:
					break
				job.near_first = job.sample_near > 0 and job.sample_medium >= 2
				if not job.near_first:
					job.sample_priority.clear()
				job.strategy_ready = true
				job.erase("turn_remaining")
				# A suffix sample may not describe the full collection.
				if sample_start == 0:
					_remember_critical_strategy(job, current.size())
				_snapshot_critical_stats["near_first_scans" if job.near_first else "direct_scans"] += 1
				if visits >= allowance:
					break
		if job.indexing:
			var entry: Dictionary = cache[collection]
			var index_cursor: int = entry.cursor
			var indexed: Dictionary = entry.records
			var end := mini(old.size(), index_cursor + allowance - visits)
			var indexed_visits := 0
			while index_cursor < end:
				var record: Variant = old[index_cursor]
				index_cursor += 1
				visits += 1
				indexed_visits += 1
				var id: Variant = record.get(id_field) if record is Dictionary else null
				if not (id is String or id is StringName or id is int) or indexed.has(id):
					indexed.clear()
					index_cursor = old.size()
					break
				indexed[id] = record
			_snapshot_critical_stats.indexed_rows += indexed_visits
			entry.cursor = index_cursor
			if index_cursor >= old.size():
				entry.complete = true
				job.erase("turn_remaining")
				job.indexing = false
				job.loaded = true
				if indexed.is_empty():
					_critical_next_collection(job)
				else:
					job.prepared_index_rows = int(job.get("prepared_index_rows", 0)) + int(entry.get("prepared_rows", 0))
			continue
		if collection == "infected" and current.size() >= SNAPSHOT_CRITICAL_NEAR_FIRST_MIN and (not index_first or _critical_threat_probe_pending(job)) and not job.medium_phase and not job.get("threat_checked", false) and _critical_threat_probe_ready(job):
			visits += _probe_critical_threat(job, current, allowance - visits)
			if visits >= allowance:
				break
		# Sampled close actors have already passed the spatial check.
		# In mixed hordes, compare them first, but only against a completely
		# validated immutable index. Each comparison charges one row visit.
		var priority: Array = job.sample_priority
		var priority_end: int = job.threat_priority.size() if _critical_threat_probe_pending(job) else priority.size()
		if int(job.sample_priority_cursor) < priority_end:
			if not job.loaded:
				if not cache.has(collection) or not is_same(cache[collection].source, old):
					cache[collection] = {"source": old, "records": {}, "cursor": 0, "complete": false}
					_snapshot_critical_stats.index_builds += 1
				if not cache[collection].complete:
					job.indexing = true
					continue
				job.loaded = true
				if not cache[collection].records.is_empty():
					job.prepared_index_rows = int(job.get("prepared_index_rows", 0)) + int(cache[collection].get("prepared_rows", 0))
				_snapshot_critical_stats.index_hits += 1
			var sample_records: Dictionary = cache[collection].records
			if sample_records.is_empty():
				_critical_next_collection(job)
				continue
			while int(job.sample_priority_cursor) < priority_end and visits < allowance:
				var sampled_actor: Dictionary = current[priority[job.sample_priority_cursor]]
				job.sample_priority_cursor += 1
				visits += 1
				_snapshot_critical_stats.sample_priority_visits += 1
				var sampled_previous: Variant = sample_records.get(sampled_actor.get(id_field))
				if sampled_previous is Dictionary:
					_snapshot_critical_stats.actor_comparisons += 1
					if _critical_actor_changed(sampled_previous, sampled_actor, collection):
						_remember_critical_threat(job, sampled_actor, int(priority[int(job.sample_priority_cursor) - 1]))
						job.done = true
						job.critical = true
						break
			if job.done or visits >= allowance:
				break
		if _critical_threat_probe_pending(job):
			continue
		var cursor: int = job.cursor
		var loaded: bool = job.loaded
		var records: Dictionary = cache[collection].records if loaded else {}
		var observer: Vector3 = job.after.position
		var medium: Array = job.medium
		var medium_phase: bool = job.medium_phase
		var near_first: bool = job.near_first
		if medium_phase:
			current = medium
		var comparisons := 0
		var postponed := 0
		var invalid_index := false
		var skip_priority: Array = job.get("priority_skip", priority)
		var skip_cursor: int = job.sample_skip_cursor
		var skip_index: int = skip_priority[skip_cursor] if not medium_phase and skip_cursor < skip_priority.size() else -1
		while cursor < current.size() and visits < allowance:
			# These positions were already compared in this immutable job.
			# Skipping bounded priority indices does not read another record.
			if cursor == skip_index:
				cursor += 1
				skip_cursor += 1
				skip_index = skip_priority[skip_cursor] if skip_cursor < skip_priority.size() else -1
				continue
			var actor: Variant = current[cursor]
			visits += 1
			if not medium_phase:
				if not actor is Dictionary:
					cursor += 1
					continue
				var point: Variant = actor.get("position")
				if not point is Vector3:
					cursor += 1
					continue
				var distance: float = point.distance_squared_to(observer)
				if distance > SNAPSHOT_CRITICAL_RADIUS_SQUARED:
					cursor += 1
					continue
				# For large hordes, examine close threats first. Medium
				# range candidates remain bounded by the original array.
				if near_first and distance > SNAPSHOT_CRITICAL_NEAR_SQUARED:
					medium.append(actor)
					postponed += 1
					cursor += 1
					continue
			if not loaded:
				if not cache.has(collection) or not is_same(cache[collection].source, old):
					cache[collection] = {"source": old, "records": {}, "cursor": 0, "complete": false}
					_snapshot_critical_stats.index_builds += 1
				if not cache[collection].complete:
					job.indexing = true
					break # Resume this actor once its baseline is validated.
				loaded = true
				records = cache[collection].records
				if not records.is_empty():
					job.prepared_index_rows = int(job.get("prepared_index_rows", 0)) + int(cache[collection].get("prepared_rows", 0))
				_snapshot_critical_stats.index_hits += 1
			if records.is_empty():
				invalid_index = true
				break
			cursor += 1
			var id: Variant = actor.get(id_field)
			var previous: Variant = records.get(id)
			if previous is Dictionary:
				comparisons += 1
				if _critical_actor_changed(previous, actor, collection):
					if collection == "infected" and not medium_phase:
						_remember_critical_threat(job, actor, cursor - 1)
					job.done = true
					job.critical = true
					break
		_snapshot_critical_stats.actor_comparisons += comparisons
		_snapshot_critical_stats.medium_deferred += postponed
		job.cursor = cursor
		job.sample_skip_cursor = skip_cursor
		job.loaded = loaded
		if not job.done:
			if invalid_index:
				_critical_next_collection(job)
			elif cursor >= current.size():
				if not medium_phase and not medium.is_empty():
					job.medium_phase = true
					job.erase("turn_remaining")
					job.cursor = 0
				else:
					if not loaded:
						_snapshot_critical_stats.no_nearby += 1
					_critical_next_collection(job)
	return visits

func _critical_actor_changed(previous: Dictionary, actor: Dictionary, collection: String) -> bool:
	# The common path is stable health/flags with ordinary timer ticks.
	# Avoid per-actor arrays, redundant has() calls and timer helper calls.
	# Missing keys keep the old classification.
	var old_health: Variant = previous.get("health")
	var health: Variant = actor.get("health")
	if (old_health is int or old_health is float) and (health is int or health is float) and (float(health) <= float(old_health) - 1.0 or (float(old_health) > 0.0 and float(health) <= 0.0)):
		return true
	if previous.get("active") != actor.get("active") and previous.has("active") and actor.has("active"):
		return true
	if previous.get("attack_pending") != actor.get("attack_pending") and previous.has("attack_pending") and actor.has("attack_pending"):
		return true
	if collection == "survivors":
		return previous.get("status") != actor.get("status") and previous.has("status") and actor.has("status")
	for key in SNAPSHOT_CRITICAL_TIMERS:
		var old: Variant = previous.get(key, 0.0)
		var next: Variant = actor.get(key, 0.0)
		if (old is int or old is float) and (next is int or next is float) and old != next and (old > 0.0) != (next > 0.0):
			return true
	return false

func _snapshot_due(id: int, now: int) -> bool:
	if now >= int(_snapshot_next_send.get(id, 0)):
		return true
	if not _snapshot_queue_critical.get(id, false) or now < int(_snapshot_critical_boost_at.get(id, 0)):
		return false
	var sent := int(_snapshot_bandwidth.get(id, {}).get("sent_at", now))
	return now >= sent + maxi(SNAPSHOT_CAMPAIGN_MS, _snapshot_quality_interval(id))

func _refresh_host_snapshot_budget() -> void:
	var frame := Engine.get_process_frames()
	if frame != _host_snapshot_frame:
		_host_snapshot_frame = frame
		_host_snapshot_count = 0
		_host_snapshot_usec = 0
		_host_snapshot_compared = false

func _host_snapshot_limit() -> int:
	return 1 if _host_frame_ms >= HOST_SNAPSHOT_SLOW_FRAME_MS else HOST_SNAPSHOT_FRAME_LIMIT

func _host_snapshot_slot_available() -> bool:
	_refresh_host_snapshot_budget()
	return _host_snapshot_count < _host_snapshot_limit() and (_host_snapshot_count == 0 or _host_snapshot_usec < HOST_SNAPSHOT_SOFT_USEC)

func get_host_snapshot_schedule() -> Dictionary:
	_refresh_host_snapshot_budget()
	return {"frame": _host_snapshot_frame, "sent": _host_snapshot_count, "limit": _host_snapshot_limit(), "build_usec": _host_snapshot_usec, "pending": _snapshot_pending.size(), "peak_per_frame": _host_snapshot_peak}

func _snapshot_eligible(id: int, now: int) -> bool:
	return peers.has(id) and _snapshot_pending.has(id) and not _snapshot_inflight.has(id) and _snapshot_due(id, now)

func _snapshot_has_eligible_pending(now: int) -> bool:
	for id in _snapshot_pending:
		if _snapshot_eligible(id, now):
			return true
	return false

func _send_snapshot_now(peer_id: int, state: Dictionary) -> Error:
	_refresh_host_snapshot_budget()
	var started := Time.get_ticks_usec()
	var source := _api
	_host_snapshot_count += 1
	_host_snapshot_peak = maxi(_host_snapshot_peak, _host_snapshot_count)
	_snapshot_sequence += 1
	var sequence := _snapshot_sequence
	_snapshot_inflight[peer_id] = sequence
	var now := Time.get_ticks_msec()
	_snapshot_sent_at[peer_id] = now
	_snapshot_next_send[peer_id] = now + _snapshot_interval(peer_id)
	var packet := {"type": "snapshot", "sequence": sequence, "data": state}
	var raw := var_to_bytes(packet)
	var full_bytes := raw.size()
	var delivered := state
	var held := 0
	var delta_raw := PackedByteArray()
	var projected := {"state": state, "held": 0}
	var refresh: Dictionary = _snapshot_pose_refresh.get(peer_id, {}).duplicate()
	var moving_due := now >= int(refresh.get("moving", 0))
	var idle_due := now >= int(refresh.get("idle", 0))
	if _snapshot_baseline.has(peer_id) and now - int(_snapshot_full_at.get(peer_id, 0)) < FULL_SNAPSHOT_INTERVAL_MS:
		projected = _project_infected_presentation(_snapshot_baseline[peer_id], state, moving_due, idle_due)
		var delta := _build_snapshot_delta(_snapshot_baseline[peer_id], projected.state)
		var candidate := {"type": "snapshot_delta", "sequence": sequence, "base": _snapshot_baseline_sequence[peer_id], "changes": delta.changes, "removed": delta.removed}
		if not delta.entities.is_empty():
			candidate["entities"] = delta.entities
		if _valid(candidate):
			var encoded := var_to_bytes(candidate)
			if encoded.size() <= MAX_SNAPSHOT_PACKET_BYTES:
				delta_raw = encoded
	var selection := _choose_snapshot_wire(raw, delta_raw, started, peer_id)
	var wire: PackedByteArray = selection.wire
	if selection.delta:
		packet = {"type": "snapshot_delta"}
		raw = delta_raw
		delivered = projected.state
		held = projected.held
	_snapshot_critical_indexes.erase(peer_id)
	_snapshot_sent_state[peer_id] = delivered.duplicate(true)
	if held > 0:
		_snapshot_exact_inflight[peer_id] = state.duplicate(true)
	else:
		_snapshot_exact_inflight.erase(peer_id)
	_snapshot_sent_delta[peer_id] = packet.type == "snapshot_delta"
	var result := _send_bytes(peer_id, wire, 2)
	if result != OK and _snapshot_inflight.get(peer_id) == sequence:
		_snapshot_inflight.erase(peer_id)
		_snapshot_sent_at.erase(peer_id)
		_snapshot_sent_state.erase(peer_id)
		_snapshot_sent_delta.erase(peer_id)
		_snapshot_exact_inflight.erase(peer_id)
	elif result == OK and _snapshot_inflight.get(peer_id) == sequence:
		if packet.type == "snapshot":
			_snapshot_full_at[peer_id] = now
		if moving_due or packet.type == "snapshot":
			refresh["moving"] = now + PRESENTATION_MOVING_MS
		if idle_due or packet.type == "snapshot":
			refresh["idle"] = now + PRESENTATION_IDLE_MS
		_snapshot_pose_refresh[peer_id] = refresh
		var stats: Dictionary = _snapshot_wire_stats.get(peer_id, {"full": 0, "delta": 0, "bytes": 0, "equivalent_full_bytes": 0, "raw_selected_bytes": 0, "compressed": 0, "pose_samples_deferred": 0})
		stats.pose_samples_deferred += held
		stats["full" if packet.type == "snapshot" else "delta"] += 1
		stats.bytes += wire.size()
		stats.raw_selected_bytes += raw.size()
		if wire.size() < raw.size():
			stats.compressed += 1
		stats.equivalent_full_bytes += full_bytes
		_snapshot_wire_stats[peer_id] = stats
		_record_snapshot_bandwidth(peer_id, wire.size(), now)
		_charge_host_wire(wire.size(), now)
	if source == _api:
		var cost := Time.get_ticks_usec() - started
		_host_snapshot_usec += cost
		if peers.has(peer_id):
			var previous: float = _snapshot_build_cost.get(peer_id, float(cost))
			_snapshot_build_cost[peer_id] = lerpf(previous, float(cost), 0.25)
	return result

# Presentation LOD never delays position, membership, health, AI or combat.
# Only frame/progress of stable distant poses can reuse the acknowledged sample.
func _presentation_tier(record: Dictionary, previous: Dictionary, observer: Vector3) -> int:
	if not record.get("position") is Vector3 or not previous.get("position") is Vector3:
		return 0
	if not record.get("active") == true or not previous.get("active") == true:
		return 0
	for key in ["kind", "health", "alert_state", "animation", "facing", "status", "status_visible", "tint"]:
		if not record.has(key) or not previous.has(key) or not _delta_value_equal(record[key], previous[key]):
			return 0
	if record.alert_state != "idle" or record.kind == "special":
		return 0
	for sample in [record, previous]:
		if sample.get("attack_pending", true) or float(sample.get("attack_time", 1.0)) > 0.0 or float(sample.get("stun_time", 1.0)) > 0.0 or float(sample.get("knockdown_time", 1.0)) > 0.0:
			return 0
	var distance := minf(observer.distance_to(record.position), observer.distance_to(previous.position))
	if distance < PRESENTATION_NEAR_RADIUS or record.position.distance_to(previous.position) > 1.25:
		return 0
	if not record.get("velocity") is Vector3 or not previous.get("velocity") is Vector3:
		return 0
	if distance < PRESENTATION_FAR_RADIUS or record.velocity.length_squared() > 0.01 or previous.velocity.length_squared() > 0.01:
		return 1
	return 2

func _project_infected_presentation(baseline: Dictionary, state: Dictionary, moving_due: bool, idle_due: bool) -> Dictionary:
	if (moving_due and idle_due) or not state.get("position") is Vector3:
		return {"state": state, "held": 0}
	var old := _entity_index(baseline.get("infected"), "id")
	var current := _entity_index(state.get("infected"), "id")
	if old.is_empty() or current.is_empty():
		return {"state": state, "held": 0}
	var projected := state.duplicate()
	var infected: Array = []
	var held := 0
	for id in current.order:
		var record: Dictionary = current.records[id]
		if old.records.has(id):
			var previous: Dictionary = old.records[id]
			var tier := _presentation_tier(record, previous, state.position)
			if (tier == 1 and not moving_due) or (tier == 2 and not idle_due):
				if record.has("frame") and previous.has("frame") and record.has("frame_progress") and previous.has("frame_progress") and (record.frame != previous.frame or record.frame_progress != previous.frame_progress):
					record = record.duplicate()
					record.frame = previous.frame
					record.frame_progress = previous.frame_progress
					held += 1
		infected.append(record)
	if held == 0:
		return {"state": state, "held": 0}
	projected.infected = infected
	return {"state": projected, "held": held}

# Prefer the smaller raw representation as before. A bounded optional
# second compression compares the actual application wire envelopes.
# Keyframes/repairs provide no delta candidate and stay full.
func _choose_snapshot_wire(full_raw: PackedByteArray, delta_raw: PackedByteArray, started_usec: int, peer_id: int = 0) -> Dictionary:
	var use_delta := not delta_raw.is_empty() and delta_raw.size() < full_raw.size()
	var primary := delta_raw if use_delta else full_raw
	var wire := _pack_snapshot_bytes(primary)
	if delta_raw.is_empty():
		return {"wire": wire, "delta": use_delta}
	var alternate := full_raw if use_delta else delta_raw
	_refresh_host_snapshot_budget()
	var elapsed := maxi(0, Time.get_ticks_usec() - started_usec)
	if _host_snapshot_compared or _host_frame_ms >= HOST_SNAPSHOT_SLOW_FRAME_MS or _host_snapshot_usec + elapsed >= SNAPSHOT_COMPARE_SOFT_USEC or wire.size() < SNAPSHOT_COMPARE_MIN_WIRE or alternate.size() < SNAPSHOT_COMPRESS_MIN_BYTES or alternate.size() > SNAPSHOT_COMPARE_MAX_BYTES:
		_snapshot_selection_stats.skipped += 1
		return {"wire": wire, "delta": use_delta}
	var history := _selection_history_for(peer_id, use_delta, primary.size(), wire.size(), alternate.size())
	if not history.is_empty() and history.remaining > 0:
		history.remaining -= 1
		history.learned_skips += 1
		_snapshot_selection_stats.skipped += 1
		return {"wire": wire, "delta": use_delta}
	_host_snapshot_compared = true
	var started := Time.get_ticks_usec()
	var alternate_wire := _pack_snapshot_bytes(alternate)
	var cost := Time.get_ticks_usec() - started
	_snapshot_selection_stats.comparisons += 1
	_snapshot_selection_stats.extra_usec += cost
	_snapshot_selection_stats.alternate_raw_bytes += alternate.size()
	var savings := wire.size() - alternate_wire.size()
	var won := savings >= SNAPSHOT_COMPARE_MIN_SAVINGS and alternate_wire.size() <= wire.size() * 0.9
	if not history.is_empty():
		_record_selection_result(history, won, cost, savings)
	if won:
		_snapshot_selection_stats.wins += 1
		_snapshot_selection_stats.bytes_saved += savings
		return {"wire": alternate_wire, "delta": not use_delta}
	return {"wire": wire, "delta": use_delta}

# Learning is private to a connected recipient and the last sampled
# size regime. No snapshot data or credentials are retained here.
func _selection_history_for(peer_id: int, use_delta: bool, primary_raw: int, primary_wire: int, alternate_raw: int) -> Dictionary:
	if peer_id <= 1 or not peers.has(peer_id):
		return {}
	var history: Dictionary = _snapshot_selection_history.get(peer_id, {})
	var shape := [primary_raw, primary_wire, alternate_raw]
	if history.is_empty():
		history = {"samples": 0, "wins": 0, "learned_skips": 0, "misses": 0, "remaining": 0, "cost_usec": 0.0, "bytes_saved": 0, "shape": shape, "delta": use_delta}
		_snapshot_selection_history[peer_id] = history
	else:
		var changed: bool = history.delta != use_delta
		for i in range(shape.size()):
			if shape[i] >= history.shape[i] * 2 or shape[i] * 2 <= history.shape[i]:
				changed = true
		if changed:
			history.misses = 0
			history.remaining = 0
			history.cost_usec = 0.0
			history.shape = shape
			history.delta = use_delta
	return history

func _record_selection_result(history: Dictionary, won: bool, cost: int, savings: int) -> void:
	history.samples += 1
	history.cost_usec = float(cost) if history.cost_usec == 0.0 else lerpf(history.cost_usec, float(cost), 0.25)
	if won:
		history.wins += 1
		history.bytes_saved += savings
		history.misses = 0
		history.remaining = 0
	else:
		history.misses = mini(history.misses + 1, SNAPSHOT_LEARN_MISSES + 2)
		if history.misses >= SNAPSHOT_LEARN_MISSES:
			history.remaining = SNAPSHOT_LEARN_MAX_SKIP if history.misses > SNAPSHOT_LEARN_MISSES or history.cost_usec >= 500.0 else SNAPSHOT_LEARN_BASE_SKIP

func get_snapshot_selection_stats() -> Dictionary:
	return _snapshot_selection_stats.duplicate()

func get_peer_snapshot_selection_stats(peer_id: int) -> Dictionary:
	return _snapshot_selection_history.get(peer_id, {}).duplicate(true)

# Compress only large snapshots when the entire envelope actually saves bytes.
# No quantization: Godot Variant types and exact values survive the round trip.
func _pack_snapshot_bytes(raw: PackedByteArray) -> PackedByteArray:
	if raw.size() < SNAPSHOT_COMPRESS_MIN_BYTES or raw.size() > MAX_SNAPSHOT_PACKET_BYTES:
		return raw
	var compressed := raw.compress(FileAccess.COMPRESSION_DEFLATE)
	if compressed.is_empty():
		return raw
	var wire := var_to_bytes({"type": "snapshot_packed", "codec": "deflate-v1", "size": raw.size(), "bytes": compressed})
	if wire.size() <= raw.size() - SNAPSHOT_COMPRESS_MIN_SAVINGS and wire.size() <= raw.size() * SNAPSHOT_COMPRESS_RATIO:
		return wire
	return raw

func _unpack_snapshot(packet: Dictionary) -> Dictionary:
	if packet.size() != 4 or packet.get("codec") != "deflate-v1" or not packet.get("size") is int or not packet.get("bytes") is PackedByteArray:
		return {}
	var size: int = packet.size
	var compressed: PackedByteArray = packet.bytes
	if size < SNAPSHOT_COMPRESS_MIN_BYTES or size > MAX_SNAPSHOT_PACKET_BYTES or compressed.is_empty() or compressed.size() >= size:
		return {}
	var raw := compressed.decompress(size, FileAccess.COMPRESSION_DEFLATE)
	if raw.size() != size:
		return {}
	var decoded: Variant = bytes_to_var(raw)
	if not decoded is Dictionary or decoded.get("type") not in ["snapshot", "snapshot_delta"] or not _valid(decoded):
		return {}
	return decoded

func get_delta_build_stats() -> Dictionary:
	return _delta_build_stats.duplicate()

func _encode_delta_value(value: Variant) -> PackedByteArray:
	var encoded := var_to_bytes(value)
	_delta_build_stats.encodes += 1
	_delta_build_stats.encoded_bytes += encoded.size()
	return encoded

# A native inequality is sufficient to send a replacement. Native equality
# alone is not sufficient for containers, floats or vectors: retain the
# exact Variant serialization comparison for those (including signed zero).
func _delta_value_equal(before: Variant, after: Variant) -> bool:
	if typeof(before) != typeof(after) or before != after:
		_delta_build_stats.fast_compares += 1
		return false
	match typeof(before):
		TYPE_NIL, TYPE_BOOL, TYPE_INT, TYPE_STRING, TYPE_STRING_NAME, TYPE_PACKED_BYTE_ARRAY:
			_delta_build_stats.fast_compares += 1
			return true
	return _encode_delta_value(before) == _encode_delta_value(after)

# Other fields remain top-level replacements. Only explicitly identified entity
# collections get granular patches, preserving exact order and membership.
func _build_snapshot_delta(baseline: Dictionary, state: Dictionary, property_patches: bool = true, compact_fields: bool = true, indexed_fields: bool = true, binary_fields: bool = true, numeric_fields: bool = true, run_headers: bool = true, differential_fields: bool = true) -> Dictionary:
	_delta_build_stats.builds += 1
	var changes: Dictionary = {}
	var removed: Array = []
	var entities: Dictionary = {}
	for key in state:
		if baseline.has(key):
			if ENTITY_ID_FIELDS.has(key):
				# Serialize the current collection once, retaining its exact size
				# for the patch/full choice. The outer one-key wrapper is common
				# to both alternatives, so comparing value sizes is equivalent.
				var encoded := _encode_delta_value(state[key])
				if _encode_delta_value(baseline[key]) == encoded:
					continue
				var patch := _build_entity_patch(baseline[key], state[key], ENTITY_ID_FIELDS[key], property_patches, compact_fields, indexed_fields, binary_fields, numeric_fields, run_headers, differential_fields)
				if not patch.is_empty():
					_delta_build_stats.reused_sizes += 1
					if _encode_delta_value(patch).size() < encoded.size():
						entities[key] = patch
						continue
			elif _delta_value_equal(baseline[key], state[key]):
				continue
		changes[key] = state[key]
	for key in baseline:
		if not state.has(key):
			removed.append(key)
	return {"changes": changes, "removed": removed, "entities": entities}

func _entity_index(value: Variant, id_field: String) -> Dictionary:
	if not value is Array or value.size() > MAX_ENTITY_PATCH_RECORDS:
		return {}
	var records: Dictionary = {}
	var order: Array = []
	for record in value:
		if not record is Dictionary:
			return {}
		var id: Variant = record.get(id_field)
		if not (id is String or id is StringName or id is int) or records.has(id):
			return {}
		records[id] = record
		order.append(id)
	return {"records": records, "order": order}

func _build_record_fields(before: Dictionary, after: Dictionary, id_field: String) -> Dictionary:
	if not _same_entity_id(before.get(id_field), after.get(id_field)):
		return {}
	var changes := {}
	var removed := []
	for key in after:
		if not before.has(key) or not _delta_value_equal(before[key], after[key]):
			changes[key] = after[key]
	for key in before:
		if not after.has(key):
			removed.append(key)
	var patch := {"changes": changes, "removed": removed}
	# Dictionary key type and insertion order must remain byte-exact.
	var rebuilt := _apply_record_fields(before, patch, id_field)
	if rebuilt.is_empty() or not _delta_value_equal(rebuilt, after):
		return {}
	return patch

# Encode existing known properties only. Generic patches retain additions,
# removals and unknown keys. Values remain exact Godot Variants.
func _pack_record_fields(before: Dictionary, partial: Dictionary) -> Array:
	if partial.is_empty() or not partial.removed.is_empty():
		return []
	var mask := 0
	var values := []
	for key in partial.changes:
		if not key is String or not MASK_FIELDS.has(key) or not before.has(key):
			return []
	for i in range(MASK_FIELDS.size()):
		var key: String = MASK_FIELDS[i]
		if partial.changes.has(key):
			mask |= 1 << i
			values.append(partial.changes[key])
	return [mask, values] if mask != 0 else []

func _apply_mask_fields(before: Dictionary, patch: Array, id_field: String) -> Dictionary:
	if patch.size() != 2 or not patch[0] is int or not patch[1] is Array:
		return {}
	var mask: int = patch[0]
	var values: Array = patch[1]
	if mask <= 0 or mask >= (1 << MASK_FIELDS.size()) or values.size() > MASK_FIELDS.size():
		return {}
	var result := before.duplicate()
	var cursor := 0
	for i in range(MASK_FIELDS.size()):
		if (mask & (1 << i)) == 0:
			continue
		var key: String = MASK_FIELDS[i]
		if key == id_field or not result.has(key) or cursor >= values.size():
			return {}
		result[key] = values[cursor]
		cursor += 1
	if cursor != values.size():
		return {}
	return result

func _apply_record_fields(before: Dictionary, patch: Variant, id_field: String) -> Dictionary:
	if patch is Array:
		return _apply_mask_fields(before, patch, id_field)
	if not patch is Dictionary or patch.size() != 2 or not patch.get("changes") is Dictionary or not patch.get("removed") is Array:
		return {}
	if patch.changes.size() > 4096 or patch.removed.size() > 4096 or (patch.changes.is_empty() and patch.removed.is_empty()):
		return {}
	var result := before.duplicate()
	for key in patch.removed:
		if not (key is String or key is StringName or key is int) or key == id_field or not result.has(key) or patch.changes.has(key):
			return {}
		result.erase(key)
	for key in patch.changes:
		if not (key is String or key is StringName or key is int) or key == id_field:
			return {}
		result[key] = patch.changes[key]
	return result

func _build_entity_patch(before: Variant, after: Variant, id_field: String, property_patches: bool = true, compact_fields: bool = true, indexed_fields: bool = true, binary_fields: bool = true, numeric_fields: bool = true, run_headers: bool = true, differential_fields: bool = true) -> Dictionary:
	var old := _entity_index(before, id_field)
	var current := _entity_index(after, id_field)
	if old.is_empty() or current.is_empty():
		return {}
	var upserts: Dictionary = {}
	var fields: Dictionary = {}
	for id in current.order:
		if not old.records.has(id) or not _delta_value_equal(old.records[id], current.records[id]):
			upserts[id] = current.records[id]
			if property_patches and old.records.has(id):
				var partial := _build_record_fields(old.records[id], current.records[id], id_field)
				if not partial.is_empty():
					var selected: Variant = partial
					var selected_size := _encode_delta_value(partial).size()
					if compact_fields:
						var compact := _pack_record_fields(old.records[id], partial)
						if not compact.is_empty():
							var compact_size := _encode_delta_value(compact).size()
							if compact_size < selected_size:
								selected = compact
								selected_size = compact_size
					if selected_size < _encode_delta_value(current.records[id]).size():
						fields[id] = selected
	var patch := {"upserts": upserts}
	# An explicit order is needed only for additions, removals or reordering.
	if not _delta_value_equal(old.order, current.order):
		patch["order"] = current.order
	if not fields.is_empty():
		var remaining := upserts.duplicate()
		for id in fields:
			remaining.erase(id)
		var candidate := patch.duplicate()
		candidate.upserts = remaining
		candidate["fields"] = fields
		var candidate_size := _encode_delta_value(candidate).size()
		if indexed_fields:
			var indexed := _index_field_patch(candidate, old.order)
			if not indexed.is_empty():
				var indexed_size := _encode_delta_value(indexed).size()
				if binary_fields:
					var grouped := _pack_slot_batch(indexed.slots)
					if not grouped.is_empty():
						var packed := indexed.duplicate()
						packed.slots = grouped
						var packed_size := _encode_delta_value(packed).size()
						if numeric_fields:
							var numeric := _pack_numeric_values(grouped[1])
							if not numeric.is_empty():
								var specialized := packed.duplicate()
								specialized.slots = [grouped[0], numeric]
								var specialized_size := _encode_delta_value(specialized).size()
								if specialized_size < packed_size:
									packed = specialized
									packed_size = specialized_size
						if run_headers:
							var runs := _pack_slot_runs(grouped[0])
							if not runs.is_empty():
								var run_candidate := packed.duplicate()
								run_candidate.slots = [runs, packed.slots[1], SLOT_RUN_FORMAT]
								var run_size := _encode_delta_value(run_candidate).size()
								if run_size < packed_size:
									packed = run_candidate
									packed_size = run_size
						# The current-format path can additionally reference exact
						# vector values in the acknowledged base.
						if run_headers and differential_fields and numeric_fields:
							var bases := _slot_vector_bases(grouped[0], before)
							if not bases.is_empty():
								var differential := _pack_numeric_values(grouped[1], true, bases)
								if not differential.is_empty():
									var diff_candidate := packed.duplicate()
									var format := SLOT_DIFF_RUN if packed.slots.size() == 3 else SLOT_DIFF_FIXED
									diff_candidate.slots = [packed.slots[0], differential, format, _slot_base_digest(bases)]
									var diff_size := _encode_delta_value(diff_candidate).size()
									if diff_size < packed_size:
										packed = diff_candidate
										packed_size = diff_size
						if packed_size < indexed_size:
							indexed = packed
							indexed_size = packed_size
				if indexed_size < candidate_size:
					candidate = indexed
					candidate_size = indexed_size
		if candidate_size < _encode_delta_value(patch).size():
			return candidate
	return patch

# The sequence identifies the acknowledged snapshot; the digest additionally
# binds numeric references to its exact ordered, typed identity list.
func _slot_base_digest(order: Array) -> PackedByteArray:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(var_to_bytes(order))
	return context.finish()

func _index_field_patch(patch: Dictionary, order: Array) -> Dictionary:
	var slots := {}
	for i in range(order.size()):
		if patch.fields.has(order[i]):
			slots[i] = patch.fields[order[i]]
	if slots.size() != patch.fields.size() or slots.is_empty():
		return {}
	var result := patch.duplicate()
	result.erase("fields")
	result["slots"] = slots
	result["slot_base"] = _slot_base_digest(order)
	return result

# All records in a binary group must have numeric property masks.
# Unknown fields, additions and removals retain the generic indexed format.
# Only the headers are packed; values remain exact, validated Variants.
func _pack_slot_batch(slots: Dictionary) -> Array:
	if slots.is_empty() or slots.size() > MAX_ENTITY_PATCH_RECORDS:
		return []
	var header := PackedByteArray()
	header.resize(slots.size() * SLOT_HEADER_BYTES)
	var values := []
	var cursor := 0
	var previous_slot := -1
	for slot in slots:
		if not slot is int or slot <= previous_slot or slot >= MAX_ENTITY_PATCH_RECORDS:
			return []
		var entry: Variant = slots[slot]
		if not entry is Array or entry.size() != 2 or not entry[0] is int or not entry[1] is Array:
			return []
		var mask: int = entry[0]
		if mask <= 0 or mask >= (1 << MASK_FIELDS.size()) or entry[1].size() != _mask_value_count(mask):
			return []
		if values.size() + entry[1].size() > SLOT_BATCH_MAX_VALUES:
			return []
		header.encode_u16(cursor, slot)
		header.encode_u32(cursor + 2, mask)
		cursor += SLOT_HEADER_BYTES
		previous_slot = slot
		values.append_array(entry[1])
	return [header, values]

# Runs refer to the same acknowledged ordering as fixed slot headers.
# Split on gaps or mask changes; preserve flat value ordering.
func _pack_slot_runs(header: PackedByteArray) -> PackedByteArray:
	if header.is_empty() or header.size() % SLOT_HEADER_BYTES != 0 or header.size() > MAX_ENTITY_PATCH_RECORDS * SLOT_HEADER_BYTES:
		return PackedByteArray()
	var runs := PackedByteArray()
	runs.resize((header.size() / SLOT_HEADER_BYTES) * SLOT_RUN_BYTES)
	var cursor := 0
	var last := -1
	for offset in range(0, header.size(), SLOT_HEADER_BYTES):
		var slot := header.decode_u16(offset)
		var mask := header.decode_u32(offset + 2)
		if slot <= last or slot >= MAX_ENTITY_PATCH_RECORDS or mask <= 0 or mask >= (1 << MASK_FIELDS.size()):
			return PackedByteArray()
		if cursor > 0 and slot == last + 1 and runs.decode_u32(cursor - 4) == mask:
			runs.encode_u16(cursor - 6, runs.decode_u16(cursor - 6) + 1)
		else:
			runs.encode_u16(cursor, slot)
			runs.encode_u16(cursor + 2, 1)
			runs.encode_u32(cursor + 4, mask)
			cursor += SLOT_RUN_BYTES
		last = slot
	runs.resize(cursor)
	return runs

func _expand_slot_runs(runs: PackedByteArray, base_count: int) -> PackedByteArray:
	if base_count <= 0 or base_count > MAX_ENTITY_PATCH_RECORDS or runs.is_empty() or runs.size() % SLOT_RUN_BYTES != 0 or runs.size() > base_count * SLOT_RUN_BYTES:
		return PackedByteArray()
	var total := 0
	var expected := 0
	var last := -1
	# Validate the entire header before allocating expansion storage.
	for offset in range(0, runs.size(), SLOT_RUN_BYTES):
		var start := runs.decode_u16(offset)
		var count := runs.decode_u16(offset + 2)
		var mask := runs.decode_u32(offset + 4)
		if start <= last or count == 0 or start + count > base_count or mask <= 0 or mask >= (1 << MASK_FIELDS.size()):
			return PackedByteArray()
		total += count
		expected += count * _mask_value_count(mask)
		if total > base_count or expected > SLOT_BATCH_MAX_VALUES:
			return PackedByteArray()
		last = start + count - 1
	var header := PackedByteArray()
	header.resize(total * SLOT_HEADER_BYTES)
	var cursor := 0
	for offset in range(0, runs.size(), SLOT_RUN_BYTES):
		var start := runs.decode_u16(offset)
		var count := runs.decode_u16(offset + 2)
		var mask := runs.decode_u32(offset + 4)
		for slot in range(start, start + count):
			header.encode_u16(cursor, slot)
			header.encode_u32(cursor + 2, mask)
			cursor += SLOT_HEADER_BYTES
	return header

func _mask_value_count(mask: int) -> int:
	var count := 0
	while mask > 0:
		mask &= mask - 1
		count += 1
	return count

# Exact binary encoding for common scalar/vector values. Unsupported values
# retain the grouped Variant representation; there is no lossy conversion.
func _fits_float32(value: float, scratch: PackedByteArray) -> bool:
	scratch.encode_float(0, value)
	return scratch.decode_float(0) == value and is_finite(scratch.decode_float(0))

# Flatten only vector bases, in the same slot/field order as the values.
# The digest binds the reference values as well as the existing ID digest.
func _slot_vector_bases(header: PackedByteArray, before: Array) -> Array:
	var result := []
	var last := -1
	for offset in range(0, header.size(), SLOT_HEADER_BYTES):
		var slot := header.decode_u16(offset)
		var mask := header.decode_u32(offset + 2)
		if slot <= last or slot >= before.size() or mask <= 0 or mask >= (1 << MASK_FIELDS.size()):
			return []
		last = slot
		for i in range(MASK_FIELDS.size()):
			if (mask & (1 << i)) != 0:
				var value: Variant = before[slot].get(MASK_FIELDS[i])
				result.append(value if value is Vector2 or value is Vector3 else null)
				if result.size() > SLOT_BATCH_MAX_VALUES:
					return []
	return result

# Store only changed axes, with exact float32 differences. Verify the
# reconstructed Variant bytes (including signed zero) before using it.
func _pack_vector_difference(base: Variant, value: Variant) -> PackedByteArray:
	if typeof(base) != typeof(value) or not (base is Vector2 or base is Vector3) or not base.is_finite() or not value.is_finite():
		return PackedByteArray()
	var dimensions := 3 if value is Vector3 else 2
	var result := PackedByteArray()
	result.resize(2 + dimensions * 4)
	result[0] = SLOT_VECTOR_DELTA
	var mask := 0
	var cursor := 2
	var rebuilt: Variant = base
	for axis in range(dimensions):
		if base[axis] == value[axis]:
			continue
		mask |= 1 << axis
		result.encode_float(cursor, value[axis] - base[axis])
		var difference := result.decode_float(cursor)
		if not is_finite(difference):
			return PackedByteArray()
		rebuilt[axis] = base[axis] + difference
		cursor += 4
	if mask == 0 or cursor >= 1 + dimensions * 4 or var_to_bytes(rebuilt) != var_to_bytes(value):
		return PackedByteArray()
	result[1] = mask
	result.resize(cursor)
	return result

func _pack_numeric_values(values: Array, compact: bool = true, bases: Array = []) -> PackedByteArray:
	if values.is_empty() or values.size() > SLOT_BATCH_MAX_VALUES:
		return PackedByteArray()
	var result := PackedByteArray()
	# At most one tag and three doubles per value.
	result.resize(values.size() * 25)
	var scratch := PackedByteArray()
	scratch.resize(4)
	var cursor := 0
	var index := 0
	while index < values.size():
		var value: Variant = values[index]
		if bases.size() == values.size() and (value is Vector2 or value is Vector3):
			var difference := _pack_vector_difference(bases[index], value)
			if not difference.is_empty():
				for byte in difference:
					result[cursor] = byte
					cursor += 1
				index += 1
				continue
		match typeof(value):
			TYPE_NIL:
				result[cursor] = SLOT_NIL
				cursor += 1
			TYPE_BOOL:
				result[cursor] = SLOT_TRUE if value else SLOT_FALSE
				cursor += 1
			TYPE_INT:
				if compact and value >= -1048576 and value <= 1048575:
					var zigzag: int = value * 2 if value >= 0 else -value * 2 - 1
					result[cursor] = SLOT_VARINT
					cursor += 1
					while zigzag >= 128:
						result[cursor] = (zigzag & 127) | 128
						cursor += 1
						zigzag >>= 7
					result[cursor] = zigzag
					cursor += 1
				elif value >= -2147483648 and value <= 2147483647:
					result[cursor] = SLOT_INT32
					result.encode_s32(cursor + 1, value)
					cursor += 5
				else:
					result[cursor] = SLOT_INT64
					result.encode_s64(cursor + 1, value)
					cursor += 9
			TYPE_FLOAT:
				if not is_finite(value):
					return PackedByteArray()
				if _fits_float32(value, scratch):
					result[cursor] = SLOT_FLOAT32
					result.encode_float(cursor + 1, value)
					cursor += 5
				else:
					result[cursor] = SLOT_FLOAT64
					result.encode_double(cursor + 1, value)
					cursor += 9
			TYPE_VECTOR2, TYPE_VECTOR3:
				if not value.is_finite():
					return PackedByteArray()
				var is_three := value is Vector3
				var narrow := _fits_float32(value.x, scratch) and _fits_float32(value.y, scratch)
				if is_three:
					narrow = narrow and _fits_float32(value.z, scratch)
				result[cursor] = (SLOT_VECTOR3_32 if is_three else SLOT_VECTOR2_32) if narrow else (SLOT_VECTOR3_64 if is_three else SLOT_VECTOR2_64)
				cursor += 1
				for axis in range(3 if is_three else 2):
					if narrow:
						result.encode_float(cursor, value[axis])
						cursor += 4
					else:
						result.encode_double(cursor, value[axis])
						cursor += 8
			_:
				return PackedByteArray()
		# Restrict runs to immutable, type-exact scalar values. Floats and
		# vectors keep their original bit patterns (including signed zero).
		if compact and typeof(value) in [TYPE_NIL, TYPE_BOOL, TYPE_INT]:
			var extra := 0
			while extra < 255 and index + extra + 1 < values.size():
				var next: Variant = values[index + extra + 1]
				if typeof(next) != typeof(value) or next != value:
					break
				extra += 1
			if extra >= 3:
				result[cursor] = SLOT_REPEAT
				result[cursor + 1] = extra
				cursor += 2
				index += extra
		index += 1
	if cursor > MAX_SNAPSHOT_BYTES:
		return PackedByteArray()
	result.resize(cursor)
	return result

func _unpack_numeric_values(bytes: PackedByteArray, expected: int, bases: Array = []) -> Dictionary:
	if expected <= 0 or expected > SLOT_BATCH_MAX_VALUES or bytes.is_empty() or bytes.size() > MAX_SNAPSHOT_BYTES:
		return {}
	var values := []
	var cursor := 0
	while cursor < bytes.size() and values.size() < expected:
		var tag := bytes[cursor]
		cursor += 1
		if tag == SLOT_VECTOR_DELTA:
			if bases.size() != expected or cursor >= bytes.size():
				return {}
			var base: Variant = bases[values.size()]
			if not (base is Vector2 or base is Vector3) or not base.is_finite():
				return {}
			var dimensions := 3 if base is Vector3 else 2
			var mask := int(bytes[cursor])
			cursor += 1
			if mask <= 0 or mask >= (1 << dimensions) or cursor + _mask_value_count(mask) * 4 > bytes.size():
				return {}
			var rebuilt: Variant = base
			for axis in range(dimensions):
				if (mask & (1 << axis)) != 0:
					var difference := bytes.decode_float(cursor)
					if not is_finite(difference):
						return {}
					rebuilt[axis] = base[axis] + difference
					cursor += 4
			if not rebuilt.is_finite():
				return {}
			values.append(rebuilt)
			continue
		if tag == SLOT_REPEAT:
			if cursor >= bytes.size() or values.is_empty():
				return {}
			var count := int(bytes[cursor])
			cursor += 1
			var previous: Variant = values.back()
			if count < 3 or values.size() + count > expected or not typeof(previous) in [TYPE_NIL, TYPE_BOOL, TYPE_INT]:
				return {}
			for i in range(count):
				values.append(previous)
			continue
		if tag == SLOT_VARINT:
			var zigzag := 0
			var complete := false
			for i in range(3):
				if cursor >= bytes.size():
					return {}
				var digit := int(bytes[cursor])
				cursor += 1
				zigzag |= (digit & 127) << (7 * i)
				if (digit & 128) == 0:
					if i > 0 and digit == 0:
						return {} # Noncanonical overlong representation.
					complete = true
					break
			if not complete:
				return {}
			values.append(-(zigzag >> 1) - 1 if (zigzag & 1) else zigzag >> 1)
			continue
		var width := 0
		match tag:
			SLOT_FALSE, SLOT_TRUE, SLOT_NIL: width = 0
			SLOT_INT32, SLOT_FLOAT32: width = 4
			SLOT_INT64, SLOT_FLOAT64, SLOT_VECTOR2_32: width = 8
			SLOT_VECTOR3_32: width = 12
			SLOT_VECTOR2_64: width = 16
			SLOT_VECTOR3_64: width = 24
			_: return {}
		if cursor + width > bytes.size():
			return {}
		var value: Variant
		match tag:
			SLOT_FALSE: value = false
			SLOT_TRUE: value = true
			SLOT_NIL: value = null
			SLOT_INT32: value = bytes.decode_s32(cursor)
			SLOT_INT64: value = bytes.decode_s64(cursor)
			SLOT_FLOAT32: value = bytes.decode_float(cursor)
			SLOT_FLOAT64: value = bytes.decode_double(cursor)
			SLOT_VECTOR2_32: value = Vector2(bytes.decode_float(cursor), bytes.decode_float(cursor + 4))
			SLOT_VECTOR3_32: value = Vector3(bytes.decode_float(cursor), bytes.decode_float(cursor + 4), bytes.decode_float(cursor + 8))
			SLOT_VECTOR2_64: value = Vector2(bytes.decode_double(cursor), bytes.decode_double(cursor + 8))
			SLOT_VECTOR3_64: value = Vector3(bytes.decode_double(cursor), bytes.decode_double(cursor + 8), bytes.decode_double(cursor + 16))
		if not _valid(value):
			return {}
		values.append(value)
		cursor += width
	if cursor != bytes.size() or values.size() != expected:
		return {}
	return {"values": values}

func _unpack_slot_batch(batch: Array, base_count: int, before: Array = []) -> Dictionary:
	if batch.size() < 2 or batch.size() > 4 or not batch[0] is PackedByteArray:
		return {}
	var header: PackedByteArray = batch[0]
	var differential := batch.size() == 4
	if batch.size() == 3:
		if not batch[2] is int or batch[2] != SLOT_RUN_FORMAT:
			return {}
		header = _expand_slot_runs(header, base_count)
	elif differential:
		if not batch[2] is int or not batch[2] in [SLOT_DIFF_FIXED, SLOT_DIFF_RUN] or not batch[3] is PackedByteArray or batch[3].size() != 32 or not batch[1] is PackedByteArray or before.size() != base_count:
			return {}
		if batch[2] == SLOT_DIFF_RUN:
			header = _expand_slot_runs(header, base_count)
	if header.is_empty() or header.size() % SLOT_HEADER_BYTES != 0 or header.size() > mini(base_count, MAX_ENTITY_PATCH_RECORDS) * SLOT_HEADER_BYTES:
		return {}
	var values: Array
	if batch[1] is PackedByteArray:
		var expected := 0
		for offset in range(0, header.size(), SLOT_HEADER_BYTES):
			var mask := header.decode_u32(offset + 2)
			if mask <= 0 or mask >= (1 << MASK_FIELDS.size()):
				return {}
			expected += _mask_value_count(mask)
		var bases := []
		if differential:
			bases = _slot_vector_bases(header, before)
			if bases.size() != expected or _slot_base_digest(bases) != batch[3]:
				return {}
		var decoded := _unpack_numeric_values(batch[1], expected, bases)
		if decoded.is_empty():
			return {}
		values = decoded.values
	elif batch[1] is Array:
		values = batch[1]
	else:
		return {}
	if header.is_empty() or header.size() % SLOT_HEADER_BYTES != 0 or header.size() > mini(base_count, MAX_ENTITY_PATCH_RECORDS) * SLOT_HEADER_BYTES or values.size() > SLOT_BATCH_MAX_VALUES:
		return {}
	var slots := {}
	var value_cursor := 0
	var previous_slot := -1
	for offset in range(0, header.size(), SLOT_HEADER_BYTES):
		var slot := header.decode_u16(offset)
		var mask := header.decode_u32(offset + 2)
		if slot <= previous_slot or slot >= base_count or mask <= 0 or mask >= (1 << MASK_FIELDS.size()):
			return {}
		var count := _mask_value_count(mask)
		if value_cursor + count > values.size():
			return {}
		slots[slot] = [mask, values.slice(value_cursor, value_cursor + count)]
		value_cursor += count
		previous_slot = slot
	if value_cursor != values.size():
		return {}
	return slots

# IDs have already been restricted to scalar strings/StringNames/integers.
# Type-strict equality avoids allocating serialized buffers for every ID.
func _same_entity_id(a: Variant, b: Variant) -> bool:
	return typeof(a) == typeof(b) and a == b and (a is String or a is StringName or a is int)

func _apply_entity_patch(before: Variant, patch: Variant, id_field: String) -> Dictionary:
	var old := _entity_index(before, id_field)
	if old.is_empty() or not patch is Dictionary or not patch.get("upserts") is Dictionary:
		return {}
	var fields: Variant = patch.get("fields", {})
	var indexed: bool = patch.has("slots")
	if patch.has("slot_base") != indexed or (indexed and patch.has("fields")):
		return {}
	if patch.size() != 1 + int(patch.has("order")) + int(patch.has("fields")) + (2 if indexed else 0):
		return {}
	if indexed:
		if not patch.slot_base is PackedByteArray or patch.slot_base.size() != 32 or patch.slot_base != _slot_base_digest(old.order):
			return {}
		var slots: Variant = patch.slots
		if slots is Array:
			slots = _unpack_slot_batch(slots, old.order.size(), before)
		if not slots is Dictionary or slots.is_empty() or slots.size() > MAX_ENTITY_PATCH_RECORDS:
			return {}
		fields = {}
		for slot in slots:
			if not slot is int or slot < 0 or slot >= old.order.size():
				return {}
			fields[old.order[slot]] = slots[slot]
	if not fields is Dictionary or patch.upserts.size() + fields.size() > MAX_ENTITY_PATCH_RECORDS:
		return {}
	var order: Variant = patch.get("order", old.order)
	if not order is Array or order.size() > MAX_ENTITY_PATCH_RECORDS:
		return {}
	var records: Dictionary = old.records
	for id in patch.upserts:
		var record: Variant = patch.upserts[id]
		if not record is Dictionary or not record.has(id_field) or not _same_entity_id(record[id_field], id):
			return {}
		records[id] = record
	for id in fields:
		if patch.upserts.has(id) or not old.records.has(id) or not _same_entity_id(old.records[id][id_field], id):
			return {}
		var rebuilt := _apply_record_fields(old.records[id], fields[id], id_field)
		if rebuilt.is_empty():
			return {}
		records[id] = rebuilt
	var result: Array = []
	var seen: Dictionary = {}
	for id in order:
		if not (id is String or id is StringName or id is int) or seen.has(id) or not records.has(id):
			return {}
		# Match the exact type as well as the value of the identity.
		if not _same_entity_id(records[id][id_field], id):
			return {}
		seen[id] = true
		result.append(records[id])
	for id in patch.upserts:
		if not seen.has(id):
			return {}
	for id in fields:
		if not seen.has(id):
			return {}
	return {"value": result}

func get_snapshot_traffic(peer_id: int) -> Dictionary:
	if not active or not is_host or _closing or not peers.has(peer_id):
		return {}
	return _snapshot_wire_stats.get(peer_id, {}).duplicate(true)

# Local visual admission only. Never reorder or change the snapshot itself.
# Waiting age outranks finite distance bonuses, so continuously eligible
# entities eventually rotate through the available slots.
func _visual_candidate(record: Dictionary, previous: Dictionary) -> bool:
	if not record.get("position") is Vector3 or not previous.get("position") is Vector3:
		return false
	if not record.position.is_finite() or not previous.position.is_finite():
		return false
	if not record.get("active") == true or not previous.get("active") == true or record.get("health") != previous.get("health"):
		return false
	for sample in [record, previous]:
		if sample.get("attack_pending", true):
			return false
		for key in ["attack_time", "stun_time", "knockdown_time"]:
			var value: Variant = sample.get(key)
			if not (value is float or value is int) or not is_finite(float(value)) or value > 0:
				return false
	var step: Vector3 = record.position - previous.position
	if absf(step.y) > SnapshotCodec.REMOTE_BLEND_MAX_HEIGHT or Vector2(step.x, step.z).length() > SnapshotCodec.REMOTE_BLEND_MAX_DISTANCE:
		return false
	# Keep moving actors eligible even on repeated position samples.
	for sample in [record, previous]:
		if sample.get("velocity") is Vector3 and sample.velocity.is_finite() and sample.velocity.length_squared() > 0.0001:
			return true
	return not step.is_zero_approx()

func _rank_visual_candidates(candidates: Array, ages: Dictionary, available: int) -> Dictionary:
	var ranked: Array = []
	for item in candidates:
		var entry: Dictionary = item.duplicate()
		entry.score = int(ages.get(item.id, 0)) + int(item.bonus)
		ranked.append(entry)
	ranked.sort_custom(func(a, b):
		if a.score != b.score:
			return a.score > b.score
		if a.distance != b.distance:
			return a.distance < b.distance
		return str(a.id) < str(b.id))
	var admitted: Dictionary = {}
	var next_age: Dictionary = {}
	for item in ranked:
		if admitted.size() < available:
			admitted[item.id] = true
			next_age[item.id] = 0
		else:
			next_age[item.id] = int(ages.get(item.id, 0)) + 1
	ages.clear()
	ages.merge(next_age)
	return admitted

func _reset_visual_load() -> void:
	_visual_load_level = 0
	_visual_recovery_samples = 0
	_visual_frame_ms = 16.667
	_visual_last_load.clear()

func _record_visual_load(frame_ms: float, path_usec: int, dispatch_usec: int, demand: int) -> void:
	if not is_finite(frame_ms) or frame_ms < 0.0 or path_usec < 0 or dispatch_usec < 0 or demand <= 0:
		return
	var target := 0
	if frame_ms >= 40.0 or path_usec >= 4000 or dispatch_usec >= 12000 or (demand >= 128 and frame_ms >= 28.0):
		target = 2
	elif frame_ms >= 25.0 or path_usec >= 2000 or dispatch_usec >= 6000 or (demand >= 64 and frame_ms >= 22.0):
		target = 1
	if target > _visual_load_level:
		_visual_load_level = target
		_visual_recovery_samples = 0
	elif target < _visual_load_level and frame_ms < 20.0 and path_usec < 1000 and dispatch_usec < 4000:
		_visual_recovery_samples += 1
		if _visual_recovery_samples >= VISUAL_RECOVERY_SAMPLES:
			_visual_load_level -= 1
			_visual_recovery_samples = 0
	else:
		_visual_recovery_samples = 0
	_visual_last_load = {"frame_ms": frame_ms, "path_usec": path_usec, "dispatch_usec": dispatch_usec, "eligible": demand}

func get_visual_performance() -> Dictionary:
	var result := _visual_last_load.duplicate()
	result["level"] = _visual_load_level
	result["correction_limit"] = VISUAL_CORRECTION_LIMITS[_visual_load_level]
	result["prediction_path_limit"] = VISUAL_PREDICTION_LIMITS[_visual_load_level]
	result["recovery_samples"] = _visual_recovery_samples
	return result

func _plan_visual_admission(previous: Dictionary, state: Dictionary) -> Dictionary:
	var plan := {"correction": {}, "prediction": {}, "demand": 0}
	if not state.get("position") is Vector3 or not state.position.is_finite() or not state.get("infected") is Array:
		_visual_correction_age.clear()
		_visual_prediction_age.clear()
		return {}
	if previous.is_empty() or previous.get("identity") != state.get("identity") or previous.get("seed") != state.get("seed") or previous.get("generation_version") != state.get("generation_version"):
		_visual_correction_age.clear()
		_visual_prediction_age.clear()
		_reset_visual_load()
		return plan
	var old := _entity_index(previous.get("infected"), "id")
	var current := _entity_index(state.infected, "id")
	if old.is_empty() or current.is_empty():
		_visual_correction_age.clear()
		_visual_prediction_age.clear()
		return plan
	var candidates: Array = []
	var predictions: Array = []
	for id in current.order:
		if not old.records.has(id):
			continue
		var record: Dictionary = current.records[id]
		var before: Dictionary = old.records[id]
		if not _visual_candidate(record, before):
			continue
		var distance: float = state.position.distance_to(record.position)
		var bonus := 4 if distance < PRESENTATION_NEAR_RADIUS else (2 if distance < PRESENTATION_FAR_RADIUS else 0)
		if record.get("alert_state") in ["chase", "confirm"] or record.get("kind") == "special":
			bonus += 2
		var item := {"id": id, "distance": distance, "bonus": bonus}
		candidates.append(item)
		if record.get("alert_state") in ["idle", "investigate"] and record.get("alert_state") == before.get("alert_state") and record.get("animation") == before.get("animation") and record.get("velocity") is Vector3 and before.get("velocity") is Vector3 and record.velocity.length_squared() > 0.04 and before.velocity.length_squared() > 0.04:
			predictions.append(item)
	plan.demand = candidates.size()
	var stats := SnapshotCodec.get_visual_query_stats()
	var corrections_left := maxi(0, mini(SnapshotCodec.REMOTE_CORRECTION_PATHS_PER_FRAME, VISUAL_CORRECTION_LIMITS[_visual_load_level]) - int(stats.correction_paths))
	plan.correction = _rank_visual_candidates(candidates, _visual_correction_age, corrections_left)
	# Preserve prediction waiting age even if the correction slot was denied.
	var eligible_predictions: Array = []
	var prediction_ages: Dictionary = {}
	for item in predictions:
		prediction_ages[item.id] = int(_visual_prediction_age.get(item.id, 0)) + 1
		if plan.correction.has(item.id):
			eligible_predictions.append(item)
	var prediction_left := maxi(0, mini(SnapshotCodec.REMOTE_PREDICTION_PATHS_PER_FRAME, VISUAL_PREDICTION_LIMITS[_visual_load_level]) - int(stats.prediction_paths)) / 2
	var ranked_ages := prediction_ages.duplicate()
	plan.prediction = _rank_visual_candidates(eligible_predictions, ranked_ages, prediction_left)
	for id in plan.prediction:
		prediction_ages[id] = 0
	_visual_prediction_age = prediction_ages
	return plan

func get_snapshot_reconstruction_stats() -> Dictionary:
	return _snapshot_reconstruction_stats.duplicate()

func _receive_snapshot(packet: Dictionary) -> void:
	var sequence: Variant = packet.get("sequence")
	if not sequence is int or sequence <= 0:
		_fail(ERR_INVALID_DATA, "Invalid snapshot sequence")
		return
	var source := _api
	if sequence <= _snapshot_received_sequence:
		_send(1, {"type": "snapshot_ack", "sequence": sequence}, 2)
		return
	var state: Dictionary
	if packet.type == "snapshot":
		if not packet.get("data") is Dictionary:
			_fail(ERR_INVALID_DATA, "Invalid full snapshot")
			return
		state = packet.data
	else:
		if not packet.get("base") is int or not packet.get("changes") is Dictionary or not packet.get("removed") is Array:
			_fail(ERR_INVALID_DATA, "Invalid snapshot delta")
			return
		if _snapshot_received_sequence == 0 or packet.base != _snapshot_received_sequence:
			_send(1, {"type": "snapshot_resync", "sequence": sequence}, 2)
			return
		# Copy only the outer dictionary. Entity patches build new arrays
		# and indices; no operation mutates the private baseline's children.
		state = _snapshot_received_state.duplicate()
		for key in packet.removed:
			if not (key is String or key is StringName or key is int) or not state.has(key) or packet.changes.has(key):
				_fail(ERR_INVALID_DATA, "Invalid snapshot removal")
				_send(1, {"type": "snapshot_resync", "sequence": sequence}, 2)
				return
			state.erase(key)
		var entities: Variant = packet.get("entities", {})
		if not entities is Dictionary or entities.size() > ENTITY_ID_FIELDS.size():
			_request_snapshot_resync(sequence, "Invalid entity patches")
			return
		for key in entities:
			if not ENTITY_ID_FIELDS.has(key) or not state.has(key) or packet.changes.has(key):
				_request_snapshot_resync(sequence, "Conflicting entity patch")
				return
			var reconstructed := _apply_entity_patch(state[key], entities[key], ENTITY_ID_FIELDS[key])
			if reconstructed.is_empty():
				_request_snapshot_resync(sequence, "Invalid entity patch")
				return
			state[key] = reconstructed.value
		state.merge(packet.changes, true)
	if not _valid(state) or var_to_bytes(state).size() > MAX_SNAPSHOT_BYTES:
		_fail(ERR_INVALID_DATA, "Reconstructed snapshot exceeds bound")
		_send(1, {"type": "snapshot_resync", "sequence": sequence}, 2)
		return
	var dispatch_started := Time.get_ticks_usec()
	var stats_before := SnapshotCodec.get_visual_query_stats()
	var admission := _plan_visual_admission(_snapshot_received_state, state)
	var shared_fields := 0
	var delivered: Dictionary
	if packet.type == "snapshot_delta":
		for key in state:
			if _snapshot_received_state.has(key) and (state[key] is Array or state[key] is Dictionary) and is_same(state[key], _snapshot_received_state[key]):
				shared_fields += 1
		# Private reconstructed state owns packet values and may retain
		# untouched baseline children. Listeners get one detached deep copy.
		delivered = state.duplicate(true)
		_snapshot_received_state = state
		_snapshot_reconstruction_stats.delta += 1
	else:
		# A full packet is fresh decoded data, not a shared baseline.
		_snapshot_received_state = state.duplicate(true)
		delivered = state
		_snapshot_reconstruction_stats.full += 1
	_snapshot_reconstruction_stats.deep_copies += 1
	_snapshot_reconstruction_stats.shared_fields += shared_fields
	_snapshot_received_sequence = sequence
	# Scope the local schedule to synchronous scene application, without
	# changing any field or array order in the decoded authoritative state.
	var previous_admission := SnapshotCodec.push_visual_admission(admission)
	snapshot_received.emit(delivered)
	SnapshotCodec.restore_visual_admission(previous_admission)
	if source == _api and active and not _closing:
		var stats_after := SnapshotCodec.get_visual_query_stats()
		if stats_after.frame == stats_before.frame:
			_record_visual_load(_visual_frame_ms, maxi(0, int(stats_after.path_usec) - int(stats_before.path_usec)), Time.get_ticks_usec() - dispatch_started, int(admission.get("demand", 0)))
		_send(1, {"type": "snapshot_ack", "sequence": sequence}, 2)

func _request_snapshot_resync(sequence: int, reason: String) -> void:
	var source := _api
	_fail(ERR_INVALID_DATA, reason)
	if source == _api and active and not _closing:
		_send(1, {"type": "snapshot_resync", "sequence": sequence}, 2)

func _resync_snapshot(peer_id: int, sequence: int) -> void:
	# Only a delta can lack a base. Never allow a full-packet resend loop.
	if _snapshot_inflight.get(peer_id) != sequence or not _snapshot_sent_delta.get(peer_id, false):
		return
	var latest: Dictionary = _snapshot_pending.get(peer_id, _snapshot_exact_inflight.get(peer_id, _snapshot_sent_state.get(peer_id, {})))
	# Preserve a waiting publication's original ticket through repair.
	_snapshot_inflight.erase(peer_id)
	_snapshot_sent_at.erase(peer_id)
	_snapshot_sent_state.erase(peer_id)
	_snapshot_sent_delta.erase(peer_id)
	_snapshot_exact_inflight.erase(peer_id)
	_snapshot_pose_refresh.erase(peer_id)
	_snapshot_baseline.erase(peer_id)
	_finish_critical_ack_work(peer_id, 0)
	_snapshot_critical_indexes.erase(peer_id)
	_snapshot_critical_strategy.erase(peer_id)
	_snapshot_critical_threat.erase(peer_id)
	_critical_ack_prepared.erase(peer_id)
	_critical_ack_history.erase(peer_id)
	_snapshot_baseline_sequence.erase(peer_id)
	_snapshot_full_at.erase(peer_id)
	# Repair respects the same frame budget, but not obsolete link pacing.
	_snapshot_next_send.erase(peer_id)
	_queue_snapshot(peer_id, latest)
	_snapshot_repairs[peer_id] = true

func _ack_snapshot(peer_id: int, sequence: int) -> void:
	# Duplicate, stale or fabricated ACKs cannot release another snapshot.
	if _snapshot_inflight.get(peer_id) != sequence:
		return
	_snapshot_inflight.erase(peer_id)
	_critical_ack_prepared.erase(peer_id)
	_snapshot_sent_delta.erase(peer_id)
	_snapshot_exact_inflight.erase(peer_id)
	if _snapshot_sent_state.has(peer_id):
		_snapshot_baseline[peer_id] = _snapshot_sent_state[peer_id]
		_snapshot_baseline_sequence[peer_id] = sequence
	_snapshot_sent_state.erase(peer_id)
	var now := Time.get_ticks_msec()
	var quality: Dictionary = _quality.get(peer_id, {})
	if _snapshot_sent_at.has(peer_id):
		var elapsed := now - int(_snapshot_sent_at[peer_id])
		_record_critical_ack_history(peer_id, elapsed, now)
		quality["snapshot_ack_ms"] = elapsed
		quality["snapshot_ack_at"] = now
		_quality[peer_id] = quality
	_snapshot_sent_at.erase(peer_id)
	# The central scheduler drains after polling, never recursively in ACKs.

# Only eligible recipients accrue bypass credit. Link pacing and in-flight
# backpressure remain hard constraints. After two bypasses, or 150 ms of
# eligible waiting, the oldest protected ticket takes precedence.
func _snapshot_wait_ms(id: int, now: int) -> int:
	return maxi(0, now - maxi(int(_snapshot_queue_since.get(id, now)), int(_snapshot_next_send.get(id, 0))))

func _snapshot_priority(id: int, now: int) -> float:
	var quality: Dictionary = _quality.get(id, {})
	var latency_bonus := clampf(float(quality.get("rtt_ms", 0.0)) * 0.2, 0.0, SNAPSHOT_PRIORITY_RTT_MS)
	var cost_penalty := clampf(float(_snapshot_build_cost.get(id, 0.0)) / 50.0, 0.0, SNAPSHOT_PRIORITY_COST_MS)
	return float(_snapshot_wait_ms(id, now)) + latency_bonus - cost_penalty

func _snapshot_protected(id: int, now: int) -> bool:
	return _snapshot_repairs.has(id) or int(_snapshot_queue_bypasses.get(id, 0)) >= SNAPSHOT_MAX_BYPASSES or _snapshot_wait_ms(id, now) >= SNAPSHOT_PRIORITY_WAIT_MS

func _choose_queued_snapshot(now: int) -> int:
	var ids := []
	for id in _snapshot_pending:
		if _snapshot_eligible(id, now):
			ids.append(id)
	ids.sort_custom(func(a, b):
		var protected_a := _snapshot_protected(a, now)
		var protected_b := _snapshot_protected(b, now)
		if protected_a != protected_b:
			return protected_a
		if not protected_a:
			var critical_a: bool = _snapshot_queue_critical.get(a, false)
			var critical_b: bool = _snapshot_queue_critical.get(b, false)
			if critical_a != critical_b:
				return critical_a
			var score_a := _snapshot_priority(a, now)
			var score_b := _snapshot_priority(b, now)
			if score_a != score_b:
				return score_a > score_b
		return int(_snapshot_queue_order.get(a, 0)) < int(_snapshot_queue_order.get(b, 0)))
	var remaining := HOST_SNAPSHOT_SOFT_USEC - _host_snapshot_usec
	for id in ids:
		# Never exclude an expensive recipient from the first slot.
		if (_host_snapshot_count == 0 or float(_snapshot_build_cost.get(id, 0.0)) <= remaining) and _host_wire_admits(id, now):
			return id
		if _snapshot_protected(id, now):
			return 0 # Reserve processing and replenished bytes for protected work.
	return 0

func _record_snapshot_dispatch(id: int, now: int) -> void:
	if _critical_ack_work.has(id):
		var work: Dictionary = _critical_ack_work[id]
		_finish_critical_ack_work(id, int(work.rows) if work.unchanged and work.completed else 0)
	for other in _snapshot_pending:
		if other != id and _snapshot_eligible(other, now):
			_snapshot_queue_bypasses[other] = mini(SNAPSHOT_MAX_BYPASSES, int(_snapshot_queue_bypasses.get(other, 0)) + 1)
	if _snapshot_queue_critical.get(id, false) and now < int(_snapshot_next_send.get(id, 0)):
		_snapshot_critical_boost_at[id] = now + SNAPSHOT_CRITICAL_BOOST_MS
	_snapshot_queue_order.erase(id)
	_snapshot_queue_since.erase(id)
	_snapshot_queue_bypasses.erase(id)
	_snapshot_queue_critical.erase(id)
	_snapshot_critical_deferred.erase(id)
	_snapshot_critical_jobs.erase(id)
	_snapshot_repairs.erase(id)

func get_peer_snapshot_schedule(id: int) -> Dictionary:
	if id == 1 or not peers.has(id):
		return {}
	var now := Time.get_ticks_msec()
	return {"estimated_build_usec": float(_snapshot_build_cost.get(id, 0.0)), "pending": _snapshot_pending.has(id), "eligible": _snapshot_eligible(id, now), "wait_ms": _snapshot_wait_ms(id, now) if _snapshot_pending.has(id) else 0, "bypasses": int(_snapshot_queue_bypasses.get(id, 0)), "critical": bool(_snapshot_queue_critical.get(id, false))}

func _flush_snapshots(now: int) -> void:
	# Skip optional entity work only when a sole normally due recipient
	# can actually use the next slot and shared wire budget. Otherwise
	# retain its classification and ordinary multi-peer priority rules.
	var direct := _critical_normal_only(now)
	if direct == 0 or not _host_snapshot_slot_available() or _choose_queued_snapshot(now) != direct:
		direct = 0
		_drain_critical_scans()
	var source := _api
	while source == _api and active and is_host and not _closing and _host_snapshot_slot_available():
		var id := _choose_queued_snapshot(now)
		if id == 0:
			return
		var latest: Dictionary = _snapshot_pending[id]
		if id == direct:
			_critical_direct_dispatches += 1
		_record_snapshot_dispatch(id, now)
		_snapshot_pending.erase(id)
		_send_snapshot_now(id, latest)

# Local telemetry only; the client cannot report a forged quality tier.
# ENet packet loss refers to reliable packets, not arbitrary UDP loss.
func get_connection_quality(peer_id: int = 1) -> Dictionary:
	if not active or _closing or not peers.has(peer_id) or peer_id == (1 if is_host else _enet.get_unique_id()) or not _quality.has(peer_id):
		return {}
	var result: Dictionary = _quality[peer_id].duplicate(true)
	if not result.has("rtt_ms"):
		return {}
	if is_host:
		# Zero means no extra pacing limit; the campaign normally sends every 150 ms.
		result["snapshot_min_interval_ms"] = _snapshot_interval(peer_id)
		result["snapshot_inflight_ms"] = maxi(0, Time.get_ticks_msec() - int(_snapshot_sent_at[peer_id])) if _snapshot_sent_at.has(peer_id) else 0
	result.erase("recovery_samples")
	result.erase("snapshot_ack_at")
	return result

func _sample_quality(now: int) -> void:
	var sampled := []
	for id in peers.keys():
		if id == (1 if is_host else _enet.get_unique_id()) or (not is_host and id != 1):
			continue
		var peer := _enet.get_peer(id)
		if peer == null or not peer.is_active() or peer.get_state() != ENetPacketPeer.STATE_CONNECTED:
			continue
		var rtt := peer.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME)
		var variation := peer.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME_VARIANCE)
		var loss := 100.0 * peer.get_statistic(ENetPacketPeer.PEER_PACKET_LOSS) / ENetPacketPeer.PACKET_LOSS_SCALE
		var loss_ready := peer.get_statistic(ENetPacketPeer.PEER_PACKET_LOSS_EPOCH) > 0.0
		var age := maxi(0, now - int(_snapshot_sent_at[id])) if _snapshot_sent_at.has(id) else 0
		_record_quality(id, rtt, variation, loss, loss_ready, age)
		sampled.append(id)
	if is_host:
		_adapt_host_wire(now, sampled)
		_allocate_host_wire(now)

func _record_quality(id: int, rtt: float, variation: float, loss: float, loss_ready: bool, inflight_age: int) -> void:
	var record: Dictionary = _quality.get(id, {})
	var previous: int = record.get("tier", 0)
	var target := 0
	if inflight_age >= SNAPSHOT_STALL_MS or rtt >= 300.0 or variation >= 100.0 or (loss_ready and loss >= 8.0):
		target = 2
	elif rtt >= 150.0 or variation >= 40.0 or (loss_ready and loss >= 3.0):
		target = 1
	var recovery: int = record.get("recovery_samples", 0)
	if target < previous:
		recovery += 1
		if recovery < QUALITY_RECOVERY_SAMPLES:
			target = previous
		else:
			recovery = 0
	else:
		recovery = 0
	record.merge({"rtt_ms": rtt, "rtt_variation_ms": variation, "reliable_loss_percent": loss if loss_ready else null,
		"tier": target, "status": ["good", "degraded", "poor"][target], "recovery_samples": recovery}, true)
	_quality[id] = record
	# Reprice the last successful publication when the link tier changes.
	# A pending repair has no deadline and must remain immediately eligible.
	if target != previous and _snapshot_bandwidth.has(id) and _snapshot_next_send.has(id):
		_refresh_snapshot_bandwidth(id)

func _snapshot_quality_interval(id: int) -> int:
	match int(_quality.get(id, {}).get("tier", 0)):
		2: return SNAPSHOT_POOR_MS
		1: return SNAPSHOT_SLOW_MS
	return 0

func _snapshot_quality_target(id: int) -> int:
	return SNAPSHOT_BYTE_TARGETS[clampi(int(_quality.get(id, {}).get("tier", 0)), 0, 2)]

func _snapshot_target_bytes(id: int) -> int:
	var ceiling := _snapshot_quality_target(id)
	return mini(ceiling, int(_host_wire_shares.get(id, ceiling)))

func _snapshot_byte_interval(id: int, wire_bytes: int) -> int:
	var required := ceili(float(wire_bytes) * 1000.0 / float(_snapshot_target_bytes(id)))
	# The campaign already publishes at 150 ms. Avoid delaying ordinary
	# small updates on healthy links; cap large-packet pauses for freshness.
	return 0 if required <= SNAPSHOT_CAMPAIGN_MS else mini(required, SNAPSHOT_BYTE_MAX_MS)

func _snapshot_interval(id: int) -> int:
	return maxi(_snapshot_quality_interval(id), _snapshot_byte_interval(id, int(_snapshot_bandwidth.get(id, {}).get("last_wire_bytes", 0))))

func _record_snapshot_bandwidth(id: int, wire_bytes: int, sent_at: int) -> void:
	if wire_bytes <= 0 or wire_bytes > MAX_SNAPSHOT_PACKET_BYTES:
		return
	var stats: Dictionary = _snapshot_bandwidth.get(id, {"packets": 0, "bytes": 0})
	# Estimate offered demand from packet size at the nominal campaign
	# cadence, not observed throughput (which our own pacing constrains).
	var previous: float = stats.get("demand_packet_bytes", float(wire_bytes))
	stats.demand_packet_bytes = float(wire_bytes) if sent_at - int(stats.get("sent_at", sent_at)) > HOST_SHARE_ACTIVE_MS else maxf(float(wire_bytes), lerpf(previous, float(wire_bytes), 0.25))
	if sent_at - int(stats.get("sent_at", sent_at)) > HOST_SHARE_ACTIVE_MS:
		stats.demand_samples = 0
	stats.demand_samples = int(stats.get("demand_samples", 0)) + 1
	stats.packets += 1
	stats.bytes += wire_bytes
	stats.last_wire_bytes = wire_bytes
	stats.sent_at = sent_at
	_snapshot_bandwidth[id] = stats
	_refresh_snapshot_bandwidth(id)

func _refresh_snapshot_bandwidth(id: int) -> void:
	var stats: Dictionary = _snapshot_bandwidth[id]
	stats.target_bytes_per_second = _snapshot_target_bytes(id)
	stats.byte_interval_ms = _snapshot_byte_interval(id, stats.last_wire_bytes)
	stats.interval_ms = _snapshot_interval(id)
	_snapshot_next_send[id] = int(stats.sent_at) + int(stats.interval_ms)

# One shared, time-refilled byte budget. Admission is estimated from the
# previous actual packet, then charged at the final wire size on success.
# A larger-than-estimated packet can borrow once; negative credit blocks
# further publication until replenished. The burst cap is never a packet cap.
func _refill_host_wire(now: int) -> void:
	if _host_wire_refill_ms < 0:
		_host_wire_refill_ms = now
	elif now > _host_wire_refill_ms:
		_host_wire_credit = minf(float(HOST_WIRE_BURST), _host_wire_credit + float(now - _host_wire_refill_ms) * _host_wire_target / 1000.0)
		_host_wire_refill_ms = now

func _host_wire_admits(id: int, now: int) -> bool:
	_refill_host_wire(now)
	var estimate := clampi(int(_snapshot_bandwidth.get(id, {}).get("last_wire_bytes", 0)), HOST_WIRE_MIN_ADMISSION, HOST_WIRE_BURST)
	return _host_wire_credit >= estimate

func _charge_host_wire(wire_bytes: int, now: int) -> void:
	_refill_host_wire(now)
	_host_wire_credit -= wire_bytes
	_host_wire_bytes += wire_bytes
	_host_wire_packets += 1

# Use only fresh host observations. High RTT alone does not imply a
# saturated shared uplink. A majority of connected guests must exhibit
# loss, excess ACK delay or a snapshot stall before cutting the budget.
func _adapt_host_wire(now: int, sampled: Array) -> void:
	var guests := 0
	var measured := 0
	var pressured := 0
	var severe := 0
	for id in peers:
		if id == 1:
			continue
		guests += 1
		if not sampled.has(id):
			continue
		var quality: Dictionary = _quality.get(id, {})
		if not quality.has("rtt_ms"):
			continue
		measured += 1
		var rtt := float(quality.rtt_ms)
		var loss := float(quality.get("reliable_loss_percent", 0.0)) if quality.get("reliable_loss_percent") != null else 0.0
		var ack_at := int(quality.get("snapshot_ack_at", -1))
		var ack := float(quality.get("snapshot_ack_ms", 0)) if ack_at >= 0 and now >= ack_at and now - ack_at <= HOST_WIRE_ACK_FRESH_MS else 0.0
		var age := maxi(0, now - int(_snapshot_sent_at[id])) if _snapshot_sent_at.has(id) else 0
		if age >= SNAPSHOT_STALL_MS or loss >= 8.0 or ack >= maxf(350.0, rtt * 2.0 + 150.0):
			severe += 1
			pressured += 1
		elif loss >= 3.0 or ack >= maxf(200.0, rtt * 1.5 + 100.0):
			pressured += 1
	var ceiling := mini(HOST_WIRE_TARGET, maxi(1, guests) * HOST_WIRE_PEER_CEILING)
	if guests == 0:
		ceiling = HOST_WIRE_TARGET
	var quorum := maxi(1, (guests / 2) + 1)
	_host_wire_policy = {"guests": guests, "sampled": measured, "pressured": pressured, "severe": severe, "ceiling": ceiling}
	# Refill at the previous rate before applying the new rate. Never
	# discard debt or retroactively mint credit when capacity changes.
	_refill_host_wire(now)
	_host_wire_target = mini(_host_wire_target, ceiling)
	if guests == 0:
		_host_wire_healthy_samples = 0
		_host_wire_bad_samples = 0
		return
	if pressured >= quorum:
		_host_wire_healthy_samples = 0
		_host_wire_bad_samples += 1
		if severe >= quorum or _host_wire_bad_samples >= 2:
			var multiplier := 0.5 if severe >= quorum else 0.75
			_host_wire_target = maxi(HOST_WIRE_MIN_TARGET, int(_host_wire_target * multiplier))
			_host_wire_bad_samples = 0
	elif measured == guests and pressured == 0:
		_host_wire_bad_samples = 0
		_host_wire_healthy_samples += 1
		if _host_wire_healthy_samples >= HOST_WIRE_RECOVERY_SAMPLES:
			_host_wire_target = mini(ceiling, _host_wire_target + mini(guests, 3) * 16384)
			_host_wire_healthy_samples = 0
	else:
		_host_wire_bad_samples = 0
		_host_wire_healthy_samples = 0

# Weighted max-min allocation over recently active or waiting recipients.
# Satisfy capped links first, then redistribute unused shares. The shared
# byte bucket remains authoritative even between periodic allocations.
func _snapshot_demand_target(id: int, now: int) -> int:
	var ceiling := _snapshot_quality_target(id)
	var stats: Dictionary = _snapshot_bandwidth.get(id, {})
	var sent_at := int(stats.get("sent_at", -1))
	# New or returning senders retain their quality ceiling until measured.
	if int(stats.get("demand_samples", 0)) < HOST_DEMAND_MIN_SAMPLES or sent_at < 0 or now < sent_at or now - sent_at > HOST_SHARE_ACTIVE_MS or _snapshot_repairs.has(id):
		return ceiling
	var cadence := maxi(SNAPSHOT_CAMPAIGN_MS, _snapshot_quality_interval(id))
	var demand := ceili(float(stats.demand_packet_bytes) * HOST_DEMAND_HEADROOM * 1000.0 / cadence)
	return clampi(demand, HOST_DEMAND_FLOOR, ceiling)

func _allocate_host_wire(now: int) -> void:
	var candidates := []
	var weights := {}
	var caps := {}
	for id in peers:
		if id == 1:
			continue
		var last := int(_snapshot_bandwidth.get(id, {}).get("sent_at", -1))
		var recent := last >= 0 and now >= last and now - last <= HOST_SHARE_ACTIVE_MS
		if not recent and not _snapshot_pending.has(id) and not _snapshot_inflight.has(id):
			continue
		candidates.append(id)
		weights[id] = HOST_SHARE_WEIGHTS[clampi(int(_quality.get(id, {}).get("tier", 0)), 0, 2)]
		caps[id] = _snapshot_demand_target(id, now)
	candidates.sort()
	var allocated := {}
	var remaining := _host_wire_target
	while not candidates.is_empty():
		var total_weight := 0
		for id in candidates:
			total_weight += int(weights[id])
		var capped := []
		for id in candidates:
			if int(caps[id]) * total_weight <= remaining * int(weights[id]):
				capped.append(id)
		if capped.is_empty():
			var distributed := 0
			for id in candidates:
				var share := int(float(remaining * int(weights[id])) / total_weight)
				allocated[id] = share
				distributed += share
			# Deterministic integer rounding, at most one byte per candidate.
			for id in candidates:
				if distributed >= remaining:
					break
				allocated[id] += 1
				distributed += 1
			break
		for id in capped:
			allocated[id] = caps[id]
			remaining -= int(caps[id])
			candidates.erase(id)
	_host_wire_shares = allocated
	# Reprice the last successful packet, never create a deadline for repair.
	for id in _snapshot_bandwidth:
		if peers.has(id) and _snapshot_next_send.has(id):
			_refresh_snapshot_bandwidth(id)

func get_host_snapshot_bandwidth() -> Dictionary:
	_refill_host_wire(Time.get_ticks_msec())
	var result := _host_wire_policy.duplicate()
	result.merge({"target_bytes_per_second": _host_wire_target, "burst_bytes": HOST_WIRE_BURST, "credit_bytes": _host_wire_credit, "bytes": _host_wire_bytes, "packets": _host_wire_packets, "healthy_samples": _host_wire_healthy_samples, "bad_samples": _host_wire_bad_samples})
	result["shares"] = _host_wire_shares.duplicate()
	var assigned := 0
	for rate in _host_wire_shares.values():
		assigned += int(rate)
	result["unassigned_bytes_per_second"] = maxi(0, _host_wire_target - assigned)
	return result

func get_snapshot_bandwidth(id: int) -> Dictionary:
	if id == 1 or not peers.has(id):
		return {}
	return _snapshot_bandwidth.get(id, {}).duplicate(true)

func broadcast_snapshot(state: Dictionary) -> Error:
	if not active or not is_host or _closing:
		return _fail(ERR_UNAUTHORIZED, "Only active host publishes snapshots")
	if not _valid(state) or var_to_bytes(state).size() > MAX_SNAPSHOT_BYTES:
		return _fail(ERR_INVALID_DATA, "Snapshot too large or invalid")
	for id in peers:
		if id != 1:
			var result := send_snapshot(id, state)
			if result != OK:
				return result
	return OK

func send_voice(pcm: PackedByteArray, radio: bool) -> Error:
	if not active or _closing:
		return _fail(ERR_UNAVAILABLE, "No active voice session")
	if not _valid_pcm(pcm):
		return _fail(ERR_INVALID_DATA, "Voice must be bounded PCM16 mono")
	if is_host:
		voice_received.emit(1, pcm, radio)
		return OK
	return _send(1, {"type": "voice", "pcm": pcm, "radio": radio}, 1, true)

func route_voice(source: int, pcm: PackedByteArray, radio: bool, audience: Array) -> Error:
	# World supplies a validated audience, never a client-supplied recipient list.
	if not active or not is_host or not peers.has(source) or not _valid_pcm(pcm) or audience.size() > MAX_PLAYERS:
		return _fail(ERR_INVALID_PARAMETER, "Invalid host voice route")
	for target in audience:
		if not target is int or not peers.has(target):
			return _fail(ERR_INVALID_PARAMETER, "Voice audience includes unauthenticated listener")
	var seen: Dictionary = {}
	for target in audience:
		if target == source or seen.has(target):
			continue
		seen[target] = true
		if target == 1:
			voice_playback.emit(source, pcm, radio)
		else:
			var result := _send(target, {"type": "voice_relay", "source": source, "pcm": pcm, "radio": radio}, 1, true)
			if result != OK:
				return result
	return OK

func _send(id: int, data: Dictionary, channel: int = 0, unreliable: bool = false) -> Error:
	return _send_bytes(id, var_to_bytes(data), channel, unreliable)

func _send_bytes(id: int, bytes: PackedByteArray, channel: int = 0, unreliable: bool = false) -> Error:
	if _api == null:
		return _fail(ERR_UNAVAILABLE, "Network closed")
	var result := _api.send_bytes(bytes, id, MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED if unreliable else MultiplayerPeer.TRANSFER_MODE_RELIABLE, channel)
	if result != OK:
		return _fail(result, "Network packet send failed")
	return OK

func _packet(id: int, bytes: PackedByteArray) -> void:
	if not active or _closing or not peers.has(id) or (not is_host and id != 1):
		_fail(ERR_UNAUTHORIZED, "Packet sender is not authenticated authority")
		return
	if bytes.size() > MAX_SNAPSHOT_PACKET_BYTES or bytes.size() < 4 or (is_host and bytes.size() > MAX_COMMAND_BYTES + 1024):
		_fail(ERR_INVALID_DATA, "Incoming packet exceeds bound")
		return
	# Object decoding is deliberately disabled; no resource loading/RPC execution.
	var data = bytes_to_var(bytes)
	if not data is Dictionary or not _valid(data):
		_fail(ERR_INVALID_DATA, "Invalid packet data")
		return
	var kind = data.get("type", "")
	if kind == "snapshot_packed":
		# Never decompress client-controlled uplink data.
		if is_host:
			_fail(ERR_UNAUTHORIZED, "Client cannot send packed snapshots")
			return
		data = _unpack_snapshot(data)
		if data.is_empty():
			_fail(ERR_INVALID_DATA, "Invalid packed snapshot")
			return
		kind = data.get("type")
	if is_host:
		if kind == "snapshot_ack" and data.get("sequence") is int and data.sequence > 0:
			_ack_snapshot(id, data.sequence)
		elif kind == "snapshot_resync" and data.get("sequence") is int and data.sequence > 0:
			_resync_snapshot(id, data.sequence)
		elif kind == "input":
			_receive_input(id, data)
		elif kind == "command" and data.get("data") is Dictionary and data.data.get("op") != "input" and var_to_bytes(data.data).size() <= MAX_COMMAND_BYTES and _rate(id, "command", 90):
			# Identity/position in payload have NO authority; world uses peers[id].
			command_received.emit(id, data.data)
		elif kind == "voice" and data.get("pcm") is PackedByteArray and data.get("radio") is bool and _valid_pcm(data.pcm) and _rate(id, "voice", 65):
			voice_received.emit(id, data.pcm, data.radio)
		else:
			_fail(ERR_UNAUTHORIZED, "Client packet rejected: invalid type, size or rate")
	else:
		if kind == "snapshot" or kind == "snapshot_delta":
			_receive_snapshot(data)
		elif kind == "roster" and data.get("peers") is Dictionary and _valid_roster(data.peers):
			var old := peers.duplicate()
			peers = data.peers
			for member in old:
				if not peers.has(member):
					peer_left.emit(member, old[member])
			for member in peers:
				if not old.has(member):
					peer_joined.emit(member, peers[member])
		elif kind == "voice_relay" and data.get("source") is int and peers.has(data.source) and data.get("pcm") is PackedByteArray and data.get("radio") is bool and _valid_pcm(data.pcm):
			voice_playback.emit(data.source, data.pcm, data.radio)
		elif kind == "close":
			call_deferred("_end_if_current", _api, "Host closed session")
		else:
			_fail(ERR_INVALID_DATA, "Invalid host packet")

func _rate(id: int, kind: String, limit: int) -> bool:
	var key := str(id) + ":" + kind
	var second := Time.get_ticks_msec() / 1000
	var entry: Array = _rates.get(key, [second, 0])
	if entry[0] != second:
		entry = [second, 0]
	entry[1] += 1
	_rates[key] = entry
	return entry[1] <= limit

func _valid(value: Variant, depth: int = 0) -> bool:
	if depth > 12:
		return false
	match typeof(value):
		TYPE_NIL, TYPE_BOOL, TYPE_INT:
			return true
		TYPE_FLOAT:
			return is_finite(value)
		TYPE_STRING, TYPE_STRING_NAME:
			return value.length() <= MAX_SNAPSHOT_BYTES
		TYPE_VECTOR2:
			return value.is_finite()
		TYPE_VECTOR3:
			return value.is_finite()
		TYPE_PACKED_BYTE_ARRAY:
			return value.size() <= MAX_SNAPSHOT_BYTES
		TYPE_ARRAY:
			if value.size() > 8192:
				return false
			for item in value:
				if not _valid(item, depth + 1):
					return false
			return true
		TYPE_DICTIONARY:
			if value.size() > 4096:
				return false
			for key in value:
				if not (key is String or key is StringName or key is int) or not _valid(key, depth + 1) or not _valid(value[key], depth + 1):
					return false
			return true
	return false

func _valid_roster(roster: Dictionary) -> bool:
	if roster.is_empty() or roster.size() > MAX_PLAYERS or not roster.has(1) or not roster.has(_enet.get_unique_id()) or roster.get(_enet.get_unique_id()) != local_identity:
		return false
	var identities: Array = []
	for id in roster:
		if not id is int or id <= 0 or not _hex(roster[id], 32) or identities.has(roster[id]):
			return false
		identities.append(roster[id])
	return true

func _valid_pcm(pcm: PackedByteArray) -> bool:
	return not pcm.is_empty() and pcm.size() <= MAX_PCM_BYTES and pcm.size() % 2 == 0

func invite(address: String = "127.0.0.1") -> String:
	if not is_host or not active or not address.is_valid_ip_address():
		_fail(ERR_UNAVAILABLE, "No host invitation available")
		return ""
	return ("[%s]:%d#%s" if address.contains(":") else "%s:%d#%s") % [address, _port, _code]

func get_local_credentials() -> Dictionary:
	return {"identity": local_identity, "token": reconnect_token}

func export_identity_registry() -> Dictionary:
	return _registry.duplicate(true)

func import_identity_registry(registry: Dictionary) -> Error:
	if _enet != null or registry.size() > MAX_PLAYERS - 1:
		return _fail(ERR_INVALID_PARAMETER, "Restore at most seven guest identities before opening session")
	for identity in registry:
		if not _hex(identity, 32) or not _hex(registry[identity], 64) or identity == local_identity:
			return _fail(ERR_INVALID_DATA, "Invalid survivor credential registry")
	_registry = registry.duplicate(true)
	return OK

func close_session() -> void:
	if _retrying:
		_end("Left session")
		return
	if _enet == null or _closing:
		return
	_closing = true
	_joining = false
	if is_host:
		for id in peers:
			if id != 1:
				_send(id, {"type": "close"})
		# Give reliable close packet time to leave; caller can save synchronously
		# on session_closed, before node disposal. Also handles abrupt host death.
		_close_deadline = Time.get_ticks_msec() + 250
		active = false
		session_closed.emit("Host closed session")
	else:
		_end("Left session")

# Deferred events belong to the transport that produced them, not a later retry.
func _end_if_current(source: SceneMultiplayer, reason: String) -> void:
	if source != null and source == _api:
		_end(reason)

func _transport_lost(source: SceneMultiplayer, reason: String) -> void:
	if source == null or source != _api:
		return
	if not is_host and not _closing and auto_reconnect and (active or _retrying) and _hex(local_identity, 32) and _hex(reconnect_token, 64) and _hex(_resume_host, 32) and local_identity == _resume_identity and reconnect_token.sha256_text() == _resume_token_hash and not _resume_address.is_empty():
		_teardown()
		_schedule_retry(reason)
	else:
		_end(reason)

func _schedule_retry(reason: String) -> void:
	_retrying = true
	if not auto_reconnect or _retry_attempt >= RECONNECT_DELAYS_MS.size():
		_end(reason + "; reconnection exhausted")
		return
	var delay: int = RECONNECT_DELAYS_MS[_retry_attempt]
	_retry_attempt += 1
	_retry_at = Time.get_ticks_msec() + delay
	reconnecting.emit(_retry_attempt, delay)

func is_reconnecting() -> bool:
	return _retrying

func _clear_reconnect() -> void:
	_retrying = false
	_retry_attempt = 0
	_retry_at = 0
	_resume_address = ""
	_resume_port = 0
	_resume_host = ""
	_resume_identity = ""
	_resume_token_hash = ""

func _end(reason: String) -> void:
	if _enet == null and not _retrying:
		return
	_clear_reconnect()
	_teardown()
	session_closed.emit(reason)

func _teardown() -> void:
	active = false
	_joining = false
	_closing = false
	if _enet != null:
		_enet.close()
	_enet = null
	_api = null
	peers.clear()
	_challenges.clear()
	_accepted.clear()
	_pending_hashes.clear()
	_rates.clear()
	_snapshot_inflight.clear()
	_snapshot_pending.clear()
	_snapshot_queue_order.clear()
	_snapshot_queue_since.clear()
	_snapshot_queue_bypasses.clear()
	_snapshot_queue_critical.clear()
	_snapshot_critical_boost_at.clear()
	_snapshot_critical_indexes.clear()
	_snapshot_critical_deferred.clear()
	_snapshot_critical_jobs.clear()
	_snapshot_critical_strategy.clear()
	_snapshot_critical_threat.clear()
	_critical_slices = 0
	_critical_resumes = 0
	_critical_ticket = 0
	_critical_last_turn = 0
	_critical_turns = 0
	_critical_turn_modes = {"short": 0, "normal": 0, "urgent": 0}
	_critical_estimate_refreshes = 0
	_critical_estimate_reuses = 0
	_critical_direct_dispatches = 0
	_critical_ack_pauses = 0
	_critical_ack_prepared.clear()
	_critical_ack_history.clear()
	_critical_ack_work.clear()
	_critical_ack_efficiency.clear()
	_critical_ack_prepare_frame = -1
	_critical_ack_prepare_slices = 0
	_critical_ack_prepare_rows = 0
	_critical_frame = -1
	_critical_rows = 0
	_critical_usec = 0
	_critical_scans = 0
	_critical_deferred_count = 0
	_snapshot_critical_stats = {"index_builds": 0, "indexed_rows": 0, "index_hits": 0, "no_nearby": 0, "actor_comparisons": 0, "medium_deferred": 0, "spatial_samples": 0, "direct_scans": 0, "near_first_scans": 0, "strategy_reuses": 0, "sample_priority_visits": 0, "threat_probes": 0, "threat_hits": 0, "threat_shift_probes": 0, "threat_shift_hits": 0, "threat_shared_hits": 0}
	_snapshot_build_cost.clear()
	_snapshot_queue_serial = 0
	_host_snapshot_frame = -1
	_host_snapshot_count = 0
	_host_snapshot_usec = 0
	_host_snapshot_peak = 0
	_host_snapshot_compared = false
	_snapshot_selection_history.clear()
	_snapshot_selection_stats = {"comparisons": 0, "skipped": 0, "wins": 0, "bytes_saved": 0, "extra_usec": 0, "alternate_raw_bytes": 0}
	_host_frame_ms = 16.667
	_snapshot_sequence = 0
	_snapshot_received_sequence = 0
	_snapshot_baseline.clear()
	_snapshot_baseline_sequence.clear()
	_snapshot_sent_state.clear()
	_snapshot_sent_delta.clear()
	_snapshot_full_at.clear()
	_snapshot_received_state = {}
	_snapshot_reconstruction_stats = {"full": 0, "delta": 0, "deep_copies": 0, "shared_fields": 0}
	_delta_build_stats = {"builds": 0, "encodes": 0, "encoded_bytes": 0, "reused_sizes": 0, "fast_compares": 0}
	_visual_correction_age.clear()
	_visual_prediction_age.clear()
	_reset_visual_load()
	_snapshot_wire_stats.clear()
	_snapshot_pose_refresh.clear()
	_snapshot_exact_inflight.clear()
	_snapshot_sent_at.clear()
	_snapshot_next_send.clear()
	_snapshot_bandwidth.clear()
	_snapshot_repairs.clear()
	_host_wire_credit = float(HOST_WIRE_BURST)
	_host_wire_refill_ms = -1
	_host_wire_bytes = 0
	_host_wire_packets = 0
	_host_wire_target = HOST_WIRE_TARGET
	_host_wire_shares.clear()
	_host_wire_healthy_samples = 0
	_host_wire_bad_samples = 0
	_host_wire_policy = {"guests": 0, "sampled": 0, "pressured": 0, "severe": 0, "ceiling": HOST_WIRE_TARGET}
	_quality.clear()
	_quality_next_sample = 0
	_input_sequence = 0
	_input_received.clear()
	_input_pending.clear()
	_input_deadlines.clear()
	_input_aims.clear()

func _exit_tree() -> void:
	_clear_reconnect()
	if _enet != null:
		_teardown()

func _random(count: int) -> String:
	return _crypto.generate_random_bytes(count).hex_encode()

func _proof(key: PackedByteArray, message: String) -> String:
	return _crypto.hmac_digest(HashingContext.HASH_SHA256, key, message.to_utf8_buffer()).hex_encode()

func _secure_equal(expected: String, actual: Variant) -> bool:
	return _hex(actual, 64) and _crypto.constant_time_compare(expected.to_utf8_buffer(), String(actual).to_utf8_buffer())

func _hex(value: Variant, length: int) -> bool:
	return Identity.is_hex(value, length)

func _fail(code: Error, reason: String) -> Error:
	last_error = reason
	error_occurred.emit(reason)
	return code
