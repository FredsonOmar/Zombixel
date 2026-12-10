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
	for reverse in [false,true]:
		var a=GRID.new(layout,Vector2(-1432,-948),Vector2i(96,48))
		var b=GRID.new(layout,Vector2(-1432,-948),Vector2i(96,48))
		a.fast_face_guards=false
		b.fast_face_guards=true
		check(not a.seam_faces.is_empty(),"native seams available")
		if a.seam_faces.is_empty(): continue
		var edge: Vector2i=a.seam_faces.keys()[0]
		var donor:=edge.y if reverse else edge.x
		for g in [a,b]:
			g.enable_sediments()
			g.contact_enabled=true
			var isolated: Array[Vector2i]=[edge]
			g.faces=isolated
			g.weather_bed[edge.x]=0.0
			g.weather_bed[edge.y]=0.0
			g.natural_bed[edge.x]=0.0
			g.natural_bed[edge.y]=0.0
			g.inject(donor,0.16)
			g.add_sediment(donor,0.01)
			g.advance_weather(0.1)
		check(b.seam_transfer>0.0 and a.seam_transfer==b.seam_transfer,"native seam transfer exact")
		check(a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array(),"native seam state and buffers exact")
		var previous: float=b.seam_transfer
		for g in [a,b]:
			g.seam_faces.clear()
			g.advance_weather(0.1)
		check(b.seam_transfer==previous and a.export_state()==b.export_state(),"removed seam stops accounting")
		for g in [a,b]:
			g.seam_faces[edge]=true
			g.advance_weather(0.1)
		check(b.seam_transfer>previous and a.export_state()==b.export_state(),"restored seam resumes accounting")
		check(absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"seam budgets conserved")
		print("SEAM reverse=",reverse," transferred=",b.seam_transfer)
	print("V155 SEAM RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
