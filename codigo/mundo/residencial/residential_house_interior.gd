extends RefCounted
## Original interior from the user's accepted plan. All coordinates are local
## to DetailedResidence; one world unit follows the existing metre convention.
## Swing doors preserve their authored open poses; interaction is inspection-local.
const GROUND_Y: float = 0.30
const UPPER_Y: float = 3.22
const WALL_HEIGHT: float = 2.70
const STAIR_RECT := Rect2(4.35, 5.55, 2.70, 4.85)

static func at(x: float, y: float, depth: float) -> Vector3:
	return Vector3(x + 2.0, y, depth - 9.0)

static func material(color: String, roughness: float = 0.86, metal: float = 0.0) -> StandardMaterial3D:
	var result := StandardMaterial3D.new()
	result.albedo_color = Color(color)
	result.roughness = roughness
	result.metallic = metal
	return result

static func group(parent: Node3D, label: String) -> Node3D:
	var result := Node3D.new()
	result.name = label
	parent.add_child(result, label in ["FloorFinish", "LightSwitch", "WallOutlet"])
	return result

static func box(parent: Node3D, label: String, size: Vector3, center: Vector3, surface: Material, solid: bool = true) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = surface
	var visual := MeshInstance3D.new()
	visual.name = label
	visual.mesh = mesh
	visual.position = center
	parent.add_child(visual, label in ["Skirting", "SkirtingCap", "DoorCasing", "DoorCasingHead", "FinishThreshold", "Partition", "InnerPlaster"])
	if solid:
		var body := StaticBody3D.new()
		body.name = "SolidSurface"
		visual.add_child(body)
		var collision := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		collision.shape = shape
		body.add_child(collision)
	return visual

static func build_upper_slab(shell: Node3D, surface: Material) -> Node3D:
	var slab: Node3D = group(shell, "UpperFloorSlab")
	# Exactly partition the original 10.56m square slab outside the new hole.
	var left: float = 0.22
	var right: float = 10.78
	var back: float = 0.22
	var front: float = 10.78
	for bounds: Rect2 in [Rect2(left, back, 4.35-left, front-back), Rect2(7.05, back, right-7.05, front-back), Rect2(4.35, back, 2.70, 5.55-back), Rect2(4.35, 10.40, 2.70, front-10.40)]:
		box(slab, "SlabSegment", Vector3(bounds.size.x, 0.20, bounds.size.y), at(bounds.get_center().x, 3.12, bounds.get_center().y), surface)
	slab.set_meta("stair_opening_local", STAIR_RECT)
	return slab

