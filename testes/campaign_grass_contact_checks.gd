extends SceneTree
## Real campaign character → resident streamed grass → native shader payload.
var passed: Array[String] = []
var failed: Array[String] = []
var game

func _initialize() -> void:
    call_deferred("run")

func check(value: bool, message: String) -> void:
    (passed if value else failed).append(message)
    print(("PASS " if value else "FAIL ") + message)

func frames(count: int) -> void:
    for i in count:
        await physics_frame
    await process_frame

func done() -> void:
    for action: String in ["move_up", "move_down", "move_left", "move_right"]:
        Input.action_release(action)
    if is_instance_valid(game):
        game.free()
    print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
    quit(0 if failed.is_empty() else 1)

func run() -> void:
    create_timer(160.0, true).timeout.connect(func(): push_error("CAMPAIGN GRASS CONTACT TIMEOUT"); quit(1))
    game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
    game.start_in_developer_mode = false
    game.automatic_persistence = false
    game.seed_override = 812
    root.add_child(game)
    current_scene = game
    await frames(3)
    var stream: Node = game.environment_stream
    check(stream.get("grass_fields") is Dictionary and stream.has_method("advance_grass"), "playable campaign streamer owns tall grass contact, not a residential visitor")
    if not stream.get("grass_fields") is Dictionary:
        done()
        return
    var city: Rect2 = game.campaign.layout.city
    var peripheral := Vector2(city.end.x + 192.0, city.get_center().y)
    game.player.position = Vector3(peripheral.x, game.campaign.layout.height_at(peripheral) + 0.02, peripheral.y)
    game.campaign.set_position(game.local_identity, game.player.position)
    game.refresh_stream(true)
    await frames(2)
    check(not stream.grass_fields.is_empty(), "normal streamed natural terrain contains real grass patches")
    if stream.grass_fields.is_empty():
        done()
        return
    game.set_physics_process(false)
    for actor in game.enemies:
        actor.set_physics_process(false)
    var field: Node = stream.grass_fields.values()[0]
    var pose: Transform3D = field.poses[0]
    var tuft: Vector3 = field.to_global(pose.origin)
    var actor_id: int = game.player.get_instance_id()
    game.player.position = tuft + Vector3(0.38, 0.02, 0.0)
    game.player.velocity = Vector3.ZERO
    game.campaign.set_position(game.local_identity, game.player.position)
    stream.reset_grass_contact()
    var original: PackedFloat32Array = field._payload.duplicate()
    var root_before: Vector3 = field.rendered_vertex(0, Vector3.ZERO)
    game._update_grass_contact(0.05)
    check(stream.grass_contact_samples.size() >= 1, "production root samples actual survivor capsule for grass every simulation step")
    var shape: CapsuleShape3D
    for child in game.player.get_children():
        if child is CollisionShape3D and child.shape is CapsuleShape3D:
            shape = child.shape
            break
    var sample: Dictionary = stream.grass_contact_samples[0]
    check(shape != null and float(sample.radius) == shape.radius and float(sample.height) == shape.height, "grass receives the campaign collider dimensions instead of the old test capsule")
    for i in 20:
        game._update_grass_contact(0.05)
    check(field.offsets[0].length() > 0.05 and field.changed_tufts > 0, "nearby grass blades bend under the real stationary character")
    check(field.offsets[0].x < 0.0, "contact deflects grass away from the character rather than toward the body")
    check(field.rendered_vertex(0, Vector3.ZERO) == root_before, "grass root remains exactly fixed while its upper blade deforms")
    var source_vertex := Vector3(0, 0.8, 0)
    var tip_rest: Vector3 = field.to_global(pose * source_vertex)
    check(field.rendered_vertex(0, source_vertex).distance_to(tip_rest) > 0.03, "internal blade shape changes rather than translating the entire tuft")
    var near_angle: float = field.offsets[0].length()
    var far: int = -1
    for i in field.poses.size():
        if field.poses[i].origin.distance_to(pose.origin) > 2.0:
            far = i
            break
    check(far >= 0 and field.offsets[far] == Vector2.ZERO, "distant grass does not synchronize with the touched patch")
    var stable: bool = true
    for i in field.poses.size():
        for channel in 16:
            stable = stable and field._payload[i * 20 + channel] == original[i * 20 + channel]
    check(stable, "source placement and vertex/instance palette are unchanged by contact state")
    var pause_before: PackedFloat32Array = field._payload.duplicate()
    game.paused = true
    game._update_grass_contact(0.1)
    check(field._payload == pause_before, "actual campaign pause freezes grass without deferred time")
    game.paused = false
    game.skills_open = true
    game._update_grass_contact(0.1)
    check(field._payload == pause_before, "skill consultation uses the same visual pause gate")
    game.skills_open = false
    var previous_position: Vector3 = game.player.position
    var health_before: float = game.session.health
    Input.action_press("move_right")
    await frames(12)
    Input.action_release("move_right")
    await frames(1)
    check(game.player.get_instance_id() == actor_id and game.player.position.distance_to(previous_position) > 0.05, "mapped movement still controls the actual campaign protagonist through the grass")
    check(game.session.health == health_before, "visual grass contact does not introduce damage")
    game.player.position = tuft + Vector3(4.0, 0.02, 0)
    game.player.velocity = Vector3.ZERO
    game.player.set_physics_process(false)
    for i in 120:
        game._update_grass_contact(0.05)
    check(field.offsets[0] == Vector2.ZERO and field.velocities[0] == Vector2.ZERO and field._payload[16] == 0.0 and field._payload[17] == 0.0, "grass recovers completely after the character leaves, including the uploaded state")
    stream.reset_grass_contact()
    check(field._payload == original, "reset restores exact original native instance payload")
    var saved_poses: Array = field.poses.duplicate()
    var key: Vector2i
    for value: Vector2i in stream.grass_fields:
        if stream.grass_fields[value] == field:
            key = value
            break
    var old_field: WeakRef = weakref(field)
    var at: Vector3 = game.player.position
    stream.refresh(at + Vector3(768, 0, 0), true)
    check(old_field.get_ref() == null and not stream.grass_fields.has(key), "streaming unload releases grass and contact history with its real chunk")
    stream.refresh(at, true)
    check(stream.grass_fields.has(key) and stream.grass_fields[key].poses == saved_poses, "returning to the chunk regenerates deterministic original grass without accumulated deformation")
    var mesh_source: Mesh = load("res://codigo/mundo/residencial/residential_layered_planting.gd").new()._grass_mesh()
    check(stream.grass_fields[key].multimesh.mesh.surface_get_arrays(0) == mesh_source.surface_get_arrays(0), "campaign reuses existing local five-blade geometry instead of replacing residential assets")
    check(ProjectSettings.get_setting("application/run/main_scene") == "res://cenas/principal/expedition_campaign.tscn" and game.automatic_persistence == false, "feature runs in the configured game while isolated tests avoid user saves")
    done()
