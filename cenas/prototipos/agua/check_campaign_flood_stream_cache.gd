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
	var focus:=Vector3(at.x+24,0,at.y+12)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(96,48)),"real streamed terrain")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	adapter.set_process(false)
	check(stream.configure_local_flood_weather(180.0),"rain configured")
	for i in 4: stream.advance_local_flood_weather(0.1)
	for z in range(12,36):
		for x in range(30,66):
			var i:=z*96+x
			if grid.solid[i]==0: grid.inject(i,0.2*grid.AREA)
	adapter.refresh_field()
	var keys: Array=adapter.chunks.keys()
	check(keys.size()==2,"two resident patches")
	var count: int=adapter.rain_instance_count()
	check(count>0 and count<=2656,"rain bounded")
	var state: Dictionary=grid.export_state()
	var original:=snapshot(adapter,keys)
	var totals:=Vector2.ZERO
	for enabled in [false,true]:
		adapter.dormant_enabled=enabled
		adapter.dormant.clear()
		adapter.dormant_bytes=0
		var base: int=adapter.base_builds
		var rain: int=adapter.rain_builds
		var br: int=adapter.base_reuses
		var rr: int=adapter.rain_reuses
		var bounded:=true
		var unloaded:=true
		for i in 4:
			var start:=Time.get_ticks_usec()
			adapter.set_resident([])
			unloaded=unloaded and adapter.chunks.is_empty() and adapter.rain_instance_count()==0
			bounded=bounded and adapter.dormant.size()<=2 and adapter.dormant_bytes<=adapter.DORMANT_BYTES
			adapter.set_resident(keys)
			adapter.refresh_field()
			totals[int(enabled)]+=float(Time.get_ticks_usec()-start)/1000.0
		print("CACHE enabled=",enabled," base builds=",adapter.base_builds-base," rain builds=",adapter.rain_builds-rain," base reuses=",adapter.base_reuses-br," rain reuses=",adapter.rain_reuses-rr," ms=",totals[int(enabled)])
		check(unloaded and bounded,"unloaded nodes removed and dormant limit respected "+str(enabled))
		check(adapter.base_builds-base==(0 if enabled else 8) and adapter.rain_builds-rain==(0 if enabled else 8),"expected construction counts "+str(enabled))
		check(snapshot(adapter,keys)==original,"geometry and rain placement unchanged "+str(enabled))
		check(adapter.rain_instance_count()==count and grid.export_state()==state,"visual streaming preserves hydraulic state "+str(enabled))
	var old_ids:=ids(adapter,keys)
	stream.refresh(focus+Vector3(512,0,0))
	check(adapter.chunks.is_empty() and adapter.rain_instance_count()==0 and adapter.dormant.size()==2,"actual stream unload retains resources only")
	print("DORMANT estimated bytes ",adapter.dormant_bytes)
	check(adapter.dormant_bytes>0 and adapter.dormant_bytes<=adapter.DORMANT_BYTES,"estimated dormant byte budget")
	stream.refresh(focus)
	check(ids(adapter,keys)==old_ids and snapshot(adapter,keys)==original,"actual stream return reuses resources")
	if not args.is_empty():
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=28.0
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.background_color=Color(0.28,0.34,0.4)
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color.WHITE
		env.ambient_light_energy=0.8
		cam.environment=env
		var sun:=DirectionalLight3D.new()
		root.add_child(sun)
		sun.rotation_degrees=Vector3(-55,-120,0)
		root.use_taa=false
		adapter.water_mat.set_shader_parameter("clock",3.0)
		adapter.rain_material.set_shader_parameter("clock",3.0)
		for i in 5: await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png(args[0].path_join("v104_rain_reload.png"))==OK,"rain reload capture")
	# End rain while unloaded. A cached rain resource must not resurrect visible rain.
	stream.refresh(focus+Vector3(512,0,0))
	stream.configure_local_flood_weather(0.0)
	stream.advance_local_flood_weather(0.1)
	var dry: Dictionary=grid.export_state()
	stream.refresh(focus)
	check(adapter.rain_instance_count()==0,"dry reload does not resurrect rain")
	check(grid.export_state()==dry and absf(grid.diagnostics().error_m3)<0.000001,"dry reload preserves balance")
	stream.configure_local_flood_weather(180.0)
	stream.advance_local_flood_weather(0.1)
	check(adapter.rain_instance_count()==count,"restart rain uses deterministic count")
	stream.disable_local_flood()
	check(stream.flood_renderer==null,"disable releases adapter and cache")
	stream.free()
	# Larger fixed window tests eviction independently of terrain loading.
	var corner: Vector2=Vector2(layout.chunk_key(at)+Vector2i.ONE)*layout.CHUNK-Vector2.ONE*12.0
	var large=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd").new(layout,corner,Vector2i(96,96))
	var cache=preload("res://cenas/prototipos/agua/campaign_flood_stream_adapter.gd").new()
	root.add_child(cache)
	cache.setup(large)
	cache.set_process(false)
	var many: Array=large.chunk_cells.keys()
	check(many.size()>2,"eviction fixture spans more than two patches")
	cache.set_resident(many)
	var before_count: int=cache.base_builds
	cache.set_resident([])
	check(cache.dormant.size()<=2 and cache.dormant_bytes<=cache.DORMANT_BYTES and cache.chunks.is_empty(),"eviction enforces resource limits")
	var retained: int=cache.dormant.size()
	cache.set_resident(many)
	check(cache.base_builds-before_count==many.size()-retained and cache.base_reuses==retained,"evicted meshes rebuilt and retained meshes reused")
	cache.free()
	print("V104 STREAM RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func snapshot(adapter,keys: Array) -> Array:
	var out: Array=[]
	for key in keys:
		var holder: Node3D=adapter.chunks[key]
		var base: ArrayMesh=holder.get_node("FloodSurface").get_meta("base_mesh")
		var rain: MultiMeshInstance3D=holder.get_node("RainVisual")
		out.append([base.surface_get_arrays(0),rain.multimesh.instance_count,rain.multimesh.buffer,rain.custom_aabb])
	return out
func ids(adapter,keys: Array) -> Array:
	var out: Array=[]
	for key in keys:
		var holder: Node3D=adapter.chunks[key]
		out.append(holder.get_node("FloodSurface").get_meta("base_mesh").get_instance_id())
		out.append(holder.get_node("RainVisual").multimesh.get_instance_id())
	return out
