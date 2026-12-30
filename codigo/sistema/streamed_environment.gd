extends Node3D
## Render/physics residency only. Loot, actors and campaign state belong to the world.
## Nine 128m chunks per focus; human and NPC residency have independent bounds.
## Keep this node at the world origin; all layout coordinates are world metres.

const MAX_SURVIVORS: int = 8
const RADIUS: int = 1
const MAX_CHUNKS: int = 72
const MAX_ALLIES: int = 32 # Matches the persistent NPC validation bound, not party balance.
const MAX_SHARED_CHUNKS: int = (MAX_SURVIVORS + MAX_ALLIES) * 9
# Only CPU terrain samples are prepared outside the active 3x3 residency.
const TERRAIN_PREFETCH_LIMIT: int = 32
const TERRAIN_PREFETCH_BUDGET_US: int = 2000
const ARCHITECTURE = preload("res://codigo/mundo/building_architecture.gd")
const GrassField = preload("res://codigo/mundo/vegetacao/grass_contact_field.gd")
const ShrubModel = preload("res://codigo/mundo/vegetacao/campaign_shrub_model.gd")
const LandmarkManifest = preload("res://codigo/mundo/landmark_manifest.gd")
const StreamedMaterials = preload("res://codigo/mundo/streamed_materials.gd")
const DadosPassarela = preload("res://dados/mundo/passarela_metalica.gd")

const FloodGrid = preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
const FloodAdapter = preload("res://cenas/prototipos/agua/campaign_flood_stream_adapter.gd")
const FloodCheckpoint = preload("res://cenas/prototipos/agua/campaign_flood_checkpoint.gd")
var flood_grid: RefCounted
var flood_renderer: Node3D
var flood_weather_enabled := false

var rainfall := preload("res://codigo/apresentacao/campaign_rain.gd").new()
var water_fx := preload("res://codigo/apresentacao/water_response.gd").new()

func _init() -> void:
	add_child(water_fx)
	add_child(rainfall)

func set_rain(amount: float, at: Vector3, delta: float) -> void:
	StreamedMaterials.set_wetness(_materials, amount)
	rainfall.advance(amount, at, delta, building_nodes)

var layout: RefCounted
var focus: Vector3 = Vector3.ZERO
var chunks: Dictionary = {}
var building_nodes: Dictionary = {}
var world_labels_by_chunk: Dictionary = {}
var _materials: Dictionary = {}
var _seed: int = -1
var _source: int = -1
var _generation: int = -1
var _focus_chunks: Array = []
var _terrain_prefetch: Dictionary = {}
var _terrain_queue: Array[Vector2i] = []
var terrain_prefetch_hits: int = 0
var terrain_prefetch_rows: int = 0
var terrain_prefetch_last_us: int = 0
# Only non-colliding plants in distant incoming chunks may lag residency.
var _plant_jobs: Dictionary = {}
var _tree_meshes: Dictionary = {}
var grass_fields: Dictionary = {}
var grass_contact_samples: Array[Dictionary] = []
var shrub_fields: Dictionary = {}
var _shrub_model = ShrubModel.new()
var _shrub_clock: float = 0.0
var _ford_rocks: Dictionary = {}
var _ford_horizon: MeshInstance3D
var _landmark_scenes: Dictionary = {}
var _pending_landmark_paths: Dictionary = {}

## Explicit opt-in for a bounded land-only hydraulic experiment.
## Existing campaign water, saves and networking remain untouched.
func enable_local_flood(at: Vector2, dimensions: Vector2i) -> bool:
	if layout == null or not at.is_finite() or dimensions.x <= 0 or dimensions.y <= 0 or dimensions.x > 16384 or dimensions.y > 16384 or dimensions.x * dimensions.y > 16384:
		return false
	if not at.is_equal_approx((at / FloodGrid.DX).round() * FloodGrid.DX):
		return false
	var area := Rect2(at, Vector2(dimensions) * FloodGrid.DX)
	if not layout.bounds.encloses(area):
		return false
	for body: Dictionary in layout.water:
		if body.rect.intersects(area):
			return false
	install_flood_checkpoint({"grid":FloodGrid.new(layout, at, dimensions),"weather":false})
	return true

func export_flood_checkpoint() -> Dictionary:
	return FloodCheckpoint.encode(flood_grid,flood_weather_enabled) if flood_grid!=null else {}

# Only install a candidate already validated against the replacement layout.
func install_flood_checkpoint(candidate: Dictionary) -> void:
	disable_local_flood()
	if candidate.is_empty(): return
	flood_grid=candidate.grid
	flood_weather_enabled=candidate.weather
	flood_renderer = FloodAdapter.new()
	add_child(flood_renderer)
	flood_renderer.setup(flood_grid)
	flood_renderer.sync(chunks)

func disable_local_flood() -> void:
	flood_weather_enabled = false
	if is_instance_valid(flood_renderer):
		flood_renderer.free()
	flood_renderer = null
	flood_grid = null

func advance_local_flood(delta: float) -> void:
	if flood_grid == null or not is_finite(delta) or delta <= 0.0:
		return
	flood_grid.advance(delta)
	flood_renderer.refresh_field()

# Explicit opt-in. Rainfall is mm/hour of simulated elapsed seconds.
func configure_local_flood_weather(mm_per_hour: float) -> bool:
	if flood_grid == null or not flood_grid.set_rainfall(mm_per_hour):
		return false
	flood_weather_enabled = true
	return true

# Optional local storm schedule consumed by the existing solo campaign physics tick.
func start_local_storm(peak_mm_h: float,duration: float,wind_m_s: Vector2) -> bool:
	if flood_grid==null or not is_finite(peak_mm_h) or peak_mm_h<0.0 or peak_mm_h>FloodGrid.MAX_RAIN_MM_H or not is_finite(duration) or duration<10.0 or duration>86400.0 or not wind_m_s.is_finite() or wind_m_s.length()>20.0:
		return false
	if not flood_grid.enable_soil_weather() or not flood_grid.start_storm(peak_mm_h,duration,wind_m_s):
		return false
	flood_grid.enable_canopy_weather()
	flood_weather_enabled=true
	return true

func configure_flood_reflections(active: bool,sun: DirectionalLight3D=null) -> bool:
	if not is_instance_valid(flood_renderer): return false
	flood_renderer.set_automatic_planar(active,sun)
	return true

func set_flood_sky_lights(sun: DirectionalLight3D,moon: DirectionalLight3D) -> void:
	if is_instance_valid(flood_renderer):
		flood_renderer.sky_sun=sun
		flood_renderer.sky_moon=moon

func set_flood_reflection_actors(actors: Array) -> void:
	if is_instance_valid(flood_renderer) and flood_renderer.automatic_planar:
		flood_renderer.set_reflection_actors(actors)

func enable_flood_contacts() -> bool:
	if flood_grid==null:
		return false
	flood_grid.contact_enabled=true
	return true

func flood_mobility(foot: Vector3) -> float:
	return flood_grid.contact_speed(foot) if flood_grid!=null else 1.0

func advance_local_flood_weather(dt: float) -> int:
	if flood_grid == null or not flood_weather_enabled:
		return 0
	var steps: int = flood_grid.advance_weather(dt)
	if steps > 0 and not flood_renderer.chunks.is_empty():
		flood_renderer.refresh_field()
	return steps

func _exit_tree() -> void:
	# Godot keeps a reference for each request until load_threaded_get consumes it.
	for model: String in _pending_landmark_paths.values():
		ResourceLoader.load_threaded_get(model)
	_pending_landmark_paths.clear()

func refresh(position: Vector3, force: bool = false) -> void:
	var positions: Array[Vector3] = [position]
	refresh_many(positions, force)

