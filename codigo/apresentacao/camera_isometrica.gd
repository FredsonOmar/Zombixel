extends RefCounted

static func build(parent: Node3D) -> Camera3D:
	var rig := Node3D.new()
	rig.name = "CameraRig"
	parent.add_child(rig)
	var camera := Camera3D.new()
	camera.name = "IsometricCamera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 18.5
	camera.near = 0.1
	camera.far = 80.0
	rig.add_child(camera)
	camera.current = true
	return camera

static func follow(camera: Camera3D, player: Node3D) -> void:
	if not is_instance_valid(camera) or not is_instance_valid(player):
		return
	var target := player.global_position + Vector3(0.0, 0.0, -0.2)
	camera.global_position = target + Vector3(10.0, 16.0, 10.0)
	camera.look_at(target, Vector3.UP)
