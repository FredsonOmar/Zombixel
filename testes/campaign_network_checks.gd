extends SceneTree

var passed := 0
var failed := 0
var passed_labels: Array[String] = []
var failed_labels: Array[String] = []
var watchdog_deadline_ms := 0

func check(ok: bool, label: String) -> void:
	if ok:
		passed += 1
		passed_labels.append(label)
		print("PASS ", label)
	else:
		failed += 1
		failed_labels.append(label)
		print("FAIL ", label)

func _initialize() -> void:
	# Fixed-fps frames advance simulated time faster than the audio thread.
	watchdog_deadline_ms = Time.get_ticks_msec() + 15000
	call_deferred("run")

func _process(_delta: float) -> bool:
	if Time.get_ticks_msec() >= watchdog_deadline_ms:
		check(false, "network/audio unit watchdog")
		finish()
	return false

func run() -> void:
	check(FileAccess.file_exists("res://codigo/sistema/campaign_network.gd"), "private ENet campaign transport exists")
	if failed:
		call_deferred("finish")
		return
	var transport = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(transport)
	check(transport.host(0, "test-code", "127.0.0.1") == ERR_INVALID_PARAMETER, "invalid listening port rejected")
	check(transport.join("127.0.0.1", 27970, "") == ERR_INVALID_PARAMETER, "empty access code rejected before connection")
	check(transport.MAX_PLAYERS == 8, "eight total includes host")
	check(transport.has_method("send_snapshot"), "host supports recipient-private snapshots")
	if transport.has_method("send_snapshot"):
		check(transport.send_snapshot(2, {"map": {}}) == ERR_UNAUTHORIZED, "inactive client cannot publish private snapshots")
	check(transport.join("127.0.0.1", 27970, "code", "1".repeat(32)) == ERR_UNAUTHORIZED, "identity alone never reclaims an existing survivor")
	check(transport.import_identity_registry({"bad": "0".repeat(64)}) == ERR_INVALID_DATA, "malformed identity registry rejected atomically")
	var identity := "a".repeat(32)
	var hash_value := "token".sha256_text()
	check(transport.import_identity_registry({identity: hash_value}) == OK, "private reconnect registry restores before hosting")
	var detached: Dictionary = transport.export_identity_registry()
	detached.clear()
	check(transport.export_identity_registry().size() == 1, "exported private registry cannot mutate host credentials")
	var overfull: Dictionary = {}
	for i in range(8):
		overfull[("%032x" % i)] = hash_value
	check(transport.import_identity_registry(overfull) == ERR_INVALID_PARAMETER and transport.export_identity_registry().size() == 1, "registry caps seven persistent guests, not only connected sockets")
	transport.local_identity = identity
	check(transport.import_identity_registry({identity: hash_value}) == ERR_INVALID_DATA, "host identity cannot occupy a guest registry slot")
	transport.local_identity = ""
	check(not transport._valid({"value": NAN}) and not transport._valid({"value": Vector3(INF, 0, 0)}), "nonfinite command and snapshot values rejected")
	check(not transport._valid({"resource": Resource.new()}), "objects and resource loading never accepted as packet values")
	var nested: Dictionary = {}
	for i in range(14):
		nested = {"child": nested}
	check(not transport._valid(nested), "deep packet nesting rejected")
	var messages: Array = []
	transport.command_received.connect(func(id, data): messages.append([id, data]))
	transport._packet(123, var_to_bytes({"type": "command", "data": {"action": "forged"}}))
	check(messages.is_empty(), "unauthenticated packet never reaches world commands")
	transport._rate(27, "command", 1)
	check(not transport._rate(27, "command", 1) and transport._rate(28, "command", 1), "sender quotas are isolated")
	transport._disconnected(27)
	check(not transport._rates.has("27:command"), "disconnect removes sender rate accounting")
	transport.queue_free()
	await process_frame
	await reconnect_lifecycle_checks()
	await snapshot_backpressure_checks()
	await host_snapshot_schedule_checks()
	await adaptive_schedule_checks()
	await input_stream_checks()
	await connection_quality_checks()
	await bandwidth_checks()
	await host_bandwidth_checks()
	await adaptive_host_bandwidth_checks()
	await weighted_bandwidth_checks()
	await demand_bandwidth_checks()
	await critical_snapshot_checks()
	await critical_index_checks()
	await critical_budget_checks()
	await critical_slice_checks()
	await critical_near_first_checks()
	await critical_spatial_strategy_checks()
	await critical_strategy_reuse_checks()
	await critical_rotation_checks()
	await critical_adaptive_turn_checks()
	await critical_estimate_cache_checks()
	await critical_direct_dispatch_checks()
	await critical_ack_pause_checks()
	await critical_ack_prepare_checks()
	await critical_ack_learning_checks()
	await critical_ack_efficiency_checks()
	await critical_ack_backoff_checks()
	await critical_ack_quantum_checks()
	await critical_ack_index_first_checks()
	await critical_ack_restore_order_checks()
	await critical_sample_priority_checks()
	await critical_threat_history_checks()
	await critical_multi_threat_checks()
	await critical_interleaved_threat_checks()
	await critical_shifted_threat_checks()
	await critical_threat_direction_checks()
	await critical_threat_stride_checks()
	await critical_shared_shift_checks()
	await critical_snapshot_live_checks()
	await automatic_reconnect_checks()
	await snapshot_delta_checks()
	await entity_delta_checks()
	await delta_build_optimization_checks()
	await property_delta_checks()
	await mask_delta_checks()
	await indexed_delta_checks()
	await grouped_delta_checks()
	await numeric_delta_checks()
	await compact_integer_checks()
	await slot_run_checks()
	await differential_vector_checks()
	await wire_selection_checks()
	await selection_learning_checks()
	await packed_snapshot_checks()
	await presentation_priority_checks()
	await visual_admission_checks()
	await visual_load_checks()
	check(FileAccess.file_exists("res://codigo/sistema/campaign_voice.gd"), "opt-in capture and generator voice implementation exists")
	if FileAccess.file_exists("res://codigo/sistema/campaign_voice.gd"):
		await voice_checks()
	# Allow the audio thread to release generator playback after node disposal.
	var release_deadline_ms := Time.get_ticks_msec() + 150
	while Time.get_ticks_msec() < release_deadline_ms:
		await process_frame
	call_deferred("finish")

func reconnect_lifecycle_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	var port := 31000 + int(Time.get_ticks_msec() % 1000)
	var closed: Array = []
	client.session_closed.connect(func(reason): closed.append(reason))
	check(host.host(port, "retry-fixture", "127.0.0.1") == OK, "retry fixture opens loopback host")
	check(client.join("127.0.0.1", port, "retry-fixture") == OK, "first join starts")
	client._server_left()
	client.close_session()
	check(client.join("127.0.0.1", port, "retry-fixture") == OK, "new join starts before old deferred callback")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2 and closed.size() == 1, "old host departure cannot close replacement connection")
	if client.active:
		var credentials: Dictionary = client.get_local_credentials()
		client.close_session()
		deadline = Time.get_ticks_msec() + 2500
		while host.peers.size() > 1 and Time.get_ticks_msec() < deadline:
			await process_frame
		check(host.peers.size() == 1, "host releases socket but retains survivor")
		check(client.join("127.0.0.1", port, "retry-fixture", credentials.identity) == OK, "same client retries with saved token")
		deadline = Time.get_ticks_msec() + 2500
		while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(client.active and host.peers.size() == 2 and client.get_local_credentials() == credentials and host.export_identity_registry().size() == 1, "reconnection restores original credentials without duplicate survivor")
		client._server_left()
		await process_frame
		await process_frame
		check(not client.active and closed.size() == 3, "current session departure still closes normally")
	client.queue_free()
	host.queue_free()
	await process_frame

func snapshot_backpressure_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var slow = script.new()
	var fast = script.new()
	for node in [host, slow, fast]:
		root.add_child(node)
	var port := 32000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "snapshot-fixture", "127.0.0.1") == OK, "snapshot fixture opens loopback host")
	check(slow.join("127.0.0.1", port, "snapshot-fixture") == OK and fast.join("127.0.0.1", port, "snapshot-fixture") == OK, "two guests start independent connections")
	var deadline := Time.get_ticks_msec() + 2500
	while (not slow.active or not fast.active or host.peers.size() != 3) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(slow.active and fast.active and host.peers.size() == 3, "two guests authenticate")
	if slow.active and fast.active and host.peers.size() == 3:
		var slow_id: int = slow._enet.get_unique_id()
		var fast_id: int = fast._enet.get_unique_id()
		var slow_states: Array = []
		var fast_states: Array = []
		var commands: Array = []
		slow.snapshot_received.connect(func(state): slow_states.append(state))
		fast.snapshot_received.connect(func(state): fast_states.append(state))
		host.command_received.connect(func(_id, command): commands.append(command))
		slow.set_process(false)
		var all_ok := true
		for i in range(40):
			var state := {"revision": i, "payload": "x".repeat(24000)}
			all_ok = host.send_snapshot(slow_id, state) == OK and all_ok
			state.revision = -1
		check(all_ok, "burst of forty full snapshots accepted for a stalled peer")
		check(host.send_snapshot(fast_id, {"revision": 99}) == OK and fast.submit({"op": "fixture"}) == OK, "healthy peer sends command and receives private state")
		deadline = Time.get_ticks_msec() + 1500
		while (fast_states.is_empty() or commands.is_empty()) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(fast_states.size() == 1 and fast_states[0].revision == 99 and commands.size() == 1 and slow_states.is_empty(), "stalled peer cannot block healthy peer or commands")
		slow.set_process(true)
		deadline = Time.get_ticks_msec() + 2500
		while (slow_states.is_empty() or slow_states.back().revision != 39) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(slow_states.size() == 2 and slow_states[0].revision == 0 and slow_states.back().revision == 39, "recovered peer gets first and latest only, not obsolete backlog")
		check(not slow_states.is_empty() and slow_states.back().payload.length() == 24000, "fragmented reliable snapshot arrives intact")
		check(host.send_snapshot(slow_id, {"revision": 40}) == OK, "next state accepted after recovery")
		deadline = Time.get_ticks_msec() + 1500
		while (slow_states.is_empty() or slow_states.back().revision != 40) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(slow_states.size() == 3 and slow_states.back().revision == 40 and fast_states.size() == 1, "normal streaming resumes without leaking private state")
		deadline = Time.get_ticks_msec() + 1500
		while host._snapshot_inflight.has(slow_id) and Time.get_ticks_msec() < deadline:
			await process_frame
		slow.set_process(false)
		host.send_snapshot(slow_id, {"revision": 41})
		host.send_snapshot(slow_id, {"revision": 42})
		var sequence: int = host._snapshot_inflight.get(slow_id, 0)
		host._ack_snapshot(slow_id, sequence - 1)
		check(sequence > 0 and host._snapshot_inflight.get(slow_id) == sequence and host._snapshot_pending.get(slow_id, {}).get("revision") == 42, "stale acknowledgement cannot release queued state")
		slow.close_session()
		deadline = Time.get_ticks_msec() + 1500
		while host.peers.has(slow_id) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(not host.peers.has(slow_id) and not host._snapshot_inflight.has(slow_id) and not host._snapshot_pending.has(slow_id), "disconnect clears all queued private snapshots")
	for node in [slow, fast, host]:
		node.queue_free()
	await process_frame

func host_snapshot_schedule_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	root.add_child(host)
	if not host.has_method("get_host_snapshot_schedule"):
		check(false, "host publication scheduler API exists")
		host.queue_free()
		await process_frame
		return
	var clients: Array = []
	var port := 41000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "host-schedule", "127.0.0.1") == OK, "scheduler fixture hosts real ENet session")
	var joined := true
	for i in range(7):
		var guest = script.new()
		root.add_child(guest)
		clients.append(guest)
		joined = guest.join("127.0.0.1", port, "host-schedule") == OK and joined
	check(joined, "seven guests start scheduler fixture connections")
	var deadline := Time.get_ticks_msec() + 2500
	while host.peers.size() != 8 and Time.get_ticks_msec() < deadline:
		await process_frame
	check(host.peers.size() == 8, "all seven guests authenticate")
	if host.peers.size() == 8:
		var ids: Array = []
		var received: Dictionary = {}
		for guest in clients:
			var id: int = guest._enet.get_unique_id()
			ids.append(id)
			received[id] = []
			guest.snapshot_received.connect(func(state): received[id].append(state.duplicate(true)))
		host.set_process(false)
		host._host_frame_ms = 16.0
		host._quality.clear()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		await process_frame
		await process_frame
		check(host.get_host_snapshot_schedule().limit == 2, "healthy host allows two builds per frame")
		host.send_snapshot(ids[0], {"revision": 1, "owner": ids[0]})
		# Inject a deterministic expensive first build. Elapsed time is
		# also measured by the actual send path.
		check(host.get_host_snapshot_schedule().sent == 1 and host.get_host_snapshot_schedule().build_usec >= 0, "first publication is immediate and timed")
		host._host_snapshot_usec = host.HOST_SNAPSHOT_SOFT_USEC
		for i in range(1, 7):
			var state := {"revision": 1, "owner": ids[i], "private": {"loot": [i]}}
			host.send_snapshot(ids[i], state)
			state.private.loot[0] = -1
		check(host.get_host_snapshot_schedule().sent == 1 and host._snapshot_pending.size() == 6, "soft time budget defers remaining publications")
		var ticket: int = host._snapshot_queue_order[ids[1]]
		host.send_snapshot(ids[1], {"revision": 2, "owner": ids[1], "private": {"loot": [1]}})
		check(host._snapshot_queue_order[ids[1]] == ticket and host._snapshot_pending.size() == 6, "coalescing retains oldest waiting ticket")
		host._host_frame_ms = 40.0
		var expected_sequence: int = host._snapshot_sequence
		var ordered := true
		for i in range(1, 7):
			await process_frame
			await process_frame
			host._flush_snapshots(Time.get_ticks_msec())
			expected_sequence += 1
			ordered = ordered and host._snapshot_inflight.get(ids[i], 0) == expected_sequence and host.get_host_snapshot_schedule().sent == 1
			host._flush_snapshots(Time.get_ticks_msec())
			ordered = ordered and host._snapshot_sequence == expected_sequence
		check(ordered and host._snapshot_pending.is_empty(), "slow host drains all waiting peers in ticket order at one build per frame")
		check(host.get_host_snapshot_schedule().limit == 1 and host.get_host_snapshot_schedule().peak_per_frame == 1, "overloaded host never exceeds adaptive frame budget")
		host.set_process(true)
		deadline = Time.get_ticks_msec() + 2000
		while not host._snapshot_inflight.is_empty() and Time.get_ticks_msec() < deadline:
			await process_frame
		var isolated := true
		for i in range(7):
			var states: Array = received[ids[i]]
			isolated = isolated and states.size() == 1 and states[0].owner == ids[i] and states[0].revision == (2 if i == 1 else 1)
			if i > 0:
				isolated = isolated and states[0].private.loot == [i]
		check(isolated and host._snapshot_inflight.is_empty(), "all seven guests receive only their newest private data and ACK")
		if host.has_method("_allocate_host_wire"):
			host._allocate_host_wire(Time.get_ticks_msec())
			var allocation: Dictionary = host.get_host_snapshot_bandwidth()
			var total_share := 0
			for share in allocation.shares.values():
				total_share += int(share)
			check(allocation.shares.size() == 7 and total_share <= allocation.target_bytes_per_second and total_share > 0, "seven actual ENet recipients receive bounded active shares")
			# Tiny live packets retain the original campaign cadence.
			check(host._snapshot_interval(ids[0]) == 0, "weighted allocation does not delay small healthy updates")
		# Hard count limit independent of the soft elapsed-time budget.
		host.set_process(false)
		host._host_frame_ms = 16.0
		await process_frame
		await process_frame
		host.send_snapshot(ids[0], {"revision": 3, "owner": ids[0]})
		host._host_snapshot_usec = 0
		host.send_snapshot(ids[1], {"revision": 3, "owner": ids[1]})
		host._host_snapshot_usec = 0
		host.send_snapshot(ids[2], {"revision": 3, "owner": ids[2]})
		check(host.get_host_snapshot_schedule().sent == 2 and host._snapshot_pending.has(ids[2]), "healthy frame enforces hard two-build limit")
		var command_seen: Array = []
		host.command_received.connect(func(id, data): command_seen.append([id, data]))
		clients[2].submit({"op": "scheduler_fixture"})
		host.set_process(true)
		deadline = Time.get_ticks_msec() + 1500
		while (command_seen.is_empty() or host._snapshot_pending.has(ids[2])) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(not command_seen.is_empty() and command_seen[0][0] == ids[2] and not host._snapshot_pending.has(ids[2]), "commands remain independent of queued snapshot builds")
		print("HOST_SNAPSHOT_SCHEDULE ", JSON.stringify({"guests": 7, "constrained_peak": 1, "normal_peak": host.get_host_snapshot_schedule().peak_per_frame}))
		host._teardown()
		check(host.get_host_snapshot_schedule().peak_per_frame == 0 and host._snapshot_queue_order.is_empty(), "session teardown clears queue tickets and frame budget")
	for guest in clients:
		guest.queue_free()
	host.queue_free()
	await process_frame

func adaptive_schedule_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_choose_queued_snapshot"):
		check(false, "adaptive queued snapshot scheduler exists")
		host.queue_free()
		await process_frame
		return
	for id in range(21, 28):
		host.peers[id] = str(id)
		host._queue_snapshot(id, {"owner": id, "revision": 1})
	var now := Time.get_ticks_msec()
	for id in range(21, 28):
		host._snapshot_queue_since[id] = now
	host._snapshot_build_cost[21] = 5000.0
	host._snapshot_build_cost[22] = 500.0
	host._quality[22] = {"rtt_ms": 250.0, "tier": 1}
	host._snapshot_next_send[23] = now + 500
	host._snapshot_inflight[24] = 1
	host._host_snapshot_count = 0
	host._host_snapshot_usec = 0
	check(host._choose_queued_snapshot(now) == 22, "eligible low-cost high-latency recipient gets bounded priority")
	host._record_snapshot_dispatch(22, now)
	host._snapshot_pending.erase(22)
	check(host._snapshot_queue_bypasses[21] == 1 and host._snapshot_queue_bypasses[23] == 0 and host._snapshot_queue_bypasses[24] == 0, "ineligible recipients never accrue bypasses")
	var ticket: int = host._snapshot_queue_order[21]
	host._queue_snapshot(21, {"owner": 21, "revision": 2})
	check(host._snapshot_queue_order[21] == ticket and host._snapshot_queue_since[21] == now and host._snapshot_queue_bypasses[21] == 1, "coalescing preserves waiting priority")
	host._record_snapshot_dispatch(25, now)
	host._snapshot_pending.erase(25)
	check(host._choose_queued_snapshot(now) == 21, "expensive recipient receives protected first slot after two bypasses")
	host._host_snapshot_count = 1
	host._host_snapshot_usec = 2000
	check(host._choose_queued_snapshot(now) == 0, "protected expensive recipient reserves next frame rather than overrunning remaining budget")
	host._host_snapshot_count = 0
	host._host_snapshot_usec = 0
	host._record_snapshot_dispatch(21, now)
	host._snapshot_pending.erase(21)
	check(host._choose_queued_snapshot(now) == 26 and not host._snapshot_queue_since.has(21), "protected recipients drain in original ticket order")
	host._snapshot_queue_bypasses[26] = 0
	host._snapshot_queue_bypasses[27] = 0
	host._snapshot_build_cost[26] = 5000.0
	host._snapshot_build_cost[27] = 100.0
	host._snapshot_queue_since[26] = now - 150
	check(host._choose_queued_snapshot(now) == 26, "waiting threshold protects old eligible ticket independently of bypass count")
	host._snapshot_queue_since[26] = now
	host._quality[26] = {"rtt_ms": 300.0, "tier": 2}
	host._host_snapshot_count = 1
	host._host_snapshot_usec = 2300
	check(host._choose_queued_snapshot(now) == 27, "second slot admits only work fitting estimated remaining budget")
	var telemetry: Dictionary = host.get_peer_snapshot_schedule(26)
	telemetry.estimated_build_usec = -1
	check(host.get_peer_snapshot_schedule(26).estimated_build_usec == 5000.0, "schedule telemetry is detached")
	host._disconnected(26)
	check(not host._snapshot_build_cost.has(26) and not host._snapshot_queue_since.has(26) and host.get_peer_snapshot_schedule(26).is_empty(), "disconnect clears individual scheduling history")
	host._teardown()
	check(host._snapshot_build_cost.is_empty() and host._snapshot_queue_since.is_empty() and host._snapshot_queue_bypasses.is_empty(), "teardown clears scheduling history")
	host.queue_free()
	await process_frame

func input_stream_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	var port := 33000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "input-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "input-fixture") == OK, "input fixture connects real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "input fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		var inputs: Array = []
		var actions: Array = []
		host.command_received.connect(func(_id, data):
			if data.get("op") == "input": inputs.append(data)
			else: actions.append(data))
		var held := {"op": "input", "move": Vector2(3, 0), "aim": Vector3.RIGHT, "sprint": true, "crouch": true}
		check(client.submit(held) == OK, "movement is accepted on the separate stream")
		deadline = Time.get_ticks_msec() + 1000
		var next_held_send := Time.get_ticks_msec() + 50
		# Movement is an unreliable ordered stream. Mirror the actual
		# campaign's periodic publication rather than assuming one datagram arrives.
		while inputs.is_empty() and Time.get_ticks_msec() < deadline:
			if Time.get_ticks_msec() >= next_held_send:
				client.submit(held)
				next_held_send = Time.get_ticks_msec() + 50
			await process_frame
		check(not inputs.is_empty() and inputs[0].move == Vector2.RIGHT and inputs[0].sprint and inputs[0].crouch, "host receives normalized full input state")
		check(client.submit({"op": "input", "move": "invalid"}) == ERR_INVALID_DATA, "invalid movement rejected before sending")
		check(client.submit({"op": "reload"}) == OK, "reliable action can coexist with movement")
		var count := inputs.size()
		deadline = Time.get_ticks_msec() + 1500
		while (inputs.is_empty() or inputs.back().move != Vector2.ZERO) and Time.get_ticks_msec() < deadline:
			await process_frame
		var releases := 0
		for input in inputs:
			if input.move == Vector2.ZERO:
				releases += 1
		check(releases == 1 and inputs.back().move is Vector2 and inputs.back().move == Vector2.ZERO and not inputs.back().get("sprint", false) and not inputs.back().get("crouch", false) and inputs.back().get("aim") == Vector3.RIGHT, "silent client releases movement modifiers once and keeps aim")
		check(actions.size() == 1 and actions[0].op == "reload", "reliable action still arrives during input silence")
		count = inputs.size()
		# Deterministic delayed, duplicate and out-of-order packet injection at the real host.
		host._packet(id, var_to_bytes({"type": "input", "sequence": host._input_received.get(id, 0), "data": held}))
		await process_frame
		await process_frame
		check(inputs.size() == count, "expired duplicate cannot revive old movement")
		if host.has_method("_flush_inputs"):
			host._flush_inputs(Time.get_ticks_msec() + 2000)
			check(inputs.size() == count, "watchdog does not repeatedly emit releases")
			check(client.submit({"op": "input", "move": Vector2.DOWN}) == OK, "fresh movement can resume after watchdog")
			deadline = Time.get_ticks_msec() + 1500
			var next_send := Time.get_ticks_msec() + 50
			while inputs.size() == count and Time.get_ticks_msec() < deadline:
				if Time.get_ticks_msec() >= next_send:
					client.submit({"op": "input", "move": Vector2.DOWN})
					next_send = Time.get_ticks_msec() + 50
				await process_frame
			check(inputs.size() == count + 1 and inputs.back().move == Vector2.DOWN, "actual guest resumes movement after interruption")
			count = inputs.size()
			var base: int = client._input_sequence
			var packet := {"type": "input", "sequence": base + 1, "data": held}
			host._packet(id, var_to_bytes(packet))
			packet.sequence = base + 3
			packet.data = {"op": "input", "move": Vector2.LEFT}
			host._packet(id, var_to_bytes(packet))
			packet.sequence = base + 2
			packet.data = held
			host._packet(id, var_to_bytes(packet))
			host._flush_inputs(Time.get_ticks_msec())
			check(inputs.size() == count + 1 and inputs.back().move == Vector2.LEFT, "only newest movement survives burst and reordering")
			count = inputs.size()
			host._packet(id, var_to_bytes({"type": "command", "data": held}))
			await process_frame
			check(inputs.size() == count, "reliable command envelope cannot bypass movement ordering")
			host._packet(id, var_to_bytes({"type": "input", "sequence": base + 4, "data": held}))
			client.close_session()
			deadline = Time.get_ticks_msec() + 1500
			while host.peers.has(id) and Time.get_ticks_msec() < deadline:
				await process_frame
			check(not host.peers.has(id) and not host._input_received.has(id) and not host._input_pending.has(id) and not host._input_deadlines.has(id), "disconnect clears movement stream state")
		else:
			check(false, "host exposes coalesced movement stream")
	client.queue_free()
	host.queue_free()
	await process_frame

func connection_quality_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not host.has_method("get_connection_quality"):
		check(false, "connection quality API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	check(host.get_connection_quality().is_empty(), "inactive transport reports no quality rather than zero latency")
	var port := 34000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "quality-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "quality-fixture") == OK, "quality fixture opens real loopback connection")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "quality fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._sample_quality(Time.get_ticks_msec())
		client._sample_quality(Time.get_ticks_msec())
		var real: Dictionary = host.get_connection_quality(id)
		check(real.has("rtt_ms") and real.get("rtt_ms", -1) >= 0 and real.get("rtt_variation_ms", -1) >= 0 and client.get_connection_quality().has("rtt_ms"), "both endpoints sample native ENet statistics")
		check(host.get_connection_quality(1).is_empty() and client.get_connection_quality(id).is_empty(), "local player is not a network measurement")
		if host.has_method("_adapt_host_wire"):
			var budget: Dictionary = host.get_host_snapshot_bandwidth()
			check(budget.guests == 1 and budget.sampled == 1 and budget.ceiling == 131072 and budget.target_bytes_per_second <= budget.ceiling, "native ENet quality sampling drives host bandwidth policy")
		# Disable automatic resampling while injecting deterministic degraded metrics.
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		host._record_quality(id, 30.0, 5.0, 99.0, false, 0)
		check(host.get_connection_quality(id).status == "good" and host.get_connection_quality(id).reliable_loss_percent == null, "uninitialized loss is unknown and cannot degrade connection")
		host._record_quality(id, 160.0, 5.0, 0.0, true, 0)
		check(host.get_connection_quality(id).status == "degraded" and host._snapshot_interval(id) == 250, "high RTT reduces snapshot cadence")
		host._record_quality(id, 30.0, 5.0, 9.0, true, 0)
		check(host.get_connection_quality(id).status == "poor" and host._snapshot_interval(id) == 500, "measured reliable packet loss further reduces cadence")
		var detached: Dictionary = host.get_connection_quality(id)
		detached.status = "forged"
		check(host.get_connection_quality(id).status == "poor", "telemetry is a detached read-only copy")
		var states: Array = []
		client.snapshot_received.connect(func(state): states.append(state))
		check(host.send_snapshot(id, {"revision": 1}) == OK, "poor connection sends initial full state")
		deadline = Time.get_ticks_msec() + 1000
		while (states.is_empty() or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 1 and host.get_connection_quality(id).has("snapshot_ack_ms"), "real snapshot ACK duration recorded")
		host.send_snapshot(id, {"revision": 2})
		host.send_snapshot(id, {"revision": 3})
		check(host._snapshot_pending.get(id, {}).get("revision") == 3 and not host._snapshot_inflight.has(id), "poor link coalesces updates even after ACK")
		deadline = Time.get_ticks_msec() + 1200
		while states.size() < 2 and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 2 and states.back().revision == 3, "cadence timer flushes latest state without another publication")
		for i in range(2):
			host._record_quality(id, 30.0, 5.0, 0.0, true, 0)
		check(host.get_connection_quality(id).status == "poor", "two good samples cannot cause rapid tier oscillation")
		host._record_quality(id, 30.0, 5.0, 0.0, true, 0)
		check(host.get_connection_quality(id).status == "good" and host._snapshot_interval(id) == 0, "three good samples restore normal campaign cadence")
		host._record_quality(id, 30.0, 45.0, 0.0, true, 0)
		check(host.get_connection_quality(id).status == "degraded", "RTT variation independently detects instability")
		host._record_quality(id, 30.0, 5.0, 0.0, true, 1600)
		check(host.get_connection_quality(id).status == "poor", "unacknowledged snapshot stall detects congestion")
		client.close_session()
		deadline = Time.get_ticks_msec() + 1500
		while host.peers.has(id) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(not host.peers.has(id) and host.get_connection_quality(id).is_empty() and not host._snapshot_next_send.has(id) and not host._quality.has(id), "disconnect clears quality and pacing state")
	client.queue_free()
	host.queue_free()
	await process_frame