func refresh_many(positions: Array[Vector3], force: bool = false) -> void:
	if positions.size() > MAX_SURVIVORS:
		push_error("StreamedEnvironment supports at most eight survivor positions")
		return
	_refresh_positions(positions, force)

func refresh_with_allies(survivors: Array[Vector3], allies: Array[Vector3], force: bool = false) -> void:
	if survivors.size() > MAX_SURVIVORS or allies.size() > MAX_ALLIES:
		push_error("StreamedEnvironment interest exceeds human/NPC residency bounds")
		return
	var positions: Array[Vector3] = survivors.duplicate()
	positions.append_array(allies)
	_refresh_positions(positions, force)

func _refresh_positions(positions: Array[Vector3], force: bool) -> void:
	if layout == null:
		push_error("StreamedEnvironment requires a generated layout before refresh")
		return
	if _materials.is_empty():
		_materials = StreamedMaterials.create()
	if flood_grid != null and flood_grid.layout != layout:
		disable_local_flood()
	force = force or _seed != int(layout.seed_value) or _source != layout.get_instance_id() or _generation != int(layout.generation_version)
	_seed = int(layout.seed_value)
	_source = layout.get_instance_id()
	_generation = int(layout.generation_version)
	if force:
		_terrain_prefetch.clear()
		_plant_jobs.clear()
		_terrain_queue.clear()
		terrain_prefetch_hits = 0
		terrain_prefetch_rows = 0
		terrain_prefetch_last_us = 0
	if not positions.is_empty():
		focus = positions[0]
		_update_ford_horizon(force)
	var centers: Dictionary = {}
	for at: Vector3 in positions:
		var p: Vector2 = Vector2(at.x, at.z)
		if not p.is_finite() or not layout.bounds.has_point(p):
			push_error("Cannot stream a survivor outside campaign bounds: %s" % at)
			continue
		centers[layout.chunk_key(p)] = true
	if not force and not _plant_jobs.is_empty():
		for key: Vector2i in _plant_jobs.keys():
			if not _distant(key, positions):
				_finish_plants(key)
	# Both collections contain unique chunks, so order does not affect residency.
	if not force and centers.size() == _focus_chunks.size() and centers.has_all(_focus_chunks):
		# Position and floor can change inside the same chunk.
		_update_cutaways()
		return
	var focus_chunks: Array = centers.keys()
	focus_chunks.sort()
	var walking := (not force and _focus_chunks.size() == 1 and focus_chunks.size() == 1
			and Vector2i(focus_chunks[0]).distance_squared_to(_focus_chunks[0]) <= 2)
	_focus_chunks = focus_chunks
	rainfall.invalidate()
	_prefetch_landmarks(centers)
	var wanted: Dictionary = {}
	for center: Vector2i in focus_chunks:
		for x in range(center.x - RADIUS, center.x + RADIUS + 1):
			for z in range(center.y - RADIUS, center.y + RADIUS + 1):
				var key: Vector2i = Vector2i(x, z)
				if layout.bounds.has_point(Vector2(key) * layout.CHUNK + Vector2.ONE):
					wanted[key] = true
	# Free before building replacements: no one-frame accumulation of stale colliders/nodes.
	for key: Vector2i in chunks.keys():
		if force or not wanted.has(key):
			_plant_jobs.erase(key)
			world_labels_by_chunk.erase(key)
			chunks[key].free()
			chunks.erase(key)
			grass_fields.erase(key)
			shrub_fields.erase(key)
	# free() invalidates child buildings immediately. Prune once before IDs can be reused,
	# even when the current layout differs from the one that created the chunks.
	for id: String in building_nodes.keys():
		if not is_instance_valid(building_nodes[id]):
			building_nodes.erase(id)
	for key: Vector2i in wanted:
		if not walking and _plant_jobs.has(key):
			_finish_plants(key)
		if not chunks.has(key):
			if walking and _distant(key, positions):
				_plant_jobs[key] = {}
			_build_chunk(key)
	if is_instance_valid(flood_renderer):
		flood_renderer.sync(chunks)
	_schedule_terrain_prefetch(positions, centers, wanted)
	_update_cutaways()

func _schedule_terrain_prefetch(positions: Array[Vector3], centers: Dictionary, wanted: Dictionary) -> void:
	# Project and validate each focus once, outside the candidate loop.
	var valid_points: Array[Vector2] = []
	for at: Vector3 in positions:
		var point := Vector2(at.x, at.z)
		if point.is_finite() and layout.bounds.has_point(point):
			valid_points.append(point)
	var candidates: Dictionary = {}
	for center: Vector2i in centers:
		for x in range(center.x - RADIUS - 1, center.x + RADIUS + 2):
			for z in range(center.y - RADIUS - 1, center.y + RADIUS + 2):
				var key := Vector2i(x, z)
				if wanted.has(key) or candidates.has(key):
					continue
				if not layout.bounds.has_point(Vector2(key) * layout.CHUNK + Vector2.ONE):
					continue
				var rect := Rect2(Vector2(key) * layout.CHUNK, Vector2.ONE * layout.CHUNK)
				var distance: float = INF
				for p: Vector2 in valid_points:
					distance = minf(distance, p.distance_squared_to(p.clamp(rect.position, rect.end)))
				candidates[key] = distance
	var ordered: Array = candidates.keys()
	ordered.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		if candidates[a] != candidates[b]:
			return candidates[a] < candidates[b]
		return a < b)
	ordered.resize(mini(ordered.size(), TERRAIN_PREFETCH_LIMIT))
	var selected: Dictionary = {}
	for key: Vector2i in ordered:
		selected[key] = true
	for key: Vector2i in _terrain_prefetch.keys():
		if not selected.has(key):
			_terrain_prefetch.erase(key)
	_terrain_queue.clear()
	for key: Vector2i in ordered:
		if not _terrain_prefetch.has(key):
			_terrain_prefetch[key] = _new_terrain_samples()
		if int(_terrain_prefetch[key].next_row) < 9:
			_terrain_queue.append(key)
	set_process(not _terrain_queue.is_empty() or not _plant_jobs.is_empty())

func _process(_delta: float) -> void:
	if _terrain_queue.is_empty() and _plant_jobs.is_empty():
		set_process(false)
		return
	if layout == null or _source != layout.get_instance_id() or _seed != int(layout.seed_value) or _generation != int(layout.generation_version):
		_plant_jobs.clear()
		_terrain_queue.clear()
		_terrain_prefetch.clear()
		set_process(false)
		return
	var start: int = Time.get_ticks_usec()
	while not _plant_jobs.is_empty() and Time.get_ticks_usec() - start < TERRAIN_PREFETCH_BUDGET_US:
		_step_plants(_plant_jobs.keys()[0])
	# Yield between rows, not whole chunks. A single row can exceed the soft budget.
	while not _terrain_queue.is_empty() and Time.get_ticks_usec() - start < TERRAIN_PREFETCH_BUDGET_US:
		var key: Vector2i = _terrain_queue[0]
		var samples: Dictionary = _terrain_prefetch[key]
		_sample_terrain_row(samples, Vector2(key) * layout.CHUNK)
		terrain_prefetch_rows += 1
		if int(samples.next_row) == 9:
			_terrain_queue.pop_front()
	terrain_prefetch_last_us = Time.get_ticks_usec() - start
	if _terrain_queue.is_empty() and _plant_jobs.is_empty():
		set_process(false)

func _new_terrain_samples() -> Dictionary:
	return {"vertices": PackedVector3Array(), "colors": PackedColorArray(), "next_row": 0}