static func build(house: Node3D, palette: Dictionary = {}) -> Node3D:
	var existing: Node3D = house.get_node_or_null("Interior")
	if existing != null:
		return existing
	var interior: Node3D = group(house, "Interior")
	var ground: Node3D = group(interior, "GroundFloor")
	var upper: Node3D = group(interior, "UpperFloor")
	var garage: Node3D = group(interior, "Garage")
	var walls: StandardMaterial3D = material("e5dfcc")
	var trim: StandardMaterial3D = material("c2ad88")

	var wood: StandardMaterial3D = material("a68762", 0.71)
	var stone: StandardMaterial3D = material("bdb9a5")
	var metal: StandardMaterial3D = material("5f6c69", 0.45, 0.65)
	# Reuse the residential scans for subtle surface relief, without repeating
	# the exterior plank joints in the already modelled interior boards.
	apply_microfinish(walls, palette.get("siding"), 0.13)
	apply_microfinish(wood, palette.get("wood"), 0.24)
	apply_microfinish(stone, palette.get("foundation"), 0.12)
	var bath_tile: StandardMaterial3D = material("aebcba", 0.54)
	var laundry_tile: StandardMaterial3D = material("b5b0a4", 0.72)
	apply_microfinish(bath_tile, palette.get("foundation"), 0.08)
	apply_microfinish(laundry_tile, palette.get("foundation"), 0.12)
	# Room floor finish is separate from structural support/collision.
	floor_finish(ground, GROUND_Y, Rect2(0.24, 0.24, 5.30, 4.0), stone, true)
	floor_finish(ground, GROUND_Y, Rect2(5.66, 0.24, 5.08, 4.0), wood)
	floor_finish(ground, GROUND_Y, Rect2(0.24, 4.36, 4.10, 6.38), wood)
	floor_finish(ground, GROUND_Y, Rect2(4.46, 4.36, 3.48, 6.38), wood)
	floor_finish(ground, GROUND_Y, Rect2(8.06, 4.36, 2.68, 3.0), bath_tile, true)
	floor_finish(ground, GROUND_Y, Rect2(8.06, 7.46, 2.68, 3.28), laundry_tile, true)
	floor_finish(garage, 0.25, Rect2(6.25, 11.25, 6.50, 6.50), material("aaa99b"), true)
	var upper_bath := Rect2(8.06, 4.36, 2.68, 3.0)
	for area: Rect2 in cut_rect(Rect2(0.24, 0.24, 10.50, 10.50), upper_bath):
		floor_finish(upper, UPPER_Y, area, wood, false, true)
	floor_finish(upper, UPPER_Y, upper_bath, bath_tile, true)
	# Inner plaster skins meet original shell surfaces, keeping every original
	# window/door aperture. No artificial new exterior opening except workshop.
	liner(ground, GROUND_Y, walls)
	liner(upper, UPPER_Y, walls, true)
	var garage_lining: Node3D = group(garage, "Envelope")
	panel_wall(garage_lining,at(6.22,0.25,11.235),Vector3.RIGHT,6.56,[Rect2(7.05,0.0,0.90,2.21)],walls,6.22)
	panel_wall(garage_lining,at(6.22,0.25,17.765),Vector3.RIGHT,6.56,[Rect2(7.85,0.0,3.30,2.40)],walls,6.22)
	panel_wall(garage_lining,at(6.235,0.25,11.22),Vector3.BACK,6.56,[],walls,11.22)
	panel_wall(garage_lining,at(12.765,0.25,11.22),Vector3.BACK,6.56,[Rect2(13.85,0.85,1.55,1.20)],walls,11.22)
	# Ceilings are hidden only by the inspection cutaway, never removed.
	var ceilings: Node3D = group(interior,"Ceilings")
	for bounds: Rect2 in cut_rect(Rect2(0.22,0.22,10.56,10.56),STAIR_RECT):
		box(ceilings,"GroundCeiling",Vector3(bounds.size.x,0.02,bounds.size.y),at(bounds.get_center().x,3.01,bounds.get_center().y),walls,false)
	box(ceilings,"UpperCeiling",Vector3(10.56,0.02,10.56),at(5.5,5.93,5.5),walls,false)
	box(ceilings,"GarageCeiling",Vector3(6.56,0.02,6.56),at(9.5,2.96,14.5),walls,false)
	var ground_walls: Node3D = group(ground, "Partitions")
	partition(ground_walls, at(0.22, GROUND_Y, 4.3), Vector3.RIGHT, 10.56, [Vector2(0.73,2.08), Vector2(5.58,7.58)], walls, trim)
	partition(ground_walls, at(5.6, GROUND_Y, 0.22), Vector3.BACK, 4.08, [Vector2(1.48,2.38)], walls, trim)
	partition(ground_walls, at(8, GROUND_Y, 4.3), Vector3.BACK, 6.48, [Vector2(1.9,2.8),Vector2(3.7,4.6)], walls, trim)
	partition(ground_walls, at(8, GROUND_Y, 7.4), Vector3.RIGHT, 2.78, [], walls, trim)
	var upper_walls: Node3D = group(upper, "Partitions")
	partition(upper_walls, at(0.22, UPPER_Y, 4.3), Vector3.RIGHT, 4.18, [], walls, trim)
	partition(upper_walls, at(4.4, UPPER_Y, 0.22), Vector3.BACK, 10.56, [Vector2(2.18,3.08),Vector2(4.38,5.28)], walls, trim)
	partition(upper_walls, at(6.1, UPPER_Y, 0.22), Vector3.BACK, 4.08, [Vector2(2.18,3.08)], walls, trim)
	partition(upper_walls, at(6.1, UPPER_Y, 4.3), Vector3.RIGHT, 4.68, [], walls, trim)
	partition(upper_walls, at(8, UPPER_Y, 4.3), Vector3.BACK, 6.48, [Vector2(1.9,2.8),Vector2(5.5,6.4)], walls, trim)
	partition(upper_walls, at(8, UPPER_Y, 7.4), Vector3.RIGHT, 2.78, [], walls, trim)
	# Authored electrical fittings stay on solid wall faces, not on apertures.
	# These are visible fittings only; electrical gameplay belongs to a later system.
	electrical_fittings(ground, upper, garage)
	# Match the plan's outward leaves into rooms; never cross corridor widths.
	for row: Array in [[ground,GROUND_Y,5.6,1.7,1.0], [ground,GROUND_Y,8.0,6.2,1.0], [ground,GROUND_Y,8.0,8.0,1.0], [upper,UPPER_Y,4.4,2.4,-1.0], [upper,UPPER_Y,6.1,2.4,1.0], [upper,UPPER_Y,4.4,4.6,-1.0], [upper,UPPER_Y,8.0,6.2,1.0], [upper,UPPER_Y,8.0,9.8,1.0]]:
		open_door(row[0], at(float(row[2]), float(row[1]), float(row[3])), float(row[4]), trim, metal)
	# Door at the real shared boundary, opening into the garage.
	frame(garage, at(7.05, 0.30, 11), Vector3.RIGHT, 0.90, trim, false)
	build_door(garage, at(7.05, 0.30, 11), 0.0, -PI * 0.5, trim, metal)
	# The two floor levels differ by 5cm in the accepted shell.
	box(garage, "SharedThreshold", Vector3(0.90,0.05,0.35), at(7.5,0.275,11.04), stone)
	var stairs: Node3D = group(interior, "Stairs")
	stair_flight(stairs, 4.48, 5.48, 5.75, 9.2, GROUND_Y, 1.76, wood)
	stair_flight(stairs, 5.88, 6.92, 9.2, 5.75, 1.76, UPPER_Y, wood)
	box(stairs, "TurnLanding", Vector3(2.44,1.46,1.05), at(5.70,1.03,9.725), wood)
	box(stairs, "UpperExitLanding", Vector3(1.04,0.20,0.30), at(6.40,3.12,5.60), wood)
	# Railings run beside both flights and along the upper opening, except exits.
	rail(stairs, at(4.42,GROUND_Y+0.95,5.75), at(4.42,1.76+0.95,9.2), metal, trim)
	rail(stairs, at(5.65,GROUND_Y+0.95,5.75), at(5.65,1.76+0.95,9.2), metal, trim)
	rail(stairs, at(5.74,UPPER_Y+0.95,5.75), at(5.74,1.76+0.95,9.2), metal, trim)
	rail(stairs, at(6.98,UPPER_Y+0.95,5.75), at(6.98,1.76+0.95,9.2), metal, trim)
	rail(stairs, at(4.42,2.71,10.28), at(6.98,2.71,10.28), metal, trim)
	# Guard all exposed upper slab edges, leaving only the ascending flight exit.
	# Set posts on the slab rather than over the void; the lower landing keeps
	# its separate rail at its own elevation.
	var upper_guard: Node3D = group(upper, "StairwellGuard")
	guard_span(upper_guard, at(7.08,UPPER_Y+0.95,5.65), at(7.08,UPPER_Y+0.95,10.43), metal, trim)
	guard_span(upper_guard, at(4.42,UPPER_Y+0.95,5.52), at(5.74,UPPER_Y+0.95,5.52), metal, trim)
	guard_span(upper_guard, at(4.42,UPPER_Y+0.95,10.43), at(7.08,UPPER_Y+0.95,10.43), metal, trim)
	interior.set_meta("plan", "residential-interior-plan-01/proposal-v3.json")
	interior.set_meta("stair_collision", "Convex inclined support under authored treads; capsule traversal tested separately")
	return interior

