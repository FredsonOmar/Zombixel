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
func buffers(a: Node3D) -> Array:
	return [a.field.get_data(),a.flow_image.get_data(),a.tracer_image.get_data(),a.soil_image.get_data()]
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
		var adapters: Array[Node3D]=[]
		for mode in 2:
			var a:=ADAPTER.new()
			a.fast_deposit_pack=mode==1
			root.add_child(a)
			a.setup(grid)
			a.set_process(false)
			adapters.append(a)
		var initial: Dictionary=grid.export_state()
		var label:=str(fixture[1])
		var exact:=true
		var conserved:=true
		var changed:=0
		var prior:=buffers(adapters[0])
		for phase in ["dry","storm","inundated","recession","deposited"]:
			if phase=="storm": grid.set_rainfall(500.0)
			if phase=="inundated":
				for i in grid.water.size():
					if grid.solid[i]!=0: continue
					grid.inject(i,0.012+0.018*(i%7))
					if i%3==0:
						grid.add_sediment(i,0.004)
						grid.foam_mass[i]=grid.water[i]*0.15
			if phase=="recession": grid.set_rainfall(0.0)
			if phase=="deposited":
				check(grid.restore_state(initial),"dry checkpoint before deposition "+label)
			var times: Array=[[],[]]
			var tracer_times: Array=[[],[]]
			var old_calls: int=adapters[1].deposit_pack_calls
			for step in 12:
				if phase=="deposited":
					for i in range(step,grid.water.size(),17):
						if grid.solid[i]==0: grid.add_sediment(i,0.004)
				grid.advance_weather(0.1)
				var state: Dictionary=grid.export_state()
				var heights: Array=[0.0,0.0]
				for mode in ([0,1] if step%2==0 else [1,0]):
					adapters[mode].profile_tracer_pack=true
					var start:=Time.get_ticks_usec()
					heights[mode]=adapters[mode].pack_fields()
					times[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					tracer_times[mode].append(float(adapters[mode].tracer_pack_us)/1000.0)
				var current:=buffers(adapters[0])
				exact=exact and current==buffers(adapters[1]) and heights[0]==heights[1]
				if current!=prior: changed+=1
				prior=current
				conserved=conserved and grid.export_state()==state and absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001
			print("BENCH ",label," ",phase," old=",median(times[0])," new=",median(times[1])," tracer old/new=",median(tracer_times[0]),"/",median(tracer_times[1])," fast calls=",adapters[1].deposit_pack_calls-old_calls)
			if phase=="deposited": check(adapters[1].deposit_pack_calls-old_calls==12,"deposited-only fast path exercised "+label)
		check(exact,"60 field comparisons exact "+label)
		check(changed>=24,"changing field states exercised "+label)
		check(conserved,"hydraulic state and budgets preserved "+label)
		for mode in [0,1,2,0]:
			grid.weather_surface=mode!=0
			grid.natural_weather=mode==2
			var h0: float=adapters[0].pack_fields()
			var h1: float=adapters[1].pack_fields()
			exact=exact and h0==h1 and buffers(adapters[0])==buffers(adapters[1])
		check(exact,"all terrain modes exact "+label)
		var index:=0
		grid.bed[index]+=0.125
		grid.solid[index]=1-grid.solid[index]
		adapters[0].pack_fields()
		adapters[1].pack_fields()
		check(buffers(adapters[0])==buffers(adapters[1]),"changed static source invalidates cache "+label)
		if DisplayServer.get_name()!="headless":
			check(adapters[1].tracer_texture.get_image().get_data()==adapters[1].tracer_image.get_data(),"GPU tracer readback exact "+label)
		for a in adapters: a.free()
	print("V120 DEPOSIT PACK RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
