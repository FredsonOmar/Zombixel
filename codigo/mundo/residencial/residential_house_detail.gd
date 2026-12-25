extends RefCounted

# Photographic source interiors; translated UVs keep all PBR maps aligned.
const ROOF_SCAN_INTERIORS: Array[Vector2i] = [
	Vector2i(827, 134), Vector2i(323, 540), Vector2i(470, 428), Vector2i(253, 890), Vector2i(743, 883), Vector2i(288, 57), Vector2i(778, 428), Vector2i(442, 883), Vector2i(547, 57), Vector2i(183, 351), Vector2i(281, 967), Vector2i(449, 134)
]

static func _roof_scan_patch(key: int) -> Rect2:
	return Rect2(Vector2(ROOF_SCAN_INTERIORS[posmod(key, ROOF_SCAN_INTERIORS.size())]), Vector2(20, 22))

## Original metre-scale clapboard residence; front +Z. No light/camera ownership.
## Open door is a real aperture. High-repeat details are SurfaceTool batches.
static func build(parent: Node3D, materials: Dictionary, include_interior: bool = true) -> Node3D:
	var home := Node3D.new()
	home.name = "DetailedResidence"
	parent.add_child(home)
	var groups := {}
	for label in ["Shell", "Clapboard", "Joinery", "Roof", "Drainage", "Entry", "GarageDoor"]:
		var group := Node3D.new()
		group.name = label
		home.add_child(group)
		groups[label] = group
	if include_interior:
		var windows := Node3D.new()
		windows.name = "WindowAssemblies"
		home.add_child(windows)
		groups["WindowAssemblies"] = windows
	var weather := FastNoiseLite.new()
	weather.seed = 3711
	weather.frequency = 0.8
	weather.fractal_octaves = 3
	var state := {"materials": materials.duplicate(), "batches": {}, "groups": groups, "weather": weather, "rain_sills": []}
	for key in ["siding", "trim"]:
		var local: Material = materials[key].duplicate()
		if local is StandardMaterial3D: local.vertex_color_use_as_albedo = true
		state.materials[key] = local
	# Preserve caller textures and material resources; tint only local duplicates.
	for item in [["siding", "siding_warm", 0.975], ["siding", "siding_light", 1.025], ["wood", "shutter", 0.53], ["roof", "roof_soft", 1.025], ["roof", "roof_dark", 0.975]]:
		var source: Material = materials[item[0]]
		var variant: Material = source.duplicate()
		if variant is StandardMaterial3D:
			variant.albedo_color = Color(variant.albedo_color.r * item[2], variant.albedo_color.g * item[2], variant.albedo_color.b * item[2], variant.albedo_color.a)
			variant.vertex_color_use_as_albedo = true
		state.materials[item[1]] = variant
	var underlay := StandardMaterial3D.new()
	underlay.resource_name = "roof_underlay"
	underlay.albedo_color = Color("171b19")
	underlay.roughness = 0.98
	state.materials.roof_underlay = underlay
	var shell: Node3D = groups.Shell
	_solid(shell, "MainFoundationAndGroundSlab", Vector3(11, 0.65, 11), Vector3(7.5, -0.025, -3.5), materials.foundation)
	if include_interior:
		load("res://codigo/mundo/residencial/residential_house_interior.gd").build_upper_slab(shell, materials.wood)
	else:
		_solid(shell, "UpperFloorSlab", Vector3(10.56, 0.20, 10.56), Vector3(7.5, 3.12, -3.5), materials.wood)
	_solid(shell, "GarageFoundationAndSlab", Vector3(7, 0.57, 7), Vector3(11.5, -0.035, 5.5), materials.concrete)
	var front_holes: Array[Rect2] = [Rect2(2.38, 0.0, 1.24, 2.35), Rect2(0.55, 0.85, 1.05, 1.60), Rect2(4.30, 0.85, 1.05, 1.60)]
	for x in [2.2, 5.5, 8.8]:
		front_holes.append(Rect2(x - 0.68, 3.50, 1.36, 1.72))
	if include_interior:
		# Approved internal connection: this facade section is inside the garage.
		front_holes.append(Rect2(7.05, 0.0, 0.90, 2.16))
	_wall(state, "MainFront", Vector3(2, 0.3, 2), Vector3.RIGHT, 11, 5.8, front_holes)
	var rear_holes: Array[Rect2] = []
	for x in [2.5, 8.5]:
		for y in [0.90, 3.50]:
			rear_holes.append(Rect2(x - 0.68, y, 1.36, 1.72))
	_wall(state, "MainRear", Vector3(13, 0.3, -9), Vector3.LEFT, 11, 5.8, rear_holes)
	var side_holes: Array[Rect2] = []
	for x in [3.0, 8.0]:
		for y in [0.90, 3.50]:
			side_holes.append(Rect2(x - 0.66, y, 1.32, 1.72))
	_wall(state, "MainLeft", Vector3(2, 0.3, -9), Vector3.BACK, 11, 5.8, side_holes)
	var right_holes: Array[Rect2] = []
	for x in [4.4, 8.6]:
		for y in [0.90, 3.50]:
			right_holes.append(Rect2(x - 0.66, y, 1.32, 1.72))
	_wall(state, "MainRight", Vector3(13, 0.3, 2), Vector3.FORWARD, 11, 5.8, right_holes)
	_wall(state, "GarageFront", Vector3(8, 0.25, 9), Vector3.RIGHT, 7, 2.75, [Rect2(1.85, 0, 3.3, 2.40)], false)
	_wall(state, "GarageLeft", Vector3(8, 0.25, 2), Vector3.BACK, 7, 2.75, [], false)
	_wall(state, "GarageRight", Vector3(15, 0.25, 9), Vector3.FORWARD, 7, 2.75, [Rect2(2.6, 0.85, 1.55, 1.20)])
	_wall(state, "GarageRearExtension", Vector3(15, 0.25, 2), Vector3.LEFT, 2, 2.75, [], false)
	# Main ridge runs across the street-facing gable, with its long eave above
	# the front entry. Rotate the owned assembly only, not the shell or openings.
	var main_roof := Node3D.new()
	main_roof.name = "MainRoofAssembly"
	groups.Roof.add_child(main_roof)
	var main_groups := {}
	for label in ["Shell", "Clapboard", "Roof", "Joinery", "Drainage"]:
		var node := Node3D.new()
		node.name = label
		main_roof.add_child(node)
		main_groups[label] = node
	var main_state := {"materials": state.materials, "batches": {}, "groups": main_groups, "weather": weather, "rain_sills": state.rain_sills}
	_gable(main_state, 2.0, 13.0, 6.1, 9.5, 2.0, 1.0)
	_gable(main_state, 2.0, 13.0, 6.1, 9.5, -9.0, -1.0)
	_roof(main_state, "Main", 2.0, 13.0, -9.0, 2.0, 6.1, 9.5, 0.48)
	_vent(main_state, Vector3(7.5, 7.5, 2.08), 0.82, 0.92)
	_drainage(main_state, true)
	_flush(main_state)
	main_roof.rotation.y = PI * 0.5
	var center := Vector3(7.5, 0, -3.5)
	main_roof.position = center - main_roof.basis * center
	_gable(state, 8.0, 15.0, 3.0, 4.65, 9.0, 1.0)
	# Only the exposed rear triangle of the attached garage extends past the house.
	_triangle(state, "Shell", "siding", Vector3(13, 3, 2), Vector3(15, 3, 2), Vector3(13, 3.943, 2), Vector3.FORWARD)
	_roof(state, "Garage", 8.0, 15.0, 2.0, 9.0, 3.0, 4.65, 0.32)
	_corner_boards(state)
	_entry(state)
	_garage_door(state)
	load("res://codigo/mundo/residencial/residential_garage_hoop.gd").build(home)

	_vent(state, Vector3(11.5, 3.73, 9.08), 0.57, 0.52)
	_drainage(state, false)
	_flush(state)
	for node in groups.Roof.find_children("*", "MeshInstance3D", true, false):
		node.set_meta("cutaway", true)
		node.add_to_group("roof_cutaway")
		node.add_to_group("cutaway_roof")
	home.set_meta("main_footprint", Rect2(2, -9, 11, 11))
	home.set_meta("garage_footprint", Rect2(8, 2, 7, 7))
	home.set_meta("main_door_clearance", AABB(Vector3(4.38, 0.3, 1.78), Vector3(1.24, 2.35, 0.44)))
	if include_interior:
		load("res://codigo/mundo/residencial/residential_house_interior.gd").build(home, materials)
		load("res://codigo/mundo/residencial/residential_interior_furniture.gd").build(home)
	return home