func _sample_terrain_row(samples: Dictionary, origin: Vector2) -> void:
	var x: int = samples.next_row
	var vertices: PackedVector3Array = samples.vertices
	var colors: PackedColorArray = samples.colors
	for z in range(9):
		var p: Vector2 = origin + Vector2(x, z) * 16.0
		vertices.append(Vector3(p.x, layout.height_at(p), p.y))
		if layout.generation_version >= 2:
			colors.append(layout.terrain_color(p))
	samples.vertices = vertices
	samples.colors = colors
	samples.next_row = x + 1

func _take_terrain_samples(rect: Rect2) -> Dictionary:
	var key: Vector2i = layout.chunk_key(rect.position)
	var samples: Dictionary = _terrain_prefetch.get(key, _new_terrain_samples())
	if int(samples.next_row) > 0:
		terrain_prefetch_hits += 1
	_terrain_prefetch.erase(key)
	_terrain_queue.erase(key)
	# Never delay collision when an actor reaches a chunk before prefetch completes.
	while int(samples.next_row) < 9:
		_sample_terrain_row(samples, rect.position)
	return samples

func _mesh(parent: Node3D, label: String, mesh: Mesh, at: Vector3, material: Material) -> MeshInstance3D:
	var instance: MeshInstance3D = MeshInstance3D.new()
	instance.name = label
	instance.mesh = mesh
	instance.position = at
	instance.material_override = material
	parent.add_child(instance)
	return instance

func _box_body(parent: Node3D, label: String, at: Vector3, size: Vector3) -> StaticBody3D:
	var body: StaticBody3D = StaticBody3D.new()
	body.name = label + "Body"
	body.position = at
	body.collision_layer = 1
	body.collision_mask = 0
	parent.add_child(body)
	var shape: BoxShape3D = BoxShape3D.new()
	shape.size = size
	var collider: CollisionShape3D = CollisionShape3D.new()
	collider.shape = shape
	body.add_child(collider)
	return body

func _box(parent: Node3D, label: String, at: Vector3, size: Vector3, material: Material, collision: bool = true) -> MeshInstance3D:
	var holder: Node3D = parent
	var local: Vector3 = at
	if collision:
		holder = _box_body(parent, label, at, size)
		local = Vector3.ZERO
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = size
	return _mesh(holder, label, mesh, local, material)

func _rect_box(parent: Node3D, label: String, rect: Rect2, y: float, height: float, material: Material, collision: bool = true) -> MeshInstance3D:
	var center: Vector2 = rect.get_center()
	return _box(parent, label, Vector3(center.x, y, center.y), Vector3(rect.size.x, height, rect.size.y), material, collision)

func _build_chunk(key: Vector2i) -> void:
	var chunk: Node3D = Node3D.new()
	chunk.name = "Chunk_%d_%d" % [key.x, key.y]
	chunk.set_meta("chunk", key)
	add_child(chunk)
	chunks[key] = chunk
	var rect: Rect2 = Rect2(Vector2(key) * layout.CHUNK, Vector2.ONE * layout.CHUNK)
	_terrain(chunk, rect)
	for road: Dictionary in layout.chunk_data(key).roads:
		var road_rect: Rect2 = Rect2(road.a, Vector2.ZERO).expand(road.b).grow(float(road.width) * 0.5)
		var clipped: Rect2 = road_rect.intersection(rect)
		if clipped.has_area():
			var material: Material = _materials.shallow if road.get("type", "road") == "trail" else _materials.asphalt
			var pieces: Array[Rect2] = [clipped]
			for river: Dictionary in layout.water:
				if river.type == "river" and river.rect.intersects(clipped):
					pieces = _subtract(clipped, river.rect)
					break
			for piece: Rect2 in pieces:
				var road_mesh := _rect_box(chunk, "Road", piece, 0.006, 0.012, material, false)
				road_mesh.set_meta("flood_road_surface", true)
	_water_and_cliffs(chunk, rect)
	for building: Dictionary in layout.chunk_data(key).buildings:
		_build_building(chunk, building)
	_landmarks(chunk, key)
	# Include nested facade and landmark signs before adding label-free vegetation.
	var labels := chunk.find_children("*", "Label3D", true, false)
	if not labels.is_empty():
		world_labels_by_chunk[key] = labels
	_vegetation(chunk, rect, key)
	# A real world boundary rather than an invisible infinite floor beyond the map.
	for x: float in [-4096.0, 4096.0]:
		if rect.position.x <= x and rect.end.x >= x:
			_box(chunk, "WorldEdge", Vector3(x, 4, rect.get_center().y), Vector3(0.4, 8, layout.CHUNK), _materials.forest)
	for z: float in [-4096.0, 4096.0]:
		if rect.position.y <= z and rect.end.y >= z:
			_box(chunk, "WorldEdge", Vector3(rect.get_center().x, 4, z), Vector3(layout.CHUNK, 8, 0.4), _materials.forest)

func _terrain(chunk: Node3D, rect: Rect2) -> void:
	var surface: SurfaceTool = SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var colored: bool = layout.generation_version >= 2
	var river := {}
	var channel := Rect2()
	for water: Dictionary in layout.water:
		if water.type == "drainage_channel" and water.rect.intersects(rect):
			channel = water.rect
		elif water.type == "river" and water.rect.intersects(rect):
			river = water
	# Prefetched and synchronous samples use the same grid and triangle order.
	var samples: Dictionary = _take_terrain_samples(rect)
	var vertices: PackedVector3Array = samples.vertices
	var colors: PackedColorArray = samples.colors
	for x in range(8):
		for z in range(8):
			var a: int = x * 9 + z
			var b: int = a + 9
			var c: int = a + 1
			var d: int = b + 1
			if not river.is_empty():
				var tile := Rect2(Vector2(vertices[a].x, vertices[a].z), Vector2.ONE * 16.0)
				var wet: Rect2 = tile.intersection(river.rect)
				if wet.has_area():
					for piece: Rect2 in _subtract(tile, wet):
						_add_bank_surface(surface, piece)
					var step := int(layout.BED_STEP)
					for ix in range(int(wet.position.x), int(wet.end.x), step):
						for iz in range(int(wet.position.y), int(wet.end.y), step):
							_add_bank_surface(surface, Rect2(ix, iz, step, step), river)
					continue
			if channel.has_area():
				var cell := Rect2(Vector2(vertices[a].x, vertices[a].z), Vector2(16.0, 16.0))
				if cell.intersects(channel):
					for piece: Rect2 in _subtract(cell, channel):
						_add_bank_surface(surface, piece)
					continue
			for index: int in [a, b, c, b, d, c]:
				var vertex: Vector3 = vertices[index]
				surface.set_uv(Vector2(vertex.x, vertex.z) / 8.0)
				if colored:
					surface.set_color(colors[index])
				surface.add_vertex(vertex)
	surface.generate_normals()
	var mesh: ArrayMesh = surface.commit()
	var region: Dictionary = layout.region_at(rect.get_center())
	var material: Material = _materials.forest if region.type == "forest" else _materials.field
	if layout.city.has_point(rect.get_center()):
		material = _materials.concrete
	if colored:
		material = _materials.biome
	var ground: MeshInstance3D = _mesh(chunk, "Terrain", mesh, Vector3.ZERO, material)
	ground.create_trimesh_collision()

func _add_bank_surface(surface: SurfaceTool, bank: Rect2, river: Dictionary = {}) -> void:
	var a := bank.position
	var b := Vector2(bank.end.x, a.y)
	var c := Vector2(a.x, bank.end.y)
	for p: Vector2 in [a, b, c, b, bank.end, c]:
		surface.set_uv(p / 8.0)
		var tint: Color = layout.terrain_color(p)
		if not river.is_empty() and absf(p.y - layout.FORD_Z) <= 8.0:
			var lip: float = minf(p.x - river.rect.position.x, river.rect.end.x - p.x)
			tint = tint.lerp(Color("e2c592"), smoothstep(0.0, 4.0, lip) * (1.0 - smoothstep(4.0, 8.0, lip)))
		surface.set_color(tint)
		var y: float = layout.height_at(p) if river.is_empty() else layout._bed_vertex(p, river)
		surface.add_vertex(Vector3(p.x, y, p.y))

