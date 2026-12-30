extends RefCounted
## Pure campaign data. Metres in X/Z; rooms are building-local X/Z rectangles.
## generate(0) chooses and records a fresh seed. Persist seed_value to replay.

const LandmarkManifest = preload("res://codigo/mundo/landmark_manifest.gd")

const ConteudoMundo = preload("res://dados/mundo/conteudo_mundo.gd")
const DadosPassarela = preload("res://dados/mundo/passarela_metalica.gd")

const SIZE: float = ConteudoMundo.SIZE
const CHUNK: float = ConteudoMundo.CHUNK
const FLOOR_HEIGHT: float = ConteudoMundo.FLOOR_HEIGHT
const GENERATION_VERSION: int = ConteudoMundo.GENERATION_VERSION
const CATALOG: Dictionary = ConteudoMundo.CATALOG
## Metre-sized footprints, not node scales: preserve wall/door thickness and actor size.
const FOOTPRINTS: Dictionary = ConteudoMundo.FOOTPRINTS

var seed_value: int = 0
var generation_version: int = GENERATION_VERSION
var bounds: Rect2 = Rect2(-SIZE / 2.0, -SIZE / 2.0, SIZE, SIZE)
var regions: Array[Dictionary] = []
var buildings: Array[Dictionary] = []
var containers: Dictionary = {}
var roads: Array[Vector2] = []
var road_segments: Array[Dictionary] = []
var paths: Array[Dictionary] = []
var returns: Array[Vector3] = []
var hospital: Dictionary = {}
var water: Array[Dictionary] = []
var crossings: Array[Dictionary] = []
var cliffs: Array[Rect2] = []
var landmarks: Array[Dictionary] = []
var city: Rect2
var _road_nodes: Dictionary = {}
var _road_edges: Dictionary = {}
var _chunks: Dictionary = {}
var _vegetation: Dictionary = {}
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _biome_noise: FastNoiseLite = FastNoiseLite.new()

func generate(requested_seed: int = 0, version: int = GENERATION_VERSION) -> void:
	assert(version >= 1 and version <= GENERATION_VERSION, "Unsupported world generation version")
	generation_version = version
	_rng.randomize()
	seed_value = requested_seed if requested_seed != 0 else int(_rng.randi()) + 1
	_rng.seed = seed_value
	_biome_noise.seed = int(seed_value % 2147483647)
	_biome_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_biome_noise.frequency = 0.0018
	_biome_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	_biome_noise.fractal_octaves = 3
	regions.clear()
	buildings.clear()
	containers.clear()
	roads.clear()
	road_segments.clear()
	paths.clear()
	returns.clear()
	hospital = {}
	water.clear()
	crossings.clear()
	cliffs.clear()
	landmarks.clear()
	_road_nodes.clear()
	_road_edges.clear()
	_chunks.clear()
	_vegetation.clear()
	var offset: Vector2 = Vector2(_rng.randi_range(-1, 1), _rng.randi_range(-1, 1)) * CHUNK
	city = Rect2(Vector2(-1280, -1024) + offset, Vector2(2560, 2048))
	_region("forest", "forest", "Mata periférica", Vector2(-2700, -1800), 1500, 1, ["water", "scrap"])
	_region("field", "field", "Campos e sítios", Vector2(250, 2700), 1550, 1, ["food", "water"])
	_region("residential", "residential", "Vila residencial", offset + Vector2(-650, 0), 850, 2, ["food", "water"])
	_region("commercial", "commercial", "Centro comercial", offset + Vector2(450, 0), 780, 3, ["food", "water", "scrap"])
	var hospital_position: Vector2 = offset + Vector2(960, -704 if _rng.randf() < 0.5 else 704)
	_region("hospital", "hospital", "Hospital Santa Luz", hospital_position, 150, 4, ["medicine", "cure"])
	if _rng.randf() < 0.55:
		_region("transport", "transport", "Terminal rodoviário", offset + Vector2(-650, 720), 230, 3, ["scrap", "food"])
		if _rng.randf() < 0.4:
			_region("transport_2", "transport", "Depósito ferroviário", offset + Vector2(704, 320), 190, 3, ["scrap", "food"])
	if _rng.randf() < 0.12:
		_region("security", "security", "Posto de segurança", offset + Vector2(450, -720), 190, 5, ["scrap", "ammo"])
		if _rng.randf() < 0.15:
			_region("security_2", "security", "Quartel abandonado", offset + Vector2(-960, 448), 160, 5, ["scrap", "ammo"])
	if _rng.randf() < 0.65:
		_region("public", "public", "Centro de serviços públicos", offset + Vector2(-640, -576), 220, 2, ["medicine", "water", "scrap"])
		if _rng.randf() < 0.45:
			_region("public_2", "public", "Serviços municipais", offset + Vector2(320, 576), 180, 2, ["medicine", "water", "scrap"])
	if _rng.randf() < 0.6:
		_region("rural", "rural", "Cooperativa agrícola", Vector2(-1664, 2304), 460, 1, ["food", "water", "scrap"])
		if _rng.randf() < 0.45:
			_region("rural_2", "rural", "Fazendas do sul", Vector2(1152, 3072), 420, 1, ["food", "water"])
	if _rng.randf() < 0.6:
		var river_x: float = float(_rng.randi_range(14, 17)) * CHUNK
		water.append({"id": "river", "type": "river", "rect": Rect2(river_x - 28, -4096, 56, SIZE)})
		_region("river", "river", "Rio das Pedras", Vector2(river_x, 1600), 330, 2, ["water"])
		if _rng.randf() < 0.45:
			_region("marsh", "marsh", "Várzea", Vector2(river_x - 120, 1900), 390, 3, ["water"])
	if _rng.randf() < 0.3:
		water.append({"id": "coast", "type": "coast", "rect": Rect2(-4096, -4096, SIZE, 240)})
		_region("coast", "coast", "Litoral norte", Vector2(0, -3800), 400, 2, ["water"])
	if _rng.randf() < 0.35:
		water.append({"id": "lake", "type": "lake", "rect": Rect2(-2300, 1680, 240, 260)})
		_region("lake", "lake", "Lago do Cedro", Vector2(-2180, 1810), 300, 1, ["water"])
	# Cliffs never cut the arterial network. Gentle hills rise only beyond the city.
	cliffs.append(Rect2(3100, 2900, 340, 420))
	_build_roads()
	for i in range(8):
		var z: float = float(i - 4) * 512.0
		var x: float = -3072.0 + float(_rng.randi_range(-2, 2)) * CHUNK
		_road_line(Vector2(x, z), Vector2(0, z))
		returns.append(Vector3(x + _rng.randf_range(8, 28), 0, z + 13))
	_build_crossings()
	# Buildings occupy authored parcels, not arbitrary rectangles across roads.
	for ix in range(20):
		for iz in range(16):
			var center: Vector2 = city.position + Vector2(ix * CHUNK + 64, iz * CHUNK + 64)
			if center.distance_to(hospital_position) < 65:
				continue
			for parcel in [Vector2(-28, -28), Vector2(28, -28), Vector2(-28, 28), Vector2(28, 28)]:
				if _rng.randf() < 0.13:
					continue # Small parks, passages and derelict vacant lots.
				var p: Vector2 = center + parcel
				var district: String = str(region_at(p).id)
				var district_type: String = str(region_at(p).type)
				var kind: String = "house" if district_type == "residential" else "shop"
				if district_type in ["transport", "security"] or _rng.randf() < 0.12:
					kind = "workshop"
				if district_type == "public":
					kind = "clinic" if _rng.randf() < 0.6 else "workshop"
				_add_building("b_%d_%d_%d" % [ix, iz, int(parcel.x + parcel.y * 100)], kind, p, district)
	hospital = _add_building("hospital", "hospital", hospital_position, "hospital")
	# A hand-authored roadside maintenance shed guarantees scrap, independent of optional districts.
	_add_building("maintenance_shed", "workshop", Vector2(-2670, 192), "forest")
	_add_building("field_farmhouse", "house", Vector2(320, 2624), "field")
	for region: Dictionary in regions:
		if region.type == "rural":
			_add_building(str(region.id) + "_farm", "house", region.position + Vector2(64, 64), str(region.id))
			_add_building(str(region.id) + "_barn", "workshop", region.position + Vector2(-64, 64), str(region.id))
	var labs: Array[Dictionary] = []
	for room: Dictionary in hospital.rooms:
		if int(room.floor) > 0 and (str(room.id).contains("medical") or str(room.id).contains("lab")):
			labs.append(room)
	var cure_room: Dictionary = labs[_rng.randi_range(0, labs.size() - 1)]
	hospital["cure_room"] = cure_room.id
	var cure_position: Vector3 = room_position(hospital, cure_room)
	_add_container("hospital_cure", cure_position, "hospital", "medical", "hospital", str(cure_room.id), {"cure": 1, "medicine": 2})
	if _rng.randf() < 0.6:
		_add_building("clinic_poi", "clinic", city.position + Vector2(64, 960), "residential")
	if _rng.randf() < 0.6:
		var yard: Vector2 = city.position + Vector2(2496, 960)
		_add_building("industrial_yard", "workshop", yard, str(region_at(yard).id))
	_build_paths()
	if generation_version >= 2:
		_refine_alleys()
	_index_data()
	if generation_version >= 3:
		_refine_building_sizes()
	if generation_version >= 2:
		_refine_parcels()
		_chunks.clear()
		_index_data()
		_build_supply_access()
		_refine_biomes()
		_chunks.clear()
		_index_data()
	if generation_version >= 4:
		# Landmarks are placed last so parcel clearance sees the final buildings and roads.
		_build_landmarks()
	_chunks.clear()
	_index_data()