static func _solid(parent: Node3D, label: String, size: Vector3, center: Vector3, material: Material, basis: Basis = Basis.IDENTITY) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = label
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	instance.mesh = mesh
	instance.transform = Transform3D(basis, center)
	parent.add_child(instance)
	var body := StaticBody3D.new()
	body.name = "SolidSurface"
	instance.add_child(body)
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	return instance

static func _wall(state: Dictionary, label: String, start: Vector3, u: Vector3, length: float, height: float, holes: Array[Rect2], windows: bool = true) -> void:
	var n := u.cross(Vector3.UP)
	var axes := Basis(u, Vector3.UP, n)
	for opening in holes:
		if windows and opening.position.y > 0.5:
			state.rain_sills.append({"at": start + u * opening.get_center().x + Vector3.UP * opening.position.y, "u": u, "normal": n, "width": opening.size.x})
	var cuts: Array[float] = [0.0, length]
	for opening in holes:
		cuts.append(opening.position.x)
		cuts.append(opening.end.x)
	cuts.sort()
	for k in range(cuts.size() - 1):
		var left := cuts[k]
		var right := cuts[k + 1]
		if right - left < 0.0001:
			continue
		var vertical: Array[Vector2] = [Vector2(0, height)]
		for opening in holes:
			if (left + right) * 0.5 > opening.position.x and (left + right) * 0.5 < opening.end.x:
				vertical = _subtract(vertical, opening.position.y, opening.end.y)
		for interval in vertical:
			if interval.y - interval.x > 0.001:
				_solid(state.groups.Shell, label + "Wall", Vector3(right - left, interval.y - interval.x, 0.22), start + u * (left + right) * 0.5 + Vector3.UP * (interval.x + interval.y) * 0.5 - n * 0.11, state.materials.siding, axes)
	var row := 0
	var y := 0.0
	while y < height - 0.001:
		var top := minf(y + 0.155, height)
		var intervals: Array[Vector2] = [Vector2(0, length)]
		for opening in holes:
			if y < opening.end.y and top > opening.position.y:
				intervals = _subtract(intervals, opening.position.x, opening.end.x)
		for interval in intervals:
			var joint := interval.x
			while joint < interval.y - 0.001:
				var end := minf(joint + 3.1 + float(row % 3) * 0.21, interval.y)
				var key: String = ["siding", "siding_warm", "siding_light"][(row + int(joint * 7.0)) % 3]
				_board(state, "Clapboard", key, start, u, n, joint + 0.001, end - 0.001, y, top)
				joint = end
		y += 0.155
		row += 1
	if windows:
		for opening in holes:
			if opening.position.y > 0.5:
				_window(state, start, u, n, opening)

static func _subtract(intervals: Array[Vector2], left: float, right: float) -> Array[Vector2]:
	var result: Array[Vector2] = []
	for interval in intervals:
		if right <= interval.x or left >= interval.y:
			result.append(interval)
		else:
			if left > interval.x:
				result.append(Vector2(interval.x, left))
			if right < interval.y:
				result.append(Vector2(right, interval.y))
	return result

