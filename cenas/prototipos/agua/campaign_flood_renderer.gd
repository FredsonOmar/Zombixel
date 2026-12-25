extends Node3D
## Experimental resident-only render adapter. One shared field, including both sides of seams.
const WATER := preload("res://cenas/prototipos/agua/campaign_flood_surface.gdshader")
const GROUND := preload("res://cenas/prototipos/agua/campaign_flood_ground.gdshader")
var grid: RefCounted
var field: Image
var texture: ImageTexture
var water_mat: ShaderMaterial
var ground_mat: ShaderMaterial
var chunks: Dictionary = {}
var clock := 0.0

func setup(model: RefCounted) -> void:
	grid=model
	field=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGBAF)
	texture=ImageTexture.create_from_image(field)
	water_mat=ShaderMaterial.new()
	water_mat.shader=WATER
	water_mat.set_shader_parameter("state_field",texture)
	water_mat.set_shader_parameter("grid_size",Vector2(grid.size))
	ground_mat=ShaderMaterial.new()
	ground_mat.shader=GROUND
	ground_mat.set_shader_parameter("state_field",texture)
	ground_mat.set_shader_parameter("gravel",load("res://assets/residential_quality/textures/gravel/gravel_diff_1k.jpg"))
	ground_mat.set_shader_parameter("grass",load("res://assets/residential_quality/textures/grass_path_2/grass_path_2_diff_1k.jpg"))
	refresh_field()

func refresh_field() -> void:
	for i in range(grid.water.size()):
		field.set_pixel(i%grid.size.x,i/grid.size.x,Color(grid.water[i]/grid.AREA,grid.wetness[i],grid.surface_bed(i),float(grid.solid[i])))
	texture.update(field)

func set_resident(keys: Array) -> void:
	grid.set_resident(keys)
	for key in chunks.keys():
		if not grid.resident.has(key):
			chunks[key].free()
			chunks.erase(key)
	for key: Vector2i in grid.resident.keys():
		if not chunks.has(key):
			_build_chunk(key)

func _build_chunk(key: Vector2i) -> void:
	var holder := Node3D.new()
	holder.name="FloodPatch_%d_%d"%[key.x,key.y]
	add_child(holder)
	chunks[key]=holder
	var window := Rect2(grid.origin,Vector2(grid.size)*grid.DX)
	var patch := window.intersection(Rect2(Vector2(key)*grid.layout.CHUNK,Vector2.ONE*grid.layout.CHUNK))
	var ground := MeshInstance3D.new()
	ground.mesh=_mesh(patch,false)
	ground.material_override=ground_mat
	holder.add_child(ground)
	var water := MeshInstance3D.new()
	water.mesh=_mesh(patch,true)
	water.material_override=water_mat
	water.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	water.extra_cull_margin=5.0
	holder.add_child(water)
	var wall_mat := StandardMaterial3D.new()
	wall_mat.albedo_color=Color(0.50,0.43,0.35)
	wall_mat.roughness=0.92
	# Use the actual campaign floor-zero wall rectangles; clipped to resident window.
	for b: Dictionary in grid.layout.buildings:
		var center := Vector2(b.position.x,b.position.z)
		if not Rect2(center-b.size*0.5,b.size).grow(1.0).intersects(patch):
			continue
		for wall: Dictionary in b.walls:
			if int(wall.floor)!=0:
				continue
			var rect := Rect2(center+wall.rect.position,wall.rect.size).intersection(patch)
			if not rect.has_area():
				continue
			var instance := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size=Vector3(rect.size.x,grid.layout.FLOOR_HEIGHT,rect.size.y)
			instance.mesh=box
			var at: Vector2 = rect.get_center()-grid.origin
			instance.position=Vector3(at.x,grid.layout.FLOOR_HEIGHT*0.5,at.y)
			instance.material_override=wall_mat
			holder.add_child(instance)

var fast_base_mesh:=true

func _mesh(patch: Rect2,liquid: bool) -> ArrayMesh:
	var step: float=grid.DX*0.5
	var nx := roundi(patch.size.x/step)
	var nz := roundi(patch.size.y/step)
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var extent: Vector2=Vector2(grid.size)*grid.DX
	if liquid and fast_base_mesh:
		verts.resize((nx+1)*(nz+1))
		uvs.resize(verts.size())
		colors.resize(verts.size())
		colors.fill(Color.WHITE)
		indices.resize(nx*nz*6)
		for z in range(nz+1):
			for x in range(nx+1):
				var p: Vector2=patch.position+Vector2(x,z)*step-grid.origin
				var i:=z*(nx+1)+x
				verts[i]=Vector3(p.x,0.0,p.y)
				uvs[i]=p/extent
		for z in nz:
			for x in nx:
				var a:=z*(nx+1)+x
				var b:=a+1
				var c:=a+nx+1
				var d:=c+1
				var i:=(z*nx+x)*6
				indices[i]=a
				indices[i+1]=b
				indices[i+2]=c
				indices[i+3]=b
				indices[i+4]=d
				indices[i+5]=c
	else:
		# Ground vertex heights are sampled from the campaign's terrain, not invented.
		for z in range(nz+1):
			for x in range(nx+1):
				var world := patch.position+Vector2(x,z)*step
				var p: Vector2=world-grid.origin
				verts.append(Vector3(p.x,0.0 if liquid else grid.layout.height_at(world),p.y))
				uvs.append(p/extent)
				colors.append(Color.WHITE if liquid else grid.layout.terrain_color(world))
		for z in range(nz):
			for x in range(nx):
				var a := z*(nx+1)+x
				var b := a+1
				var c := a+nx+1
				var d := c+1
				indices.append_array(PackedInt32Array([a,b,c,b,d,c]))
	var normals := PackedVector3Array()
	normals.resize(verts.size())
	normals.fill(Vector3.UP)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_TEX_UV]=uvs
	arrays[Mesh.ARRAY_COLOR]=colors
	arrays[Mesh.ARRAY_INDEX]=indices
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return result

func _process(dt: float) -> void:
	clock+=dt
	if water_mat!=null:
		water_mat.set_shader_parameter("clock",clock)
