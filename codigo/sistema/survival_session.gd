extends RefCounted
## Explicitly owned survival run; constructing this model never reads a save.

const KINDS := ["food", "water", "medicine", "scrap", "ammo"]

var inventory: Dictionary = {"food": 0, "water": 0, "medicine": 0, "scrap": 0, "ammo": 0}
var stash: Dictionary = {"food": 2, "water": 2, "medicine": 1, "scrap": 4, "ammo": 6}
var capacity: int = 8
var hunger: float = 100.0
var thirst: float = 100.0
var health: float = 100.0
var minute: float = 16.0 * 60.0
var in_shelter: bool = true
var resting: bool = false
var expedition: int = 0
var condition_index: int = 0
var collected: Dictionary = {}
var firearm_durability: float = 100.0
var melee_durability: float = 100.0
var handling_level: int = 0

func bag_count() -> int:
	var total := 0
	for kind in KINDS:
		total += inventory[kind]
	return total

func collect(id: String, kind: String) -> bool:
	if id.is_empty() or kind not in KINDS or collected.has(id) or bag_count() >= capacity:
		return false
	inventory[kind] += 1
	collected[id] = true
	return true

func deposit() -> void:
	for kind in KINDS:
		stash[kind] += inventory[kind]
		inventory[kind] = 0

func begin_outing() -> void:
	if not in_shelter:
		return
	in_shelter = false
	resting = false
	expedition += 1
	condition_index = (expedition - 1) % 3

func return_home() -> void:
	# A repeated arrival is not a new transition and must not cancel rest.
	if in_shelter:
		return
	in_shelter = true
	resting = false
	deposit()

func consume(kind: String) -> bool:
	if kind not in ["food", "water", "medicine"]:
		return false
	if (kind == "food" and hunger >= 100.0) or (kind == "water" and thirst >= 100.0) or (kind == "medicine" and health >= 100.0):
		return false
	var source: Dictionary = stash if in_shelter else inventory
	if source[kind] <= 0:
		return false
	source[kind] -= 1
	match kind:
		"food": hunger = minf(100.0, hunger + 35.0)
		"water": thirst = minf(100.0, thirst + 40.0)
		"medicine": health = minf(100.0, health + 35.0)
	return true

func die() -> void:
	for kind in KINDS:
		inventory[kind] = 0
	in_shelter = true
	resting = false
	health = 55.0
	hunger = maxf(hunger, 35.0)
	thirst = maxf(thirst, 35.0)

func tick(delta: float) -> void:
	if not is_finite(delta) or delta <= 0.0:
		return
	if not in_shelter or resting:
		minute = fposmod(minute + delta * 1.5, 1440.0)
	if not in_shelter:
		# Integrate each health rate only over the time its condition holds.
		var healing_seconds := clampf(minf((hunger - 50.0) / 0.10, (thirst - 50.0) / 0.16), 0.0, delta)
		var starvation_seconds := delta - clampf(minf(hunger / 0.10, thirst / 0.16), 0.0, delta)
		hunger = maxf(0.0, hunger - delta * 0.10)
		thirst = maxf(0.0, thirst - delta * 0.16)
		health = minf(100.0, health + healing_seconds * 0.25)
		health = maxf(0.0, health - starvation_seconds * 0.8)
	else:
		# Shelter needs stay constant: simultaneous recovery and starvation
		# combine before applying the health bounds, regardless of tick size.
		var health_rate := 2.0 if resting else 0.0
		if hunger <= 0.0 or thirst <= 0.0:
			health_rate -= 0.8
		health = clampf(health + delta * health_rate, 0.0, 100.0)

func is_night() -> bool:
	return minute >= 1080.0 or minute < 360.0

func minutes_until_dark() -> float:
	return 0.0 if is_night() else 1080.0 - minute

func reload_duration() -> float:
	return 2.2 if handling_level == 0 else 1.5

func repair_weapon(kind: String) -> bool:
	if not in_shelter or stash.scrap < 2 or kind not in ["firearm", "melee"]:
		return false
	if (firearm_durability if kind == "firearm" else melee_durability) >= 100.0:
		return false
	stash.scrap -= 2
	if kind == "firearm":
		firearm_durability = 100.0
	else:
		melee_durability = 100.0
	return true

func upgrade_handling() -> bool:
	if not in_shelter or handling_level != 0 or stash.scrap < 4:
		return false
	stash.scrap -= 4
	handling_level = 1
	return true

const SAVE_VERSION := 1
const SAVE_MODEL := "survival_session"
const MAX_JSON_INTEGER := 9007199254740991.0
const STATE_FIELDS := ["inventory", "stash", "capacity", "hunger", "thirst", "health", "minute",
	"in_shelter", "resting", "expedition", "condition_index", "collected",
	"firearm_durability", "melee_durability", "handling_level"]