func _subtract(rect: Rect2, opening: Rect2) -> Array[Rect2]:
	var cut: Rect2 = rect.intersection(opening)
	if not cut.has_area():
		return [rect]
	var result: Array[Rect2] = []
	for piece: Rect2 in [Rect2(rect.position, Vector2(rect.size.x, cut.position.y - rect.position.y)),
		Rect2(rect.position.x, cut.end.y, rect.size.x, rect.end.y - cut.end.y),
		Rect2(rect.position.x, cut.position.y, cut.position.x - rect.position.x, cut.size.y),
		Rect2(cut.end.x, cut.position.y, rect.end.x - cut.end.x, cut.size.y)]:
		if piece.has_area():
			result.append(piece)
	return result

# At a chunk cut, a side can cover a pixel between adjacent tops.
# Keep that coverage, but shade the internal faces like the water above.
func _river_mesh(bounds: Rect2, part: Rect2) -> Mesh:
	var box := BoxMesh.new()
	box.size = Vector3(part.size.x, 0.025, part.size.y)
	if part == bounds:
		return box
	var arrays := box.get_mesh_arrays()
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	for i in normals.size():
		var n := normals[i]
		var cut_x := (n.x < -0.9 and part.position.x > bounds.position.x) or (n.x > 0.9 and part.end.x < bounds.end.x)
		var cut_z := (n.z < -0.9 and part.position.y > bounds.position.y) or (n.z > 0.9 and part.end.y < bounds.end.y)
		if cut_x or cut_z:
			normals[i] = Vector3.UP
	arrays[Mesh.ARRAY_NORMAL] = normals
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return result

# Distant relief only. Sink it below the terrain before the camera can approach.
# Keep the entire river corridor open and the actual saved ground unchanged.
func _update_ford_horizon(reset: bool) -> void:
	if reset and is_instance_valid(_ford_horizon):
		_ford_horizon.free()
	for crossing: Dictionary in layout.crossings:
		if crossing.id != "river_ford":
			continue
		var center: Vector2 = crossing.rect.get_center()
		var distance := Vector2(focus.x, focus.z).distance_to(center)
		if distance >= 100.0:
			if is_instance_valid(_ford_horizon):
				_ford_horizon.visible = false
			return
		if not is_instance_valid(_ford_horizon):
			var surface := SurfaceTool.new()
			surface.begin(Mesh.PRIMITIVE_TRIANGLES)
			var start := 0
			for side: float in [-1.0, 1.0]:
				for layer in 2:
					for i in 65:
						var angle := lerpf(-1.41, 1.41, i / 64.0)
						var radial := Vector3(side * cos(angle), 0.0, sin(angle))
						var phase := angle * 12.0 + side * 3.7 + layer * 5.1
						var height := 12.0 + 9.5 * layer + 4.6 * sin(phase) + 2.8 * cos(phase * 2.7)
						height *= smoothstep(0.0, 0.26, 1.41 - absf(angle))
						var radius := 160.0 + 63.0 * layer + 6.0 * cos(phase * 0.83)
						for row in 3:
							var h: float = [-4.0, height * 0.56, height][row]
							surface.set_color(Color("777d5a") if layer == 0 else Color("98988a"))
							surface.add_vertex(radial * (radius + row * 18.0) + Vector3.UP * h)
						if i == 0:
							continue
						for row in 2:
							var a := start + (i - 1) * 3 + row
							for k in ([0, 1, 3, 1, 4, 3] if side > 0 else [0, 3, 1, 1, 3, 4]):
								surface.add_index(a + k)
					start += 65 * 3
			surface.generate_normals()
			_ford_horizon = _mesh(self, "FordHorizon", surface.commit(), Vector3(center.x, 0, center.y), _materials.biome)
			_ford_horizon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_ford_horizon.visible = true
		_ford_horizon.position.y = -36.0 * smoothstep(48.0, 100.0, distance)
		return

func _ford_outcrops(chunk: Node3D, rect: Rect2, ford: Rect2) -> void:
	# Dry shoulders only. Keep the entire 16 m crossing clear, including approaches.
	const ROCKS := "res://assets/3d/mapas/environment_3d/nature_rocks/"
	for side: float in [-1.0, 1.0]:
		var bank: float = ford.get_center().x + side * (ford.size.x * 0.5 - layout.RIVER_FORD_BANK_MARGIN)
		for end_sign: float in [-1.0, 1.0]:
			var lip := ford.get_center().y + end_sign * ford.size.y * 0.5
			var stagger := 0.8 if side == end_sign else 0.0
			# Setback, distance along the bank, size and yaw. Sink the bases into the soil.
			for piece: Vector4 in [
				Vector4(0.72, 0.92, 0.43, 0.35),
				Vector4(1.38, 2.24 + stagger, 0.94, -0.21),
				Vector4(2.54, 2.19 + stagger * 1.7, 0.58, 1.12),
				Vector4(1.06, 3.82 + stagger, 0.54, 0.64),
				Vector4(1.93, 5.72 + stagger, 0.39, -0.73),
				Vector4(0.98, 7.52, 0.63, 0.12),
			]:
				var p := Vector2(bank + side * piece.x, lip + end_sign * piece.y)
				if not rect.has_point(p):
					continue
				var model := ROCKS + ("rock_fractured.glb" if piece.z > 0.55 else "rock_slab.glb")
				if not _ford_rocks.has(model):
					_ford_rocks[model] = load(model) if ResourceLoader.exists(model) else _parse_glb(model)
				var scene: PackedScene = _ford_rocks[model]
				if scene == null:
					continue
				var rock := scene.instantiate() as Node3D
				rock.name = "FordOutcrop"
				for mesh: MeshInstance3D in rock.find_children("*", "MeshInstance3D", true, false):
					mesh.material_override = _materials.concrete if piece.z > 0.55 else _materials.shallow
				rock.position = Vector3(p.x, layout.height_at(p) - piece.z * 0.24, p.y)
				rock.rotation.y = piece.w * side * end_sign
				rock.scale = Vector3(1.0, 0.58 + stagger * 0.34, 1.12) * piece.z
				chunk.add_child(rock)