func _refine_biomes() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = ("%d:biomes:v2" % seed_value).hash()
	for region: Dictionary in regions:
		if region.type not in ["forest", "field"]:
			continue
		region.position += Vector2(rng.randf_range(-256, 256), rng.randf_range(-256, 256))
		region.radius *= rng.randf_range(0.9, 1.1)

## Forest, field and urban influence in world coordinates, independent of chunks.
func biome_weights(p: Vector2) -> Vector3:
	var forest: Dictionary = regions[0]
	var field: Dictionary = regions[1]
	var edge: float = maxf(absf(p.x - city.get_center().x) - city.size.x * 0.5, absf(p.y - city.get_center().y) - city.size.y * 0.5)
	var urban: float = 1.0 - smoothstep(-16.0, 144.0, edge)
	var balance: float = p.distance_to(field.position) / float(field.radius) - p.distance_to(forest.position) / float(forest.radius)
	var woodland: float = smoothstep(-0.38, 0.38, balance + _biome_noise.get_noise_2d(p.x, p.y) * 0.7)
	return Vector3(woodland * (1.0 - urban), (1.0 - woodland) * (1.0 - urban), urban)

func terrain_color(p: Vector2) -> Color:
	var weights: Vector3 = biome_weights(p)
	var colour: Color = Color("4c5f42") * weights.x + Color("858254") * weights.y + Color("b6b0a0") * weights.z
	var shore: float = 0.0
	for body: Dictionary in water:
		var rect: Rect2 = body.rect
		var nearest: Vector2 = p.clamp(rect.position, rect.end)
		shore = maxf(shore, 1.0 - smoothstep(0.0, 80.0, p.distance_to(nearest)))
	colour = colour.lerp(Color("8c8967"), shore * 0.75 * (1.0 - weights.z))
	for region: Dictionary in regions:
		if region.type == "marsh":
			var wet: float = 1.0 - smoothstep(0.45, 1.1, p.distance_to(region.position) / float(region.radius))
			colour = colour.lerp(Color("576b52"), wet * (1.0 - weights.z))
	var detail: float = smoothstep(-0.4, 0.4, _biome_noise.get_noise_2d(p.x * 3.0 + 731.0, p.y * 3.0 - 179.0))
	return colour.lerp(colour.darkened(0.1), detail * (1.0 - weights.z))

func tree_density(p: Vector2) -> float:
	var weights: Vector3 = biome_weights(p)
	var patch: float = smoothstep(-0.3, 0.4, _biome_noise.get_noise_2d(p.x * 2.6 + 731.0, p.y * 2.6 - 179.0))
	return clampf((0.04 * weights.y + 0.95 * weights.x) * lerpf(0.2, 1.0, patch), 0.0, 1.0)