func bandwidth_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	root.add_child(host)
	if not host.has_method("get_snapshot_bandwidth"):
		check(false, "per-peer snapshot bandwidth pacing exists")
		host.queue_free()
		await process_frame
		return
	host.peers[21] = "first"
	host.peers[22] = "second"
	var now := Time.get_ticks_msec()
	host._record_snapshot_bandwidth(21, 32768, now)
	check(host._snapshot_interval(21) == 250 and host._snapshot_next_send[21] == now + 250, "healthy large packet paced by actual application bytes")
	host._record_snapshot_bandwidth(22, 512, now)
	check(host._snapshot_interval(22) == 0 and host.get_snapshot_bandwidth(22).bytes == 512, "small recipient retains ordinary cadence independently")
	host._record_quality(21, 160.0, 5.0, 0.0, true, 0)
	check(host._snapshot_interval(21) == 667 and host._snapshot_next_send[21] == now + 667, "degraded tier reprices existing pacing deadline")
	host._record_quality(21, 350.0, 5.0, 0.0, true, 0)
	check(host._snapshot_interval(21) == 1334 and host._snapshot_next_send[21] == now + 1334, "poor tier reduces byte target further")
	host._record_snapshot_bandwidth(21, 100000, now)
	check(host._snapshot_interval(21) == 1500, "large snapshot delay capped for freshness")
	for i in range(3):
		host._record_quality(21, 30.0, 5.0, 0.0, true, 0)
	check(host._snapshot_interval(21) == 763 and host._snapshot_next_send[21] == now + 763, "quality recovery reprices deadline without losing byte history")
	host._record_snapshot_bandwidth(21, 512, now)
	check(host._snapshot_interval(21) == 0 and host.get_snapshot_bandwidth(21).packets == 3 and host.get_snapshot_bandwidth(21).bytes == 133280, "small subsequent update restores normal cadence and preserves accounting")
	var detached: Dictionary = host.get_snapshot_bandwidth(21)
	detached.bytes = -1
	check(host.get_snapshot_bandwidth(21).bytes == 133280, "bandwidth telemetry is detached")
	host._snapshot_next_send.erase(21)
	host._record_quality(21, 350.0, 5.0, 0.0, true, 0)
	check(not host._snapshot_next_send.has(21), "quality transition cannot rearm a cleared repair deadline")
	host._disconnected(21)
	check(host.get_snapshot_bandwidth(21).is_empty() and not host._snapshot_bandwidth.has(21) and host.get_snapshot_bandwidth(22).bytes == 512, "disconnect clears only departing recipient pacing history")
	host._teardown()
	check(host._snapshot_bandwidth.is_empty(), "teardown clears bandwidth accounting")
	var client = script.new()
	root.add_child(client)
	var port := 44000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "bandwidth-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "bandwidth-fixture") == OK, "bandwidth fixture opens real ENet session")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "bandwidth fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._record_quality(id, 30.0, 5.0, 0.0, true, 0)
		var rng := RandomNumberGenerator.new()
		rng.seed = 16034
		var blob := PackedByteArray()
		blob.resize(32768)
		for i in range(blob.size()):
			blob[i] = rng.randi_range(0, 255)
		var states: Array = []
		var commands: Array = []
		client.snapshot_received.connect(func(value): states.append(value.duplicate(true)))
		host.command_received.connect(func(_id, value): commands.append(value))
		host.send_snapshot(id, {"revision": 1, "blob": blob})
		deadline = Time.get_ticks_msec() + 1500
		while (states.is_empty() or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var first: Dictionary = host.get_snapshot_bandwidth(id)
		check(states.size() == 1 and states.back().blob == blob and first.bytes == host.get_snapshot_traffic(id).bytes and first.interval_ms >= 250, "actual ENet payload charged at selected wire size")
		host.send_snapshot(id, {"revision": 2})
		host.send_snapshot(id, {"revision": 3})
		client.submit({"op": "bandwidth_fixture"})
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or commands.is_empty() or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var final_stats: Dictionary = host.get_snapshot_bandwidth(id)
		check(states.size() == 2 and states.back().revision == 3 and commands.size() == 1, "byte pacing coalesces newest state while reliable commands remain independent")
		check(final_stats.bytes == host.get_snapshot_traffic(id).bytes and final_stats.packets == 2 and final_stats.interval_ms == 0, "small live update releases byte pacing and accounting remains exact")
		print("BANDWIDTH_PACING ", JSON.stringify({"large_wire_bytes": first.last_wire_bytes, "large_interval_ms": first.interval_ms, "small_wire_bytes": final_stats.last_wire_bytes, "small_interval_ms": final_stats.interval_ms}))
	client.queue_free()
	host.queue_free()
	await process_frame

func host_bandwidth_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	root.add_child(host)
	if not host.has_method("get_host_snapshot_bandwidth"):
		check(false, "shared snapshot bandwidth budget exists")
		host.queue_free()
		await process_frame
		return
	var now := Time.get_ticks_msec()
	for id in range(21, 28):
		host.peers[id] = str(id)
		host._queue_snapshot(id, {"owner": id})
		host._snapshot_queue_since[id] = now
	host._record_snapshot_bandwidth(21, 32768, now - 2000)
	host._record_snapshot_bandwidth(22, 1024, now - 2000)
	host._host_wire_refill_ms = now
	host._host_wire_credit = 4096.0
	host._host_snapshot_count = 0
	host._host_snapshot_usec = 0
	check(host._choose_queued_snapshot(now) == 22, "unprotected large estimate yields to affordable recipient")
	host._snapshot_queue_bypasses[21] = 2
	check(host._choose_queued_snapshot(now) == 0, "protected oldest recipient reserves shared credit")
	check(host._choose_queued_snapshot(now + 74) == 21, "refill restores protected recipient eligibility")
	host._charge_host_wire(65536, now + 74)
	check(host._host_wire_credit < 0.0 and not host._host_wire_admits(22, now + 74), "unexpected large packet incurs shared debt and blocks further sends")
	var debt: float = host._host_wire_credit
	host._refill_host_wire(now)
	check(host._host_wire_credit == debt, "backward timestamps cannot mint credit")
	host._refill_host_wire(now + 10000)
	check(host._host_wire_credit == host.HOST_WIRE_BURST and host._host_wire_packets == 1 and host._host_wire_bytes == 65536, "idle refill is capped and actual bytes counted")
	host._snapshot_queue_bypasses[21] = 0
	host._snapshot_repairs[27] = true
	for id in range(21, 28):
		host._snapshot_queue_since[id] = now + 10000
	check(host._choose_queued_snapshot(now + 10000) == 27, "repair receives protected priority within shared budget")
	host._host_wire_credit = -1.0
	check(host._choose_queued_snapshot(now + 10000) == 0, "repair cannot bypass shared debt")
	host._disconnected(27)
	check(not host._snapshot_repairs.has(27) and host._host_wire_bytes == 65536, "disconnect clears repair priority without refunding transmitted bytes")
	host._teardown()
	check(host._host_wire_credit == host.HOST_WIRE_BURST and host._host_wire_bytes == 0 and host._host_wire_packets == 0 and host._snapshot_repairs.is_empty(), "session teardown resets shared budget")
	var clients: Array = [script.new(), script.new()]
	for client in clients:
		root.add_child(client)
	var port := 45000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "shared-wire", "127.0.0.1") == OK and clients[0].join("127.0.0.1", port, "shared-wire") == OK and clients[1].join("127.0.0.1", port, "shared-wire") == OK, "shared bandwidth fixture opens real ENet connections")
	var deadline := Time.get_ticks_msec() + 2500
	while host.peers.size() != 3 and Time.get_ticks_msec() < deadline:
		await process_frame
	check(host.peers.size() == 3, "both bandwidth fixture recipients authenticate")
	if host.peers.size() == 3:
		var first: int = clients[0]._enet.get_unique_id()
		var second: int = clients[1]._enet.get_unique_id()
		var states: Dictionary = {first: [], second: []}
		clients[0].snapshot_received.connect(func(value): states[first].append(value.duplicate(true)))
		clients[1].snapshot_received.connect(func(value): states[second].append(value.duplicate(true)))
		var commands: Array = []
		host.command_received.connect(func(id, value): commands.append([id, value]))
		host.set_process(false)
		host._host_frame_ms = 16.0
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var random := RandomNumberGenerator.new()
		random.seed = 16035
		var blob := PackedByteArray()
		blob.resize(49152)
		for i in range(blob.size()):
			blob[i] = random.randi_range(0, 255)
		host._host_wire_credit = 1024.0
		host._host_wire_refill_ms = Time.get_ticks_msec()
		host.send_snapshot(first, {"owner": first, "blob": blob})
		check(host._host_wire_credit < 0.0 and host._host_wire_packets == 1, "actual large live packet debits shared credit")
		host.send_snapshot(second, {"owner": second, "revision": 1})
		host.send_snapshot(second, {"owner": second, "revision": 2})
		check(host._snapshot_pending.get(second, {}).get("revision") == 2 and not host._snapshot_inflight.has(second), "shared debt coalesces another recipient without dropping newest state")
		clients[1].submit({"op": "shared_wire_fixture"})
		host.set_process(true)
		deadline = Time.get_ticks_msec() + 2000
		while (states[first].is_empty() or states[second].is_empty() or commands.is_empty() or not host._snapshot_inflight.is_empty()) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states[first].size() == 1 and states[first][0].blob == blob and states[second].size() == 1 and states[second][0].revision == 2 and commands.size() == 1 and commands[0][0] == second, "refill delivers exact private snapshots and independent commands")
		var total: Dictionary = host.get_host_snapshot_bandwidth()
		check(total.packets == 2 and total.bytes == host.get_snapshot_bandwidth(first).bytes + host.get_snapshot_bandwidth(second).bytes, "global actual byte accounting equals recipient totals")
		print("HOST_WIRE_BUDGET ", JSON.stringify({"packets": total.packets, "bytes": total.bytes, "target": total.target_bytes_per_second, "burst": total.burst_bytes}))
	for client in clients:
		client.queue_free()
	host.queue_free()
	await process_frame

func adaptive_host_bandwidth_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_adapt_host_wire"):
		check(false, "adaptive shared bandwidth policy exists")
		host.queue_free()
		await process_frame
		return
	var now := Time.get_ticks_msec()
	var ids := [21, 22, 23, 24, 25, 26, 27]
	for id in ids:
		host.peers[id] = str(id)
		host._record_quality(id, 350.0, 5.0, 0.0, true, 0)
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 393216 and host._host_wire_policy.pressured == 0, "high RTT alone cannot cut shared capacity")
	host._record_quality(21, 30.0, 5.0, 10.0, true, 0)
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 393216 and host._host_wire_policy.severe == 1, "one bad guest cannot throttle six others globally")
	for id in [21, 22, 23, 24]:
		host._record_quality(id, 30.0, 5.0, 4.0, true, 0)
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 393216 and host._host_wire_bad_samples == 1, "moderate majority pressure requires confirmation")
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 294912, "sustained moderate majority cuts rate by one quarter")
	for id in [21, 22, 23, 24]:
		host._quality[id]["snapshot_ack_ms"] = 500
		host._quality[id]["snapshot_ack_at"] = now
		host._record_quality(id, 30.0, 5.0, 0.0, true, 0)
	host._host_wire_credit = -1000.0
	host._host_wire_refill_ms = now
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 147456 and host._host_wire_credit == -1000.0, "fresh excess ACK delay halves rate without forgiving debt")
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 98304, "repeated severe pressure respects rate floor")
	host._refill_host_wire(now + 100)
	check(is_equal_approx(host._host_wire_credit, -1000.0 + 9830.4), "refill uses reduced rate prospectively")
	now += 2500
	for id in ids:
		host._record_quality(id, 30.0, 5.0, 0.0, true, 0)
	for i in range(3):
		host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 98304 and host._host_wire_policy.pressured == 0, "expired ACK delay does not block recovery but three samples are insufficient")
	host._adapt_host_wire(now, [21, 22, 23])
	check(host._host_wire_healthy_samples == 0 and host._host_wire_target == 98304, "missing observations cannot authorize recovery")
	for i in range(4):
		host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 147456, "four healthy samples restore rate additively")
	for id in [21, 22, 23, 24]:
		host._snapshot_sent_at[id] = now - 1500
	host._adapt_host_wire(now, ids)
	check(host._host_wire_target == 98304 and host._host_wire_policy.severe == 4, "majority snapshot stalls trigger immediate backoff")
	host._snapshot_sent_at.clear()
	for id in [23, 24, 25, 26, 27]:
		host._disconnected(id)
	for i in range(24):
		host._adapt_host_wire(now, [21, 22])
	check(host._host_wire_target == 262144 and host._host_wire_policy.ceiling == 262144, "two guests recover only to their combined ceiling")
	host._disconnected(22)
	host._adapt_host_wire(now, [21])
	check(host._host_wire_target == 131072, "one remaining guest reduces ceiling without resetting credit")
	var stats: Dictionary = host.get_host_snapshot_bandwidth()
	stats.target_bytes_per_second = 0
	check(host.get_host_snapshot_bandwidth().target_bytes_per_second == 131072, "adaptive telemetry is detached")
	host._teardown()
	check(host._host_wire_target == 393216 and host._host_wire_healthy_samples == 0 and host._host_wire_bad_samples == 0, "teardown resets adaptive policy")
	print("HOST_WIRE_ADAPTIVE ", JSON.stringify({"initial_kib": 384, "moderate_kib": 288, "severe_kib": 144, "floor_kib": 96, "recovery_kib": 144, "two_guest_ceiling_kib": 256, "one_guest_ceiling_kib": 128}))
	host.queue_free()
	await process_frame

func weighted_bandwidth_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_allocate_host_wire"):
		check(false, "weighted active snapshot allocation exists")
		host.queue_free()
		await process_frame
		return
	var now := Time.get_ticks_msec()
	for id in range(21, 28):
		host.peers[id] = str(id)
		host._queue_snapshot(id, {"owner": id})
	host._allocate_host_wire(now)
	var equal: Dictionary = host.get_host_snapshot_bandwidth()
	var total := 0
	for share in equal.shares.values():
		total += int(share)
	check(equal.shares.size() == 7 and total == 393216 and equal.shares[21] == 56174 and equal.shares[27] == 56173, "seven healthy guests split shared budget deterministically")
	for id in [24, 25]:
		host._record_quality(id, 160.0, 5.0, 0.0, true, 0)
	for id in [26, 27]:
		host._record_quality(id, 350.0, 5.0, 0.0, true, 0)
	host._allocate_host_wire(now)
	var weighted: Dictionary = host.get_host_snapshot_bandwidth()
	total = 0
	for share in weighted.shares.values():
		total += int(share)
	check(total == 393216 and weighted.shares[21] >= 2 * weighted.shares[24] - 1 and weighted.shares[24] >= 2 * weighted.shares[26] - 1 and weighted.shares[26] > 0, "quality weights distribute contested budget with nonzero shares")
	for id in [24, 25, 27]:
		host._snapshot_pending.erase(id)
	host._allocate_host_wire(now)
	var capped: Dictionary = host.get_host_snapshot_bandwidth()
	check(capped.shares.size() == 4 and capped.shares[26] == 24576 and capped.shares[21] == 122880 and capped.shares[22] == 122880 and capped.shares[23] == 122880, "capped poor link releases unused share to healthy active links")
	host._record_snapshot_bandwidth(21, 32768, now)
	host._allocate_host_wire(now)
	check(host._snapshot_next_send[21] == now + 267 and host.get_snapshot_bandwidth(21).target_bytes_per_second == 122880, "weighted allocation reprices existing recipient deadline")
	host._snapshot_pending.erase(21)
	host._allocate_host_wire(now + 1000)
	check(host._host_wire_shares.has(21), "recent sender retains share between publications")
	host._allocate_host_wire(now + 2001)
	check(not host._host_wire_shares.has(21) and host._host_wire_shares[22] == 131072 and host._host_wire_shares[23] == 131072, "idle sender releases allocation and peers reclaim spare capacity")
	host._snapshot_inflight[21] = 1
	host._allocate_host_wire(now + 2001)
	check(host._host_wire_shares.has(21), "unacknowledged recipient remains represented")
	host._snapshot_next_send.erase(21)
	host._allocate_host_wire(now + 2001)
	check(not host._snapshot_next_send.has(21), "redistribution never reinstates a cleared repair deadline")
	host._host_wire_target = 98304
	host._allocate_host_wire(now + 2001)
	var reduced: Dictionary = host.get_host_snapshot_bandwidth()
	total = 0
	for share in reduced.shares.values():
		total += int(share)
	check(total == 98304 and reduced.shares[26] > 0 and reduced.shares[21] < capped.shares[21], "allocation follows reduced global target without starving poor link")
	reduced.shares[21] = -1
	check(host.get_host_snapshot_bandwidth().shares[21] > 0, "share telemetry is detached")
	host._disconnected(26)
	check(not host._host_wire_shares.has(26), "disconnect removes departing share")
	host._teardown()
	check(host.get_host_snapshot_bandwidth().shares.is_empty() and host.get_host_snapshot_bandwidth().unassigned_bytes_per_second == 393216, "teardown releases all shares")
	print("WEIGHTED_WIRE ", JSON.stringify({"equal": equal.shares, "weighted": weighted.shares, "redistributed": capped.shares, "reduced": host.HOST_WIRE_MIN_TARGET}))
	host.queue_free()
	await process_frame

func demand_bandwidth_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_snapshot_demand_target"):
		check(false, "offered snapshot demand estimation exists")
		host.queue_free()
		await process_frame
		return
	var now := Time.get_ticks_msec()
	for id in range(21, 28):
		host.peers[id] = str(id)
		host._queue_snapshot(id, {"owner": id})
		for sample in range(2):
			host._record_snapshot_bandwidth(id, 256 if id < 24 else 32768, now)
	host._allocate_host_wire(now)
	var initial: Dictionary = host.get_host_snapshot_bandwidth()
	check(initial.shares[21] == 56174 and initial.shares[27] == 56173, "unmeasured demand retains original weighted allocation")
	for id in range(21, 28):
		host._record_snapshot_bandwidth(id, 256 if id < 24 else 32768, now)
	host._allocate_host_wire(now)
	var learned: Dictionary = host.get_host_snapshot_bandwidth()
	var sum := 0
	for rate in learned.shares.values():
		sum += int(rate)
	check(sum == 393216 and learned.shares[21] == 4096 and learned.shares[24] == 95232 and learned.shares[27] == 95232, "small active streams release capacity to four demanding recipients")
	check(host._snapshot_interval(21) == 0 and host._snapshot_interval(24) == 345, "learned shares preserve small cadence and reprice large packets")
	check(host._snapshot_demand_target(24, now) == 131072, "demand is estimated from nominal cadence rather than throttled throughput")
	host._record_snapshot_bandwidth(21, 32768, now + 150)
	host._allocate_host_wire(now + 150)
	check(host._snapshot_demand_target(21, now + 150) == 131072 and host._host_wire_shares[21] > 4096, "large new packet raises demand immediately at next allocation")
	host._record_snapshot_bandwidth(21, 256, now + 300)
	check(host._snapshot_demand_target(21, now + 300) == 131072 and host.get_snapshot_bandwidth(21).demand_packet_bytes > 24000.0, "single small packet cannot collapse learned demand")
	for i in range(24):
		host._record_snapshot_bandwidth(21, 256, now + 450 + i * 50)
	check(host._snapshot_demand_target(21, now + 1600) == 4096, "sustained small packets gradually release capacity")
	host._snapshot_repairs[21] = true
	check(host._snapshot_demand_target(21, now + 1600) == 131072, "repair demand bypasses small learned cap")
	host._snapshot_repairs.erase(21)
	host._snapshot_next_send.erase(21)
	host._allocate_host_wire(now + 1600)
	check(not host._snapshot_next_send.has(21), "demand allocation preserves cleared repair deadline")
	host._record_snapshot_bandwidth(21, 256, now + 5000)
	check(host.get_snapshot_bandwidth(21).demand_samples == 1 and host._snapshot_demand_target(21, now + 5000) == 131072, "returning recipient relearns demand after idle period")
	host._record_quality(22, 350.0, 5.0, 0.0, true, 0)
	check(host._snapshot_demand_target(22, now + 5000) == 24576, "stale demand respects poor link quality ceiling")
	print("DEMAND_WIRE ", JSON.stringify({"small_before": initial.shares[21], "small_after": learned.shares[21], "large_before": initial.shares[24], "large_after": learned.shares[24], "total": sum}))
	host._teardown()
	check(host.get_snapshot_bandwidth(21).is_empty() and host.get_host_snapshot_bandwidth().shares.is_empty(), "session cleanup clears learned demand")
	host.queue_free()
	await process_frame

func critical_snapshot_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_critical_snapshot"):
		check(false, "critical snapshot classification exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "magazine": 4, "status": "active", "ended": false, "session": {"base": {"state": {"health": 100.0, "inventory": {"ammo": 4}, "hunger": 1.0}}, "campaign": {"permadead": false}}, "infected": [{"id": "near", "position": Vector3(5, 0, 0), "health": 10.0, "attack_pending": false, "attack_time": 1.0}, {"id": "far", "position": Vector3(80, 0, 0), "health": 10.0}], "survivors": [{"identity": "friend", "position": Vector3(3, 0, 0), "health": 100.0, "status": "active"}]}
	var after := before.duplicate(true)
	after.infected[0].position.x += 0.5
	after.infected[0].attack_time = 0.9
	after.infected[1].health = 0
	after.session.base.state.hunger = 2.0
	after.session.base.state.health = 99.9
	check(not host._critical_snapshot(before, after), "movement countdown distant damage and minor survival drift remain ordinary")
	after.infected[0].attack_pending = true
	check(host._critical_snapshot(before, after), "nearby attack transition is critical")
	after = before.duplicate(true)
	after.infected[0].attack_time = 0.0
	check(host._critical_snapshot(before, after), "combat timer edge is critical")
	after = before.duplicate(true)
	after.survivors[0].health = 90.0
	check(host._critical_snapshot(before, after), "nearby survivor damage is critical")
	after = before.duplicate(true)
	after.session.base.state.health = 95.0
	check(host._critical_snapshot(before, after), "recipient significant health loss is critical")
	after = before.duplicate(true)
	after.session.base.state.inventory.ammo = 3
	check(host._critical_snapshot(before, after), "recipient inventory interaction is critical")
	after = before.duplicate(true)
	after.session.campaign.permadead = true
	check(host._critical_snapshot(before, after), "permanent death is critical")
	after = before.duplicate(true)
	after.infected.reverse()
	after.infected.append({"id": "new", "position": Vector3.ZERO, "health": 0})
	check(not host._critical_snapshot(before, after), "reordering and visibility membership alone are not critical")
	var now := Time.get_ticks_msec() + 2000
	for id in [21, 22]:
		host.peers[id] = str(id)
		host._snapshot_baseline[id] = before
		host._record_snapshot_bandwidth(id, 32768, now - 150)
		host._snapshot_next_send[id] = now + 1000
		host._queue_snapshot(id, before.duplicate(true))
		host._snapshot_queue_since[id] = now
	after = before.duplicate(true)
	after.magazine = 3
	host._queue_snapshot(22, after)
	check(host.get_peer_snapshot_schedule(22).critical and host._snapshot_eligible(22, now) and not host._snapshot_eligible(21, now), "critical state can advance byte pacing after nominal cadence")
	host._snapshot_inflight[22] = 1
	check(not host._snapshot_eligible(22, now), "critical state cannot bypass outstanding ACK")
	host._snapshot_inflight.erase(22)
	host._snapshot_next_send[21] = now
	host._host_wire_credit = 65536
	host._host_wire_refill_ms = now
	check(host._choose_queued_snapshot(now) == 22, "critical eligible snapshot outranks ordinary unprotected work")
	host._snapshot_queue_bypasses[21] = 2
	check(host._choose_queued_snapshot(now) == 21, "protected waiting recipient still precedes critical work")
	host._snapshot_queue_bypasses[21] = 0
	host._host_wire_credit = -1
	check(host._choose_queued_snapshot(now) == 0, "critical priority cannot bypass global byte debt")
	host._record_snapshot_dispatch(22, now)
	host._snapshot_pending.erase(22)
	host._queue_snapshot(22, after)
	check(not host._snapshot_eligible(22, now + 100), "early dispatch consumes bounded one-second boost")
	host._snapshot_sent_state[22] = after
	host._queue_snapshot(22, after.duplicate(true))
	check(not host.get_peer_snapshot_schedule(22).critical, "coalescing compares against in-flight state instead of repeating old critical change")
	host._snapshot_sent_state.erase(22)
	host._queue_snapshot(22, before.duplicate(true))
	check(not host.get_peer_snapshot_schedule(22).critical, "superseded critical change clears priority")
	host._queue_snapshot(22, after)
	host._snapshot_critical_boost_at.erase(22)
	host._record_quality(22, 350.0, 5.0, 0.0, true, 0)
	check(not host._snapshot_due(22, now) and host._snapshot_due(22, now + 350), "critical advance preserves poor link minimum cadence")
	host._disconnected(22)
	check(not host._snapshot_queue_critical.has(22) and not host._snapshot_critical_boost_at.has(22), "disconnect clears critical scheduling state")
	host._teardown()
	check(host._snapshot_queue_critical.is_empty() and host._snapshot_critical_boost_at.is_empty(), "teardown clears critical priority")
	host.queue_free()
	await process_frame

func finish_critical_fixture(host, id: int) -> void:
	if not host.has_method("get_critical_scan_budget"):
		return
	for frame in range(64):
		if not host._snapshot_critical_deferred.has(id):
			break
		host._critical_frame = -1
		host._drain_critical_scans()

func critical_index_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("get_snapshot_critical_stats"):
		check(false, "critical lookup cache telemetry exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(80, 0, i * 0.1), "health": 10.0, "attack_pending": false})
	host.peers[21] = "21"
	host.peers[22] = "22"
	host._snapshot_baseline[21] = before
	var current := before.duplicate(true)
	host._queue_snapshot(21, current)
	finish_critical_fixture(host, 21)
	var distant: Dictionary = host.get_snapshot_critical_stats()
	check(distant.index_builds == 0 and distant.indexed_rows == 0 and not host.get_peer_snapshot_schedule(21).critical, "distant horde requires no baseline index")
	current.infected[0].position = Vector3(5, 0, 0)
	for i in range(10):
		# Isolate cache reuse from the separate per-frame admission policy.
		if host.has_method("get_critical_scan_budget"):
			host._critical_frame = -1
		host._queue_snapshot(21, current.duplicate(true))
		finish_critical_fixture(host, 21)
	var repeated: Dictionary = host.get_snapshot_critical_stats()
	check(repeated.index_builds == 1 and repeated.indexed_rows == 512 and repeated.index_hits == 9, "ten coalesced large snapshots reuse one baseline lookup")
	check(not host.get_peer_snapshot_schedule(21).critical, "moving into range is not itself a critical event")
	current.infected[0].health = 5.0
	if host.has_method("get_critical_scan_budget"):
		host._critical_frame = -1
	host._queue_snapshot(21, current.duplicate(true))
	finish_critical_fixture(host, 21)
	check(host.get_peer_snapshot_schedule(21).critical, "cached lookup detects new nearby damage")
	host._snapshot_baseline[22] = before.duplicate(true)
	host._snapshot_baseline[22].infected[0].health = 5.0
	if host.has_method("get_critical_scan_budget"):
		host._critical_frame = -1
	host._queue_snapshot(22, current.duplicate(true))
	finish_critical_fixture(host, 22)
	check(not host.get_peer_snapshot_schedule(22).critical and host.get_peer_snapshot_schedule(21).critical, "recipient lookup caches remain isolated")
	host._snapshot_sent_state[21] = current.duplicate(true)
	host._snapshot_inflight[21] = 123
	if host.has_method("get_critical_scan_budget"):
		host._critical_frame = -1
	host._queue_snapshot(21, current.duplicate(true))
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "new in-flight reference invalidates cached baseline")
	var sent_stats: Dictionary = host.get_snapshot_critical_stats()
	host._ack_snapshot(21, 123)
	if host.has_method("get_critical_scan_budget"):
		host._critical_frame = -1
	host._queue_snapshot(21, current.duplicate(true))
	finish_critical_fixture(host, 21)
	var ack_stats: Dictionary = host.get_snapshot_critical_stats()
	if host.get_critical_scan_budget().has("ack_pause_observations"):
		check(ack_stats.index_builds == sent_stats.index_builds + 1 and ack_stats.index_hits == sent_stats.index_hits, "ACK enables first lookup for parked immutable baseline")
		host._critical_frame = -1
		host._queue_snapshot(21, current.duplicate(true))
		finish_critical_fixture(host, 21)
		check(host.get_snapshot_critical_stats().index_builds == ack_stats.index_builds and host.get_snapshot_critical_stats().index_hits == ack_stats.index_hits + 1, "acknowledged immutable baseline retains lookup")
	else:
		check(ack_stats.index_builds == sent_stats.index_builds and ack_stats.index_hits == sent_stats.index_hits + 1, "ACK retains lookup for same immutable baseline")
	var malformed := before.duplicate(true)
	malformed.infected[1].id = malformed.infected[0].id
	host._snapshot_baseline[21] = malformed
	if host.has_method("get_critical_scan_budget"):
		host._critical_frame = -1
	host._queue_snapshot(21, current.duplicate(true))
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "duplicate baseline IDs remain rejected")
	var bad_stats: Dictionary = host.get_snapshot_critical_stats()
	if host.has_method("get_critical_scan_budget"):
		host._critical_frame = -1
	host._queue_snapshot(21, current.duplicate(true))
	finish_critical_fixture(host, 21)
	check(host.get_snapshot_critical_stats().index_builds == bad_stats.index_builds, "invalid index is cached without repeated validation")
	var oversized := before.duplicate(true)
	oversized.infected.append({"id": "overflow", "position": Vector3.ZERO, "health": 10.0})
	host._snapshot_baseline[21] = oversized
	host._queue_snapshot(21, current.duplicate(true))
	check(host.get_snapshot_critical_stats().index_builds == bad_stats.index_builds and not host.get_peer_snapshot_schedule(21).critical, "oversized baseline remains outside scan budget")
	var telemetry: Dictionary = host.get_snapshot_critical_stats()
	telemetry.index_builds = -1
	check(host.get_snapshot_critical_stats().index_builds >= 0, "critical telemetry is detached")
	host._disconnected(21)
	check(not host._snapshot_critical_indexes.has(21) and host._snapshot_critical_indexes.has(22), "disconnect releases only departing recipient lookup")
	print("CRITICAL_INDEX ", JSON.stringify({"old_rows": 512 * 10, "new_rows": repeated.indexed_rows, "hits": repeated.index_hits, "distant_rows": distant.indexed_rows}))
	host._teardown()
	check(host._snapshot_critical_indexes.is_empty() and host.get_snapshot_critical_stats().index_builds == 0, "teardown releases cached states and resets counters")
	host.queue_free()
	await process_frame

