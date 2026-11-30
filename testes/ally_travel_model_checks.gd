extends SceneTree

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	if value:
		passed.append(label)
		print("PASS ", label)
	else:
		failed.append(label)
		print("FAIL ", label)

func _run() -> void:
	create_timer(60.0).timeout.connect(func() -> void: quit(1))
	if not ResourceLoader.exists("res://codigo/sistema/ally_travel_state.gd"):
		check(false, "persistent ally travel model exists")
	else:
		var model = load("res://codigo/sistema/ally_travel_state.gd").new()
		_test_travel(model)
		if not model.has_method("start_event"):
			check(false, "physical danger activation API exists")
		else:
			_test_events(model)
		if not model.has_method("to_dict") or not model.has_method("damage"):
			check(false, "strict persistence and physical health API exists")
		else:
			_test_persistence(model)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

func _layout():
	return load("res://codigo/mundo/world_layout.gd").new()

func _test_travel(m) -> void:
	check(m.setup(_layout(), ["host", "guest"]), "model setup accepts campaign layout and identities")
	check(m.register_ally("ana", "Ana", "host", Vector3.ZERO), "integration registers following ally")
	check(not m.register_ally("ana", "Duplicate", "host", Vector3.ZERO), "duplicate ally cannot replace record")
	check(not m.send("ana", "guest", Vector3(10, 0, 0)), "cross owner command rejected")
	m.active_owner = func(_owner): return false
	check(not m.send("ana", "host", Vector3(10, 0, 0)), "parent active campaign callback rechecked")
	m.active_owner = Callable()
	check(m.send("ana", "host", Vector3(10, 0, 0)) and m.records.ana.state == "to_shelter", "send begins shelter travel")
	check(m.records.ana.position == Vector3.ZERO and not m.arrive("ana", Vector3.ZERO), "send never teleports and distant arrival denied")
	check(m.update_position("ana", Vector3(4, 0, 0)) and m.records.ana.state == "to_shelter", "physical progress alone does not finish journey")
	check(m.arrive("ana", Vector3(10, 0, 0)) and m.records.ana.state == "waiting", "actual shelter arrival enters waiting")
	check(m.call_ally("ana", "host", Vector3.ZERO) and m.records.ana.state == "returning" and m.records.ana.position == Vector3(10, 0, 0), "local or radio adapter call starts return without teleport")
	check(not m.call_ally("ana", "host", Vector3.ZERO), "call only works from waiting")
	check(m.arrive("ana", Vector3.ZERO) and m.records.ana.state == "following", "physical return rejoins group")
	m.ended = true
	check(not m.send("ana", "host", Vector3(10, 0, 0)) and not m.update_position("ana", Vector3.ONE), "ended campaign freezes commands and physical mutation")
	m.reset()
	check(m.records.is_empty() and not m.ended, "explicit world reset clears ally records")