## Orthogonal trails match the streamed renderer's axis-aligned road strips.
## Reserve them before vegetation is generated, including the whole door apron.
func _build_supply_access() -> void:
	for building: Dictionary in buildings:
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		if city.has_point(origin):
			continue
		var door: Vector2 = Vector2(building.entrance.x, building.entrance.z)
		var apron: Vector2 = door + Vector2(0, 8)
		var candidates: Array[Vector2] = []
		for road: Dictionary in road_segments:
			var p: Vector2 = Geometry2D.get_closest_point_to_segment(apron, road.a, road.b)
			if not candidates.has(p):
				candidates.append(p)
		candidates.sort_custom(func(a: Vector2, b: Vector2): return apron.distance_squared_to(a) < apron.distance_squared_to(b))
		var connected: bool = false
		for i in range(mini(24, candidates.size())):
			var target: Vector2 = candidates[i]
			for bend: Vector2 in [Vector2(target.x, apron.y), Vector2(apron.x, target.y)]:
				var points: Array[Vector2] = [door, apron, bend, target]
				if not _access_clear(points):
					continue
				for j in range(points.size() - 1):
					if points[j].distance_to(points[j + 1]) > 0.01:
						paths.append({"a": points[j], "b": points[j + 1], "width": 3.0, "type": "trail", "building": building.id})
				connected = true
				break
			if connected:
				break
		if not connected:
			push_error("No safe road access for supply building: %s" % building.id)

func _access_clear(points: Array[Vector2]) -> bool:
	for i in range(points.size() - 1):
		var a: Vector2 = points[i]
		var b: Vector2 = points[i + 1]
		var side: Vector2 = (b - a).normalized().orthogonal() * 1.5
		var steps: int = maxi(1, ceili(a.distance_to(b)))
		for j in range(steps + 1):
			var p: Vector2 = a.lerp(b, float(j) / steps)
			if not _surface_passable(p) or not _surface_passable(p + side) or not _surface_passable(p - side):
				return false
	return true

## Change actual local room rectangles, then regenerate fixed-width solids.
## The separate identity hash never consumes loot or historical generation RNG.
func _refine_building_sizes() -> void:
	for building: Dictionary in buildings:
		if not FOOTPRINTS.has(building.type):
			continue # Preserve the authored hospital, stairwell and unique cure route.
		var options: Array = FOOTPRINTS[building.type]
		var first: int = posmod(("%d:%s:footprint:v3" % [seed_value, building.id]).hash(), options.size())
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		for attempt in range(options.size()):
			var size: Vector2 = options[(first + attempt) % options.size()]
			if not _parcel_clear(Rect2(origin - size * 0.5, size), str(building.id)):
				continue
			var ratio: Vector2 = size / building.size
			building.size = size
			building.entrance = building.position + Vector3(0, 0, size.y * 0.5)
			for room: Dictionary in building.rooms:
				var rect: Rect2 = room.rect
				room.rect = Rect2(rect.position * ratio, rect.size * ratio)
				var id: String = str(building.id) + "_" + str(room.id)
				if containers.has(id):
					containers[id].position = room_position(building, room)
			building.walls.clear()
			building.slabs.clear()
			_authored_solids(building)
			break

## A separate stream changes placement without rerolling district/loot decisions.
## Keep v1 byte-for-byte reproducible for already saved campaigns.
func _refine_parcels() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = ("%d:parcels:v2" % seed_value).hash()
	for building: Dictionary in buildings:
		if not str(building.id).begins_with("b_"):
			continue
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		for attempt in range(8):
			var offset: Vector2 = Vector2(rng.randi_range(-7, 7), rng.randi_range(-7, 7))
			var footprint: Rect2 = Rect2(origin + offset - building.size * 0.5, building.size)
			if not _parcel_clear(footprint, str(building.id)):
				continue
			var delta: Vector3 = Vector3(offset.x, 0, offset.y)
			building.position += delta
			building.entrance += delta
			for stair: Dictionary in building.stairs:
				stair.start += delta
				stair.end += delta
			for room: Dictionary in building.rooms:
				var id: String = str(building.id) + "_" + str(room.id)
				if containers.has(id):
					if generation_version >= 3:
						containers[id].position = room_position(building, room)
					else:
						containers[id].position += delta
			break

func _parcel_clear(footprint: Rect2, ignored_id: String) -> bool:
	if not bounds.encloses(footprint.grow(3.0)):
		return false
	for body: Dictionary in water:
		if body.rect.intersects(footprint.grow(3.0)):
			return false
	for cliff: Rect2 in cliffs:
		if cliff.intersects(footprint.grow(3.0)):
			return false
	var start: Vector2i = chunk_key(footprint.position) - Vector2i.ONE
	var end: Vector2i = chunk_key(footprint.end) + Vector2i.ONE
	for x in range(start.x, end.x + 1):
		for z in range(start.y, end.y + 1):
			var data: Dictionary = chunk_data(Vector2i(x, z))
			for other: Dictionary in data.buildings:
				if other.id == ignored_id:
					continue
				var p: Vector2 = Vector2(other.position.x, other.position.z)
				if Rect2(p - other.size * 0.5, other.size).grow(3.0).intersects(footprint):
					return false
			for road: Dictionary in data.roads:
				if Rect2(road.a, Vector2.ZERO).expand(road.b).grow(float(road.width) * 0.5 + 3.0).intersects(footprint):
					return false
	return true

func _region(id: String, type: String, title: String, at: Vector2, radius: float, danger: int, resources: Array) -> void:
	regions.append({"id": id, "type": type, "title": title, "position": at, "radius": radius, "danger": danger, "resources": resources})

## Placed deterministically so a replayed seed reproduces the same world.
func _build_landmarks() -> void:
	var torre: Dictionary = LandmarkManifest.entry("torre_agua")
	if not torre.is_empty():
		var site: Vector2 = _clear_landmark_site(_industrial_anchor(), Vector2(9.0, 9.0))
		if site.x == INF:
			push_error("Nenhum sitio livre para a torre de agua; marco omitido")
		else:
			_add_landmark("torre_agua", "LandmarkTorreAgua", site, 0.0)
	if generation_version >= 5 and not LandmarkManifest.entry("mercearia_sovietica").is_empty():
		# A fachada e a escada avançam em +Z em relação ao pivô da cena.
		var footprint := Vector2(13.4, 11.0)
		var commercial_center := city.get_center() + Vector2(450, 0)
		var site := _clear_landmark_site(commercial_center, footprint)
		if site.x == INF:
			push_error("Nenhum sítio livre para a mercearia soviética")
		else:
			_add_landmark("mercearia_sovietica", "LandmarkMerceariaSovietica", site, 0.0, footprint)
	if generation_version >= 6:
		_build_footbridge()