func critical_budget_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("get_critical_scan_budget"):
		check(false, "adaptive critical scan budget exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "magazine": 4, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	host._host_frame_ms = 35.0
	for id in range(21, 28):
		host.peers[id] = str(id)
		host._snapshot_baseline[id] = before.duplicate(true)
		host._queue_snapshot(id, before.duplicate(true))
	var initial: Dictionary = host.get_critical_scan_budget()
	check(initial.limit == 2048 and initial.rows <= 2048 and initial.rows > 0 and initial.scans <= 2 and initial.deferred >= 5, "slow frame bounds seven large recipient scans")
	var latest := before.duplicate(true)
	latest.infected[511].health = 5.0
	var deferred_ticket: int = host._snapshot_critical_deferred[27]
	host._queue_snapshot(27, latest)
	check(host._snapshot_critical_deferred.get(27) == deferred_ticket, "coalesced deferred recipient keeps newest state and scan ticket")
	var first_ticket: int = host._snapshot_critical_deferred.get(21, 0)
	host._queue_snapshot(21, before.duplicate(true))
	check(int(host._snapshot_critical_deferred.get(21, 0)) == first_ticket if first_ticket > 0 else int(host._snapshot_critical_deferred.get(21, 0)) > deferred_ticket, "replacement preserves waiting ticket or rejoins behind waiting scans")
	var personal := before.duplicate(true)
	personal.magazine = 3
	host._queue_snapshot(26, personal)
	check(host.get_peer_snapshot_schedule(26).critical and not host._snapshot_critical_deferred.has(26), "personal critical change bypasses exhausted entity budget")
	var last_ticket: int = host._snapshot_queue_order[27]
	check(last_ticket > int(host._snapshot_queue_order[23]), "deferred coalescing preserves original publication ticket")
	var frames := 0
	var bounded := true
	while not host._snapshot_critical_deferred.is_empty() and frames < 128:
		await process_frame
		host._drain_critical_scans()
		var budget: Dictionary = host.get_critical_scan_budget()
		bounded = bounded and budget.rows <= budget.limit
		frames += 1
	check(bounded, "deferred classification respects row limit on every next frame")
	check(host._snapshot_critical_deferred.is_empty() and host.get_peer_snapshot_schedule(27).critical, "deferred latest nearby damage is detected without starvation")
	host._host_frame_ms = 16.0
	check(host.get_critical_scan_budget().limit == 4096, "healthy host restores larger classification budget")
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = 4096
	host._queue_snapshot(21, latest.duplicate(true))
	check(host._snapshot_critical_deferred.has(21) and not host.get_peer_snapshot_schedule(21).critical, "unclassified replacement does not inherit obsolete priority")
	host._snapshot_next_send[21] = 0
	check(host._snapshot_eligible(21, Time.get_ticks_msec()), "ordinary dispatch never waits for optional classification")
	host._record_snapshot_dispatch(21, Time.get_ticks_msec())
	host._snapshot_pending.erase(21)
	check(not host._snapshot_critical_deferred.has(21), "dispatch clears obsolete deferred classification")
	host._queue_snapshot(22, latest.duplicate(true))
	host._disconnected(22)
	check(not host._snapshot_critical_deferred.has(22), "disconnect clears deferred classification")
	print("CRITICAL_BUDGET ", JSON.stringify({"first_rows": initial.rows, "first_scans": initial.scans, "first_deferred": initial.deferred, "drain_frames": frames}))
	host._teardown()
	check(host.get_critical_scan_budget().deferred == 0 and host.get_critical_scan_budget().deferred_publications == 0, "teardown resets classification budget")
	host.queue_free()
	await process_frame

func critical_slice_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_critical_step"):
		check(false, "incremental critical scan exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "magazine": 4, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	var cache := {}
	var job: Dictionary = host._new_critical_job(before, after)
	var sample_cost := 8 if host.get_snapshot_critical_stats().has("spatial_samples") else 0
	var visits: int = host._critical_step(job, cache, 64)
	check(visits == 64 and job.indexing and not job.done and cache.infected.cursor == 63 - sample_cost, "first slice pauses during index construction")
	var slices := 1
	var bounded := true
	while not job.done and slices < 64:
		var count: int = host._critical_step(job, cache, 64)
		bounded = bounded and count <= 64
		visits += count
		slices += 1
	check(bounded and job.done and job.critical, "sliced scan finds damage at final record")
	check(visits == 1025 + sample_cost and host.get_snapshot_critical_stats().indexed_rows == 512, "index and scan resume without revisiting completed rows")
	var second: Dictionary = host._new_critical_job(before, before)
	var second_visits := 0
	while not second.done:
		second_visits += host._critical_step(second, cache, 64)
	check(not second.critical and second_visits == 512 + sample_cost and host.get_snapshot_critical_stats().index_builds == 1, "completed immutable index is reused across scans")
	var broken := before.duplicate(true)
	broken.infected[511].id = broken.infected[0].id
	var invalid: Dictionary = host._new_critical_job(broken, after)
	var broken_cache := {}
	while not invalid.done:
		host._critical_step(invalid, broken_cache, 64)
	check(not invalid.critical and broken_cache.infected.complete and broken_cache.infected.records.is_empty(), "late duplicate invalidates whole partial index")
	host.peers[21] = "21"
	host._snapshot_baseline[21] = before
	host._host_frame_ms = 35.0
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._queue_snapshot(21, after)
	var partial: Dictionary = host._snapshot_critical_indexes[21].infected
	check(host._snapshot_critical_jobs.has(21) and partial.cursor == 63 - sample_cost and not partial.complete, "production scheduler pauses a partial job at row budget")
	var original_ticket: int = host._snapshot_critical_deferred[21]
	var latest := before.duplicate(true)
	host._queue_snapshot(21, latest)
	check(not host._snapshot_critical_jobs.has(21) and host._snapshot_critical_deferred[21] == original_ticket and partial.cursor == 63 - sample_cost, "replacement discards obsolete scan cursor but preserves partial baseline index")
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical and partial.complete and partial.cursor == 512, "replacement finishes shared index without stale damage priority")
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._queue_snapshot(21, after)
	check(host._snapshot_critical_jobs.has(21) and int(host._snapshot_critical_jobs[21].cursor) == 64 - (0 if host.get_snapshot_critical_stats().has("strategy_reuses") else sample_cost), "cached index allows current scan to pause independently")
	await process_frame
	host._drain_critical_scans()
	check(host.get_critical_scan_budget().resumes >= 1, "scheduler resumes partial job in a later frame")
	finish_critical_fixture(host, 21)
	check(host.get_peer_snapshot_schedule(21).critical and not host._snapshot_critical_jobs.has(21), "resumed scan publishes correct critical classification")
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._queue_snapshot(21, after)
	host._snapshot_baseline[21] = after.duplicate(true)
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "changed baseline restarts stale job against new state")
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._queue_snapshot(21, latest)
	host._disconnected(21)
	check(host._snapshot_critical_jobs.is_empty() and host._snapshot_critical_indexes.is_empty(), "disconnect removes partial job and index")
	print("CRITICAL_SLICES ", JSON.stringify({"visits": visits, "slices": slices, "slice_limit": 64, "cached_visits": second_visits}))
	host._teardown()
	check(host.get_critical_scan_budget().resumes == 0 and host.get_critical_scan_budget().partial_jobs == 0, "teardown clears incremental telemetry")
	host.queue_free()
	await process_frame

