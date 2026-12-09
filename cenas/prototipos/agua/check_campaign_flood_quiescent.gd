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
func median(samples: Array[float]) -> float:
	samples.sort()
	return (samples[samples.size()/2-1]+samples[samples.size()/2])*0.5
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [
		[Vector2(-1424,-944),Vector2i(96,48)],
		[Vector2(-2867,-1966),Vector2i(128,128)],
		[Vector2(-1424,-944),Vector2i(1,32)]
	]:
		var a=GRID.new(layout,fixture[0],fixture[1])
		var b=GRID.new(layout,fixture[0],fixture[1])
		a.fast_cell_updates=false
		b.fast_cell_updates=true
		for grid in [a,b]:
			grid.contact_enabled=true
			grid.enable_sediments()
			grid.enable_soil_weather()
			grid.enable_canopy_weather()
		var label:=str(fixture[1])
		var states_equal:=true
		var flow_equal:=true
		var conserved:=true
		for phase in ["dry","sparse","rain","recession"]:
			if phase=="sparse":
				var injected:=0
				for i in a.water.size():
					if a.solid[i]!=0 or i%131!=0: continue
					for grid in [a,b]:
						grid.inject(i,0.05+0.01*(i%7))
						grid.add_sediment(i,0.003)
						grid.set_drain(i,0.0002)
					injected+=1
				check(injected>0,"sparse inputs and drains "+label)
			if phase=="rain":
				for grid in [a,b]: grid.set_rainfall(180.0)
			if phase=="recession":
				for grid in [a,b]: grid.set_rainfall(0.0)
			var old_times: Array[float]=[]
			var new_times: Array[float]=[]
			for step in 12:
				# Alternate execution order to reduce timing bias.
				for grid in ([a,b] if step%2==0 else [b,a]):
					var start:=Time.get_ticks_usec()
					grid.advance_weather(0.1)
					var elapsed:=float(Time.get_ticks_usec()-start)/1000.0
					if grid==a: old_times.append(elapsed)
					else: new_times.append(elapsed)
				states_equal=states_equal and a.export_state()==b.export_state()
				flow_equal=flow_equal and a.flow==b.flow
				conserved=conserved and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001 and b.diagnostics().solid_m3==0.0
			print("BENCH ",label," ",phase," old=",median(old_times)," new=",median(new_times))
		check(states_equal,"all 48 exported states identical "+label)
		check(flow_equal,"all 48 flow buffers identical "+label)
		check(conserved,"water and sediment balances conserved "+label)
		var state: Dictionary=b.export_state()
		var resumed=GRID.new(layout,fixture[0],fixture[1])
		check(resumed.restore_state(state),"checkpoint restore "+label)
		resumed.contact_enabled=true
		b.advance_weather(0.1)
		resumed.advance_weather(0.1)
		check(resumed.export_state()==b.export_state() and resumed.flow==b.flow,"exact continuation "+label)
	print("V106 QUIESCENT RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
