extends Node
## Inspection-local rain and ventilation approximation. No global weather or water ownership.
const CAPACITY_LITRES := 1.5
const INGRESS_RATE := 0.006
const DRY_RATE := 0.002
var house: Node3D
var zones: Array[Dictionary] = []
var rooms: Dictionary = {}
var rain: float = 0.0
var wind := Vector2.ZERO
var elapsed: float = 0.0
var received_litres: float = 0.0
var evaporated_litres: float = 0.0
var overflow_litres: float = 0.0

static func install(residence: Node3D, weathering: Node) -> Node:
	var existing: Node = residence.get_node_or_null("IndoorClimate")
	if existing != null:
		return existing
	var controller = load("res://codigo/mundo/residencial/residential_indoor_climate.gd").new()
	controller.name = "IndoorClimate"
	residence.add_child(controller)
	controller.build(residence,weathering)
	return controller

func build(residence: Node3D, weathering: Node) -> void:
	house = residence
	for key: String in weathering.room_levels:
		rooms[key] = {"humidity":0.40,"ventilation":0.0}
	for window in house.get_node("WindowAssemblies").get_children():
		var center: Vector3 = house.to_local(window.global_position)
		var normal: Vector3 = (house.global_basis.inverse()*window.global_basis.z).normalized()
		var floor_name: String = "Garage" if center.x > 13.0 else window.floor_name
		var room: String = weathering.room_at(floor_name,center-normal*0.42)
		if room.is_empty():
			room = weathering.room_at(floor_name,center-normal*0.85)
		var surface := StandardMaterial3D.new()
		surface.albedo_color = Color(0.23,0.28,0.29,0.0)
		surface.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		surface.roughness = 0.18
		surface.metallic_specular = 0.48
		zones.append({"window":window,"center":center,"normal":normal,"room":room,"water":0.0,"surface":surface,"visual":null,"floor":floor_name,"area":0.0})
	# Assign each actual floor board to the closest eligible aperture. No overlap,
	# no overlays crossing walls, no invented floor across the stair opening.
	var builders: Array[SurfaceTool] = []
	for zone in zones:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_material(zone.surface)
		builders.append(st)
	for board: Dictionary in weathering.boards:
		var mesh: MeshInstance3D = board.mesh
		var point: Vector3 = house.to_local(mesh.global_position)
		var best: int = -1
		var best_distance: float = INF
		for i: int in range(zones.size()):
			var zone: Dictionary = zones[i]
			if zone.room != board.room or zone.room.is_empty():
				continue
			var offset: Vector3 = point-zone.center
			offset.y = 0.0
			var inward: float = -offset.dot(zone.normal)
			var lateral: float = absf(offset.dot(Vector3.UP.cross(zone.normal)))
			if inward < 0.14 or inward > 1.65 or lateral > zone.window.width*0.5+0.42:
				continue
			if offset.length_squared() < best_distance:
				best = i
				best_distance = offset.length_squared()
		if best < 0:
			continue
		var size: Vector3 = mesh.mesh.size
		var zone: Dictionary = zones[best]
		var footprint := Rect2(Vector2(point.x-size.x*0.5,point.z-size.z*0.5),Vector2(size.x,size.z))
		var room_bounds: Rect2 = weathering.ROOMS[board.room][1]
		room_bounds.position += Vector2(2,-9)
		footprint = footprint.intersection(room_bounds.grow(-0.075))
		var n := Vector2(zone.normal.x,zone.normal.z)
		var center_2d := Vector2(zone.center.x,zone.center.z)-n*0.895
		var lateral_limit: float = zone.window.width*0.5+0.42
		var half_size := Vector2(0.755,lateral_limit) if absf(n.x)>0.5 else Vector2(lateral_limit,0.755)
		footprint = footprint.intersection(Rect2(center_2d-half_size,half_size*2.0))
		if footprint.get_area() <= 0.00001:
			continue
		var y: float = point.y+size.y*0.5+0.0015
		var a := Vector3(footprint.position.x,y,footprint.position.y)
		var b := Vector3(footprint.end.x,y,footprint.position.y)
		var c := Vector3(footprint.end.x,y,footprint.end.y)
		var d := Vector3(footprint.position.x,y,footprint.end.y)
		for v: Vector3 in [a,b,c,a,c,d]:
			builders[best].set_normal(Vector3.UP)
			builders[best].add_vertex(v)
		zones[best].area += footprint.get_area()
	for i: int in range(zones.size()):
		var zone: Dictionary = zones[i]
		if zone.area <= 0.0:
			continue
		var mesh := MeshInstance3D.new()
		mesh.name = "WindowWetFloor"
		mesh.mesh = builders[i].commit()
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mesh.hide()
		house.get_node("Interior/"+zone.floor).add_child(mesh,true)
		zone.visual = mesh
	set_process(true)

func set_weather(rainfall: float, airflow: Vector2) -> bool:
	if not is_finite(rainfall) or not airflow.is_finite():
		return false
	rain = clampf(rainfall,0.0,1.0)
	wind = airflow.limit_length(1.0)
	return true

func aperture(window: Node3D) -> float:
	if window.broken:
		return 0.82
	return clampf(absf(sin(window.sash.rotation.x)),0.0,1.0)*0.72

func advance(delta: float) -> void:
	if not is_finite(delta) or delta < 0.0:
		return
	elapsed += delta
	var ventilation: Dictionary = {}
	var moisture: Dictionary = {}
	for key: String in rooms:
		ventilation[key] = 0.0
		moisture[key] = 0.0
	for zone: Dictionary in zones:
		var window: Node3D = zone.window
		var opening: float = aperture(window)
		var direction := Vector2(zone.normal.x,zone.normal.z)
		# Wind vector points in the direction air travels.
		var exposure: float = maxf(0.0,-wind.dot(direction))
		var exchange: float = opening*(0.12+0.88*absf(wind.dot(direction)))
		if not zone.room.is_empty():
			ventilation[zone.room] += exchange
		window.apply_breeze(exchange*wind.length(),elapsed)
		var incoming: float = rain*opening*(0.06+0.94*exposure)*window.width*window.height*INGRESS_RATE*delta
		var drying: float = minf(zone.water+incoming,DRY_RATE*(1.0-rain*0.7)*(0.3+exchange)*delta)
		received_litres += incoming
		evaporated_litres += drying
		var remaining: float = zone.water+incoming-drying
		overflow_litres += maxf(0.0,remaining-CAPACITY_LITRES)
		zone.water = minf(CAPACITY_LITRES,remaining)
		var wetness: float = zone.water/CAPACITY_LITRES
		if not zone.room.is_empty():
			moisture[zone.room] = maxf(moisture[zone.room],wetness)
		if is_instance_valid(zone.visual):
			zone.surface.albedo_color.a = wetness*0.48
			zone.visual.visible = wetness > 0.005
	for key: String in rooms:
		var room: Dictionary = rooms[key]
		room.ventilation = clampf(ventilation[key],0.0,1.0)
		var ambient: float = 0.40+rain*0.35
		var target: float = clampf(ambient+moisture[key]*0.22,0.0,1.0)
		room.humidity = lerpf(room.humidity,target,1.0-exp(-delta*(0.002+room.ventilation*0.018)))

func stored_litres() -> float:
	var total: float = 0.0
	for zone: Dictionary in zones:
		total += zone.water
	return total

func _process(delta: float) -> void:
	advance(delta)