## Detached envelope for embedding in a world checkpoint (no filesystem IO).
func to_dict() -> Dictionary:
	var state: Dictionary = {}
	for field in STATE_FIELDS:
		var value = get(field)
		state[field] = value.duplicate(true) if value is Dictionary else value
	return {"model": SAVE_MODEL, "version": SAVE_VERSION, "state": state}

## Reject invalid checkpoints before changing any live model field.
func apply_dict(data: Dictionary) -> Error:
	if not _valid_document(data):
		return ERR_INVALID_DATA
	var state: Dictionary = data.state.duplicate(true)
	for container in ["inventory", "stash"]:
		for kind in KINDS:
			state[container][kind] = int(state[container][kind])
	for field in ["capacity", "expedition", "condition_index", "handling_level"]:
		state[field] = int(state[field])
	for field in STATE_FIELDS:
		set(field, state[field])
	return OK

## No default path or automatic loading: callers explicitly own this save file.
## A sibling .tmp is renamed only after a complete, validated write.
func save_to(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var document := to_dict()
	if not _valid_document(document):
		return ERR_INVALID_DATA
	var temporary := path + ".tmp"
	# Never truncate a pre-existing sidecar, which this operation does not own.
	if FileAccess.file_exists(temporary) or DirAccess.dir_exists_absolute(temporary):
		return ERR_ALREADY_EXISTS
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(document, "", true, true))
	file.flush()
	var write_error := file.get_error()
	file.close()
	if write_error != OK:
		_discard_temporary(temporary)
		return write_error
	var rename_error := DirAccess.rename_absolute(temporary, path)
	if rename_error != OK:
		_discard_temporary(temporary)
	return rename_error

func load_from(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	var text := file.get_as_text()
	var read_error := file.get_error()
	file.close()
	if read_error != OK and read_error != ERR_FILE_EOF:
		return read_error
	var parser := JSON.new()
	var parse_error := parser.parse(text)
	if parse_error != OK:
		return parse_error
	if not parser.data is Dictionary:
		return ERR_INVALID_DATA
	return apply_dict(parser.data)

func _discard_temporary(path: String) -> void:
	var error := DirAccess.remove_absolute(path)
	if error != OK:
		push_warning("Survival save could not remove its temporary file: %s (%s)" % [path, error_string(error)])

func _number_between(value: Variant, minimum: float, maximum: float) -> bool:
	if typeof(value) != TYPE_INT and typeof(value) != TYPE_FLOAT:
		return false
	return is_finite(float(value)) and float(value) >= minimum and float(value) <= maximum

func _whole_between(value: Variant, minimum: float, maximum: float) -> bool:
	return _number_between(value, minimum, maximum) and float(value) == floorf(float(value))

func _valid_counts(value: Variant) -> bool:
	if not value is Dictionary or value.size() != KINDS.size():
		return false
	for kind in KINDS:
		if not value.has(kind) or not _whole_between(value[kind], 0.0, MAX_JSON_INTEGER):
			return false
	return true

func _valid_document(document: Variant) -> bool:
	if not document is Dictionary or document.size() != 3:
		return false
	if document.get("model") != SAVE_MODEL or not _whole_between(document.get("version"), 1.0, 1.0):
		return false
	var state = document.get("state")
	if not state is Dictionary or state.size() != STATE_FIELDS.size():
		return false
	for field in STATE_FIELDS:
		if not state.has(field):
			return false
	if not _valid_counts(state.inventory) or not _valid_counts(state.stash):
		return false
	if not _whole_between(state.capacity, 8.0, 8.0):
		return false
	var total := 0.0
	for kind in KINDS:
		total += float(state.inventory[kind])
	if total > float(state.capacity):
		return false
	for field in ["hunger", "thirst", "health", "firearm_durability", "melee_durability"]:
		if not _number_between(state[field], 0.0, 100.0):
			return false
	if not _number_between(state.minute, 0.0, 1440.0) or float(state.minute) >= 1440.0:
		return false
	if typeof(state.in_shelter) != TYPE_BOOL or typeof(state.resting) != TYPE_BOOL:
		return false
	if state.resting and not state.in_shelter:
		return false
	if not _whole_between(state.expedition, 0.0, MAX_JSON_INTEGER):
		return false
	if not _whole_between(state.condition_index, 0.0, 2.0) or not _whole_between(state.handling_level, 0.0, 1.0):
		return false
	var expected_condition := 0 if int(state.expedition) == 0 else (int(state.expedition) - 1) % 3
	if int(state.condition_index) != expected_condition:
		return false
	if not state.collected is Dictionary:
		return false
	for id in state.collected:
		if not id is String or id.is_empty() or typeof(state.collected[id]) != TYPE_BOOL or not state.collected[id]:
			return false
	return true