func _build_footbridge() -> void:
	const ASSET_ID := "passarela_metalica"
	const CHANNEL_ID := "canal_passarela"
	if LandmarkManifest.entry(ASSET_ID).is_empty():
		push_error("Passarela metálica ausente do manifesto")
		return
	var channel_size := DadosPassarela.CHANNEL_SIZE
	var access_size := Vector2(
		2.0 * (DadosPassarela.DECK_HALF_LENGTH + DadosPassarela.RAMP_RUN),
		DadosPassarela.WALK_WIDTH)
	var near := chunk_key(city.get_center() + Vector2(-650, 384))
	for row in range(-2, 3):
		for column in range(-2, 3):
			var site := (Vector2(near + Vector2i(column, row)) + Vector2(0.5, 0.5)) * CHUNK
			var channel := Rect2(site - channel_size * 0.5, channel_size)
			var access := Rect2(site - access_size * 0.5, access_size)
			if not city.encloses(channel.grow(16.0)) or not _parcel_clear(channel, "") or not _parcel_clear(access, ""):
				continue
			water.append({"id": CHANNEL_ID, "type": "drainage_channel", "rect": channel})
			crossings.append({"id": ASSET_ID, "type": "footbridge", "water": CHANNEL_ID, "rect": access})
			_add_landmark(ASSET_ID, "LandmarkPassarelaMetalica", site, 0.0, access_size)
			return
	push_error("Nenhum lote livre para o canal e as rampas da passarela metálica")

func _industrial_anchor() -> Vector2:
	for wanted: String in ["industrial_yard", "maintenance_shed"]:
		for building: Dictionary in buildings:
			if str(building.id) == wanted:
				return Vector2(building.position.x, building.position.z) + Vector2(56, 0)
	return Vector2(-2670, 248)

func _clear_landmark_site(around: Vector2, footprint: Vector2) -> Vector2:
	for attempt in 32:
		var candidate: Vector2 = around + Vector2(float(attempt % 4) - 1.5, float(attempt / 4) - 3.5) * 32.0
		if not _surface_passable(candidate):
			continue
		if _on_crossing(candidate):
			continue # Travessias sao rotas de gameplay; um marco ali bloqueia a passagem.
		if _parcel_clear(Rect2(candidate - footprint * 0.5, footprint), ""):
			return candidate
	return Vector2(INF, INF)

func _add_landmark(asset_id: String, node_name: String, at: Vector2, rotation_y: float, footprint: Vector2 = Vector2.ZERO) -> void:
	var dims: Variant = LandmarkManifest.entry(asset_id).get("dimensions_m_z_up", [])
	if footprint == Vector2.ZERO:
		footprint = Vector2(6.0, 6.0)
		if typeof(dims) == TYPE_ARRAY and dims.size() >= 2:
			footprint = Vector2(float(dims[0]), float(dims[1]))
	# O manifesto grava Z-up; girar 90 graus troca o comprimento pela largura no mundo X/Z.
	if absf(sin(rotation_y)) > 0.7:
		footprint = Vector2(footprint.y, footprint.x)
	landmarks.append({"id": asset_id, "asset_id": asset_id, "node_name": node_name,
		"model": str(LandmarkManifest.entry(asset_id).get("model", "")), "footprint": footprint,
		"position": Vector3(at.x, height_at(at), at.y), "rotation_y": rotation_y})

func landmark_at(p: Vector2) -> Dictionary:
	## Mesmo contrato de building_at(): usado para vegetação não nascer dentro de um marco.
	var key: Vector2i = chunk_key(p)
	for x in range(key.x - 1, key.x + 2):
		for z in range(key.y - 1, key.y + 2):
			for landmark: Dictionary in chunk_data(Vector2i(x, z)).get("landmarks", []):
				var center: Vector2 = Vector2(landmark.position.x, landmark.position.z)
				if Rect2(center - landmark.footprint * 0.5, landmark.footprint).grow(0.5).has_point(p):
					return landmark
	return {}

func _build_roads() -> void:
	_road_line(Vector2(-3968, 0), Vector2(3968, 0))
	_road_line(Vector2(0, -3712), Vector2(0, 3968))
	for side: float in [-2560.0, 2560.0]:
		_road_line(Vector2(-2560, side), Vector2(2560, side))
		_road_line(Vector2(side, -2560), Vector2(side, 2560))
	for ix in range(21):
		if ix % 2 == 1 and _rng.randf() < 0.15:
			continue # The even numbered grid and arteries always remain connected.
		var x: float = city.position.x + ix * CHUNK
		_road_line(Vector2(x, city.position.y), Vector2(x, city.end.y))
	for iz in range(17):
		if iz % 2 == 1 and _rng.randf() < 0.15:
			continue
		var z: float = city.position.y + iz * CHUNK
		_road_line(Vector2(city.position.x, z), Vector2(city.end.x, z))

func _road_line(from: Vector2, to: Vector2) -> void:
	var count: int = int(round(from.distance_to(to) / CHUNK))
	for i in range(count):
		var a: Vector2 = from.lerp(to, float(i) / float(count))
		var b: Vector2 = from.lerp(to, float(i + 1) / float(count))
		if generation_version >= 2:
			# All arterial lines are orthogonal and grid-aligned. Avoid lerp's
			# float32 drift creating distinct graph keys at one intersection.
			var step: Vector2 = (to - from).sign() * CHUNK
			a = from + step * i
			b = from + step * (i + 1)
		var key: String = str(a) + ":" + str(b) if a < b else str(b) + ":" + str(a)
		if _road_edges.has(key):
			continue
		_road_edges[key] = true
		road_segments.append({"a": a, "b": b, "width": 10.0})
		for point: Vector2 in [a, b]:
			if not _road_nodes.has(point):
				_road_nodes[point] = []
				roads.append(point)
		_road_nodes[a].append(b)
		_road_nodes[b].append(a)

func _add_building(id: String, type: String, p: Vector2, district: String) -> Dictionary:
	var plan: Dictionary = CATALOG[type]
	var result: Dictionary = {"id": id, "type": type, "title": plan.title, "position": Vector3(p.x, 0, p.y),
		"size": plan.size, "rooms": [], "floors": plan.floors, "state": ["weathered", "abandoned", "overgrown"][_rng.randi_range(0, 2)],
		"district": district, "entrance": Vector3(p.x, 0, p.y + plan.size.y / 2.0), "stairs": [], "walls": [], "slabs": []}
	for floor: int in range(int(plan.floors)):
		for room: Array in plan.rooms:
			var entry: Dictionary = {"id": "%s_%d" % [room[0], floor], "rect": room[1], "floor": floor}
			result.rooms.append(entry)
			if str(room[0]) != "hall":
				var kind: String = "medical" if type in ["clinic", "hospital"] else "pantry" if type in ["house", "shop"] else "toolbox"
				_add_container(id + "_" + str(entry.id), room_position(result, entry), district, kind, id, str(entry.id))
		if floor < int(plan.floors) - 1:
			# A continuous stairwell west of the wards, accessible from both cross halls.
			result.stairs.append({"floor": floor, "start": Vector3(p.x - 21, floor * FLOOR_HEIGHT, p.y - 16),
				"end": Vector3(p.x - 21, (floor + 1) * FLOOR_HEIGHT, p.y + 16), "width": 3.2, "steps": 32})
	_authored_solids(result)
	buildings.append(result)
	return result

