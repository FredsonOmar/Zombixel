extends Node
## Optional, reversible inspection weathering. Surface-only, no geometry or collision edits.
const ROOMS: Dictionary = {
	"kitchen": ["GroundFloor", Rect2(0.22,0.22,5.38,4.08),0.64],
	"dining": ["GroundFloor", Rect2(5.60,0.22,5.18,4.08),0.28],
	"living": ["GroundFloor", Rect2(0.22,4.30,4.18,6.48),0.40],
	"hall": ["GroundFloor", Rect2(4.40,4.30,3.60,6.48),0.48],
	"bath_ground": ["GroundFloor", Rect2(8.0,4.30,2.78,3.10),0.82],
	"laundry": ["GroundFloor", Rect2(8.0,7.40,2.78,3.38),0.92],
	"bedroom_two": ["UpperFloor", Rect2(0.22,0.22,4.18,4.08),0.22],
	"bedroom_three": ["UpperFloor", Rect2(6.10,0.22,4.68,4.08),0.30],
	"bedroom_main": ["UpperFloor", Rect2(0.22,4.30,4.18,6.48),0.36],
	"upper_hall": ["UpperFloor", Rect2(4.40,0.22,3.60,10.56),0.50],
	"bath_upper": ["UpperFloor", Rect2(8.0,4.30,2.78,3.10),0.78],
	"linen": ["UpperFloor", Rect2(8.0,7.40,2.78,3.38),0.55],
	"garage": ["Garage", Rect2(6.22,11.22,6.56,6.56),0.88],
}
const PROFILES: Array[float] = [0.0,0.45,1.0]
var profile: int = 0
var room_levels: Dictionary = {}
var house: Node3D
var patches: Array[Dictionary] = []
var boards: Array[Dictionary] = []
var floor_materials: Dictionary = {}
var patch_textures: Dictionary = {}
var dust_texture: ImageTexture
var seed_value: int = 3711

static func install(residence: Node3D, seed_: int = 3711) -> Node:
	var existing: Node = residence.get_node_or_null("RoomWeathering")
	if existing != null:
		return existing
	var controller = load("res://codigo/mundo/residencial/residential_room_weathering.gd").new()
	controller.name = "RoomWeathering"
	residence.add_child(controller)
	controller.build(residence,seed_)
	return controller

func room_at(floor_name: String, point: Vector3) -> String:
	var planar := Vector2(point.x-2.0,point.z+9.0)
	# Check the narrower rooms before the L-shaped upper hall.
	for key: String in ROOMS:
		if key == "upper_hall":
			continue
		var room: Array = ROOMS[key]
		if room[0] == floor_name and room[1].has_point(planar):
			return key
	if floor_name == "UpperFloor" and ROOMS["upper_hall"][1].has_point(planar):
		return "upper_hall"
	return ""

func build(residence: Node3D, seed_: int) -> void:
	house = residence
	seed_value = seed_
	for key: String in ROOMS:
		room_levels[key] = ROOMS[key][2]
	for kind: String in ["damp","peel","crack"]:
		patch_textures[kind] = make_patch(kind)
	dust_texture = make_dust()
	var interior: Node3D = house.get_node("Interior")
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for floor_name: String in ["GroundFloor","UpperFloor","Garage"]:
		var floor: Node3D = interior.get_node(floor_name)
		# Snapshot meshes before creating weathering children.
		for node: MeshInstance3D in floor.find_children("*","MeshInstance3D",true,false):
			if not node.mesh is BoxMesh:
				continue
			if str(node.name).begins_with("InnerPlaster") or str(node.name).begins_with("Partition"):
				wall_patches(node,floor_name,rng)
			elif node.get_parent().has_meta("area"):
				var key: String = room_at(floor_name,house.to_local(node.global_position))
				if not key.is_empty():
					boards.append({"mesh":node,"room":key,"original":node.material_override,"base":node.mesh.material})
	set_profile(0)

