extends SceneTree
const Motion = preload("res://codigo/mundo/vegetacao/grass_contact_math.gd")
const Field = preload("res://codigo/mundo/vegetacao/grass_contact_field.gd")
var passed: Array[String] = []
var failed: Array[String] = []
func _initialize() -> void:
    call_deferred("run")
func check(ok: bool, label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ") + label)
func run() -> void:
    var samples: Array[Dictionary] = [{"foot":Vector3(0.35,0,0),"radius":0.14,"height":0.8,"velocity":Vector3.ZERO}]
    var target_: Vector2 = Motion.target(Vector3.ZERO,1.0,samples,Vector2.ZERO)
    check(target_.x < -0.05 and target_.y == 0, "capsule proximity produces outward bending in the correct world direction")
    check(Motion.target(Vector3(0,2,0),1.0,samples,Vector2.ZERO) == Vector2.ZERO, "grass above the capsule is not affected")
    samples[0].foot.y = 2
    check(Motion.target(Vector3.ZERO,1.0,samples,Vector2.ZERO) == Vector2.ZERO, "character vertically above the grass does not press a lower floor")
    samples[0].foot = Vector3(4,0,0)
    check(Motion.target(Vector3.ZERO,1.0,samples,Vector2.ZERO) == Vector2.ZERO, "distant tufts receive no fake synchronized motion")
    samples[0].foot = Vector3.ZERO
    samples[0].velocity = Vector3(0,0,2)
    check(Motion.target(Vector3.ZERO,1.0,samples,Vector2.ZERO).y > 0, "exact-center contact follows actual travel instead of random or index-based direction")
    samples[0].velocity = Vector3.ZERO
    check(Motion.target(Vector3.ZERO,1.0,samples,Vector2.LEFT).x < 0, "stationary center contact retains the existing side rather than flipping")
    var root_fixed: bool = true
    for point in [Vector3.ZERO,Vector3(0.1,0,-0.2),Vector3(-0.1,0,0.2)]:
        root_fixed = root_fixed and Motion.deform(point,Vector2(0.8,0.3)) == point
    check(root_fixed, "all vertices on the grass root plane remain exactly anchored")
    var mid: Vector3 = Motion.deform(Vector3(0,0.4,0),Vector2(1,0))
    var tip: Vector3 = Motion.deform(Vector3(0,0.8,0),Vector2(1,0))
    check(mid.x > 0 and tip.x > mid.x * 2 and tip.y < 0.8 and mid.y < 0.4, "a curved blade centerline replaces rigid translation or a single pivot")
    var arc: float = 0.0
    var previous := Vector3.ZERO
    for i in range(1,1001):
        var point: Vector3 = Motion.deform(Vector3(0,float(i)/1000.0,0),Vector2(1.2,0))
        arc += point.distance_to(previous)
        previous = point
    check(absf(arc-1.0) < 0.00001, "deformed centerline retains its unit arc length")
    var state: Array[Vector2] = [Vector2.ZERO,Vector2.ZERO]
    var bounded: bool = true
    for i in 120:
        state = Motion.step(state[0],state[1],Vector2(1.0,0),1.0/60.0)
        bounded = bounded and state[0].x >= 0 and state[0].x <= 1.000001
    check(bounded and state[0].x > 0.99, "steady body contact settles without chatter or repeated recoil")
    var coarse: Array[Vector2] = Motion.step(Vector2.ZERO,Vector2.ZERO,Vector2(1,0),1.0)
    var fine: Array[Vector2] = [Vector2.ZERO,Vector2.ZERO]
    for i in 60:
        fine = Motion.step(fine[0],fine[1],Vector2(1,0),1.0/60.0)
    check(coarse[0].distance_to(fine[0]) < 0.000001 and coarse[1].distance_to(fine[1]) < 0.00001, "analytic spring is stable across different frame partitions")
    var field: MultiMeshInstance3D = Field.new()
    root.add_child(field)
    var poses: Array[Transform3D] = [Transform3D(Basis(Vector3.UP,PI*0.5),Vector3.ZERO),Transform3D(Basis.IDENTITY,Vector3(5,0,0))]
    var colors: Array[Color] = [Color(0.3,0.4,0.2),Color(0.4,0.35,0.2)]
    field.configure(poses,colors)
    var baseline: PackedFloat32Array = field._payload.duplicate()
    samples[0].foot = Vector3(0.3,0,0)
    for i in 30:
        field.advance(0.05,samples)
    check(field.offsets[0].x < 0 and field.offsets[1] == Vector2.ZERO, "native resident field updates touched instances but leaves distant ones stationary")
    var bent: Vector3 = field.rendered_vertex(0,Vector3(0,0.8,0))
    check(bent.x < -0.05 and absf(bent.z) < 0.0001, "randomly rotated tufts still bend away in world space")
    var steady: PackedFloat32Array = field._payload.duplicate()
    field.advance(0.0,samples)
    check(field._payload == steady, "zero-delta updates cannot alter grass")
    var empty: Array[Dictionary] = []
    for i in 100:
        field.advance(0.05,empty)
    check(field._payload == baseline and field._active.is_empty(), "recovered field removes every spring state and restores original GPU inputs")
    field.free()
    print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
    quit(0 if failed.is_empty() else 1)
