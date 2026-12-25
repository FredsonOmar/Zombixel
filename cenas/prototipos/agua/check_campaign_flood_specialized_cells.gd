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
func exact(a,b) -> bool:
	return a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.suspended.to_byte_array()==b.suspended.to_byte_array() and a.settled.to_byte_array()==b.settled.to_byte_array() and a.foam_mass.to_byte_array()==b.foam_mass.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array()
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var reference=GRID
	var literal:=not OS.get_cmdline_user_args().is_empty()
	if literal: reference=load(OS.get_cmdline_user_args()[0])
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var a=reference.new(layout,fixture[0],fixture[1])
		var b=GRID.new(layout,fixture[0],fixture[1])
		var label:=str(fixture[1])
		if not literal: a.fast_specialized_cells=false
		b.fast_specialized_cells=true
		for g in [a,b]:
			g.enable_soil_weather()
			g.enable_canopy_weather()
			g.enable_sediments()
			g.contact_enabled=true
			g.profile_step_phases=true
			g.advance_weather(0.1)
		var dry: Dictionary=a.export_state()
		var cell: int=a.solid.find(0)
		var other: int=a.solid.find(0,cell+1)
		for phase in ["clean_dense","empty","manual","automatic","overlap","storm","recession"]:
			if phase!="recession":
				for g in [a,b]:
					check(g.restore_state(dry),"restore "+label+" "+phase)
					g.set_rainfall(0.0)
					g.drains.clear()
					g.distributed_drains.clear()
					if phase in ["manual","overlap"]: g.set_drain(cell,0.008)
					if phase in ["automatic","overlap"]:
						g.distributed_drains[cell]=0.004
						if other>=0: g.distributed_drains[other]=0.002
					if phase!="storm":
						for i in g.water.size():
							if g.solid[i]!=0: continue
							g.inject(i,0.025+0.01*(i%7))
							if i%3==0 and phase!="clean_dense": g.add_sediment(i,0.004)
					else: g.set_rainfall(500.0)
			else:
				for g in [a,b]: g.set_rainfall(0.0)
			var skipped_before: int=b.empty_mobile_steps
			var specialized_before: int=b.specialized_cell_steps
			var times: Array=[[],[]]
			var cells: Array=[[],[]]
			var equal:=true
			var budget:=true
			for j in 24:
				for mode in ([0,1] if j%2==0 else [1,0]):
					var g=a if mode==0 else b
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					times[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					cells[mode].append(g.phase_cells_us/1000.0)
				equal=equal and exact(a,b)
				budget=budget and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001
			check(equal and budget,"exact state and balance "+label+" "+phase)
			if phase in ["storm","recession"]: check(b.specialized_cell_steps-specialized_before==24,"clear path exercised "+label+" "+phase)
			else: check(b.specialized_cell_steps-specialized_before==24,"specialization exercised "+label+" "+phase)
			if phase=="empty": check(b.drained_total==0.0 and b.distributed_out==0.0,"empty drains remain zero "+label)
			if phase=="manual": check(b.drained_total>0.0 and b.distributed_out==0.0,"manual only "+label)
			if phase=="automatic": check(b.drained_total>0.0 and b.drained_total==b.distributed_out,"automatic only "+label)
			if phase=="overlap": check(b.drained_total>b.distributed_out and b.distributed_out>0.0,"both drain types "+label)
			print("BENCH ",label," ",phase," solver=",median(times[0]),"/",median(times[1])," cells=",median(cells[0]),"/",median(cells[1])," empty_steps=",b.empty_mobile_steps-skipped_before," specialized=",b.specialized_cell_steps-specialized_before)
		for g in [a,b]:
			check(g.restore_state(dry),"transition restore "+label)
			g.drains.clear()
			g.distributed_drains.clear()
			g.set_rainfall(0.0)
		# Mutate public dictionaries between consecutive steps; manual wins
		# even for a present key with zero capacity. No cache of dictionaries.
		for mode in range(7):
			for g in [a,b]:
				if mode==0: g.distributed_drains[cell]=0.003
				if mode==1: g.set_drain(cell,0.008)
				if mode==2: g.drains[cell]=0.0
				if mode==3: g.set_drain(cell,0.0)
				if mode==4: g.distributed_drains.clear()
				if mode==5: g.set_drain(cell,0.008)
				g.inject(cell,0.025)
				g.add_sediment(cell,0.002)
				if mode==6: g.advance(0.1)
				else: g.advance_weather(0.1)
			check(exact(a,b) and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"dynamic drain transition "+label+" "+str(mode))
		# Explicitly exercise the alternative solver/axis/seam flags.
		for mode in range(12):
			for g in [a,b]:
				check(g.restore_state(dry),"face flags restore "+label+" "+str(mode))
				g.fast_solver=mode!=0
				g.fast_face_terms=mode!=1
				g.fast_wet_updates=mode!=2
				g.fast_seam_filter=mode==3
				g.contact_enabled=mode!=4
				g.sediment_enabled=mode!=5
				g.fast_soil_locals=mode!=6
				g.fast_cell_updates=mode!=7
				g.fast_inline_infiltration=mode!=8
				g.fast_drain_guards=mode!=9
				g.fast_foam_shelter=mode!=10
				g.fast_tracer_endpoints=mode==11
				g.fast_empty_entrainment=mode==11
				g.set_rainfall(0.0)
				for i in g.water.size():
					if g.solid[i]!=0 or i%19!=0: continue
					g.inject(i,0.035)
					if g.sediment_enabled: g.add_sediment(i,0.004)
			var equal:=true
			for j in 8:
				for g in [a,b]: g.advance_weather(0.1)
				equal=equal and exact(a,b)
			check(equal and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"face compatibility "+label+" "+str(mode))
	print("V161 SPECIALIZED CELLS RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
