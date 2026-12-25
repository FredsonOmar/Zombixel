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
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-1424,-944)
	for dims in [Vector2i(32,32),Vector2i(96,48),Vector2i(1,32)]:
		var model=GRID.new(layout,at,dims)
		model.contact_enabled=true
		model.enable_sediments()
		model.enable_soil_weather()
		model.enable_canopy_weather()
		for i in model.water.size():
			if model.solid[i]!=0: continue
			if i%7==0 or (i%dims.x<dims.x/3 and i/dims.x<dims.y/2):
				model.inject(i,0.015+0.006*(i%13))
				model.add_sediment(i,0.002)
		var initial: Dictionary=model.export_state()
		var equivalent:=true
		var flow_equal:=true
		var budgets:=true
		var old_times: Array[float]=[]
		var fast_times: Array[float]=[]
		for scenario in [0,1]:
			var a=GRID.new(layout,at,dims)
			var b=GRID.new(layout,at,dims)
			check(a.restore_state(initial) and b.restore_state(initial),"restore pair "+str(dims)+" scenario "+str(scenario))
			a.contact_enabled=true
			b.contact_enabled=true
			a.fast_solver=false
			b.fast_solver=true
			if scenario==1:
				a.set_rainfall(180.0)
				b.set_rainfall(180.0)
			for i in 24:
				var start:=Time.get_ticks_usec()
				if scenario==0: a.advance(0.1)
				else: a.advance_weather(0.1)
				old_times.append(float(Time.get_ticks_usec()-start)/1000.0)
				start=Time.get_ticks_usec()
				if scenario==0: b.advance(0.1)
				else: b.advance_weather(0.1)
				fast_times.append(float(Time.get_ticks_usec()-start)/1000.0)
				equivalent=equivalent and a.export_state()==b.export_state()
				flow_equal=flow_equal and a.flow==b.flow
				budgets=budgets and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001 and b.diagnostics().solid_m3==0.0
			print("BENCH ",dims," scenario=",scenario," old=",median(old_times.slice(scenario*24,(scenario+1)*24))," fast=",median(fast_times.slice(scenario*24,(scenario+1)*24)))
		check(equivalent,"all 48 evolving exported states identical "+str(dims))
		check(flow_equal,"all 48 flow buffers identical "+str(dims))
		check(budgets,"water and sediment budgets conserved "+str(dims))
	print("V102 SOLVER RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func median(a: Array) -> float:
	a.sort()
	return (float(a[a.size()/2-1])+float(a[a.size()/2]))*0.5
