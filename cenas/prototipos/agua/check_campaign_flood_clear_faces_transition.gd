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
	return a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.sediment_delta.to_byte_array()==b.sediment_delta.to_byte_array() and a.foam_delta.to_byte_array()==b.foam_delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array()
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	var a=GRID.new(layout,Vector2(-1432,-948),Vector2i(96,48))
	var b=GRID.new(layout,Vector2(-1432,-948),Vector2i(96,48))
	a.fast_clear_faces=false
	b.fast_clear_faces=true
	check(not a.seam_faces.is_empty(),"native seam available")
	if a.seam_faces.is_empty():
		quit(1)
		return
	var edge: Vector2i=a.seam_faces.keys()[0]
	for g in [a,b]:
		g.enable_sediments()
		g.contact_enabled=true
		var isolated: Array[Vector2i]=[edge]
		g.faces=isolated
		g.natural_bed[edge.x]=0.0
		g.natural_bed[edge.y]=0.0
		g.weather_bed[edge.x]=0.0
		g.weather_bed[edge.y]=0.0
		g.inject(edge.x,0.16)
		g.advance_weather(0.1)
	check(exact(a,b) and b.clear_face_steps==1 and b.seam_transfer>0.0,"clear path with native seam")
	for g in [a,b]:
		g.add_sediment(edge.x,0.01)
		g.suspended[edge.x]=g.settled[edge.x]
		g.settled[edge.x]=0.0
		g.inject(edge.x,0.04)
		g.advance_weather(0.1)
	check(exact(a,b) and b.clear_face_steps==1 and b.specialized_face_steps==1 and b.sediment_delta[edge.y]>0.0,"mobile injection switches to V158")
	for g in [a,b]:
		g.fast_seam_filter=true
		g.advance_weather(0.1)
	check(exact(a,b) and b.clear_face_steps==1 and b.specialized_face_steps==1,"seam filter uses generic fallback")
	for g in [a,b]:
		g.fast_seam_filter=false
		g.fast_wet_updates=false
		g.advance_weather(0.1)
	check(exact(a,b) and b.clear_face_steps==1 and b.specialized_face_steps==1,"legacy wet updates use fallback")
	check(absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"transition budgets")
	var c=GRID.new(layout,Vector2(-1432,-948),Vector2i(8,8))
	var d=GRID.new(layout,Vector2(-1432,-948),Vector2i(8,8))
	c.fast_clear_faces=false
	d.fast_clear_faces=true
	for g in [c,d]:
		g.contact_enabled=true
		g.inject(g.solid.find(0),0.16)
		g.advance(0.1)
	check(exact(c,d) and d.clear_face_steps==1,"sediment disabled with contact")
	for g in [c,d]:
		g.contact_enabled=false
		g.advance(0.1)
	check(exact(c,d) and d.clear_face_steps==1,"tracking disabled uses fallback")
	print("V159 CLEAR TRANSITION RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