static func _board(state: Dictionary, group: String, material: String, origin: Vector3, u: Vector3, n: Vector3, x0: float, x1: float, y0: float, y1: float) -> void:
	var a := origin + u * x0 + Vector3.UP * y0 + n * 0.033
	var b := origin + u * x1 + Vector3.UP * y0 + n * 0.033
	var c := origin + u * x1 + Vector3.UP * y1 + n * 0.009
	var d := origin + u * x0 + Vector3.UP * y1 + n * 0.009
	var front_normal := (n + Vector3.UP * (0.024 / maxf(y1 - y0, 0.001))).normalized()
	# Sampling along the board gives narrow rain marks genuine geometry-owned
	# colour detail without changing texture bytes or adding transparent decals.
	var sections := maxi(1, ceili((x1 - x0) / 0.28))
	for section in sections:
		var left := float(section) / sections
		var right := float(section + 1) / sections
		_quad(state, group, material, a.lerp(b, left), a.lerp(b, right), d.lerp(c, right), d.lerp(c, left), front_normal, Vector2((x1 - x0) / sections, y1 - y0))
	_quad(state, group, material, a - n * 0.03, b - n * 0.03, b, a, Vector3.DOWN, Vector2(x1 - x0, 0.03))
	_quad(state, group, material, a, d, d - n * 0.008, a - n * 0.03, -u)
	_quad(state, group, material, b, b - n * 0.03, c - n * 0.008, c, u)

static func _window(state: Dictionary, origin: Vector3, u: Vector3, n: Vector3, hole: Rect2) -> void:
	var center := origin + u * hole.get_center().x + Vector3.UP * hole.get_center().y
	var w := hole.size.x
	var h := hole.size.y
	var axes := Basis(u, Vector3.UP, n)
	if state.groups.has("WindowAssemblies"):
		var window = preload("res://codigo/mundo/residencial/residential_window.gd").new()
		window.name = "OperableWindow"
		window.transform = Transform3D(axes,center - n * 0.125)
		state.groups.WindowAssemblies.add_child(window,true)
		var storey: String = "UpperFloor" if center.y > 3.22 else "GroundFloor"
		if center.x > 13.0:
			storey = "GroundFloor"
		window.build(w,h,state.materials.glass,state.materials.trim,storey)
	else:
		_solid(state.groups.Joinery, "RecessedWindowGlass", Vector3(w - 0.14, h - 0.14, 0.014), center - n * 0.125, state.materials.glass, axes)
	for side in [-1.0, 1.0]:
		_box(state, "Joinery", "wood", Vector3(0.055, h, 0.20), Transform3D(axes, center + u * side * (w * 0.5 - 0.0275) - n * 0.095))
		_beveled_box(state, "Joinery", "trim", Vector3(0.105, h + 0.20, 0.105), Transform3D(axes, center + u * side * (w * 0.5 + 0.025) + n * 0.052), 0.012)
		_box(state, "Joinery", "trim", Vector3(0.046, h - 0.08, 0.035), Transform3D(axes, center + u * side * (w * 0.5 - 0.066) - n * 0.09))
		_shutter(state, center + u * side * (w * 0.5 + 0.285) + n * 0.095, u, n, 0.36, h + 0.04)
	for sign_y in [-1.0, 1.0]:
		_box(state, "Joinery", "wood", Vector3(w, 0.05, 0.19), Transform3D(axes, center + Vector3.UP * sign_y * (h * 0.5 - 0.025) - n * 0.10))
		_beveled_box(state, "Joinery", "trim", Vector3(w + 0.18, 0.10, 0.11), Transform3D(axes, center + Vector3.UP * sign_y * (h * 0.5 + 0.025) + n * 0.055), 0.01)
	if not state.groups.has("WindowAssemblies"):
		_box(state, "Joinery", "trim", Vector3(w - 0.08, 0.055, 0.05), Transform3D(axes, center - n * 0.055))
		_box(state, "Joinery", "trim", Vector3(0.032, h - 0.10, 0.032), Transform3D(axes, center - n * 0.07))
	_box(state, "Joinery", "trim", Vector3(w + 0.27, 0.07, 0.24), Transform3D(axes.rotated(u, -0.07), center - Vector3.UP * (h * 0.5 + 0.085) + n * 0.07))
	_box(state, "Joinery", "metal", Vector3(w + 0.23, 0.015, 0.04), Transform3D(axes, center - Vector3.UP * (h * 0.5 + 0.12) + n * 0.17))
	_box(state, "Joinery", "trim", Vector3(w + 0.27, 0.035, 0.15), Transform3D(axes, center + Vector3.UP * (h * 0.5 + 0.10) + n * 0.065))

static func _shutter(state: Dictionary, center: Vector3, u: Vector3, n: Vector3, w: float, h: float) -> void:
	var axes := Basis(u, Vector3.UP, n)
	for x in [-w * 0.5 + 0.025, w * 0.5 - 0.025]:
		_beveled_box(state, "Joinery", "shutter", Vector3(0.05, h, 0.055), Transform3D(axes, center + u * x), 0.006)
	for y in [-h * 0.5 + 0.035, 0.0, h * 0.5 - 0.035]:
		_box(state, "Joinery", "shutter", Vector3(w - 0.09, 0.06, 0.055), Transform3D(axes, center + Vector3.UP * y))
	var slats := int(h / 0.105)
	for k in range(slats):
		var y := -h * 0.5 + 0.10 + float(k) * (h - 0.20) / maxf(float(slats - 1), 1.0)
		_box(state, "Joinery", "shutter", Vector3(w - 0.09, 0.071, 0.019), Transform3D(axes.rotated(u, 0.48), center + Vector3.UP * y + n * 0.01))
	for y in [-h * 0.32, h * 0.32]:
		_box(state, "Joinery", "metal", Vector3(0.065, 0.032, 0.019), Transform3D(axes, center + Vector3.UP * y + n * 0.04))

