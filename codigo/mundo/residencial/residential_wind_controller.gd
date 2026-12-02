extends Node
## Proposal adapter: only the qualified Mixed visual wind, never actor/contact input.
const GardenWind = preload("res://codigo/mundo/residencial/residential_garden_wind.gd")
const SCRIPT_PATH: String = "res://codigo/mundo/residencial/residential_wind_controller.gd"
const CONTROLLER_NAME: String = "ResidentialWindController"

var last_errors: Array[String] = []
var _helper: GardenWind
var _active: bool = false
var _exiting: bool = false
var _retired_root: Node3D

static func apply(scene: Node3D) -> bool:
    if not is_instance_valid(scene) or not scene.is_inside_tree() or scene.is_queued_for_deletion():
        push_error("Residential wind requires a live residential scene")
        return false
    if scene.get("garden_wind_enabled") != true or scene.get("garden_variant") != "Mixed":
        push_error("Residential wind is limited to enabled Mixed gardens")
        return false
    var script: GDScript = load(SCRIPT_PATH) as GDScript
    var existing: Node = scene.get_node_or_null(NodePath(CONTROLLER_NAME))
    if existing != null:
        if existing.get_script() != script or existing.is_queued_for_deletion():
            push_error("Residential wind controller name conflict")
            return false
        return bool(existing.call("start_wind"))
    var controller: Node = script.new()
    controller.name = CONTROLLER_NAME
    scene.add_child(controller)
    if bool(controller.call("start_wind")):
        return true
    scene.remove_child(controller)
    controller.free()
    return false

func _init() -> void:
    process_mode = Node.PROCESS_MODE_PAUSABLE
    set_process(false)

func _enter_tree() -> void:
    _exiting = false

func _ready() -> void:
    set_process(false)

func get_wind_helper() -> GardenWind:
    ## Observer access only. Mutating the helper outside this adapter is unsupported.
    return _helper

func audit_wind() -> Dictionary:
    if not _active or _helper == null:
        return {"ok": false, "errors": ["Residential wind is stopped"], "active": false}
    var contact: Node = get_parent().get_node_or_null("ResidentialGardenContact")
    if contact != null and contact.get("active") == true:
        return contact.call("audit_contact")
    return _helper.audit("b")

func _report(errors: Array, context: String) -> void:
    for error: Variant in errors:
        var message: String = context + ": " + str(error)
        last_errors.append(message)
        push_error(message)

func start_wind() -> bool:
    if _active:
        # Repeat apply/start is identity-preserving and does not reset elapsed time.
        var current: Dictionary = audit_wind()
        if not bool(current.ok):
            return _fail(current.errors, "Residential wind repeat start")
        return true
    var scene: Node3D = get_parent() as Node3D
    if _exiting or not is_inside_tree() or is_queued_for_deletion() or not is_instance_valid(scene) or scene.is_queued_for_deletion():
        _report(["Controller/source is not live"], "Residential wind start")
        return false
    if scene.get("garden_wind_enabled") != true or scene.get("garden_variant") != "Mixed":
        _report(["Only enabled Mixed gardens are supported"], "Residential wind start")
        return false
    # A removed/reinserted scene must explicitly restart, outside exit traversal.
    if is_instance_valid(_retired_root):
        _retired_root.free()
    _retired_root = null
    last_errors.clear()
    _helper = GardenWind.new()
    var prepared: Dictionary = _helper.prepare(scene)
    if not bool(prepared.ok):
        return _fail(prepared.errors, "Residential wind prepare")
    var selected: Dictionary = _helper.select("b")
    if not bool(selected.ok):
        return _fail(selected.errors, "Residential wind activation")
    _active = true
    set_process(true)
    return true

func stop_wind() -> bool:
    var contact: Node = get_parent().get_node_or_null("ResidentialGardenContact") if get_parent() != null else null
    if contact != null and contact.get("active") == true:
        contact.call("stop_visit")
    _active = false
    set_process(false)
    if _helper == null:
        return true
    # Explicit stop runs while the source is live; cleanup restores source visibility
    # even if its own audit fails, and releases the responses and owned hierarchy.
    var restored: Dictionary = _helper.cleanup()
    _helper = null
    if not bool(restored.ok):
        _report(restored.errors, "Residential wind cleanup")
        return false
    return true

func _fail(errors: Array, context: String) -> bool:
    _report(errors, context)
    stop_wind()
    return false

func _process(delta: float) -> void:
    if not _active or _helper == null or _exiting or not can_process():
        return
    # The qualified helper accepts delta ONLY. Wind is fixed on and proximity off;
    # there are no strength knobs, actor samples, time clamps or synthetic substeps.
    var advanced: Dictionary = _helper.advance(delta)
    if not bool(advanced.ok):
        _fail(advanced.errors, "Residential wind update")

func _exit_tree() -> void:
    _exiting = true
    _active = false
    set_process(false)
    if _helper == null:
        return
    # Do NOT call cleanup/audit here: siblings may already have exited/freed and
    # removing owned_root synchronously can mutate a parent's blocked child list.
    # Restore only this helper's visibility writes, guarded per source node.
    for record: Dictionary in _helper._sources:
        if not bool(record.low):
            var source: MultiMeshInstance3D = record.node
            if is_instance_valid(source):
                source.visible = bool(record.visible)
    # release() normally resets a plant basis. Clear target first during teardown,
    # so no transform access is attempted on a scene being recursively destroyed.
    for record: Dictionary in _helper.plant_records:
        var response: RefCounted = record.response
        response.wind = false
        response.proximity = false
        response.target = null
        response.release()
    _retired_root = _helper.owned_root
    if is_instance_valid(_retired_root):
        _retired_root.visible = false
        if _retired_root.get_parent() != null:
            _retired_root.queue_free()
        else:
            _retired_root.free()
            _retired_root = null
    _helper.owned_root = null
    _helper._prepared = false
    _helper._reset_storage()
    _helper = null
