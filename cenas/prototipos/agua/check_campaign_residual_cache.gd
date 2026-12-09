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
func snapshot(adapter: Node3D) -> Array:
	return [adapter.drip_image.get_data(),adapter.residual_drip_instance_count()]
func benchmark(adapter: Node3D,label: String,eligible: bool) -> void:
	var sums: Array[float]=[0.0,0.0]
	for enabled in [false,true,true,false]:
		adapter.cache_residual_field=enabled
		adapter.drip_cache_valid=false
		adapter._sync_residual_drips()
		var builds: int=adapter.drip_field_builds
		var uploads: int=adapter.drip_field_uploads
		var reference:=snapshot(adapter)
		var start:=Time.get_ticks_usec()
		for i in 100: adapter._sync_residual_drips()
		var elapsed:=float(Time.get_ticks_usec()-start)/1000.0
		sums[int(enabled)]+=elapsed
		var b: int=adapter.drip_field_builds-builds
		var u: int=adapter.drip_field_uploads-uploads
		print("BENCH ",label," cache=",enabled," ms=",elapsed," builds=",b," uploads=",u)
		check(b==(100 if eligible and not enabled else 0) and u==(0 if enabled else 100),"expected work counts "+label+" "+str(enabled))
		check(snapshot(adapter)==reference,"repeated field unchanged "+label+" "+str(enabled))
	print("SUMMARY ",label," old/new ms=",sums[0]*0.5," / ",sums[1]*0.5)
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-2867,-1966)
	var center:=at+Vector2(8,8)
	var focus:=Vector3(center.x,layout.height_at(center),center.y)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(32,32)),"native canopy window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	adapter.set_process(false)
	check(not adapter.drip_routes.is_empty(),"native residual routes")
	check(stream.start_local_storm(180.0,20.0,Vector2(4,-2)),"natural storm configured")
	for i in 10: stream.advance_local_flood_weather(1.0)
	check(grid.canopy_stored()>0.0 and adapter.residual_drip_instance_count()==0,"reservoir fills and residual hidden during rain")
	var state: Dictionary=grid.export_state()
	benchmark(adapter,"rain",false)
	check(grid.export_state()==state,"rain benchmark preserves hydraulic state")
	for i in 10: stream.advance_local_flood_weather(1.0)
	adapter.refresh_field()
	check(adapter.residual_drip_instance_count()>0,"residual drips visible after rain")
	var saved: Dictionary=grid.export_state()
	benchmark(adapter,"frozen residual",true)
	check(grid.export_state()==saved,"residual benchmark preserves hydraulic state")
	var exact:=true
	var reference:=Image.create_empty(grid.size.x,grid.size.y,false,Image.FORMAT_RGBAF)
	adapter.cache_residual_field=true
	adapter._sync_residual_drips()
	var changed:=false
	var old:=snapshot(adapter)
	var changed_uploads: int=adapter.drip_field_uploads
	for i in 12:
		grid.advance_weather(0.5)
		adapter.cache_residual_field=true
		adapter._sync_residual_drips()
		var fast:=snapshot(adapter)
		changed=changed or fast!=old
		var active: Dictionary=adapter.DRIPS.update_field(grid,adapter.drip_routes,reference)
		exact=exact and fast[0]==reference.get_data()
		for key in adapter.chunks:
			var node:=adapter.chunks[key].get_node_or_null("CanopyDripVisual") as MultiMeshInstance3D
			exact=exact and ((node!=null and node.visible)==active.has(key))
		old=fast
	check(exact and changed,"changing reservoir images match reference exactly")
	check(adapter.drip_field_uploads-changed_uploads==12,"every changed reservoir uploaded exactly once")
	check(grid.restore_state(saved),"restore post rain reservoir")
	adapter.cache_residual_field=true
	adapter._sync_residual_drips()
	var restored:=snapshot(adapter)
	adapter.cache_residual_field=false
	adapter._sync_residual_drips()
	check(restored==snapshot(adapter),"restored reservoir matches reference")
	adapter.cache_residual_field=true
	adapter._sync_residual_drips()
	var initial:=snapshot(adapter)
	var keys: Array=adapter.chunks.keys()
	adapter.residual_drips_enabled=false
	adapter._sync_residual_drips()
	check(adapter.residual_drip_instance_count()==0,"disabled residual hidden")
	adapter.residual_drips_enabled=true
	adapter._sync_residual_drips()
	check(snapshot(adapter)==initial,"toggle restores exact residual")
	adapter.set_resident([])
	adapter._sync_residual_drips()
	check(adapter.residual_drip_instance_count()==0,"unload removes active nodes")
	adapter.set_resident(keys)
	adapter._sync_residual_drips()
	check(snapshot(adapter)==initial,"cached field recreates visible nodes on reload")
	if DisplayServer.get_name()!="headless":
		check(adapter.drip_texture.get_image().get_data()==adapter.drip_image.get_data(),"GPU texture readback matches cached image")
	check(grid.export_state()==saved and absf(grid.diagnostics().error_m3)<0.000001,"restored state and balance intact")
	stream.free()
	print("V115 RESIDUAL CACHE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