static func _gable(state: Dictionary, x0: float, x1: float, base: float, peak: float, z: float, direction: float) -> void:
	var center := (x0 + x1) * 0.5
	var n := Vector3(0, 0, direction)
	var a := Vector3(x0, base, z)
	var b := Vector3(x1, base, z)
	var c := Vector3(center, peak, z)
	_triangle(state, "Shell", "siding", a, b, c, n)
	_triangle(state, "Shell", "siding", a - n * 0.22, c - n * 0.22, b - n * 0.22, -n)
	_quad(state, "Shell", "siding", a, c, c - n * 0.22, a - n * 0.22, Vector3(-1, 1, 0).normalized())
	_quad(state, "Shell", "siding", c, b, b - n * 0.22, c - n * 0.22, Vector3(1, 1, 0).normalized())
	var y := base
	while y < peak - 0.01:
		var y1 := minf(y + 0.155, peak - 0.001)
		var shrink0 := (y - base) / (peak - base) * (x1 - x0) * 0.5
		var shrink1 := (y1 - base) / (peak - base) * (x1 - x0) * 0.5
		var p0 := Vector3(x0 + shrink0, y, z) + n * 0.033
		var p1 := Vector3(x1 - shrink0, y, z) + n * 0.033
		var p2 := Vector3(x1 - shrink1, y1, z) + n * 0.009
		var p3 := Vector3(x0 + shrink1, y1, z) + n * 0.009
		_quad(state, "Clapboard", "siding", p0, p1, p2, p3, (n + Vector3.UP * 0.155).normalized(), Vector2(p1.x - p0.x, y1 - y))
		_quad(state, "Clapboard", "siding", p0 - n * 0.03, p1 - n * 0.03, p1, p0, Vector3.DOWN)
		y += 0.155

static func _roof(state: Dictionary, label: String, x0: float, x1: float, z0: float, z1: float, eave: float, peak: float, overhang: float) -> void:
	var ridge_x := (x0 + x1) * 0.5
	var half := (x1 - x0) * 0.5
	var pitch := (peak - eave) / half
	var front := z1 + overhang
	var back := z0 - overhang
	for side in [-1.0, 1.0]:
		var edge := Vector3(ridge_x + side * (half + overhang), eave - pitch * overhang, 0)
		var ridge := Vector3(ridge_x, peak, 0)
		var slope := (ridge - edge).normalized()
		var normal := Vector3(side * pitch, 1, 0).normalized()
		var axes := Basis(slope, normal, slope.cross(normal)).orthonormalized()
		var slope_length := ridge.distance_to(edge)
		var deck_center := (ridge + edge) * 0.5 + Vector3(0, 0, (front + back) * 0.5) - normal * 0.055
		_solid(state.groups.Roof, label + "RoofDeck", Vector3(slope_length, 0.11, front - back), deck_center, state.materials.wood, axes)
		# A continuous opaque roof membrane sits above timber, below the lowest
		# shingle back (8mm). Open joints no longer expose bright scanned wood.
		var membrane := normal * 0.003
		_quad(state, "Roof", "roof_underlay", edge + Vector3(0, 0, back) + membrane, edge + Vector3(0, 0, front) + membrane, ridge + Vector3(0, 0, front) + membrane, ridge + Vector3(0, 0, back) + membrane, normal)
		var row := 0
		var s := 0.0
		while s < slope_length - 0.001:
			var length := minf(0.275, slope_length - s)
			var z := back - (0.185 if row % 2 else 0.0)
			var column := 0
			while z < front - 0.001:
				var left := maxf(z + 0.008, back)
				var right := minf(z + 0.359, front)
				if right - left > 0.01:
					var jitter := float((row * 31 + column * 17) % 7) * 0.0008
					var origin := edge + slope * s + Vector3(0, 0, left)
					var thickness := 0.021 + jitter
					var variation: int = posmod(("%s:%d:%d:%f" % [label, row, column, side]).hash(), 5)
					var mat_key: String = ["roof", "roof_soft", "roof", "roof_dark", "roof"][variation]
					var a := origin + normal * thickness
					var b := origin + Vector3(0, 0, right - left) + normal * thickness
					var c := origin + Vector3(0, 0, right - left) + slope * length + normal * 0.008
					var d := origin + slope * length + normal * 0.008
					# Independent interior samples retain photographed grain without
					# stamping one bright/dark lobe on every modeled shingle.
					var patch := _roof_scan_patch(("%s:%d:%d:%f" % [label, row, column, side]).hash())
					state.roof_scan_patch = patch
					var uv0 := patch.position / 1024.0
					var uv1 := patch.end / 1024.0
					var face_normal := (normal + slope * (0.013 / maxf(length, 0.001))).normalized()
					_triangle(state, "Roof", mat_key, a, b, c, face_normal, Vector2(uv0.x, uv1.y), uv1, Vector2(uv1.x, uv0.y))
					_triangle(state, "Roof", mat_key, a, c, d, face_normal, Vector2(uv0.x, uv1.y), Vector2(uv1.x, uv0.y), uv0)
					_quad(state, "Roof", mat_key, a - normal * thickness, b - normal * thickness, b, a, -slope, Vector2(right - left, thickness))
					_quad(state, "Roof", mat_key, a, d, d - normal * 0.008, a - normal * thickness, Vector3.FORWARD)
					_quad(state, "Roof", mat_key, b, b - normal * thickness, c - normal * 0.008, c, Vector3.BACK)
				z += 0.37
				column += 1
			s += 0.235
			row += 1
		_box(state, "Roof", "trim", Vector3(0.13, 0.22, front - back + 0.05), Transform3D(Basis.IDENTITY, edge + Vector3(0, -0.13, (front + back) * 0.5)))
		_box(state, "Roof", "trim", Vector3(overhang + 0.12, 0.035, z1 - z0), Transform3D(Basis.IDENTITY, Vector3(edge.x - side * overhang * 0.5, edge.y - 0.11, (z0 + z1) * 0.5)))
		for z_edge in [front, back]:
			# Keep the rake and drip edge under the lowest shingle surface; a
			# protruding cap otherwise cuts bright triangles through each course.
			var trim_center := (ridge + edge) * 0.5 + Vector3(0, -0.105, z_edge)
			_beveled_box(state, "Roof", "trim", Vector3(slope_length + 0.08, 0.16, 0.14), Transform3D(axes, trim_center), 0.018)
			_box(state, "Roof", "metal", Vector3(slope_length + 0.08, 0.025, 0.035), Transform3D(axes, trim_center + normal * 0.07))
		for k in range(int((front - back) / 0.19)):
			_box(state, "Roof", "shutter", Vector3(0.12, 0.008, 0.012), Transform3D(Basis.IDENTITY, Vector3(edge.x - side * 0.15, edge.y - 0.13, back + 0.10 + float(k) * 0.19)))
	state.erase("roof_scan_patch")
	var z_cap := back
	while z_cap < front:
		var cap_end := minf(z_cap + 0.33, front)
		for side in [-1.0, 1.0]:
			var a := Vector3(ridge_x, peak + 0.055, z_cap)
			var b := Vector3(ridge_x, peak + 0.055, cap_end)
			var c := Vector3(ridge_x + side * 0.20, peak - pitch * 0.20 + 0.04, cap_end)
			var d := Vector3(ridge_x + side * 0.20, peak - pitch * 0.20 + 0.04, z_cap)
			_quad(state, "Roof", "roof_dark", a, b, c, d, Vector3(side * pitch, 1, 0).normalized(), Vector2(cap_end - z_cap, 0.2))
		z_cap += 0.29

