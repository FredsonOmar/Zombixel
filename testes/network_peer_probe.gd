extends SceneTree
## Multi-process socket probe, controlled only by an isolated loopback validator.
## No microphone, production scenes, user saves or external binds are used.
var network: Node
var voice: Node
var label := ""
var port := 0
var controls := ""
var alive_for := 0.0
var control_elapsed := 0.0
var bodies: Dictionary = {}
var actors: Node3D

func _initialize() -> void:
	call_deferred("run")

func event(kind: String, data: Dictionary = {}) -> void:
	data["event"] = kind
	data["label"] = label
	print("EVENT ", JSON.stringify(data))

func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 5:
		printerr("FAIL probe requires label, mode, port, controls, code")
		quit(1)
		return
	label = args[0]
	port = int(args[2])
	controls = args[3]
	network = load("res://codigo/sistema/campaign_network.gd").new()
	root.add_child(network)
	actors = Node3D.new()
	actors.name = "PersistentActors"
	root.add_child(actors)
	voice = load("res://codigo/sistema/campaign_voice.gd").new()
	root.add_child(voice)
	network.peer_joined.connect(joined)
	network.peer_left.connect(left)
	network.command_received.connect(command)
	network.snapshot_received.connect(func(state): event("snapshot", {"state": state}))
	network.voice_received.connect(func(id, pcm, radio): event("uplink", {"peer": id, "pcm": pcm.hex_encode(), "radio": radio}))
	network.voice_playback.connect(play_audio)
	network.error_occurred.connect(func(reason): event("network_error", {"reason": reason}))
	network.session_closed.connect(func(reason): event("closed", {"reason": reason}))
	network.identity_ready.connect(func(_identity): save_credentials())
	var result: Error
	if args[1] == "host":
		result = network.host(port, args[4], "127.0.0.1")
	elif args[1] == "reconnect" or args[1] == "forged":
		var credentials = JSON.parse_string(FileAccess.get_file_as_string(controls.path_join("client1.credentials.json")))
		network.reconnect_token = credentials.token if args[1] == "reconnect" else "0".repeat(64)
		result = network.join("127.0.0.1", port, args[4], credentials.identity)
	else:
		result = network.join("127.0.0.1", port, args[4])
	event("started", {"result": result, "pid": OS.get_process_id(), "microphone": voice.capturing})
	if result != OK:
		quit(1)

func save_credentials() -> void:
	# Private synthetic test credential, never copied into a report/snapshot/log.
	var file := FileAccess.open(controls.path_join(label + ".credentials.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(network.get_local_credentials()))
	file.close()
	event("identity", {"identity": network.local_identity})

func joined(id: int, identity: String) -> void:
	if network.is_host and not bodies.has(identity):
		var body := Node3D.new()
		body.name = "Survivor_" + identity
		body.set_meta("health", 73)
		actors.add_child(body)
		bodies[identity] = body
	event("joined", {"peer": id, "identity": identity, "count": network.peers.size(), "body": bodies[identity].get_instance_id() if bodies.has(identity) else 0})

func left(id: int, identity: String) -> void:
	event("left", {"peer": id, "identity": identity, "remains": bodies.has(identity) and is_instance_valid(bodies[identity])})

func command(id: int, data: Dictionary) -> void:
	event("command", {"peer": id, "identity": network.peers.get(id, ""), "data": data})

func play_audio(id: int, pcm: PackedByteArray, radio: bool) -> void:
	event("playback", {"peer": id, "pcm": pcm.hex_encode(), "radio": radio, "result": voice.playback(id, pcm), "microphone": voice.capturing})

func _process(delta: float) -> bool:
	alive_for += delta
	if alive_for > 150:
		printerr("FAIL probe watchdog")
		quit(1)
	control_elapsed += delta
	if control_elapsed < 0.02 or controls.is_empty():
		return false
	control_elapsed = 0.0
	var path := controls.path_join(label + ".request.json")
	if not FileAccess.file_exists(path):
		return false
	var request = JSON.parse_string(FileAccess.get_file_as_string(path))
	DirAccess.remove_absolute(path)
	if not request is Dictionary:
		printerr("FAIL malformed control request")
		quit(1)
		return false
	var result := OK
	match request.op:
		"status":
			var persistent: Dictionary = {}
			for identity in bodies:
				persistent[identity] = {"instance": bodies[identity].get_instance_id(), "health": bodies[identity].get_meta("health")}
			event("status", {"active": network.active, "peers": network.peers, "bodies": persistent, "invite": network.invite() if network.is_host and network.active else ""})
		"submit":
			result = network.submit(request.data)
		"snapshot":
			result = network.send_snapshot(int(request.peer), request.data)
		"broadcast":
			result = network.broadcast_snapshot(request.data)
		"voice":
			result = network.send_voice(String(request.pcm).hex_decode(), request.radio)
		"route":
			var recipients: Array = []
			for target in request.recipients:
				recipients.append(int(target))
			result = network.route_voice(int(request.source), String(request.pcm).hex_decode(), request.radio, recipients)
		"raw":
			result = network._send(1, request.data)
		"flood":
			for i in range(int(request.count)):
				result = network.submit({"action": "rate_probe", "index": i, "batch": request.batch})
		"close":
			network.close_session()
		"quit":
			quit()
		_:
			printerr("FAIL unknown probe operation")
			quit(1)
	event("ack", {"request": request.get("request", 0), "op": request.op, "result": result})
	return false
