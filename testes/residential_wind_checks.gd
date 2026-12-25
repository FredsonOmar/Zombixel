extends SceneTree
## Resource/lifecycle integration. Headless retained uploads are NOT GPU evidence.
const SCENE: String = "res://cenas/prototipos/residential_quality.tscn"
const MIXED: String = "ResidentialLandscape/ResidentialMixedLeafProfiles"
const Adapter = preload("res://codigo/mundo/residencial/residential_wind_controller.gd")
const Motion = preload("res://codigo/mundo/residencial/residential_vegetation_motion_math.gd")
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
    if DisplayServer.get_name() != "headless":
        root.set_flag(Window.FLAG_NO_FOCUS, true)
        root.mouse_passthrough = true
    call_deferred("run")

func check(ok: bool, label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ") + label)

func finish() -> void:
    paused = false
    print("RESULT ", JSON.stringify({"passed": passed, "failed": failed, "kind": "resource"}))
    quit(0 if failed.is_empty() else 1)

func properties(object: Object) -> Dictionary:
    var values: Dictionary = {}
    for property: Dictionary in object.get_property_list():
        if (int(property.usage) & PROPERTY_USAGE_STORAGE) == 0:
            continue
        var key: String = str(property.name)
        var value: Variant = object.get(key)
        values[key] = value.duplicate(true) if value is Array or value is Dictionary else value
    return values

func protected_snapshot(scene: Node3D, helper: RefCounted) -> Array:
    # The helper audits the complete Mixed sources, shared resources and owned
    # batches. Independently retain nonvegetation, other vegetation, camera, HUD,
    # lights and environment. Do not infer their preservation from plant counts.
    var result: Array = []
    var mixed: Node = scene.get_node(MIXED)
    for node: Node in scene.find_children("*", "", true, false):
        if node == mixed or mixed.is_ancestor_of(node) or node == helper.owned_root or helper.owned_root.is_ancestor_of(node) or node.name == Adapter.CONTROLLER_NAME:
            continue
        result.append([node.get_instance_id(), node.get_parent().get_instance_id(), properties(node)])
        if node is MultiMeshInstance3D and node.multimesh != null:
            var data: PackedFloat32Array = node.get_meta("headless_instance_upload", PackedFloat32Array()) if DisplayServer.get_name() == "headless" else RenderingServer.multimesh_get_buffer(node.multimesh.get_rid())
            result.append([node.multimesh, properties(node.multimesh), data.duplicate()])
        if node is MeshInstance3D and node.mesh != null:
            for surface: int in node.mesh.get_surface_count():
                result.append(var_to_bytes(node.mesh.surface_get_arrays(surface)))
    var materials: Dictionary = scene.get("materials")
    for key: String in materials:
        var material: Material = materials[key]
        result.append([key, material, properties(material)])
    var lighting: RefCounted = scene.get("lighting")
    result.append([lighting.environment, properties(lighting.environment), lighting.sky_material, properties(lighting.sky_material)])
    return result

func state(helper: RefCounted) -> Array:
    var result: Array = []
    for record: Dictionary in helper.plant_records:
        var response: RefCounted = record.response
        result.append([int(record.source_plant_id), record.root.transform, response.offset, response.velocity, response.elapsed])
    return result

func at_rest(helper: RefCounted) -> bool:
    if helper.plant_records.size() != 18:
        return false
    for record: Dictionary in helper.plant_records:
        var response: RefCounted = record.response
        if record.root.basis != Basis.IDENTITY or response.offset != Vector2.ZERO or response.velocity != Vector2.ZERO or response.elapsed != float(record.source_plant_id) * 0.371 or not response.wind or response.proximity:
            return false
    return true

func inventory_ok(helper: RefCounted) -> bool:
    var inventory: Dictionary = helper.inventory
    if int(inventory.get("plants", 0)) != 18 or int(inventory.get("roots", 0)) != 18 or int(inventory.get("colonies", 0)) != 6 or int(inventory.get("upper_source_batches", 0)) != 9 or int(inventory.get("owned_batches", 0)) != 90:
        return false
    if inventory.get("low_batches_untouched") != ["Meadow", "BroadLeaves", "RootedStems"] or helper.controlled_nodes.size() != 9:
        return false
    var identities: Array[int] = []
    for record: Dictionary in helper.plant_records:
        identities.append(int(record.source_plant_id))
        if record.root.name != "SourcePlant_%02d" % int(record.source_plant_id) or record.root.get_parent() != helper.owned_root or record.root.position != Vector3(record.root_scene):
            return false
    identities.sort()
    var expected: Array[int] = []
    for index: int in 18:
        expected.append(index)
    return identities == expected and bool(helper.audit("b").ok)

func source_visible(scene: Node3D) -> bool:
    var holder: Node3D = scene.get_node(MIXED) as Node3D
    for node: MultiMeshInstance3D in holder.get_children():
        if not node.visible or not node.is_visible_in_tree():
            return false
    return true

func deterministic_steps(controller: Node, helper: RefCounted) -> Array:
    var reset: Dictionary = helper.zero()
    check(bool(reset.ok) and at_rest(helper), "zero restores exact root rest and original deterministic phase offsets")
    var oracle: Array[Dictionary] = []
    for record: Dictionary in helper.plant_records:
        oracle.append({"elapsed": float(record.source_plant_id) * 0.371, "offset": Vector2.ZERO, "velocity": Vector2.ZERO})
    var exact: bool = true
    for delta: float in [0.016, 0.033, 0.125, 0.25]:
        # Drive the adapter's real callback, not an alternate helper-only path.
        controller.call("_process", delta)
        for index: int in 18:
            var record: Dictionary = helper.plant_records[index]
            var sample: Dictionary = oracle[index]
            sample.elapsed = float(sample.elapsed) + delta
            var goal: Vector2 = Motion.wind_target(float(sample.elapsed), 0.73, float(record.height) * 0.055, Vector2(1, 0.35))
            var next: Dictionary = Motion.spring_step(sample.offset, sample.velocity, goal, 9.0, delta, float(record.height) * 0.18)
            sample.offset = next.offset
            sample.velocity = next.velocity
            var response: RefCounted = record.response
            exact = exact and response.elapsed == float(sample.elapsed) and response.offset == Vector2(sample.offset) and response.velocity == Vector2(sample.velocity) and response.wind and not response.proximity
    check(exact and bool(helper.audit("b").ok), "actual delta and unchanged fixture equation/strengths; no clamp substeps or actor response")
    return state(helper)

func run() -> void:
    create_timer(220.0, true).timeout.connect(func(): push_error("RESIDENTIAL WIND TIMEOUT"); quit(1))
    var packed: PackedScene = load(SCENE) as PackedScene
    check(packed != null, "actual residential SCENE entry point available")
    if packed == null:
        finish()
        return
    # Do not set the export true or invoke apply before this assertion: the real
    # entry point must activate its DEFAULT Mixed wind itself, including headless.
    var scene: Node3D = packed.instantiate() as Node3D
    root.add_child(scene)
    var controller: Node = scene.get_node_or_null(NodePath(Adapter.CONTROLLER_NAME))
    var active: bool = scene.get("garden_wind_enabled") == true and scene.get("garden_variant") == "Mixed" and controller != null
    check(active, "default scene automatically creates ResidentialWindController with enabled Mixed wind")
    if not active:
        scene.free()
        finish()
        return
    var helper: RefCounted = controller.call("get_wind_helper")
    check(helper != null and controller.is_processing(), "automatic update enabled without renderer/headless bypass")
    if helper == null:
        scene.free()
        finish()
        return
    var automatic_start: Array = state(helper)
    await process_frame
    await process_frame
    check(state(helper) != automatic_start and bool(controller.call("audit_wind").ok), "real automatic frames advance active wind")
    controller.set_process(false)
    var complete: bool = inventory_ok(helper)
    check(complete, "exact eighteen source plant identities nine upper sources ninety owned batches; complete audited coverage")
    if not complete:
        helper = null
        scene.free()
        finish()
        return
    var protected_before: Array = protected_snapshot(scene, helper)
    var first: Array = deterministic_steps(controller, helper)
    var owned_id: int = helper.owned_root.get_instance_id()
    var controller_id: int = controller.get_instance_id()
    check(Adapter.apply(scene) and controller.get_instance_id() == controller_id and helper.owned_root.get_instance_id() == owned_id and state(helper) == first and scene.find_children(Adapter.CONTROLLER_NAME, "", true, false).size() == 1, "repeat apply is idempotent without new roots identities or phase reset")
    check(deterministic_steps(controller, helper) == first, "same zero and delta sequence exactly reproduces all response states")
    check(protected_snapshot(scene, helper) == protected_before and bool(helper.audit("b").ok), "low three source batches materials geometry nonvegetation camera lights environment and HUD preserved")

    controller.set_process(true)
    paused = true
    var before_pause: Array = state(helper)
    await process_frame
    await process_frame
    check(state(helper) == before_pause and not controller.can_process(), "SceneTree pause freezes wind without accumulating deferred time")
    paused = false
    await process_frame
    await process_frame
    controller.set_process(false)
    check(state(helper) != before_pause and bool(helper.audit("b").ok), "resume advances normally from paused state")
    var helper_weak: WeakRef = weakref(helper)
    var root_weak: WeakRef = weakref(helper.owned_root)
    var response_weak: WeakRef = weakref(helper.plant_records[0].response)
    check(bool(controller.call("stop_wind")) and not controller.is_processing() and controller.call("get_wind_helper") == null and source_visible(scene) and scene.find_children("ResidentialGardenWind", "", true, false).is_empty(), "stop releases assembly and restores original upper visibility")
    helper = null
    check(helper_weak.get_ref() == null and root_weak.get_ref() == null and response_weak.get_ref() == null and bool(controller.call("stop_wind")), "stop is idempotent and frees helper response and owned root")
    check(bool(controller.call("start_wind")), "explicit restart rebuilds active wind")
    helper = controller.call("get_wind_helper")
    if helper == null:
        scene.free()
        finish()
        return
    controller.set_process(false)
    check(at_rest(helper) and inventory_ok(helper) and protected_snapshot(scene, helper) == protected_before, "restart preserves sources and begins at exact deterministic rest")
    check(deterministic_steps(controller, helper) == first, "restart reproduces complete original wind sequence")
    # Release resource snapshots before tearing down their owners.
    protected_before.clear()

    helper_weak = weakref(helper)
    response_weak = weakref(helper.plant_records[0].response)
    helper = null
    root.remove_child(scene)
    check(controller.call("get_wind_helper") == null and not controller.is_processing() and helper_weak.get_ref() == null and response_weak.get_ref() == null, "scene exit disables updates and releases RefCounted state without auditing exiting siblings")
    root.add_child(scene)
    check(bool(controller.call("start_wind")), "removed scene supports explicit restart after reentry")
    helper = controller.call("get_wind_helper")
    if helper == null:
        scene.free()
        finish()
        return
    controller.set_process(false)
    check(at_rest(helper) and inventory_ok(helper), "reentry has one complete assembly at original rest")
    helper_weak = weakref(helper)
    root_weak = weakref(helper.owned_root)
    response_weak = weakref(helper.plant_records[0].response)
    helper = null
    scene.free()
    await process_frame
    check(helper_weak.get_ref() == null and root_weak.get_ref() == null and response_weak.get_ref() == null, "freeing active scene releases controller helper plants responses and queued assembly")

    for variant: String in ["Original", "Layered", "Sprays", "Mixed"]:
        var other: Node3D = packed.instantiate() as Node3D
        other.set("garden_variant", variant)
        if variant == "Mixed":
            other.set("garden_wind_enabled", false)
        root.add_child(other)
        await process_frame
        check(other.get_node_or_null(NodePath(Adapter.CONTROLLER_NAME)) == null and other.find_children("ResidentialGardenWind", "", true, false).is_empty(), variant + (" opt-out" if variant == "Mixed" else " variant") + " remains outside wind scope")
        if variant == "Mixed":
            check(source_visible(other), "disabled Mixed retains original static source geometry")
        other.queue_free()
        await process_frame
    var rebuilt: Node3D = packed.instantiate() as Node3D
    root.add_child(rebuilt)
    var rebuilt_controller: Node = rebuilt.get_node_or_null(NodePath(Adapter.CONTROLLER_NAME))
    check(rebuilt_controller != null, "independent default scene automatically activates wind again")
    if rebuilt_controller != null:
        rebuilt_controller.set_process(false)
        var rebuilt_helper: RefCounted = rebuilt_controller.call("get_wind_helper")
        check(rebuilt_helper != null and inventory_ok(rebuilt_helper) and deterministic_steps(rebuilt_controller, rebuilt_helper) == first, "independent default rebuild reproduces complete deterministic motion")
        rebuilt_helper = null
    rebuilt.queue_free()
    await process_frame
    check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn", "campaign entry point remains unchanged")
    print("WIND READBACK: ", "retained CPU uploads only; NOT GPU or visual evidence" if DisplayServer.get_name() == "headless" else "RenderingServer native buffers; visual acceptance remains separate")
    call_deferred("finish")
