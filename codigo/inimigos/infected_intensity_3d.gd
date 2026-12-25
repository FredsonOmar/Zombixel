extends RefCounted
## Transient per-survivor attack pacing. No spawning, damage or sensory changes.
const META := &"infected_intensity"
const MAX_SIMULTANEOUS := 2
const BURST_SIZE := 4
const REST_SECONDS := 1.5
const QUIET_RESET := 3.0
const WAIT_TIMEOUT := 0.3

var phase := "build"
var rest_remaining := 0.0
var starts := 0
var quiet := 0.0
var clock := 0.0
var last_frame := -1
var slots: Dictionary = {}
var waiting: Dictionary = {}
var participants: Dictionary = {}

static func for_target(target: CharacterBody3D):
	if not target.has_meta(META):
		target.set_meta(META, new())
	return target.get_meta(META)

func _live(actor) -> bool:
	return is_instance_valid(actor) and actor.active and not actor.is_queued_for_deletion()

func _prune_slots(target: CharacterBody3D) -> void:
	for id in slots.keys():
		var actor = slots[id].get_ref()
		if not _live(actor) or not actor.attack_pending or actor.attack_target != target:
			slots.erase(id)

func _prune(target: CharacterBody3D) -> void:
	_prune_slots(target)
	for id in waiting.keys():
		var actor = waiting[id].actor.get_ref()
		if not _live(actor) or actor.home.player != target or clock - float(waiting[id].seen) > WAIT_TIMEOUT:
			waiting.erase(id)
	_prune_participants(target)

func _prune_participants(target: CharacterBody3D) -> void:
	for id in participants.keys():
		var actor = participants[id].get_ref()
		if not _live(actor) or actor.home.player != target:
			participants.erase(id)

func tick(target: CharacterBody3D, delta: float) -> void:
	# Several infected may tick this target in one physics frame. Advance once.
	var frame := Engine.get_physics_frames()
	if last_frame == frame:
		return
	last_frame = frame
	clock += delta
	_prune(target)
	if participants.size() <= 1:
		# Solo combat keeps its original attack timing.
		starts = 0
		rest_remaining = 0.0
		phase = "build"
	if phase == "peak" and slots.is_empty():
		phase = "recovery"
		rest_remaining = REST_SECONDS
	elif phase == "recovery":
		rest_remaining = maxf(0.0, rest_remaining - delta)
		if rest_remaining == 0.0:
			phase = "build"
			starts = 0
			participants.clear()
	if slots.is_empty() and waiting.is_empty():
		quiet += delta
		if quiet >= QUIET_RESET:
			starts = 0
			participants.clear()
			phase = "build"
			rest_remaining = 0.0
	else:
		quiet = 0.0

func request(actor: CharacterBody3D, target: CharacterBody3D) -> bool:
	# tick() prunes the full queue once per physics frame. Only the two
	# active slots and the head of the queue can affect admission now.
	var id := actor.get_instance_id()
	if not participants.has(id):
		participants[id] = weakref(actor)
	if not waiting.has(id):
		waiting[id] = {"actor": weakref(actor), "seen": clock}
	else:
		waiting[id].seen = clock
	if phase != "build":
		return false
	_prune_slots(target)
	if slots.size() >= MAX_SIMULTANEOUS:
		return false
	# An earlier actor may have died or switched targets in this same frame.
	while not waiting.is_empty():
		# End iteration before removing stale entries. Avoid copying the entire queue.
		var first: int
		for queued_id in waiting:
			first = queued_id
			break
		var candidate = waiting[first].actor.get_ref()
		if _live(candidate) and candidate.home.player == target:
			if first != id:
				return false
			break
		waiting.erase(first)
	if not waiting.has(id):
		return false
	waiting.erase(id)
	slots[id] = weakref(actor)
	quiet = 0.0
	starts += 1
	if starts >= BURST_SIZE:
		_prune_participants(target)
	if starts >= BURST_SIZE and participants.size() >= 2:
		# Existing windups resolve normally; only new attacks are delayed.
		phase = "peak"
	return true
