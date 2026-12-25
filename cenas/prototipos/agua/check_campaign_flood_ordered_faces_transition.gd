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
func equal_state(a,b) -> bool:
	return a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array()
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var a=GRID.new(layout,Vector2(-2891,-1990),Vector2i(33,33))
	var b=GRID.new(layout,Vector2(-2891,-1990),Vector2i(33,33))
	for g in [a,b]:
		g.enable_soil_weather()
		g.enable_canopy_weather()
		g.enable_sediments()
		g.contact_enabled=true
		g.advance_weather(0.1)
	b.fast_ordered_faces=true
	var initial: Dictionary=a.export_state()
	# Nine bands, including a partial band of 65 cells. Two occupied
	# bands are permitted; a third forces the full reference traversal.
	b.water.fill(0.0)
	b.water[0]=-0.0
	b.water[127]=0.001
	b.water[1088]=0.001
	check(b._ordered_faces().size()<b.faces.size(),"two bands including partial tail accepted")
	b.water[128]=0.001
	check(b._ordered_faces()==b.faces,"third occupied band rejected")
	b.water[128]=0.0
	b.water[1088]=0.0
	check(b._ordered_faces().size()<b.faces.size(),"return to localized water accepted")
	check(b.restore_state(initial),"restore valid checkpoint after synthetic probe")
	for g in [a,b]:
		g.set_rainfall(0.0)
		g.inject(g.solid.find(0),0.025)
	var start: int=b.ordered_face_steps
	for g in [a,b]: g.advance_weather(0.1)
	check(b.ordered_face_steps==start+1 and equal_state(a,b),"localized water exact")
	var reject_before: int=b.ordered_face_rejects
	var build_before: int=b.ordered_face_checks
	for g in [a,b]:
		for band in range(2,9):
			for i in range(band*128,mini((band+1)*128,g.water.size())):
				if g.solid[i]==0:
					g.inject(i,0.025)
					g.add_sediment(i,0.001)
					break
		g.advance_weather(0.1)
	check(b.ordered_face_rejects==reject_before+1 and b.ordered_face_checks==build_before and equal_state(a,b),"scattered expansion rejected with same state")
	var preflight_before: int=b.ordered_face_checks
	for g in [a,b]:
		g.set_rainfall(500.0)
		g.advance_weather(0.1)
	check(b.ordered_face_checks==preflight_before and equal_state(a,b),"rain restart bypasses preflight")
	check(absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"transition budgets conserved")
	print("V148 TRANSITION RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
