extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const GRID:=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
const ADAPTER:=preload("res://cenas/prototipos/agua/campaign_flood_stream_adapter.gd")
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func median(samples: Array) -> float:
	samples.sort()
	var m:=samples.size()/2
	return (float(samples[m-1])+float(samples[m]))*0.5 if samples.size()%2==0 else float(samples[m])
func snapshot(a,keys: Array,graphics: bool) -> Array:
	var out: Array=[a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data()]
	for key in keys:
		var holder: Node3D=a.chunks[key]
		var water: MeshInstance3D=holder.get_node("FloodSurface")
		var mesh: ArrayMesh=water.get_meta("base_mesh")
		var rain: MultiMeshInstance3D=holder.get_node("RainVisual")
		out.append([mesh.surface_get_arrays(0),water.custom_aabb,rain.multimesh.instance_count,rain.multimesh.buffer if graphics else PackedFloat32Array(),rain.custom_aabb if graphics else AABB()])
	return out
func gpu_equal(a) -> bool:
	return a.texture.get_image().get_data()==a.field.get_data() and a.flow_texture.get_image().get_data()==a.flow_image.get_data() and a.tracer_texture.get_image().get_data()==a.tracer_image.get_data() and a.soil_texture.get_image().get_data()==a.soil_image.get_data()
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.is_empty():
		push_error("Pass literal V162 adapter script as first user argument")
		quit(1)
		return
	var old=load(args[0])
	if old==null:
		quit(1)
		return
	var layout=WORLD.new()
	layout.generate(812)
	var graphics:=DisplayServer.get_name()!="headless"
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)]]:
		var dims: Vector2i=fixture[1]
		var label:=str(dims)
		var at: Vector2=fixture[0]
		if args.size()>1 and args[1]!=label: continue
		var reference: Array=[]
		var reference_state: Dictionary={}
		var timings: Array=[[],[]]
		var unloads: Array=[[],[]]
		var reloads: Array=[[],[]]
		var estimates: Array=[0,0]
		var retained: Array=[0,0]
		var build_counts: Array=[0,0]
		var reuse_counts: Array=[0,0]
		for mode in [0,1,1,0]:
			var g=GRID.new(layout,at,dims)
			g.enable_soil_weather()
			g.enable_canopy_weather()
			g.enable_sediments()
			g.contact_enabled=true
			for i in g.water.size():
				if g.solid[i]!=0 or i%7!=0: continue
				g.inject(i,0.035)
				g.add_sediment(i,0.004)
			g.set_rainfall(500.0)
			g.advance_weather(0.1)
			var a=old.new() if mode==0 else ADAPTER.new()
			root.add_child(a)
			a.setup(g)
			a.set_process(false)
			var keys: Array=g.chunk_cells.keys()
			keys.sort()
			a.set_resident(keys)
			a.refresh_field()
			var state: Dictionary=g.export_state()
			var original:=snapshot(a,keys,graphics)
			var camera:=Camera3D.new()
			root.add_child(camera)
			var focus:=Vector3(dims.x*0.25,0,dims.y*0.25)
			camera.position=focus+Vector3(12,18,20)
			camera.look_at(focus)
			camera.projection=Camera3D.PROJECTION_ORTHOGONAL
			camera.size=24.0
			camera.current=true
			root.use_taa=false
			if reference.is_empty():
				reference=original
				reference_state=state
			check(reference==original and reference_state==state,"literal geometry and state exact "+label+" "+str(mode))
			var total:=0
			for key in keys:
				var holder: Node3D=a.chunks[key]
				var mesh: ArrayMesh=holder.get_node("FloodSurface").get_meta("base_mesh")
				var rain: MultiMeshInstance3D=holder.get_node("RainVisual")
				var vertices:=mesh.surface_get_array_len(0)
				var indices:=mesh.surface_get_array_index_len(0)
				var bytes:=vertices*64+indices*4+rain.multimesh.instance_count*64+1024
				total+=bytes
				print("PAYLOAD ",label," mode=",mode," key=",key," vertices=",vertices," indices=",indices," rain=",rain.multimesh.instance_count," estimate=",bytes)
			estimates[mode]=total
			var exact:=true
			var bounded:=true
			var accounting:=true
			var gpu:=true
			var base_start: int=a.base_builds
			var reuse_start: int=a.base_reuses
			for trial in 4:
				var ids: Dictionary={}
				for key in keys:
					var holder: Node3D=a.chunks[key]
					ids[key]=[holder.get_node("FloodSurface").get_meta("base_mesh").get_instance_id(),holder.get_node("RainVisual").multimesh.get_instance_id()]
				var start:=Time.get_ticks_usec()
				a.set_resident([])
				var unloaded:=Time.get_ticks_usec()-start
				var cached: Array=a.dormant.keys()
				var bytes: int=a.dormant_bytes
				var summed:=0
				for entry in a.dormant.values(): summed+=int(entry.bytes)
				bounded=bounded and a.chunks.is_empty() and a.rain_instance_count()==0 and cached.size()<=2 and bytes<=a.DORMANT_BYTES and bytes==summed
				retained[mode]=bytes
				var before: int=a.base_builds
				var reused: int=a.base_reuses
				start=Time.get_ticks_usec()
				a.set_resident(keys)
				a.refresh_field()
				var reload:=Time.get_ticks_usec()-start
				unloads[mode].append(unloaded/1000.0)
				reloads[mode].append(reload/1000.0)
				timings[mode].append((unloaded+reload)/1000.0)
				accounting=accounting and a.base_builds-before==keys.size()-cached.size() and a.base_reuses-reused==cached.size() and a.dormant.is_empty() and a.dormant_bytes==0
				for key in cached:
					var holder: Node3D=a.chunks[key]
					accounting=accounting and ids[key]==[holder.get_node("FloodSurface").get_meta("base_mesh").get_instance_id(),holder.get_node("RainVisual").multimesh.get_instance_id()]
				exact=exact and snapshot(a,keys,graphics)==original and g.export_state()==state
				if graphics:
					await RenderingServer.frame_post_draw
					gpu=gpu and gpu_equal(a)
			build_counts[mode]+=a.base_builds-base_start
			reuse_counts[mode]+=a.base_reuses-reuse_start
			check(exact and gpu,"reload fields, geometry, rain and state exact "+label+" "+str(mode))
			check(bounded and accounting,"cache byte/count and identity accounting "+label+" "+str(mode))
			check(absf(g.diagnostics().error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001,"budgets conserved "+label+" "+str(mode))
			a.set_resident([])
			g.set_rainfall(0.0)
			g.advance_weather(0.1)
			var dry: Dictionary=g.export_state()
			a.set_resident(keys)
			a.refresh_field()
			check(a.rain_instance_count()==0 and g.export_state()==dry,"stop while unloaded does not resurrect rain "+label+" "+str(mode))
			g.set_rainfall(500.0)
			g.advance_weather(0.1)
			a.refresh_field()
			check(a.rain_instance_count()>0,"restart rain "+label+" "+str(mode))
			a.set_resident([])
			a.dormant_enabled=false
			a.set_resident([])
			check(a.dormant.is_empty() and a.dormant_bytes==0,"disable releases cache "+label+" "+str(mode))
			a.free()
			camera.free()
			if graphics: await RenderingServer.frame_post_draw
		check(estimates[0]==estimates[1],"same estimated payload "+label)
		check(build_counts[1]==0 and reuse_counts[1]==keys_count(dims,at,layout)*8,"all candidate reloads reuse "+label)
		if dims==Vector2i(128,128): check(build_counts[0]==8 and retained[0]==0 and retained[1]>4*1024*1024,"maximum patch crosses old cap only")
		print("BENCH ",label," cycle=",median(timings[0]),"/",median(timings[1])," unload=",median(unloads[0]),"/",median(unloads[1])," reload=",median(reloads[0]),"/",median(reloads[1])," estimates=",estimates," retained=",retained," builds=",build_counts," reuses=",reuse_counts)
	print("V163 DORMANT BUDGET RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func keys_count(dims: Vector2i,at: Vector2,layout) -> int:
	var lo: Vector2i=layout.chunk_key(at+Vector2.ONE*0.25)
	var hi: Vector2i=layout.chunk_key(at+Vector2(dims)*0.5-Vector2.ONE*0.25)
	return (hi.x-lo.x+1)*(hi.y-lo.y+1)
