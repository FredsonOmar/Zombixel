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
func snapshot(wetness: RefCounted) -> Array:
	var result: Array=[]
	for list in wetness.entries.values():
		for e in list:
			result.append(e.fill)
			for p in e.parts:
				var m: StandardMaterial3D=p.wet
				result.append([p.node.material_override,p.film_level,p.film_mode,m.albedo_color,m.roughness,m.metallic_specular,m.albedo_texture,m.roughness_texture,m.normal_enabled,m.normal_texture,m.normal_scale,m.uv1_triplanar,m.uv1_world_triplanar,m.uv1_scale,m.texture_filter])
	return result
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-2891,-1990)
	var center:=at+Vector2(32,32)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	stream.refresh(Vector3(center.x,layout.height_at(center),center.y))
	check(stream.enable_local_flood(at,Vector2i(128,128)),"native forest window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	adapter.set_process(false)
	var wetness=adapter.canopy_wetness
	check(grid.enable_soil_weather() and grid.enable_canopy_weather(),"canopy weather enabled")
	grid.set_rainfall(180.0)
	for i in 12: grid.advance_weather(0.5)
	adapter.refresh_field()
	var parts: Array=[]
	for list in wetness.entries.values():
		for e in list: parts.append_array(e.parts)
	print("PARTS ",parts.size()," canopy cells ",grid.canopy_cells.size())
	check(not parts.is_empty() and grid.canopy_stored()>0.0,"native wet parts present")
	if parts.is_empty(): quit(1); return
	var saved: Dictionary=grid.export_state()
	for organic in [true,false]:
		wetness.organic=organic
		wetness.update(grid)
		var ref:=snapshot(wetness)
		var sums: Array[float]=[0.0,0.0]
		for mode in [0,1,1,0]:
			wetness.fast_override_updates=mode==1
			wetness.override_writes=0
			var start:=Time.get_ticks_usec()
			for i in 500: wetness.update(grid)
			var elapsed:=float(Time.get_ticks_usec()-start)/1000.0
			sums[mode]+=elapsed
			print("BENCH organic=",organic," mode=",mode," ms=",elapsed," writes=",wetness.override_writes)
			check(snapshot(wetness)==ref,"stable material properties exact")
			check(wetness.override_writes==(0 if mode==1 else 500*parts.size()),"expected override writes")
		print("SUMMARY organic=",organic," old/new ms=",sums[0]*0.5," / ",sums[1]*0.5)
	check(grid.export_state()==saved,"benchmark leaves hydraulic state exact")
	grid.set_rainfall(0.0)
	var exact:=true
	for step in 12:
		grid.advance_weather(0.5)
		wetness.organic=step%2==0
		wetness.fast_override_updates=step%2==0
		wetness.update(grid)
		var a:=snapshot(wetness)
		wetness.fast_override_updates=not wetness.fast_override_updates
		wetness.update(grid)
		exact=exact and a==snapshot(wetness)
	check(exact,"changing reservoirs and organic toggles exact")
	wetness.fast_override_updates=true
	wetness.organic=true
	wetness.enabled=false
	wetness.update(grid)
	var dry:=true
	for p in parts: dry=dry and p.node.material_override==p.original
	check(dry,"disable restores originals")
	wetness.enabled=true
	check(grid.restore_state(saved),"restore reservoir")
	wetness.update(grid)
	var restored:=true
	for p in parts: restored=restored and p.node.material_override==p.wet
	check(restored,"reenable reapplies wet materials")
	var part: Dictionary=parts[0]
	var external:=StandardMaterial3D.new()
	part.node.material_override=external
	wetness.update(grid)
	check(part.node.material_override==external,"external override respected")
	part.node.material_override=part.original
	wetness.update(grid)
	check(part.node.material_override==part.wet,"returned original reacquires wet material")
	part.node.material_override=external
	adapter.sync({})
	var released:=true
	for p in parts: released=released and p.node.material_override==(external if p==part else p.original)
	check(released,"unload preserves external and restores originals")
	check(grid.export_state()==saved and absf(grid.diagnostics().error_m3)<0.000001,"restore and balance exact")
	stream.free()
	print("V117 MATERIAL RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
