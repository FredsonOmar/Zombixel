extends MultiMeshInstance3D

# One moving window over a fixed world grid. The weather itself belongs to
# the campaign clock and does not depend on the camera or on resident water.
const WIDTH := 48
const SNAP := 6
var last_origin := Vector2i.MAX
var clock := 0.0
var material := ShaderMaterial.new()
var roofs: Array[Rect2] = []

func invalidate() -> void:
	last_origin = Vector2i.MAX

func covered(p: Vector2) -> bool:
	return _covered_by(p, roofs)

func _covered_by(p: Vector2, candidates: Array[Rect2]) -> bool:
	for footprint: Rect2 in candidates:
		if footprint.has_point(p):
			return true
	return false

func _init() -> void:
	name = "CampaignRain"
	visible = false
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	material.shader = preload("res://assets/shaders/campaign_rain.gdshader")
	material_override = material

func _populate(origin: Vector2i, buildings: Dictionary) -> void:
	roofs.clear()
	var window := Rect2(Vector2(origin), Vector2.ONE * WIDTH)
	for building: Node3D in buildings.values():
		var plan: Dictionary = building.get_meta("plan")
		var center := Vector2(building.position.x, building.position.z)
		var footprint := Rect2(center - plan.size * 0.5, plan.size).grow(0.25)
		if footprint.intersects(window):
			roofs.append(footprint)
	if multimesh == null:
		var streak := BoxMesh.new()
		streak.size = Vector3(0.028, 0.43, 0.028)
		multimesh = MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = streak
		multimesh.instance_count = WIDTH * WIDTH
	position = Vector3(origin.x, 0, origin.y)
	var count := 0
	var column_roofs: Array[Rect2] = []
	for x in WIDTH:
		column_roofs.clear()
		var left := origin.x + x
		# Keep the exact point check for roofs that cover only part of a column.
		for roof: Rect2 in roofs:
			if roof.position.x < left + 1 and roof.end.x > left:
				column_roofs.append(roof)
		for z in WIDTH:
			var cell := origin + Vector2i(x, z)
			var bits := hash(cell)
			var offset := Vector2(bits & 255, (bits >> 8) & 255) / 256.0
			if not column_roofs.is_empty() and _covered_by(Vector2(cell) + offset, column_roofs):
				continue
			var at := Vector3(x + offset.x, float((bits >> 16) & 65535) / 65536.0, z + offset.y)
			multimesh.set_instance_transform(count, Transform3D(Basis.IDENTITY, at))
			count += 1
	multimesh.visible_instance_count = count
	last_origin = origin

func advance(amount: float, at: Vector3, dt: float, buildings: Dictionary) -> void:
	visible = amount > 0.0
	if not visible:
		return
	var origin := Vector2i((Vector2(at.x, at.z) / SNAP).round()) * SNAP - Vector2i.ONE * (WIDTH / 2)
	if origin != last_origin:
		_populate(origin, buildings)
	clock = fposmod(clock + dt, 20.0)
	material.set_shader_parameter("seconds", clock)
	material.set_shader_parameter("amount", amount)
	material.set_shader_parameter("base_y", at.y)
	custom_aabb = AABB(Vector3(0, at.y - 7, 0), Vector3(WIDTH, 24, WIDTH))
