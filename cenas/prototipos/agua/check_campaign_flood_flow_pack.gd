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
func buffers(adapter: Node3D) -> Array:
	return [adapter.field.get_data(),adapter.flow_image.get_data(),adapter.tracer_image.get_data(),adapter.soil_image.get_data()]
func median(samples: Array) -> float:
	samples.sort()
	return (float(samples[samples.size()/2-1])+float(samples[samples.size()/2]))*0.5
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2867,-1966),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var grid=GRID.new(layout,fixture[0],fixture[1])
		grid.contact_enabled=true
		grid.enable_soil_weather()
		grid.enable_canopy_weather()
		grid.enable_sediments()
		var adapter:=ADAPTER.new()
		root.add_child(adapter)
		adapter.setup(grid)
		adapter.set_process(false)
		var label:=str(fixture[1])
		var exact:=true
		var conserved:=true
		var signed_flow:=false
		var nonzero_tracers:=false
		for phase in ["dry","storm","inundated","recession"]:
			if phase=="storm": grid.set_rainfall(500.0)
			if phase=="inundated":
				for i in grid.water.size():
					if grid.solid[i]!=0: continue
					grid.inject(i,0.012+0.018*(i%7))
					if i%3==0:
						grid.add_sediment(i,0.004)
						grid.foam_mass[i]=grid.water[i]*0.15
			if phase=="recession": grid.set_rainfall(0.0)
			var times: Array=[[],[]]
			for step in 6:
				grid.advance_weather(0.1)
				var state: Dictionary=grid.export_state()
				var images: Array=[[],[]]
				var highest: Array=[0.0,0.0]
				for mode in ([0,1] if step%2==0 else [1,0]):
					adapter.fast_flow_pack=mode==1
					var start:=Time.get_ticks_usec()
					for i in 8: highest[mode]=adapter.pack_fields()
					times[mode].append(float(Time.get_ticks_usec()-start)/8000.0)
					images[mode]=buffers(adapter)
				exact=exact and images[0]==images[1] and highest[0]==highest[1]
				conserved=conserved and grid.export_state()==state and absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001
				for i in grid.water.size():
					signed_flow=signed_flow or grid.flow[i].x<0.0 or grid.flow[i].y<0.0
					nonzero_tracers=nonzero_tracers or grid.suspended[i]>0.0 or grid.foam_mass[i]>0.0
			print("BENCH ",label," ",phase," old=",median(times[0])," new=",median(times[1]))
		check(exact,"all 24 packed field sets and heights exact "+label)
		check(conserved,"all hydraulic states and budgets preserved "+label)
		check(signed_flow and nonzero_tracers,"signed flow and nonzero tracers exercised "+label)
		adapter.fast_flow_pack=true
		adapter.refresh_field()
		if DisplayServer.get_name()!="headless":
			check(adapter.flow_texture.get_image().get_data()==adapter.flow_image.get_data(),"GPU flow readback exact "+label)
		adapter.free()
	print("V116 PACK RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
