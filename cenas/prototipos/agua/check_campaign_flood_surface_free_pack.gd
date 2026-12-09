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
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)],[Vector2(-2891,-1990),Vector2i(33,33)]]:
		var at: Vector2=fixture[0]
		var dims: Vector2i=fixture[1]
		var label:=str(dims)
		var center:=at+Vector2(dims)*0.25
		var focus:=Vector3(center.x,layout.height_at(center),center.y)
		var stream:=TestStream.new()
		stream.layout=layout
		root.add_child(stream)
		stream.refresh(focus)
		check(stream.enable_local_flood(at,dims),"resident window "+label)
		var g=stream.flood_grid
		var a=stream.flood_renderer
		a.set_process(false)
		g.contact_enabled=true
		g.enable_soil_weather()
		g.enable_canopy_weather()
		g.enable_sediments()
		g.advance_weather(0.1)
		a.refresh_field()
		var dry: Dictionary=g.export_state()
		var dry_flow: PackedVector2Array=g.flow.duplicate()
		var cell: int=g.solid.find(0)
		var cam:=Camera3D.new()
		root.add_child(cam)
		cam.position=focus+Vector3(12,18,20)
		cam.look_at(focus)
		cam.projection=Camera3D.PROJECTION_ORTHOGONAL
		cam.size=24.0
		cam.current=true
		var env:=Environment.new()
		env.background_mode=Environment.BG_COLOR
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_energy=0.8
		cam.environment=env
		root.use_taa=false
		a.profile_water=true
		a.profile_refresh_phases=true
		var graphics:=DisplayServer.get_name()!="headless"
		var soil_state: Dictionary={}
		# Create residual pore water using real infiltration, then drain all
		# surface water through the existing checkpoint mechanism.
		g.set_rainfall(180.0)
		for j in 16: g.advance_weather(0.1)
		g.set_rainfall(0.0)
		var residual: Dictionary=g.export_state()
		# Synthetic surface-free starting state: preserve the water budget.
		var drained:=0.0
		for i in residual.water.size():
			drained+=residual.water[i]
			residual.water[i]=0.0
		for i in residual.canopy_water.size():
			drained+=residual.canopy_water[i]
			residual.canopy_water[i]=0.0
		residual.drained_total+=drained
		check(g.restore_state(residual),"surface-free residual checkpoint "+label)
		g.flow=dry_flow.duplicate()
		check(g.soil_water.count(0.0)<g.water.size(),"nonzero residual soil "+label)
		soil_state=g.export_state()
		for i in g.soil_water.size():
			if g.soil_water[i]>0.0:
				cell=i
				break
		for phase in ["sparse","clustered","sparse_percolating","frozen","percolating","wet"]:
			if phase=="sparse" or phase=="clustered" or phase=="sparse_percolating":
				var sparse: Dictionary=soil_state.duplicate(true)
				for i in sparse.soil_water.size():
					if (i%31!=0 if phase!="clustered" else i>=sparse.soil_water.size()/8) and i!=cell:
						sparse.soil_water[i]=0.0
				# Preserve accounting: soil water is already included in infiltration.
				check(g.restore_state(sparse),"restore sparse soil "+label)
			if phase=="frozen" or phase=="percolating": check(g.restore_state(soil_state),"restore soil "+label+" "+phase)
			if phase=="wet":
				g.set_rainfall(500.0)
				for i in g.water.size():
					if g.solid[i]==0:
						g.inject(i,0.015+0.008*(i%7))
						if i%3==0: g.add_sediment(i,0.004)
				g.advance_weather(0.1)
			var initial: Dictionary=g.export_state()
			var initial_flow: PackedVector2Array=g.flow.duplicate()
			var cycles: Array=[[],[]]
			var packs: Array=[[],[]]
			var uploads: Array=[0,0]
			var skips: Array=[0,0]
			var reference: Array=[]
			var exact:=true
			var changed:=false
			var balanced:=true
			var surface_free:=true
			for mode in [0,1,1,0]:
				check(g.restore_state(initial),"restore "+label+" "+phase)
				g.flow=initial_flow.duplicate()
				a.fast_surface_free_pack=mode==1
				a.refresh_field()
				var before: int=a.surface_free_packs
				var sent: int=a.soil_uploads
				for j in 16:
					var start:=Time.get_ticks_usec()
					if phase=="percolating" or phase=="sparse_percolating" or phase=="wet": g.advance_weather(0.1)
					a.refresh_field()
					cycles[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					packs[mode].append(a.refresh_pack_us/1000.0)
					var current:=snapshot(a)+[g.export_state(),g.flow.to_byte_array()]
					if reference.size()<=j: reference.append(current)
					else: exact=exact and current==reference[j]
					changed=changed or g.soil_water!=initial.soil_water
					balanced=balanced and absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001
					surface_free=surface_free and g.water.count(0.0)==g.water.size()
					if graphics: await RenderingServer.frame_post_draw
				uploads[mode]+=a.soil_uploads-sent
				skips[mode]+=a.surface_free_packs-before
			check(exact,"paired fields/state exact "+label+" "+phase)
			check(uploads[0]==uploads[1],"soil publications preserved "+label+" "+phase)
			if phase!="wet": check(skips==[0,32],"surface-free path exercised "+label+" "+phase)
			else: check(skips==[0,0],"wet path retained "+label)
			if phase=="percolating" or phase=="sparse_percolating": check(changed and surface_free,"surface-free percolation "+label)
			check(balanced,"water and sediment conserved "+label+" "+phase)
			print("BENCH ",label," ",phase," cycle=",median(cycles[0]),"/",median(cycles[1])," pack=",median(packs[0]),"/",median(packs[1])," soil uploads=",uploads," surface-free packs=",skips)
		check(g.restore_state(soil_state),"restore residual soil "+label)
		g.flow=dry_flow.duplicate()
		a.fast_surface_free_pack=true
		a.refresh_field()
		a.refresh_field()
		var resident_keys: Array=a.chunks.keys()
		var state_before: Array=snapshot(a)
		a.set_resident([])
		a.refresh_field()
		a.set_resident(resident_keys)
		a.refresh_field()
		check(a.soil_image.get_data()==state_before[3],"residency retains soil "+label)
		for probe in ["capacity","stored","water","restore","empty","restore","legacy","disable","reenable"]:
			a.fast_surface_free_pack=true
			a.refresh_field()
			match probe:
				"capacity": g.soil_capacity[cell]+=0.002
				"stored": g.soil_water[cell]=g.soil_capacity[cell]*0.35
				"water": g.inject(cell,0.2)
				"restore":
					g.soil_capacity[cell]=soil_state.soil_water[cell]+0.01
					check(g.restore_state(soil_state),"restore residual "+label)
					g.flow=dry_flow.duplicate()
				"empty":
					check(g.restore_state(dry),"restore empty "+label)
					g.flow=dry_flow.duplicate()
				"legacy":
					a.bulk_fields=false
					a.refresh_field()
					a.bulk_fields=true
				"disable": g.soil_weather=false
				"reenable": g.soil_weather=true
			a.refresh_field()
			a.refresh_field()
			var current:=snapshot(a)
			var gpu_exact:=true
			if graphics:
				await RenderingServer.frame_post_draw
				gpu_exact=a.soil_texture.get_image().get_data()==current[3]
			a.fast_surface_free_pack=false
			a.refresh_field()
			check(gpu_exact and current==snapshot(a),"mutation exact "+label+" "+probe)
		# Probe the raw signed-zero payload in a sparse field, with empty fast path disabled.
		g.soil_weather=true
		g.set_rainfall(0.0)
		g.water.fill(0.0)
		g.soil_water.fill(0.0)
		g.soil_capacity[cell]=0.01
		g.soil_water[cell]=-0.0
		g.water[cell]=-0.0
		g.soil_water[(cell+1)%g.water.size()]=0.001
		a.fast_empty_aux_fields=false
		a.fast_surface_free_pack=true
		a.refresh_field()
		var sparse_bytes: PackedByteArray=a.field.get_data()
		var gpu_exact:=true
		if graphics:
			await RenderingServer.frame_post_draw
			gpu_exact=a.texture.get_image().get_data()==sparse_bytes
		a.fast_surface_free_pack=false
		a.refresh_field()
		check(gpu_exact and sparse_bytes==a.field.get_data(),"signed zero and disabled empty fast path exact "+label)
		# Probe exact highest and texture payload across terrain/template invalidations.
		g.water.fill(0.0)
		g.wetness[cell]=0.35
		for probe in ["base","bed","solid","terrain","static","legacy","water","dry"]:
			match probe:
				"bed":
					g.bed[cell]+=0.123456789
					g.natural_bed[cell]+=0.234567891
					g.weather_bed[cell]+=0.345678912
				"solid": g.solid[cell]=1-g.solid[cell]
				"terrain": g.natural_weather=not g.natural_weather
				"static":
					a.fast_static_pack=false
					a.refresh_field()
					a.fast_static_pack=true
				"legacy":
					a.bulk_fields=false
					a.refresh_field()
					a.bulk_fields=true
				"water": g.water[cell]=0.025
				"dry": g.water[cell]=0.0
			a.fast_surface_free_pack=true
			var highest: float=a.pack_fields()
			var payload: PackedByteArray=a.field.get_data()
			var readback:=true
			if graphics:
				await RenderingServer.frame_post_draw
				readback=a.texture.get_image().get_data()==payload
			a.fast_surface_free_pack=false
			var baseline: float=a.pack_fields()
			check(readback and highest==baseline and payload==a.field.get_data(),"height and template exact "+label+" "+probe)
		# V138: exercise the partial block of a window above the threshold.
		if g.water.size()>=1024 and g.water.size()%16!=0:
			g.water.fill(0.0)
			g.soil_water.fill(0.0)
			g.soil_capacity[-1]=0.01
			g.soil_water[-1]=0.005
			a.fast_sparse_soil_pack=true
			var count: int=a.sparse_soil_packs
			a.refresh_field()
			var tail: PackedByteArray=a.soil_image.get_data()
			var exercised: bool=a.sparse_soil_packs==count+1
			var readback:=true
			if graphics:
				await RenderingServer.frame_post_draw
				readback=a.soil_texture.get_image().get_data()==tail
			a.fast_sparse_soil_pack=false
			a.refresh_field()
			check(exercised and readback and tail==a.soil_image.get_data(),"V138 partial block exact "+label)
		stream.disable_local_flood()
		stream.free()
		cam.free()
	print("V139 SURFACE FREE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