func _water_and_cliffs(chunk: Node3D, rect: Rect2) -> void:
	for water: Dictionary in layout.water:
		var clipped: Rect2 = water.rect.intersection(rect)
		if not clipped.has_area():
			continue
		if water.type == "drainage_channel":
			_drainage_channel(chunk, clipped)
		elif water.type == "river":
			var center := clipped.get_center()
			var current := ShaderMaterial.new()
			water_fx.bind(current, water.rect, water.id, layout.crossings)
			current.set_shader_parameter("ford_z", layout.FORD_Z)
			current.set_shader_parameter("ford_banks", PackedVector2Array(layout.FORD_BANKS))
			current.set_shader_parameter("water_color", _materials.water.albedo_color)
			_mesh(chunk, "WaterSurface", _river_mesh(water.rect, clipped), Vector3(center.x, -0.035, center.y), current)
		else:
			_rect_box(chunk, "WaterSurface", clipped, -0.035, 0.025, _materials.water, false)
		var barriers: Array[Rect2] = [clipped]
		for crossing: Dictionary in layout.crossings:
			if crossing.water != water.id:
				continue
			var next: Array[Rect2] = []
			for piece: Rect2 in barriers:
				next.append_array(_subtract(piece, crossing.rect))
			barriers = next
		for piece: Rect2 in barriers:
			var barrier: MeshInstance3D = _rect_box(chunk, "DeepWaterBarrier", piece, 1.5, 3.0, _materials.water)
			barrier.visible = false
	for crossing: Dictionary in layout.crossings:
		var clipped: Rect2 = crossing.rect.intersection(rect)
		if not clipped.has_area():
			continue
		if crossing.type == "footbridge":
			_footbridge_ramps(chunk, crossing.rect.get_center())
			continue
		if crossing.type == "shallow":
			if crossing.id == "river_ford":
				_ford_outcrops(chunk, rect, crossing.rect)
			continue # The sloping terrain is the ford collider.
		var deck := _rect_box(chunk, "BridgeDeck", clipped, -0.1, 0.2, _materials.concrete)
		if crossing.type == "bridge":
			# The flat terrain and the deck otherwise occupy the same plane.
			# Move the render child only. Leave StaticBody and shape at y=0.
			deck.position.y += 0.012
			for z: float in [crossing.rect.position.y, crossing.rect.end.y - 0.25]:
				var rail: Rect2 = Rect2(crossing.rect.position.x, z, crossing.rect.size.x, 0.25).intersection(rect)
				if rail.has_area():
					var guarda := _rect_box(chunk, "BridgeParapet", rail, 0.6, 1.2, _materials.metal)
					const Baliza := preload("res://codigo/apresentacao/baliza_ponte.gd")
					if Baliza.aplicavel(get_parent(), rail, crossing.rect):
						Baliza.new().instalar(get_parent(), guarda, crossing.rect)
	for cliff: Rect2 in layout.cliffs:
		var clipped: Rect2 = cliff.intersection(rect)
		if clipped.has_area():
			_rect_box(chunk, "CliffFace", clipped, 6.0, 12.0, _materials.roof)

func _drainage_channel(chunk: Node3D, rect: Rect2) -> void:
	const LINING := 0.24
	var surface := ShaderMaterial.new()
	surface.shader = preload("res://assets/shaders/channel_current.gdshader")
	surface.set_shader_parameter("inner_half_size", rect.size * 0.5 - Vector2.ONE * LINING)
	surface.set_shader_parameter("water_color", _materials.water.albedo_color)
	water_fx.bind(surface, rect, "", [])
	var water := _rect_box(chunk, "ChannelWater", rect, -0.36, 0.025, surface, false)
	var damp := ShaderMaterial.new()
	damp.shader = preload("res://assets/shaders/channel_damp.gdshader")
	var line := preload("res://codigo/apresentacao/channel_waterline.gd").new()
	line.bind_surface(water, damp)
	_rect_box(chunk, "ChannelBed", rect, -0.71, 0.12, _materials.shallow)
	for x: float in [rect.position.x, rect.end.x - LINING]:
		var edge := Rect2(x, rect.position.y, LINING, rect.size.y)
		_rect_box(chunk, "ChannelBank", edge, -0.34, 0.66, _materials.concrete, false).material_overlay = damp
	for z: float in [rect.position.y, rect.end.y - LINING]:
		var edge := Rect2(rect.position.x + LINING, z, rect.size.x - 2.0 * LINING, LINING)
		_rect_box(chunk, "ChannelBank", edge, -0.34, 0.66, _materials.concrete, false).material_overlay = damp

func _footbridge_ramps(chunk: Node3D, center: Vector2) -> void:
	var rise := DadosPassarela.DECK_HEIGHT
	var run := DadosPassarela.RAMP_RUN
	var half_deck := DadosPassarela.DECK_HALF_LENGTH
	const THICKNESS := 0.24
	for side: float in [-1.0, 1.0]:
		var slope := Basis(Vector3.FORWARD, side * atan2(rise, run))
		var top := Vector3(center.x + side * (half_deck + run * 0.5), rise * 0.5, center.y)
		var size := Vector3(Vector2(run, rise).length(), THICKNESS, DadosPassarela.WALK_WIDTH)
		var ramp := _box(chunk, "FootbridgeRamp", top - slope.y * THICKNESS * 0.5, size, _materials.metal)
		var support := ramp.get_parent() as StaticBody3D
		support.basis = slope

func _build_building(chunk: Node3D, plan: Dictionary) -> void:
	var building: Node3D = Node3D.new()
	building.name = str(plan.id)
	building.position = plan.position
	building.set_meta("building_id", plan.id)
	building.set_meta("authored_catalog", plan.type)
	building.set_meta("plan", plan)
	chunk.add_child(building)
	building_nodes[plan.id] = building
	for slab: Dictionary in plan.slabs:
		var mesh: MeshInstance3D = _rect_box(building, "Floor", slab.rect, int(slab.floor) * layout.FLOOR_HEIGHT - 0.1, 0.2, _materials.concrete)
		mesh.set_meta("floor", slab.floor)
	for wall: Dictionary in plan.walls:
		var material_id: String = "concrete" if plan.type in ["hospital", "clinic"] else "brick"
		var mesh: MeshInstance3D = _rect_box(building, "Wall", wall.rect, (int(wall.floor) + 0.5) * layout.FLOOR_HEIGHT, layout.FLOOR_HEIGHT,
			_materials[material_id + "_" + str(plan.state)])
		mesh.set_meta("floor", wall.floor)
	for stairs: Dictionary in plan.stairs:
		_stair_flight(building, plan, stairs)
	ARCHITECTURE.build_roof(self, building, plan, layout.seed_value)
	# Ceiling collision remains present when the roof's rendering is cut away.
	var ceiling: MeshInstance3D = _box(building, "CeilingCollision", Vector3(0, int(plan.floors) * layout.FLOOR_HEIGHT + 0.1, 0),
		Vector3(plan.size.x, 0.2, plan.size.y), _materials.roof)
	ceiling.visible = false
	for floor: int in range(int(plan.floors)):
		for x: float in [-0.34 * plan.size.x, 0.34 * plan.size.x]:
			var window: MeshInstance3D = _box(building, "FacadeWindow", Vector3(x, floor * layout.FLOOR_HEIGHT + 1.8, plan.size.y * 0.5 + 0.02),
				Vector3(2.4, 1.1, 0.06), _materials.glass, false)
			window.set_meta("floor", floor)
	ARCHITECTURE.decorate_facade(self, building, plan)
	var sign: Label3D = Label3D.new()
	sign.name = "BuildingSign"
	sign.text = plan.title
	sign.font_size = 40
	sign.pixel_size = 0.012
	sign.modulate = Color("dfdacb")
	sign.position = Vector3(0, 2.6, plan.size.y * 0.5 + 0.03)
	if plan.type == "shop":
		sign.position = Vector3(0, 2.4, plan.size.y * 0.5 + 2.45)
	elif plan.type == "clinic":
		sign.position = Vector3(0, 2.75, plan.size.y * 0.5 + 0.3)
	sign.visible = not building.has_node("Roof/HospitalEntry/HospitalName")
	building.add_child(sign)
	if plan.type == "hospital":
		_box(building, "MedicalCross", Vector3(5, 2.0, 24.2), Vector3(0.3, 1.2, 0.1), _materials.paint, false)
		_box(building, "MedicalCrossBar", Vector3(5, 2.0, 24.2), Vector3(1.0, 0.3, 0.1), _materials.paint, false)
	for room: Dictionary in plan.rooms:
		var label: Label3D = Label3D.new()
		label.text = str(room.id).replace("_", " ")
		label.font_size = 30
		label.pixel_size = 0.025
		label.rotation_degrees.x = -90
		label.position = layout.room_position(plan, room) - plan.position + Vector3(0, 0.03, 0)
		label.set_meta("floor", room.floor)
		building.add_child(label)