static func electrical_fittings(ground: Node3D, upper: Node3D, garage: Node3D) -> void:
	var ivory: StandardMaterial3D = material("dfdace", 0.57)
	var inset: StandardMaterial3D = material("ada99e", 0.72)
	var dark: StandardMaterial3D = material("494b47", 0.85)
	var ground_fittings: Node3D = group(ground, "ElectricalFittings")
	var upper_fittings: Node3D = group(upper, "ElectricalFittings")
	var garage_fittings: Node3D = group(garage, "ElectricalFittings")
	for row: Array in [
		[ground_fittings, at(2.55, GROUND_Y+1.10,4.36), Vector3.BACK],
		[ground_fittings, at(5.53, GROUND_Y+1.10,4.36), Vector3.BACK],
		[ground_fittings, at(7.94, GROUND_Y+1.10,5.94), Vector3.LEFT],
		[ground_fittings, at(7.94, GROUND_Y+1.10,7.76), Vector3.LEFT],
		[upper_fittings, at(4.46, UPPER_Y+1.10,3.56), Vector3.RIGHT],
		[upper_fittings, at(6.04, UPPER_Y+1.10,3.56), Vector3.LEFT],
		[upper_fittings, at(4.46, UPPER_Y+1.10,4.42), Vector3.RIGHT],
		[upper_fittings, at(7.94, UPPER_Y+1.10,5.94), Vector3.LEFT],
		[upper_fittings, at(7.94, UPPER_Y+1.10,9.57), Vector3.LEFT],
		[garage_fittings, at(6.25,0.25+1.10,12.30), Vector3.RIGHT],
	]:
		wall_fitting(row[0], row[1], row[2], true, ivory, inset, dark)
	for row: Array in [
		[ground_fittings, at(3.20,GROUND_Y+0.32,4.36),Vector3.BACK],
		[ground_fittings, at(5.66,GROUND_Y+0.32,3.46),Vector3.RIGHT],
		[ground_fittings, at(8.06,GROUND_Y+0.32,9.05),Vector3.RIGHT],
		[upper_fittings, at(4.34,UPPER_Y+0.32,3.72),Vector3.LEFT],
		[upper_fittings, at(6.16,UPPER_Y+0.32,3.73),Vector3.RIGHT],
		[upper_fittings, at(4.34,UPPER_Y+0.32,9.30),Vector3.LEFT],
		[garage_fittings, at(12.75,0.25+1.10,13.0),Vector3.LEFT],
	]:
		wall_fitting(row[0], row[1], row[2], false, ivory, inset, dark)