func _add_container(id: String, at: Vector3, district: String, kind: String, building: String, room: String, fixed_contents: Dictionary = {}) -> void:
	var contents: Dictionary = fixed_contents.duplicate(true)
	if contents.is_empty():
		if kind == "medical":
			contents = {"medicine": _rng.randi_range(1, 3), "water": 1}
		elif kind == "pantry":
			contents = {"food": _rng.randi_range(1, 3), "water": _rng.randi_range(1, 2)}
		else:
			contents = {"scrap": _rng.randi_range(1, 4)}
			if district.begins_with("security"):
				contents["ammo"] = _rng.randi_range(2, 5)
		if _rng.randf() < 0.04:
			contents[["manual_combat", "manual_stealth", "manual_survival", "manual_workshop"][_rng.randi_range(0, 3)]] = 1
		if _rng.randf() < 0.025:
			contents["radio"] = 1
	_add_map_materials(contents, id, district, kind)
	containers[id] = {"id": id, "position": at, "district": district, "kind": kind, "contents": contents,
		"interval": float(_rng.randi_range(720, 2400)), "building": building, "room": room}

## Existing supply rooms always contain a complete paper/writing recipe in both
## mandatory urban districts. Derive the tool from ID without advancing either
## generation or refill RNG: geometry, all old loot and intervals stay unchanged.
func _add_map_materials(contents: Dictionary, id: String, district: String, kind: String) -> void:
	if district not in ["residential", "commercial"] or kind not in ["pantry", "toolbox"]:
		return
	contents["paper"] = 1
	contents["pencil" if id.hash() % 2 == 0 else "pen"] = 1

func room_position(building: Dictionary, room: Dictionary) -> Vector3:
	var rect: Rect2 = room.rect
	var center: Vector2 = rect.get_center()
	var origin: Vector3 = building.position
	return origin + Vector3(center.x, int(room.floor) * FLOOR_HEIGHT, center.y)

func region_at(position: Vector2) -> Dictionary:
	var fallback: Dictionary = regions[0] if not regions.is_empty() else {}
	var best: float = INF
	for region: Dictionary in regions:
		var score: float = position.distance_to(region.position) / float(region.radius)
		if region.type in ["hospital", "security", "transport", "public", "rural"] and score <= 1.0:
			return region
		if city.has_point(position) and region.type not in ["residential", "commercial"]:
			continue
		if score < best:
			best = score
			fallback = region
	return fallback

func chunk_key(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / CHUNK), floori(p.y / CHUNK))

func _bucket(key: Vector2i) -> Dictionary:
	if not _chunks.has(key):
		_chunks[key] = {"buildings": [], "roads": [], "containers": [], "landmarks": []}
	return _chunks[key]

func _index_data() -> void:
	for building: Dictionary in buildings:
		_bucket(chunk_key(Vector2(building.position.x, building.position.z))).buildings.append(building)
	for road: Dictionary in road_segments + paths:
		var rect: Rect2 = Rect2(road.a, Vector2.ZERO).expand(road.b).grow(6.0)
		var start: Vector2i = chunk_key(rect.position)
		var end: Vector2i = chunk_key(rect.end)
		for x in range(start.x, end.x + 1):
			for z in range(start.y, end.y + 1):
				_bucket(Vector2i(x, z)).roads.append(road)
	for container: Dictionary in containers.values():
		_bucket(chunk_key(Vector2(container.position.x, container.position.z))).containers.append(container)
	for landmark: Dictionary in landmarks:
		_bucket(chunk_key(Vector2(landmark.position.x, landmark.position.z))).landmarks.append(landmark)

func chunk_data(key: Vector2i) -> Dictionary:
	return _chunks.get(key, {"buildings": [], "roads": [], "containers": [], "landmarks": []})

func _distance_to_road(p: Vector2) -> float:
	var distance: float = INF
	var key: Vector2i = chunk_key(p)
	for x in range(key.x - 1, key.x + 2):
		for z in range(key.y - 1, key.y + 2):
			for segment: Dictionary in chunk_data(Vector2i(x, z)).roads:
				distance = minf(distance, p.distance_to(Geometry2D.get_closest_point_to_segment(p, segment.a, segment.b)))
	return distance

func _surface_passable(p: Vector2) -> bool:
	if not bounds.grow(-0.5).has_point(p):
		return false
	for cliff: Rect2 in cliffs:
		if cliff.grow(0.35).has_point(p):
			return false
	for body: Dictionary in water:
		if body.rect.has_point(p) and not _on_crossing(p):
			return false
	var building: Dictionary = building_at(p)
	if not building.is_empty():
		var local: Vector2 = p - Vector2(building.position.x, building.position.z)
		for wall: Dictionary in building.walls:
			if int(wall.floor) == 0 and wall.rect.grow(0.35).has_point(local):
				return false
	return true

func passable(p: Vector2) -> bool:
	if not _surface_passable(p):
		return false
	for tree: Vector3 in vegetation_data(chunk_key(p)):
		if p.distance_to(Vector2(tree.x, tree.z)) < 0.56:
			return false
	return true

func _on_crossing(p: Vector2) -> bool:
	for crossing: Dictionary in crossings:
		if crossing.rect.grow(-0.4).has_point(p):
			return true
	return false

func _base_clear(p: Vector2) -> bool:
	if not _surface_passable(p) or _distance_to_road(p) < 12.0:
		return false
	for building: Dictionary in buildings:
		var origin: Vector2 = Vector2(building.position.x, building.position.z)
		if Rect2(origin - building.size / 2.0, building.size).grow(6.0).has_point(p):
			return false
	for region: Dictionary in regions:
		if region.type in ["hospital", "security", "transport"] and p.distance_to(region.position) < float(region.radius):
			return false
	return true

func valid_base(p: Vector2) -> bool:
	if not _base_clear(p):
		return false
	var key: Vector2i = chunk_key(p)
	for x in range(key.x - 1, key.x + 2):
		for z in range(key.y - 1, key.y + 2):
			for tree: Vector3 in vegetation_data(Vector2i(x, z)):
				if p.distance_to(Vector2(tree.x, tree.z)) < 5.5:
					return false
	return true

