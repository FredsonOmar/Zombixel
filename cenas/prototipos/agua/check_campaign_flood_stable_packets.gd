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
	var seam: Array[Dictionary]=[]
	for patch in patches:
		var arrays:=patch.mesh.surface_get_arrays(0)
		var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var uvs: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
		var border: Dictionary={}
		for i in vertices.size():
			if absf(vertices[i].x-24.0)<0.00001: border[vertices[i]]=uvs[i]
		seam.append(border)
	check(seam.size()==2 and seam[0].size()>10 and seam[0]==seam[1],"identical positions and UVs at shared seam")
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
	check(mat.shader.code.contains("uniform bool stable_wave_packets"),"localized packet shader selected")
	mat.set_shader_parameter("wave_wind_filtered",Vector2(6,2))
	if not args.is_empty():
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		mat.set_shader_parameter("stable_wave_packets",false)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v85_surface_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("stable_wave_packets",true)
		await frames()
		check(root.get_texture().get_image().save_png(args[0].path_join("v85_surface_after.png"))==OK,"irregular surface capture")
		cam.position=focus+Vector3(0,20,0)
		cam.look_at(focus,Vector3.FORWARD)
		cam.size=24.0
		env.ambient_light_energy=0.0
		sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",32)
		mat.set_shader_parameter("stable_wave_packets",false)
		await frames()
		var old:=root.get_texture().get_image()
		mat.set_shader_parameter("stable_wave_packets",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		check(old.save_png(args[0].path_join("v85_waves_before.png"))==OK and fresh.save_png(args[0].path_join("v85_waves_after.png"))==OK,"diagnostic captures")
		var previous:=correlations(old,cam.size)
		var current:=correlations(fresh,cam.size)
		print("CORRELATION mean abs/peak old=",previous," new=",current)
		check(current.x<0.06,"long-range directional correlation remains low")
		check(current.y<0.18,"peak directional recurrence remains low")
		var changes:=0
		var magnitude:=Vector2.ZERO
		for y in range(0,fresh.get_height(),2):
			for x in range(0,fresh.get_width(),2):
				var p:=fresh.get_pixel(x,y)
				var q:=old.get_pixel(x,y)
				if p.b<0.95 or q.b<0.95: continue
				var pv:=p.srgb_to_linear()
				var qv:=q.srgb_to_linear()
				magnitude+=Vector2(Vector2(qv.r-0.5,qv.g-0.5).length_squared(),Vector2(pv.r-0.5,pv.g-0.5).length_squared())
				if absf(p.r-q.r)+absf(p.g-q.g)>0.04: changes+=1
		print("SLOPE squared diagnostic old/new ",magnitude," changed samples ",changes)
		check(changes>1000 and magnitude.y>magnitude.x*0.5 and magnitude.y<magnitude.x*3.0,"variation remains visible without excessive slopes")
		# Compare actual two-patch rendering with a single uninterrupted mesh.
		# Identical tessellation, shared material, global coordinates and clock.
		var unified:=MeshInstance3D.new()
		unified.mesh=adapter._mesh(Rect2(at,Vector2(48,24)),true)
		unified.material_override=mat
		unified.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		unified.custom_aabb=AABB(Vector3(0,-10,0),Vector3(48,30,24))
		adapter.add_child(unified)
		for patch in patches: patch.visible=false
		await frames()
		var single:=root.get_texture().get_image()
		var seam_x:=roundi(cam.unproject_position(focus).x)
		var errors:=0
		var max_error:=0.0
		var sampled:=0
		for y in range(0,single.get_height()):
			for x in range(seam_x-8,seam_x+9):
				var p:=fresh.get_pixel(x,y)
				var q:=single.get_pixel(x,y)
				var err:=maxf(absf(p.r-q.r),absf(p.g-q.g))
				if p.b>0.95: sampled+=1
				max_error=maxf(max_error,err)
				if err>0.015: errors+=1
		print("SEAM pixels active/errors/max ",sampled,"/",errors,"/",max_error)
		check(sampled>100 and errors==0,"split mesh agrees with uninterrupted seam")
		unified.free()
		for patch in patches: patch.visible=true
		await frames()
		check(root.get_texture().get_image().get_data()==fresh.get_data(),"split surface restored")
		mat.set_shader_parameter("clock",3.8)
		await frames()
		check(root.get_texture().get_image().get_data()!=fresh.get_data(),"wave packets animate")
		# Compare actual frame-to-frame slope changes at two orthographic scales.
		# Fixed geometry and camera isolate the temporal component.
		for zoom in [24.0,48.0]:
			cam.size=zoom
			var rates:=Vector2.ZERO
			for enabled in [false,true]:
				mat.set_shader_parameter("stable_wave_packets",enabled)
				var prior: Image
				var change:=0.0
				var power:=0.0
				for i in 9:
					mat.set_shader_parameter("clock",3.0+float(i)/30.0)
					await frames()
					var img:=root.get_texture().get_image()
					if prior!=null:
						var diff:=temporal_diff(prior,img)
						change+=diff.x
						power+=diff.y
					prior=img
				var ratio:=sqrt(change/maxf(power,0.000001))
				if enabled: rates.y=ratio
				else: rates.x=ratio
			print("TEMPORAL zoom=",zoom," normalized RMS old/new=",rates)
			check(rates.y<rates.x*0.95 and rates.y>0.03,"normalized slope variation reduced at zoom "+str(zoom))
		cam.size=24.0
		mat.set_shader_parameter("optical_debug",0)
		cam.position=focus+Vector3(9,13,10)
		cam.look_at(focus)
		env.ambient_light_energy=0.8
		sun.visible=true
		var start_pose:=cam.global_transform
		var moving:=0
		var last: PackedByteArray=[]
		for i in 8:
			cam.position=start_pose.origin+Vector3(float(i)*0.23,0,float(i)*0.14)
			cam.look_at(focus)
			mat.set_shader_parameter("clock",3.0+float(i)*0.07)
			await frames()
			var frame:=root.get_texture().get_image()
			if frame.get_data()!=last: moving+=1
			last=frame.get_data()
			if i==7: check(frame.save_png(args[0].path_join("v85_moving.png"))==OK,"moving view capture")
		check(moving==8,"camera and wave animation produce distinct frames")
		cam.global_transform=start_pose
		mat.set_shader_parameter("clock",3.0)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps=0
		var vp:=root.get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp,true)
		var timings: Array[float]=[]
		for enabled in [false,true,false,true]:
			mat.set_shader_parameter("stable_wave_packets",enabled)
			await frames()
			var total:=0.0
			var n:=0
			for i in 60:
				await RenderingServer.frame_post_draw
				var ms:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
				if ms>0.0:
					total+=ms
					n+=1
			check(n>=50,"valid GPU samples")
			timings.append(total/maxi(n,1))
		print("BENCH old/new ",(timings[0]+timings[2])*0.5,"/",(timings[1]+timings[3])*0.5)
		RenderingServer.viewport_set_measure_render_time(vp,false)
	check(grid.export_state()==state,"wave rendering leaves hydraulic state unchanged")
	stream.free()
	print("V85 STABLE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 3: await RenderingServer.frame_post_draw

func correlations(img: Image,meters: float) -> Vector2:
	var step:=float(img.get_height())/meters
	var total:=0.0
	var peak:=0.0
	var count:=0
	# Signed slopes decoded from sRGB diagnostic; compare across physical lags.
	for lag in [1.2,1.8,2.4]:
		for d in 8:
			var angle:=float(d)*TAU/8.0
			var shift:=Vector2i(roundi(cos(angle)*lag*step),roundi(sin(angle)*lag*step))
			var dot_sum:=0.0
			var a_sum:=0.0
			var b_sum:=0.0
			for y in range(0,img.get_height(),5):
				for x in range(0,img.get_width(),5):
					var q:=Vector2i(x,y)+shift
					if q.x<0 or q.y<0 or q.x>=img.get_width() or q.y>=img.get_height(): continue
					var a:=img.get_pixel(x,y)
					var b:=img.get_pixelv(q)
					if a.b<0.95 or b.b<0.95: continue
					a=a.srgb_to_linear()
					b=b.srgb_to_linear()
					var av:=Vector2(a.r-0.5,a.g-0.5)
					var bv:=Vector2(b.r-0.5,b.g-0.5)
					dot_sum+=av.dot(bv)
					a_sum+=av.length_squared()
					b_sum+=bv.length_squared()
			var v:=absf(dot_sum)/sqrt(maxf(a_sum*b_sum,0.00000001))
			total+=v
			peak=maxf(peak,v)
			count+=1
	return Vector2(total/maxi(count,1),peak)

func temporal_diff(a: Image,b: Image) -> Vector2:
	var sums:=Vector2.ZERO
	for y in range(0,a.get_height(),6):
		for x in range(0,a.get_width(),6):
			var p:=a.get_pixel(x,y)
			var q:=b.get_pixel(x,y)
			if p.b<0.95 or q.b<0.95: continue
			p=p.srgb_to_linear()
			q=q.srgb_to_linear()
			var u:=Vector2(p.r-0.5,p.g-0.5)
			var v:=Vector2(q.r-0.5,q.g-0.5)
			sums+=Vector2((u-v).length_squared(),(u.length_squared()+v.length_squared())*0.5)
	return sums