func _stair_flight(building: Node3D, plan: Dictionary, stairs: Dictionary) -> void:
	var from: Vector3 = stairs.start - plan.position
	var to: Vector3 = stairs.end - plan.position
	var length: float = to.z - from.z
	var rise: float = to.y - from.y
	var body: StaticBody3D = StaticBody3D.new()
	body.name = "PhysicalStairFlight_%d" % int(stairs.floor)
	body.position = from
	body.collision_layer = 1
	body.collision_mask = 0
	building.add_child(body)
	var half: float = float(stairs.width) * 0.5
	var shape: ConvexPolygonShape3D = ConvexPolygonShape3D.new()
	# Continuous walkable stair support: no teleport/height hook or actor-specific step solver.
	# Treads provide the authored staircase; the low-angle wedge prevents capsule snagging on risers.
	shape.points = PackedVector3Array([Vector3(-half, -0.2, 0), Vector3(half, -0.2, 0),
		Vector3(-half, 0, 0), Vector3(half, 0, 0), Vector3(-half, rise, length), Vector3(half, rise, length),
		Vector3(-half, rise - 0.2, length), Vector3(half, rise - 0.2, length)])
	var collision: CollisionShape3D = CollisionShape3D.new()
	collision.shape = shape
	body.add_child(collision)
	var first_tread: MeshInstance3D
	for i in range(int(stairs.steps)):
		var tread_length: float = length / int(stairs.steps)
		var top: float = rise * float(i + 1) / int(stairs.steps)
		var mesh: MeshInstance3D = _box(building, "StairTread", from + Vector3(0, top - 0.07, (i + 0.5) * tread_length),
			Vector3(stairs.width, 0.14, tread_length), _materials.concrete, false)
		mesh.set_meta("floor", stairs.floor)
		if i == 0:
			first_tread = mesh
	# Inherit floor cutaways from the first tread. One paint batch per flight.
	var controller := get_parent()
	if first_tread != null and controller != null and controller.has_method("is_developer_mode") and not controller.is_developer_mode():
		var transport: Node = controller.get("network")
		if transport != null:
			var stripe := PlaneMesh.new()
			stripe.size = Vector2(float(stairs.width) - 0.12, 0.065)
			stripe.material = _materials.paint
			var marks := MultiMesh.new()
			marks.transform_format = MultiMesh.TRANSFORM_3D
			marks.mesh = stripe
			marks.instance_count = int(stairs.steps)
			for index in range(marks.instance_count):
				var fraction := float(index) / marks.instance_count
				var edge := from + Vector3(0, rise * float(index + 1) / marks.instance_count + 0.003, length * fraction + 0.04)
				marks.set_instance_transform(index, Transform3D(Basis.IDENTITY, edge - first_tread.position))
			var nosings := MultiMeshInstance3D.new()
			nosings.name = "StairEdgePaint"
			nosings.multimesh = marks
			nosings.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			# Hosting can reuse already loaded chunks.
			nosings.visible = not transport.active and not transport.is_reconnecting()
			transport.identity_ready.connect(nosings.hide.unbind(1))
			transport.reconnected.connect(nosings.hide.unbind(1))
			transport.session_closed.connect(nosings.show.unbind(1))
			first_tread.add_child(nosings)
	for x: float in [-half, half]:
		var rail: MeshInstance3D = _box(building, "StairHandrail", (from + to) * 0.5 + Vector3(x, 1.0, 0),
			Vector3(0.08, 0.08, sqrt(length * length + rise * rise)), _materials.metal, false)
		rail.rotation.x = -atan2(rise, length)
		rail.set_meta("floor", stairs.floor)

func _update_cutaways() -> void:
	for id: String in building_nodes:
		var building: Node3D = building_nodes[id]
		var plan: Dictionary = building.get_meta("plan")
		var local: Vector2 = Vector2(focus.x - building.position.x, focus.z - building.position.z)
		var inside: bool = Rect2(-plan.size * 0.5, plan.size).grow(2.0).has_point(local)
		var floor: int = floori((focus.y + 0.25) / layout.FLOOR_HEIGHT)
		var state: Vector2i = Vector2i(1 if inside else 0, floor if inside else 0)
		if building.get_meta("cutaway", Vector2i(-1, -1)) == state:
			continue
		building.set_meta("cutaway", state)
		building.get_node("Roof").visible = not inside
		for visual: Node in building.find_children("*", "VisualInstance3D", true, false):
			if visual.has_meta("floor"):
				visual.visible = not inside or int(visual.get_meta("floor")) <= floor

func _vegetation(chunk: Node3D, rect: Rect2, key: Vector2i) -> void:
	var ford := Rect2()
	for crossing: Dictionary in layout.crossings:
		if crossing.id == "river_ford" and rect.intersects(crossing.rect.grow(88.0)):
			ford = crossing.rect
			break
	var canopy := preload("res://codigo/mundo/vegetacao/ford_canopy.gd").new() if ford.has_area() else null
	for at: Vector3 in layout.vegetation_data(key):
		# Same authored trunk + four-cloud crown as the approved isometric environment model.
		var tree: Node3D = Node3D.new()
		tree.name = "PeripheryTree"
		tree.position = at
		tree.set_meta("model_source", "isometric_world_3d.gd::_build_tree")
		chunk.add_child(tree)
		if not _tree_meshes.has("trunk"):
			var cylinder := CylinderMesh.new()
			cylinder.top_radius = 0.14
			cylinder.bottom_radius = 0.24
			cylinder.height = 2.8
			_tree_meshes["trunk"] = cylinder
		var trunk: CylinderMesh = _tree_meshes["trunk"]
		_mesh(tree, "Trunk", trunk, Vector3(0, 1.4, 0), _materials.bark)
		# The cylinder already draws the trunk. Only its physical box is needed.
		_box_body(tree, "TreeCollision", Vector3(0, 1.4, 0), Vector3(0.4, 2.8, 0.4))
		var profile := Vector3.ONE
		var yaw := 0.0
		if ford.has_area():
			# Match the two dry strips of _add_ford_groves, leaving the approach open.
			var inland: float = absf(at.x - ford.get_center().x) - (ford.size.x * 0.5 - layout.RIVER_FORD_BANK_MARGIN)
			var along := absf(at.z - ford.get_center().y)
			if inland >= 1.0 and inland <= 10.5 and along >= 15.0 and along <= 85.0:
				# Stable across chunk reloads and terrain height changes. No layout RNG.
				var rng := RandomNumberGenerator.new()
				rng.seed = ("%d:ford-crown:%d:%d" % [layout.seed_value, roundi(at.x * 100.0), roundi(at.z * 100.0)]).hash()
				yaw = rng.randf_range(-PI, PI)
				var rise := rng.randf()
				var spread := lerpf(1.65, 0.95, rise)
				profile = Vector3(minf(inland * 0.55, 1.15), lerpf(0.78, 2.25, rise), spread)
				canopy.add_tree(at, ford.get_center(), inland, rng)
		for cloud: Vector4 in [Vector4(-0.55, 3.1, 0, 1), Vector4(0.45, 3.25, 0.15, 1.05), Vector4(0, 4, -0.05, 0.9), Vector4(-0.2, 2.8, -0.5, 0.8)]:
			if not _tree_meshes.has(cloud.w):
				var sphere := SphereMesh.new()
				sphere.radius = cloud.w
				sphere.height = cloud.w * 1.7
				_tree_meshes[cloud.w] = sphere
			var crown: SphereMesh = _tree_meshes[cloud.w]
			var mesh: MeshInstance3D = _mesh(tree, "Crown", crown, Vector3(cloud.x, cloud.y, cloud.z), _materials.leaves)
			mesh.scale = Vector3(1.1, 0.8, 0.9)
			if profile != Vector3.ONE:
				# Stretch about the trunk tip so every lobe stays attached.
				var pivot := Vector3(0.0, 2.65, 0.0)
				mesh.position = pivot + (mesh.position - pivot).rotated(Vector3.UP, yaw) * profile
				mesh.scale *= profile
	if canopy != null:
		canopy.build(chunk, _tree_meshes, _materials)
	if not _plant_jobs.has(key):
		_plant_jobs[key] = {}
		_finish_plants(key)