static func wall_fitting(parent: Node3D, origin: Vector3, normal: Vector3, switch: bool, surface: Material, inset: Material, dark: Material) -> void:
	var fixture: Node3D = group(parent, "LightSwitch" if switch else "WallOutlet")
	fixture.position = origin
	fixture.basis = Basis(Vector3.UP, atan2(normal.x, normal.z))
	box(fixture, "Backplate", Vector3(0.080,0.115,0.009), Vector3(0,0,0.0045), surface, false)
	if switch:
		box(fixture, "Rocker", Vector3(0.044,0.061,0.009), Vector3(0,0,0.013), inset, false)
	else:
		box(fixture, "SocketInset", Vector3(0.055,0.050,0.004), Vector3(0,0,0.010), inset, false)
		for x: float in [-0.014,0.014]:
			box(fixture, "SocketContact", Vector3(0.007,0.017,0.001), Vector3(x,0.006,0.0125), dark, false)
		box(fixture, "SocketGround", Vector3(0.007,0.007,0.001), Vector3(0,-0.012,0.0125), dark, false)

static func apply_microfinish(target: StandardMaterial3D, source: Material, relief: float) -> void:
	if source is StandardMaterial3D and source.normal_texture != null:
		target.normal_enabled = true
		target.normal_texture = source.normal_texture
		target.normal_scale = relief
		target.uv1_triplanar = true
		target.uv1_world_triplanar = true
		target.uv1_scale = Vector3.ONE * 1.8
		target.roughness_texture = source.roughness_texture
		target.roughness_texture_channel = source.roughness_texture_channel