func critical_near_first_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.get_snapshot_critical_stats().has("medium_deferred"):
		check(false, "near-first classification exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0, "active": true, "attack_pending": false, "attack_time": 1.0, "stun_time": 0.0, "knockdown_time": 0.0})
	before.infected[511].position = Vector3(5, 0, 0)
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	var cache := {}
	var job: Dictionary = host._new_critical_job(before, after)
	var visits := 0
	while not job.done:
		visits += host._critical_step(job, cache, 64)
	var stats: Dictionary = host.get_snapshot_critical_stats()
	var priority_enabled: bool = stats.has("sample_priority_visits")
	check(job.critical and stats.actor_comparisons == 1 and stats.medium_deferred == (0 if priority_enabled else 511), "near tail damage is compared before 511 medium threats")
	check(visits == (521 if priority_enabled else 1025 + (8 if stats.has("spatial_samples") else 0)) and stats.indexed_rows == 512, "near-first respects complete baseline validation and bounded visits")
	var medium := before.duplicate(true)
	medium.infected[0].attack_pending = true
	var medium_job: Dictionary = host._new_critical_job(before, medium)
	while not medium_job.done:
		host._critical_step(medium_job, cache, 64)
	check(medium_job.critical and host.get_snapshot_critical_stats().actor_comparisons == 3, "medium threat is still classified after close actors")
	var stable := before.duplicate(true)
	for actor in stable.infected:
		actor.attack_time = 0.9
		actor.health = 9.5
	var ordinary: Dictionary = host._new_critical_job(before, stable)
	var stable_visits := 0
	while not ordinary.done:
		stable_visits += host._critical_step(ordinary, cache, 64)
	check(not ordinary.critical and stable_visits == 1023 + (8 if stats.has("spatial_samples") else 0), "ordinary medium candidates remain exact and bounded")
	var cases := [
		[{"health": 10.0}, {"health": 9.0}, true],
		[{"health": 0.2}, {"health": 0.0}, true],
		[{"health": 10.0}, {"health": 9.1}, false],
		[{"health": 10.0}, {"health": "unknown"}, false],
		[{"attack_time": 1.0}, {"attack_time": 0.9}, false],
		[{"attack_time": 1.0}, {"attack_time": 0.0}, true],
		[{}, {"attack_time": 1.0}, true],
		[{"attack_pending": false}, {}, false],
		[{"active": true}, {"active": false}, true],
		[{"stun_time": "bad"}, {"stun_time": 2.0}, false]
	]
	for item in cases:
		check(host._critical_actor_changed(item[0], item[1], "infected") == item[2], "fast comparison preserves prior field semantics")
	check(host._critical_actor_changed({"status": "active"}, {"status": "downed"}, "survivors"), "survivor status remains critical")
	print("CRITICAL_NEAR ", JSON.stringify({"old_comparisons": 512, "new_comparisons": stats.actor_comparisons, "deferred": stats.medium_deferred, "ordinary_visits": stable_visits}))
	host._teardown()
	check(host.get_snapshot_critical_stats().actor_comparisons == 0 and host.get_snapshot_critical_stats().medium_deferred == 0, "near-first counters reset")
	host.queue_free()
	await process_frame

func critical_spatial_strategy_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.get_snapshot_critical_stats().has("spatial_samples"):
		check(false, "adaptive spatial strategy exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	var cache := {}
	var ordinary: Dictionary = host._new_critical_job(before, before)
	var visits := 0
	while not ordinary.done:
		visits += host._critical_step(ordinary, cache, 64)
	var direct: Dictionary = host.get_snapshot_critical_stats()
	check(not ordinary.critical and direct.direct_scans == 1 and direct.medium_deferred == 0 and visits == 1033, "uniform medium horde uses single direct pass including initial index")
	var repeat: Dictionary = host._new_critical_job(before, before)
	var repeat_visits := 0
	while not repeat.done:
		repeat_visits += host._critical_step(repeat, cache, 64)
	check(repeat_visits == 520 and host.get_snapshot_critical_stats().index_builds == 1, "warm medium scan visits only 512 records plus eight samples")
	var damage := before.duplicate(true)
	damage.infected[511].health = 5.0
	check(host._critical_snapshot(before, damage, cache), "direct strategy detects medium damage at end")
	var hidden := before.duplicate(true)
	hidden.infected[1].position = Vector3(5, 0, 0)
	hidden.infected[1].health = 5.0
	check(host._critical_snapshot(before, hidden, cache), "unsampled near threat remains detectable on direct path")
	var mixed := before.duplicate(true)
	mixed.infected[511].position = Vector3(5, 0, 0)
	mixed.infected[511].health = 5.0
	var job: Dictionary = host._new_critical_job(before, mixed)
	var sampled: int = host._critical_step(job, cache, 3)
	check(sampled == 3 and job.sample_cursor == 3 and not job.strategy_ready, "spatial sampling itself respects partial row budget")
	var next: int = host._critical_step(job, cache, 5)
	check(next == 5 and job.strategy_ready and job.near_first and job.cursor == 0, "sampling resumes and selects near-first on mixed distribution")
	var old_stats: Dictionary = host.get_snapshot_critical_stats()
	while not job.done:
		host._critical_step(job, cache, 64)
	check(job.critical and host.get_snapshot_critical_stats().actor_comparisons - old_stats.actor_comparisons == 1, "mixed strategy preserves early near threat detection")
	var close := before.duplicate(true)
	for actor in close.infected:
		actor.position = Vector3(5, 0, 0)
	var close_job: Dictionary = host._new_critical_job(before, close)
	var close_visits := 0
	while not close_job.done:
		close_visits += host._critical_step(close_job, cache, 64)
	check(not close_job.critical and close_visits == 520, "uniform close horde avoids second pass")
	var distant := before.duplicate(true)
	for actor in distant.infected:
		actor.position = Vector3(80, 0, 0)
	var distant_cache := {}
	var far_job: Dictionary = host._new_critical_job(before, distant)
	while not far_job.done:
		host._critical_step(far_job, distant_cache, 64)
	check(not far_job.critical and distant_cache.is_empty(), "distant horde still avoids baseline index")
	var stats: Dictionary = host.get_snapshot_critical_stats()
	check(stats.spatial_samples == 8 * (stats.direct_scans + stats.near_first_scans), "every completed strategy charges all sample visits")
	print("CRITICAL_SPATIAL ", JSON.stringify({"v43_warm_uniform_visits": 1024, "v44_warm_uniform_visits": repeat_visits, "samples": 8, "direct_scans": stats.direct_scans, "near_first_scans": stats.near_first_scans}))
	host._teardown()
	check(host.get_snapshot_critical_stats().spatial_samples == 0 and host.get_snapshot_critical_stats().direct_scans == 0 and host.get_snapshot_critical_stats().near_first_scans == 0, "spatial counters reset")
	host.queue_free()
	await process_frame

func critical_strategy_reuse_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.get_snapshot_critical_stats().has("strategy_reuses"):
		check(false, "spatial strategy reuse exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(128):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	host.peers[21] = "21"
	host.peers[22] = "22"
	host._snapshot_baseline[21] = before
	host._snapshot_baseline[22] = before.duplicate(true)
	for i in range(4):
		host._critical_frame = -1
		host._queue_snapshot(21, before.duplicate(true))
		finish_critical_fixture(host, 21)
	var stats: Dictionary = host.get_snapshot_critical_stats()
	check(stats.spatial_samples == 8 and stats.strategy_reuses == 3 and stats.direct_scans == 4, "four stable publications need one spatial sample")
	check(host._snapshot_critical_strategy[21].remaining == 0, "reuse count is bounded")
	host._critical_frame = -1
	host._queue_snapshot(21, before.duplicate(true))
	finish_critical_fixture(host, 21)
	check(host.get_snapshot_critical_stats().spatial_samples == 16 and host._snapshot_critical_strategy[21].remaining == 3, "exhaustion refreshes spatial decision")
	var changed := before.duplicate(true)
	changed.infected[127].position = Vector3(5, 0, 0)
	changed.infected[127].health = 5.0
	host._critical_frame = -1
	host._queue_snapshot(21, changed)
	finish_critical_fixture(host, 21)
	check(host.get_peer_snapshot_schedule(21).critical and host.get_snapshot_critical_stats().spatial_samples == 16, "reused direct order still detects new near threat")
	host._critical_frame = -1
	host._queue_snapshot(21, before.duplicate(true))
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "cached order does not inherit critical result")
	var moved := before.duplicate(true)
	moved.position = Vector3(3, 0, 0)
	host._critical_frame = -1
	host._queue_snapshot(21, moved)
	finish_critical_fixture(host, 21)
	check(host.get_snapshot_critical_stats().spatial_samples == 24 and host._snapshot_critical_strategy[21].observer == moved.position, "observer displacement refreshes strategy")
	moved = moved.duplicate(true)
	moved.infected.pop_back()
	host._critical_frame = -1
	host._queue_snapshot(21, moved)
	finish_critical_fixture(host, 21)
	check(host.get_snapshot_critical_stats().spatial_samples == 32 and host._snapshot_critical_strategy[21].count == 127, "collection size change refreshes strategy")
	host._critical_frame = -1
	host._queue_snapshot(22, before.duplicate(true))
	finish_critical_fixture(host, 22)
	check(host.get_snapshot_critical_stats().spatial_samples == 40 and host._snapshot_critical_strategy[22].remaining == 3, "recipient strategy remains independent")
	host._critical_frame = -1
	host._queue_snapshot(21, {"position": Vector3.ZERO, "infected": []})
	check(not host._snapshot_critical_strategy.has(21), "small collection clears spatial hint")
	host._disconnected(22)
	check(not host._snapshot_critical_strategy.has(22), "disconnect removes spatial hint")
	print("CRITICAL_REUSE ", JSON.stringify({"v44_samples": 32, "v45_samples": stats.spatial_samples, "reused": stats.strategy_reuses}))
	host._teardown()
	check(host._snapshot_critical_strategy.is_empty() and host.get_snapshot_critical_stats().strategy_reuses == 0, "teardown resets spatial strategy")
	host.queue_free()
	await process_frame

func critical_rotation_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.get_critical_scan_budget().has("turns"):
		check(false, "rotating critical scan scheduler exists")
		host.queue_free()
		await process_frame
		return
	var large := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		large.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var small := {"position": Vector3.ZERO, "infected": [{"id": "small", "position": Vector3(5, 0, 0), "health": 10.0}]}
	host._host_frame_ms = 35.0
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit()
	for id in range(21, 28):
		host.peers[id] = str(id)
		var baseline := small if id == 27 else large
		host._snapshot_baseline[id] = baseline.duplicate(true)
		var after := baseline.duplicate(true)
		after.infected.back().health = 5.0
		host._queue_snapshot(id, after)
	check(host._snapshot_critical_deferred.size() == 7, "seven recipients start queued behind exhausted budget")
	var bounded := true
	var serviced := []
	for frame in range(7):
		await process_frame
		host._refresh_critical_budget()
		# One slice per large recipient; the small scan needs exactly
		# three visits, so its frame cannot also service the next turn.
		host._critical_rows = host._critical_row_limit() - (3 if frame == 6 else 64)
		host._drain_critical_scans()
		var budget: Dictionary = host.get_critical_scan_budget()
		bounded = bounded and budget.rows <= budget.limit
		serviced.append(budget.last_turn)
		if frame == 0:
			check(host._snapshot_critical_jobs.has(21) and host._snapshot_critical_jobs[21].indexing, "first large recipient pauses during baseline indexing")
			var ticket: int = host._snapshot_critical_deferred[21]
			host._queue_snapshot(21, large.duplicate(true))
			check(host._snapshot_critical_deferred[21] == ticket, "coalescing keeps the waiting scan ticket")
	check(bounded, "rotating scheduler respects per-frame row limit")
	check(serviced == [1, 2, 3, 4, 5, 6, 7], "all seven recipients receive a turn before the first repeats")
	check(host.get_peer_snapshot_schedule(27).critical and not host._snapshot_critical_deferred.has(27), "small critical scan finishes on its first turn")
	var retained: bool = host._snapshot_critical_deferred.size() == 6 and host._snapshot_critical_jobs.size() == 5 and not host._snapshot_critical_jobs.has(21)
	for id in range(21, 27):
		retained = retained and host._snapshot_critical_indexes.has(id) and host._snapshot_critical_indexes[id].infected.cursor > 0 and not host._snapshot_critical_indexes[id].infected.complete
	check(retained, "large scans retain independent partial indexes even when a coalesced cursor is discarded")
	var large_rows: int = host._snapshot_critical_indexes[21].infected.cursor
	await process_frame
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._drain_critical_scans()
	check(host.get_critical_scan_budget().last_turn == 1 and host._snapshot_critical_indexes[21].infected.cursor > large_rows, "rotation wraps to oldest surviving scan and resumes its index")
	host._disconnected(23)
	check(not host._snapshot_critical_jobs.has(23) and not host._snapshot_critical_deferred.has(23), "disconnect removes only departing partial job")
	for id in [21, 22, 24, 25, 26]:
		finish_critical_fixture(host, id)
	check(host._snapshot_critical_deferred.is_empty() and host._snapshot_critical_jobs.is_empty(), "all remaining rotating scans eventually complete")
	check(not host.get_peer_snapshot_schedule(21).critical and host.get_peer_snapshot_schedule(26).critical, "rotation preserves newest-state classifications")
	print("CRITICAL_ROTATION ", JSON.stringify({"small_turn": 7, "fifo_minimum_turn": 6 * 17 + 1, "service_order": serviced}))
	host._teardown()
	check(host.get_critical_scan_budget().turns == 0 and host.get_critical_scan_budget().last_turn == 0, "teardown resets rotation cursor")
	host.queue_free()
	await process_frame

func critical_adaptive_turn_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_critical_turn_plan"):
		check(false, "adaptive critical turn planner exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(160):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[159].health = 5.0
	var job: Dictionary = host._new_critical_job(before, after)
	var cache := {}
	var now := Time.get_ticks_msec() + 1000
	host.peers[21] = "21"
	host._snapshot_bandwidth[21] = {"sent_at": now - 100}
	host._snapshot_next_send[21] = now + 1000
	check(host._critical_remaining_rows(job, cache) == 489, "cold large scan conservatively includes sampling index and possible second pass")
	check(host._critical_turn_plan(21, job, cache, now) == "urgent", "imminent early-send opportunity receives urgent quantum")
	check(host._critical_turn_limit("short") == 1 and host._critical_turn_limit("normal") == 2 and host._critical_turn_limit("urgent") == 3, "adaptive quanta remain bounded to one two or three slices")
	host._snapshot_inflight[21] = 1
	check(host._critical_turn_plan(21, job, cache, now) == "normal", "pending ACK prevents urgency boost")
	host._snapshot_inflight.erase(21)
	host._snapshot_critical_boost_at[21] = now + 100
	check(host._critical_turn_plan(21, job, cache, now) == "normal", "critical cooldown prevents urgency boost")
	host._snapshot_critical_boost_at.erase(21)
	host._snapshot_next_send[21] = now
	check(host._critical_turn_plan(21, job, cache, now) == "normal", "already due normal publication does not need urgent classification")
	host._snapshot_next_send[21] = now + 40
	check(host._critical_turn_plan(21, job, cache, now) == "normal", "normal deadline before minimum cadence prevents urgency boost")
	host._snapshot_next_send[21] = now + 1000
	host._snapshot_bandwidth[21].sent_at = now
	check(host._critical_turn_plan(21, job, cache, now) == "normal", "early opportunity beyond 100 milliseconds remains normal")
	host._snapshot_bandwidth[21].sent_at = now - 100
	host._critical_step(job, cache, 64)
	check(host._critical_remaining_rows(job, cache) < 489, "partial index reduces remaining work estimate")
	while not job.done and not job.loaded:
		host._critical_step(job, cache, 64)
	while not job.done and int(job.cursor) < 110:
		host._critical_step(job, cache, 16)
	check(not job.done and host._critical_remaining_rows(job, cache) <= 64 and host._critical_turn_plan(21, job, cache, now) == "short", "small remaining tail finishes with short quantum")
	var tiny := {"position": Vector3.ZERO, "infected": [{"id": "a", "position": Vector3.ZERO, "health": 10.0}]}
	check(host._critical_remaining_rows(host._new_critical_job(tiny, tiny), {}) == 3, "small cold scan includes its index and first repeated visit")
	# Exercise the production scheduler with an imminent deadline and a
	# deterministic one-slice row budget; urgent work still cannot exceed it.
	host._snapshot_baseline[21] = before
	host._snapshot_bandwidth[21].sent_at = Time.get_ticks_msec() - 150
	host._snapshot_next_send[21] = Time.get_ticks_msec() + 1000
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._queue_snapshot(21, after)
	var budget: Dictionary = host.get_critical_scan_budget()
	check(budget.turn_modes.urgent == 1 and budget.rows == budget.limit and host._snapshot_critical_jobs.has(21), "urgent production turn obeys global row cap")
	var modes: Dictionary = budget.turn_modes
	modes.urgent = -1
	check(host.get_critical_scan_budget().turn_modes.urgent == 1, "adaptive telemetry is detached")
	finish_critical_fixture(host, 21)
	check(host.get_peer_snapshot_schedule(21).critical and host._snapshot_critical_jobs.is_empty(), "adaptive turns complete exact critical result")
	print("CRITICAL_TURNS ", JSON.stringify({"short_rows": 64, "normal_rows": 128, "urgent_rows": 192, "modes": host.get_critical_scan_budget().turn_modes}))
	host._teardown()
	check(host.get_critical_scan_budget().turn_modes == {"short": 0, "normal": 0, "urgent": 0}, "teardown resets adaptive turn telemetry")
	host.queue_free()
	await process_frame

func critical_estimate_cache_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_critical_cached_turn_rows"):
		check(false, "cached critical estimate exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	host.peers[21] = "21"
	host._snapshot_baseline[21] = before
	host._host_frame_ms = 35.0
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit()
	host._queue_snapshot(21, after)
	var checkpoints := []
	var visits := 0
	var turns := 0
	var bounded := true
	while host._snapshot_critical_deferred.has(21) and turns < 64:
		await process_frame
		host._refresh_critical_budget()
		host._critical_rows = host._critical_row_limit() - 64
		host._drain_critical_scans()
		var budget: Dictionary = host.get_critical_scan_budget()
		visits += budget.rows - (budget.limit - 64)
		turns += 1
		bounded = bounded and budget.rows <= budget.limit
		var job: Dictionary = host._snapshot_critical_jobs.get(21, {})
		if job.has("turn_remaining"):
			checkpoints.append([visits, int(job.turn_remaining)])
	for checkpoint in checkpoints:
		bounded = bounded and checkpoint[1] >= visits - checkpoint[0]
	check(bounded and not checkpoints.is_empty(), "cached remaining estimates bound actual future visits across slices")
	check(host.get_peer_snapshot_schedule(21).critical and visits == 1033, "cached planner preserves exact late damage classification")
	var stats: Dictionary = host.get_critical_scan_budget()
	check(stats.estimate_refreshes + stats.estimate_reuses == turns and stats.estimate_reuses > stats.estimate_refreshes, "large scan reuses estimates more often than recalculating")
	var refreshes: int = stats.estimate_refreshes
	var reuses: int = stats.estimate_reuses
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._queue_snapshot(21, before.duplicate(true))
	check(host.get_critical_scan_budget().estimate_refreshes == refreshes + 1, "replacement obtains fresh estimate")
	var old_job: Dictionary = host._snapshot_critical_jobs[21]
	host._snapshot_baseline[21] = after.duplicate(true)
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._drain_critical_scans()
	check(not is_same(old_job, host._snapshot_critical_jobs[21]) and host.get_critical_scan_budget().estimate_refreshes == refreshes + 2, "baseline change cannot reuse stale estimate")
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "replacement and baseline change preserve classification semantics")
	print("CRITICAL_ESTIMATE ", JSON.stringify({"turns": turns, "refreshes": refreshes, "reuses": reuses, "visits": visits}))
	host._teardown()
	check(host.get_critical_scan_budget().estimate_refreshes == 0 and host.get_critical_scan_budget().estimate_reuses == 0, "teardown resets estimate telemetry")
	host.queue_free()
	await process_frame

func critical_direct_dispatch_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var guest = script.new()
	root.add_child(host)
	root.add_child(guest)
	if not host.has_method("_critical_normal_only"):
		check(false, "sole normal dispatch optimization exists")
		host.queue_free()
		guest.queue_free()
		await process_frame
		return
	var port := 47000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "direct-fixture", "127.0.0.1") == OK and guest.join("127.0.0.1", port, "direct-fixture") == OK, "direct fixture opens ENet session")
	var deadline := Time.get_ticks_msec() + 2500
	while (not guest.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(guest.active and host.peers.size() == 2, "direct fixture authenticates")
	if guest.active and host.peers.size() == 2:
		var id: int = guest._enet.get_unique_id()
		var received: Array = []
		guest.snapshot_received.connect(func(state): received.append(state.duplicate(true)))
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		var before := {"position": Vector3.ZERO, "magazine": 4, "infected": []}
		for i in range(512):
			before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
		host.send_snapshot(id, before)
		deadline = Time.get_ticks_msec() + 2000
		while (received.is_empty() or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(received.size() == 1 and host._snapshot_baseline.has(id), "direct fixture establishes acknowledged horde")
		if received.size() == 1 and host._snapshot_baseline.has(id):
			var after := before.duplicate(true)
			after.infected[511].health = 5.0
			var now := Time.get_ticks_msec()
			host._snapshot_next_send[id] = now
			host._refresh_host_snapshot_budget()
			host._host_snapshot_count = host._host_snapshot_limit()
			var scans: Dictionary = host.get_snapshot_critical_stats()
			host.send_snapshot(id, after)
			check(host._snapshot_pending.has(id) and host._snapshot_critical_deferred.has(id) and not host._snapshot_critical_jobs.has(id), "sole normally due queued state postpones optional scan")
			check(host._critical_normal_only(now) == id, "sole normally due recipient is candidate")
			host._snapshot_inflight[id] = 9876
			check(host._critical_normal_only(now) == 0, "pending ACK disallows normal bypass")
			host._snapshot_inflight.erase(id)
			host._snapshot_next_send[id] = now + 1000
			check(host._critical_normal_only(now) == 0, "future normal deadline preserves optional classification")
			host._snapshot_next_send[id] = now
			var other := id + 1
			host._snapshot_pending[other] = before
			check(host._critical_normal_only(now) == 0, "another queued recipient prevents bypass")
			host._snapshot_pending.erase(other)
			host._host_snapshot_count = 0
			host._host_snapshot_usec = 0
			host._host_wire_credit = 65536
			host._host_wire_refill_ms = now
			host._flush_snapshots(now)
			check(host.get_critical_scan_budget().direct_dispatches == 1 and not host._snapshot_pending.has(id) and not host._snapshot_critical_deferred.has(id), "actual normal dispatch skips optional horde scan")
			var later: Dictionary = host.get_snapshot_critical_stats()
			check(later.indexed_rows == scans.indexed_rows and later.actor_comparisons == scans.actor_comparisons, "direct dispatch performs zero entity classification work")
			deadline = Time.get_ticks_msec() + 2000
			while (received.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
				await process_frame
			check(received.size() == 2 and received.back() == after and host._snapshot_baseline.get(id) == after, "skipped classification delivers exact acknowledged state")
			if received.size() == 2 and not host._snapshot_inflight.has(id):
				now = Time.get_ticks_msec()
				host._snapshot_next_send[id] = now
				host._host_wire_credit = -65536
				host._host_wire_refill_ms = now
				host._refresh_host_snapshot_budget()
				host._host_snapshot_count = 0
				host._host_snapshot_usec = 0
				host._critical_frame = -1
				host._queue_snapshot(id, before.duplicate(true))
				host._flush_snapshots(now)
				check(host._snapshot_pending.has(id) and host.get_critical_scan_budget().direct_dispatches == 1, "wire debt prevents direct dispatch")
				check(host.get_snapshot_critical_stats().indexed_rows > later.indexed_rows, "blocked normal dispatch retains optional classification")
			print("CRITICAL_DIRECT ", JSON.stringify({"avoided_index_rows": 512, "avoided_actor_comparisons": 512, "actual_index_rows": later.indexed_rows - scans.indexed_rows, "actual_actor_comparisons": later.actor_comparisons - scans.actor_comparisons}))
	host._teardown()
	check(host.get_critical_scan_budget().direct_dispatches == 0, "teardown clears direct dispatch telemetry")
	guest.queue_free()
	host.queue_free()
	await process_frame

func critical_ack_pause_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.get_critical_scan_budget().has("ack_pause_observations"):
		check(false, "ACK-aware optional scan admission exists")
		host.queue_free()
		await process_frame
		return
	var large := {"position": Vector3.ZERO, "magazine": 4, "infected": []}
	for i in range(512):
		large.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var small := {"position": Vector3.ZERO, "magazine": 4, "infected": [{"id": "small", "position": Vector3(5, 0, 0), "health": 10.0}]}
	host._host_frame_ms = 35.0
	for id in range(21, 28):
		host.peers[id] = str(id)
		var before := small if id == 27 else large
		host._snapshot_baseline[id] = before.duplicate(true)
		if id != 27:
			host._snapshot_sent_state[id] = host._snapshot_baseline[id]
			host._snapshot_inflight[id] = 100 + id
		var after := before.duplicate(true)
		after.infected.back().health = 5.0
		host._critical_frame = -1
		host._queue_snapshot(id, after)
	finish_critical_fixture(host, 27)
	var first: Dictionary = host.get_snapshot_critical_stats()
	check(host.get_peer_snapshot_schedule(27).critical and not host._snapshot_critical_deferred.has(27), "ready small recipient completes despite six blocked large recipients")
	check(first.indexed_rows == 1 and first.actor_comparisons == 1 and host._snapshot_critical_jobs.is_empty(), "blocked recipients consume no optional visits")
	check(host._snapshot_critical_deferred.size() == 6, "blocked recipients retain pending tickets")
	var ticket: int = host._snapshot_critical_deferred[21]
	for i in range(4):
		var replacement := large.duplicate(true)
		replacement.infected.back().health = 6.0 - i
		host._critical_frame = -1
		host._queue_snapshot(21, replacement)
	check(host._snapshot_critical_deferred[21] == ticket and host.get_snapshot_critical_stats().indexed_rows == 1, "coalesced blocked publications retain ticket without rebuilding")
	host._ack_snapshot(21, 999)
	host._critical_frame = -1
	host._drain_critical_scans()
	check(host._snapshot_inflight.has(21) and host.get_snapshot_critical_stats().indexed_rows == 1, "wrong ACK cannot admit blocked classifier")
	host._ack_snapshot(21, 121)
	check(not host._snapshot_inflight.has(21) and host._snapshot_critical_deferred[21] == ticket and host.get_snapshot_critical_stats().indexed_rows == 1, "exact ACK admits work without recursive scan")
	host._critical_frame = -1
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit() - 64
	host._drain_critical_scans()
	check(host._snapshot_critical_jobs.has(21) and host._snapshot_critical_indexes[21].infected.cursor > 0, "acknowledged job starts on next scheduler pass")
	var partial: Dictionary = host._snapshot_critical_jobs[21]
	var index_cursor: int = host._snapshot_critical_indexes[21].infected.cursor
	host._snapshot_sent_state[21] = host._snapshot_baseline[21]
	host._snapshot_inflight[21] = 321
	host._critical_frame = -1
	host._drain_critical_scans()
	check(is_same(partial, host._snapshot_critical_jobs[21]) and host._snapshot_critical_indexes[21].infected.cursor == index_cursor, "blocked partial job retains exact cursor")
	host._ack_snapshot(21, 321)
	finish_critical_fixture(host, 21)
	check(host.get_peer_snapshot_schedule(21).critical and host._snapshot_pending[21].infected.back().health == 3.0, "resumed classifier detects latest coalesced damage")
	var personal := large.duplicate(true)
	personal.magazine = 3
	host._queue_snapshot(22, personal)
	check(host.get_peer_snapshot_schedule(22).critical and not host._snapshot_critical_deferred.has(22) and not host._snapshot_eligible(22, Time.get_ticks_msec()), "personal classification remains immediate but cannot bypass ACK")
	host._disconnected(23)
	check(not host._snapshot_critical_deferred.has(23) and not host._snapshot_critical_jobs.has(23), "disconnect removes blocked work")
	print("CRITICAL_ACK_PAUSE ", JSON.stringify({"blocked_recipients": 6, "ready_index_rows": first.indexed_rows, "blocked_index_rows": 0, "pause_observations": host.get_critical_scan_budget().ack_pause_observations}))
	host._teardown()
	check(host.get_critical_scan_budget().ack_pause_observations == 0 and host._snapshot_critical_deferred.is_empty(), "teardown clears parked work and telemetry")
	host.queue_free()
	await process_frame

func seed_critical_ack_fixture(host, id: int, at: int, elapsed: int) -> void:
	# Stable history fixture for boundary tests; older versions use last ACK.
	host._quality[id] = {"snapshot_ack_at": at, "snapshot_ack_ms": elapsed, "tier": 0}
	if host.has_method("get_critical_ack_prediction"):
		host._critical_ack_history[id] = {"mean": float(elapsed), "error": 0.0, "samples": 3, "at": at}

func critical_ack_prepare_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_critical_ack_prepare_candidate"):
		check(false, "bounded speculative ACK preparation exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	host._host_frame_ms = 16.0
	host._refresh_critical_budget()
	host._critical_rows = host._critical_row_limit()
	for id in [21, 22]:
		host.peers[id] = str(id)
		host._snapshot_baseline[id] = before.duplicate(true)
		host._snapshot_sent_state[id] = host._snapshot_baseline[id]
		host._snapshot_inflight[id] = id + 100
		host._queue_snapshot(id, after.duplicate(true))
	var now := Time.get_ticks_msec() + 10000
	seed_critical_ack_fixture(host, 21, now - 200, 100)
	host._snapshot_sent_at[21] = now - 69
	check(not host._critical_ack_prepare_candidate(21, now), "too early for preparation")
	host._snapshot_sent_at[21] = now - 70
	check(host._critical_ack_prepare_candidate(21, now), "lead window admits recent healthy ACK estimate")
	host._snapshot_sent_at[21] = now - 116
	check(not host._critical_ack_prepare_candidate(21, now), "overdue ACK remains parked")
	host._snapshot_sent_at[21] = now - 90
	seed_critical_ack_fixture(host, 21, now - 10000, 100)
	check(not host._critical_ack_prepare_candidate(21, now), "stale estimate cannot admit preparation")
	seed_critical_ack_fixture(host, 21, now + 1, 100)
	check(not host._critical_ack_prepare_candidate(21, now), "future estimate cannot admit preparation")
	seed_critical_ack_fixture(host, 21, now - 200, 100)
	host._quality[21].tier = 2
	check(not host._critical_ack_prepare_candidate(21, now), "poor link does not speculate")
	host._quality[21].tier = 0
	host._host_frame_ms = 35.0
	check(not host._critical_ack_prepare_candidate(21, now), "slow host does not speculate")
	host._host_frame_ms = 16.0
	seed_critical_ack_fixture(host, 21, now - 200, 301)
	check(not host._critical_ack_prepare_candidate(21, now), "long predicted ACK does not speculate")
	var tiny := {"position": Vector3.ZERO, "infected": [{"id": "ready", "position": Vector3.ZERO, "health": 10.0}]}
	host.peers[23] = "23"
	host._snapshot_baseline[23] = tiny
	var damaged := tiny.duplicate(true)
	damaged.infected[0].health = 5.0
	host._queue_snapshot(23, damaged)
	for id in [21, 22]:
		now = Time.get_ticks_msec()
		seed_critical_ack_fixture(host, id, now - 100, 100)
		host._snapshot_sent_at[id] = now - 90
	host._critical_frame = -1
	host._drain_critical_scans()
	check(host.get_peer_snapshot_schedule(23).critical and host.get_critical_scan_budget().ack_prepare_slices == 0, "ready work takes precedence over speculative work")
	for id in [21, 22]:
		now = Time.get_ticks_msec()
		seed_critical_ack_fixture(host, id, now - 100, 100)
		host._snapshot_sent_at[id] = now - 90
	host._critical_frame = -1
	host._drain_critical_scans()
	var stats: Dictionary = host.get_critical_scan_budget()
	check(stats.ack_prepare_slices == 1 and stats.ack_prepare_rows == 64 and host._critical_ack_prepared.size() == 1, "idle healthy scheduler prepares one bounded slice")
	var prepared_id: int = host._critical_ack_prepared.keys()[0]
	var other: int = 22 if prepared_id == 21 else 21
	var cursor: int = host._snapshot_critical_indexes[prepared_id].infected.cursor
	host._drain_critical_scans()
	check(host.get_critical_scan_budget().ack_prepare_slices == 1, "repeated scheduler call cannot prepare another slice in same frame")
	await process_frame
	now = Time.get_ticks_msec()
	seed_critical_ack_fixture(host, other, now - 100, 100)
	host._snapshot_sent_at[other] = now - 90
	host._drain_critical_scans()
	check(host.get_critical_scan_budget().ack_prepare_slices == 2 and host._critical_ack_prepared.size() == 2, "next frame can prepare different recipient")
	check(host._snapshot_critical_indexes[prepared_id].infected.cursor == cursor, "one preparation per in-flight sequence")
	var latest := before.duplicate(true)
	latest.infected[511].health = 3.0
	host._queue_snapshot(prepared_id, latest)
	check(not host._snapshot_critical_jobs.has(prepared_id) and host._snapshot_critical_indexes[prepared_id].infected.cursor == cursor, "replacement keeps partial index but invalidates obsolete cursor")
	host._ack_snapshot(prepared_id, -1)
	check(host._critical_ack_prepared.has(prepared_id) and not host._snapshot_eligible(prepared_id, Time.get_ticks_msec()), "wrong ACK cannot release preparation or send")
	host._ack_snapshot(prepared_id, prepared_id + 100)
	check(not host._critical_ack_prepared.has(prepared_id) and not host._snapshot_inflight.has(prepared_id), "exact ACK clears speculative marker")
	finish_critical_fixture(host, prepared_id)
	check(host.get_peer_snapshot_schedule(prepared_id).critical and host._snapshot_pending[prepared_id].infected.back().health == 3.0, "post-ACK classification resumes with latest state")
	check(host.get_snapshot_critical_stats().index_builds == 3, "prepared immutable index is not rebuilt after ACK")
	if host.has_method("get_critical_ack_efficiency"):
		var efficiency: Dictionary = host.get_critical_ack_efficiency(prepared_id)
		check(efficiency.resolved == 1 and efficiency.useful_rows == cursor and efficiency.discarded_rows == 64 - cursor, "replacement receives credit only for retained index rows")
	host._disconnected(other)
	check(not host._critical_ack_prepared.has(other), "disconnect clears speculative marker")
	print("CRITICAL_ACK_PREPARE ", JSON.stringify({"prepared_slices": stats.ack_prepare_slices, "prepared_rows": stats.ack_prepare_rows, "partial_index_rows": cursor, "total_prepared": host.get_critical_scan_budget().ack_prepare_slices}))
	host._teardown()
	check(host.get_critical_scan_budget().ack_prepare_slices == 0 and host._critical_ack_prepared.is_empty(), "teardown clears speculative state")
	host.queue_free()
	await process_frame

func critical_ack_learning_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("get_critical_ack_prediction"):
		check(false, "adaptive ACK history exists")
		host.queue_free()
		await process_frame
		return
	var now := Time.get_ticks_msec() + 10000
	host._host_frame_ms = 16.0
	host._refresh_critical_budget()
	for id in [21, 22]:
		host.peers[id] = str(id)
		host._snapshot_sent_state[id] = {"position": Vector3.ZERO}
		host._snapshot_inflight[id] = id
		host._snapshot_sent_at[id] = now - 100
		host._quality[id] = {"tier": 0}
	host._record_critical_ack_history(21, 100, now - 300)
	host._record_critical_ack_history(21, 100, now - 200)
	check(not host._critical_ack_prepare_candidate(21, now), "two ACKs insufficient for prediction")
	host._record_critical_ack_history(21, 100, now - 100)
	var stable: Dictionary = host.get_critical_ack_prediction(21)
	check(stable.samples == 3 and stable.mean == 100.0 and stable.error == 0.0, "stable ACK history learns exact mean")
	host._snapshot_sent_at[21] = now - 70
	check(host._critical_ack_prepare_candidate(21, now), "stable history admits full lead window")
	host._record_critical_ack_history(21, 140, now - 50)
	var varied: Dictionary = host.get_critical_ack_prediction(21)
	check(is_equal_approx(varied.mean, 110.0) and is_equal_approx(varied.error, 10.0), "history learns weighted mean and absolute error")
	host._snapshot_sent_at[21] = now - 80
	check(not host._critical_ack_prepare_candidate(21, now), "moderate variation narrows lead window")
	host._snapshot_sent_at[21] = now - 90
	check(host._critical_ack_prepare_candidate(21, now), "narrowed lead window remains available")
	host._snapshot_sent_at[21] = now - 121
	check(not host._critical_ack_prepare_candidate(21, now), "variation also narrows overdue grace")
	for value in [20, 280, 20, 280, 20, 280]:
		host._record_critical_ack_history(22, value, now - 30)
	var unstable: Dictionary = host.get_critical_ack_prediction(22)
	host._snapshot_sent_at[22] = now - roundi(unstable.mean)
	check(unstable.error > 30.0 and not host._critical_ack_prepare_candidate(22, now), "unstable history suppresses speculation even at predicted ACK")
	for i in range(24):
		host._record_critical_ack_history(22, 120, now - 20)
	var recovered: Dictionary = host.get_critical_ack_prediction(22)
	host._snapshot_sent_at[22] = now - roundi(recovered.mean)
	check(recovered.error < 30.0 and host._critical_ack_prepare_candidate(22, now), "stable samples restore prediction after instability")
	check(host.get_critical_ack_prediction(21) == varied, "learning is isolated per recipient")
	varied.mean = -1.0
	check(host.get_critical_ack_prediction(21).mean == 110.0, "prediction telemetry is detached")
	host._record_critical_ack_history(21, 100, now + 10000)
	check(host.get_critical_ack_prediction(21).samples == 1, "stale history resets learning")
	host._record_critical_ack_history(21, 1500, now + 10001)
	check(host.get_critical_ack_prediction(21).is_empty(), "stalled ACK discards stale prediction")
	# Actual ACK handler accepts only the matching sequence.
	host._snapshot_sent_at[21] = Time.get_ticks_msec() - 100
	host._ack_snapshot(21, -1)
	check(host.get_critical_ack_prediction(21).is_empty(), "wrong ACK cannot train predictor")
	host._ack_snapshot(21, 21)
	check(host.get_critical_ack_prediction(21).samples == 1, "exact ACK trains predictor")
	host._ack_snapshot(21, 21)
	check(host.get_critical_ack_prediction(21).samples == 1, "duplicate ACK cannot train twice")
	host._disconnected(22)
	check(host.get_critical_ack_prediction(22).is_empty(), "disconnect releases history")
	print("CRITICAL_ACK_LEARNING ", JSON.stringify({"stable_error": stable.error, "moderate_error": 10.0, "unstable_error": unstable.error, "recovered_error": recovered.error}))
	host._teardown()
	check(host.get_critical_ack_prediction(21).is_empty(), "teardown releases predictor")
	host.queue_free()
	await process_frame

func critical_ack_efficiency_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("get_critical_ack_efficiency"):
		check(false, "ACK preparation efficiency feedback exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "magazine": 4, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	host._host_frame_ms = 16.0
	host.peers[21] = "21"
	var now := Time.get_ticks_msec()
	for sequence in range(101, 104):
		await process_frame
		host._snapshot_sent_state[21] = before.duplicate(true)
		host._snapshot_inflight[21] = sequence
		now = Time.get_ticks_msec()
		seed_critical_ack_fixture(host, 21, now - 100, 100)
		host._snapshot_sent_at[21] = now - 90
		host._critical_frame = -1
		host._queue_snapshot(21, after.duplicate(true))
		check(host._critical_ack_work.has(21) and host._critical_ack_work[21].rows == 64, "speculative work is tracked before outcome")
		var personal := after.duplicate(true)
		personal.magazine = 3
		host._queue_snapshot(21, personal)
		check(not host._critical_ack_work.has(21) and host.get_peer_snapshot_schedule(21).critical, "personal replacement resolves unused speculation")
		host._ack_snapshot(21, sequence)
		host._record_snapshot_dispatch(21, Time.get_ticks_msec())
		host._snapshot_pending.erase(21)
	var low: Dictionary = host.get_critical_ack_efficiency(21)
	check(low.resolved == 3 and low.discarded_rows == 192 and low.useful_rows == 0 and low.skip_remaining == 4, "three low-value outcomes suspend four opportunities")
	for sequence in range(104, 108):
		await process_frame
		host._snapshot_sent_state[21] = before.duplicate(true)
		host._snapshot_inflight[21] = sequence
		now = Time.get_ticks_msec()
		seed_critical_ack_fixture(host, 21, now - 100, 100)
		host._snapshot_sent_at[21] = now - 90
		host._critical_frame = -1
		host._queue_snapshot(21, after.duplicate(true))
		host._critical_frame = -1
		host._drain_critical_scans()
		check(not host._critical_ack_work.has(21) and host.get_critical_ack_efficiency(21).skip_remaining == 107 - sequence, "skip counts once per eligible sequence")
		host._ack_snapshot(21, sequence)
		host._record_snapshot_dispatch(21, Time.get_ticks_msec())
		host._snapshot_pending.erase(21)
	check(host.get_critical_ack_efficiency(21).skipped == 4, "four distinct opportunities are skipped")
	await process_frame
	host._snapshot_sent_state[21] = before.duplicate(true)
	host._snapshot_inflight[21] = 108
	now = Time.get_ticks_msec()
	seed_critical_ack_fixture(host, 21, now - 100, 100)
	host._snapshot_sent_at[21] = now - 90
	host._critical_frame = -1
	host._queue_snapshot(21, after.duplicate(true))
	check(host._critical_ack_work.has(21), "bounded cooldown allows a new probe")
	host._ack_snapshot(21, 108)
	finish_critical_fixture(host, 21)
	var recovered: Dictionary = host.get_critical_ack_efficiency(21)
	var expected_probe := 32 if host.has_method("_critical_ack_prepare_limit") else 64
	check(recovered.resolved == 4 and recovered.useful_rows == expected_probe and recovered.discarded_rows == 192 and recovered.low_streak == 0, "unchanged resumed scan credits full prepared slice")
	check(host.get_peer_snapshot_schedule(21).critical, "probe recovery preserves combat classification")
	check(host.get_critical_ack_efficiency(22).is_empty(), "feedback is isolated per recipient")
	recovered.useful_rows = -1
	check(host.get_critical_ack_efficiency(21).useful_rows == expected_probe, "efficiency telemetry is detached")
	host._record_snapshot_dispatch(21, Time.get_ticks_msec())
	host._snapshot_pending.erase(21)
	check(host.get_critical_ack_efficiency(21).resolved == 4, "dispatch cannot double-count resolved work")
	print("CRITICAL_ACK_EFFICIENCY ", JSON.stringify(host.get_critical_ack_efficiency(21)))
	host._disconnected(21)
	check(host.get_critical_ack_efficiency(21).is_empty() and host._critical_ack_work.is_empty(), "disconnect releases feedback")
	host._teardown()
	check(host._critical_ack_efficiency.is_empty() and host._critical_ack_work.is_empty(), "teardown clears feedback")
	host.queue_free()
	await process_frame

func critical_ack_backoff_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host._critical_ack_efficiency_for(21).has("backoff_level"):
		check(false, "progressive ACK backoff exists")
		host.queue_free()
		await process_frame
		return
	host.peers[21] = "21"
	host.peers[22] = "22"
	var sequence := 1000
	var levels := []
	var intervals := []
	var once_per_sequence := true
	var recovery := []
	# Drive the actual feedback resolver with deterministic work outcomes.
	# Three initial losses, then one loss after each allowed probe.
	for i in range(3):
		host._critical_ack_work[21] = {"rows": 64, "unchanged": false, "completed": false}
		host._finish_critical_ack_work(21, 0)
		if i < 2:
			check(host.get_critical_ack_efficiency(21).skip_remaining == 0, "initial streak does not suspend prematurely")
	for stage in range(5):
		var stats: Dictionary = host.get_critical_ack_efficiency(21)
		levels.append(stats.backoff_level)
		intervals.append(stats.skip_remaining)
		var count: int = stats.skip_remaining
		for i in range(count):
			sequence += 1
			host._snapshot_inflight[21] = sequence
			once_per_sequence = once_per_sequence and not host._critical_ack_probe_allowed(21)
			var remaining: int = host.get_critical_ack_efficiency(21).skip_remaining
			once_per_sequence = once_per_sequence and remaining == count - i - 1
			for repeat in range(3):
				once_per_sequence = once_per_sequence and not host._critical_ack_probe_allowed(21)
			once_per_sequence = once_per_sequence and host.get_critical_ack_efficiency(21).skip_remaining == remaining
		sequence += 1
		host._snapshot_inflight[21] = sequence
		check(host._critical_ack_probe_allowed(21), "finite backoff always permits another probe")
		if stage < 4:
			host._critical_ack_work[21] = {"rows": 64, "unchanged": false, "completed": false}
			host._finish_critical_ack_work(21, 31)
	check(levels == [1, 2, 3, 4, 4] and intervals == [4, 8, 16, 32, 32], "repeated losses double suspension up to bounded maximum")
	check(once_per_sequence, "progressive suspension counts unique sequences only")
	check(host.get_critical_ack_efficiency(21).skipped == 92, "all progressive skipped opportunities accounted")
	host._snapshot_inflight[22] = 1000
	check(host._critical_ack_probe_allowed(22) and host.get_critical_ack_efficiency(22).is_empty(), "other recipient remains unaffected")
	for i in range(8):
		host._critical_ack_work[21] = {"rows": 64, "unchanged": true, "completed": true}
		host._finish_critical_ack_work(21, 32)
		var stats: Dictionary = host.get_critical_ack_efficiency(21)
		recovery.append(stats.backoff_level)
		check(stats.skip_remaining == 0, "successful probes do not impose suspension")
	check(recovery == [4, 3, 3, 2, 2, 1, 1, 0], "two useful probes lower backoff one level until fully recovered")
	for i in range(3):
		host._critical_ack_work[21] = {"rows": 64, "unchanged": false, "completed": false}
		host._finish_critical_ack_work(21, 0)
	check(host.get_critical_ack_efficiency(21).backoff_level == 1 and host.get_critical_ack_efficiency(21).skip_remaining == 4, "fully recovered connection starts again at minimum suspension")
	# Interrupted recovery must not earn a level reduction.
	var state: Dictionary = host._critical_ack_efficiency_for(21)
	state.skip_remaining = 0
	host._critical_ack_work[21] = {"rows": 64}
	host._finish_critical_ack_work(21, 64)
	check(host.get_critical_ack_efficiency(21).recovery_streak == 1, "first useful probe earns one recovery credit")
	host._critical_ack_work[21] = {"rows": 64}
	host._finish_critical_ack_work(21, 0)
	check(host.get_critical_ack_efficiency(21).recovery_streak == 0 and host.get_critical_ack_efficiency(21).backoff_level == 2 and host.get_critical_ack_efficiency(21).skip_remaining == 8, "failed probe resets incomplete recovery")
	print("CRITICAL_ACK_BACKOFF ", JSON.stringify({"levels": levels, "intervals": intervals, "recovery": recovery, "skipped": host.get_critical_ack_efficiency(21).skipped}))
	host._disconnected(21)
	check(host.get_critical_ack_efficiency(21).is_empty(), "disconnect clears progressive backoff")
	host._teardown()
	check(host._critical_ack_efficiency.is_empty(), "teardown clears all backoff levels")
	host.queue_free()
	await process_frame

func critical_ack_quantum_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_critical_ack_prepare_limit"):
		check(false, "adaptive ACK preparation quantum exists")
		host.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	host._host_frame_ms = 16.0
	host.peers[21] = "21"
	var limits := [64, 32, 16, 8, 8]
	var measured := []
	check(host._critical_ack_prepare_limit(22) == 64, "untrained recipient keeps original speculative quantum")
	for level in range(5):
		await process_frame
		var state: Dictionary = host._critical_ack_efficiency_for(21)
		state.backoff_level = level
		state.skip_remaining = 0
		state.recovery_streak = 0
		host._snapshot_sent_state[21] = before.duplicate(true)
		host._snapshot_inflight[21] = 100 + level
		var now := Time.get_ticks_msec()
		seed_critical_ack_fixture(host, 21, now - 100, 100)
		host._snapshot_sent_at[21] = now - 90
		host._critical_frame = -1
		var initial: Dictionary = host.get_critical_scan_budget()
		host._queue_snapshot(21, after.duplicate(true))
		var stats: Dictionary = host.get_critical_scan_budget()
		var visits: int = stats.ack_prepare_rows - initial.ack_prepare_rows
		measured.append(visits)
		check(visits == limits[level] and host._critical_ack_work[21].rows == limits[level], "production speculative slice honors adaptive quantum")
		check(stats.ack_prepare_slices - initial.ack_prepare_slices == 1 and not host._snapshot_eligible(21, Time.get_ticks_msec()), "smaller preparation never bypasses ACK or permits extra slice")
		host._ack_snapshot(21, 100 + level)
		host._critical_frame = -1
		host._refresh_critical_budget()
		host._critical_rows = host._critical_row_limit() - 64
		host._drain_critical_scans()
		var resumed: Dictionary = host.get_critical_scan_budget()
		check(resumed.rows == resumed.limit, "post-ACK work retains normal 64-visit quantum")
		finish_critical_fixture(host, 21)
		check(host.get_peer_snapshot_schedule(21).critical, "all adaptive sizes preserve late critical damage detection")
		host._record_snapshot_dispatch(21, Time.get_ticks_msec())
		host._snapshot_pending.erase(21)
	check(measured == limits, "production quantum follows all bounded backoff levels")
	var recovery_state: Dictionary = host._critical_ack_efficiency_for(21)
	recovery_state.backoff_level = 4
	recovery_state.recovery_streak = 0
	var recovered := []
	for i in range(8):
		host._critical_ack_work[21] = {"rows": 8}
		host._finish_critical_ack_work(21, 8)
		recovered.append(host._critical_ack_prepare_limit(21))
	check(recovered == [8, 8, 8, 16, 16, 32, 32, 64], "successful probes gradually restore the original quantum")
	check(host._critical_ack_prepare_limit(22) == 64, "adaptive quantum remains recipient-specific")
	print("CRITICAL_ACK_QUANTUM ", JSON.stringify({"prepared_rows": measured, "recovery_rows": recovered, "normal_rows": 64}))
	host._teardown()
	check(host._critical_ack_prepare_limit(21) == 64, "teardown restores default speculative quantum")
	host.queue_free()
	await process_frame

func critical_ack_index_first_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(5, 0, 0), "health": 10.0})
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	host._host_frame_ms = 16.0
	host.peers[21] = "21"
	var measured := []
	for level in [2, 3]:
		await process_frame
		var state: Dictionary = host._critical_ack_efficiency_for(21)
		state.backoff_level = level
		state.skip_remaining = 0
		state.recovery_streak = 0
		host._snapshot_critical_strategy.erase(21)
		host._snapshot_sent_state[21] = before.duplicate(true)
		host._snapshot_inflight[21] = 300 + level
		var now := Time.get_ticks_msec()
		seed_critical_ack_fixture(host, 21, now - 100, 100)
		host._snapshot_sent_at[21] = now - 90
		host._critical_frame = -1
		var initial: Dictionary = host.get_snapshot_critical_stats()
		host._queue_snapshot(21, after.duplicate(true))
		var stats: Dictionary = host.get_snapshot_critical_stats()
		var index_rows: int = stats.indexed_rows - initial.indexed_rows
		measured.append(index_rows)
		var expected: int = 15 if level == 2 else 7
		check(index_rows == expected and stats.spatial_samples == initial.spatial_samples, "tiny preparation spends budget on real nearby actor and reusable index")
		check(not host._snapshot_critical_strategy.has(21), "tiny direct scan does not overwrite learned spatial strategy")
		var replacement := after.duplicate(true)
		replacement.infected[511].health = 3.0
		host._queue_snapshot(21, replacement)
		host._ack_snapshot(21, 300 + level)
		var useful_before: int = host.get_critical_ack_efficiency(21).useful_rows
		finish_critical_fixture(host, 21)
		check(host.get_critical_ack_efficiency(21).useful_rows - useful_before == expected, "replacement receives credit for tiny prepared index rows")
		check(host.get_peer_snapshot_schedule(21).critical and host._snapshot_pending[21].infected[511].health == 3.0, "replacement still detects last actor damage")
		host._record_snapshot_dispatch(21, Time.get_ticks_msec())
		host._snapshot_pending.erase(21)
	# A far-only horde must not cause eager indexing.
	await process_frame
	var distant := before.duplicate(true)
	for actor in distant.infected:
		actor.position = Vector3(80, 0, 0)
	var state: Dictionary = host._critical_ack_efficiency_for(21)
	state.backoff_level = 3
	state.skip_remaining = 0
	host._snapshot_sent_state[21] = distant.duplicate(true)
	host._snapshot_inflight[21] = 400
	var now := Time.get_ticks_msec()
	seed_critical_ack_fixture(host, 21, now - 100, 100)
	host._snapshot_sent_at[21] = now - 90
	host._critical_frame = -1
	var initial: Dictionary = host.get_snapshot_critical_stats()
	host._queue_snapshot(21, distant.duplicate(true))
	check(host.get_snapshot_critical_stats().indexed_rows == initial.indexed_rows, "tiny preparation never eagerly indexes distant-only horde")
	host._ack_snapshot(21, 400)
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "distant-only classification remains ordinary")
	# Even a partially prepared baseline must reject duplicate IDs.
	await process_frame
	var malformed := before.duplicate(true)
	malformed.infected[511].id = malformed.infected[0].id
	host._snapshot_sent_state[21] = malformed
	host._snapshot_inflight[21] = 401
	state.backoff_level = 3
	state.skip_remaining = 0
	now = Time.get_ticks_msec()
	seed_critical_ack_fixture(host, 21, now - 100, 100)
	host._snapshot_sent_at[21] = now - 90
	host._critical_frame = -1
	host._queue_snapshot(21, after.duplicate(true))
	host._queue_snapshot(21, after.duplicate(true))
	host._ack_snapshot(21, 401)
	var useful_before: int = host.get_critical_ack_efficiency(21).useful_rows
	finish_critical_fixture(host, 21)
	check(not host.get_peer_snapshot_schedule(21).critical, "partial index still validates final duplicate before classification")
	check(host.get_critical_ack_efficiency(21).useful_rows == useful_before, "invalid prepared index receives no reuse credit")
	print("CRITICAL_ACK_INDEX_FIRST ", JSON.stringify({"limits": [16, 8], "index_rows": measured, "old_index_rows": [7, 0]}))
	host._teardown()
	host.queue_free()
	await process_frame

func critical_ack_restore_order_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	before.infected[511].position = Vector3(5, 0, 0)
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	var job: Dictionary = host._new_critical_job(before, after)
	var cache := {}
	var start: Dictionary = host.get_snapshot_critical_stats()
	var visits: int = host._critical_step(job, cache, 8, true)
	check(visits == 8 and cache.infected.cursor == 7 and job.get("restore_order", false), "tiny preparation defers spatial ordering until index completion")
	var index_steps := 0
	while job.indexing and index_steps < 16:
		visits += host._critical_step(job, cache, 64)
		index_steps += 1
	check(cache.infected.complete and cache.infected.records.size() == 512, "restoration preserves fully validated prepared index")
	while not job.done:
		visits += host._critical_step(job, cache, 64)
	var stats: Dictionary = host.get_snapshot_critical_stats()
	var comparisons: int = stats.actor_comparisons - start.actor_comparisons
	check(job.critical and comparisons == 1, "restored spatial order detects final nearby threat before medium comparisons")
	check(stats.spatial_samples - start.spatial_samples == 8 and stats.indexed_rows - start.indexed_rows == 512, "restoration samples once without rebuilding index")
	# A warm cache allows some direct comparisons before the ACK.
	var unchanged: Dictionary = before.duplicate(true)
	var warm: Dictionary = host._new_critical_job(before, unchanged)
	warm.peer_id = 21
	start = host.get_snapshot_critical_stats()
	host._critical_step(warm, cache, 8, true)
	check(warm.cursor == 8, "warm tiny preparation completes first eight direct comparisons")
	while not warm.done:
		host._critical_step(warm, cache, 64)
	stats = host.get_snapshot_critical_stats()
	check(not warm.critical and stats.actor_comparisons - start.actor_comparisons == 512, "suffix restoration does not repeat or omit already compared actors")
	check(not host._snapshot_critical_strategy.has(21), "suffix-only sample does not replace full-collection strategy")
	# Restore using a valid previously learned strategy without new samples.
	var hinted: Dictionary = host._new_critical_job(before, after)
	hinted.peer_id = 22
	host._snapshot_critical_strategy[22] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	start = host.get_snapshot_critical_stats()
	host._critical_step(hinted, cache, 8, true)
	while not hinted.done:
		host._critical_step(hinted, cache, 64)
	stats = host.get_snapshot_critical_stats()
	check(hinted.critical and stats.actor_comparisons - start.actor_comparisons == 9, "learned ordering resumes after completed direct prefix")
	check(stats.spatial_samples == start.spatial_samples and stats.strategy_reuses == start.strategy_reuses + 1, "restoration reuses valid hint without sampling")
	# No ordering restoration is needed when the unprocessed suffix is small.
	var small_before := {"position": Vector3.ZERO, "infected": before.infected.slice(0, 64)}
	var small_after := small_before.duplicate(true)
	var small_cache := {}
	host._critical_entities(small_before, small_after, small_cache)
	var small_job: Dictionary = host._new_critical_job(small_before, small_after)
	start = host.get_snapshot_critical_stats()
	host._critical_step(small_job, small_cache, 8, true)
	while not small_job.done:
		host._critical_step(small_job, small_cache, 64)
	stats = host.get_snapshot_critical_stats()
	check(not small_job.critical and stats.spatial_samples == start.spatial_samples and stats.actor_comparisons - start.actor_comparisons == 64, "small remaining suffix avoids unnecessary sampling")
	print("CRITICAL_ACK_RESTORE ", JSON.stringify({"comparisons": comparisons, "v56_direct_comparisons": 512, "visits": visits}))
	host._teardown()
	host.queue_free()
	await process_frame

func critical_sample_priority_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	for index in [0, 73, 511]:
		before.infected[index].position = Vector3(5, 0, 0)
	var after := before.duplicate(true)
	after.infected[511].health = 5.0
	var cache := {}
	var job: Dictionary = host._new_critical_job(before, after)
	var visits := 0
	var bounded := true
	while not job.done:
		var used: int = host._critical_step(job, cache, 1)
		bounded = bounded and used <= 1
		visits += used
	check(job.critical and bounded and visits == 523, "sample priority detects third close sample within single-row slices")
	var stats: Dictionary = host.get_snapshot_critical_stats()
	check(stats.get("sample_priority_visits", 0) == 3 and stats.actor_comparisons == 3 and stats.medium_deferred == 0, "sampled close threats are compared before scanning medium actors")
	var stable: Dictionary = host._new_critical_job(before, before)
	var warm_visits := 0
	while not stable.done:
		warm_visits += host._critical_step(stable, cache, 64)
	var later: Dictionary = host.get_snapshot_critical_stats()
	check(not stable.critical and later.actor_comparisons - stats.actor_comparisons == 512 and warm_visits == 1029, "stable mixed scan compares every actor exactly once")
	check(later.index_builds == 1 and later.get("sample_priority_visits", 0) - stats.get("sample_priority_visits", 0) == 3, "warm priority uses existing validated index")
	var unsampled := before.duplicate(true)
	unsampled.infected[1].position = Vector3(5, 0, 0)
	unsampled.infected[1].health = 5.0
	check(host._critical_snapshot(before, unsampled, cache), "unsampled close damage still detected")
	var medium := before.duplicate(true)
	medium.infected[200].health = 5.0
	check(host._critical_snapshot(before, medium, cache), "unsampled medium damage still detected")
	var malformed := before.duplicate(true)
	malformed.infected[511].id = malformed.infected[0].id
	var malformed_cache := {}
	check(not host._critical_snapshot(malformed, after, malformed_cache) and malformed_cache.infected.records.is_empty(), "priority never compares against partially validated duplicate index")
	var novel := after.duplicate(true)
	novel.infected[511].id = "new_actor"
	check(not host._critical_snapshot(before, novel, cache), "sampled new membership is not falsely classified as damage")
	var cold_restore: Dictionary = host._new_critical_job(before, after)
	var restore_cache := {}
	var restore_visits: int = host._critical_step(cold_restore, restore_cache, 8, true)
	while not cold_restore.done:
		restore_visits += host._critical_step(cold_restore, restore_cache, 64)
	check(cold_restore.critical and restore_visits == 524, "restored tiny preparation prioritizes sampled threats after index validation")
	print("CRITICAL_SAMPLE_PRIORITY ", JSON.stringify({"cold_visits": visits, "warm_stable_visits": warm_visits, "restored_visits": restore_visits}))
	host._teardown()
	check(host.get_snapshot_critical_stats().get("sample_priority_visits", -1) == 0, "teardown resets sample priority telemetry")
	host.queue_free()
	await process_frame

func critical_threat_history_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	before.infected[500].position = Vector3(5, 0, 0)
	before.infected[511].position = Vector3(5, 0, 0)
	var after := before.duplicate(true)
	after.infected[500].health = 5.0
	var cache := {}
	var first: Dictionary = host._new_critical_job(before, after)
	first.peer_id = 21
	while not first.done:
		host._critical_step(first, cache, 64)
	check(first.critical, "first scan learns unsampled close threat")
	var repeat: Dictionary = host._new_critical_job(before, after)
	repeat.peer_id = 21
	var visits := 0
	while not repeat.done:
		visits += host._critical_step(repeat, cache, 1)
	print("CRITICAL_THREAT_HISTORY ", JSON.stringify({"repeat_visits": visits}))
	if not host.has_method("_probe_critical_threat"):
		check(false, "bounded threat history exists")
		host.queue_free()
		await process_frame
		return
	check(repeat.critical and visits == 2, "learned unsampled threat requires only validation and comparison with warm index")
	var multi: bool = host.has_method("_critical_threat_rank")
	var learned: Dictionary = host._snapshot_critical_threat[21][0] if multi else host._snapshot_critical_threat[21]
	check(learned.slot == 500 and learned.id == "500", "history records stable identity and slot")
	var stable: Dictionary = host._new_critical_job(before, before)
	stable.peer_id = 21
	var stats: Dictionary = host.get_snapshot_critical_stats()
	while not stable.done:
		host._critical_step(stable, cache, 64)
	check(not stable.critical and host.get_snapshot_critical_stats().actor_comparisons - stats.actor_comparisons == 512, "old threat is revalidated and never produces stale damage or duplicate comparisons")
	var swapped := before.duplicate(true)
	var temporary: Dictionary = swapped.infected[500]
	swapped.infected[500] = swapped.infected[499]
	swapped.infected[499] = temporary
	swapped.infected[499].health = 5.0
	var moved: Dictionary = host._new_critical_job(before, swapped)
	moved.peer_id = 21
	while not moved.done:
		host._critical_step(moved, cache, 64)
	learned = host._snapshot_critical_threat[21][0] if multi else host._snapshot_critical_threat[21]
	check(moved.critical and learned.slot == 499, "changed slot falls back to exact scan and learns new location")
	var other: Dictionary = host._new_critical_job(before, before)
	other.peer_id = 22
	stats = host.get_snapshot_critical_stats()
	while not other.done:
		host._critical_step(other, cache, 64)
	check(host.get_snapshot_critical_stats().threat_probes == stats.threat_probes and not host._snapshot_critical_threat.has(22), "history is isolated by recipient")
	learned.at = Time.get_ticks_msec() - 3000
	var expired: Dictionary = host._new_critical_job(before, before)
	expired.peer_id = 21
	while not expired.done:
		host._critical_step(expired, cache, 64)
	check(not expired.critical and not host._snapshot_critical_threat.has(21), "expired hint is removed without stale classification")
	var fixture := {"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 1, "score": 1}
	host._snapshot_critical_threat[21] = [fixture] if multi else fixture
	var distant := before.duplicate(true)
	distant.infected[500].position = Vector3(80, 0, 0)
	distant.infected[500].health = 0.0
	var far: Dictionary = host._new_critical_job(before, distant)
	far.peer_id = 21
	while not far.done:
		host._critical_step(far, cache, 64)
	check(not far.critical and not host._snapshot_critical_threat.has(21), "distant remembered actor cannot generate nearby critical priority")
	fixture = {"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 0, "score": 1}
	host._snapshot_critical_threat[21] = [fixture] if multi else fixture
	var exhausted: Dictionary = host._new_critical_job(before, before)
	exhausted.peer_id = 21
	while not exhausted.done:
		host._critical_step(exhausted, cache, 64)
	check(not host._snapshot_critical_threat.has(21), "exhausted history expires")
	host.peers[21] = "21"
	fixture = {"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 3, "score": 1}
	host._snapshot_critical_threat[21] = [fixture] if multi else fixture
	host._disconnected(21)
	check(not host._snapshot_critical_threat.has(21), "disconnect clears threat history")
	host._teardown()
	check(host.get_snapshot_critical_stats().threat_probes == 0 and host.get_snapshot_critical_stats().threat_hits == 0 and host._snapshot_critical_threat.is_empty(), "teardown clears threat history and metrics")
	host.queue_free()
	await process_frame

func critical_multi_threat_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	for slot in [100, 200, 300, 400, 500, 511]:
		before.infected[slot].position = Vector3(5, 0, 0)
	var cache := {}
	host._critical_entities(before, before, cache)
	var learning: Dictionary = host._new_critical_job(before, before)
	learning.peer_id = 21
	learning.near_first = true
	for slot in [500, 500, 500, 500, 100, 100, 100, 200, 200, 300, 400]:
		host._remember_critical_threat(learning, before.infected[slot], slot)
	var after := before.duplicate(true)
	after.infected[500].health = 5.0
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var repeat: Dictionary = host._new_critical_job(before, after)
	repeat.peer_id = 21
	var visits := 0
	var bounded := true
	var start: Dictionary = host.get_snapshot_critical_stats()
	while not repeat.done:
		var used: int = host._critical_step(repeat, cache, 1)
		visits += used
		bounded = bounded and used <= 1
	print("CRITICAL_MULTI_THREAT ", JSON.stringify({"visits": visits}))
	if not host.has_method("_critical_threat_rank"):
		check(false, "multi-threat bounded history exists")
		host.queue_free()
		await process_frame
		return
	var hints: Array = host._snapshot_critical_threat[21]
	check(hints.size() == 4 and hints[0].id == "500" and hints[0].score == 5, "history retains four highest-ranked identities and reinforces detection")
	var interleaved: bool = host.has_method("_critical_threat_probe_pending")
	check(repeat.critical and bounded and visits == (2 if interleaved else 5) and repeat.sample_priority[0] == 500, "highest frequency threat wins within bounded one-row slices")
	var stats: Dictionary = host.get_snapshot_critical_stats()
	check(stats.threat_probes - start.threat_probes == (1 if interleaved else 4) and stats.actor_comparisons - start.actor_comparisons == 1, "ranked revalidation precedes one combat comparison")
	var stable: Dictionary = host._new_critical_job(before, before)
	stable.peer_id = 21
	start = host.get_snapshot_critical_stats()
	while not stable.done:
		host._critical_step(stable, cache, 1)
	check(not stable.critical and host.get_snapshot_critical_stats().actor_comparisons - start.actor_comparisons == 512, "ranked probes and sorted skips preserve exact full coverage")
	var shifted := before.duplicate(true)
	shifted.infected[500].position = Vector3(80, 0, 0)
	shifted.infected[100].health = 5.0
	var remaining: Dictionary = host._new_critical_job(before, shifted)
	remaining.peer_id = 21
	while not remaining.done:
		host._critical_step(remaining, cache, 64)
	check(remaining.critical and not host._snapshot_critical_threat[21].any(func(h): return h.id == "500"), "invalid highest-ranked threat is removed without losing other hints")
	check(host._snapshot_critical_threat[21][0].id == "100", "remaining recurrent threat is reinforced")
	for i in range(20):
		host._remember_critical_threat(learning, before.infected[100], 100)
	check(host._snapshot_critical_threat[21][0].score == 8 and host._snapshot_critical_threat[21].size() <= 4, "frequency and memory remain bounded")
	for hint in host._snapshot_critical_threat[21]:
		hint.at = Time.get_ticks_msec() - 3000
	var expired: Dictionary = host._new_critical_job(before, before)
	expired.peer_id = 21
	while not expired.done:
		host._critical_step(expired, cache, 64)
	check(not expired.critical and not host._snapshot_critical_threat.has(21), "all expired hints removed without stale priority")
	host._teardown()
	check(host._snapshot_critical_threat.is_empty(), "multi-threat history clears on teardown")
	host.queue_free()
	await process_frame

func critical_interleaved_threat_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	for slot in [100, 200, 300, 400, 511]:
		before.infected[slot].position = Vector3(5, 0, 0)
	var cache := {}
	host._critical_entities(before, before, cache)
	var after := before.duplicate(true)
	after.infected[400].health = 5.0
	var seed := []
	for i in range(4):
		var slot := 400 - i * 100
		seed.append({"id": str(slot), "slot": slot, "at": Time.get_ticks_msec(), "remaining": 3, "score": 4 - i})
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var job: Dictionary = host._new_critical_job(before, after)
	job.peer_id = 21
	var first: int = host._critical_step(job, cache, 1)
	var second: int = host._critical_step(job, cache, 1)
	check(first == 1 and second == 1 and job.done and job.critical, "first ranked threat completes in two single-row slices")
	if not host.has_method("_critical_threat_probe_pending"):
		host.queue_free()
		await process_frame
		return
	var hints: Array = host._snapshot_critical_threat[21]
	check(hints[1].remaining == 3 and hints[2].remaining == 3 and hints[3].remaining == 3, "early detection preserves unvisited hints")
	# Stable first hint followed by critical second hint.
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	var later := before.duplicate(true)
	later.infected[300].health = 5.0
	var second_job: Dictionary = host._new_critical_job(before, later)
	second_job.peer_id = 21
	var visits := 0
	var initial: Dictionary = host.get_snapshot_critical_stats()
	while not second_job.done:
		visits += host._critical_step(second_job, cache, 1)
	var stats: Dictionary = host.get_snapshot_critical_stats()
	check(second_job.critical and visits == 4 and stats.threat_probes - initial.threat_probes == 2 and stats.actor_comparisons - initial.actor_comparisons == 2, "second ranked threat stops after two interleaved pairs")
	# Invalid first hint consumes just its probe, not a comparison.
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	var shifted := later.duplicate(true)
	shifted.infected[400].position = Vector3(80, 0, 0)
	var invalid: Dictionary = host._new_critical_job(before, shifted)
	invalid.peer_id = 21
	visits = 0
	while not invalid.done:
		visits += host._critical_step(invalid, cache, 1)
	check(invalid.critical and visits == 3 and not host._snapshot_critical_threat[21].any(func(h): return h.id == "400"), "invalid leading hint falls through immediately")
	# Cold index must still validate all baseline IDs before comparing.
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var cold: Dictionary = host._new_critical_job(before, after)
	cold.peer_id = 21
	var cold_cache := {}
	visits = 0
	while not cold.done:
		visits += host._critical_step(cold, cold_cache, 1)
	check(cold.critical and visits == 514 and cold_cache.infected.complete, "cold priority resumes after entire immutable index validation")
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	var malformed := before.duplicate(true)
	malformed.infected[511].id = malformed.infected[0].id
	var broken: Dictionary = host._new_critical_job(malformed, after)
	broken.peer_id = 21
	var bad_cache := {}
	initial = host.get_snapshot_critical_stats()
	while not broken.done:
		host._critical_step(broken, bad_cache, 64)
	check(not broken.critical and bad_cache.infected.records.is_empty() and host.get_snapshot_critical_stats().actor_comparisons == initial.actor_comparisons, "late duplicate rejects pending prioritized comparison")
	# Stable scan must also merge non-sorted priorities with samples.
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	host._snapshot_critical_strategy.erase(21)
	var stable: Dictionary = host._new_critical_job(before, before)
	stable.peer_id = 21
	initial = host.get_snapshot_critical_stats()
	while not stable.done:
		host._critical_step(stable, cache, 1)
	check(not stable.critical and host.get_snapshot_critical_stats().actor_comparisons - initial.actor_comparisons == 512, "complete scan compares every actor once with both priority sources")
	print("CRITICAL_INTERLEAVED_THREAT ", JSON.stringify({"first": first + second, "second": 4, "invalid_first": 3, "cold": visits}))
	host._teardown()
	host.queue_free()
	await process_frame

func critical_shifted_threat_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	before.infected[500].position = Vector3(5, 0, 0)
	before.infected[511].position = Vector3(5, 0, 0)
	var cache := {}
	host._critical_entities(before, before, cache)
	var supported: bool = host.get_snapshot_critical_stats().has("threat_shift_hits")
	var measured := []
	for offset in [-1, 1, -2, 2, -8]:
		var after := before.duplicate(true)
		var slot: int = 500 + offset
		var actor: Dictionary = after.infected[500]
		after.infected[500] = after.infected[slot]
		after.infected[slot] = actor
		actor.health = 5.0
		host._snapshot_critical_threat[21] = [{"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 3, "score": 2}]
		host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
		var job: Dictionary = host._new_critical_job(before, after)
		job.peer_id = 21
		var stats: Dictionary = host.get_snapshot_critical_stats()
		var visits := 0
		var bounded := true
		var steps := 0
		while not job.done and steps < 2048:
			var used: int = host._critical_step(job, cache, 1)
			visits += used
			bounded = bounded and used <= 1
			steps += 1
		measured.append(visits)
		check(job.done and job.critical and bounded, "shifted threat classification stays within one-row slices")
		if supported:
			var result: Dictionary = host.get_snapshot_critical_stats()
			var expected := 3 if offset == -1 else (4 if offset == 1 else (5 if offset == -2 else 6))
			if absi(offset) <= 2:
				check(visits == expected and result.threat_shift_hits - stats.threat_shift_hits == 1, "local shift recovered at expected bounded cost")
				check(host._snapshot_critical_threat[21][0].slot == slot, "recovered slot persists for next publication")
			else:
				check(result.threat_probes - stats.threat_probes == 5 and result.threat_shift_hits == stats.threat_shift_hits, "out-of-radius shift stops local search and falls back")
		print("CRITICAL_SHIFT_CASE ", JSON.stringify({"offset": offset, "visits": visits}))
	if not supported:
		check(false, "bounded local threat recovery exists")
		host.queue_free()
		await process_frame
		return
	# Reordering alone must not create a critical event.
	var stable := before.duplicate(true)
	var moved: Dictionary = stable.infected[500]
	stable.infected[500] = stable.infected[501]
	stable.infected[501] = moved
	host._snapshot_critical_threat[21] = [{"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 3, "score": 2}]
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var ordinary: Dictionary = host._new_critical_job(before, stable)
	ordinary.peer_id = 21
	var initial: Dictionary = host.get_snapshot_critical_stats()
	while not ordinary.done:
		host._critical_step(ordinary, cache, 64)
	check(not ordinary.critical and host.get_snapshot_critical_stats().actor_comparisons - initial.actor_comparisons == 512, "recovered stable actor compared exactly once")
	check(host._snapshot_critical_threat[21][0].slot == 501 and host._snapshot_critical_threat[21][0].remaining == 2, "stable recovery updates slot and consumes only one reuse")
	# Remembered slot beyond the shortened array can recover at its edge.
	var edge_before := before.duplicate(true)
	edge_before.infected[511].health = 10.0
	var edge_after := edge_before.duplicate(true)
	edge_after.infected.remove_at(510)
	edge_after.infected[510].health = 5.0
	host._snapshot_critical_threat[21] = [{"id": "511", "slot": 511, "at": Time.get_ticks_msec(), "remaining": 3, "score": 2}]
	host._snapshot_critical_strategy[21] = {"count": 511, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var edge: Dictionary = host._new_critical_job(edge_before, edge_after)
	edge.peer_id = 21
	var edge_cache := {}
	host._critical_entities(edge_before, edge_before, edge_cache)
	var edge_visits := 0
	while not edge.done:
		edge_visits += host._critical_step(edge, edge_cache, 1)
	check(edge.critical and edge_visits == 2, "shortened array recovers boundary slot without out-of-bounds visit")
	print("CRITICAL_SHIFT_RECOVERY ", JSON.stringify({"visits": measured, "edge_visits": edge_visits}))
	host._teardown()
	check(host.get_snapshot_critical_stats().threat_shift_probes == 0 and host.get_snapshot_critical_stats().threat_shift_hits == 0, "teardown resets shift telemetry")
	host.queue_free()
	await process_frame

func critical_threat_direction_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	before.infected[500].position = Vector3(5, 0, 0)
	before.infected[511].position = Vector3(5, 0, 0)
	var cache := {}
	host._critical_entities(before, before, cache)
	var current := before.duplicate(true)
	current.infected[500].health = 5.0
	host._snapshot_critical_threat[21] = [{"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 3, "score": 2}]
	var slot := 500
	var measured := []
	var scores := []
	var bounded := true
	for offset in [1, 1, 1, 1, -1, -1, -1, -1, 0]:
		var next: int = slot + offset
		var actor: Dictionary = current.infected[slot]
		current.infected[slot] = current.infected[next]
		current.infected[next] = actor
		slot = next
		host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
		var job: Dictionary = host._new_critical_job(before, current.duplicate(true))
		job.peer_id = 21
		var visits := 0
		while not job.done:
			var used: int = host._critical_step(job, cache, 1)
			bounded = bounded and used <= 1
			visits += used
		bounded = bounded and job.critical
		measured.append(visits)
		scores.append(host._snapshot_critical_threat[21][0].get("direction", 0))
	check(bounded, "direction learning preserves one-row slices and combat classification")
	check(measured == [4, 3, 3, 3, 4, 4, 4, 3, 2], "recurrent direction accelerates local search and reversal adapts")
	check(scores == [1, 2, 3, 3, 2, 1, 0, -1, -1], "bounded direction survives critical reinforcement and stationary observation")
	# A different recipient starts with the original search order.
	host._snapshot_critical_threat[22] = [{"id": "500", "slot": 500, "at": Time.get_ticks_msec(), "remaining": 3, "score": 1}]
	var shifted := before.duplicate(true)
	var actor: Dictionary = shifted.infected[500]
	shifted.infected[500] = shifted.infected[502]
	shifted.infected[502] = actor
	actor.health = 5.0
	host._snapshot_critical_threat[21][0].direction = 3
	for id in [21, 22]:
		host._snapshot_critical_strategy[id] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
		var job: Dictionary = host._new_critical_job(before, shifted)
		job.peer_id = id
		var visits := 0
		while not job.done:
			visits += host._critical_step(job, cache, 1)
		check(job.critical and visits == (5 if id == 21 else 6), "learned direction prioritizes two-slot displacement independently per recipient")
	# An expired hint cannot transfer direction into a new history entry.
	var learning: Dictionary = host._new_critical_job(before, before)
	learning.peer_id = 21
	learning.near_first = true
	host._snapshot_critical_threat[21][0].at = Time.get_ticks_msec() - 3000
	host._remember_critical_threat(learning, before.infected[500], 500)
	check(host._snapshot_critical_threat[21][0].get("direction", 0) == 0, "expired direction resets when identity is learned again")
	print("CRITICAL_THREAT_DIRECTION ", JSON.stringify({"visits": measured, "scores": scores}))
	host._teardown()
	host.queue_free()
	await process_frame

func critical_threat_stride_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	before.infected[480].position = Vector3(5, 0, 0)
	before.infected[511].position = Vector3(5, 0, 0)
	var cache := {}
	host._critical_entities(before, before, cache)
	var current := before.duplicate(true)
	current.infected[480].health = 5.0
	host._snapshot_critical_threat[21] = [{"id": "480", "slot": 480, "at": Time.get_ticks_msec(), "remaining": 3, "score": 2}]
	var slot := 480
	var measured := []
	var scores := []
	var bounded := true
	for offset in [2, 2, 2, 2, 1, 1, 1, 1, 0, -2]:
		var next: int = slot + offset
		var actor: Dictionary = current.infected[slot]
		current.infected[slot] = current.infected[next]
		current.infected[next] = actor
		slot = next
		host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
		var job: Dictionary = host._new_critical_job(before, current.duplicate(true))
		job.peer_id = 21
		var visits := 0
		var steps := 0
		while not job.done and steps < 2048:
			var used: int = host._critical_step(job, cache, 1)
			bounded = bounded and used <= 1
			visits += used
			steps += 1
		bounded = bounded and job.done and job.critical
		measured.append(visits)
		scores.append(host._snapshot_critical_threat[21][0].get("stride", 0))
	check(bounded, "stride learning preserves one-row slices and critical classification")
	check(measured == [6, 3, 3, 3, 5, 5, 5, 3, 2, 6], "repeated two-slot displacement is prioritized and shorter movement restores original order")
	check(scores == [1, 2, 3, 3, 2, 1, 0, -1, -1, 0], "bounded stride score survives reinforcement and stationary observation")
	print("CRITICAL_THREAT_STRIDE ", JSON.stringify({"visits": measured, "scores": scores}))
	if not host._snapshot_critical_threat[21][0].has("stride"):
		host.queue_free()
		await process_frame
		return
	# Both scores only reorder the same five slots. Exhaustive local tests
	# include opposite signs and distances, with an unchanged index.
	for direction in [-3, 3]:
		for stride in [-3, 3]:
			for offset in [-2, -1, 0, 1, 2]:
				var shifted := before.duplicate(true)
				var actor: Dictionary = shifted.infected[480]
				shifted.infected[480] = shifted.infected[480 + offset]
				shifted.infected[480 + offset] = actor
				actor.health = 5.0
				host._snapshot_critical_threat[21] = [{"id": "480", "slot": 480, "at": Time.get_ticks_msec(), "remaining": 3, "score": 1, "direction": direction, "stride": stride}]
				host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
				var job: Dictionary = host._new_critical_job(before, shifted)
				job.peer_id = 21
				var visits := 0
				while not job.done:
					visits += host._critical_step(job, cache, 1)
				check(job.critical and visits <= 6, "all direction and stride combinations retain every local candidate")
	var learned: Dictionary = host._snapshot_critical_threat[21][0]
	learned.at = Time.get_ticks_msec() - 3000
	var learning: Dictionary = host._new_critical_job(before, before)
	learning.peer_id = 21
	learning.near_first = true
	host._remember_critical_threat(learning, before.infected[480], 480)
	check(host._snapshot_critical_threat[21][0].stride == 0, "expired stride resets upon relearning")
	host._teardown()
	host.queue_free()
	await process_frame

func critical_shared_shift_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	var before := {"position": Vector3.ZERO, "infected": []}
	for i in range(512):
		before.infected.append({"id": str(i), "position": Vector3(20, 0, 0), "health": 10.0})
	for slot in [100, 200, 300, 400, 511]:
		before.infected[slot].position = Vector3(5, 0, 0)
	var cache := {}
	host._critical_entities(before, before, cache)
	var seed := []
	for i in range(4):
		var slot := 400 - i * 100
		seed.append({"id": str(slot), "slot": slot, "at": Time.get_ticks_msec(), "remaining": 3, "score": 4 - i})
	var shifted := before.duplicate(true)
	for slot in [100, 200, 300, 400]:
		var actor: Dictionary = shifted.infected[slot]
		shifted.infected[slot] = shifted.infected[slot + 2]
		shifted.infected[slot + 2] = actor
	shifted.infected[102].health = 5.0
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var job: Dictionary = host._new_critical_job(before, shifted)
	job.peer_id = 21
	var initial: Dictionary = host.get_snapshot_critical_stats()
	var visits := 0
	var bounded := true
	while not job.done:
		var used: int = host._critical_step(job, cache, 1)
		visits += used
		bounded = bounded and used <= 1
	print("CRITICAL_SHARED_SHIFT ", JSON.stringify({"visits": visits}))
	check(job.critical and bounded and visits == 15, "shared displacement accelerates four ranked threats under single-row budget")
	if not host.has_method("_critical_threat_offset"):
		host.queue_free()
		await process_frame
		return
	var stats: Dictionary = host.get_snapshot_critical_stats()
	check(stats.threat_shared_hits - initial.threat_shared_hits == 3 and stats.actor_comparisons - initial.actor_comparisons == 4, "three subsequent identities reuse validated displacement")
	var all_orders := true
	for direction in [-3, 0, 3]:
		for stride in [-3, 0, 3]:
			for shared in [-2, -1, 0, 1, 2]:
				var order := []
				for probe in range(5):
					order.append(host._critical_threat_offset({"direction": direction, "stride": stride}, probe, shared))
				all_orders = all_orders and order[0] == 0 and (shared == 0 or order[1] == shared)
				order.sort()
				all_orders = all_orders and order == [-2, -1, 0, 1, 2]
	check(all_orders, "all 45 ordering combinations preserve the five unique local slots")
	# Opposite shifts must remain detectable after the shared prediction misses.
	var mixed := before.duplicate(true)
	var first: Dictionary = mixed.infected[400]
	mixed.infected[400] = mixed.infected[402]
	mixed.infected[402] = first
	var second: Dictionary = mixed.infected[300]
	mixed.infected[300] = mixed.infected[298]
	mixed.infected[298] = second
	second.health = 5.0
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var opposite: Dictionary = host._new_critical_job(before, mixed)
	opposite.peer_id = 21
	visits = 0
	while not opposite.done:
		visits += host._critical_step(opposite, cache, 1)
	check(opposite.critical and visits <= 12 and host._snapshot_critical_threat[21].any(func(h): return h.id == "300" and h.slot == 298), "wrong shared direction falls back within the same bounded neighborhood")
	# A fully stable reordered publication must visit every identity once.
	shifted.infected[102].health = 10.0
	host._snapshot_critical_threat[21] = seed.duplicate(true)
	host._snapshot_critical_strategy[21] = {"count": 512, "observer": Vector3.ZERO, "near_first": true, "remaining": 3}
	var stable: Dictionary = host._new_critical_job(before, shifted)
	stable.peer_id = 21
	check(not stable.has("threat_shared_offset"), "new job never inherits shared offset")
	initial = host.get_snapshot_critical_stats()
	while not stable.done:
		host._critical_step(stable, cache, 64)
	check(not stable.critical and host.get_snapshot_critical_stats().actor_comparisons - initial.actor_comparisons == 512, "shared shift does not duplicate or omit stable actors")
	host._teardown()
	check(host.get_snapshot_critical_stats().threat_shared_hits == 0, "teardown resets shared shift telemetry")
	host.queue_free()
	await process_frame

func critical_snapshot_live_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var guest = script.new()
	root.add_child(host)
	root.add_child(guest)
	if not host.has_method("_critical_snapshot"):
		host.queue_free()
		guest.queue_free()
		await process_frame
		return
	var port := 46000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "critical-fixture", "127.0.0.1") == OK and guest.join("127.0.0.1", port, "critical-fixture") == OK, "critical fixture opens ENet session")
	var deadline := Time.get_ticks_msec() + 2500
	while (not guest.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(guest.active and host.peers.size() == 2, "critical fixture authenticates")
	if guest.active and host.peers.size() == 2:
		var id: int = guest._enet.get_unique_id()
		var received: Array = []
		guest.snapshot_received.connect(func(state): received.append(state.duplicate(true)))
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		host.send_snapshot(id, {"magazine": 4, "position": Vector3.ZERO})
		deadline = Time.get_ticks_msec() + 1500
		while (received.is_empty() or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(received.size() == 1 and host._snapshot_baseline.has(id), "critical fixture establishes acknowledged state")
		if received.size() == 1 and host._snapshot_baseline.has(id):
			var sent_at: int = host._snapshot_bandwidth[id].sent_at
			var ordinary_due := Time.get_ticks_msec() + 1200
			host._snapshot_next_send[id] = ordinary_due
			host.send_snapshot(id, {"magazine": 4, "position": Vector3.RIGHT})
			check(host._snapshot_pending.has(id) and not host.get_peer_snapshot_schedule(id).critical, "ordinary movement waits for configured byte cadence")
			host.send_snapshot(id, {"magazine": 3, "position": Vector3.RIGHT})
			deadline = ordinary_due
			while (received.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
				await process_frame
			var actual_sent: int = host._snapshot_bandwidth[id].sent_at
			check(received.size() == 2 and received.back().magazine == 3 and received.back().position == Vector3.RIGHT and host._snapshot_baseline.get(id) == received.back(), "critical coalesced state arrives exactly and is acknowledged")
			check(actual_sent >= sent_at + 150 and actual_sent < ordinary_due and host._snapshot_critical_boost_at.has(id), "critical live delivery advances byte cadence without bypassing nominal interval")
			print("CRITICAL_LIVE ", JSON.stringify({"ordinary_due_ms": ordinary_due - sent_at, "actual_send_ms": actual_sent - sent_at}))
	guest.queue_free()
	host.queue_free()
	await process_frame

func automatic_reconnect_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not client.has_method("is_reconnecting"):
		check(false, "automatic reconnect API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	check(not client.auto_reconnect, "automatic retry remains opt-in until scene integration")
	client.auto_reconnect = true
	var attempts: Array = []
	var resumed: Array = []
	var identities: Array = []
	var closed: Array = []
	var states: Array = []
	client.reconnecting.connect(func(attempt, delay): attempts.append([attempt, delay]))
	client.reconnected.connect(func(identity): resumed.append(identity))
	client.identity_ready.connect(func(identity): identities.append(identity))
	client.session_closed.connect(func(reason): closed.append(reason))
	client.snapshot_received.connect(func(state): states.append(state))
	var port := 35000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "resume-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "resume-fixture") == OK, "automatic reconnect fixture opens real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "automatic reconnect fixture authenticates")
	if client.active and host.peers.size() == 2:
		var credentials: Dictionary = client.get_local_credentials()
		var registry: Dictionary = host.export_identity_registry()
		var id: int = client._enet.get_unique_id()
		host.send_snapshot(id, {"revision": 9})
		deadline = Time.get_ticks_msec() + 1000
		while states.is_empty() and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 1, "initial private state received")
		var source = client._api
		client._transport_lost(source, "fixture interrupted link")
		check(client.is_reconnecting() and not client.active and attempts == [[1, 500]] and closed.is_empty(), "interruption schedules bounded retry instead of terminal closure")
		check(client.submit({"op": "reload"}) == ERR_UNAVAILABLE, "actions during interruption are rejected rather than replayed")
		deadline = Time.get_ticks_msec() + 3000
		while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(client.active and not client.is_reconnecting() and resumed == [credentials.identity] and identities.size() == 1 and closed.is_empty(), "automatic retry resumes without recreating local identity")
		check(client.get_local_credentials() == credentials and host.export_identity_registry() == registry, "automatic retry preserves credentials and persistent slot")
		if client.active and host.peers.size() == 2:
			id = client._enet.get_unique_id()
			host.send_snapshot(id, {"revision": 10})
			deadline = Time.get_ticks_msec() + 1000
			while states.size() < 2 and Time.get_ticks_msec() < deadline:
				await process_frame
			check(states.size() == 2 and states.back().revision == 10, "fresh private snapshot arrives after recovery")
			client._transport_lost(source, "obsolete transport event")
			check(client.active and not client.is_reconnecting(), "old transport cannot interrupt resumed session")
			client._transport_lost(client._api, "second interruption")
			client.close_session()
			check(not client.is_reconnecting() and not client.active and closed.size() == 1, "explicit leave cancels retry during backoff")
			client._process(0.0)
			check(client._api == null, "cancelled retry cannot reopen transport")
			deadline = Time.get_ticks_msec() + 1500
			while host.peers.size() != 1 and Time.get_ticks_msec() < deadline:
				await process_frame
			check(client.join("127.0.0.1", port, "resume-fixture", credentials.identity) == OK, "manual rejoin remains available after cancellation")
			deadline = Time.get_ticks_msec() + 2500
			while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
				await process_frame
			if client.active and host.peers.size() == 2:
				host.close_session()
				deadline = Time.get_ticks_msec() + 1500
				while client.active and Time.get_ticks_msec() < deadline:
					await process_frame
				check(not client.active and not client.is_reconnecting() and closed.size() == 2, "explicit host closure never starts automatic retry")
			else:
				check(false, "manual rejoin completes before host closure")
	host.queue_free()
	client.queue_free()
	await process_frame
	await _check_retry_limits(script)

func _check_retry_limits(script) -> void:
	var transport = script.new()
	root.add_child(transport)
	transport.auto_reconnect = true
	var attempts: Array = []
	var closed: Array = []
	transport.reconnecting.connect(func(attempt, delay): attempts.append([attempt, delay]))
	transport.session_closed.connect(func(reason): closed.append(reason))
	for i in range(5):
		transport._schedule_retry("fixture unavailable")
	check(attempts == [[1, 500], [2, 1000], [3, 2000], [4, 4000]], "retry backoff is capped at four attempts")
	check(not transport.is_reconnecting() and closed.size() == 1 and closed[0].contains("exhausted"), "exhaustion emits one terminal closure")
	transport._schedule_retry("fixture changed credentials")
	transport._resume_identity = "a".repeat(32)
	transport._process(0.0)
	check(not transport.is_reconnecting() and closed.size() == 2, "changed credentials cancel pending retry")
	# Exercise the actual acceptance parser with a changed host identity.
	var identity := "b".repeat(32)
	transport.local_identity = identity
	transport.reconnect_token = "c".repeat(64)
	transport._resume_identity = identity
	transport._resume_token_hash = transport.reconnect_token.sha256_text()
	transport._resume_host = "d".repeat(32)
	transport._resume_address = "127.0.0.1"
	transport._resume_port = 35999
	transport._schedule_retry("fixture changed host")
	var started: bool = transport._start_join("127.0.0.1", 35999) == OK
	check(started, "changed authority fixture starts transport")
	if started:
		transport._authenticate(1, JSON.stringify({"version": transport.PROTOCOL, "type": "accepted", "identity": identity, "token": "", "host_identity": "e".repeat(32)}).to_utf8_buffer())
		await process_frame
		await process_frame
		check(not transport.active and not transport.is_reconnecting() and closed.size() == 3 and closed.back().contains("authority changed"), "different host identity aborts automatic acceptance")
	transport.queue_free()
	await process_frame

func snapshot_delta_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not host.has_method("get_snapshot_traffic"):
		check(false, "snapshot delta API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	var port := 36000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "delta-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "delta-fixture") == OK, "delta fixture opens real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "delta fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var states: Array = []
		client.snapshot_received.connect(func(state):
			states.append(state.duplicate(true))
			if state.has("private"):
				state["private"].clear())
		var state := {"revision": 1, "private": {"map": "x".repeat(32000)}, "actors": [{"id": 7}], "obsolete": true}
		host.send_snapshot(id, state)
		var full_sequence: int = host._snapshot_inflight.get(id, 0)
		host._resync_snapshot(id, full_sequence)
		check(full_sequence > 0 and host._snapshot_inflight.get(id) == full_sequence and host.get_snapshot_traffic(id).get("full") == 1, "full packet cannot trigger a resync resend loop")
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 1 and host.get_snapshot_traffic(id).get("full") == 1, "first snapshot establishes a full acknowledged baseline")
		var previous_base: Dictionary = client._snapshot_received_state
		var previous_private: Dictionary = previous_base.get("private", {})
		state.revision = 2
		state.actors = []
		state.erase("obsolete")
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var stats: Dictionary = host.get_snapshot_traffic(id)
		check(states.size() == 2 and states.back() == state, "delta reconstructs unchanged private fields and removes obsolete values")
		check(stats.get("delta") == 1 and stats.get("bytes", 0) < stats.get("equivalent_full_bytes", 0) * 0.6, "two snapshots save more than forty percent of serialized bytes")
		print("DELTA_TRAFFIC ", JSON.stringify(stats))
		check(client._snapshot_received_state == state, "listener mutations cannot damage delta baseline")
		if client.has_method("get_snapshot_reconstruction_stats"):
			var reconstruction: Dictionary = client.get_snapshot_reconstruction_stats()
			check(reconstruction.full == 1 and reconstruction.delta == 1 and reconstruction.deep_copies == 2, "accepted delta needs only one whole-state deep copy")
			check(reconstruction.shared_fields == 1 and is_same(client._snapshot_received_state.private, previous_private), "unchanged nested private field reused without copying")
			check(previous_base.revision == 1 and previous_base.actors.size() == 1 and previous_base.has("obsolete") and previous_private.map.length() == 32000, "copy-on-write delta leaves previous baseline intact")
			reconstruction.deep_copies = -1
			check(client.get_snapshot_reconstruction_stats().deep_copies == 2, "reconstruction statistics are detached")
			print("RECONSTRUCTION_STATS ", JSON.stringify(client.get_snapshot_reconstruction_stats()))
		else:
			check(false, "copy-on-write reconstruction statistics API exists")
		state.revision = 3
		client._snapshot_received_sequence = 0
		client._snapshot_received_state.clear()
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 3 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 3 and states.back() == state and host.get_snapshot_traffic(id).get("full") == 2, "missing baseline requests and receives a fresh full snapshot")
		host._snapshot_full_at[id] = Time.get_ticks_msec() - host.FULL_SNAPSHOT_INTERVAL_MS
		state.revision = 4
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 4 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 4 and states.back() == state and host.get_snapshot_traffic(id).get("full") == 3, "periodic keyframe refreshes baseline")
		state = {"revision": 5}
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 5 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 5 and states.back() == state and host.get_snapshot_traffic(id).get("full") == 4, "small complete state wins over a larger delta")
		var accepted_sequence: int = client._snapshot_received_sequence
		client._packet(1, var_to_bytes({"type": "snapshot_delta", "sequence": accepted_sequence - 1, "base": accepted_sequence - 2, "changes": {"revision": -1}, "removed": []}))
		check(states.size() == 5 and client._snapshot_received_state == state, "stale delta cannot overwrite current state")
		client.close_session()
		deadline = Time.get_ticks_msec() + 1500
		while host.peers.has(id) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(not host._snapshot_baseline.has(id) and not host._snapshot_sent_state.has(id) and host.get_snapshot_traffic(id).is_empty(), "disconnect removes all private delta state")
	host.queue_free()
	client.queue_free()
	await process_frame

func entity_delta_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not host.has_method("_build_entity_patch"):
		check(false, "entity-aware replication API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	var infected: Array = []
	for i in range(120):
		infected.append({"id": "infected_%03d" % i, "position": Vector3(i, 0, i % 12), "health": 100, "active": true, "animation": "idle_south", "frame": 0, "velocity": Vector3.ZERO, "status": "idle"})
	var initial := {"revision": 1, "infected": infected, "survivors": [{"identity": "a", "health": 100}], "private": {"items": [1, 2, 3]}}
	var next := initial.duplicate(true)
	next.revision = 2
	next.infected[11].position += Vector3(0.5, 0, 0)
	next.infected[11].frame = 1
	next.infected[50].health = 73
	var delta: Dictionary = host._build_snapshot_delta(initial, next)
	check(delta.entities.has("infected") and not delta.changes.has("infected"), "changed infected collection uses entity-aware patch")
	var changed_fields: Dictionary = {}
	if delta.entities.has("infected"):
		var entity_patch: Dictionary = delta.entities.infected
		changed_fields = entity_patch.get("fields", {})
		if entity_patch.has("slots"):
			var slots: Variant = entity_patch.slots
			if slots is Array:
				slots = host._unpack_slot_batch(slots, initial.infected.size())
			for slot in slots:
				changed_fields[initial.infected[slot].id] = slots[slot]
		check(entity_patch.upserts.size() + changed_fields.size() == 2 and not entity_patch.has("order"), "only two changed infected records sent without repeating order")
		var restored: Dictionary = host._apply_entity_patch(initial.infected, delta.entities.infected, "id")
		check(restored.get("value") == next.infected, "entity patch restores exact complete infected array")
	var reordered: Array = next.infected.duplicate(true)
	reordered.remove_at(5)
	reordered.push_front(reordered.pop_back())
	reordered.append({"id": "new", "health": 100})
	var patch: Dictionary = host._build_entity_patch(next.infected, reordered, "id")
	check(patch.has("order") and host._apply_entity_patch(next.infected, patch, "id").get("value") == reordered, "entity addition removal and ordering reconstruct exactly")
	check(host._apply_entity_patch(next.infected, {"upserts": {}, "order": []}, "id").get("value") == [], "empty entity collection clears all old entities")
	check(host._apply_entity_patch(next.infected, {"upserts": {}, "order": ["infected_001", "infected_001"]}, "id").is_empty(), "duplicate identities in patch rejected")
	check(host._apply_entity_patch(next.infected, {"upserts": {}, "order": ["unknown"]}, "id").is_empty(), "missing entity in patch rejected")
	check(host._apply_entity_patch(next.infected, {"upserts": {"infected_001": {"id": "different"}}}, "id").is_empty(), "mismatched entity identity rejected")
	check(host._apply_entity_patch([{"id": 7}], {"upserts": {7: {"id": 7.0}}}, "id").is_empty(), "float cannot masquerade as integer identity")
	check(host._apply_entity_patch([{"id": "key"}], {"upserts": {"key": {"id": &"key"}}}, "id").is_empty(), "StringName cannot masquerade as String identity")
	var duplicated := {"infected": [{"id": "same"}, {"id": "same"}]}
	var fallback: Dictionary = host._build_snapshot_delta(initial, duplicated)
	check(fallback.entities.is_empty() and fallback.changes.get("infected") == duplicated.infected, "ambiguous identifiers fall back to complete array")
	var all_changed := next.duplicate(true)
	for record in all_changed.infected:
		record.health = 1
	var dense: Dictionary = host._build_snapshot_delta(next, all_changed, false)
	check(not dense.entities.has("infected") and dense.changes.get("infected") == all_changed.infected, "legacy dense changes fall back to smaller complete collection")
	var survivors: Array = []
	var weapons: Array = []
	for i in range(7):
		survivors.append({"identity": "%032x" % i, "health": 100, "position": Vector3(i, 0, 0)})
		weapons.append({"id": "weapon_%d" % i, "position": Vector3(i, 0, 0), "kind": "axe"})
	var other_before := {"survivors": survivors, "weapon_finds": weapons}
	var other_after := other_before.duplicate(true)
	other_after.survivors[0].health = 12
	other_after.weapon_finds.remove_at(1)
	var other: Dictionary = host._build_snapshot_delta(other_before, other_after)
	check(other.entities.has("survivors") and host._apply_entity_patch(survivors, other.entities.survivors, "identity").get("value") == other_after.survivors, "survivors use persistent identity for granular updates")
	check(other.entities.has("weapon_finds") and host._apply_entity_patch(weapons, other.entities.weapon_finds, "id").get("value") == other_after.weapon_finds, "collected weapon is removed without stale replica")
	var port := 37000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "entity-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "entity-fixture") == OK, "entity fixture opens real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "entity fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var states: Array = []
		client.snapshot_received.connect(func(state): states.append(state.duplicate(true)))
		host.send_snapshot(id, initial)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var first: Dictionary = host.get_snapshot_traffic(id)
		host.send_snapshot(id, next)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var second: Dictionary = host.get_snapshot_traffic(id)
		var incremental_bytes: int = second.get("bytes", 0) - first.get("bytes", 0)
		var full_bytes: int = second.get("equivalent_full_bytes", 0) - first.get("equivalent_full_bytes", 0)
		var legacy_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": {"revision": 2, "infected": next.infected}, "removed": []}
		var legacy_bytes := var_to_bytes(legacy_packet).size()
		print("ENTITY_TRAFFIC ", JSON.stringify({"incremental_bytes": incremental_bytes, "full_bytes": full_bytes, "v7_bytes": legacy_bytes, "entities": infected.size(), "changed": 2}))
		check(states.size() == 2 and states.back() == next, "live ENet delivers exact entity delta state")
		if host.has_method("_build_record_fields"):
			check(changed_fields.size() == 2 and var_to_bytes(client._snapshot_received_state) == var_to_bytes(next), "live property delta reconstructs exact private baseline")
			if host.has_method("_pack_record_fields"):
				check(changed_fields.get(next.infected[11].id) is Array and changed_fields.get(next.infected[50].id) is Array, "live ENet update uses numeric masks for both changed entities")
		check(incremental_bytes > 0 and incremental_bytes < legacy_bytes * 0.1 and full_bytes > incremental_bytes, "two changed infected use less than ten percent of V7 update bytes")
		next.revision = 3
		next.infected = reordered
		host.send_snapshot(id, next)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 3 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 3 and states.back() == next, "live membership changes retain exact entity order")
		var sequence: int = client._snapshot_received_sequence
		client._packet(1, var_to_bytes({"type": "snapshot_delta", "sequence": sequence + 1, "base": sequence, "changes": {}, "removed": [], "entities": {"infected": {"upserts": {}, "order": ["unknown"]}}}))
		check(client._snapshot_received_sequence == sequence and client._snapshot_received_state == next and states.size() == 3, "invalid entity patch leaves accepted baseline untouched")
		if client.has_method("get_snapshot_reconstruction_stats"):
			var retained: Dictionary = client._snapshot_received_state
			var stats_before: Dictionary = client.get_snapshot_reconstruction_stats()
			client._packet(1, var_to_bytes({"type": "snapshot_delta", "sequence": sequence + 1, "base": sequence, "changes": {}, "removed": ["private"], "entities": {"infected": {"upserts": {}, "order": ["unknown"]}}}))
			check(is_same(client._snapshot_received_state, retained) and retained.has("private") and client.get_snapshot_reconstruction_stats() == stats_before, "failed patch after removal commits neither state nor copy statistics")
			if host.has_method("_build_record_fields"):
				var target_id: String = next.infected[0].id
				client._packet(1, var_to_bytes({"type": "snapshot_delta", "sequence": sequence + 1, "base": sequence, "changes": {}, "removed": [], "entities": {"infected": {"upserts": {}, "fields": {target_id: {"changes": {"id": "forged"}, "removed": []}}}}}))
				check(is_same(client._snapshot_received_state, retained) and client._snapshot_received_sequence == sequence and states.size() == 3, "invalid property packet cannot commit or reach scene listener")
	host.queue_free()
	client.queue_free()
	await process_frame

# Reference V18 comparison path, instrumented to count serialized temporary
# bytes. This is not a wall-clock benchmark.
func _legacy_delta_encode(value: Variant, stats: Dictionary) -> PackedByteArray:
	var bytes := var_to_bytes(value)
	stats.encodes += 1
	stats.encoded_bytes += bytes.size()
	return bytes

func _legacy_delta_fixture(host: Node, before: Dictionary, after: Dictionary, stats: Dictionary) -> Dictionary:
	var changes := {}
	var removed := []
	var entities := {}
	for key in after:
		if before.has(key) and _legacy_delta_encode(before[key], stats) == _legacy_delta_encode(after[key], stats):
			continue
		if host.ENTITY_ID_FIELDS.has(key) and before.has(key):
			var field: String = host.ENTITY_ID_FIELDS[key]
			var old: Dictionary = host._entity_index(before[key], field)
			var current: Dictionary = host._entity_index(after[key], field)
			if not old.is_empty() and not current.is_empty():
				var upserts := {}
				for id in current.order:
					if not old.records.has(id) or _legacy_delta_encode(old.records[id], stats) != _legacy_delta_encode(current.records[id], stats):
						upserts[id] = current.records[id]
				var patch := {"upserts": upserts}
				if _legacy_delta_encode(old.order, stats) != _legacy_delta_encode(current.order, stats):
					patch["order"] = current.order
				if _legacy_delta_encode({key: patch}, stats).size() < _legacy_delta_encode({key: after[key]}, stats).size():
					entities[key] = patch
					continue
		changes[key] = after[key]
	for key in before:
		if not after.has(key):
			removed.append(key)
	return {"changes": changes, "removed": removed, "entities": entities}

func delta_build_optimization_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("get_delta_build_stats"):
		check(false, "optimized delta generation API exists")
		host.queue_free()
		await process_frame
		return
	var before := {"revision": 1, "infected": [], "private": {"items": [1, 2, 3]}, "obsolete": true}
	for i in range(180):
		before.infected.append(_pose_fixture("build_%03d" % i, float(i), true))
	var sparse := before.duplicate(true)
	sparse.revision = 2
	sparse.infected[5].health -= 1
	sparse.infected[90].position.x += 0.15
	var dense := sparse.duplicate(true)
	for actor in dense.infected:
		actor.position.x += 0.3
	dense.erase("obsolete")
	var legacy := {"encodes": 0, "encoded_bytes": 0}
	var first: Dictionary = host.get_delta_build_stats()
	var sparse_expected := _legacy_delta_fixture(host, before, sparse, legacy)
	var sparse_actual: Dictionary = host._build_snapshot_delta(before, sparse, false)
	check(var_to_bytes(sparse_actual) == var_to_bytes(sparse_expected), "sparse delta is byte-identical to V18 reference")
	var dense_expected := _legacy_delta_fixture(host, sparse, dense, legacy)
	var dense_actual: Dictionary = host._build_snapshot_delta(sparse, dense, false)
	check(var_to_bytes(dense_actual) == var_to_bytes(dense_expected), "dense fallback is byte-identical to V18 reference")
	var measured: Dictionary = host.get_delta_build_stats()
	var encoded: int = measured.encoded_bytes - first.encoded_bytes
	var calls: int = measured.encodes - first.encodes
	check(measured.reused_sizes - first.reused_sizes == 2, "both collection decisions reuse current encoded size")
	check(encoded < legacy.encoded_bytes and calls < legacy.encodes, "sparse and dense generation reduce temporary serialization bytes and calls")
	print("DELTA_BUILD_WORK ", JSON.stringify({"entities": 180, "v18_bytes": legacy.encoded_bytes, "v19_bytes": encoded, "v18_calls": legacy.encodes, "v19_calls": calls}))
	var tricky := [{"x": 1}, {"x": 1.0}, {"x": &"one"}, {"x": "one"}, {"x": -0.0}, {"x": 0.0}, {"x": {"a": 1, "b": 2}}, {"x": {"b": 2, "a": 1}}, {"x": PackedByteArray([1, 2])}]
	var exact := true
	for a in tricky:
		for b in tricky:
			if host._delta_value_equal(a.x, b.x) != (var_to_bytes(a.x) == var_to_bytes(b.x)):
				exact = false
	check(exact, "fast comparisons preserve serialized scalar types signed zero and dictionary order")
	var detached: Dictionary = host.get_delta_build_stats()
	detached.encodes = -1
	check(host.get_delta_build_stats().encodes >= 0, "generation counters are detached")
	host._teardown()
	check(host.get_delta_build_stats().builds == 0 and host.get_delta_build_stats().encoded_bytes == 0, "session teardown clears generation counters")
	host.queue_free()
	await process_frame

func property_delta_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_build_record_fields"):
		check(false, "property patch API exists")
		host.queue_free()
		await process_frame
		return
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		var record: Dictionary = _pose_fixture("property_%03d" % i, float(i), true)
		record["obsolete"] = "old"
		before.infected.append(record)
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
	after.infected[0].erase("obsolete")
	after.infected[0]["new_field"] = [1, 2]
	var legacy: Dictionary = host._build_snapshot_delta(before, after, false)
	var delta: Dictionary = host._build_snapshot_delta(before, after)
	check(delta.entities.has("infected") and delta.entities.infected.get("slots", delta.entities.infected.get("fields", {})).size() == 180 and delta.entities.infected.upserts.is_empty(), "dense movement transmits individual changed fields")
	var restored: Dictionary = host._apply_entity_patch(before.infected, delta.entities.infected, "id")
	check(var_to_bytes(restored.get("value")) == var_to_bytes(after.infected), "property patches preserve exact record types order additions and removals")
	check(before.infected[0].has("obsolete") and not before.infected[0].has("new_field"), "property reconstruction leaves previous records intact")
	var legacy_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": legacy.changes, "removed": legacy.removed, "entities": legacy.entities}
	var new_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities}
	var old_raw := var_to_bytes(legacy_packet)
	var new_raw := var_to_bytes(new_packet)
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size() and new_wire.size() < old_wire.size(), "property patch saves raw and compressed application bytes")
	print("PROPERTY_DELTA_BYTES ", JSON.stringify({"entities": 180, "v22_raw": old_raw.size(), "v23_raw": new_raw.size(), "v22_wire": old_wire.size(), "v23_wire": new_wire.size()}))
	var id: String = before.infected[0].id
	for invalid in [
		{"upserts": {}, "fields": {"missing": {"changes": {"health": 1}, "removed": []}}},
		{"upserts": {}, "fields": {id: {"changes": {"id": "other"}, "removed": []}}},
		{"upserts": {}, "fields": {id: {"changes": {}, "removed": ["id"]}}},
		{"upserts": {}, "fields": {id: {"changes": {}, "removed": ["obsolete", "obsolete"]}}},
		{"upserts": {}, "fields": {id: {"changes": {"obsolete": 1}, "removed": ["obsolete"]}}},
		{"upserts": {id: before.infected[0]}, "fields": {id: {"changes": {"health": 1}, "removed": []}}},
		{"upserts": {}, "fields": {id: {"changes": {"health": 1}, "removed": []}}, "order": []}
	]:
		check(host._apply_entity_patch(before.infected, invalid, "id").is_empty(), "invalid property patch rejected atomically")
	var reordered := {"id": id, "b": 2, "a": 1}
	check(host._build_record_fields({"id": id, "a": 1, "b": 2}, reordered, "id").is_empty(), "record key reorder requires full replacement")
	var exact_before := {"id": id, "health": 1, "offset": -0.0}
	var exact_after := {"id": id, "health": 1.0, "offset": 0.0}
	var partial: Dictionary = host._build_record_fields(exact_before, exact_after, "id")
	check(var_to_bytes(host._apply_record_fields(exact_before, partial, "id")) == var_to_bytes(exact_after), "property changes preserve integer float distinctions and signed zero")
	host.queue_free()
	await process_frame

func mask_delta_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_pack_record_fields"):
		check(false, "numeric property mask API exists")
		host.queue_free()
		await process_frame
		return
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("mask_%03d" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
		record.health -= 1
	var generic: Dictionary = host._build_snapshot_delta(before, after, true, false)
	var compact: Dictionary = host._build_snapshot_delta(before, after, true, true, true, false) if host.has_method("_pack_slot_batch") else host._build_snapshot_delta(before, after)
	var fields: Dictionary = compact.entities.infected.get("slots", compact.entities.infected.get("fields", {}))
	var numeric_count := 0
	for id in fields:
		if fields[id] is Array:
			numeric_count += 1
	check(numeric_count == 180, "frequent property changes use numeric masks for all moving infected")
	var rebuilt: Dictionary = host._apply_entity_patch(before.infected, compact.entities.infected, "id")
	check(var_to_bytes(rebuilt.get("value")) == var_to_bytes(after.infected), "numeric masks preserve exact entity values and order")
	var generic_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": generic.changes, "removed": generic.removed, "entities": generic.entities}
	var compact_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": compact.changes, "removed": compact.removed, "entities": compact.entities}
	var old_raw := var_to_bytes(generic_packet)
	var new_raw := var_to_bytes(compact_packet)
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size(), "numeric property masks reduce raw serialization bytes")
	print("MASK_DELTA_BYTES ", JSON.stringify({"entities": 180, "v23_raw": old_raw.size(), "v24_raw": new_raw.size(), "v23_wire": old_wire.size(), "v24_wire": new_wire.size()}))
	var base: Dictionary = before.infected[0]
	var changed: Dictionary = base.duplicate(true)
	changed.position.x += 0.25
	changed.frame = 2
	var partial: Dictionary = host._build_record_fields(base, changed, "id")
	var mask: Array = host._pack_record_fields(base, partial)
	check(mask[0] == ((1 << host.MASK_FIELDS.find("position")) | (1 << host.MASK_FIELDS.find("frame"))) and mask[1] == [changed.position, changed.frame], "bit positions determine canonical value order")
	changed["extension"] = [1, 2]
	check(host._pack_record_fields(base, host._build_record_fields(base, changed, "id")).is_empty(), "unknown property addition retains generic format")
	changed = base.duplicate(true)
	changed.erase("status")
	check(host._pack_record_fields(base, host._build_record_fields(base, changed, "id")).is_empty(), "property removal retains generic format")
	var absent := {"id": "absent"}
	var position_bit: int = 1 << int(host.MASK_FIELDS.find("position"))
	for invalid in [[0, []], [-1, []], [1 << host.MASK_FIELDS.size(), [1]], [position_bit, []], [position_bit, [Vector3.ZERO, 1]], [float(position_bit), [Vector3.ZERO]], [position_bit, "bad"]]:
		check(host._apply_record_fields(base, invalid, "id").is_empty(), "malformed numeric mask rejected")
	check(host._apply_record_fields(absent, [position_bit, [Vector3.ZERO]], "id").is_empty(), "numeric mask cannot add absent field")
	check(host._apply_record_fields(base, [position_bit, [Vector3.ZERO]], "position").is_empty(), "numeric mask cannot modify identity")
	check(base == before.infected[0] and base.health != after.infected[0].health, "mask reconstruction preserves previous state")
	host.queue_free()
	await process_frame

func indexed_delta_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not host.has_method("_index_field_patch"):
		check(false, "baseline slot patch API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("persistent_infected_%032x" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
	var legacy: Dictionary = host._build_snapshot_delta(before, after, true, true, false)
	var delta: Dictionary = host._build_snapshot_delta(before, after)
	var patch: Dictionary = host._build_snapshot_delta(before, after, true, true, true, false).entities.infected if host.has_method("_pack_slot_batch") else delta.entities.infected
	if host.has_method("_pack_slot_batch"):
		delta = host._build_snapshot_delta(before, after, true, true, true, false)
	check(patch.has("slots") and patch.slots.size() == 180 and not patch.has("fields"), "dense updates reference acknowledged baseline slots")
	var restored: Dictionary = host._apply_entity_patch(before.infected, patch, "id")
	check(var_to_bytes(restored.get("value")) == var_to_bytes(after.infected), "indexed fields reconstruct exact entity values and order")
	var legacy_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": legacy.changes, "removed": legacy.removed, "entities": legacy.entities}
	var new_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities}
	var old_raw := var_to_bytes(legacy_packet)
	var new_raw := var_to_bytes(new_packet)
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size(), "baseline indices reduce raw update size")
	print("INDEX_DELTA_BYTES ", JSON.stringify({"entities": 180, "v24_raw": old_raw.size(), "v25_raw": new_raw.size(), "v24_wire": old_wire.size(), "v25_wire": new_wire.size()}))
	var reordered: Array = after.infected.duplicate(true)
	reordered.remove_at(8)
	reordered.push_front(reordered.pop_back())
	reordered.append(_pose_fixture("new_infected", 12.0, false))
	var mixed: Dictionary = host._build_entity_patch(before.infected, reordered, "id")
	check(mixed.has("slots") and mixed.has("order") and mixed.upserts.has("new_infected") and var_to_bytes(host._apply_entity_patch(before.infected, mixed, "id").get("value")) == var_to_bytes(reordered), "slots resolve against old order across additions removals and reordering")
	var wrong_base: Array = before.infected.duplicate(true)
	wrong_base.push_front(wrong_base.pop_back())
	check(host._apply_entity_patch(wrong_base, patch, "id").is_empty(), "same-sized reordered baseline rejects indexed patch")
	var wrong_type: Array = before.infected.duplicate(true)
	wrong_type[0].id = StringName(wrong_type[0].id)
	check(host._apply_entity_patch(wrong_type, patch, "id").is_empty(), "typed baseline identity mismatch rejects indexed patch")
	for slot in [-1, 180, "1", 1.5]:
		var invalid := {"upserts": {}, "slots": {slot: patch.slots[0]}, "slot_base": patch.slot_base}
		check(host._apply_entity_patch(before.infected, invalid, "id").is_empty(), "out-of-range or non-integer slot rejected")
	var invalid_digest: Dictionary = patch.duplicate(true)
	invalid_digest.slot_base[0] ^= 1
	check(host._apply_entity_patch(before.infected, invalid_digest, "id").is_empty(), "corrupt baseline digest rejected")
	var conflict: Dictionary = patch.duplicate(true)
	conflict.upserts[before.infected[0].id] = before.infected[0]
	check(host._apply_entity_patch(before.infected, conflict, "id").is_empty(), "slot and full record conflict rejected")
	conflict = patch.duplicate(true)
	conflict.fields = {}
	check(host._apply_entity_patch(before.infected, conflict, "id").is_empty(), "mixed textual and indexed fields rejected")
	var sparse := before.duplicate(true)
	sparse.infected[0].health -= 1
	var small: Dictionary = host._build_entity_patch(before.infected, sparse.infected, "id")
	var textual: Dictionary = host._build_entity_patch(before.infected, sparse.infected, "id", true, true, false)
	check(var_to_bytes(small).size() <= var_to_bytes(textual).size() and host._apply_entity_patch(before.infected, small, "id").get("value") == sparse.infected, "sparse update selects a representation no larger than textual fields")
	var port := 42000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "slot-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "slot-fixture") == OK, "indexed fixture starts real ENet session")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "indexed fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var states: Array = []
		client.snapshot_received.connect(func(state): states.append(state.duplicate(true)))
		host.send_snapshot(id, before)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		host.send_snapshot(id, after)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 2 and states.back() == after and host.get_snapshot_traffic(id).get("delta") == 1, "indexed delta converges over ENet")
		var latest := after.duplicate(true)
		latest.revision = 3
		for record in latest.infected:
			record.position.x += 0.15
		# Keep the sequence but corrupt identity order in the private base.
		client._snapshot_received_state.infected.push_front(client._snapshot_received_state.infected.pop_back())
		host.send_snapshot(id, latest)
		deadline = Time.get_ticks_msec() + 2000
		while (states.size() < 3 or host._snapshot_inflight.has(id) or host._snapshot_pending.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 3 and states.back() == latest and host.get_snapshot_traffic(id).get("full") == 2 and client._snapshot_received_state == latest, "divergent indexed base triggers full repair without exposing incorrect state")
		if host.has_method("_pack_vector_difference") and states.size() == 3:
			var moved := latest.duplicate(true)
			moved.revision = 4
			for record in moved.infected:
				record.position.x += 0.125
			var candidate: Dictionary = host._build_snapshot_delta(latest, moved)
			check(candidate.entities.infected.slots.size() == 4, "live coordinate recovery fixture selects differential format")
			client._snapshot_received_state.infected[0].position.x += 10
			host.send_snapshot(id, moved)
			deadline = Time.get_ticks_msec() + 2000
			while (states.size() < 4 or host._snapshot_inflight.has(id) or host._snapshot_pending.has(id)) and Time.get_ticks_msec() < deadline:
				await process_frame
			check(states.size() == 4 and states.back() == moved and host.get_snapshot_traffic(id).get("full") == 3 and client._snapshot_received_state == moved, "coordinate divergence triggers full ENet repair before listener delivery")
	host.queue_free()
	client.queue_free()
	await process_frame

func grouped_delta_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_pack_slot_batch"):
		check(false, "grouped slot codec exists")
		host.queue_free()
		await process_frame
		return
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("persistent_infected_%032x" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
	var previous: Dictionary = host._build_snapshot_delta(before, after, true, true, true, false)
	var delta: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, false, false) if host.has_method("_pack_slot_runs") else host._build_snapshot_delta(before, after, true, true, true, true, false)
	var patch: Dictionary = delta.entities.infected
	check(patch.slots is Array and patch.slots[0].size() == 180 * 6 and patch.slots[1].size() == 360, "grouped headers and typed values encode 180 records")
	check(host._unpack_slot_batch(patch.slots, 180) == previous.entities.infected.slots, "grouped decoder reconstructs original slot map")
	check(var_to_bytes(host._apply_entity_patch(before.infected, patch, "id").get("value")) == var_to_bytes(after.infected), "grouped patch restores exact record bytes")
	var old_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": previous.changes, "removed": previous.removed, "entities": previous.entities})
	var new_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities})
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size(), "grouped slots reduce serialized bytes")
	print("GROUPED_DELTA_BYTES ", JSON.stringify({"entities": 180, "v25_raw": old_raw.size(), "v26_raw": new_raw.size(), "v25_wire": old_wire.size(), "v26_wire": new_wire.size()}))
	var header: PackedByteArray = patch.slots[0]
	var values: Array = patch.slots[1]
	check(host._unpack_slot_batch([header.slice(0, header.size() - 1), values], 180).is_empty(), "truncated header rejected")
	check(host._unpack_slot_batch([header, values.slice(0, values.size() - 1)], 180).is_empty(), "missing value rejected")
	var extra := values.duplicate()
	extra.append(0)
	check(host._unpack_slot_batch([header, extra], 180).is_empty(), "trailing value rejected")
	for mode in range(4):
		var corrupted := header.duplicate()
		match mode:
			0: corrupted.encode_u16(6, 0)
			1: corrupted.encode_u16(0, 180)
			2: corrupted.encode_u32(2, 0)
			3: corrupted.encode_u32(2, 1 << 20)
		var invalid := patch.duplicate()
		invalid.slots = [corrupted, values]
		check(host._apply_entity_patch(before.infected, invalid, "id").is_empty(), "invalid grouped slot or mask rejected atomically")
	var extended := after.duplicate(true)
	extended.infected[0]["extension"] = [1, 2]
	var generic: Dictionary = host._build_snapshot_delta(before, extended)
	check(generic.entities.infected.slots is Dictionary and var_to_bytes(host._apply_entity_patch(before.infected, generic.entities.infected, "id").get("value")) == var_to_bytes(extended.infected), "mixed unknown property retains generic indexed encoding")
	var exact_slots := {0: [3, [Vector3(-0.0, 1.25, -4.5), 2147483648]], 1: [2, [1.0]]}
	var exact_batch: Array = host._pack_slot_batch(exact_slots)
	check(var_to_bytes(host._unpack_slot_batch(exact_batch, 2)) == var_to_bytes(exact_slots), "grouped values preserve signed zero vector and numeric types")
	host.queue_free()
	await process_frame

func numeric_delta_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_pack_numeric_values"):
		check(false, "specialized numeric codec exists")
		host.queue_free()
		await process_frame
		return
	var values := [null, false, true, -2147483648, 2147483647, 2147483648, -2147483649, -9223372036854775807 - 1, 9223372036854775807, -0.0, 0.0, 1.0, 0.1, 1.0e200, 1.0e-200, Vector2(-0.0, 2.25), Vector3(0.15, -0.0, 123.5)]
	var encoded: PackedByteArray = host._pack_numeric_values(values)
	var decoded: Dictionary = host._unpack_numeric_values(encoded, values.size())
	check(var_to_bytes(decoded.get("values")) == var_to_bytes(values), "numeric codec preserves exact scalar and vector bytes including signed zero")
	check(host._pack_numeric_values([0.1])[0] == host.SLOT_FLOAT64 and host._pack_numeric_values([0.5])[0] == host.SLOT_FLOAT32, "float width chosen without precision loss")
	check(host._pack_numeric_values(["unsupported"]).is_empty() and host._pack_numeric_values([INF]).is_empty() and host._pack_numeric_values([Vector3(NAN, 0, 0)]).is_empty(), "unsupported or nonfinite values reject numeric encoding")
	check(host._unpack_numeric_values(encoded.slice(0, encoded.size() - 1), values.size()).is_empty(), "truncated numeric payload rejected")
	check(host._unpack_numeric_values(encoded, values.size() - 1).is_empty() and host._unpack_numeric_values(encoded, values.size() + 1).is_empty(), "numeric decoder rejects incorrect counts and trailing bytes")
	check(host._unpack_numeric_values(PackedByteArray([255]), 1).is_empty(), "unknown numeric tag rejected")
	var nonfinite := PackedByteArray()
	nonfinite.resize(9)
	nonfinite[0] = host.SLOT_FLOAT64
	nonfinite.encode_double(1, INF)
	check(host._unpack_numeric_values(nonfinite, 1).is_empty(), "numeric decoder rejects infinity")
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("persistent_infected_%032x" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
	var previous: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, false, false) if host.has_method("_pack_slot_runs") else host._build_snapshot_delta(before, after, true, true, true, true, false)
	var delta: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, true, false) if host.has_method("_pack_slot_runs") else host._build_snapshot_delta(before, after)
	var patch: Dictionary = delta.entities.infected
	check(patch.slots is Array and patch.slots[1] is PackedByteArray, "numeric specialization selected for dense movement")
	check(var_to_bytes(host._apply_entity_patch(before.infected, patch, "id").get("value")) == var_to_bytes(after.infected), "numeric entity patch reconstructs exact records")
	var old_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": previous.changes, "removed": previous.removed, "entities": previous.entities})
	var new_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities})
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size(), "specialized numeric values reduce serialized bytes")
	print("NUMERIC_DELTA_BYTES ", JSON.stringify({"entities": 180, "v26_raw": old_raw.size(), "v27_raw": new_raw.size(), "v26_wire": old_wire.size(), "v27_wire": new_wire.size()}))
	var mixed := after.duplicate(true)
	mixed.infected[0].status = "changed"
	var generic: Dictionary = host._build_snapshot_delta(before, mixed)
	check(generic.entities.infected.slots[1] is Array and var_to_bytes(host._apply_entity_patch(before.infected, generic.entities.infected, "id").get("value")) == var_to_bytes(mixed.infected), "string values retain exact grouped Variant encoding")
	var corrupt := patch.duplicate(true)
	corrupt.slots[1][0] = 255
	check(host._apply_entity_patch(before.infected, corrupt, "id").is_empty(), "invalid numeric stream rejected without changing base")
	host.queue_free()
	await process_frame