func _distant(key: Vector2i, positions: Array[Vector3]) -> bool:
	var origin := Vector2(key) * float(layout.CHUNK)
	for at in positions:
		var point := Vector2(at.x, at.z)
		if point.distance_to(point.clamp(origin, origin + Vector2.ONE * layout.CHUNK)) < 96.0:
			return false
	return true

func _finish_plants(key: Vector2i) -> void:
	while _plant_jobs.has(key):
		_step_plants(key)

func _step_plants(key: Vector2i) -> void:
	var job: Dictionary = _plant_jobs[key]
	if job.has("shrubs"):
		if _shrubs(chunks[key], key, job):
			_plant_jobs.erase(key)
	elif _tall_grass(chunks[key], key, job):
		var shrubs: Array[Node3D] = []
		var points: Array[Vector2] = []
		job.clear()
		var rng := RandomNumberGenerator.new()
		rng.seed = ("%d:campaign-shrub:%d:%d" % [layout.seed_value, key.x, key.y]).hash()
		job.merge({"shrubs": shrubs, "points": points, "rng": rng, "attempts": 0})

func _grass_site_clear(point: Vector2, clearance: float = 0.0) -> bool:
	if not layout.bounds.grow(-4.0).has_point(point) or layout.city.has_point(point) or not layout.passable(point):
		return false
	var key: Vector2i = layout.chunk_key(point)
	for segment: Dictionary in layout.chunk_data(key).roads:
		var closest: Vector2 = Geometry2D.get_closest_point_to_segment(point, segment.a, segment.b)
		if closest.distance_to(point) < float(segment.width) * 0.5 + 0.5 + clearance:
			return false
	if not layout.building_at(point).is_empty():
		return false
	if not layout.landmark_at(point).is_empty():
		return false
	return true

func _ford_mound(soil: SurfaceTool, rng: RandomNumberGenerator, center: Vector2, radius: Vector2, height: float, tint: Color, edge: Color) -> void:
	var rim := PackedVector2Array()
	var count := 6 if radius.x < 0.3 else 11
	var y: float = layout.height_at(center)
	for i in count:
		rim.append(center + Vector2.from_angle(i * TAU / count) * radius * rng.randf_range(0.65, 1.0))
	for i in count:
		for point: Vector2 in [center, rim[i - 1], rim[i]]:
			var peak: bool = point == center
			soil.set_color(tint if peak else edge)
			soil.set_uv(point / 8.0)
			soil.add_vertex(Vector3(point.x, y + (height if peak else -0.018), point.y))


func _ford_meadow(chunk: Node3D, rect: Rect2, ford: Rect2, poses: Array[Transform3D], colors: Array[Color]) -> void:
	var has_soil := false
	var soil := SurfaceTool.new()
	soil.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: float in [-1.0, 1.0]:
		var bank: float = ford.get_center().x + side * (ford.size.x * 0.5 - layout.RIVER_FORD_BANK_MARGIN)
		for direction: float in [-1.0, 1.0]:
			# Independent shoulder streams keep the pattern stable on chunk reload.
			var rng := RandomNumberGenerator.new()
			# Small stands on the exposed tips of the shelves. Stay off the centre lane.
			rng.seed = ("%d:reeds:%d:%d" % [layout.seed_value, side, direction]).hash()
			for along: float in [5.6, 6.4]:
				var reach: float = layout.ford_inset(ford.get_center().y + direction * along, side < 0.0)
				var anchor := Vector2(bank - side * reach * 0.39, ford.get_center().y + direction * along)
				if not rect.has_point(anchor):
					continue
				for tuft in 52:
					var p := anchor + Vector2(rng.randf_range(-1.12, 1.12), rng.randf_range(-0.61, 0.61))
					if (bank - p.x) * side + 0.26 > layout.ford_inset(p.y, side < 0.0):
						continue
					var height := rng.randf_range(0.48, 1.36) * (1.0 - 0.49 * p.distance_to(anchor))
					var basis := Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3(1.4, height, 1.4))
					poses.append(Transform3D(basis, Vector3(p.x, -0.02, p.y)))
					colors.append(Color("739044").lerp(Color("cebd6b"), rng.randf()))
			for patch in 19:
				rng.seed = ("%d:ford:%d:%d:%d" % [layout.seed_value, side, direction, patch]).hash()
				var offset := rng.randf_range(4.4, 15.0)
				var distance := rng.randf_range(1.1, 14.0)
				var center := Vector2(bank + side * distance, ford.get_center().y + direction * offset)
				if not rect.has_point(center) or not _grass_site_clear(center, 2.5):
					continue
				var radius := Vector2(minf(distance - 0.35, rng.randf_range(1.1, 2.5)), minf(offset - 3.7, rng.randf_range(0.8, 1.8)))
				var tint := Color("778148").lerp(Color("c1ad68"), rng.randf())
				# Low, irregular hummocks fade into the original soil along their rims.
				var edge: Color = layout.terrain_color(center)
				has_soil = true
				_ford_mound(soil, rng, center, radius, 0.085, tint, edge)
				for tuft in 27:
					var delta := Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf())
					var p := center + radius * delta
					var height := rng.randf_range(0.38, 0.97) * (1.0 - 0.45 * delta.length())
					var basis := Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3(1.18, height, 1.18))
					poses.append(Transform3D(basis, Vector3(p.x, layout.height_at(p) - 0.015, p.y)))
					colors.append(tint.lerp(Color("687a38"), rng.randf() * 0.7))
			# Gravel fans flank the approach, leaving a bare strip toward the ford.
			for group in 9:
				rng.seed = ("%d:gravel:%d:%d:%d" % [layout.seed_value, side, direction, group]).hash()
				var setback := rng.randf_range(0.55, 1.4) if group < 5 else rng.randf_range(2.0, 11.0)
				var along := rng.randf_range(4.2, 10.0) if group < 5 else rng.randf_range(4.3, 5.8)
				var anchor := Vector2(bank + side * setback, ford.get_center().y + direction * along)
				if not rect.has_point(anchor) or not _grass_site_clear(anchor, 1.5):
					continue
				for stone in 9:
					var p := anchor + Vector2(rng.randfn(0.0, 0.46), rng.randfn(0.0, 0.62))
					if (p.x - bank) * side < 0.3 or (p.y - ford.get_center().y) * direction < 4.0:
						continue
					var size := rng.randf_range(0.065, 0.23)
					var tone := Color("968970").lerp(Color("ead6ae"), rng.randf())
					has_soil = true
					_ford_mound(soil, rng, p, Vector2(size, size * 0.72), size * 0.49, tone, tone.darkened(0.24))
	if !has_soil:
		return
	soil.generate_normals()
	_mesh(chunk, "FordSoil", soil.commit(), Vector3.ZERO, _materials.biome)


