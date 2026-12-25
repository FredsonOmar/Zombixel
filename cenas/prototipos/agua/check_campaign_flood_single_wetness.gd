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
func maximum(values: PackedFloat32Array) -> float:
	var result:=0.0
	for value in values: result=maxf(result,value)
	return result
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	# Small native windows keep the long sequence within the test budget.
	var survey=GRID.new(layout,Vector2(-2867,-1966),Vector2i(32,32))
	var canopy_origin:=Vector2(-2867,-1966)
	var found:=false
	for i in survey.canopy_capacity.size():
		if survey.canopy_capacity[i]>0.0 and survey.rain_exposed[i]!=0:
			canopy_origin=survey.center_at(i)-Vector2.ONE*1.75
			found=true
			break
	check(found,"native canopy site found")
	for fixture in [[Vector2(-2891,-1990),Vector2i(8,8)],[Vector2(-1432,-948),Vector2i(8,8)],[canopy_origin,Vector2i(8,8)]]:
		if not OS.get_cmdline_user_args().is_empty() and str(fixture[0])!=OS.get_cmdline_user_args()[0]: continue
		var g=GRID.new(layout,fixture[0],fixture[1])
		var control=GRID.new(layout,fixture[0],fixture[1])
		g.fast_single_wetness_write=true
		control.fast_single_wetness_write=false
		for model in [g,control]:
			model.enable_soil_weather()
			model.enable_canopy_weather()
			model.enable_sediments()
			model.contact_enabled=true
			model.set_rainfall(180.0)
		for j in 20:
			g.advance_weather(0.1)
			control.advance_weather(0.1)
		for model in [g,control]: model.set_rainfall(0.0)
		var exact: bool=g.export_state()==control.export_state() and g.flow.to_byte_array()==control.flow.to_byte_array() and g.wetness.to_byte_array()==control.wetness.to_byte_array()
		var compared:=0
		var initial: Dictionary=g.diagnostics()
		if fixture[0]==canopy_origin: check(initial.canopy_m3>0.0,"canopy retention exercised")
		check(initial.rain_m3>0.0 and initial.stored_m3+initial.canopy_m3+initial.soil_m3>0.0,"rain produced storage "+str(fixture[0]))
		print("START ",fixture[0]," ",initial.stored_m3," surface ",initial.soil_m3," soil ",initial.canopy_m3," canopy")
		var surface_at:=-1.0
		var soil_at:=-1.0
		var visual_at:=-1.0
		var balanced:=true
		var elapsed:=0.0
		# 1500 s simulated cap. No restore, injection, or artificial drainage.
		for j in 15000:
			g.advance_weather(0.1)
			control.advance_weather(0.1)
			elapsed=(j+1)*0.1
			if (j+1)%10!=0: continue
			compared+=1
			exact=exact and g.export_state()==control.export_state() and g.flow.to_byte_array()==control.flow.to_byte_array() and g.wetness.to_byte_array()==control.wetness.to_byte_array()
			var d: Dictionary=g.diagnostics()
			var wet: float=maximum(g.wetness)
			balanced=balanced and absf(d.error_m3)<0.000001 and absf(g.sediment_budget().error_kg)<0.00000001
			if surface_at<0.0 and g.water.count(0.0)==g.water.size() and d.canopy_m3<=0.000000001: surface_at=elapsed
			if soil_at<0.0 and d.soil_m3<=0.000000001: soil_at=elapsed
			if visual_at<0.0 and wet<=0.01: visual_at=elapsed
			if (j+1)%3000==0 or (surface_at>0.0 and soil_at>0.0 and visual_at>0.0 and d.canopy_m3==0.0 and g.single_wetness_steps>0):
				print("DRY ",fixture[0]," t=",elapsed," surface=",d.stored_m3," canopy=",d.canopy_m3," soil=",d.soil_m3," wetness=",wet)
			if surface_at>0.0 and soil_at>0.0 and visual_at>0.0 and d.canopy_m3==0.0 and g.single_wetness_steps>0: break
		check(exact,"paired natural states exact "+str(fixture[0]))
		check(g.single_wetness_steps>0,"wetness only exercised "+str(fixture[0]))
		print("COMPARE ",fixture[0]," samples=",compared," single-write steps=",g.single_wetness_steps)
		check(balanced,"natural drying balances "+str(fixture[0]))
		var final: Dictionary=g.diagnostics()
		check(surface_at>0.0 and soil_at>0.0 and visual_at>0.0 and final.stored_m3==0.0 and final.canopy_m3<=0.000000001 and final.soil_m3<=0.000000001 and maximum(g.wetness)<=0.01,"all drying thresholds reached "+str(fixture[0]))
		check(final.stored_m3<=initial.stored_m3+initial.canopy_m3+0.000000001,"surface recession "+str(fixture[0]))
		print("DRY SUMMARY ",fixture[0]," elapsed=",elapsed," surface_at=",surface_at," soil_at=",soil_at," visual_at=",visual_at," remaining_surface=",final.stored_m3," remaining_soil=",final.soil_m3," wetness=",maximum(g.wetness))
	print("V144 SINGLE WETNESS RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