func vegetation_data(key: Vector2i) -> Array[Vector3]:
	if _vegetation.has(key):
		return _vegetation[key]
	var trees: Array[Vector3] = []
	var rect: Rect2 = Rect2(Vector2(key) * CHUNK, Vector2.ONE * CHUNK)
	if not bounds.has_point(rect.get_center()) or city.has_point(rect.get_center()):
		_vegetation[key] = trees
		return trees
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = ("%d:trees:%d:%d" % [seed_value, key.x, key.y]).hash()
	var count: int = 12 if region_at(rect.get_center()).type == "forest" else 2
	if generation_version >= 2:
		count = 24 # Bounded candidates, accepted by continuous world-space density.
	for i in range(count):
		var p: Vector2 = rect.position + Vector2(rng.randf_range(4, 124), rng.randf_range(4, 124))
		if generation_version >= 2 and rng.randf() > tree_density(p):
			continue
		if not _base_clear(p):
			continue
		var clear: bool = true
		if generation_version >= 2:
			for tree: Vector3 in trees:
				if p.distance_to(Vector2(tree.x, tree.z)) < 5.0:
					clear = false
					break
		for point: Vector3 in returns:
			if p.distance_to(Vector2(point.x, point.z)) < 10.0:
				clear = false
				break
		if clear:
			trees.append(Vector3(p.x, height_at(p), p.y))
	_add_ford_groves(rect, trees)
	_vegetation[key] = trees
	return trees

func _add_ford_groves(chunk: Rect2, trees: Array[Vector3]) -> void:
	for crossing: Dictionary in crossings:
		if crossing.id != "river_ford":
			continue
		var ford: Rect2 = crossing.rect
		if not chunk.intersects(ford.grow(88.0)):
			return
		var rng := RandomNumberGenerator.new()
		rng.seed = ("%d:river-ford-groves" % seed_value).hash()
		for side: float in [-1.0, 1.0]:
			for offset: float in [-80.0, -73.0, -66.0, -52.0, -46.0, -39.0, -24.0, -18.0, 19.0, 25.0, 31.0, 49.0, 55.0, 62.0, 76.0, 82.0]:
				var setback := rng.randf_range(1.4, 10.0)
				var z := ford.get_center().y + offset + rng.randf_range(-2.8, 2.8)
				var bank_x := ford.position.x + RIVER_FORD_BANK_MARGIN if side < 0.0 else ford.end.x - RIVER_FORD_BANK_MARGIN
				var x := bank_x + side * setback
				var p := Vector2(x, z)
				if not chunk.grow(-0.8).has_point(p) or not _base_clear(p):
					continue
				if trees.any(func(tree: Vector3) -> bool: return p.distance_to(Vector2(tree.x, tree.z)) < 5.0):
					continue
				if returns.any(func(point: Vector3) -> bool: return p.distance_to(Vector2(point.x, point.z)) < 10.0):
					continue
				trees.append(Vector3(p.x, height_at(p), p.y))
		return

# The river is aligned to this grid, including both edges of the ford.
const BED_STEP := 4.0
const RIVER_LEVEL := 0.0225
const RIVER_FORD_BANK_MARGIN := 8.0
const FORD_Z := 1536.0
# West/east insets in metres, sampled every metre across the shallow crossing.
# Both ends join the rectangular deep-water barriers at zero inset.
const FORD_BANKS := [
	Vector2.ZERO, Vector2(1.8, 0.6), Vector2(2.6, 2.5), Vector2(1.1, 3.1),
	Vector2(0.7, 1.7), Vector2(0.9, 1.3), Vector2(1.6, 0.2), Vector2(0.4, 0.6),
	Vector2.ZERO, Vector2(0.2, 1.4), Vector2(1.2, 1.9), Vector2(2.4, 0.7),
	Vector2(1.3, 0.0), Vector2(1.6, 0.8), Vector2(0.5, 2.7), Vector2(0.6, 2.1), Vector2.ZERO
]

func ford_inset(z: float, west: bool) -> float:
	var row := z - FORD_Z + 8.0
	if row < 0.0 or row >= 16.0:
		return 0.0
	var i := floori(row)
	var banks: Vector2 = FORD_BANKS[i].lerp(FORD_BANKS[i + 1], row - i)
	return banks.x if west else banks.y

func _bed_vertex(p: Vector2, river: Dictionary) -> float:
	var rect: Rect2 = river.rect
	var bank := minf(p.x - rect.position.x, rect.end.x - p.x)
	var drop := 2.4
	for crossing: Dictionary in crossings:
		if crossing.water == river.id and crossing.type == "shallow":
			var ford: Rect2 = crossing.rect
			var distance := maxf(ford.position.y - p.y, p.y - ford.end.y)
			# Level shelf for the exposed sediment, shared by collision and height queries.
			if distance <= 0.0 and bank <= BED_STEP:
				return 0.0
			drop = lerpf(0.30, drop, smoothstep(0.0, 12.0, distance))
			break
	return -drop * smoothstep(0.0, 16.0, bank)

func river_bed_at(p: Vector2, river: Dictionary) -> float:
	# Match the diagonal in StreamedEnvironment, even between grid vertices.
	var origin := (p / BED_STEP).floor() * BED_STEP
	var uv := (p - origin) / BED_STEP
	var b := _bed_vertex(origin + Vector2.RIGHT * BED_STEP, river)
	var c := _bed_vertex(origin + Vector2.DOWN * BED_STEP, river)
	if uv.x + uv.y <= 1.0:
		return _bed_vertex(origin, river) * (1.0 - uv.x - uv.y) + b * uv.x + c * uv.y
	return _bed_vertex(origin + Vector2.ONE * BED_STEP, river) * (uv.x + uv.y - 1.0) + b * (1.0 - uv.y) + c * (1.0 - uv.x)

func river_depth_at(p: Vector2) -> float:
	for river: Dictionary in water:
		if river.type == "river" and river.rect.has_point(p):
			var rect: Rect2 = river.rect
			if minf(p.x - rect.position.x, rect.end.x - p.x) < ford_inset(p.y, p.x < rect.get_center().x):
				return 0.0
			return RIVER_LEVEL - river_bed_at(p, river)
	return 0.0