func wall_patches(wall: MeshInstance3D, floor_name: String, rng: RandomNumberGenerator) -> void:
	var size: Vector3 = wall.mesh.size
	var along_x: bool = size.x > size.z
	var length: float = size.x if along_x else size.z
	var depth: float = size.z if along_x else size.x
	if length < 0.35 or size.y < 0.40:
		return
	var floor_y: float = 3.22 if floor_name == "UpperFloor" else 0.25 if floor_name == "Garage" else 0.30
	var bottom: float = house.to_local(wall.global_position).y-size.y*0.5
	for sign_: float in [-1.0,1.0]:
		var normal := Vector3(0,0,sign_) if along_x else Vector3(sign_,0,0)
		var tangent: Vector3 = Vector3.UP.cross(normal)
		var count: int = clampi(ceili(length/1.9),1,6)
		for index: int in range(count):
			var span: float = length/float(count)
			var width: float = minf(span*0.78,rng.randf_range(0.46,1.18))
			var height: float = minf(size.y*0.68,rng.randf_range(0.46,1.25))
			var offset: float = -length*0.5+span*(float(index)+0.5)
			var y: float = -size.y*0.5+height*0.5+0.025
			if bottom-floor_y > 0.25 or index % 3 == 2:
				y = clampf(rng.randf_range(-size.y*0.3,size.y*0.3),-size.y*0.5+height*0.5+0.02,size.y*0.5-height*0.5-0.02)
			var center: Vector3 = tangent*offset+Vector3.UP*y+normal*(depth*0.5+0.002)
			var sample: Vector3 = house.to_local(wall.to_global(center+normal*0.18))
			var key: String = room_at(floor_name,sample)
			if key.is_empty():
				continue
			var kind: String = ["damp","peel","crack"][posmod(index+rng.randi_range(0,2),3)]
			if key in ["bath_ground","bath_upper","laundry","garage"] and index % 2 == 0:
				kind = "damp"
			var decal := MeshInstance3D.new()
			decal.name = "WeatherPatch"
			var quad := QuadMesh.new()
			quad.size = Vector2(width,height)
			decal.mesh = quad
			decal.position = center
			decal.basis = Basis(tangent,Vector3.UP,normal)
			decal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var surface := StandardMaterial3D.new()
			surface.albedo_texture = patch_textures[kind]
			surface.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			surface.roughness = 0.95
			surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			surface.cull_mode = BaseMaterial3D.CULL_BACK
			decal.material_override = surface
			wall.add_child(decal,true)
			patches.append({"mesh":decal,"surface":surface,"room":key,"kind":kind,"weight":rng.randf_range(0.55,0.90),"wall":wall})

func make_patch(kind: String) -> ImageTexture:
	const N := 128
	var img := Image.create_empty(N,N,false,Image.FORMAT_RGBA8)
	var noise := FastNoiseLite.new()
	noise.seed = seed_value + {"damp":11,"peel":29,"crack":47}[kind]
	noise.frequency = 0.07
	noise.fractal_octaves = 4
	for y: int in range(N):
		for x: int in range(N):
			var u: float = float(x)/float(N-1)*2.0-1.0
			var v: float = float(y)/float(N-1)*2.0-1.0
			var n: float = noise.get_noise_2d(x,y)
			var edge: float = clampf((1.0-maxf(absf(u),absf(v)))*7.0,0.0,1.0)
			var alpha: float = 0.0
			var color := Color("716c50")
			if kind == "damp":
				var radial: float = 1.0-sqrt(u*u*0.9+v*v*0.8)
				alpha = clampf((radial+n*0.5-0.12)*1.7,0.0,1.0)*0.72
				color = Color("77745b").lerp(Color("535c45"),clampf(n+0.5,0.0,1.0))
			elif kind == "peel":
				var island: float = 1.0-sqrt(u*u+v*v)+n*0.9
				alpha = smoothstep(0.23,0.30,island)*0.86
				color = Color("a99980").lerp(Color("746b5d"),smoothstep(0.28,0.37,island)*0.5)
			else:
				var line: float = 0.18*sin(v*7.0)+0.09*sin(v*19.0)+0.045*sin(v*41.0)
				var distance: float = absf(u-line)
				if v > -0.15:
					distance = minf(distance,absf(u-line-(v+0.15)*0.62))
				alpha = (1.0-smoothstep(0.009,0.035,distance))*0.87
				color = Color("5b5144")
			color.a = alpha*edge
			img.set_pixel(x,y,color)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func make_dust() -> ImageTexture:
	var image := Image.create_empty(64,64,false,Image.FORMAT_RGB8)
	var noise := FastNoiseLite.new()
	noise.seed = seed_value+89
	noise.frequency = 0.09
	noise.fractal_octaves = 4
	for y: int in range(64):
		for x: int in range(64):
			var dust: float = clampf(0.87+noise.get_noise_2d(x,y)*0.15,0.72,1.0)
			image.set_pixel(x,y,Color(dust,dust*0.985,dust*0.96))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)

func set_profile(value: int) -> bool:
	if value < 0 or value >= PROFILES.size():
		return false
	profile = value
	refresh()
	return true

func set_room_level(key: String, value: float) -> bool:
	if not room_levels.has(key) or not is_finite(value):
		return false
	room_levels[key] = clampf(value,0.0,1.0)
	refresh()
	return true

func severity(key: String) -> float:
	return PROFILES[profile]*room_levels.get(key,0.0)

func refresh() -> void:
	for patch: Dictionary in patches:
		var strength: float = severity(patch.room)*patch.weight
		patch.mesh.visible = strength > 0.015
		patch.surface.albedo_color = Color(1,1,1,strength)
	for board: Dictionary in boards:
		var level: int = roundi(severity(board.room)*8.0)
		if level == 0 or not board.base is StandardMaterial3D:
			board.mesh.material_override = board.original
			continue
		var id: String = str(board.base.get_instance_id())+":"+str(level)
		if not floor_materials.has(id):
			var surface: StandardMaterial3D = board.base.duplicate()
			var amount: float = float(level)/8.0
			surface.albedo_color = surface.albedo_color.lerp(Color("8b8474"),amount*0.28)
			surface.roughness = lerpf(surface.roughness,1.0,amount*0.55)
			surface.albedo_texture = dust_texture
			surface.uv1_triplanar = true
			surface.uv1_world_triplanar = true
			floor_materials[id] = surface
		board.mesh.material_override = floor_materials[id]
