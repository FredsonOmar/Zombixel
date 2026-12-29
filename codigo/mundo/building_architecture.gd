extends RefCounted
## Presentation-only architecture. Authored walls, entrances, slabs and saves stay unchanged.

static func build_roof(stream: Node3D, building: Node3D, plan: Dictionary, seed_value: int) -> Node3D:
	var roof := Node3D.new()
	roof.name = "Roof"
	building.add_child(roof)
	var height: float = int(plan.floors) * stream.layout.FLOOR_HEIGHT
	var variant: int = posmod(("%d:%s:architecture" % [seed_value, plan.id]).hash(), 3)
	var size: Vector2 = plan.size + Vector2(1.2, 1.2)
	if plan.type == "house":
		var material: Material = stream._materials.tile_roof
		if variant == 0:
			_prism(stream, roof, "GableRoof", Vector3(0, height + 1.4, 0), Vector3(size.x, 2.8, size.y), material)
		elif variant == 1:
			var mesh: ArrayMesh = _hip_mesh(size, 2.5)
			stream._mesh(roof, "HipRoof", mesh, Vector3(0, height, 0), material)
		else:
			_prism(stream, roof, "CrossGableMain", Vector3(0, height + 1.4, 0), Vector3(size.x, 2.8, size.y), material)
			var cross: MeshInstance3D = _prism(stream, roof, "CrossGableWing", Vector3(0, height + 1.1, size.y * 0.16), Vector3(size.y * 0.5, 2.2, size.x), material)
			cross.rotation.y = PI * 0.5
		roof.set_meta("architecture_shape", ["gable", "hip", "cross_gable"][variant])
		stream._box(roof, "Chimney", Vector3(size.x * 0.24, height + 2.1, -size.y * 0.22), Vector3(0.9, 2.3, 0.9), stream._materials.brick, false)
	elif plan.type == "workshop":
		for i in range(3):
			var part: MeshInstance3D = _prism(stream, roof, "SawtoothRoof%d" % i, Vector3((i - 1) * size.x / 3.0, height + 1.0, 0), Vector3(size.x / 3.0, 2.0, size.y), stream._materials.industrial_roof)
			part.mesh.left_to_right = 0.12
		roof.set_meta("architecture_shape", "sawtooth")
	else:
		stream._box(roof, "FlatDeck", Vector3(0, height + 0.08, 0), Vector3(size.x, 0.16, size.y), stream._materials.roof, false)
		roof.set_meta("architecture_shape", "flat")
		if plan.type in ["shop", "clinic"]:
			for x: float in [-size.x * 0.5, size.x * 0.5]:
				stream._box(roof, "ParapetSide", Vector3(x, height + 0.45, 0), Vector3(0.28, 0.8, size.y), stream._materials.concrete, false)
			for z: float in [-size.y * 0.5, size.y * 0.5]:
				stream._box(roof, "ParapetEnd", Vector3(0, height + 0.45, z), Vector3(size.x, 0.8, 0.28), stream._materials.concrete, false)
			stream._box(roof, "RoofVent", Vector3(-size.x * 0.2, height + 0.5, -size.y * 0.2), Vector3(2.6, 0.8, 1.8), stream._materials.metal, false)
		if plan.type == "hospital":
			_hospital_entry(stream, roof, plan)
			_hospital_route(stream, building, plan)
	return roof

# Ground stencil faces local -Z. The east wall is blind, so turn before it.
static func _hospital_route(stream: Node3D, building: Node3D, plan: Dictionary) -> void:
	var door: Vector3 = plan.entrance - plan.position
	if door != Vector3(0, 0, 24) or plan.size != Vector2(48, 48):
		return
	var route := SoloDecoration.new()
	route.name = "HospitalRoute"
	route.campaign = stream.get_parent()
	route.visible = false
	building.add_child(route)
	var ink := StandardMaterial3D.new()
	ink.vertex_color_use_as_albedo = true
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.cull_mode = BaseMaterial3D.CULL_DISABLED
	var stencil := SurfaceTool.new()
	stencil.begin(Mesh.PRIMITIVE_TRIANGLES)
	stencil.set_color(Color("135051").srgb_to_linear())
	_stripe(stencil, -0.94, -1.73, 0.94, 1.73, 0.0)
	stencil.set_color(Color("dedbc0").srgb_to_linear())
	for x: float in [-0.56, 0.3]:
		_stripe(stencil, x, 0.15, x + 0.26, 1.44)
	_stripe(stencil, -0.3, 0.66, 0.3, 0.93)
	_stripe(stencil, -0.16, -0.78, 0.16, -0.08)
	for v: Vector2 in [Vector2(-0.68,-0.78), Vector2(0,-1.52), Vector2(0.68,-0.78)]:
		stencil.add_vertex(Vector3(v.x, 0.004, v.y))
	var mesh := stencil.commit()
	# x, z, yaw in radians. Leave the walking line clear of the player's silhouette.
	for point: Vector3 in [
		Vector3(-1,60,0), Vector3(-1,46,0), Vector3(-1,32,0),
		Vector3(60,-2,PI/2), Vector3(45,-2,PI/2),
		Vector3(32,1,PI), Vector3(32,16,PI),
		Vector3(29,34,PI/2), Vector3(15,34,PI/2)
	]:
		var mark: MeshInstance3D = stream._mesh(route, "HospitalArrow", mesh, Vector3(point.x, 0.026, point.y), ink)
		mark.rotation.y = point.z
		mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

