extends CharacterBody3D
## Inspection visitor for the existing residential garden, not a campaign actor.
const RADIUS := 0.17
const HEIGHT := 1.7
const WALK_SPEED := 2.2
var camera: Camera3D
var moving_enabled: bool = false
var needs_release: bool = false

func _ready() -> void:
    collision_layer = 2
    collision_mask = 1
    var collision := CollisionShape3D.new()
    collision.name = "Capsule"
    var capsule := CapsuleShape3D.new()
    capsule.radius = RADIUS
    capsule.height = HEIGHT
    collision.shape = capsule
    collision.position.y = HEIGHT * 0.5
    add_child(collision)
    var visual := MeshInstance3D.new()
    visual.name = "VisitorBody"
    var mesh := CapsuleMesh.new()
    mesh.radius = RADIUS
    mesh.height = HEIGHT
    visual.mesh = mesh
    visual.position.y = HEIGHT * 0.5
    var material := StandardMaterial3D.new()
    material.albedo_color = Color(0.045, 0.38, 0.8)
    material.roughness = 0.85
    visual.material_override = material
    add_child(visual)

func _notification(what: int) -> void:
    if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
        needs_release = true
        velocity = Vector3.ZERO

func _physics_process(_delta: float) -> void:
    if not moving_enabled or not is_instance_valid(camera):
        velocity = Vector3.ZERO
        return
    var input_: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
    if needs_release:
        if input_ == Vector2.ZERO:
            needs_release = false
        velocity = Vector3.ZERO
        return
    var right: Vector3 = camera.global_basis.x
    right.y = 0.0
    var down: Vector3 = camera.global_basis.z
    down.y = 0.0
    var direction: Vector3 = right.normalized() * input_.x + down.normalized() * input_.y
    velocity = direction.normalized() * WALK_SPEED if direction.length_squared() > 0.0 else Vector3.ZERO
    move_and_slide()
    # The authored garden inspection area, not a hidden one-dimensional route.
    position.x = clampf(position.x, -12.7, 2.2)
    position.z = clampf(position.z, -9.4, 9.4)
    position.y = 0.025
