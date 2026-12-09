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
func median(samples: Array) -> float:
	samples.sort()
	return (float(samples[samples.size()/2-1])+float(samples[samples.size()/2]))*0.5
func timed_refresh(stream,adapter,focus: Vector3) -> Array:
	var before: int=adapter.sync_calls
	var start:=Time.get_ticks_usec()
	stream.refresh(focus)
	var total:=Time.get_ticks_usec()-start
	return [float(total)/1000.0,float(adapter.sync_total_us)/1000.0,float(adapter.sync_resident_us)/1000.0,float(adapter.sync_contact_us)/1000.0,float(adapter.sync_overlay_us)/1000.0,float(adapter.sync_field_us)/1000.0,adapter.sync_calls-before]
func run() -> void:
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
	var count: int=adapter.rain_instance_count()
	check(keys.size()==2 and count>0,"resident wet patches and rain")
	var state: Dictionary=grid.export_state()
	adapter.profile_sync=true
	var far:=focus+Vector3(512,0,0)
	var results: Array=[[],[]]
	var valid:=true
	var hydraulic:=true
	for iteration in 4:
		for enabled in ([false,true] if iteration%2==0 else [true,false]):
			adapter.dormant_enabled=enabled
			adapter.dormant.clear()
			adapter.dormant_bytes=0
			var base: int=adapter.base_builds
			var rain: int=adapter.rain_builds
			var unload:=timed_refresh(stream,adapter,far)
			valid=valid and unload[6]==1 and adapter.chunks.is_empty() and adapter.rain_instance_count()==0
			var reload:=timed_refresh(stream,adapter,focus)
			valid=valid and reload[6]==1 and adapter.chunks.size()==2 and adapter.rain_instance_count()==count
			hydraulic=hydraulic and grid.export_state()==state
			check(adapter.base_builds-base==(0 if enabled else 2) and adapter.rain_builds-rain==(0 if enabled else 2),"expected rebuild count cache="+str(enabled))
			results[int(enabled)].append(reload)
			print("SYNC cache=",enabled," unload=",unload," reload=",reload)
	check(valid,"all eight real unload/reload cycles synchronized")
	check(hydraulic,"all eight cycles preserve exact hydraulic state")
	for enabled in 2:
		var values: Array=[]
		for col in 6:
			var samples: Array=[]
			for sample in results[enabled]: samples.append(sample[col])
			values.append(median(samples))
		print("MEDIAN cache=",enabled," stream/adapter/resident/contact/overlay/field ms=",values)
	adapter.profile_sync=false
	var previous: int=adapter.sync_calls
	stream.refresh(far)
	stream.refresh(focus)
	check(adapter.sync_calls==previous,"profiling disabled stops counters")
	check(grid.export_state()==state and adapter.rain_instance_count()==count,"profiling toggle preserves state")
	stream.disable_local_flood()
	stream.free()
	print("V108 STREAM PROFILE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