static func _corner_boards(state: Dictionary) -> void:
	for x in [2.0, 13.0]:
		for z in [-9.0, 2.0]:
			var sx := -1.0 if x < 7.5 else 1.0
			var sz := -1.0 if z < 0 else 1.0
			_beveled_box(state, "Joinery", "trim", Vector3(0.18, 5.65, 0.06), Transform3D(Basis.IDENTITY, Vector3(x - sx * 0.07, 3.125, z + sz * 0.044)), 0.009)
			_beveled_box(state, "Joinery", "trim", Vector3(0.06, 5.65, 0.18), Transform3D(Basis.IDENTITY, Vector3(x + sx * 0.044, 3.125, z - sz * 0.07)), 0.009)
	for x in [8.0, 15.0]:
		for z in [2.0, 9.0]:
			var sx := -1.0 if x < 11 else 1.0
			var sz := -1.0 if z < 5 else 1.0
			_box(state, "Joinery", "trim", Vector3(0.15, 2.60, 0.065), Transform3D(Basis.IDENTITY, Vector3(x - sx * 0.05, 1.55, z + sz * 0.04)))
			_box(state, "Joinery", "trim", Vector3(0.065, 2.60, 0.15), Transform3D(Basis.IDENTITY, Vector3(x + sx * 0.04, 1.55, z - sz * 0.05)))
	for z in [-9.0, 2.0]:
		_box(state, "Joinery", "trim", Vector3(11.07, 0.13, 0.085), Transform3D(Basis.IDENTITY, Vector3(7.5, 3.20, z)))
		_box(state, "Joinery", "trim", Vector3(11.14, 0.025, 0.12), Transform3D(Basis.IDENTITY, Vector3(7.5, 3.28, z)))
	for x in [2.0, 13.0]:
		_box(state, "Joinery", "trim", Vector3(0.085, 0.13, 11.07), Transform3D(Basis.IDENTITY, Vector3(x, 3.20, -3.5)))
		_box(state, "Joinery", "trim", Vector3(0.09, 0.12, 11.04), Transform3D(Basis.IDENTITY, Vector3(x, 0.43, -3.5)))
	_box(state, "Joinery", "trim", Vector3(11.04, 0.12, 0.09), Transform3D(Basis.IDENTITY, Vector3(7.5, 0.43, -9)))
	for span in [Vector2(2, 4.30), Vector2(5.70, 8.0)]:
		_box(state, "Joinery", "trim", Vector3(span.y - span.x, 0.12, 0.09), Transform3D(Basis.IDENTITY, Vector3((span.x + span.y) * 0.5, 0.43, 2)))