func compact_integer_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not "SLOT_VARINT" in host:
		check(false, "compact integer codec exists")
		host.queue_free()
		await process_frame
		return
	var boundaries := [-9223372036854775807 - 1, -2147483649, -1048577, -1048576, -8193, -8192, -65, -64, -1, 0, 1, 63, 64, 8191, 8192, 1048575, 1048576, 2147483648, 9223372036854775807]
	var packed: PackedByteArray = host._pack_numeric_values(boundaries)
	check(var_to_bytes(host._unpack_numeric_values(packed, boundaries.size()).get("values")) == var_to_bytes(boundaries), "zigzag integers preserve signed boundaries and 64-bit extremes")
	check(host._pack_numeric_values([-64]).size() == 2 and host._pack_numeric_values([63]).size() == 2 and host._pack_numeric_values([64]).size() == 3 and host._pack_numeric_values([8192]).size() == 4, "variable integers use canonical one to three payload bytes")
	check(host._pack_numeric_values([1048576]).size() == 5 and host._pack_numeric_values([2147483648]).size() == 9, "large integers retain fixed width fallback")
	var repeated: Array = []
	for i in range(600):
		repeated.append(true)
	for i in range(300):
		repeated.append(3)
	for i in range(4):
		repeated.append(null)
	repeated.append_array([0, false, 0.0, -0.0, 1, true, 1.0])
	var old_stream: PackedByteArray = host._pack_numeric_values(repeated, false)
	var new_stream: PackedByteArray = host._pack_numeric_values(repeated)
	check(var_to_bytes(host._unpack_numeric_values(new_stream, repeated.size()).get("values")) == var_to_bytes(repeated), "scalar runs split at bounded count and retain distinct types")
	check(new_stream.size() < old_stream.size() / 10, "long scalar runs eliminate redundant values")
	print("SCALAR_RUN_BYTES ", JSON.stringify({"values": repeated.size(), "v27": old_stream.size(), "v28": new_stream.size()}))
	for invalid in [[host.SLOT_VARINT, 128], [host.SLOT_VARINT, 128, 0], [host.SLOT_VARINT, 128, 128, 128, 1], [host.SLOT_REPEAT, 3], [host.SLOT_TRUE, host.SLOT_REPEAT], [host.SLOT_TRUE, host.SLOT_REPEAT, 2], [host.SLOT_TRUE, host.SLOT_REPEAT, 255]]:
		check(host._unpack_numeric_values(PackedByteArray(invalid), 4).is_empty(), "invalid variable integer or repeat stream rejected")
	var floating: PackedByteArray = host._pack_numeric_values([0.5])
	floating.append_array(PackedByteArray([host.SLOT_REPEAT, 3]))
	check(host._unpack_numeric_values(floating, 4).is_empty(), "repeat cannot expand floating point tokens")
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("persistent_infected_%032x" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
	var delta: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, true, false) if host.has_method("_pack_slot_runs") else host._build_snapshot_delta(before, after)
	var patch: Dictionary = delta.entities.infected
	check(patch.slots is Array and patch.slots[1] is PackedByteArray, "compact stream selected for moving horde")
	var flat: Array = []
	for slot in host._unpack_slot_batch(patch.slots, 180).values():
		flat.append_array(slot[1])
	var previous := delta.duplicate(true)
	previous.entities.infected.slots[1] = host._pack_numeric_values(flat, false)
	var old_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": previous.changes, "removed": previous.removed, "entities": previous.entities})
	var new_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities})
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size() and var_to_bytes(host._apply_entity_patch(before.infected, patch, "id").get("value")) == var_to_bytes(after.infected), "variable integer horde patch is smaller and exact")
	print("VARINT_DELTA_BYTES ", JSON.stringify({"entities": 180, "v27_raw": old_raw.size(), "v28_raw": new_raw.size(), "v27_wire": old_wire.size(), "v28_wire": new_wire.size()}))
	host.queue_free()
	await process_frame

