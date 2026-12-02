extends RefCounted
## Whole-plant affine visual response. Not a physics solver or curved bending.
const Motion = preload("res://codigo/mundo/residencial/residential_vegetation_motion_math.gd")
var target: Node3D
var height: float = 1.0
var offset := Vector2.ZERO
var velocity := Vector2.ZERO
var elapsed: float = 0.0
var wind: bool = false
var proximity: bool = false

func setup(node: Node3D, plant_height: float) -> void:
    assert(is_instance_valid(node) and node.is_inside_tree())
    assert(plant_height > 0.0 and is_finite(plant_height))
    assert(node.basis == Basis.IDENTITY)
    target = node
    height = plant_height

func advance(delta: float, actor_foot: Vector3, actor_present: bool) -> void:
    assert(is_instance_valid(target))
    elapsed += delta
    var goal := Vector2.ZERO
    if wind:
        goal += Motion.wind_target(elapsed, 0.73, height * 0.055, Vector2(1, 0.35))
    if proximity and actor_present:
        goal += Motion.contact_target(target.global_position, height, actor_foot, 1.7, 1.15, height * 0.14)
    var next: Dictionary = Motion.spring_step(offset, velocity, goal, 9.0, delta, height * 0.18)
    offset = next.offset
    velocity = next.velocity
    # Shared affine field: xz += offset * local_y / height. Root plane stays fixed.
    # Mesh/material/tangent arrays and all leaf/branch instance transforms stay unchanged.
    target.basis = Basis(Vector3.RIGHT, Vector3(offset.x / height, 1.0, offset.y / height), Vector3.BACK)

func reset_state() -> void:
    offset = Vector2.ZERO
    velocity = Vector2.ZERO
    elapsed = 0.0
    if is_instance_valid(target):
        target.basis = Basis.IDENTITY

func release() -> void:
    reset_state()
    target = null
