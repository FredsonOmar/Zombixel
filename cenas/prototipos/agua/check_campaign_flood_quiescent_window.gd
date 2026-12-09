extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const GRID:=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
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
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2867,-1966),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var a=GRID.new(layout,fixture[0],fixture[1])
		var b=GRID.new(layout,fixture[0],fixture[1])
		a.fast_quiescent_window=false
		b.fast_quiescent_window=true
		for grid in [a,b]:
			grid.contact_enabled=true
			grid.enable_sediments()
			grid.enable_soil_weather()
			grid.enable_canopy_weather()
			grid.profile_step_phases=true
		var label:=str(fixture[1])
		var states_equal:=true
		var flow_equal:=true
		var conserved:=true
		var sediment_seen:=false
		var foam_seen:=false
		for phase in ["dry","light","storm","inundated","recession"]:
			if phase=="light":
				for grid in [a,b]: grid.set_rainfall(12.0)
			if phase=="storm":
				for grid in [a,b]: grid.set_rainfall(500.0)
			if phase=="inundated":
				for i in a.water.size():
					if a.solid[i]!=0: continue
					for grid in [a,b]:
						grid.inject(i,0.012+0.018*(i%7))
						if i%3==0:
							grid.add_sediment(i,0.004)
							# Seed a nonzero visual tracer without altering water or sediment.
							grid.foam_mass[i]=grid.water[i]*0.15
						if i%113==0: grid.set_drain(i,0.01)
			if phase=="recession":
				for grid in [a,b]: grid.set_rainfall(0.0)
			var times: Array=[[],[]]
			var phases: Array=[[[],[],[]],[[],[],[]]]
			for step in 48:
				for index in ([0,1] if step%2==0 else [1,0]):
					var grid=a if index==0 else b
					var start:=Time.get_ticks_usec()
					grid.advance_weather(0.1)
					times[index].append(float(Time.get_ticks_usec()-start)/1000.0)
					phases[index][0].append(float(grid.phase_rain_us)/1000.0)
					phases[index][1].append(float(grid.phase_faces_us)/1000.0)
					phases[index][2].append(float(grid.phase_cells_us)/1000.0)
				states_equal=states_equal and a.export_state()==b.export_state()
				flow_equal=flow_equal and a.flow==b.flow
				conserved=conserved and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001 and b.diagnostics().solid_m3==0.0
				for i in b.water.size():
					sediment_seen=sediment_seen or b.suspended[i]>0.0
					foam_seen=foam_seen or b.foam_mass[i]>0.0
			print("BENCH ",label," ",phase," old=",median(times[0])," new=",median(times[1]))
			for index in 2:
				print("PHASE ",index," rain/reset=",median(phases[index][0])," faces=",median(phases[index][1])," cells=",median(phases[index][2]))
		check(states_equal,"all 240 exported states identical "+label)
		check(flow_equal,"all 240 flow buffers identical "+label)
		check(conserved,"water and sediment budgets conserved "+label)
		check(sediment_seen and foam_seen,"nonzero tracers exercised "+label)
		var state: Dictionary=b.export_state()
		var resumed=GRID.new(layout,fixture[0],fixture[1])
		check(resumed.restore_state(state),"checkpoint restore "+label)
		resumed.contact_enabled=true
		b.advance_weather(0.1)
		resumed.advance_weather(0.1)
		check(resumed.export_state()==b.export_state() and resumed.flow==b.flow,"exact continuation "+label)
		# Compare fallbacks from a common checkpoint, including no-weather advance.
		var common: Dictionary=b.export_state()
		for mode in [0,1,2]:
			check(a.restore_state(common) and b.restore_state(common),"fallback checkpoint "+label+" "+str(mode))
			for grid in [a,b]:
				grid.fast_wet_updates=mode!=0
				grid.soil_weather=mode!=1
				if mode==2: grid.advance(0.1)
				else: grid.advance_weather(0.1)
			check(a.export_state()==b.export_state() and a.flow==b.flow,"fallback exact "+label+" "+str(mode))
		# Use independent, fresh grids for guards and mutation tests.
		var x=GRID.new(layout,fixture[0],fixture[1])
		var y=GRID.new(layout,fixture[0],fixture[1])
		x.fast_quiescent_window=false
		y.fast_quiescent_window=true
		x.fast_rain_scan=false
		y.fast_rain_scan=true
		var cell: int=x.solid.find(0)
		check(cell>=0,"valid guard fixture "+label)
		for grid in [x,y]:
			grid.enable_soil_weather()
			grid.enable_sediments()
			grid.contact_enabled=true
			grid.add_sediment(cell,0.01)
			grid.flow[cell]=Vector2(1,0)
			grid.advance_weather(0.1)
		check(y.quiescent_steps==1 and x.export_state()==y.export_state() and x.flow==y.flow,"settled-only dry window and stale flow "+label)
		for condition in ["wetness","soil","suspended","foam","water"]:
			var before: int=y.quiescent_steps
			# Deliberate synthetic guard probes; compare reference, not physical budgets.
			for grid in [x,y]:
				grid.water.fill(0.0)
				grid.wetness.fill(0.0)
				grid.soil_water.fill(0.0)
				grid.suspended.fill(0.0)
				grid.foam_mass.fill(0.0)
				match condition:
					"wetness": grid.wetness[cell]=0.4
					"soil":
						grid.soil_capacity[cell]=0.005
						grid.soil_water[cell]=0.001
					"suspended": grid.suspended[cell]=0.001
					"foam": grid.foam_mass[cell]=0.001
					"water": grid.water[cell]=0.001
				grid.advance_weather(0.1)
			check(y.quiescent_steps==before and x.export_state()==y.export_state() and x.flow==y.flow,"residual guard "+condition+" "+label)
		for grid in [x,y]:
			grid.set_rainfall(12.0)
			grid.advance_weather(0.1)
		check(x.export_state()==y.export_state() and x.flow==y.flow,"first rain exact "+label)
		var key: PackedByteArray=y.rain_mask_key.duplicate()
		for grid in [x,y]:
			grid.rain_exposed[cell]=0 if grid.rain_exposed[cell]!=0 else 1
			grid.advance_weather(0.1)
		check(y.rain_mask_key!=key and y.rain_mask_key==y.rain_exposed and x.export_state()==y.export_state() and x.flow==y.flow,"edited rain exposure exact "+label)
		for grid in [x,y]:
			grid.rain_exposed[cell]=key[cell]
			grid.advance_weather(0.1)
		check(y.rain_mask_key==key and x.export_state()==y.export_state() and x.flow==y.flow,"restored rain exposure exact "+label)

	print("V134 QUIESCENT WINDOW RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