func height_at(p: Vector2) -> float:
	for river: Dictionary in water:
		if river.type == "river" and river.rect.has_point(p):
			# Navigation and save validation use the walkable deck, not the bottom.
			for crossing: Dictionary in crossings:
				if crossing.type == "bridge" and crossing.water == river.id and crossing.rect.has_point(p):
					return 0.0
			return river_bed_at(p, river)
	# Same 16m triangles used by the streamed terrain collision, including off-grid samples.
	var base: Vector2 = (p / 16.0).floor() * 16.0
	var t: Vector2 = (p - base) / 16.0
	# Streamed mesh vertices are exactly on this grid, including shared chunk edges.
	# They need only one height evaluation; off-grid queries need only their triangle.
	if t == Vector2.ZERO:
		return _height_sample(base)
	var b: float = _height_sample(base + Vector2(16, 0))
	var c: float = _height_sample(base + Vector2(0, 16))
	if t.x + t.y <= 1.0:
		var a: float = _height_sample(base)
		return a + (b - a) * t.x + (c - a) * t.y
	var d: float = _height_sample(base + Vector2(16, 16))
	return d + (c - d) * (1.0 - t.x) + (b - d) * (1.0 - t.y)

func _height_sample(p: Vector2) -> float:
	# Authored parcels remain level, including farms on otherwise rolling peripheral terrain.
	var key: Vector2i = chunk_key(p)
	for x in range(key.x - 1, key.x + 2):
		for z in range(key.y - 1, key.y + 2):
			for building: Dictionary in chunk_data(Vector2i(x, z)).buildings:
				var center: Vector2 = Vector2(building.position.x, building.position.z)
				if Rect2(center - building.size * 0.5, building.size).grow(24.0).has_point(p):
					return 0.0
	var outside: float = maxf(absf(p.x - city.get_center().x) - city.size.x * 0.5, absf(p.y - city.get_center().y) - city.size.y * 0.5)
	var fade: float = smoothstep(32.0, 320.0, outside) * smoothstep(16.0, 64.0, _distance_to_road(p))
	for body: Dictionary in water:
		if body.rect.grow(48.0).has_point(p):
			return 0.0
	return fade * (3.0 + 2.0 * sin(p.x / 260.0) * cos(p.y / 310.0))

func _line_clear(a: Vector2, b: Vector2) -> bool:
	var steps: int = maxi(1, ceili(a.distance_to(b) / 0.35))
	for i in range(steps + 1):
		if not passable(a.lerp(b, float(i) / steps)):
			return false
	return true

func _road_access(p: Vector2) -> Array[Vector2]:
	var candidates: Array[Vector2] = roads.duplicate()
	candidates.sort_custom(func(a: Vector2, b: Vector2): return p.distance_squared_to(a) < p.distance_squared_to(b))
	var result: Array[Vector2] = []
	for i in range(mini(12, candidates.size())):
		if not local_route(p, candidates[i]).is_empty():
			result.append(candidates[i])
			break
	return result

func route_exists(from: Vector2, to: Vector2) -> bool:
	if not passable(from) or not passable(to):
		return false
	if from.distance_to(to) < 240.0 and not local_route(from, to).is_empty():
		return true
	var starts: Array[Vector2] = _road_access(from)
	var goals: Array[Vector2] = _road_access(to)
	var queue: Array[Vector2] = starts.duplicate()
	var seen: Dictionary = {}
	for p: Vector2 in starts:
		seen[p] = true
	var cursor: int = 0
	while cursor < queue.size():
		var at: Vector2 = queue[cursor]
		cursor += 1
		if goals.has(at):
			return true
		for next: Vector2 in _road_nodes[at]:
			# This is the authored arterial graph, not arbitrary straight-line travel:
			# parcels/cliffs exclude it, every river intersection has a bridge, and trees
			# reserve its verges. Only endpoint access needs fine obstacle-aware search.
			if not seen.has(next):
				seen[next] = true
				queue.append(next)
	return false

func _build_paths() -> void:
	# Narrow cut-throughs belong to scenery/navigation metadata, not disconnected arterial graph nodes.
	for i in range(_rng.randi_range(12, 28)):
		var block: Vector2 = city.position + Vector2(_rng.randi_range(0, 19), _rng.randi_range(0, 15)) * CHUNK
		var a: Vector2 = block + Vector2(64, 0)
		var b: Vector2 = block + Vector2(64, 128)
		var corridor: Rect2 = Rect2(a, Vector2.ZERO).expand(b).grow(2.0)
		var clear: bool = true
		for building: Dictionary in buildings:
			var at: Vector2 = Vector2(building.position.x, building.position.z)
			if Rect2(at - building.size * 0.5, building.size).intersects(corridor):
				clear = false
				break
		if clear:
			paths.append({"a": a, "b": b, "width": 3.0, "type": "alley"})
	if _rng.randf() < 0.7:
		paths.append({"a": Vector2(-2816, -1792), "b": Vector2(-2560, -1792), "width": 3.0, "type": "trail"})
	if _rng.randf() < 0.7:
		paths.append({"a": Vector2(0, 2688), "b": Vector2(512, 2688), "width": 3.0, "type": "trail"})

func _build_crossings() -> void:
	for body: Dictionary in water:
		if body.type != "river":
			continue
		for z: float in [-2560.0, 0.0, 2560.0]:
			crossings.append({"id": "%s_bridge_%d" % [body.id, int(z)], "type": "bridge", "water": body.id,
				"rect": Rect2(body.rect.position.x - 8, z - 5, body.rect.size.x + 16, 10)})
		crossings.append({"id": "river_ford", "type": "shallow", "water": body.id,
			"rect": Rect2(body.rect.position.x - RIVER_FORD_BANK_MARGIN, FORD_Z - 8.0, body.rect.size.x + 2.0 * RIVER_FORD_BANK_MARGIN, 16)})

func _refine_alleys() -> void:
	var seen: Dictionary = {}
	var kept: Array[Dictionary] = []
	for path: Dictionary in paths:
		if path.type != "alley":
			kept.append(path)
			continue
		var key: String = str(path.a) + ":" + str(path.b) if path.a < path.b else str(path.b) + ":" + str(path.a)
		if seen.has(key) or not _street_at(path.a) or not _street_at(path.b):
			continue
		seen[key] = true
		kept.append(path)
	paths = kept

func _street_at(p: Vector2) -> bool:
	for road: Dictionary in road_segments:
		if p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p, road.a, road.b)) < 0.0001:
			return true
	return false

func _wall(building: Dictionary, rect: Rect2, floor: int) -> void:
	building.walls.append({"rect": rect, "floor": floor})

func _door_wall(building: Dictionary, a: Vector2, b: Vector2, door: float, floor: int) -> void:
	# One authored opening at the center, always 2.4m wide or wider.
	var delta: Vector2 = b - a
	var length: float = delta.length()
	var along: Vector2 = delta / length
	var part: float = (length - door) * 0.5
	var thickness: Vector2 = Vector2(0.3, 0) if absf(delta.y) > 0 else Vector2(0, 0.3)
	for start: Vector2 in [a, a + along * (part + door)]:
		_wall(building, Rect2(start - thickness * 0.5, along * part + thickness), floor)

