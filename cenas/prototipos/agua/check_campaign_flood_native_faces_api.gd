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
	for scenario in ["read_alias","setter_alias","helper_alias","late_add"]:
		var a=GRID.new(layout,Vector2(-2891,-1990),Vector2i(33,33))
		var b=GRID.new(layout,Vector2(-2891,-1990),Vector2i(33,33))
		b.fast_ordered_faces=true
		b.fast_native_face_proof=true
		for g in [a,b]:
			g.enable_soil_weather()
			g.enable_sediments()
			g.contact_enabled=true
			g.inject(g.solid.find(0),0.025)
			g.advance_weather(0.1)
		check(equal_state(a,b) and b.native_face_proof_steps==1 and b.ordered_face_key.is_empty(),"native initial exact "+scenario)
		var original: Dictionary=a.export_state()
		var alias_a: Array[Vector2i]
		var alias_b: Array[Vector2i]
		if scenario=="helper_alias":
			# Force a fallback from the public diagnostic helper, then restore.
			for g in [a,b]: g.water.fill(0.001)
			alias_a=a._ordered_faces()
			alias_b=b._ordered_faces()
			for g in [a,b]: check(g.restore_state(original),"restore helper probe "+scenario)
		elif scenario=="setter_alias":
			alias_a=a.faces.duplicate()
			alias_b=b.faces.duplicate()
			a.faces=alias_a
			b.faces=alias_b
		elif scenario=="read_alias":
			alias_a=a.faces
			alias_b=b.faces
		else:
			var i: int=a.solid.find(0)
			for g in [a,b]: g._add_face(i,i)
		check(b._native_faces_exposed,"external exposure detected "+scenario)
		var proof_before: int=b.native_face_proof_steps
		for g in [a,b]: g.advance_weather(0.1)
		check(equal_state(a,b) and b.native_face_proof_steps==proof_before and b.ordered_face_checks==1,"validation restored "+scenario)
		if scenario!="late_add":
			alias_a.reverse()
			alias_b.reverse()
			for g in [a,b]: g.advance_weather(0.1)
			check(equal_state(a,b) and not b.ordered_face_valid and b.ordered_face_checks==2 and b.native_face_proof_steps==proof_before,"retained alias edit detected "+scenario)
			alias_a.reverse()
			alias_b.reverse()
			for g in [a,b]: g.advance_weather(0.1)
			check(equal_state(a,b) and b.ordered_face_valid and b.ordered_face_checks==3,"restored order exact "+scenario)
		check(absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001,"budget exact "+scenario)
	print("V149 NATIVE FACE API RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