func slot_run_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_pack_slot_runs"):
		check(false, "slot run codec exists")
		host.queue_free()
		await process_frame
		return
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("persistent_infected_%032x" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.15
		record.frame = 1
	var previous: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, true, false)
	var delta: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, true, true, false) if host.has_method("_pack_vector_difference") else host._build_snapshot_delta(before, after)
	var patch: Dictionary = delta.entities.infected
	check(patch.slots is Array and patch.slots.size() == 3 and patch.slots[0].size() == 8 and patch.slots[0].decode_u16(2) == 180, "180 identical consecutive masks collapse to one run")
	check(host._expand_slot_runs(patch.slots[0], 180) == previous.entities.infected.slots[0], "run expansion reproduces fixed headers")
	check(var_to_bytes(host._apply_entity_patch(before.infected, patch, "id").get("value")) == var_to_bytes(after.infected), "run-coded delta reconstructs exact records")
	var old_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": previous.changes, "removed": previous.removed, "entities": previous.entities})
	var new_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities})
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size(), "run headers reduce raw snapshot bytes")
	print("SLOT_RUN_BYTES ", JSON.stringify({"entities": 180, "v28_raw": old_raw.size(), "v29_raw": new_raw.size(), "v28_wire": old_wire.size(), "v29_wire": new_wire.size()}))
	var slots := {0: [1, [Vector3.ZERO]], 1: [1, [Vector3.RIGHT]], 2: [2, [10]], 4: [2, [20]], 5: [2, [30]]}
	var grouped: Array = host._pack_slot_batch(slots)
	var runs: PackedByteArray = host._pack_slot_runs(grouped[0])
	check(runs.size() == 24 and host._unpack_slot_batch([runs, grouped[1], 1], 6) == slots, "gaps and differing masks split runs without changing value order")
	for mode in range(5):
		var invalid := runs.duplicate()
		match mode:
			0: invalid.encode_u16(2, 0)
			1: invalid.encode_u16(2, 65535)
			2: invalid.encode_u16(8, 1)
			3: invalid.encode_u32(4, 0)
			4: invalid.encode_u32(4, 1 << 20)
		check(host._unpack_slot_batch([invalid, grouped[1], 1], 6).is_empty(), "invalid count overlap or mask rejected")
	check(host._unpack_slot_batch([runs.slice(0, runs.size() - 1), grouped[1], 1], 6).is_empty(), "truncated run header rejected")
	check(host._unpack_slot_batch([runs, grouped[1], 2], 6).is_empty(), "unknown run format rejected")
	var huge := PackedByteArray()
	huge.resize(8)
	huge.encode_u16(2, 4096)
	huge.encode_u32(4, 7)
	check(host._expand_slot_runs(huge, 4096).is_empty(), "run expansion respects value budget before allocation")
	var sparse := before.duplicate(true)
	for i in range(0, 180, 3):
		sparse.infected[i].health -= 1
	var sparse_patch: Dictionary = host._build_entity_patch(before.infected, sparse.infected, "id")
	check(sparse_patch.slots is Array and sparse_patch.slots.size() == 2 and host._apply_entity_patch(before.infected, sparse_patch, "id").get("value") == sparse.infected, "nonconsecutive changes retain smaller fixed headers")
	host.queue_free()
	await process_frame

