extends SceneTree
const Field = preload("res://codigo/mundo/vegetacao/grass_contact_field.gd")
const Contact = preload("res://codigo/mundo/vegetacao/surface_contact.gd")
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void: call_deferred("run")
func check(ok: bool, label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ")+label)
func gap(field, foot: Vector3, radius: float, height_: float) -> float:
    var arrays: Array = field.multimesh.mesh.surface_get_arrays(0)
    var source: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var indices := PackedInt32Array()
    if arrays[Mesh.ARRAY_INDEX] != null: indices = arrays[Mesh.ARRAY_INDEX]
    if indices.is_empty():
        for i in source.size(): indices.append(i)
    var minimum: float = INF
    for tuft in field.poses.size():
        var vertices := PackedVector3Array()
        for v in source: vertices.append(field.rendered_vertex(tuft,v))
        minimum = minf(minimum,Contact.clearance(vertices,indices,foot,radius,height_))
    return minimum
func run() -> void:
    create_timer(120,true).timeout.connect(func(): push_error("GRASS EXCLUSION TIMEOUT"); quit(1))
    var triangles := PackedVector3Array([
        Vector3(0.12, 0.3, -0.2), Vector3(0.12, 0.6, -0.2), Vector3(0.12, 0.3, 0.2),
        Vector3(-0.2, 0.4, -0.2), Vector3(0.2, 0.4, -0.2), Vector3(0, 0.4, 0.2),
    ])
    var faces := PackedInt32Array([0, 1, 2, 3, 4, 5])
    var margin := 0.0008
    var exact_gap := Contact.clearance(triangles, faces, Vector3.ZERO, 0.24, 0.8)
    var blocked_gap := Contact.clearance(triangles, faces, Vector3.ZERO, 0.24, 0.8, margin)
    check(exact_gap < blocked_gap and blocked_gap < margin, "threshold search detects contact early while exact clearance still checks every face")
    var raised_foot := Vector3.UP * 2.0
    var clear_gap := Contact.clearance(triangles, faces, raised_foot, 0.24, 0.8)
    check(clear_gap >= margin and Contact.clearance(triangles, faces, raised_foot, 0.24, 0.8, margin) == clear_gap, "threshold search preserves the exact gap when every face clears the capsule")
    var field = Field.new()
    root.add_child(field)
    var poses: Array[Transform3D] = []
    var colors: Array[Color] = []
    for x in 3:
        for z in 3:
            poses.append(Transform3D(Basis(Vector3.UP,float(x*3+z)*0.63),Vector3((x-1)*0.32,0,(z-1)*0.27)))
            colors.append(Color(0.3,0.37,0.17))
    field.configure(poses,colors)
    var baseline: PackedFloat32Array = field._payload.duplicate()
    var worst: float = INF
    var roots: bool = true
    var hold_gap: float = INF
    for scenario in ["appears","arrives"]:
        field.reset_contact()
        for frame in 180:
            var z: float = 0.0 if scenario=="appears" or frame>=60 else lerpf(-1.35,0.0,float(frame)/59.0)
            var foot := Vector3(0,0,z)
            var samples: Array[Dictionary] = [{"foot":foot,"radius":0.24,"height":0.8,"velocity":Vector3(0,0,1.35) if scenario=="arrives" and frame<60 else Vector3.ZERO}]
            field.advance(1.0/60.0,samples)
            var clearance: float = gap(field,foot,0.24,0.8)
            worst = minf(worst,clearance)
            if frame>90:hold_gap=minf(hold_gap,clearance)
            for i in poses.size(): roots = roots and field.rendered_vertex(i,Vector3.ZERO)==poses[i].origin
    print("CLEARANCE ",JSON.stringify({"worst":worst,"hold":hold_gap}))
    check(hold_gap>=-0.000001,"stationary exact-center grass triangles stay outside the actual capsule, with and without arrival history")
    check(worst>=-0.000001,"complete triangle interiors stay outside throughout approach, not merely their vertices")
    check(roots,"tuft root anchors stay fixed during exclusion")
    field.reset_contact()
    var center_sample: Array[Dictionary] = [{"foot":Vector3.ZERO,"radius":0.24,"height":0.8,"velocity":Vector3.ZERO}]
    field.advance(1.0/60.0,center_sample)
    var compressed_tip: Vector3 = field.rendered_vertex(4,Vector3(0,0.8,0))
    var empty: Array[Dictionary] = []
    field.advance(1.0/60.0,empty)
    check(field.rendered_vertex(4,Vector3(0,0.8,0)).distance_to(compressed_tip)<0.15,"removing a stationary capsule starts a gradual recovery instead of an instant vertical pop")
    for i in 360:field.advance(1.0/60.0,empty)
    check(field._payload==baseline and field._active.is_empty(),"all spring payload recovers after capsule removal")
    check(gap(field,Vector3(0,2,0),0.24,0.8)>0.1,"higher-floor capsule does not overlap or flatten lower grass")
    field.reset_contact()
    var pair: Array[Dictionary] = [{"foot":Vector3(-0.32,0,0),"radius":0.24,"height":0.8,"velocity":Vector3.ZERO},{"foot":Vector3(0.32,0,0),"radius":0.24,"height":0.8,"velocity":Vector3.ZERO}]
    for i in 30:field.advance(1.0/60.0,pair)
    var pair_gap: float = minf(gap(field,pair[0].foot,0.24,0.8),gap(field,pair[1].foot,0.24,0.8))
    pair.reverse()
    field.reset_contact()
    for i in 30:field.advance(1.0/60.0,pair)
    pair_gap=minf(pair_gap,minf(gap(field,pair[0].foot,0.24,0.8),gap(field,pair[1].foot,0.24,0.8)))
    print("PAIR CLEARANCE ",pair_gap)
    check(pair_gap>=-0.000001,"two opposing capsules exclude all triangles in either sample order")
    var source: PackedVector3Array = field.multimesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    var root_edges: bool = true
    for i in poses.size():
        for vertex in source:
            if vertex.y==0.0:root_edges=root_edges and field.rendered_vertex(i,vertex)==poses[i]*vertex
    check(root_edges,"all actual ribbon root-edge vertices stay fixed, not only the tuft origin")
    var impossible: Array[Dictionary] = [{"foot":Vector3(0,-0.015,0),"radius":0.24,"height":0.8,"velocity":Vector3.ZERO}]
    field.advance(1.0/60.0,impossible)
    check(field.get("anchor_conflicts") is int and int(field.get("anchor_conflicts"))>0,"anchors already inside a capsule are explicitly reported infeasible rather than falsely certified")
    field.free()
    var scaled = Field.new()
    root.add_child(scaled)
    var scale_poses: Array[Transform3D] = [Transform3D(Basis(Vector3.UP,1.1)*Basis.from_scale(Vector3(1.3,0.9,0.8)),Vector3(0.4,0,0.2))]
    var scale_colors: Array[Color] = [Color(0.3,0.37,0.17)]
    scaled.configure(scale_poses,scale_colors)
    var scaled_samples: Array[Dictionary] = [{"foot":Vector3(0.4,0,0.2),"radius":0.24,"height":0.8,"velocity":Vector3.ZERO}]
    scaled.advance(0.05,scaled_samples)
    check(gap(scaled,scaled_samples[0].foot,0.24,0.8)>=-0.000001,"world-space exclusion handles the campaign's yaw and nonuniform tuft scale")
    scaled.free()
    var layout = load("res://codigo/mundo/world_layout.gd").new()
    layout.generate(812)
    var stream = load("res://codigo/sistema/streamed_environment.gd").new()
    stream.layout = layout
    root.add_child(stream)
    var p: Vector2 = Vector2(layout.city.end.x+192.0,layout.city.get_center().y)
    stream.refresh(Vector3(p.x,layout.height_at(p),p.y),true)
    var grounded: bool = not stream.grass_fields.is_empty()
    for patch in stream.grass_fields.values():
        for pose: Transform3D in patch.poses:
            grounded = grounded and pose.origin.y <= layout.height_at(Vector2(pose.origin.x,pose.origin.z))-0.015
    check(grounded,"campaign roots are anchored slightly inside the soil, not hovering inside the capsule sole")
    stream.free()
    var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
    game.start_in_developer_mode = false
    game.automatic_persistence = false
    game.seed_override = 812
    root.add_child(game)
    current_scene = game
    await physics_frame
    game.player.position = Vector3(p.x,layout.height_at(p)+0.2,p.y)
    game.campaign.set_position(game.local_identity,game.player.position)
    game.refresh_stream(true)
    game.set_physics_process(false)
    for actor in game.enemies: actor.set_physics_process(false)
    var real_field = game.environment_stream.grass_fields.values()[0]
    var real_root: Vector3 = real_field.to_global(real_field.poses[0].origin)
    game.player.position = real_root+Vector3.UP*0.25
    game.player.velocity = Vector3.ZERO
    for i in 45:await physics_frame
    for i in 20:game._update_grass_contact(0.05)
    var actual: Dictionary = game.environment_stream.grass_contact_samples[0]
    var actual_gap: float = gap(real_field,actual.foot,actual.radius,actual.height)
    print("CAMPAIGN CLEARANCE ",JSON.stringify({"gap":actual_gap,"anchor_conflicts":real_field.anchor_conflicts,"foot_y":actual.foot.y,"root_y":real_root.y,"actor_script":game.player.get_script().resource_path}))
    check(game.player.get_script().resource_path=="res://codigo/jogador/campaign_actor.gd" and actual_gap>=-0.0002 and real_field.anchor_conflicts==0,"real campaign character standing on the ground excludes resident grass triangles, including scaled roots (0.2mm world-coordinate precision)")
    game.free()
    print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
    quit(0 if failed.is_empty() else 1)