func _authored_solids(building: Dictionary) -> void:
	var half: Vector2 = building.size * 0.5
	for floor: int in range(int(building.floors)):
		_wall(building, Rect2(-half.x, -half.y, building.size.x, 0.3), floor)
		_wall(building, Rect2(-half.x, -half.y, 0.3, building.size.y), floor)
		_wall(building, Rect2(half.x - 0.3, -half.y, 0.3, building.size.y), floor)
		_door_wall(building, Vector2(-half.x, half.y - 0.15), Vector2(half.x, half.y - 0.15), 4.0, floor)
		for room: Dictionary in building.rooms:
			if int(room.floor) != floor or str(room.id).begins_with("hall"):
				continue
			var r: Rect2 = room.rect
			if building.type == "hospital":
				# Wards open onto the central spine. North/south cross halls access the stairs.
				var door_x: float = r.end.x if r.get_center().x < 0 else r.position.x
				_door_wall(building, Vector2(door_x, r.position.y), Vector2(door_x, r.end.y), 3.0, floor)
				_wall(building, Rect2(r.position.x, r.position.y, r.size.x, 0.3), floor)
				_wall(building, Rect2(r.position.x, r.end.y - 0.3, r.size.x, 0.3), floor)
				var rear: float = r.position.x if r.get_center().x < 0 else r.end.x - 0.3
				_wall(building, Rect2(rear, r.position.y, 0.3, r.size.y), floor)
			else:
				# Back rooms open south into the shared living/sales/work hall.
				if r.get_center().y < 0:
					_door_wall(building, Vector2(r.position.x, r.end.y), Vector2(r.end.x, r.end.y), 2.8, floor)
					_wall(building, Rect2(r.position.x, r.position.y, 0.3, r.size.y), floor)
					_wall(building, Rect2(r.end.x - 0.3, r.position.y, 0.3, r.size.y), floor)
		if floor == 0 or building.type != "hospital":
			building.slabs.append({"rect": Rect2(-half, building.size), "floor": floor})
		else:
			# Never cap the stairwell with an upper-floor slab.
			for slab: Rect2 in [Rect2(-19, -24, 43, 48), Rect2(-24, -24, 5, 8), Rect2(-24, 16, 5, 8)]:
				building.slabs.append({"rect": slab, "floor": floor})

func building_at(p: Vector2) -> Dictionary:
	var key: Vector2i = chunk_key(p)
	for x in range(key.x - 1, key.x + 2):
		for z in range(key.y - 1, key.y + 2):
			for building: Dictionary in chunk_data(Vector2i(x, z)).buildings:
				var center: Vector2 = Vector2(building.position.x, building.position.z)
				if Rect2(center - building.size * 0.5, building.size).grow(0.5).has_point(p):
					return building
	return {}

func room_at(p: Vector3) -> Dictionary:
	var building: Dictionary = building_at(Vector2(p.x, p.z))
	if building.is_empty():
		return {}
	var local: Vector2 = Vector2(p.x - building.position.x, p.z - building.position.z)
	var floor: int = floori((p.y + 0.25) / FLOOR_HEIGHT)
	for room: Dictionary in building.rooms:
		if int(room.floor) == floor and room.rect.has_point(local):
			return room
	return {}

func refill_contents(id: String, cycle: int) -> Dictionary:
	if not containers.has(id) or cycle < 0:
		push_error("Unknown container or negative refill cycle: %s / %d" % [id, cycle])
		return {}
	var container: Dictionary = containers[id]
	if cycle == 0:
		return container.contents.duplicate(true)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = ("%d:%s:%d" % [seed_value, id, cycle]).hash()
	if id == "hospital_cure":
		return {"cure": 1, "medicine": rng.randi_range(1, 3)}
	if container.kind == "medical":
		var contents: Dictionary = {"medicine": rng.randi_range(1, 3), "water": 1}
		if rng.randf() < 0.1:
			contents["cure"] = 1
		return contents
	if container.kind == "pantry":
		var supplies: Dictionary = {"food": rng.randi_range(1, 3), "water": rng.randi_range(1, 2)}
		_add_map_materials(supplies, id, str(container.district), str(container.kind))
		return supplies
	var contents: Dictionary = {"scrap": rng.randi_range(1, 4)}
	if str(container.district).begins_with("security"):
		contents["ammo"] = rng.randi_range(2, 5)
	_add_map_materials(contents, id, str(container.district), str(container.kind))
	return contents

func local_route(from: Vector2, to: Vector2) -> PackedVector2Array:
	if not passable(from) or not passable(to):
		return PackedVector2Array()
	if _line_clear(from, to):
		return PackedVector2Array([from, to])
	if from.distance_to(to) > 256.0:
		return PackedVector2Array()
	var area: Rect2 = Rect2(from, Vector2.ZERO).expand(to).grow(32.0)
	var grid: AStarGrid2D = AStarGrid2D.new()
	var begin: Vector2i = Vector2i(area.position.floor())
	var end: Vector2i = Vector2i(area.end.ceil())
	grid.region = Rect2i(begin, end - begin + Vector2i.ONE)
	grid.cell_size = Vector2.ONE
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	grid.update()
	for x in range(begin.x, end.x + 1):
		for z in range(begin.y, end.y + 1):
			grid.set_point_solid(Vector2i(x, z), not passable(Vector2(x, z)))
	var a: Vector2i = Vector2i(from.round())
	var b: Vector2i = Vector2i(to.round())
	if grid.is_point_solid(a) or grid.is_point_solid(b):
		return PackedVector2Array()
	var result: PackedVector2Array = grid.get_point_path(a, b)
	if result.is_empty():
		return result
	result.insert(0, from)
	result.append(to)
	# Fine edges must not jump across a thin wall between two free cell centers.
	for i in range(result.size() - 1):
		if not _line_clear(result[i], result[i + 1]):
			return PackedVector2Array()
	return result

func to_dict() -> Dictionary:
	var result: Dictionary = {"seed": seed_value, "size": SIZE, "city": city, "regions": regions.duplicate(true), "buildings": buildings.duplicate(true),
		"containers": containers.duplicate(true), "roads": roads.duplicate(), "road_segments": road_segments.duplicate(true), "paths": paths.duplicate(true),
		"returns": returns.duplicate(), "water": water.duplicate(true), "crossings": crossings.duplicate(true), "cliffs": cliffs.duplicate()}
	if generation_version >= 2:
		result["generation_version"] = generation_version
	if generation_version >= 4:
		result["landmarks"] = landmarks.duplicate(true)
	return result
