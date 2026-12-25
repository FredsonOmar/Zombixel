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
	return (float(samples[samples.size()/2-1])+float(samples[samples.size()/2]))*0.5
func snapshot(a: Node3D) -> Array:
	var bounds: Array=[]
	for key in a.chunks: bounds.append(a.chunks[key].get_node("FloodSurface").custom_aabb)
	return [a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data(),bounds,a.rain_instance_count(),a.residual_drip_instance_count()]
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var graphics:=DisplayServer.get_name()!="headless"
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-2891,-1990),Vector2i(33,33)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var at: Vector2=fixture[0]
		var dims: Vector2i=fixture[1]
		var label:=str(dims)
		var center:=at+Vector2(dims)*0.25
		var focus:=Vector3(center.x,layout.height_at(center),center.y)
		var stream:=TestStream.new()
		stream.layout=layout
		root.add_child(stream)
		stream.refresh(focus)
		check(stream.enable_local_flood(at,dims),"resident "+label)
		var g=stream.flood_grid
		var a=stream.flood_renderer
		a.set_process(false)
		g.contact_enabled=true
		g.enable_soil_weather()
		g.enable_canopy_weather()
		g.enable_sediments()
		g.advance_weather(0.1)
		a.refresh_field()
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.current=true
		a.profile_water=true
		a.profile_refresh_phases=true
		var cell: int=g.solid.find(0)
		for phase in ["dispersed","clustered","half","dense","signed_tail"]:
			g.wetness.fill(0.0)
			for i in g.water.size():
				match phase:
					"dispersed":
						if i%97==0: g.wetness[i]=0.35
					"clustered":
						if i<g.water.size()/8: g.wetness[i]=0.35
					"half":
						if i%2==0: g.wetness[i]=0.35
					"dense": g.wetness[i]=0.35
					"signed_tail":
						if i==cell: g.wetness[i]=-0.0
						if i==g.water.size()-1: g.wetness[i]=0.125
			var samples: Array=[[],[]]
			var skips: Array=[0,0]
			var equal:=true
			for j in 32:
				var reference: Array=[]
				for mode in ([0,1] if j%2==0 else [1,0]):
					a.fast_sparse_wetness_pack=mode==1
					var before: int=a.sparse_wetness_packs
					a.refresh_field()
					samples[mode].append(a.refresh_pack_us/1000.0)
					skips[mode]+=a.sparse_wetness_packs-before
					var current:=snapshot(a)
					if reference.is_empty(): reference=current
					else: equal=equal and reference==current
					if graphics and j==0:
						await RenderingServer.frame_post_draw
						equal=equal and a.texture.get_image().get_data()==current[0]
			check(equal,"exact fields "+label+" "+phase)
			check(skips==[0,32 if g.water.size()>=1024 and g.wetness.count(0.0)*4>=g.water.size()*3 else 0],"selection "+label+" "+phase)
			print("BENCH ",label," ",phase," pack=",median(samples[0]),"/",median(samples[1])," calls=",skips)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V140 SPARSE WETNESS RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