static func _stripe(surface: SurfaceTool, x0: float, z0: float, x1: float, z1: float, y: float = 0.004) -> void:
	var a := Vector3(x0, y, z0)
	var b := Vector3(x1, y, z1)
	for v: Vector3 in [a, Vector3(x1, y, z0), b, a, b, Vector3(x0, y, z1)]:
		surface.add_vertex(v)


# Keep the entrance visible while approaching, then cut away with the roof.
class EntryCover:
	extends Node3D

	var campaign: Node
	var footprint: Rect2
	var parts: Array[GeometryInstance3D] = []
	var last_fade := 0.0

	func bind_cover(owner_node: Node) -> void:
		campaign = owner_node
		# Derive the approach zone from the replaceable cover, in its local plane.
		for child: GeometryInstance3D in find_children("*", "GeometryInstance3D", true, false):
			if not child is MeshInstance3D and not child is Label3D:
				continue
			parts.append(child)
			if child is MeshInstance3D and child.mesh != null:
				var bounds: AABB = child.transform * child.mesh.get_aabb()
				var area := Rect2(bounds.position.x, bounds.position.z, bounds.size.x, bounds.size.z)
				footprint = footprint.merge(area) if footprint.has_area() else area

	func _process(_delta: float) -> void:
		var net: Variant = campaign.get("network") if is_instance_valid(campaign) else null
		var fade := 0.0
		if is_instance_valid(net) and not net.active and campaign.get("authoritative") == true and footprint.has_area():
			var actor: Node3D = campaign.get("player") as Node3D
			if is_instance_valid(actor) and actor.is_inside_tree():
				var pos := to_local(actor.global_position)
				var point := Vector2(pos.x, pos.z)
				var distance := point.distance_to(point.clamp(footprint.position, footprint.end))
				fade = 1.0 - smoothstep(0.0, 0.95, distance)
		if fade == last_fade:
			return
		last_fade = fade
		visible = fade < 1.0
		for part in parts:
			if is_instance_valid(part):
				part.transparency = fade


static func _hospital_entry(stream: Node3D, roof: Node3D, plan: Dictionary) -> void:
	var canopy := EntryCover.new()
	canopy.name = "HospitalEntry"
	var door: Vector3 = plan.entrance - plan.position
	canopy.position = Vector3(door.x, stream.layout.FLOOR_HEIGHT + 0.15, door.z + 1.6)
	roof.add_child(canopy)
	var trim: Material = stream._materials.clinic_trim
	var paint: StandardMaterial3D = stream._materials.paint
	# Only the hospital glyph has a luminous finish. Keep shared paint unchanged.
	var glyph := paint.duplicate() as StandardMaterial3D
	glyph.emission_enabled = true
	glyph.emission = Color("a8dfd7")
	glyph.emission_energy_multiplier = 0.55
	stream._box(canopy, "Fascia", Vector3.ZERO, Vector3(9, 0.56, 3.6), trim, false)
	stream._box(canopy, "Lip", Vector3(0, -0.25, 0), Vector3(9.08, 0.07, 3.68), paint, false)
	for side: float in [-1.0, 1.0]:
		var brace: MeshInstance3D = stream._box(canopy, "Brace", Vector3(4 * side, -0.72, -0.55), Vector3(0.12, 0.13, 2.4), stream._materials.metal, false)
		brace.rotation.x = -0.43
		stream._box(canopy, "HStem", Vector3(side * 0.73, 0.30, 0), Vector3(0.4, 0.04, 2.34), glyph, false)
		stream._box(canopy, "Stripe", Vector3(side * 3.05, 0.30, 0), Vector3(2.9, 0.04, 0.22), paint, false)
	stream._box(canopy, "HBar", Vector3(0, 0.30, 0), Vector3(1.06, 0.04, 0.4), glyph, false)

	# Tilt the fascia toward the isometric view without a floating billboard.
	var enamel := trim.duplicate() as StandardMaterial3D
	enamel.albedo_color = Color("10282e")
	var panel: MeshInstance3D = stream._box(canopy, "NamePanel", Vector3(0, 0, 2.22), Vector3(9, 1.2, 0.12), enamel, false)
	panel.rotation_degrees.x = -48.0
	var title := Label3D.new()
	title.name = "HospitalName"
	title.set_meta("physical_sign", true)
	title.text = plan.title
	title.font_size = 48
	title.pixel_size = 0.018
	title.modulate = Color("f6ffef")
	title.outline_size = 3
	# Draw the lettering after both transparent layers of the fading panel.
	title.outline_render_priority = 1
	title.render_priority = 2
	title.rotation = panel.rotation
	title.position = panel.position + panel.basis.z * 0.08
	canopy.add_child(title)
	canopy.bind_cover(stream.get_parent())

