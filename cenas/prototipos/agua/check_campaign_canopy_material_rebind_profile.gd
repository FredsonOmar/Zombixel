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
func median(a: Array) -> float:
	a.sort()
	var m:=a.size()/2
	return (float(a[m-1])+float(a[m]))*0.5 if a.size()%2==0 else float(a[m])
func snap(w) -> Array:
	var data: Array=[]
	for list in w.entries.values():
		for e in list:
			data.append([e.cells,e.fill])
			for part in e.parts:
				var m: StandardMaterial3D=part.wet
				data.append([part.node.material_override==m,part.film_level,part.film_mode,m.albedo_color,m.roughness,m.metallic_specular,m.albedo_texture,m.roughness_texture,m.normal_enabled,m.normal_texture,m.normal_scale,m.uv1_triplanar,m.uv1_world_triplanar,m.uv1_scale,m.texture_filter])
	return data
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
	check(stream.enable_local_flood(at,Vector2i(128,128)),"native forest")
	var a=stream.flood_renderer
	var g=stream.flood_grid
	a.set_process(false)
	g.enable_soil_weather()
	g.enable_canopy_weather()
	g.enable_sediments()
	g.set_rainfall(500.0)
	for i in 12: g.advance_weather(0.1)
	g.set_rainfall(0.0)
	g.advance_weather(0.1)
	a.refresh_field()
	var w=a.canopy_wetness
	var keys: Array=w.entries.keys()
	var parts:=0
	for list in w.entries.values():
		for e in list: parts+=e.parts.size()
	check(parts>0 and w.film.cache.size()>0,"wet native parts and maps present")
	var state: Dictionary=g.export_state()
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.position=focus+Vector3(12,18,20)
	cam.look_at(focus)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=24.0
	cam.current=true
	root.use_taa=false
	var graphics:=DisplayServer.get_name()!="headless"
	if graphics: await RenderingServer.frame_post_draw
	for organic in [true,false]:
		w.organic=organic
		for key in keys: w.release_chunk(key)
		for key in keys: w.bind_chunk(key,stream.chunks[key],g)
		w.update(g)
		var reference:=snap(w)
		var maps: int=w.film.cache.size()
		var samples: Array=[[],[],[],[]]
		var exact:=true
		var released:=true
		var maps_exact:=true
		for trial in 8:
			var start:=Time.get_ticks_usec()
			for key in keys: w.release_chunk(key)
			samples[0].append((Time.get_ticks_usec()-start)/1000.0)
			released=released and w.entries.is_empty()
			start=Time.get_ticks_usec()
			for key in keys: w.bind_chunk(key,stream.chunks[key],g)
			samples[1].append((Time.get_ticks_usec()-start)/1000.0)
			start=Time.get_ticks_usec()
			w.update(g)
			samples[2].append((Time.get_ticks_usec()-start)/1000.0)
			exact=exact and snap(w)==reference
			maps_exact=maps_exact and w.film.cache.size()==maps
			if graphics: await RenderingServer.frame_post_draw
			start=Time.get_ticks_usec()
			w.update(g)
			samples[3].append((Time.get_ticks_usec()-start)/1000.0)
			exact=exact and snap(w)==reference
		print("MATERIAL_PROFILE organic=",organic," parts=",parts," maps=",maps," release/bind/first/steady=", [median(samples[0]),median(samples[1]),median(samples[2]),median(samples[3])])
		check(exact,"material properties and texture identities exact "+str(organic))
		check(released and maps_exact,"release and map cache unchanged "+str(organic))
	check(g.export_state()==state and absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001,"state and budgets exact")
	stream.disable_local_flood()
	stream.free()
	cam.free()
	print("V164 MATERIAL REBIND RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