static func floor_finish(parent: Node3D, y: float, area: Rect2, surface: Material, tiles: bool = false, clip_stair: bool = false) -> void:
	var floors: Node3D = group(parent, "FloorFinish")
	floors.set_meta("area", area)
	floors.set_meta("tiles", tiles)
	var finishes: Array[Material] = [surface]
	if surface is StandardMaterial3D:
		for shade: float in [0.94, 0.97, 1.03, 1.06]:
			var variant: StandardMaterial3D = surface.duplicate()
			variant.albedo_color = surface.albedo_color * Color(shade, shade, shade, 1)
			variant.roughness = clampf(surface.roughness + (1.0 - shade) * 0.6, 0.0, 1.0)
			finishes.append(variant)
	var step_x: float = 0.58 if tiles else 0.18
	var step_z: float = 0.58 if tiles else 2.1
	var x: float = area.position.x
	var row: int = 0
	while x < area.end.x - 0.001:
		var z: float = area.position.y
		var first: bool = true
		while z < area.end.y - 0.001:
			var end_z: float = minf(z + (step_z * 0.5 if first and row % 2 == 1 else step_z), area.end.y)
			var end_x: float = minf(x+step_x, area.end.x)
			var rect := Rect2(x,z,end_x-x,end_z-z)
			var pieces: Array[Rect2] = [rect]
			if clip_stair and rect.intersects(STAIR_RECT):
				pieces = cut_rect(rect, STAIR_RECT)
			for piece in pieces:
				if piece.size.x>0.006 and piece.size.y>0.006:
					var index: int = posmod(roundi(piece.position.x * 100) * 37 + roundi(piece.position.y * 100) * 19, finishes.size())
					box(floors,"FloorBoard",Vector3(piece.size.x-0.004,0.012,piece.size.y-0.004),at(piece.get_center().x,y+0.007,piece.get_center().y),finishes[index],false)
			z=end_z
			first=false
		x=minf(x+step_x,area.end.x)
		row+=1

static func cut_rect(rect: Rect2, hole: Rect2) -> Array[Rect2]:
	var hit: Rect2 = rect.intersection(hole)
	var pieces: Array[Rect2] = []
	if hit.size.x<=0.0 or hit.size.y<=0.0:
		return [rect]
	if hit.position.x>rect.position.x:pieces.append(Rect2(rect.position,Vector2(hit.position.x-rect.position.x,rect.size.y)))
	if hit.end.x<rect.end.x:pieces.append(Rect2(hit.end.x,rect.position.y,rect.end.x-hit.end.x,rect.size.y))
	if hit.position.y>rect.position.y:pieces.append(Rect2(hit.position.x,rect.position.y,hit.size.x,hit.position.y-rect.position.y))
	if hit.end.y<rect.end.y:pieces.append(Rect2(hit.position.x,hit.end.y,hit.size.x,rect.end.y-hit.end.y))
	return pieces

static func partition(parent: Node3D, start: Vector3, axis: Vector3, length: float, doors: Array[Vector2], surface: Material, trim: Material) -> void:
	var cuts: Array[float] = [0.0,length]
	for opening in doors:
		cuts.append(opening.x)
		cuts.append(opening.y)
	cuts.sort()
	for i in range(cuts.size()-1):
		var a: float = cuts[i]
		var b: float = cuts[i+1]
		var in_door: bool = false
		for opening in doors:
			if (a+b)*0.5>opening.x and (a+b)*0.5<opening.y:in_door=true
		var h: float = WALL_HEIGHT-2.16 if in_door else WALL_HEIGHT
		var bottom: float = 2.16 if in_door else 0.015
		var size := Vector3(b-a,h,0.12) if absf(axis.x)>0.5 else Vector3(0.12,h,b-a)
		box(parent,"Partition",size,start+axis*(a+b)*0.5+Vector3.UP*(bottom+h*0.5),surface)
		if not in_door:
			skirting(parent, start + axis * (a+b)*0.5, axis, b-a, 0.12, trim)
	for opening in doors:
		frame(parent,start+axis*opening.x,axis,opening.y-opening.x,trim)

static func skirting(parent: Node3D, center: Vector3, axis: Vector3, length: float, depth: float, surface: Material) -> void:
	var base_size := Vector3(length,0.09,depth+0.025) if absf(axis.x)>0.5 else Vector3(depth+0.025,0.09,length)
	var cap_size := Vector3(length,0.018,depth+0.035) if absf(axis.x)>0.5 else Vector3(depth+0.035,0.018,length)
	box(parent,"Skirting",base_size,center+Vector3.UP*0.058,surface,false)
	box(parent,"SkirtingCap",cap_size,center+Vector3.UP*0.112,surface,false)