static func _entry(state: Dictionary) -> void:
	var group: Node3D = state.groups.Entry
	# Keep the original stoop footprint, but replace the vertical risers with
	# a continuous concrete approach. The visible wedge IS the convex collider.
	var points := PackedVector3Array([
		Vector3(4.08, -0.05, 2.32), Vector3(5.92, -0.05, 2.32),
		Vector3(4.08, -0.05, 3.19), Vector3(5.92, -0.05, 3.19),
		Vector3(4.08, 0.30, 2.32), Vector3(5.92, 0.30, 2.32),
		Vector3(4.08, 0.0, 3.19), Vector3(5.92, 0.0, 3.19),
	])
	var stoop := MeshInstance3D.new()
	stoop.name = "EntryStoop"
	stoop.mesh = load("res://codigo/mundo/residencial/residential_house_interior.gd").solid_support_mesh(points)
	stoop.material_override = state.materials.concrete
	group.add_child(stoop)
	var body := StaticBody3D.new()
	stoop.add_child(body)
	var collision := CollisionShape3D.new()
	var support := ConvexPolygonShape3D.new()
	support.points = points
	collision.shape = support
	body.add_child(collision)
	_solid(group, "ThresholdLanding", Vector3(1.84, 0.30, 0.325), Vector3(5, 0.15, 2.1575), state.materials.concrete)
	for x in [4.32, 5.68]:
		_beveled_box(state, "Entry", "trim", Vector3(0.14, 2.47, 0.14), Transform3D(Basis.IDENTITY, Vector3(x, 1.535, 2.045)), 0.014)
		_box(state, "Entry", "wood", Vector3(0.05, 2.35, 0.20), Transform3D(Basis.IDENTITY, Vector3(x + (0.055 if x < 5 else -0.055), 1.475, 1.90)))
	_beveled_box(state, "Entry", "trim", Vector3(1.57, 0.16, 0.16), Transform3D(Basis.IDENTITY, Vector3(5, 2.73, 2.06)), 0.012)
	_box(state, "Entry", "trim", Vector3(1.73, 0.07, 0.25), Transform3D(Basis.IDENTITY, Vector3(5, 2.85, 2.10)))
	var open_basis := Basis(Vector3.UP, deg_to_rad(95.0))
	var leaf_center := Vector3(4.40, 0.3, 1.94) + open_basis * Vector3(0.56, 1.14, 0)
	_solid(group, "OpenMainDoorLeaf", Vector3(1.12, 2.28, 0.055), leaf_center, state.materials.wood, open_basis)
	for x in [-0.27, 0.27]:
		for y in [-0.65, 0.18, 0.70]:
			var size := Vector3(0.43, 0.54 if y < 0 else 0.38, 0.028)
			_beveled_box(state, "Entry", "wood", size, Transform3D(open_basis, leaf_center + open_basis * Vector3(x, y, 0.038)), 0.016)
	_tube(state, "Entry", "metal", leaf_center + open_basis * Vector3(0.43, 0.0, 0.08), leaf_center + open_basis * Vector3(0.43, -0.15, 0.08), 0.018)
	_box(state, "Entry", "trim", Vector3(1.94, 0.09, 0.72), Transform3D(Basis.IDENTITY, Vector3(5, 2.99, 2.29)))
	_box(state, "Entry", "metal", Vector3(2.02, 0.038, 0.80), Transform3D(Basis(Vector3.RIGHT, -0.09), Vector3(5, 3.065, 2.30)))
	for x in [4.23, 5.77]:
		_beam(state, "Entry", "trim", Vector3(x, 2.54, 2.10), Vector3(x, 2.94, 2.57), 0.055, 0.07)
	# Lantern is unlit geometry. All illumination belongs to the caller.
	_box(state, "Entry", "metal", Vector3(0.12, 0.22, 0.06), Transform3D(Basis.IDENTITY, Vector3(6.03, 2.05, 2.09)))
	_box(state, "Entry", "glass", Vector3(0.17, 0.27, 0.16), Transform3D(Basis.IDENTITY, Vector3(6.03, 2.04, 2.22)))
	for y in [1.885, 2.195]:
		_box(state, "Entry", "metal", Vector3(0.23, 0.035, 0.22), Transform3D(Basis.IDENTITY, Vector3(6.03, y, 2.22)))
	for x in [-0.09, 0.09]:
		for z in [-0.075, 0.075]:
			_box(state, "Entry", "metal", Vector3(0.012, 0.30, 0.012), Transform3D(Basis.IDENTITY, Vector3(6.03 + x, 2.04, 2.22 + z)))
	_box(state, "Entry", "metal", Vector3(0.045, 0.085, 0.027), Transform3D(Basis.IDENTITY, Vector3(5.87, 1.42, 2.085)))
	_box(state, "Entry", "metal", Vector3(0.19, 0.045, 0.017), Transform3D(open_basis, leaf_center + open_basis * Vector3(0, -0.25, 0.035)))

static func _garage_door(state: Dictionary) -> void:
	_solid(state.groups.GarageDoor, "ClosedSingleGarageDoor", Vector3(3.28, 2.38, 0.065), Vector3(11.5, 1.44, 8.925), state.materials.trim)
	for x in [9.79, 13.21]:
		_beveled_box(state, "GarageDoor", "trim", Vector3(0.16, 2.50, 0.16), Transform3D(Basis.IDENTITY, Vector3(x, 1.50, 9.055)), 0.015)
		_box(state, "GarageDoor", "metal", Vector3(0.025, 2.39, 0.02), Transform3D(Basis.IDENTITY, Vector3(x + (0.10 if x < 11 else -0.10), 1.445, 8.975)))
	_beveled_box(state, "GarageDoor", "trim", Vector3(3.58, 0.17, 0.17), Transform3D(Basis.IDENTITY, Vector3(11.5, 2.73, 9.055)), 0.015)
	for row in range(4):
		var y := 0.57 + float(row) * 0.57
		_box(state, "GarageDoor", "metal", Vector3(3.24, 0.012, 0.008), Transform3D(Basis.IDENTITY, Vector3(11.5, y - 0.27, 8.964)))
		for column in range(4):
			var x := 10.29 + float(column) * 0.805
			_beveled_box(state, "GarageDoor", "trim", Vector3(0.71, 0.43, 0.037), Transform3D(Basis.IDENTITY, Vector3(x, y, 8.976)), 0.025)
			_box(state, "GarageDoor", "siding_warm", Vector3(0.59, 0.31, 0.012), Transform3D(Basis.IDENTITY, Vector3(x, y, 8.999)))
	# Single lift-up panel: no paired vertical swing-door pulls.
	_box(state, "GarageDoor", "metal", Vector3(0.10, 0.045, 0.022), Transform3D(Basis.IDENTITY, Vector3(11.5, 1.59, 9.025)))

static func _vent(state: Dictionary, center: Vector3, w: float, h: float) -> void:
	_box(state, "Joinery", "shutter", Vector3(w, h, 0.025), Transform3D(Basis.IDENTITY, center))
	for x in [-w * 0.5, w * 0.5]:
		_beveled_box(state, "Joinery", "trim", Vector3(0.075, h + 0.15, 0.065), Transform3D(Basis.IDENTITY, center + Vector3(x, 0, 0.03)), 0.01)
	for y in [-h * 0.5, h * 0.5]:
		_beveled_box(state, "Joinery", "trim", Vector3(w + 0.15, 0.075, 0.065), Transform3D(Basis.IDENTITY, center + Vector3(0, y, 0.03)), 0.01)
	for row in range(int(h / 0.09)):
		_box(state, "Joinery", "trim", Vector3(w - 0.06, 0.065, 0.022), Transform3D(Basis(Vector3.RIGHT, 0.5), center + Vector3(0, -h * 0.5 + 0.07 + float(row) * 0.09, 0.045)))

