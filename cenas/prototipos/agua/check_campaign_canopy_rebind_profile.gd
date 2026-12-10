extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _shrubs(_chunk: Node3D,_key: Vector2i) -> void: pass
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func median(samples: Array) -> float:
	samples.sort()
	var mid:=samples.size()/2
	return (float(samples[mid-1])+float(samples[mid]))*0.5 if samples.size()%2==0 else float(samples[mid])
func snapshot(w) -> Array:
	var result: Array=[]
	for list in w.entries.values():
		for e in list:
			result.append([e.fill,e.cells.to_byte_array()])
			for p in e.parts:
				var m: StandardMaterial3D=p.wet
				result.append([p.node.material_override==m,p.original.get_instance_id(),p.bark,p.film_level,p.film_mode,m.albedo_color,m.roughness,m.metallic_specular,m.albedo_texture,m.roughness_texture,m.normal_enabled,m.normal_texture,m.normal_scale,m.uv1_triplanar,m.uv1_world_triplanar,m.uv1_scale,m.texture_filter])
	return result
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-2891,-1990)
	var center:=at+Vector2(32,32)
	var focus:=Vector3(center.x,layout.height_at(center),center.y)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(128,128)),"native forest window")
	var g=stream.flood_grid
	var a=stream.flood_renderer
	a.set_process(false)
	check(g.enable_soil_weather() and g.enable_canopy_weather(),"canopy weather")
	g.set_rainfall(500.0)
	for i in 12: g.advance_weather(0.1)
	a.refresh_field()
	var w=a.canopy_wetness
	var keys: Array=w.entries.keys()
	var parts: Array=[]
	var trees:=0
	for list in w.entries.values():
		trees+=list.size()
		for e in list: parts.append_array(e.parts)
	check(not parts.is_empty() and g.canopy_stored()>0.0,"wet native canopy parts")
	if parts.is_empty():
		stream.free()
		quit(1)
		return
	var camera:=Camera3D.new()
	root.add_child(camera)
	camera.position=focus+Vector3(12,18,20)
	camera.look_at(focus)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=24.0
	camera.current=true
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy=0.8
	camera.environment=env
	root.use_taa=false
	var graphics:=DisplayServer.get_name()!="headless"
	if graphics: await RenderingServer.frame_post_draw
	var reference:=snapshot(w)
	var state: Dictionary=g.export_state()
	var maps: int=w.film.cache.size()
	var warm: Array=[]
	var release: Array=[]
	var bind: Array=[]
	var cold_update: Array=[]
	var exact:=true
	var originals:=true
	var distinct:=true
	var map_stable:=true
	for trial in 12:
		var start:=Time.get_ticks_usec()
		w.update(g)
		warm.append((Time.get_ticks_usec()-start)/1000.0)
		exact=exact and snapshot(w)==reference
		var previous: Array=[]
		var previous_parts: Array=[]
		for list in w.entries.values():
			for e in list:
				for p in e.parts:
					previous.append(p.wet.get_instance_id())
					previous_parts.append(p)
		start=Time.get_ticks_usec()
		for k in keys: w.release_chunk(k)
		release.append((Time.get_ticks_usec()-start)/1000.0)
		for p in previous_parts: originals=originals and p.node.material_override==p.original
		start=Time.get_ticks_usec()
		for k in keys: w.bind_chunk(k,stream.chunks[k],g)
		bind.append((Time.get_ticks_usec()-start)/1000.0)
		var current: Array=[]
		for list in w.entries.values():
			for e in list:
				for p in e.parts: current.append(p.wet.get_instance_id())
		distinct=distinct and previous.size()==current.size()
		for id in current: distinct=distinct and not previous.has(id)
		start=Time.get_ticks_usec()
		w.update(g)
		cold_update.append((Time.get_ticks_usec()-start)/1000.0)
		exact=exact and snapshot(w)==reference
		map_stable=map_stable and w.film.cache.size()==maps
		if graphics: await RenderingServer.frame_post_draw
	check(exact,"rebind material properties and cells exact")
	check(originals,"release restores original overrides")
	check(distinct,"fresh per-part materials created on every rebind")
	check(map_stable,"film maps reused across all rebinds")
	check(g.export_state()==state and absf(g.diagnostics().error_m3)<0.000001,"hydraulic state unchanged")
	print("REBIND trees=",trees," parts=",parts.size()," maps=",maps," trials=12 warm=",median(warm)," release=",median(release)," bind=",median(bind)," cold_update=",median(cold_update))
	stream.disable_local_flood()
	stream.free()
	camera.free()
	print("V164 CANOPY REBIND RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
