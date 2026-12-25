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
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var a=GRID.new(layout,fixture[0],fixture[1])
		var b=GRID.new(layout,fixture[0],fixture[1])
		var label:=str(fixture[1])
		a.fast_single_wetness_write=false
		b.fast_single_wetness_write=true
		for g in [a,b]:
			g.enable_soil_weather()
			g.enable_canopy_weather()
			g.enable_sediments()
			g.contact_enabled=true
			g.profile_step_phases=true
			g.set_rainfall(180.0)
			for j in 16: g.advance_weather(0.1)
			g.set_rainfall(0.0)
			var residual: Dictionary=g.export_state()
			var drained:=0.0
			for i in residual.water.size():
				drained+=residual.water[i]+residual.canopy_water[i]
				residual.water[i]=0.0
				residual.canopy_water[i]=0.0
			residual.drained_total+=drained
			check(g.restore_state(residual),"surface-free residual checkpoint "+label)
		for phase in ["residual","wetness_only","sparse_water","storm","inundated","recession"]:
			if phase=="wetness_only":
				for g in [a,b]:
					var exhausted: Dictionary=g.export_state()
					exhausted.soil_water.fill(0.0)
					check(g.restore_state(exhausted),"exhausted soil checkpoint "+label)
			if phase=="sparse_water":
				for g in [a,b]:
					var cell: int=g.solid.find(0)
					g.inject(cell,0.002)
			if phase=="storm":
				for g in [a,b]: g.set_rainfall(500.0)
			if phase=="inundated":
				for i in a.water.size():
					if a.solid[i]!=0: continue
					for g in [a,b]:
						g.inject(i,0.025+0.01*(i%7))
						if i%3==0: g.add_sediment(i,0.004)
			if phase=="recession":
				for g in [a,b]: g.set_rainfall(0.0)
			var times: Array=[[],[]]
			var faces: Array=[[],[]]
			var cells: Array=[[],[]]
			var exact:=true
			var balanced:=true
			var skipped: int=b.single_wetness_steps
			for j in 48:
				for mode in ([0,1] if j%2==0 else [1,0]):
					var g=a if mode==0 else b
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					times[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					faces[mode].append(g.phase_faces_us/1000.0)
					cells[mode].append(g.phase_cells_us/1000.0)
				exact=exact and a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array()
				balanced=balanced and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001
			check(exact and balanced,"exact and conserved "+label+" "+phase)
			if phase=="residual": check(b.single_wetness_steps==skipped,"active soil retained "+label)
			if phase=="wetness_only": check(b.single_wetness_steps-skipped==48,"all wetness-only steps used "+label)
			if phase=="storm" or phase=="inundated": check(b.single_wetness_steps==skipped,"wet cells retained "+label+" "+phase)
			print("BENCH ",label," ",phase," solver=",median(times[0]),"/",median(times[1])," faces=",median(faces[0]),"/",median(faces[1])," cells=",median(cells[0]),"/",median(cells[1])," skipped=",b.single_wetness_steps-skipped)
		# Explicit fallback and fresh injection after a dry face skip.
		for mode in [0,1,2,3,4,5]:
			for g in [a,b]:
				g.water.fill(0.0)
				g.wetness.fill(0.2)
				g.soil_water.fill(0.0)
				g.canopy_water.fill(0.0)
				g.suspended.fill(0.0)
				g.foam_mass.fill(0.0)
				g.fast_solver=mode!=0
				g.fast_cell_updates=mode!=1
				g.fast_wet_updates=mode!=3
				g.fast_soil_locals=mode!=4
				g.fast_dry_cells=mode!=5
				if mode==2: g.advance(0.1)
				else: g.advance_weather(0.1)
			check(a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array(),"fallback exact "+label+" "+str(mode))
		# Synthetic mobile tracer, pore and drain probes on zero surface water.
		for mode in [0,1,2]:
			for g in [a,b]:
				g.fast_solver=true
				g.fast_cell_updates=true
				g.fast_wet_updates=true
				g.fast_soil_locals=true
				g.fast_dry_cells=true
				g.water.fill(0.0)
				g.wetness.fill(0.2)
				g.soil_water.fill(0.0)
				g.canopy_water.fill(0.0)
				g.suspended.fill(0.0)
				g.foam_mass.fill(0.0)
				var cell: int=g.solid.find(0)
				g.suspended[cell]=0.005
				g.foam_mass[cell]=0.001
				g.soil_capacity[cell]=0.005
				g.soil_water[cell]=0.007 if mode==1 else 0.002
				g.set_drain(cell,0.01)
				if mode==2: g.inject(cell,0.002)
				g.advance_weather(0.1)
			check(a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array(),"mobile tracer and edited soil probe "+label+" "+str(mode))
		# Probe byte-exact wetness, scratch resets and restart of weather.
		for g in [a,b]:
			g.fast_solver=true
			g.fast_cell_updates=true
			g.fast_wet_updates=true
			g.fast_soil_locals=true
			g.fast_dry_cells=true
			g.set_rainfall(0.0)
			g.water.fill(0.0)
			g.soil_water.fill(0.0)
			g.canopy_water.fill(0.0)
			g.suspended.fill(0.0)
			g.foam_mass.fill(0.0)
			g.wetness.fill(0.25)
			g.wetness[0]=-0.0
			g.wetness[1]=-0.25
			g.wetness[2]=1.401298464324817e-45
			g.wetness[3]=0.0
			g.delta.fill(0.001)
			g.sediment_delta.fill(0.002)
			g.foam_delta.fill(0.003)
			g.flow.fill(Vector2(0.1,-0.2))
			g.face_power.fill(0.5)
			g.advance_weather(0.1)
		check(a.export_state()==b.export_state() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array(),"signed zero and scratch reset exact "+label)
		for g in [a,b]:
			g.set_rainfall(12.0)
			g.advance_weather(0.1)
		check(a.export_state()==b.export_state() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.flow.to_byte_array()==b.flow.to_byte_array(),"immediate rain restart exact "+label)
	print("V144 SINGLE WETNESS PROFILE RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