static func frame(parent: Node3D, origin: Vector3, axis: Vector3, width: float, surface: Material, add_threshold: bool = true) -> void:
	for side: float in [-0.035,width+0.035]:
		var size := Vector3(0.06,2.18,0.16) if absf(axis.x)>0.5 else Vector3(0.16,2.18,0.06)
		box(parent,"DoorJamb",size,origin+axis*side+Vector3.UP*1.10,surface,false)
	var size := Vector3(width+0.13,0.07,0.16) if absf(axis.x)>0.5 else Vector3(0.16,0.07,width+0.13)
	box(parent,"DoorHeader",size,origin+axis*width*0.5+Vector3.UP*2.17,surface,false)
	var normal: Vector3 = axis.cross(Vector3.UP)
	# Casing overlaps the wall face, never the clear opening.
	for face: float in [-1.0, 1.0]:
		for edge: float in [-0.045,width+0.045]:
			var casing := Vector3(0.085,2.20,0.025) if absf(axis.x)>0.5 else Vector3(0.025,2.20,0.085)
			box(parent,"DoorCasing",casing,origin+axis*edge+normal*face*0.082+Vector3.UP*1.10,surface,false)
		var lintel := Vector3(width+0.175,0.085,0.025) if absf(axis.x)>0.5 else Vector3(0.025,0.085,width+0.175)
		box(parent,"DoorCasingHead",lintel,origin+axis*width*0.5+normal*face*0.082+Vector3.UP*2.20,surface,false)
	if add_threshold:
		var threshold := Vector3(width,0.008,0.15) if absf(axis.x)>0.5 else Vector3(0.15,0.008,width)
		box(parent,"FinishThreshold",threshold,origin+axis*width*0.5+Vector3.UP*0.012,surface,false)

static func open_door(parent: Node3D, origin: Vector3, direction: float, surface: Material, metal: Material) -> void:
	build_door(parent, origin, -PI * 0.5, 0.0 if direction > 0.0 else -PI, surface, metal)

static func build_door(parent: Node3D, origin: Vector3, closed: float, opened: float, surface: Material, metal: Material) -> void:
	var door = preload("res://codigo/mundo/residencial/residential_room_door.gd").new()
	door.name = "SwingDoor"
	door.configure(closed, opened)
	door.position = origin
	parent.add_child(door, true)
	door.add_to_group("residential_swing_doors")
	box(door, "DoorLeaf", Vector3(0.85, 2.04, 0.035), Vector3(0.425, 1.05, 0), surface, false)
	var collision := CollisionShape3D.new()
	var leaf_shape := BoxShape3D.new()
	leaf_shape.size = Vector3(0.85, 2.04, 0.035)
	collision.shape = leaf_shape
	collision.position = Vector3(0.425, 1.05, 0)
	door.add_child(collision)
	box(door, "DoorPanel", Vector3(0.65, 1.46, 0.045), Vector3(0.425, 1.13, 0), surface, false)
	# A shared spindle rotates both handles; their backplates remain fixed.
	var spindle: Node3D = group(door, "LeverSpindle")
	spindle.position = Vector3(0.75, 1.0, 0)
	door.lever = spindle
	for side: float in [-1.0, 1.0]:
		box(door, "HandleBackplate", Vector3(0.065, 0.16, 0.012), Vector3(0.75, 1.0, side * 0.024), metal, false)
		box(spindle, "HandleStem", Vector3(0.03, 0.03, 0.045), Vector3(0, 0, side * 0.045), metal, false)
		box(spindle, "DoorLever", Vector3(0.12, 0.028, 0.028), Vector3(-0.045, 0, side * 0.065), metal, false)
	for y: float in [0.25, 1.05, 1.82]:
		box(door, "Hinge", Vector3(0.035, 0.12, 0.05), Vector3(0, y, 0), metal, false)