static func _drainage(state: Dictionary, main: bool) -> void:
	var main_specs: Array = [[1.48, -9.43, 2.43, 5.80, 1.94, -8.84, 1.84], [13.52, -9.43, 2.43, 5.80, 13.06, -8.84, 1.84]]
	var garage_specs: Array = [[7.65, 1.71, 9.29, 2.83, 7.94, 2.16, 8.84], [15.35, 1.71, 9.29, 2.83, 15.06, 2.16, 8.84]]
	for spec in (main_specs if main else garage_specs):
		var x: float = spec[0]
		var back: float = spec[1]
		var front: float = spec[2]
		var y: float = spec[3]
		# Open half-round gutter, rather than a solid metal rectangle.
		for k in range(12):
			var a := PI + float(k) * PI / 12.0
			var b := PI + float(k + 1) * PI / 12.0
			var p := Vector3(x + cos(a) * 0.092, y + sin(a) * 0.092, back)
			var q := Vector3(x + cos(b) * 0.092, y + sin(b) * 0.092, back)
			var normal := Vector3(cos((a + b) * 0.5), sin((a + b) * 0.5), 0)
			_quad(state, "Drainage", "metal", p, q, q + Vector3(0, 0, front - back), p + Vector3(0, 0, front - back), normal)
			_quad(state, "Drainage", "metal", p + normal * 0.003, p + Vector3(0, 0, front - back) + normal * 0.003, q + Vector3(0, 0, front - back) + normal * 0.003, q + normal * 0.003, -normal)
		for z in [back + 0.08, front - 0.08]:
			var wall_x: float = spec[4]
			var wall_z: float = spec[6] if z > (back + front) * 0.5 else spec[5]
			var top := Vector3(x, y - 0.08, z)
			var elbow := Vector3(wall_x, y - 0.49, wall_z)
			_tube(state, "Drainage", "metal", top, top + Vector3(0, -0.15, 0), 0.045)
			_tube(state, "Drainage", "metal", top + Vector3(0, -0.15, 0), elbow, 0.045)
			_tube(state, "Drainage", "metal", elbow, Vector3(wall_x, 0.35, wall_z), 0.045)
			_tube(state, "Drainage", "metal", Vector3(wall_x, 0.35, wall_z), Vector3(wall_x, 0.16, wall_z + (0.17 if z > 0 else -0.17)), 0.045)
			var clamp_y := 0.65
			while clamp_y < y - 0.3:
				_box(state, "Drainage", "metal", Vector3(0.12, 0.025, 0.12), Transform3D(Basis.IDENTITY, Vector3(wall_x, clamp_y, wall_z)))
				clamp_y += 1.7
		for k in range(int((front - back) / 0.85)):
			_box(state, "Drainage", "metal", Vector3(0.19, 0.018, 0.025), Transform3D(Basis.IDENTITY, Vector3(x, y - 0.05, back + 0.3 + float(k) * 0.85)))

static func _batch(state: Dictionary, group: String, material: String) -> SurfaceTool:
	var key := group + "/" + material
	if not state.batches.has(key):
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		tool.set_material(state.materials[material])
		state.batches[key] = tool
	return state.batches[key]

static func _triangle(state: Dictionary, group: String, material: String, a: Vector3, b: Vector3, c: Vector3, normal: Vector3, uv_a: Vector2 = Vector2.ZERO, uv_b: Vector2 = Vector2.RIGHT, uv_c: Vector2 = Vector2.ONE) -> void:
	var tool := _batch(state, group, material)
	var points: Array[Vector3] = [a, b, c]
	var uv: Array[Vector2] = [uv_a, uv_b, uv_c]
	if (b - a).cross(c - a).dot(normal) > 0:
		points = [a, c, b]
		uv = [uv_a, uv_c, uv_b]
	for i in range(3):
		tool.set_normal(normal)
		tool.set_uv(uv[i])
		tool.set_color(_weather_color(state, material, points[i], normal))
		tool.add_vertex(points[i])

static func _weather_color(state: Dictionary, material: String, point: Vector3, normal: Vector3) -> Color:
	if not material.begins_with("siding") and material != "trim": return Color.WHITE
	var noise: FastNoiseLite = state.weather
	var variation: float = clampf(0.5 + noise.get_noise_3dv(point * Vector3(1.0, 0.35, 1.0)), 0.0, 1.0)
	var splash: float = (1.0 - smoothstep(0.30, 1.25 + variation * 0.35, point.y)) * (0.17 + variation * 0.16)
	var rain := 0.0
	for sill in state.rain_sills:
		var offset: Vector3 = point - sill.at
		if absf(offset.dot(sill.normal)) > 0.15 or normal.dot(sill.normal) < 0.9: continue
		var below: float = -offset.y
		if below < 0.04 or below > 0.85: continue
		var side: float = absf(offset.dot(sill.u))
		var edge: float = exp(-pow((side - sill.width * 0.43) / 0.13, 2.0))
		rain = maxf(rain, edge * (1.0 - smoothstep(0.08, 0.85, below)) * 0.21)
	# Linear reflectance multipliers only; this is documented procedural wear,
	# never a baked shadow or a replacement claimed to be a scanned texture.
	return Color.WHITE.lerp(Color(0.53, 0.57, 0.43), splash).lerp(Color(0.59, 0.55, 0.45), rain)