func _test_persistence(m) -> void:
	var c = load("res://codigo/sistema/campaign_state.gd").new()
	c.setup(817)
	c.add_player("host")
	m.setup(c.layout, c.players.keys(), {"enabled": true, "rate_per_second": 1.0, "trapped_timeout": 4.0})
	m.random_source = func(): return 0.0
	m.register_ally("ana", "Ana", "host", Vector3.ZERO)
	check(m.records.ana.health == 100 and m.damage("ana", 12.1) and m.records.ana.health == 87, "actual ally damage updates bounded integral health")
	check(not m.damage("ana", NAN) and not m.damage("ana", -1) and not m.damage("ana", INF), "invalid physical damage rejected")
	m.send("ana", "host", Vector3(20, 0, 0))
	m.tick(1)
	var saved: Dictionary = JSON.parse_string(JSON.stringify(m.to_dict(), "", false, true))
	var clone = load("res://codigo/sistema/ally_travel_state.gd").new()
	check(clone.from_dict(saved, c.layout, c.players.keys()) and clone.pending_events() == m.pending_events(), "real JSON roundtrip retains deterministic pending danger")
	m.start_event("ana", "trapped", Vector3.ZERO, Vector3(10, 0, 0), _guards())
	m.tick(0.25)
	var guards: Dictionary = _guards()
	guards["guard-1"].position = Vector3(3, 0, 0)
	guards["guard-1"].health = 35
	m.update_guards("ana", m.records.ana.event.id, guards)
	saved = JSON.parse_string(JSON.stringify(m.to_dict(), "", false, true))
	check(clone.from_dict(saved, c.layout, c.players.keys()) and clone.records.ana.health == 87 and clone.records.ana.event.guards["guard-1"].health == 35 and clone.records.ana.event.guards["guard-1"].position == Vector3(3, 0, 0) and is_equal_approx(clone.records.ana.event.remaining, 3.75), "checkpoint preserves actual guard wounds poses and rescue clock")
	var detached: Dictionary = m.to_dict()
	detached.records.ana.name = "Changed"
	check(m.records.ana.name == "Ana", "serialization never aliases mutable authoritative records")
	c.damage("host", 200)
	c.tick(15.1)
	check(m.records.ana.health == 87 and m.records.ana.state == "trapped", "ordinary campaign survivor death does not clear separate persistent allies")
	var before: String = JSON.stringify(clone.to_dict())
	var invalids: Array = []
	var incomplete: Dictionary = saved.duplicate(true)
	incomplete.config.erase("enabled")
	check(not clone.from_dict(incomplete, c.layout, ["host"]) and JSON.stringify(clone.to_dict()) == before, "persisted config must be complete never silently default missing fields")
	var bad: Dictionary = saved.duplicate(true)
	bad.extra = true
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.version = 1.5
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.config.rate_per_second = INF
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.position = [NAN, 0, 0]
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.position = [9999999, 0, 0]
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.position = [0, 1001, 0]
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.owner = "intruder"
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.health = 0
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.event.guards["guard-1"].dead = true
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.event.guards["guard-1"].health = 1.5
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.event.guards["guard-1"].position = [0, INF, 0]
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.event.guards["guard-1"].kind = "hostile"
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.event.guards["guard-1\n"] = bad.records.ana.event.guards["guard-1"]
	bad.records.ana.event.guards.erase("guard-1")
	invalids.append(bad)
	bad = saved.duplicate(true)
	for i in 5:
		bad.records.ana.event.guards["g-%d" % i] = saved.records.ana.event.guards["guard-1"].duplicate(true)
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.pending = {"id": "event-9", "ally_id": "ana", "kind": "trapped"}
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.event.remaining = 0
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.records.ana.state = "following"
	invalids.append(bad)
	bad = saved.duplicate(true)
	bad.next_event_id = 1
	invalids.append(bad)
	for i in invalids.size():
		check(not clone.from_dict(invalids[i], c.layout, c.players.keys()) and JSON.stringify(clone.to_dict()) == before, "malformed ally document rejected atomically case %d" % i)
	check(not clone.from_dict(saved, c.layout, ["guest"]) and JSON.stringify(clone.to_dict()) == before, "owners validated against detached candidate campaign")
	m.ended = true
	check(not m.damage("ana", 2) and clone.from_dict(m.to_dict(), c.layout, ["host"]) and clone.ended, "ended freeze and flag persist")
	m.reset()
	check(m.records.is_empty() and m.next_event_id == 1, "explicit new world reset removes roster and danger generation")
	m.setup(c.layout, ["host"])
	var count := 0
	for i in 32:
		if m.register_ally("ally-%d" % i, "Ally", "host", Vector3.ZERO): count += 1
	check(count == 32 and not m.register_ally("overflow", "Overflow", "host", Vector3.ZERO), "roster safety guard bounded at32 not a final balance limit")
	check(m.damage("ally-0", 1000) and m.records["ally-0"].health == 0 and m.records["ally-0"].state == "dead", "actual lethal damage terminally marks ally dead")
	check(clone.from_dict(JSON.parse_string(JSON.stringify(m.to_dict())), c.layout, ["host"]) and clone.records["ally-0"].state == "dead", "dead ally persists through JSON without resurrection")
	m.reset()
	m.configure({"enabled": true, "rate_per_second": 1.0, "kidnapped_timeout": 3.0})
	m.random_source = func(): return 0.0
	m.register_ally("last", "Last", "host", Vector3.ZERO)
	m.send("last", "host", Vector3(20, 0, 0))
	m.tick(1)
	m.start_event("last", "trapped", Vector3.ZERO, Vector3.ZERO, _guards())
	m.tick(float(m.config.trapped_timeout) - 0.0000000001)
	check(clone.from_dict(m.to_dict(), c.layout, ["host"]) and clone.records.last.event.remaining > 0.0, "arbitrarily small positive live deadline still serializes without rejection")
	m.tick(1)
	m.reset()
	m.register_ally("kid", "Kid", "host", Vector3.ZERO)
	var rolls: Array = [0.0, 0.9]
	m.random_source = func(): return rolls.pop_front()
	m.send("kid", "host", Vector3(20, 0, 0))
	m.tick(1)
	m.start_event("kid", "kidnapped", Vector3.ZERO, Vector3.ZERO, _guards("hostile"))
	m.tick(3)
	check(m.records.kid.state == "dead" and m.records.kid.health == 0, "kidnapping deadline also causes persistent terminal death")

func _guards(kind: String = "walker") -> Dictionary:
	return {"guard-1": {"position": Vector3(2, 0, 0), "health": 100, "kind": kind, "dead": false}}

