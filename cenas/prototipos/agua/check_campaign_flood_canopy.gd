extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const GRID:=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd")
const CODEC:=preload("res://cenas/prototipos/agua/campaign_flood_checkpoint.gd")
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var layout:=WORLD.new()
	layout.generate(812)
	var at:=Vector2(-2867,-1966)
	var dims:=Vector2i(32,32)
	var grid:=GRID.new(layout,at,dims)
	var control:=GRID.new(layout,at,dims)
	check(grid.canopy_cells.size()>0,"native canopy eligible cells")
	check(grid.enable_canopy_weather(),"canopy weather enabled")
	var valid:=true
	var routed:=0
	var capacity:=0.0
	for i in grid.canopy_cells:
		var j:=grid.canopy_targets[i]
		valid=valid and j>=0 and grid.rain_exposed[j]!=0 and grid.solid[j]==0 and grid.center_at(i).distance_to(grid.center_at(j))<=1.415
		if j!=i: routed+=1
		capacity+=grid.canopy_capacity[i]
	check(valid and routed>0,"drips routed to nearby exposed ground")
	print("CANOPY cells/routed/capacity litres ",grid.canopy_cells.size(),"/",routed,"/",capacity*1000.0)
	for model in [grid,control]:
		model.enable_soil_weather()
		model.enable_sediments()
		model.set_rainfall(180.0)
	for i in 20:
		grid.advance_weather(1.0)
		control.advance_weather(1.0)
	var stored:=grid.canopy_stored()
	check(stored>0.0 and stored<capacity,"finite interception during rain")
	check(absf(grid.rain_total-control.rain_total)<0.000000001,"same external rain input")
	check(absf(grid.diagnostics().error_m3)<0.000001 and grid.diagnostics().solid_m3==0.0,"rain budget conserved")
	check(grid.water!=control.water,"ground water redistributed")
	print("RAIN canopy litres ",stored*1000.0," budget ",grid.diagnostics())
	var args:=OS.get_cmdline_user_args()
	if not args.is_empty():
		var diff:=Image.create_empty(dims.x,dims.y,false,Image.FORMAT_RGB8)
		var max_delta:=0.0
		for i in grid.water.size(): max_delta=maxf(max_delta,absf(grid.water[i]-control.water[i]))
		for i in grid.water.size():
			var d: float=(grid.water[i]-control.water[i])/maxf(max_delta,0.000000000001)
			var color:=Color(0.12,0.12,0.12).lerp(Color(0.12,0.65,1.0) if d>0 else Color(1.0,0.32,0.12),absf(d))
			if grid.solid[i]!=0: color=Color(0.7,0.7,0.7)
			diff.set_pixel(i%dims.x,i/dims.x,color)
		diff.resize(768,768,Image.INTERPOLATE_NEAREST)
		check(diff.save_png(args[0].path_join("v77_redistribution_debug.png"))==OK,"redistribution diagnostic saved")
		print("MAX ground water difference ml ",max_delta*1000000.0)
	var state:=grid.export_state()
	var document:=CODEC.encode(grid,true)
	var decoded:=CODEC.decode(layout,document)
	check(not decoded.is_empty(),"v6 codec decode")
	if decoded.is_empty(): quit(1); return
	var copy: RefCounted=decoded.grid
	check(copy.export_state()==state,"v6 exact roundtrip")
	var bad:=state.duplicate(true)
	bad.canopy_water[grid.canopy_cells[0]]=100.0
	check(not copy.restore_state(bad) and copy.export_state()==state,"invalid canopy rejected atomically")
	bad=state.duplicate(true)
	bad.canopy_enabled=false
	check(not copy.restore_state(bad),"disabled nonempty storage rejected")
	bad=state.duplicate(true)
	bad.canopy_water.fill(0.0)
	check(not copy.restore_state(bad),"lost canopy water rejected by balance")
	grid.set_rainfall(0.0)
	copy.set_rainfall(0.0)
	var input:=grid.input_total
	for i in 45:
		grid.advance_weather(1.0)
		for j in 10: copy.advance_weather(0.1)
	var after:=grid.canopy_stored()
	print("DRY 45s canopy litres ",after*1000.0," expected ",stored*exp(-1.0)*1000.0)
	check(absf(after-stored*exp(-1.0))<0.000000001,"dry drainage follows exponential release")
	check(grid.export_state()==copy.export_state(),"fixed-step continuation after restore")
	check(grid.input_total==input and absf(grid.diagnostics().error_m3)<0.000001,"dry release adds no external water")
	for i in 180: grid.advance_weather(1.0)
	check(grid.canopy_stored()<stored*0.007,"canopy drains after rain")
	check(absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"final hydraulic and tracer balance")
	var heavy:=GRID.new(layout,at,dims)
	heavy.enable_canopy_weather()
	heavy.set_rainfall(500.0)
	for i in 60: heavy.advance_weather(1.0)
	var saturated:=heavy.canopy_stored()
	var saturated_cells:=0
	for i in heavy.canopy_cells:
		if heavy.canopy_water[i]>=heavy.canopy_capacity[i]*0.99: saturated_cells+=1
	print("SATURATION litres/cells ",saturated*1000.0,"/",saturated_cells)
	check(saturated_cells==heavy.canopy_cells.size() and saturated<=capacity,"extreme rain saturates but cannot overfill canopy")
	check(absf(heavy.diagnostics().error_m3)<0.000001 and heavy.diagnostics().solid_m3==0.0,"overflow conserves water")
	var legacy:=control.export_state()
	legacy.version=5
	legacy.erase("canopy_enabled")
	legacy.erase("canopy_water")
	var old_doc:=CODEC.encode(control,true)
	old_doc.payload=Marshalls.raw_to_base64(var_to_bytes(legacy))
	var old:=CODEC.decode(layout,old_doc)
	check(not old.is_empty() and not old.grid.canopy_enabled and old.grid.canopy_stored()==0.0 and old.grid.water==control.water,"legacy v5 migration")
	legacy.version=4
	for key in ["sediment_enabled","suspended","settled","foam_mass","sediment_input","sediment_out"]: legacy.erase(key)
	old_doc.payload=Marshalls.raw_to_base64(var_to_bytes(legacy))
	old=CODEC.decode(layout,old_doc)
	check(not old.is_empty() and not old.grid.canopy_enabled,"legacy v4 migration")
	# Full allowed cell count and codec byte limit, independent of rendering.
	var large:=GRID.new(layout,at,Vector2i(128,128))
	var length:=var_to_bytes(large.export_state()).size()
	print("MAX payload bytes ",length)
	check(length<=CODEC.MAX_BYTES,"max window payload fits existing limit")
	print("V77 CANOPY RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