static func _quad(state: Dictionary, group: String, material: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, normal: Vector3, uv_size: Vector2 = Vector2.ONE) -> void:
	if material.begins_with("roof"):
		var patch: Rect2 = Rect2(346, 424, 20, 22) if material == "roof_underlay" else state.get("roof_scan_patch", _roof_scan_patch(str((a + b + c + d) * 0.25).hash()))
		var uv0 := patch.position / 1024.0
		var uv1 := patch.end / 1024.0
		_triangle(state, group, material, a, b, c, normal, uv0, Vector2(uv1.x, uv0.y), uv1)
		_triangle(state, group, material, a, c, d, normal, uv0, uv1, Vector2(uv0.x, uv1.y))
		return
	_triangle(state, group, material, a, b, c, normal, Vector2.ZERO, Vector2(uv_size.x, 0), uv_size)
	_triangle(state, group, material, a, c, d, normal, Vector2.ZERO, uv_size, Vector2(0, uv_size.y))

static func _box(state: Dictionary, group: String, material: String, size: Vector3, transform: Transform3D) -> void:
	var h := size * 0.5
	var corners: Array[Vector3] = []
	for p in [Vector3(-h.x, -h.y, -h.z), Vector3(h.x, -h.y, -h.z), Vector3(h.x, h.y, -h.z), Vector3(-h.x, h.y, -h.z), Vector3(-h.x, -h.y, h.z), Vector3(h.x, -h.y, h.z), Vector3(h.x, h.y, h.z), Vector3(-h.x, h.y, h.z)]:
		corners.append(transform * p)
	for face in [[0, 1, 2, 3, Vector3.FORWARD], [5, 4, 7, 6, Vector3.BACK], [4, 0, 3, 7, Vector3.LEFT], [1, 5, 6, 2, Vector3.RIGHT], [3, 2, 6, 7, Vector3.UP], [4, 5, 1, 0, Vector3.DOWN]]:
		_quad(state, group, material, corners[face[0]], corners[face[1]], corners[face[2]], corners[face[3]], transform.basis * face[4], Vector2(size.x, size.y))

static func _beveled_box(state: Dictionary, group: String, material: String, size: Vector3, transform: Transform3D, bevel: float) -> void:
	var x := size.x * 0.5
	var y := size.y * 0.5
	var z := size.z * 0.5
	var b := minf(bevel, minf(x, minf(y, z)) * 0.8)
	var back: Array[Vector3] = [Vector3(-x, -y, -z), Vector3(x, -y, -z), Vector3(x, y, -z), Vector3(-x, y, -z)]
	var edge: Array[Vector3] = [Vector3(-x, -y, z - b), Vector3(x, -y, z - b), Vector3(x, y, z - b), Vector3(-x, y, z - b)]
	var face: Array[Vector3] = [Vector3(-x + b, -y + b, z), Vector3(x - b, -y + b, z), Vector3(x - b, y - b, z), Vector3(-x + b, y - b, z)]
	_quad(state, group, material, transform * face[0], transform * face[1], transform * face[2], transform * face[3], transform.basis * Vector3.BACK, Vector2(size.x, size.y))
	_quad(state, group, material, transform * back[0], transform * back[3], transform * back[2], transform * back[1], transform.basis * Vector3.FORWARD, Vector2(size.x, size.y))
	var normals: Array[Vector3] = [Vector3.DOWN, Vector3.RIGHT, Vector3.UP, Vector3.LEFT]
	for k in range(4):
		var j := (k + 1) % 4
		_quad(state, group, material, transform * back[k], transform * back[j], transform * edge[j], transform * edge[k], transform.basis * normals[k])
		_quad(state, group, material, transform * edge[k], transform * edge[j], transform * face[j], transform * face[k], transform.basis * (normals[k] + Vector3.BACK).normalized())

static func _beam(state: Dictionary, group: String, material: String, a: Vector3, b: Vector3, width: float, depth: float) -> void:
	var direction := (b - a).normalized()
	var x := direction.cross(Vector3.FORWARD).normalized()
	if x.length_squared() < 0.01:
		x = Vector3.RIGHT
	var z := x.cross(direction).normalized()
	_box(state, group, material, Vector3(width, a.distance_to(b), depth), Transform3D(Basis(x, direction, z), (a + b) * 0.5))

static func _tube(state: Dictionary, group: String, material: String, a: Vector3, b: Vector3, radius: float) -> void:
	var axis := (b - a).normalized()
	var tangent := axis.cross(Vector3.RIGHT).normalized()
	if tangent.length_squared() < 0.01:
		tangent = axis.cross(Vector3.UP).normalized()
	var bitangent := axis.cross(tangent).normalized()
	for k in range(12):
		var theta := TAU * float(k) / 12.0
		var phi := TAU * float(k + 1) / 12.0
		var p := (tangent * cos(theta) + bitangent * sin(theta)) * radius
		var q := (tangent * cos(phi) + bitangent * sin(phi)) * radius
		var normal := (p + q).normalized()
		_quad(state, group, material, a + p, a + q, b + q, b + p, normal, Vector2(radius * TAU / 12, a.distance_to(b)))
		_triangle(state, group, material, a, a + q, a + p, -axis)
		_triangle(state, group, material, b, b + p, b + q, axis)

static func _flush(state: Dictionary) -> void:
	for key in state.batches:
		var parts: PackedStringArray = key.split("/")
		var tool: SurfaceTool = state.batches[key]
		tool.index()
		var mesh := tool.commit()
		var instance := MeshInstance3D.new()
		instance.name = parts[1].capitalize().replace(" ", "") + "DetailBatch"
		instance.mesh = mesh
		state.groups[parts[0]].add_child(instance)
		if parts[0] == "Shell":
			var body := StaticBody3D.new()
			body.name = "GableSurfaceCollision"
			instance.add_child(body)
			var collision := CollisionShape3D.new()
			collision.shape = mesh.create_trimesh_shape()
			body.add_child(collision)