static func liner(parent: Node3D, floor_y: float, surface: Material, upper: bool = false) -> void:
	var lining: Node3D = group(parent,"Envelope")

	var front: Array[Rect2] = []
	if upper:
		for x: float in [2.2,5.5,8.8]:front.append(Rect2(x-0.68,0.58,1.36,1.72))
	else:
		front=[Rect2(2.38,0.0,1.24,2.35),Rect2(0.55,0.85,1.05,1.60),Rect2(4.30,0.85,1.05,1.60),Rect2(7.05,0.0,0.90,2.16)]
	panel_wall(lining,at(0.22,floor_y,10.765),Vector3.RIGHT,10.56,front,surface,0.22)
	var back: Array[Rect2] = []
	for x: float in [2.5,8.5]:back.append(Rect2(x-0.68,0.58 if upper else 0.90,1.36,1.72))
	panel_wall(lining,at(0.22,floor_y,0.235),Vector3.RIGHT,10.56,back,surface,0.22)
	var left: Array[Rect2] = []
	for z: float in [3.0,8.0]:left.append(Rect2(z-0.66,0.58 if upper else 0.90,1.32,1.72))
	panel_wall(lining,at(0.235,floor_y,0.22),Vector3.BACK,10.56,left,surface,0.22)
	var right: Array[Rect2] = []
	for z: float in [2.4,6.6]:right.append(Rect2(z-0.66,0.58 if upper else 0.90,1.32,1.72))
	panel_wall(lining,at(10.765,floor_y,0.22),Vector3.BACK,10.56,right,surface,0.22)

static func panel_wall(parent: Node3D, origin: Vector3, axis: Vector3, length: float, holes: Array[Rect2], surface: Material, offset: float) -> void:
	var window_trim: StandardMaterial3D = material("ded9ca",0.70)
	var base_trim: StandardMaterial3D = material("c2ad88",0.79)
	for hole: Rect2 in holes:
		if hole.position.y<=0.001:
			continue
		var center: Vector3 = origin+axis*(hole.get_center().x-offset)+Vector3.UP*hole.get_center().y
		var upright := Vector3(0.045,hole.size.y+0.08,0.045)
		var crossbar := Vector3(hole.size.x+0.10,0.045,0.075) if absf(axis.x)>0.5 else Vector3(0.075,0.045,hole.size.x+0.10)
		for direction: float in [-1.0,1.0]:
			box(parent,"InnerWindowJamb",upright,center+axis*direction*(hole.size.x*0.5+0.02),window_trim,false)
			box(parent,"InnerWindowSill",crossbar,center+Vector3.UP*direction*(hole.size.y*0.5+0.02),window_trim,false)
		box(parent,"InnerWindowMullion",Vector3(0.028,hole.size.y,0.028),center,window_trim,false)
		var middle := Vector3(hole.size.x,0.028,0.028) if absf(axis.x)>0.5 else Vector3(0.028,0.028,hole.size.x)
		box(parent,"InnerWindowTransom",middle,center,window_trim,false)
	var cuts: Array[float] = [0.0,length]
	for hole in holes:
		cuts.append(clampf(hole.position.x-offset,0,length))
		cuts.append(clampf(hole.end.x-offset,0,length))
	cuts.sort()
	for index in range(cuts.size()-1):
		var a: float = cuts[index]
		var b: float = cuts[index+1]
		if b-a<0.001:continue
		var intervals: Array[Vector2] = [Vector2(0.015,WALL_HEIGHT)]
		for hole in holes:
			if (a+b)*0.5+offset>hole.position.x and (a+b)*0.5+offset<hole.end.x:
				var keep: Array[Vector2] = []
				for interval in intervals:
					if hole.position.y>interval.x:keep.append(Vector2(interval.x,minf(interval.y,hole.position.y)))
					if hole.end.y<interval.y:keep.append(Vector2(maxf(interval.x,hole.end.y),interval.y))
				intervals=keep
		for interval in intervals:
			if interval.y-interval.x<0.001:continue
			if interval.x <= 0.016 and interval.y > 0.13:
				skirting(parent, origin+axis*(a+b)*0.5, axis, b-a, 0.025, base_trim)
			var size := Vector3(b-a,interval.y-interval.x,0.025) if absf(axis.x)>0.5 else Vector3(0.025,interval.y-interval.x,b-a)
			box(parent,"InnerPlaster",size,origin+axis*(a+b)*0.5+Vector3.UP*(interval.x+interval.y)*0.5,surface,false)