static func decorate_facade(stream: Node3D, building: Node3D, plan: Dictionary) -> void:
	# A painted sill marks only the authored ground-floor entrance.
	if plan.has("entrance") and plan.type in ["house", "shop", "workshop", "clinic", "hospital"]:
		var door: Vector3 = plan.entrance - plan.position
		var sill: MeshInstance3D = stream._box(building, "EntrancePaint", door + Vector3(0, 0.012, 0.16),
			Vector3(2.8, 0.012, 0.16), stream._materials.paint, false)
		sill.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sill.set_meta("floor", 0)
	var front: float = plan.size.y * 0.5 + 0.05
	if plan.type == "house":
		var canopy: MeshInstance3D = stream._box(building, "PorchCanopy", Vector3(0, 2.85, front + 1.0), Vector3(7.0, 0.18, 2.2), stream._materials.tile_roof, false)
		canopy.set_meta("floor", 0)
		for x: float in [-3.1, 3.1]:
			stream._box(building, "PorchPost", Vector3(x, 1.35, front + 1.8), Vector3(0.16, 2.7, 0.16), stream._materials.paint, false)
			stream._box(building, "PorchFoot", Vector3(x, 0.15, front + 1.8), Vector3(0.22, 0.28, 0.22), stream._materials.wood_trim, false)
		for x: float in [-0.34 * plan.size.x, 0.34 * plan.size.x]:
			for side: float in [-1.0, 1.0]:
				stream._box(building, "WindowShutter", Vector3(x + side * 1.5, 1.8, front + 0.02), Vector3(0.45, 1.3, 0.12), stream._materials.wood_trim, false)
	elif plan.type == "shop":
		var canopy: MeshInstance3D = stream._box(building, "StoreAwning", Vector3(0, 2.65, front + 1.1), Vector3(plan.size.x - 1.8, 0.18, 2.5), stream._materials.store_awning, false)
		canopy.set_meta("floor", 0)
		stream._box(building, "AwningValance", Vector3(0, 2.4, front + 2.3), Vector3(plan.size.x - 1.8, 0.45, 0.12), stream._materials.store_awning, false)
		for side: float in [-1.0, 1.0]:
			stream._box(building, "ShopfrontGlass", Vector3(side * plan.size.x * 0.28, 1.35, front + 0.03), Vector3(plan.size.x * 0.32, 2.1, 0.08), stream._materials.glass, false)
	elif plan.type == "workshop":
		for side: float in [-1.0, 1.0]:
			var x: float = side * plan.size.x * 0.3
			stream._box(building, "ShutterBay", Vector3(x, 1.3, front), Vector3(6.0, 2.6, 0.1), stream._materials.metal, false)
			for row in range(5):
				stream._box(building, "ShutterRib", Vector3(x, 0.3 + row * 0.5, front + 0.1), Vector3(6.0, 0.05, 0.06), stream._materials.industrial_roof, false)
	elif plan.type == "clinic":
		stream._box(building, "MedicalFascia", Vector3(0, 2.75, front + 0.08), Vector3(plan.size.x, 0.6, 0.2), stream._materials.clinic_trim, false)
		stream._box(building, "ClinicCrossVertical", Vector3(-4.5, 2.8, front + 0.22), Vector3(0.25, 0.9, 0.12), stream._materials.paint, false)
		stream._box(building, "ClinicCrossHorizontal", Vector3(-4.5, 2.8, front + 0.22), Vector3(0.9, 0.25, 0.12), stream._materials.paint, false)

static func _prism(stream: Node3D, parent: Node3D, label: String, at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var prism := PrismMesh.new()
	prism.size = size
	return stream._mesh(parent, label, prism, at, material)

static func _hip_mesh(size: Vector2, rise: float) -> ArrayMesh:
	var x: float = size.x * 0.5
	var z: float = size.y * 0.5
	var a := Vector3(-x, 0, -z)
	var b := Vector3(x, 0, -z)
	var c := Vector3(x, 0, z)
	var d := Vector3(-x, 0, z)
	var north := Vector3(0, rise, -z * 0.45)
	var south := Vector3(0, rise, z * 0.45)
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	# Clockwise outer faces. Flat underside closes the visual roof volume.
	for p: Vector3 in [a, b, north, d, south, c, a, south, d, a, north, south, b, south, north, b, c, south, a, c, b, a, d, c]:
		surface.set_uv(Vector2(p.x, p.z) * 0.2)
		surface.add_vertex(p)
	surface.generate_normals()
	return surface.commit()

class SoloDecoration:
	extends Node3D

	var campaign: Node

	func _ready() -> void:
		_update_visibility()

	func _process(_delta: float) -> void:
		_update_visibility()

	func _update_visibility() -> void:
		var net: Variant = campaign.get("network") if is_instance_valid(campaign) else null
		visible = is_instance_valid(net) and campaign.get("authoritative") == true and not net.active
