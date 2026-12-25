extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _vegetation(_chunk: Node3D,_rect: Rect2,_key: Vector2i) -> void: pass
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	var layout=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1432,-948)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var focus:=Vector3(at.x+24,0,at.y+12)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(96,48)),"cross-chunk flood window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	check(adapter.chunks.size()==2,"two real resident patches")
	for z in range(8,40):
		for x in range(28,68):
			var i:=z*96+x
			if grid.solid[i]==0: grid.inject(i,0.42*grid.AREA)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var patches: Array[MeshInstance3D]=[]
	for holder in adapter.chunks.values():
		patches.append(holder.get_node("FloodSurface"))
	check(patches.size()==2 and patches[0].material_override==patches[1].material_override,"shared material and clock")
	var base_meshes: Array[ArrayMesh]=[]
	for patch in patches: base_meshes.append(patch.mesh)
	var region:=Rect2i(Vector2i(80,32),Vector2i(32,32))
	var begin:=Time.get_ticks_usec()
	adapter.set_contact_detail(region)
	print("BUILD two patches ms=",float(Time.get_ticks_usec()-begin)/1000.0)
	var seam:=seam_sets(patches)
	check(seam[0].size()>97 and seam[0]==seam[1],"fine vertices agree across chunk seam")
	var edge_region:=Rect2i(Vector2i(64,32),Vector2i(32,32))
	adapter.set_contact_detail(edge_region)
	var transition:=seam_sets(patches)
	check(transition[0].size()>97 and transition[0]==transition[1],"coarse/fine transition agrees across seam")
	adapter.set_contact_detail(region)

	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(9,13,10)
	cam.look_at(focus)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=24.0
	cam.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.25,0.3,0.35)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.WHITE
	env.ambient_light_energy=0.8
	cam.environment=env
	var sun:=DirectionalLight3D.new()
	root.add_child(sun)
	sun.rotation_degrees=Vector3(-50,35,0)
	adapter.set_process(false)
	var mat: ShaderMaterial=adapter.water_mat
	mat.set_shader_parameter("clock",3.0)
	check(mat.shader.code.contains("uniform bool irregular_waves"),"irregular wave shader selected")
	if not args.is_empty():
		cam.position=focus+Vector3(0,20,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=24.0
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",22)
		for r in [region,edge_region]:
			adapter.set_contact_detail(r)
			await frames()
			var split:=root.get_texture().get_image()
			var unified:=MeshInstance3D.new()
			var base: ArrayMesh=adapter._mesh(Rect2(at,Vector2(48,24)),true)
			unified.mesh=adapter.CONTACT_MESH.build(base,Rect2(at,Vector2(48,24)),at,Vector2(48,24),r)
			unified.material_override=mat
			unified.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			unified.custom_aabb=AABB(Vector3(0,-10,0),Vector3(48,30,24))
			adapter.add_child(unified)
			for patch in patches: patch.visible=false
			await frames()
			var single:=root.get_texture().get_image()
			var seam_x:=roundi(cam.unproject_position(focus).x)
			var errors:=0
			var active:=0
			for y in single.get_height():
				for x in range(seam_x-8,seam_x+9):
					var p:=split.get_pixel(x,y)
					var q:=single.get_pixel(x,y)
					if maxf(p.r,p.b)>0.04: active+=1
					if maxf(absf(p.r-q.r),absf(p.b-q.b))>0.015: errors+=1
			print("SEAM region=",r," active/errors=",active,"/",errors)
			check(active>100 and errors==0,"split mesh matches unified at seam")
			unified.free()
			for patch in patches: patch.visible=true
		mat.set_shader_parameter("optical_debug",0)
	adapter.set_contact_detail(Rect2i())
	check(patches[0].mesh==base_meshes[0] and patches[1].mesh==base_meshes[1],"base meshes reused after reset")

	check(grid.export_state()==state,"wave rendering leaves hydraulic state unchanged")
	stream.free()
	print("V67 SEAM RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 6: await RenderingServer.frame_post_draw

func seam_sets(patches: Array[MeshInstance3D]) -> Array[Dictionary]:
	var result: Array[Dictionary]=[]
	for patch in patches:
		var arrays:=patch.mesh.surface_get_arrays(0)
		var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var uvs: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
		var border: Dictionary={}
		for i in vertices.size():
			if absf(vertices[i].x-24.0)<0.00001: border[vertices[i]]=uvs[i]
		result.append(border)
	return result