static func stair_flight(parent: Node3D, x0: float, x1: float, d0: float, d1: float, y0: float, y1: float, surface: Material) -> void:
	var flight: Node3D = group(parent,"Flight")
	var count: int = 9
	var going: float = absf(d1-d0)/float(count)
	var sign_depth: float = signf(d1-d0)
	for i in range(count):
		var h: float = lerpf(y0,y1,float(i+1)/float(count))
		box(flight,"TimberTread",Vector3(x1-x0,0.055,going+0.025),at((x0+x1)*0.5,h-0.0275,d0+sign_depth*going*(float(i)+0.5)),surface,false)
		box(flight,"Riser",Vector3(x1-x0,(y1-y0)/float(count),0.025),at((x0+x1)*0.5,h-(y1-y0)/float(count)*0.5,d0+sign_depth*going*float(i)),surface,false)
	# A visible closed inclined support has exactly the same convex collider.
	# Tread noses do not create invisible snagging collision on capsule motion.
	var depth_low: float = minf(d0,d1)
	var depth_high: float = maxf(d0,d1)
	var left_height: float = y0 if d0<d1 else y1
	var right_height: float = y1 if d0<d1 else y0
	var points := PackedVector3Array([at(x0,y0-0.12,depth_low),at(x1,y0-0.12,depth_low),at(x0,y0-0.12,depth_high),at(x1,y0-0.12,depth_high),at(x0,left_height,depth_low),at(x1,left_height,depth_low),at(x0,right_height,depth_high),at(x1,right_height,depth_high)])
	var shape := ConvexPolygonShape3D.new()
	shape.points=points
	var visual := MeshInstance3D.new()
	visual.name="InclinedStairSupport"
	visual.mesh=solid_support_mesh(points)
	visual.material_override=surface
	flight.add_child(visual)
	var body := StaticBody3D.new()
	body.name="InclinedSupportCollision"
	visual.add_child(body)
	var collision := CollisionShape3D.new()
	collision.shape=shape
	body.add_child(collision)

static func solid_support_mesh(points: PackedVector3Array) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var center := Vector3.ZERO
	for point in points:center+=point
	center/=float(points.size())
	for face: Array in [[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]:
		var corners: Array[Vector3] = [points[face[0]],points[face[1]],points[face[2]],points[face[3]]]
		var normal: Vector3 = (corners[1]-corners[0]).cross(corners[2]-corners[0]).normalized()
		if normal.dot((corners[0]+corners[2])*0.5-center)<0.0:
			corners=[corners[0],corners[3],corners[2],corners[1]]
			normal=-normal
		var u: Vector3 = (corners[1]-corners[0]).normalized()
		var v: Vector3 = normal.cross(u).normalized()
		for index: int in [0,2,1,0,3,2]:
			var point: Vector3 = corners[index]
			tool.set_normal(normal)
			tool.set_uv(Vector2(point.dot(u),point.dot(v)))
			tool.add_vertex(point)
	tool.generate_tangents()
	return tool.commit()

# The upper guards are horizontal. A visible continuous metal crossbar
# prevents the short gameplay capsule from passing between the posts.
static func guard_span(parent: Node3D, a: Vector3, b: Vector3, metal: Material, timber: Material) -> void:
	rail(parent, a, b, metal, timber)
	var span: Vector3 = (b - a).abs()
	box(parent, "GuardCrossbar", Vector3(maxf(span.x, 0.035), 0.055, maxf(span.z, 0.035)), (a + b) * 0.5 - Vector3.UP * 0.50, metal)

static func rail(parent: Node3D, a: Vector3, b: Vector3, metal: Material, timber: Material) -> void:
	var length: float = a.distance_to(b)
	var count: int = maxi(2,int(ceil(length/0.55)))
	for i in range(count+1):
		var center: Vector3 = a.lerp(b,float(i)/float(count))
		box(parent,"RailPost",Vector3(0.035,0.92,0.035),center-Vector3.UP*0.46,metal)
	var visual: MeshInstance3D = box(parent,"Handrail",Vector3(0.075,length,0.075),(a+b)*0.5,timber)
	var direction: Vector3 = (b-a).normalized()
	var axis: Vector3 = Vector3.UP.cross(direction)
	if axis.length_squared()>0.00000001:
		visual.quaternion=Quaternion(axis.normalized(),atan2(axis.length(),Vector3.UP.dot(direction)))
	elif direction.y<0:
		visual.quaternion=Quaternion(Vector3.RIGHT,PI)