func _test_events(m) -> void:
	m.setup(_layout(), ["host"])
	m.register_ally("ana", "Ana", "host", Vector3.ZERO)
	m.random_source = func(): return 0.0
	m.send("ana", "host", Vector3(20, 0, 0))
	check(m.tick(1000).is_empty(), "events disabled by default even during solo travel")
	check(not m.configure({"trapped_timeout": 0}) and not m.configure({"unknown": true}), "invalid tuning rejected atomically")
	check(m.configure({"enabled": true, "rate_per_second": 1.0, "trapped_timeout": 2.0, "kidnapped_timeout": 3.0}), "provisional event settings configurable")
	var pending: Array = m.tick(1.0)
	check(pending.size() == 1 and pending[0].kind == "trapped" and m.records.ana.state == "to_shelter" and m.records.ana.event.is_empty(), "deterministic outbound tick queues danger without fabricating attack")
	var event_id: String = pending[0].id
	pending.clear()
	check(m.pending_events().size() == 1 and m.tick(1000).size() == 1, "pending candidate detached and unique without deadline before spawn")
	check(not m.start_event("ana", "trapped", Vector3.ZERO, Vector3.ZERO, {}), "no fake event without actual guards")
	var corpse: Dictionary = _guards()
	corpse["guard-1"].health = 0
	corpse["guard-1"].dead = true
	check(not m.start_event("ana", "trapped", Vector3.ZERO, Vector3.ZERO, corpse), "dead guards alone cannot create a new physical threat")
	check(not m.start_event("ana", "kidnapped", Vector3.ZERO, Vector3.ZERO, _guards("hostile")), "pending kind cannot be changed at activation")
	check(not m.start_event("ana", "trapped", Vector3.ZERO, Vector3(50, 0, 0), _guards()), "approximate distress location bounded")
	check(m.start_event("ana", "trapped", Vector3.ZERO, Vector3(10, 0, 0), _guards()) and m.records.ana.event.id == event_id, "actual spawned walker guards activate trapped event")
	check(not m.send("ana", "host", Vector3.ONE) and not m.call_ally("ana", "host", Vector3.ONE), "commands cannot bypass ongoing rescue")
	check(not m.rescue("ana", "guest", event_id, func(_a, _b): return true, Vector3(20, 0, 0)), "rescue owner authorized")
	check(not m.rescue("ana", "host", event_id, Callable(), Vector3(20, 0, 0)) and not m.rescue("ana", "host", event_id, func(_a, _b): return false, Vector3(20, 0, 0)), "rescue requires actual parent verification not a client boolean")
	check(not m.rescue("ana", "host", "stale", func(_a, _b): return true, Vector3(20, 0, 0)), "stale event rescue denied")
	m.tick(0.5)
	check(is_equal_approx(m.records.ana.event.remaining, 1.5), "deadline advances by direct physical seconds")
	m.ended = true
	m.tick(20)
	check(is_equal_approx(m.records.ana.event.remaining, 1.5) and not m.mark_dead("ana"), "ended campaign freezes danger deadline and death")
	m.ended = false
	var killed: Dictionary = _guards()
	killed["guard-1"].health = 0
	killed["guard-1"].dead = true
	check(m.update_guards("ana", event_id, killed) and not m.update_guards("ana", event_id, _guards()), "guard persistence accepts death but cannot resurrect guards")
	check(m.rescue("ana", "host", event_id, func(_a, _b): return true, Vector3(20, 0, 0)) and m.records.ana.state == "to_shelter" and m.records.ana.event.is_empty(), "physically verified combat rescue always heads to shelter")
	m.arrive("ana", Vector3(20, 0, 0))
	check(m.tick(100).is_empty(), "waiting ally never receives danger")
	m.call_ally("ana", "host", Vector3.ZERO)
	var rolls: Array = [0.0, 0.9]
	m.random_source = func(): return rolls.pop_front()
	pending = m.tick(1)
	check(pending.size() == 1 and pending[0].kind == "kidnapped", "return solo journey eligible for deterministic kidnapping")
	event_id = pending[0].id
	check(m.start_event("ana", "kidnapped", Vector3(15, 0, 0), Vector3(25, 0, 0), _guards("hostile")), "hostile physical guards activate kidnapping")
	check(m.rescue("ana", "host", event_id, func(_a, _b): return true, Vector3(20, 0, 0)) and m.records.ana.state == "to_shelter" and m.records.ana.target == Vector3(20, 0, 0), "physically verified stealth rescue from return also goes to shelter never group")
	m.arrive("ana", Vector3(20, 0, 0))
	m.call_ally("ana", "host", Vector3.ZERO)
	m.arrive("ana", Vector3.ZERO)
	check(m.tick(100).is_empty(), "following ally never receives danger")
	m.random_source = func(): return 0.0
	m.send("ana", "host", Vector3(20, 0, 0))
	m.tick(1)
	m.start_event("ana", "trapped", Vector3.ZERO, Vector3.ZERO, _guards())
	m.tick(2)
	check(m.records.ana.state == "dead" and not m.send("ana", "host", Vector3.ONE) and m.pending_events().is_empty(), "expired rescue deadline kills ally terminally")