func differential_vector_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_pack_vector_difference"):
		check(false, "exact vector differential codec exists")
		host.queue_free()
		await process_frame
		return
	var bases := [Vector3(10, 0, 3), Vector2(-5, 9), Vector3(1, 2, 3), Vector3(0.0, 1, 0), Vector3(1.0e20, 0, 0), null, null]
	var values := [Vector3(10.125, 0, 3), Vector2(-5, 8.75), Vector3(2, 3, 4), Vector3(-0.0, 1, 0), Vector3(1, 0, 0), 4, true]
	var encoded: PackedByteArray = host._pack_numeric_values(values, true, bases)
	check(var_to_bytes(host._unpack_numeric_values(encoded, values.size(), bases).get("values")) == var_to_bytes(values), "vector differences preserve exact values including fallback and signed zero")
	check(host._pack_vector_difference(bases[0], values[0]).size() == 6 and host._pack_vector_difference(bases[1], values[1]).size() == 6, "single changed axis uses six bytes")
	check(host._pack_vector_difference(bases[2], values[2]).is_empty() and host._pack_vector_difference(bases[4], values[4]).is_empty(), "dense or inexact vector difference uses absolute value")
	var one: PackedByteArray = host._pack_vector_difference(bases[0], values[0])
	check(host._unpack_numeric_values(one, 1).is_empty() and host._unpack_numeric_values(one, 1, [null]).is_empty(), "differential token requires a matching vector reference")
	check(host._unpack_numeric_values(one.slice(0, 5), 1, [bases[0]]).is_empty(), "truncated vector difference rejected")
	var invalid := one.duplicate()
	invalid[1] = 8
	check(host._unpack_numeric_values(invalid, 1, [bases[0]]).is_empty(), "out-of-range vector axis rejected")
	invalid = one.duplicate()
	invalid.encode_float(2, INF)
	check(host._unpack_numeric_values(invalid, 1, [bases[0]]).is_empty(), "nonfinite vector difference rejected")
	var before := {"infected": [], "revision": 1}
	for i in range(180):
		before.infected.append(_pose_fixture("persistent_infected_%032x" % i, float(i), true))
	var after := before.duplicate(true)
	after.revision = 2
	for record in after.infected:
		record.position.x += 0.125
		record.frame = 1
	var previous: Dictionary = host._build_snapshot_delta(before, after, true, true, true, true, true, true, false)
	var delta: Dictionary = host._build_snapshot_delta(before, after)
	var patch: Dictionary = delta.entities.infected
	check(patch.slots is Array and patch.slots.size() == 4, "dense one-axis movement selects differential stream")
	check(var_to_bytes(host._apply_entity_patch(before.infected, patch, "id").get("value")) == var_to_bytes(after.infected), "differential entity patch reconstructs exact snapshot")
	var wrong := before.duplicate(true)
	wrong.infected[0].position.x += 1
	check(host._apply_entity_patch(wrong.infected, patch, "id").is_empty(), "vector reference digest detects divergent coordinates with identical identities")
	var old_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": previous.changes, "removed": previous.removed, "entities": previous.entities})
	var new_raw := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": delta.changes, "removed": delta.removed, "entities": delta.entities})
	var old_wire: PackedByteArray = host._pack_snapshot_bytes(old_raw)
	var new_wire: PackedByteArray = host._pack_snapshot_bytes(new_raw)
	check(new_raw.size() < old_raw.size(), "differential vectors reduce serialized bytes")
	print("VECTOR_DIFF_BYTES ", JSON.stringify({"entities": 180, "v29_raw": old_raw.size(), "v30_raw": new_raw.size(), "v29_wire": old_wire.size(), "v30_wire": new_wire.size()}))
	host.queue_free()
	await process_frame

func wire_selection_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("_choose_snapshot_wire"):
		check(false, "bounded final wire selection exists")
		host.queue_free()
		await process_frame
		return
	# A short delta below the compression threshold may be larger on the
	# wire than a highly compressible complete state.
	var state := {"revision": 2, "stable": "a".repeat(16000), "changed": "a".repeat(640)}
	var full := var_to_bytes({"type": "snapshot", "sequence": 2, "data": state})
	var delta := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": {"revision": 2, "changed": state.changed}, "removed": []})
	var raw_wire: PackedByteArray = host._pack_snapshot_bytes(delta)
	var full_wire: PackedByteArray = host._pack_snapshot_bytes(full)
	check(delta.size() < full.size() and raw_wire.size() > full_wire.size() + 64, "fixture reverses raw and final wire size ranking")
	host._host_frame_ms = 16.0
	var selection: Dictionary = host._choose_snapshot_wire(full, delta, Time.get_ticks_usec())
	check(not selection.delta and selection.wire == full_wire and host.get_snapshot_selection_stats().wins == 1, "wire comparison chooses larger raw full state when compressed envelope is smaller")
	check(host.get_snapshot_selection_stats().bytes_saved == raw_wire.size() - full_wire.size(), "wire savings counter measures actual selected envelope")
	print("WIRE_SELECTION_BYTES ", JSON.stringify({"v30_wire": raw_wire.size(), "v31_wire": selection.wire.size(), "full_raw": full.size(), "delta_raw": delta.size()}))
	selection = host._choose_snapshot_wire(full, delta, Time.get_ticks_usec())
	check(selection.delta and selection.wire == raw_wire and host.get_snapshot_selection_stats().comparisons == 1, "only one additional compression per process frame")
	await process_frame
	await process_frame
	host._host_frame_ms = 40.0
	selection = host._choose_snapshot_wire(full, delta, Time.get_ticks_usec())
	check(selection.delta and host.get_snapshot_selection_stats().comparisons == 1, "slow frame skips optional compression")
	host._host_frame_ms = 16.0
	selection = host._choose_snapshot_wire(full, delta, Time.get_ticks_usec() - 10000)
	check(selection.delta and host.get_snapshot_selection_stats().comparisons == 1, "elapsed build budget skips alternate compression")
	var oversized := var_to_bytes({"type": "snapshot", "sequence": 2, "data": {"blob": "a".repeat(70000)}})
	selection = host._choose_snapshot_wire(oversized, delta, Time.get_ticks_usec())
	check(selection.delta and host.get_snapshot_selection_stats().comparisons == 1, "large alternate payload exceeds comparison budget")
	var tiny := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": {}, "removed": []})
	selection = host._choose_snapshot_wire(full, tiny, Time.get_ticks_usec())
	check(selection.delta and selection.wire == tiny and host.get_snapshot_selection_stats().comparisons == 1, "small primary packet skips needless extra compression")
	selection = host._choose_snapshot_wire(full, PackedByteArray(), Time.get_ticks_usec())
	check(not selection.delta and selection.wire == full_wire and host.get_snapshot_selection_stats().comparisons == 1, "mandatory full snapshots bypass selection")
	var detached: Dictionary = host.get_snapshot_selection_stats()
	detached.wins = -1
	check(host.get_snapshot_selection_stats().wins == 1, "selection telemetry is detached")
	host._teardown()
	check(host.get_snapshot_selection_stats().comparisons == 0 and not host._host_snapshot_compared, "teardown clears comparison budget and telemetry")
	var client = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(client)
	var port := 43000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "wire-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "wire-fixture") == OK, "wire selection fixture connects real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "wire selection fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		var states: Array = []
		client.snapshot_received.connect(func(value): states.append(value.duplicate(true)))
		var initial := {"revision": 1, "stable": state.stable, "changed": ""}
		host.send_snapshot(id, initial)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 1 and host._snapshot_baseline.get(id) == initial, "initial state establishes acknowledged base")
		host._host_frame_ms = 16.0
		host._host_snapshot_usec = 0
		host._snapshot_next_send.erase(id)
		host._host_snapshot_compared = false
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or host._snapshot_inflight.has(id) or host._snapshot_pending.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 2 and states.back() == state and host._snapshot_baseline.get(id) == state and client._snapshot_received_state == state, "wire selection publishes exact state and confirms matching base over ENet")
		var traffic: Dictionary = host.get_snapshot_traffic(id)
		var selected_stats: Dictionary = host.get_snapshot_selection_stats()
		check((selected_stats.wins == 1 and traffic.full == 2 and traffic.delta == 0) or (selected_stats.wins == 0 and traffic.full == 1 and traffic.delta == 1), "acknowledged packet type matches adaptive selection even under load")
		print("WIRE_SELECTION_LIVE ", JSON.stringify({"full": traffic.full, "delta": traffic.delta, "selection": selected_stats}))
	client.queue_free()
	host.queue_free()
	await process_frame

