extends Node3D
## Experimental global budget for registered directional emitters.
## Caller supplies the current streamed building dictionary; no world-tree scan.
const RoomGI = preload("res://codigo/apresentacao/iluminacao/room_irradiance.gd")
const MAX_SOURCES := 2
const SAMPLES_PER_SOURCE := 2
const MAX_GLOBAL_SAMPLES := MAX_SOURCES * SAMPLES_PER_SOURCE
const MAX_REGISTERED := 16
var _registered: Dictionary = {}
var _slots: Dictionary = {}
var _buildings: Dictionary = {}
var _focus := Vector3.ZERO
var _clock := 0.25
var enabled := false
var portal_transfer_enabled := false
var portal_aperture_geometry := false
var manual_sources_enabled := true
var window_inward_bounce := false
var solar_source: DirectionalLight3D
var _window_sources: Dictionary = {}
const WINDOW_BOUNCE_GAIN := 0.38

# Automatically discovered aperture sources share the existing global budget.
# These entries are presentation-owned, never registered as gameplay equipment.
func sync_window_sources(entries: Dictionary, active: bool) -> void:
	var wanted: Dictionary={}
	if active:
		for entry: Dictionary in entries.values():
			var b:=entry.building.get_ref() as Node3D
			if not is_instance_valid(b) or not is_instance_valid(entry.holder):
				continue
			for source: SpotLight3D in entry.get("skylight",[]):
				if not is_instance_valid(source) or not source.is_visible_in_tree() or source.light_energy<=0.001:
					continue
				var key:=source.get_instance_id()
				wanted[key]={"source":weakref(source),"building":weakref(b),"floor":entry.state.y,"rect":source.get_meta("receiver_rect")}
	for key: int in _window_sources.keys():
		if not wanted.has(key) and not _registered.has(key):
			_release(key)
	if wanted.keys()!=_window_sources.keys():
		_clock=0.25
	_window_sources=wanted


func register_source(source: SpotLight3D) -> bool:
	if not is_instance_valid(source) or not source.is_inside_tree() or not is_inside_tree() or source.get_world_3d()!=get_world_3d():
		return false
	var key := source.get_instance_id()
	if _registered.has(key):
		return true
	_prune()
	if _registered.size()>=MAX_REGISTERED:
		return false
	_registered[key]=weakref(source)
	_clock=0.25
	return true

func unregister_source(source: SpotLight3D) -> void:
	if is_instance_valid(source):
		var key := source.get_instance_id()
		_registered.erase(key)
		_release(key)

func sync_regions(buildings: Dictionary, focus: Vector3, active: bool) -> void:
	# Weak references only: never retain streamed scene nodes.
	_buildings.clear()
	for key in buildings:
		var b: Variant = buildings[key]
		if is_instance_valid(b) and b is Node3D and b.is_inside_tree():
			_buildings[key]=weakref(b)
	_focus=focus
	enabled=active
	if not enabled:
		clear_slots()

func _prune() -> void:
	for key in _registered.keys():
		var source: Variant = _registered[key].get_ref()
		if not is_instance_valid(source) or not source.is_inside_tree():
			_registered.erase(key)
			_release(key)

func _release(key: int) -> void:
	if _slots.has(key):
		var slot: Variant = _slots[key]
		if is_instance_valid(slot):
			slot.clear_room()
			slot.free()
		_slots.erase(key)

func clear_slots() -> void:
	for key in _slots.keys():
		_release(key)

func _physics_process(delta: float) -> void:
	if not enabled:
		return
	_prune()
	_clock+=delta
	if _clock>=0.25:
		_clock=0.0
		_refresh()

func _room_for(source: SpotLight3D) -> Dictionary:
	for ref: WeakRef in _buildings.values():
		var b := ref.get_ref() as Node3D
		if not is_instance_valid(b) or not b.is_inside_tree():
			continue
		var state: Vector2i=b.get_meta("cutaway",Vector2i.ZERO)
		if state.x!=1:
			continue
		var local:=b.to_local(source.global_position)
		if local.y<state.y*3.2 or local.y>=(state.y+1)*3.2:
			continue
		var plan: Dictionary=b.get_meta("plan",{})
		for room: Dictionary in plan.get("rooms",[]):
			var rect: Rect2=room.rect
			if int(room.floor)==state.y and rect.has_point(Vector2(local.x,local.z)):
				return {"building":b,"floor":state.y,"rect":rect}
	return {}

func _refresh() -> void:
	var ranked: Array[Dictionary]=[]
	var sources: Dictionary=_registered.duplicate() if manual_sources_enabled else {}
	for key: int in _window_sources.keys():
		sources[key]=_window_sources[key].source
	for key: int in sources.keys():
		var source:=sources[key].get_ref() as SpotLight3D
		if not is_instance_valid(source) or not source.is_visible_in_tree() or source.light_energy<=0.0:
			continue
		var window_source:=_window_sources.has(key)
		var room: Dictionary={}
		if window_source:
			var info: Dictionary=_window_sources[key]
			var building:=info.building.get_ref() as Node3D
			if is_instance_valid(building) and building.get_meta("cutaway",Vector2i.ZERO)==Vector2i(1,info.floor):
				room={"building":building,"floor":info.floor,"rect":info.rect}
		else:
			room=_room_for(source)
		if room.is_empty():
			continue
		var score:=source.light_energy/(1.0+source.global_position.distance_squared_to(_focus)*0.12)
		if _slots.has(key):
			score*=1.12 # modest hysteresis to avoid swapping near-ties
		ranked.append({"key":key,"source":source,"room":room,"score":score,"window":window_source})
	ranked.sort_custom(func(a: Dictionary,b: Dictionary)->bool: return a.key<b.key if is_equal_approx(a.score,b.score) else a.score>b.score)
	if ranked.size()>MAX_SOURCES:
		ranked.resize(MAX_SOURCES)
	var wanted: Dictionary={}
	for candidate in ranked:
		wanted[candidate.key]=true
	# Free losers before allocating winners; budget holds even during transitions.
	for key: int in _slots.keys():
		if not wanted.has(key):
			_release(key)
	for candidate in ranked:
		var key: int=candidate.key
		if not _slots.has(key):
			var slot=RoomGI.new()
			slot.sample_limit=SAMPLES_PER_SOURCE
			if candidate.window:
				slot.bounce_gain=WINDOW_BOUNCE_GAIN
			add_child(slot)
			_slots[key]=slot
		var room: Dictionary=candidate.room
		var spatial:bool=window_inward_bounce and candidate.window
		if _slots[key].inward_bounce!=spatial:
			_slots[key].inward_bounce=spatial
			_slots[key]._refresh_clock=1.0
		_slots[key].portal_transfer_enabled=portal_transfer_enabled and not candidate.window
		_slots[key].portal_aperture_geometry=portal_aperture_geometry
		_slots[key].bind_solar(solar_source if candidate.window else null)
		_slots[key].bind_room(room.building,room.floor,room.rect,candidate.source)

func allocated_samples() -> int:
	var total:=0
	for slot in _slots.values():
		total+=slot._samples.size()
	return total
