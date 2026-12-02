extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var game
func _initialize() -> void:call_deferred("run")
func check(ok: bool,message: String) -> void:
    (passed if ok else failed).append(message)
    print(("PASS " if ok else "FAIL ")+message)
func frames(count: int) -> void:
    for i in count:await physics_frame
    await process_frame
func done() -> void:
    Input.action_release("move_right")
    if is_instance_valid(game):game.free()
    print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
    quit(0 if failed.is_empty() else 1)
func run() -> void:
    create_timer(180,true).timeout.connect(func():push_error("CAMPAIGN SHRUB CONTACT TIMEOUT");quit(1))
    game=load("res://cenas/principal/expedition_campaign.tscn").instantiate()
    game.start_in_developer_mode=false
    game.automatic_persistence=false
    game.seed_override=812
    root.add_child(game)
    current_scene=game
    await frames(2)
    var stream=game.environment_stream
    check(stream.get("shrub_fields") is Dictionary,"playable campaign streamer registers shrubs with real-character contact")
    if not stream.get("shrub_fields") is Dictionary:done();return
    var city: Rect2=game.campaign.layout.city
    var point:=Vector2(city.end.x+192,city.get_center().y)
    game.player.position=Vector3(point.x,game.campaign.layout.height_at(point)+0.2,point.y)
    game.campaign.set_position(game.local_identity,game.player.position)
    game.refresh_stream(true)
    check(not stream.shrub_fields.is_empty(),"normal natural campaign chunks instantiate existing authored shrubs")
    if stream.shrub_fields.is_empty():done();return
    check(stream._shrub_model.inventory.templates==18 and stream._shrub_model.inventory.leaves==47374,"complete existing eighteen-root Mixed source graph is reused, not a replacement shrub model")
    game.set_physics_process(false)
    for enemy in game.enemies:enemy.set_physics_process(false)
    var shrub=stream.shrub_fields.values()[0][0]
    var base: Transform3D=shrub.global_transform
    var source_meshes: Array=[]
    var source_materials: Array=[]
    var source_poses: Array=[]
    for bucket in shrub.plant.buckets.values():
        source_meshes.append(bucket.source.multimesh.mesh.surface_get_arrays(0).duplicate(true))
        source_materials.append(bucket.source.material_override)
        source_poses.append(bucket.poses.duplicate())
    var leaf_record: Dictionary=shrub.plant.leaves[0]
    var touch: Vector3=shrub.to_global(leaf_record.source_pose.origin)
    # Position the actual collider beside this authored leaf, then let gravity settle.
    game.player.position=Vector3(touch.x+0.19,base.origin.y+0.2,touch.z)
    game.player.velocity=Vector3.ZERO
    game.campaign.set_position(game.local_identity,game.player.position)
    await frames(20)
    game.player.set_physics_process(false)
    for i in 12:game._update_grass_contact(0.05)
    check(shrub.contact_queries>0,"existing campaign contact loop reaches actual shrub leaves, not an inspection visitor")
    check(shrub.maximum_branch_motion>0.000001,"connected wood bends locally when the survivor reaches it")
    check(shrub.maximum_leaf_bend>0.000001 or shrub.promoted_leaves()>0,"real authored leaves receive local dynamic contact")
    var capsule:CapsuleShape3D
    for child in game.player.get_children():
        if child is CollisionShape3D and child.shape is CapsuleShape3D:capsule=child.shape;break
    check(capsule!=null and shrub.last_sample.radius==capsule.radius and shrub.last_sample.height==capsule.height,"shrub solver receives the real campaign capsule, not the historical visitor dimensions")
    print("SHRUB CONTACT ",JSON.stringify({"template_id":shrub.template_id,"branches":shrub.plant.edges.size(),"leaves":shrub.plant.leaves.size(),"queries":shrub.contact_queries,"unresolved":shrub.unresolved_contacts,"examples":shrub.unresolved_examples,"branch_motion":shrub.maximum_branch_motion,"leaf_bend":shrub.maximum_leaf_bend,"actor_script":game.player.get_script().resource_path,"capsule_radius":shrub.last_sample.radius,"capsule_height":shrub.last_sample.height}))
    check(shrub.global_transform==base,"shrub root transform stays anchored throughout contact")
    var joint_error:float=shrub.connectivity_error()
    check(joint_error<0.00002,"connected branch segment lengths and attachments stay coherent")
    var count:int=shrub.contact_queries
    game.paused=true
    game._update_grass_contact(0.1)
    check(shrub.contact_queries==count,"campaign pause also freezes shrub response")
    game.paused=false
    game.skills_open=true
    game._update_grass_contact(0.1)
    check(shrub.contact_queries==count,"skill consultation keeps the shrub interaction paused")
    game.skills_open=false
    game.player.set_physics_process(true)
    var actor:int=game.player.get_instance_id()
    var before:Vector3=game.player.position
    var health:float=game.session.health
    Input.action_press("move_right")
    await frames(12)
    Input.action_release("move_right")
    check(game.player.get_instance_id()==actor and game.player.position.distance_to(before)>0.05,"actual movement remains enabled through visual shrubs without new colliders")
    check(game.session.health==health,"shrub contact does not introduce damage or harvest rules")
    game.player.set_physics_process(false)
    game.player.position=base.origin+Vector3(10,0.1,10)
    game.player.velocity=Vector3.ZERO
    for i in 180:game._update_grass_contact(0.05)
    check(not is_instance_valid(shrub.plant.root) and shrub.promoted_leaves()==0,"after departure shrub geometry recovers and transient leaf surfaces are released")
    var stable:bool=true
    var index:int=0
    for bucket in shrub.plant.buckets.values():
        stable=stable and bucket.source.visible and bucket.source.multimesh.mesh.surface_get_arrays(0)==source_meshes[index] and bucket.source.material_override==source_materials[index] and bucket.poses==source_poses[index]
        index+=1
    check(stable,"original leaf/wood geometry, PBR materials and instance poses are preserved")
    var template_id:int=shrub.template_id
    var owner_key:Vector2i
    for key:Vector2i in stream.shrub_fields:
        if shrub in stream.shrub_fields[key]:owner_key=key;break
    var reference:WeakRef=weakref(shrub)
    stream.refresh(base.origin+Vector3(768,0,0),true)
    check(reference.get_ref()==null and not stream.shrub_fields.has(owner_key),"chunk unload frees shrub ownership and transient contact without leaks")
    stream.refresh(base.origin,true)
    var replay=stream.shrub_fields[owner_key][0]
    check(replay.template_id==template_id and replay.global_transform==base,"returning to a chunk reconstructs the same source shrub and placement")
    check(ProjectSettings.get_setting("application/run/main_scene")=="res://cenas/principal/expedition_campaign.tscn","actual configured main scene remains the consumer")
    done()