func selection_learning_checks() -> void:
	var host = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(host)
	if not host.has_method("get_peer_snapshot_selection_stats"):
		check(false, "recipient compression learning exists")
		host.queue_free()
		await process_frame
		return
	host.peers[21] = "first"
	host.peers[22] = "second"
	var random := RandomNumberGenerator.new()
	random.seed = 16032
	var entropy := PackedByteArray()
	entropy.resize(16000)
	for i in range(entropy.size()):
		entropy[i] = random.randi_range(0, 255)
	var full := var_to_bytes({"type": "snapshot", "sequence": 2, "data": {"stable": entropy, "changed": "a".repeat(640)}})
	var delta := var_to_bytes({"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": {"changed": "a".repeat(640)}, "removed": []})
	var winning_full := var_to_bytes({"type": "snapshot", "sequence": 2, "data": {"stable": "a".repeat(16000), "changed": "a".repeat(640)}})
	check(host._pack_snapshot_bytes(full).size() > delta.size() and host._pack_snapshot_bytes(winning_full).size() < delta.size() - 64, "learning fixture supplies losing and winning alternatives")
	var exact := true
	for i in range(24):
		await process_frame
		host._host_frame_ms = 16.0
		host._host_snapshot_usec = 0
		var selection: Dictionary = host._choose_snapshot_wire(full, delta, Time.get_ticks_usec(), 21)
		exact = exact and selection.delta and selection.wire == delta
	var history: Dictionary = host.get_peer_snapshot_selection_stats(21)
	check(exact and history.samples + history.learned_skips == 24 and history.wins == 0, "learning preserves original representation on losing alternatives")
	check(history.samples >= 4 and history.samples <= 5 and history.learned_skips >= 19, "repeated misses suppress most optional comparisons with bounded reprobes")
	check(host.get_peer_snapshot_selection_stats(22).is_empty(), "learning does not leak across recipients")
	print("SELECTION_LEARNING ", JSON.stringify({"opportunities": 24, "comparisons": history.samples, "learned_skips": history.learned_skips, "remaining": history.remaining}))
	await process_frame
	host._host_frame_ms = 16.0
	var other: Dictionary = host._choose_snapshot_wire(winning_full, delta, Time.get_ticks_usec(), 22)
	check(not other.delta and host.get_peer_snapshot_selection_stats(22).wins == 1, "another recipient can immediately discover profitable compression")
	var remaining: int = history.remaining
	await process_frame
	host._host_frame_ms = 40.0
	host._choose_snapshot_wire(full, delta, Time.get_ticks_usec(), 21)
	check(host.get_peer_snapshot_selection_stats(21).remaining == remaining, "global load skip does not consume learning probe interval")
	# Change the compressibility without changing the size regime; the
	# bounded probe must eventually detect it and restore full effort.
	var recovered := false
	for i in range(16):
		await process_frame
		host._host_frame_ms = 16.0
		var selection: Dictionary = host._choose_snapshot_wire(winning_full, delta, Time.get_ticks_usec(), 21)
		if not selection.delta:
			recovered = true
			break
	history = host.get_peer_snapshot_selection_stats(21)
	check(recovered and history.wins == 1 and history.remaining == 0 and history.misses == 0, "periodic probe recovers when similar-sized content becomes compressible")
	var policy: Dictionary = host._selection_history_for(21, true, delta.size(), delta.size(), full.size())
	for i in range(3):
		host._record_selection_result(policy, false, 700, 0)
	check(policy.remaining == 15, "expensive unproductive comparisons increase backoff")
	var changed: Dictionary = host._selection_history_for(21, true, delta.size() * 3, delta.size(), full.size())
	check(changed.remaining == 0 and changed.misses == 0, "major size regime change immediately clears backoff")
	var detached: Dictionary = host.get_peer_snapshot_selection_stats(21)
	detached.shape[0] = -1
	check(host.get_peer_snapshot_selection_stats(21).shape[0] > 0, "per-recipient telemetry is deeply detached")
	host._disconnected(21)
	check(host.get_peer_snapshot_selection_stats(21).is_empty() and not host.get_peer_snapshot_selection_stats(22).is_empty(), "disconnect clears only departing recipient history")
	host._teardown()
	check(host.get_peer_snapshot_selection_stats(22).is_empty(), "teardown clears all learned history")
	host.queue_free()
	await process_frame

func packed_snapshot_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not host.has_method("_pack_snapshot_bytes"):
		check(false, "adaptive snapshot compression API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	var small := var_to_bytes({"type": "snapshot", "sequence": 1, "data": {"revision": 1}})
	check(host._pack_snapshot_bytes(small) == small, "small packets avoid compression overhead")
	var random := Crypto.new().generate_random_bytes(4096)
	var entropy := var_to_bytes({"type": "snapshot", "sequence": 1, "data": {"bytes": random}})
	check(host._pack_snapshot_bytes(entropy) == entropy, "incompressible payload uses original bytes")
	var infected: Array = []
	for i in range(180):
		infected.append({"id": "infected_%03d" % i, "position": Vector3(i * 0.25, 0, i % 20), "health": 100, "active": true, "animation": "walk_south", "frame": i % 8, "velocity": Vector3(0.5, 0, 0), "status": "alert"})
	var state := {"revision": 1, "infected": infected, "private": {"fog": PackedByteArray([0, 255, 17]), "aim": Vector3(0.125, 0, -0.75)}}
	var packet := {"type": "snapshot", "sequence": 1, "data": state}
	var raw := var_to_bytes(packet)
	var packed: PackedByteArray = host._pack_snapshot_bytes(raw)
	var envelope: Dictionary = bytes_to_var(packed)
	check(envelope.get("type") == "snapshot_packed" and packed.size() < raw.size() * 0.3, "dense entity snapshot compresses substantially")
	check(host._unpack_snapshot(envelope) == packet, "binary compression preserves exact Variant values")
	var invalid := envelope.duplicate(true)
	invalid["size"] = host.MAX_SNAPSHOT_PACKET_BYTES + 1
	check(host._unpack_snapshot(invalid).is_empty(), "oversized expanded payload rejected before decompression")
	invalid = envelope.duplicate(true)
	invalid["codec"] = "unknown"
	check(host._unpack_snapshot(invalid).is_empty(), "unknown compression codec rejected")
	invalid = envelope.duplicate(true)
	invalid["size"] = 1
	check(host._unpack_snapshot(invalid).is_empty(), "invalid expanded length rejected")
	var nested_raw := var_to_bytes({"type": "command", "data": {"payload": "x".repeat(4096)}})
	var nested := {"type": "snapshot_packed", "codec": "deflate-v1", "size": nested_raw.size(), "bytes": nested_raw.compress(FileAccess.COMPRESSION_DEFLATE)}
	check(host._unpack_snapshot(nested).is_empty(), "compressed commands cannot masquerade as snapshots")
	var port := 38000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "packed-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "packed-fixture") == OK, "compression fixture opens real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "compression fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var states: Array = []
		client.snapshot_received.connect(func(value): states.append(value.duplicate(true)))
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 1 and states.back() == state and host.get_snapshot_traffic(id).get("compressed") == 1, "packed full snapshot travels over ENet and is acknowledged")
		var first: Dictionary = host.get_snapshot_traffic(id)
		var prior_state := state.duplicate(true)
		state.revision = 2
		for enemy in state.infected:
			enemy.position += Vector3(0.125, 0, -0.25)
			enemy.frame = (enemy.frame + 1) % 8
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var second: Dictionary = host.get_snapshot_traffic(id)
		var wire: int = second.get("bytes", 0) - first.get("bytes", 0)
		var selected: int = second.get("raw_selected_bytes", 0) - first.get("raw_selected_bytes", 0)
		# Compare against actual V8 encoding, not the increasingly compact
		# raw payload selected by later protocols.
		var legacy: Dictionary = host._build_snapshot_delta(prior_state, state, false)
		var legacy_packet := {"type": "snapshot_delta", "sequence": 2, "base": 1, "changes": legacy.changes, "removed": legacy.removed}
		if not legacy.entities.is_empty():
			legacy_packet["entities"] = legacy.entities
		var legacy_bytes := var_to_bytes(legacy_packet).size()
		print("PACKED_TRAFFIC ", JSON.stringify({"wire_bytes": wire, "v8_bytes": legacy_bytes, "selected_raw_bytes": selected, "entities": infected.size(), "changed": infected.size()}))
		check(states.size() == 2 and states.back() == state and second.get("compressed") == 2, "all moving entities reconstruct exactly over real compressed transport")
		check(wire > 0 and wire < legacy_bytes * 0.3 and wire < selected, "moving horde update saves over seventy percent compared to uncompressed V8")
		check(second.get("delta") == 1, "compressed update retains acknowledged delta semantics")
		state.revision = 3
		for enemy in state.infected:
			enemy.position += Vector3(0.125, 0, -0.25)
		client._snapshot_received_sequence = 0
		client._snapshot_received_state.clear()
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 3 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var recovered: Dictionary = host.get_snapshot_traffic(id)
		check(states.size() == 3 and states.back() == state and recovered.get("full") == 2 and recovered.get("delta") == 2, "missing compressed delta baseline recovers using packed full snapshot")
		var previous: int = client._snapshot_received_sequence
		client._packet(1, var_to_bytes(invalid))
		check(client._snapshot_received_sequence == previous and states.size() == 3, "invalid compressed envelope never advances baseline")
		host._packet(id, packed)
		check(host.last_error == "Client cannot send packed snapshots", "host rejects compressed uplink before decoding")
	host.queue_free()
	client.queue_free()
	await process_frame

func _pose_fixture(id: String, distance: float, moving: bool = false) -> Dictionary:
	return {"id": id, "position": Vector3(distance, 0, 0), "kind": "walker", "health": 100, "active": true, "knockdown_time": 0.0, "stun_time": 0.0, "attack_pending": false, "attack_time": 0.0, "alert_state": "idle", "aim_direction": Vector3.FORWARD, "facing": 1, "velocity": Vector3.RIGHT if moving else Vector3.ZERO, "animation": "walk_south" if moving else "idle_south", "frame": 0, "frame_progress": 0.1, "sprite_position": Vector3.UP, "sprite_rotation": 0.0, "tint": [1.0, 1.0, 1.0, 1.0], "status": "idle", "status_visible": false}

func presentation_priority_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not host.has_method("_project_infected_presentation"):
		check(false, "presentation priority API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	var initial := {"position": Vector3.ZERO, "infected": [_pose_fixture("near", 10), _pose_fixture("medium", 50), _pose_fixture("far", 100), _pose_fixture("moving", 100, true), _pose_fixture("combat", 110), _pose_fixture("hurt", 110), _pose_fixture("teleport", 120), _pose_fixture("removed", 125)]}
	var next := initial.duplicate(true)
	for enemy in next.infected:
		enemy.frame = 2
		enemy.frame_progress = 0.5
	next.infected[3].position.x += 0.5
	next.infected[4].attack_pending = true
	next.infected[5].health = 70
	next.infected[6].position.x += 5.0
	next.infected.pop_back()
	next.infected.append(_pose_fixture("new", 130))
	var projected: Dictionary = host._project_infected_presentation(initial, next, false, false)
	var records: Array = projected.state.infected
	check(projected.held == 3 and records[0].frame == 2 and records[1].frame == 0 and records[2].frame == 0 and records[3].frame == 0, "distance and activity determine cosmetic update priority")
	check(records[3].position == next.infected[3].position and records[3].velocity == next.infected[3].velocity, "movement position and velocity never deferred")
	check(records[4] == next.infected[4] and records[5] == next.infected[5] and records[6] == next.infected[6], "combat damage and teleport bypass cosmetic throttling")
	check(records.size() == next.infected.size() and records.back().id == "new" and records.back() == next.infected.back(), "membership and new actors always exact")
	check(next.infected[1].frame == 2 and initial.infected[1].frame == 0, "priority projection never mutates either input")
	var moving: Dictionary = host._project_infected_presentation(initial, next, true, false)
	check(moving.held == 1 and moving.state.infected[1].frame == 2 and moving.state.infected[3].frame == 2, "medium and moving distant poses refresh before idle distant poses")
	check(host._project_infected_presentation(initial, next, true, true).state == next, "all due poses restore exact authoritative state")
	var closer := next.duplicate(true)
	closer.position = Vector3(95, 0, 0)
	check(host._project_infected_presentation(initial, closer, false, false).state.infected[2] == closer.infected[2], "nearby observer immediately receives exact pose")
	var danger: Dictionary = initial.infected[2].duplicate(true)
	danger.alert_state = "chase"
	check(host._presentation_tier(danger, danger, Vector3.ZERO) == 0, "alert infected always use full presentation priority")
	danger.alert_state = "idle"
	danger.kind = "special"
	check(host._presentation_tier(danger, danger, Vector3.ZERO) == 0, "special infected never use reduced pose cadence")
	var port := 39000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "pose-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "pose-fixture") == OK, "priority fixture opens real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "priority fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var states: Array = []
		client.snapshot_received.connect(func(value): states.append(value.duplicate(true)))
		var state := {"position": Vector3.ZERO, "revision": 1, "infected": []}
		for i in range(100):
			state.infected.append(_pose_fixture("far_%03d" % i, 100 + i % 30))
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 1 and states.back() == state, "first full snapshot always sends exact poses")
		var first: Dictionary = host.get_snapshot_traffic(id)
		state.revision = 2
		for enemy in state.infected:
			enemy.frame = 1
			enemy.frame_progress = 0.7
		host._snapshot_pose_refresh[id] = {"moving": Time.get_ticks_msec() + 300, "idle": Time.get_ticks_msec() + 600}
		var exact_delta: Dictionary = host._build_snapshot_delta(host._snapshot_baseline[id], state)
		var exact_packet := {"type": "snapshot_delta", "sequence": host._snapshot_sequence + 1, "base": host._snapshot_baseline_sequence[id], "changes": exact_delta.changes, "removed": exact_delta.removed}
		if not exact_delta.entities.is_empty():
			exact_packet["entities"] = exact_delta.entities
		var exact_raw := var_to_bytes(exact_packet)
		var full_raw := var_to_bytes({"type": "snapshot", "sequence": host._snapshot_sequence + 1, "data": state})
		if full_raw.size() <= exact_raw.size():
			exact_raw = full_raw
		var exact_wire: PackedByteArray = host._pack_snapshot_bytes(exact_raw)
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		var second: Dictionary = host.get_snapshot_traffic(id)
		check(states.size() == 2 and states.back().revision == 2 and states.back().infected[0].frame == 0 and second.get("pose_samples_deferred") == 100, "live snapshot defers only distant idle animation samples")
		check(host._snapshot_baseline.get(id) == client._snapshot_received_state, "acknowledged baseline reflects actual delivered pose")
		var wire_bytes: int = second.get("bytes", 0) - first.get("bytes", 0)
		print("POSE_TRAFFIC ", JSON.stringify({"deferred": second.get("pose_samples_deferred"), "wire_bytes": wire_bytes, "v9_bytes": exact_wire.size(), "full_bytes": second.get("equivalent_full_bytes", 0) - first.get("equivalent_full_bytes", 0)}))
		check(wire_bytes > 0 and wire_bytes < exact_wire.size() * 0.5, "deferred distant poses save bytes even versus V9 compressed snapshots")
		host._snapshot_pose_refresh[id] = {"moving": 0, "idle": 0}
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 3 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 3 and states.back() == state, "due presentation refresh converges to exact current pose")
		state.revision = 3
		for enemy in state.infected:
			enemy.frame = 2
		host._snapshot_pose_refresh[id] = {"moving": Time.get_ticks_msec() + 300, "idle": Time.get_ticks_msec() + 600}
		client._snapshot_received_sequence = 0
		client._snapshot_received_state.clear()
		host.send_snapshot(id, state)
		deadline = Time.get_ticks_msec() + 1500
		while (states.size() < 4 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(states.size() == 4 and states.back() == state, "resync recovers exact authoritative state even when cosmetic sample was deferred")
		client.close_session()
		deadline = Time.get_ticks_msec() + 1500
		while host.peers.has(id) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(not host._snapshot_pose_refresh.has(id) and not host._snapshot_exact_inflight.has(id), "disconnect clears recipient presentation schedule")
	host.queue_free()
	client.queue_free()
	await process_frame

func visual_admission_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var codec = load("res://codigo/sistema/campaign_snapshot_codec.gd")
	var host = script.new()
	var client = script.new()
	root.add_child(host)
	root.add_child(client)
	if not client.has_method("_plan_visual_admission"):
		check(false, "fair visual scheduling API exists")
		host.queue_free()
		client.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "seed": 12, "infected": []}
	# Deliberately place distant actors first in the authoritative array.
	for i in range(80):
		before.infected.append(_pose_fixture("actor_%03d" % i, 110.0 if i < 40 else 10.0, true))
	var after := before.duplicate(true)
	for enemy in after.infected:
		enemy.position.x += 0.15
	var first: Dictionary = client._plan_visual_admission(before, after)
	check(first.correction.size() == 32 and first.prediction.size() == 8, "admission respects independent path quotas")
	var near_count := 0
	for id in first.correction:
		if int(str(id).substr(6)) >= 40:
			near_count += 1
	check(near_count == 32, "nearby actors get first priority regardless of wire order")
	var corrections_seen: Dictionary = first.correction.duplicate()
	var predictions_seen: Dictionary = first.prediction.duplicate()
	for i in range(29):
		var plan: Dictionary = client._plan_visual_admission(before, after)
		corrections_seen.merge(plan.correction)
		predictions_seen.merge(plan.prediction)
	check(corrections_seen.size() == 80, "waiting age rotates correction admission across all continuously eligible actors")
	check(predictions_seen.size() == 80, "independent waiting age rotates prediction admission across all eligible actors")
	print("VISUAL_FAIRNESS ", JSON.stringify({"actors": 80, "rounds": 30, "corrections_seen": corrections_seen.size(), "predictions_seen": predictions_seen.size(), "initial_near": near_count}))
	var changed := after.duplicate(true)
	changed.infected[0].attack_pending = true
	changed.infected[1].health -= 5
	changed.infected[2].position.x += 10
	changed.infected.remove_at(3)
	var filtered: Dictionary = client._plan_visual_admission(before, changed)
	check(not filtered.correction.has("actor_000") and not filtered.correction.has("actor_001") and not filtered.correction.has("actor_002") and not client._visual_correction_age.has("actor_003"), "combat damage teleport and removal bypass correction scheduling")
	changed.seed = 13
	var reset: Dictionary = client._plan_visual_admission(before, changed)
	check(reset.correction.is_empty() and client._visual_correction_age.is_empty() and client._visual_prediction_age.is_empty(), "world change clears scheduling history")
	var port := 40000 + int(Time.get_ticks_msec() % 1000)
	check(host.host(port, "admission-fixture", "127.0.0.1") == OK and client.join("127.0.0.1", port, "admission-fixture") == OK, "admission fixture opens real ENet peers")
	var deadline := Time.get_ticks_msec() + 2500
	while (not client.active or host.peers.size() != 2) and Time.get_ticks_msec() < deadline:
		await process_frame
	check(client.active and host.peers.size() == 2, "admission fixture authenticates")
	if client.active and host.peers.size() == 2:
		var id: int = client._enet.get_unique_id()
		host._quality_next_sample = Time.get_ticks_msec() + 10000
		host._quality.clear()
		var received: Array = []
		var schedules: Array = []
		client.snapshot_received.connect(func(value):
			received.append(value.duplicate(true))
			var allowed: Array = []
			for actor in value.infected:
				if codec._visual_admitted(actor, false):
					allowed.append(actor.id)
			schedules.append(allowed))
		host.send_snapshot(id, before)
		deadline = Time.get_ticks_msec() + 1500
		while (received.size() < 1 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		host.send_snapshot(id, after)
		deadline = Time.get_ticks_msec() + 1500
		while (received.size() < 2 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
			await process_frame
		check(received.size() == 2 and received.back() == after and client._snapshot_received_state == after, "live ENet preserves original snapshot order and full state")
		check(schedules.size() == 2 and schedules[0].is_empty() and schedules[1].size() == 32 and schedules[1][0] == "actor_040", "synchronous dispatch uses local admission plan without reordering")
		check(codec._visual_admitted(after.infected[0], false), "admission scope restores standalone codec behavior after signal")
		if client.has_method("get_visual_performance"):
			var observed: Dictionary = client.get_visual_performance()
			check(observed.get("eligible") == 80 and observed.get("dispatch_usec", -1) >= 0 and observed.get("path_usec", -1) >= 0, "live dispatch records candidate demand and actual elapsed timings")
			client._record_visual_load(45.0, 100, 500, 80)
			var third := after.duplicate(true)
			for actor in third.infected:
				actor.position.x += 0.15
			host.send_snapshot(id, third)
			deadline = Time.get_ticks_msec() + 1500
			while (received.size() < 3 or host._snapshot_inflight.has(id)) and Time.get_ticks_msec() < deadline:
				await process_frame
			check(received.size() == 3 and received.back() == third and schedules[2].size() == 8, "constrained client applies reduced admission on live snapshots without altering state")
		client.close_session()
		check(client._visual_correction_age.is_empty() and client._visual_prediction_age.is_empty(), "session closure discards fairness history")
	host.queue_free()
	client.queue_free()
	await process_frame

func visual_load_checks() -> void:
	var script = load("res://codigo/sistema/campaign_network.gd")
	var client = script.new()
	root.add_child(client)
	if not client.has_method("get_visual_performance"):
		check(false, "adaptive visual load API exists")
		client.queue_free()
		await process_frame
		return
	var before := {"position": Vector3.ZERO, "seed": 77, "infected": []}
	for i in range(80):
		before.infected.append(_pose_fixture("load_%03d" % i, 10.0 + i, true))
	var after := before.duplicate(true)
	for enemy in after.infected:
		enemy.position.x += 0.15
	var normal: Dictionary = client._plan_visual_admission(before, after)
	check(normal.correction.size() == 32 and normal.prediction.size() == 8 and normal.demand == 80, "normal budget preserves V15 capacity")
	client._record_visual_load(23.0, 500, 2000, 80)
	var moderate: Dictionary = client._plan_visual_admission(before, after)
	check(moderate.correction.size() == 20 and moderate.prediction.size() == 4, "crowded slow client reduces both budgets")
	client._record_visual_load(17.0, 4100, 5000, 80)
	var severe: Dictionary = client._plan_visual_admission(before, after)
	check(severe.correction.size() == 8 and severe.prediction.size() == 2, "expensive collision work triggers constrained budget")
	var report: Dictionary = client.get_visual_performance()
	check(report.level == 2 and report.path_usec == 4100 and report.eligible == 80, "performance report records measured inputs and current limits")
	report.level = -1
	check(client.get_visual_performance().level == 2, "performance report is detached from internal state")
	for i in range(3):
		client._record_visual_load(16.0, 200, 2000, 80)
	check(client.get_visual_performance().level == 2 and client.get_visual_performance().recovery_samples == 3, "three good samples cannot prematurely raise capacity")
	client._record_visual_load(30.0, 800, 5000, 80)
	check(client.get_visual_performance().recovery_samples == 0, "renewed pressure resets recovery streak")
	for i in range(4):
		client._record_visual_load(16.0, 200, 2000, 80)
	check(client.get_visual_performance().level == 1, "four healthy samples recover one level")
	for i in range(4):
		client._record_visual_load(16.0, 200, 2000, 80)
	check(client.get_visual_performance().level == 0, "eight healthy samples restore normal capacity")
	client._record_visual_load(16.0, 100, 12500, 80)
	check(client.get_visual_performance().level == 2, "expensive snapshot dispatch reduces visual budget independently of frame time")
	client._record_visual_load(16.0, 0, 0, 0)
	check(client.get_visual_performance().level == 2 and client.get_visual_performance().recovery_samples == 0, "empty demand cannot falsely recover budget")
	var changed := after.duplicate(true)
	changed.seed = 78
	client._plan_visual_admission(before, changed)
	check(client.get_visual_performance().level == 0 and not client.get_visual_performance().has("path_usec"), "campaign change resets adaptive load history")
	client._record_visual_load(45.0, 100, 500, 80)
	client._teardown()
	check(client.get_visual_performance().level == 0 and client._visual_correction_age.is_empty(), "session teardown resets adaptive capacity and fairness")
	client.queue_free()
	await process_frame

func voice_checks() -> void:
	var script = load("res://codigo/sistema/campaign_voice.gd")
	if script == null or not script.can_instantiate():
		check(false, "voice script loads")
		return
	var voice = script.new()
	root.add_child(voice)
	check(not voice.capturing and not voice.transmitting and voice.get_child_count() == 0, "voice creation never starts a microphone")
	check(AudioServer.has_method("get_driver_name"), "capture availability uses a supported audio-driver query")
	var pcm := PackedByteArray([0, 128, 0, 0, 255, 127])
	var frames: PackedVector2Array = voice.decode_pcm(pcm, 0.5)
	check(frames.size() == 3 and is_equal_approx(frames[0].x, -0.5) and is_equal_approx(frames[2].y, 0.5), "PCM16 little-endian decode and bounded gain")
	check(voice.decode_pcm(PackedByteArray([1])).is_empty(), "odd PCM rejected")
	check(voice.encode_pcm(PackedVector2Array([Vector2(-1, -1), Vector2.ZERO, Vector2.ONE])) == pcm, "mono PCM16 encode preserves endpoints")
	check(voice.playback(2, pcm) == OK, "synthetic PCM enters real generator playback without capture")
	check(voice.get_node_or_null("Voice_2") != null and voice.get_node("Voice_2").stream is AudioStreamGenerator, "playback uses AudioStreamGenerator")
	check(voice.get_node_or_null("Voice_2") != null and voice.get_node("Voice_2").bus == &"Voz" and AudioServer.get_bus_index(&"Voz") > 0, "received voice routes through the configured project voice bus")
	check(is_equal_approx(voice.proximity_gain(0.0), 1.0) and is_equal_approx(voice.proximity_gain(11.0), 0.5) and voice.proximity_gain(22.0) == 0.0, "local audio profile preserves the existing proximity gain curve")
	voice.stop_capture()
	check(not voice.capturing and not voice.transmitting, "explicit capture stop is safe before opt-in")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_V
	key.pressed = true
	voice._input(key)
	check(not voice.transmitting, "PTT never grants microphone consent")
	# Input-state fixture only: no AudioStreamMicrophone is created or played.
	voice.capturing = true
	voice._input(key)
	check(voice.transmitting and not voice.radio, "V holds proximity PTT")
	key.physical_keycode = KEY_B
	voice._input(key)
	check(voice.transmitting and voice.radio, "B holds radio PTT and wins over V")
	key.pressed = false
	voice._input(key)
	check(voice.transmitting and not voice.radio, "releasing B returns to still-held V")
	key.physical_keycode = KEY_V
	voice._input(key)
	check(not voice.transmitting, "releasing final PTT key ends transmission")
	key.pressed = true
	voice._input(key)
	voice._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(not voice.transmitting and not voice.radio, "focus loss cancels PTT so it cannot stick")
	voice.stop_capture()
	voice.queue_free()
	await process_frame
	await synthetic_capture_check()
	await voice_mix_check(script)

func voice_mix_check(voice_script: GDScript) -> void:
	var voice: Node = voice_script.new()
	root.add_child(voice)
	var master := AudioServer.get_bus_index(&"Master")
	var capture := AudioEffectCapture.new()
	capture.buffer_length = 0.5
	var effect_index := AudioServer.get_bus_effect_count(master)
	AudioServer.add_bus_effect(master, capture)
	var samples := PackedVector2Array()
	samples.resize(480)
	samples.fill(Vector2(0.5, 0.5))
	var pcm: PackedByteArray = voice.encode_pcm(samples)
	var received := true
	for _packet in range(5):
		for peer in range(2, 5):
			var result: Error = voice.playback(peer, pcm)
			received = received and result == OK
		OS.delay_msec(17)
		await process_frame
	OS.delay_msec(120)
	var peak := 0.0
	var captured := capture.get_buffer(capture.get_frames_available())
	for frame in captured:
		peak = maxf(peak, maxf(absf(frame.x), absf(frame.y)))
	check(received and not voice.capturing, "three simultaneous synthetic peers reach playback without microphone consent")
	check(peak > 0.7 and peak < 0.95, "actual master mix limits three overlapping voices below full scale")
	voice.queue_free()
	AudioServer.remove_bus_effect(master, effect_index)
	await process_frame

func synthetic_capture_check() -> void:
	# Exercise actual AudioEffectCapture on a muted bus with synthetic playback,
	# not a microphone; this verifies monitor muting does not suppress capture.
	AudioServer.add_bus()
	var bus := AudioServer.bus_count - 1
	AudioServer.set_bus_name(bus, "SyntheticCaptureCheck")
	var capture := AudioEffectCapture.new()
	capture.buffer_length = 0.2
	AudioServer.add_bus_effect(bus, capture)
	AudioServer.set_bus_mute(bus, true)
	var player := AudioStreamPlayer.new()
	var generator := AudioStreamGenerator.new()
	generator.mix_rate = AudioServer.get_mix_rate()
	generator.buffer_length = 0.2
	player.stream = generator
	player.bus = "SyntheticCaptureCheck"
	root.add_child(player)
	player.play()
	var output: AudioStreamGeneratorPlayback = player.get_stream_playback()
	var samples := PackedVector2Array()
	samples.resize(2400)
	samples.fill(Vector2(0.25, 0.25))
	check(output.push_buffer(samples), "synthetic source enters actual audio mixer")
	var observed := false
	# Wait for real mixer work, not accelerated SceneTreeTimer time.
	var capture_deadline_ms := Time.get_ticks_msec() + 1000
	while not observed and Time.get_ticks_msec() < capture_deadline_ms:
		await process_frame
		var count := capture.get_frames_available()
		if count > 0:
			for frame in capture.get_buffer(count):
				if absf(frame.x) > 0.1:
					observed = true
	check(observed and AudioServer.is_bus_mute(bus), "actual AudioEffectCapture retains synthetic samples with monitor muted")
	player.stop()
	player.queue_free()
	await process_frame
	AudioServer.remove_bus(bus)

func finish() -> void:
	print("RESULT ", JSON.stringify({"passed": passed_labels, "failed": failed_labels}))
	quit(1 if failed else 0)