func _tall_grass(chunk: Node3D, key: Vector2i, job: Dictionary) -> bool:
	if job.is_empty():
		var random := RandomNumberGenerator.new()
		random.seed = ("%d:tall-grass:%d:%d" % [layout.seed_value, key.x, key.y]).hash()
		var transforms: Array[Transform3D] = []
		var tints: Array[Color] = []
		job.merge({"rng": random, "poses": transforms, "colors": tints, "attempts": 0, "patches": 0, "remaining": 0})
	var rng: RandomNumberGenerator = job.rng
	var poses: Array[Transform3D] = job.poses
	var colors: Array[Color] = job.colors
	if job.remaining == 0 and job.attempts < 28 and job.patches < 6:
		job.attempts += 1
		job.center = Vector2(key) * layout.CHUNK + Vector2(rng.randf_range(5.0, 123.0), rng.randf_range(5.0, 123.0))
		if not _grass_site_clear(job.center, 3.0):
			return false
		job.patches += 1
		job.remaining = 96
	if job.remaining > 0:
		var center: Vector2 = job.center
		job.remaining -= 8
		for tuft in 8:
			var angle: float = rng.randf() * TAU
			var distance_: float = sqrt(rng.randf()) * 3.0
			var p: Vector2 = center + Vector2(cos(angle), sin(angle)) * distance_
			if not _grass_site_clear(p):
				continue
			var height_: float = rng.randf_range(0.90, 1.35)
			var basis_: Basis = Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3(rng.randf_range(0.8, 1.3), height_, rng.randf_range(0.8, 1.3)))
			# Fixed roots sit inside the soil, below the character's sole. A root
			# already inside the capsule cannot be excluded without moving it.
			poses.append(Transform3D(basis_, Vector3(p.x, layout.height_at(p) - 0.02, p.y)))
			colors.append(Color(0.30, 0.37, 0.17).lerp(Color(0.48, 0.44, 0.24), rng.randf() * 0.65))
		return false
	var rect := Rect2(Vector2(key) * layout.CHUNK, Vector2.ONE * layout.CHUNK)
	for crossing: Dictionary in layout.crossings:
		if crossing.id == "river_ford" and rect.intersects(crossing.rect):
			_ford_meadow(chunk, rect, crossing.rect, poses, colors)
	if poses.is_empty():
		return true
	var field: MultiMeshInstance3D = GrassField.new()
	field.name = "TallGrass"
	chunk.add_child(field)
	field.configure(poses, colors)
	grass_fields[key] = field
	return true

func advance_grass(delta: float, samples: Array[Dictionary]) -> void:
	if is_instance_valid(flood_renderer):
		flood_renderer.advance_contacts(delta,samples)
	grass_contact_samples.assign(samples)
	for field: MultiMeshInstance3D in grass_fields.values():
		field.advance(delta, samples)
	# The same actual survivor capsules drive both systems; no proxy visitor.
	_shrub_clock += delta
	while _shrub_clock >= 0.05:
		_shrub_clock -= 0.05
		for plants: Array in shrub_fields.values():
			for shrub: Node3D in plants:
				shrub.advance_samples(0.05,samples)

func _landmarks(chunk: Node3D, key: Vector2i) -> void:
	## Approved landmarks resident in the chunk, freed and rebuilt with it.
	for landmark: Dictionary in layout.chunk_data(key).get("landmarks", []):
		var scene: PackedScene = _landmark_scene(str(landmark.get("asset_id", "")), str(landmark.get("model", "")))
		if scene == null:
			push_error("Marco sem cena carregavel: " + str(landmark.get("id", "")))
			continue
		var node: Node3D = scene.instantiate()
		node.name = str(landmark.get("node_name", "Landmark"))
		var at: Vector3 = landmark.get("position", Vector3.ZERO)
		node.transform = Transform3D(Basis(Vector3.UP, float(landmark.get("rotation_y", 0.0))), at)
		chunk.add_child(node)
		_add_landmark_collision(node)

func _prefetch_landmarks(centers: Dictionary) -> void:
	for landmark: Dictionary in layout.landmarks:
		var asset_id: String = landmark.asset_id
		var model: String = landmark.model
		if model.get_extension() != "scn" or _landmark_scenes.has(asset_id) or _pending_landmark_paths.has(asset_id):
			continue
		var at: Vector3 = landmark.position
		var key: Vector2i = layout.chunk_key(Vector2(at.x, at.z))
		for center: Vector2i in centers:
			var distance: Vector2i = (key - center).abs()
			if maxi(distance.x, distance.y) > RADIUS + 1:
				continue
			# The extra ring gives the loader time before the chunk needs collision.
			if not LandmarkManifest.verify(asset_id):
				_landmark_scenes[asset_id] = null
				break
			var error := ResourceLoader.load_threaded_request(model, "PackedScene")
			if error == OK:
				_pending_landmark_paths[asset_id] = model
			else:
				push_error("Falha ao iniciar carregamento do marco %s: %s" % [asset_id, error_string(error)])
				_landmark_scenes[asset_id] = null
			break

func _landmark_scene(asset_id: String, model: String) -> PackedScene:
	## Verify the SHA-256 and load the scene once per asset.
	if _landmark_scenes.has(asset_id):
		return _landmark_scenes[asset_id]
	var scene: PackedScene = null
	if _pending_landmark_paths.erase(asset_id):
		# Teleporting into the lot can reach it before the background load finishes.
		scene = ResourceLoader.load_threaded_get(model) as PackedScene
	elif LandmarkManifest.verify(asset_id):
		# GLBs from the approved library also work without Godot import files.
		scene = _parse_glb(model) if model.get_extension() == "glb" else load(model) as PackedScene
	_landmark_scenes[asset_id] = scene
	return scene

func _parse_glb(model: String) -> PackedScene:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var error := document.append_from_file(ProjectSettings.globalize_path(model), state)
	if error != OK:
		push_error("Falha ao ler o GLB %s (codigo %d)" % [model, error])
		return null
	var scene: Node = document.generate_scene(state)
	if scene == null:
		push_error("GLB nao produziu cena: " + model)
		return null
	var packed := PackedScene.new()
	packed.pack(scene)
	scene.free()
	return packed

func _add_landmark_collision(node: Node3D) -> void:
	## The approved scenes ship without collision; static world geometry is layer 1.
	var pending: Array[Node] = [node]
	while not pending.is_empty():
		var current: Node = pending.pop_back()
		if current is MeshInstance3D and current.mesh != null:
			var body := StaticBody3D.new()
			body.collision_layer = 1
			body.collision_mask = 0
			current.add_child(body)
			var shape := CollisionShape3D.new()
			shape.shape = current.mesh.create_trimesh_shape()
			body.add_child(shape)
		for child in current.get_children():
			pending.append(child)

func _shrubs(chunk: Node3D, key: Vector2i, job: Dictionary) -> bool:
	var rng: RandomNumberGenerator = job.rng
	var planted: Array[Node3D] = job.shrubs
	var positions: Array[Vector2] = job.points
	var origin: Vector2 = Vector2(key) * layout.CHUNK
	# One authored shrub per slice. Keep the same draw order across yields.
	while job.attempts < 16 and planted.size() < 2:
		job.attempts += 1
		var point: Vector2=origin+Vector2(rng.randf_range(5.0,123.0),rng.randf_range(5.0,123.0))
		if not _grass_site_clear(point,2.0):continue
		var crowded:bool=false
		for previous:Vector2 in positions:
			if previous.distance_to(point)<4.0:crowded=true
		if crowded:continue
		var template_id:int=rng.randi_range(0,17)
		var pose:=Transform3D(Basis(Vector3.UP,rng.randf()*TAU),Vector3(point.x,layout.height_at(point),point.y))
		var shrub:Node3D=_shrub_model.instantiate(chunk,template_id,pose)
		planted.append(shrub)
		positions.append(point)
		break
	if planted.size() < 2 and job.attempts < 16:
		return false
	if not planted.is_empty():
		shrub_fields[key] = planted
	return true

func reset_grass_contact() -> void:
	grass_contact_samples.clear()
	for field: MultiMeshInstance3D in grass_fields.values():
		field.reset_contact()
