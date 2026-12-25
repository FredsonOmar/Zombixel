extends Node3D
## Isolated placement preview. Never registers unapproved assets in campaign.
const MANIFEST := "res://assets/3d/mapas/colecao_vila_preview.json"
var props: Array[Node3D] = []
var colliders: Array[StaticBody3D] = []
var animations: Array[Dictionary] = []
var moving_colliders: Array[Dictionary] = []

func vec(a: Array) -> Vector3:
	return Vector3(float(a[0]),float(a[1]),float(a[2]))

func add_box(body: CollisionObject3D, spec: Dictionary) -> void:
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = vec(spec["size"])
	shape.shape = box
	shape.position = vec(spec["center"])
	body.add_child(shape)

func build(optimized: bool = true) -> bool:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	if not parsed is Dictionary or parsed.get("status") != "preview_only_pending_user_approval":
		push_error("Invalid preview manifest")
		return false
	for item: Dictionary in parsed["entries"]:
		var path: String = item["optimized_model"] if optimized else item["model"]
		var expected: String = item["optimized_sha256"] if optimized else item["sha256"]
		if not FileAccess.file_exists(path) or FileAccess.get_sha256(path) != expected:
			push_error("Missing or changed preview asset: "+path)
			return false
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(path,state) != OK:
			push_error("GLB import failed: "+path)
			return false
		var model := doc.generate_scene(state) as Node3D
		if model == null:
			return false
		var holder := Node3D.new()
		holder.name = item["id"]
		add_child(holder)
		holder.position = vec(item["position"])
		holder.rotation_degrees.y = float(item["yaw"])
		holder.add_child(model)
		props.append(holder)
		var body := StaticBody3D.new()
		body.name = "FixedCollision"
		body.collision_layer = 1
		body.collision_mask = 0
		holder.add_child(body)
		for spec: Dictionary in item.get("body_shapes", [item["collision"]]):
			add_box(body, spec)
		colliders.append(body)
		if item.has("moving_collision"):
			var spec: Dictionary = item["moving_collision"]
			var pivot := model.find_child(spec["pivot"],true,false) as Node3D
			if pivot == null:
				push_error("Missing collision pivot: "+path)
				return false
			var moving := AnimatableBody3D.new()
			moving.name = "MovingCollision"
			# Animation drives the parent transform; do not let physics
			# overwrite that transform during a preview seek.
			moving.sync_to_physics = false
			moving.collision_layer = 1
			moving.collision_mask = 0
			pivot.add_child(moving)
			for part: Dictionary in spec["shapes"]:
				add_box(moving,part)
			moving_colliders.append({"body":moving,"pivot":pivot,"axis":vec(spec["normal_axis"]),"id":item["id"]})
		if item["clip"] != "":
			var players := model.find_children("*","AnimationPlayer",true,false)
			if players.size() != 1 or not players[0].has_animation(item["clip"]):
				push_error("Missing preview animation: "+path)
				return false
			animations.append({"id":item["id"],"player":players[0],"clip":item["clip"],"pose":item["pose"]})
	return props.size() == 7

func set_preview_pose(opened: bool) -> void:
	set_preview_fraction(1.0 if opened else 0.0)

func set_preview_fraction(fraction: float) -> void:
	for entry in animations:
		var player: AnimationPlayer = entry["player"]
		player.play(entry["clip"])
		player.pause()
		player.seek(float(entry["pose"])*clampf(fraction,0.0,1.0),true)
