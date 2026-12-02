extends SceneTree
## Integration contract for the actual authored garden, not the branch bench.
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
    call_deferred("run")

func check(value: bool, message: String) -> void:
    (passed if value else failed).append(message)
    print(("PASS " if value else "FAIL ") + message)

func finish() -> void:
    print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
    quit(0 if failed.is_empty() else 1)

func event(action_: String, pressed_: bool) -> void:
    var value := InputEventAction.new()
    value.action = action_
    value.pressed = pressed_
    value.strength = 1.0 if pressed_ else 0.0
    Input.parse_input_event(value)
    Input.flush_buffered_events()

func run() -> void:
    create_timer(220.0, true).timeout.connect(func(): push_error("GARDEN CONTACT INTEGRATION TIMEOUT"); quit(1))
    var scene: Node3D = load("res://cenas/prototipos/residential_quality.tscn").instantiate()
    scene.enable_sdfgi = false
    root.add_child(scene)
    var contact: Node = scene.get_node_or_null("ResidentialGardenContact")
    check(contact != null, "real residential entry installs garden contact without a private bench")
    if contact == null:
        scene.free()
        finish()
        return
    var wind: Node = scene.get_node("ResidentialWindController")
    wind.set_process(false)
    check(not contact.active and scene.controls.get_node_or_null("VisitGarden") != null, "default inspection retains its view with an explicit garden visit control")
    var camera_before: Transform3D = scene.camera.transform
    var target_before: Vector3 = scene.target
    check(contact.start_visit(), "visiting starts actual scene contact and a controllable actor")
    if not contact.active:
        scene.free()
        finish()
        return
    contact.set_physics_process(false)
    contact.visitor.set_physics_process(false)
    check(contact.inventory.plants == 18 and contact.inventory.leaves == 47374, "all eighteen existing shrub roots and actual forty-seven-thousand leaf identities are mapped")
    # CapsuleShape3D stores these properties in native float32, not JSON float64.
    var expected_capsule := PackedFloat32Array([0.17, 1.7])
    check(contact.visitor.get_node("Capsule").shape.radius == expected_capsule[0] and contact.visitor.get_node("Capsule").shape.height == expected_capsule[1], "contact uses the real visitor capsule dimensions")
    var initial: Vector3 = contact.visitor.position
    event("move_right", true)
    contact.visitor._physics_process(0.05)
    event("move_right", false)
    var moved: Vector3 = contact.visitor.position
    check(moved.distance_to(initial) > 0.01 and moved.distance_to(initial) <= 0.12, "mapped input moves the actual visitor freely instead of replaying the old corridor")
    contact.visitor._physics_process(0.05)
    check(contact.visitor.position == moved, "releasing movement holds the actor while plants can continue")
    contact.visitor._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
    event("move_up", true)
    contact.visitor._physics_process(0.05)
    check(contact.visitor.position == moved, "focus loss does not leave a held walking command active")
    event("move_up", false)
    contact.visitor._physics_process(0.05)
    var plant: Dictionary = contact._plants[0]
    var candidate: Dictionary = plant.leaves[plant.leaves.size() - 1]
    var world_pose: Transform3D = plant.source.root.global_transform * Transform3D(candidate.source_pose)
    contact.visitor.global_position = Vector3(world_pose.origin.x + 0.22, 0.025, world_pose.origin.z)
    var native_steps: int = 0
    for i in 12:
        contact.advance_contact(0.05)
        native_steps += 1
        await process_frame
    var audit: Dictionary = contact.audit_contact()
    check(audit.ok and audit.copied_plants > 0, "actual source plant batches are replaced only by owned contact copies with preserved materials")
    check(audit.contact_queries > 0 and audit.promoted_leaves > 0, "nearby actual leaf surfaces receive internal blade/contact updates")
    check(audit.maximum_branch_motion > 0.000001 and audit.maximum_leaf_bend > 0.000001, "connected wood and leaf blades both deform in the real garden")
    check(contact.inventory.low_batches_untouched == ["Meadow", "BroadLeaves", "RootedStems"], "low planting and other garden variants are not replaced")
    check(wind.audit_wind().ok, "wind and contact share a supported ownership audit rather than two writers on source buffers")
    var visitor_ref: WeakRef = weakref(contact.visitor)
    contact.stop_visit()
    check(not contact.active and visitor_ref.get_ref() == null and contact._plants.is_empty(), "leaving the garden visit frees owned actor and deformation state")
    check(scene.camera.transform == camera_before and scene.target == target_before, "leaving restores the exact inspection camera")
    check(wind.audit_wind().ok and wind.get_wind_helper().audit("b").ok, "all original upper batches and resource hashes are restored after contact")
    check(contact.start_visit() and contact.active, "visit can restart without duplicate actors or stale state")
    contact.set_physics_process(false)
    contact.visitor.set_physics_process(false)
    check(wind.stop_wind() and not contact.active and contact.visitor == null, "stopping wind safely releases its delegated contact before destroying the assembly")
    check(wind.start_wind() and contact.start_visit(), "rebuilt wind can bind a fresh contact visit")
    contact.stop_visit()
    scene.free()
    await process_frame
    check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn", "campaign entry and saves remain outside this garden-only integration")
    finish()
