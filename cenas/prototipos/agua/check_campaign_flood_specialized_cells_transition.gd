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
func exact(a,b) -> bool:
	return a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.wetness.to_byte_array()==b.wetness.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array()
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var a=GRID.new(layout,Vector2(-1424,-944),Vector2i(8,8))
	var b=GRID.new(layout,Vector2(-1424,-944),Vector2i(8,8))
	a.fast_specialized_cells=false
	b.fast_specialized_cells=true
	var cell: int=a.solid.find(0)
	for g in [a,b]:
		g.enable_soil_weather()
		g.enable_sediments()
		g.contact_enabled=true
		g.wetness[cell]=0.5
		g.advance_weather(0.1)
	check(exact(a,b) and b.specialized_cell_steps==0 and b.wetness_only_steps>0,"dry wetness-only fallback")
	for g in [a,b]:
		g.inject(cell,0.08)
		g.add_sediment(cell,0.004)
		g.advance_weather(0.1)
	check(exact(a,b) and b.specialized_cell_steps==1,"active soil specialization")
	for g in [a,b]:
		g.fast_soil_locals=false
		g.advance_weather(0.1)
	check(exact(a,b) and b.specialized_cell_steps==1,"legacy soil fallback")
	for g in [a,b]:
		g.fast_soil_locals=true
		g.fast_foam_shelter=false
		g.advance_weather(0.1)
	check(exact(a,b) and b.specialized_cell_steps==1,"legacy foam fallback")
	for g in [a,b]:
		g.fast_foam_shelter=true
		g.fast_tracer_endpoints=true
		g.fast_empty_entrainment=true
		g.advance_weather(0.1)
	check(exact(a,b) and b.specialized_cell_steps==2,"optional tracer flags active")
	for g in [a,b]: g.advance(0.1)
	check(exact(a,b) and b.specialized_cell_steps==2,"nonweather fallback")
	for g in [a,b]:
		g.advance_weather(0.1)
	check(exact(a,b) and b.specialized_cell_steps==3,"specialization resumes")
	check(absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"transition budgets")
	print("V161 CELL TRANSITION RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
