extends SceneTree
## Two simultaneous rescues must never share one physical guard actor.
const Model = preload("res://codigo/sistema/ally_travel_state.gd")

class TestLayout:
	var bounds := Rect2(-100, -100, 200, 200)

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print("PASS " if ok else "FAIL ", label)

func _guards(id: String, position: Vector3) -> Dictionary:
	return {id: {"position": position, "health": 50, "kind": "walker", "dead": false}}

func _run() -> void:
	var layout := TestLayout.new()
	var m := Model.new()
	check(m.setup(layout, ["host", "guest"], {"enabled": true, "rate_per_second": 1.0}), "setup")
	m.random_source = func(): return 0.0
	check(m.register_ally("ana", "Ana", "host", Vector3.ZERO), "first ally")
	check(m.register_ally("lia", "Lia", "guest", Vector3(10, 0, 0)), "second ally")
	check(m.send("ana", "host", Vector3(20, 0, 0)), "first order")
	check(m.send("lia", "guest", Vector3(30, 0, 0)), "second order")
	check(m.tick(1.0).size() == 2, "both danger requests generated")
	check(m.start_event("ana", "trapped", Vector3.ZERO, Vector3.ZERO, _guards("guard-a", Vector3.ONE)), "first rescue starts")
	var before := m.to_dict()
	var accepted := m.start_event("lia", "trapped", Vector3(10, 0, 0), Vector3(10, 0, 0), _guards("guard-a", Vector3(11, 0, 0)))
	check(not accepted and m.to_dict() == before, "duplicate live guard rejected atomically")
	# Restore independent baseline even when running against the unfixed model.
	check(m.from_dict(before, layout, ["host", "guest"]), "restore pending second rescue")
	check(m.start_event("lia", "trapped", Vector3(10, 0, 0), Vector3(10, 0, 0), _guards("guard-b", Vector3(11, 0, 0))), "second rescue uses independent guard")
	var valid := m.to_dict()
	var clone := Model.new()
	check(clone.from_dict(JSON.parse_string(JSON.stringify(valid)), layout, ["host", "guest"]), "independent rescues survive JSON roundtrip")
	var invalid := valid.duplicate(true)
	invalid.records.lia.event.guards["guard-a"] = invalid.records.lia.event.guards["guard-b"]
	invalid.records.lia.event.guards.erase("guard-b")
	var prior := clone.to_dict()
	check(not clone.from_dict(invalid, layout, ["host", "guest"]) and clone.to_dict() == prior, "duplicate saved guard rejected atomically")
	check(m.update_guards("ana", m.records.ana.event.id, {"guard-a": {"position": Vector3.ONE, "health": 0, "kind": "walker", "dead": true}}), "first guard defeated")
	check(m.records.lia.event.guards["guard-b"].health == 50, "second rescue unaffected by first guard damage")
	check(m.rescue("ana", "host", m.records.ana.event.id, func(_id, _event): return true, Vector3(20, 0, 0)), "first ally rescued")
	check(m.records.lia.state == "trapped", "other rescue stays active")
	check(m.tick(200.0).size() == 1 and m.records.lia.state == "dead", "remaining rescue expires independently")
	m.reset()
	check(m.records.is_empty() and m.next_event_id == 1, "reset clears rescue identities")
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
