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
func run() -> void:
	var layout=WORLD.new()
	layout.generate(812)
	for fixture in [[Vector2(-1432,-948),Vector2i(96,48)],[Vector2(-2891,-1990),Vector2i(128,128)],[Vector2(-1424,-944),Vector2i(1,32)]]:
		var a=GRID.new(layout,fixture[0],fixture[1])
		var b=GRID.new(layout,fixture[0],fixture[1])
		var label:=str(fixture[1])
		a.fast_ordered_faces=true
		b.fast_ordered_faces=true
		b.fast_native_face_proof=true
		for g in [a,b]:
			g.enable_soil_weather()
			g.enable_canopy_weather()
			g.enable_sediments()
			g.contact_enabled=true
			g.profile_step_phases=true
			g.advance_weather(0.1)
		var dry: Dictionary=a.export_state()
		for phase in ["dispersed","single","clustered","dense","storm","recession"]:
			if phase!="recession":
				for g in [a,b]:
					check(g.restore_state(dry),"restore "+label+" "+phase)
					g.set_rainfall(0.0)
					var cell: int=g.solid.find(0)
					if phase=="single": g.inject(cell,0.025)
					else:
						for i in g.water.size():
							if g.solid[i]!=0: continue
							if phase=="clustered" and (i%g.size.x>=4 or i/g.size.x>=4): continue
							if phase=="dispersed" and i%257!=0: continue
							if phase=="storm": continue
							g.inject(i,0.025+0.01*(i%7))
							if i%3==0: g.add_sediment(i,0.004)
					if phase=="storm": g.set_rainfall(500.0)
			else:
				for g in [a,b]: g.set_rainfall(0.0)
			var times: Array=[[],[]]
			var faces_ms: Array=[[],[]]
			var exact:=true
			var balanced:=true
			var rejected: int=b.ordered_face_rejects
			var builds: int=b.ordered_face_checks
			var native_before: int=b.native_face_proof_steps
			var calls: int=b.ordered_face_steps
			var candidates: int=b.ordered_face_candidates
			var zeros:=0
			var first_faces: Array=[]
			for j in 32:
				for mode in ([0,1] if j%2==0 else [1,0]):
					var g=a if mode==0 else b
					var start:=Time.get_ticks_usec()
					g.advance_weather(0.1)
					times[mode].append(float(Time.get_ticks_usec()-start)/1000.0)
					faces_ms[mode].append(g.phase_faces_us/1000.0)
					if j==0: first_faces.append([mode,faces_ms[mode][-1]])
				exact=exact and a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array() and a.delta.to_byte_array()==b.delta.to_byte_array() and a.face_power.to_byte_array()==b.face_power.to_byte_array()
				balanced=balanced and absf(b.diagnostics().error_m3)<0.000001 and absf(b.sediment_budget().error_kg)<0.00000001
				zeros+=b.water.count(0.0)
			check(exact and balanced,"exact state and balance "+label+" "+phase)
			if phase=="single" and a.water.size()>=1024: check(b.ordered_face_steps>calls and b.native_face_proof_steps-native_before==32 and b.ordered_face_checks==0 and b.ordered_face_key.is_empty(),"native proof without cold cache "+label)
			if phase=="dense" or phase=="storm": check(b.ordered_face_steps==calls and b.ordered_face_rejects==rejected,"dense path retained "+label+" "+phase)
			if phase=="dispersed" and a.water.size()>=1024: check(b.ordered_face_rejects>rejected and b.ordered_face_checks==builds,"scattered cold cache avoided "+label)
			print("BENCH ",label," ",phase," solver=",median(times[0]),"/",median(times[1])," faces=",median(faces_ms[0]),"/",median(faces_ms[1])," calls=",b.ordered_face_steps-calls," candidates=",b.ordered_face_candidates-candidates," faces_total=",a.faces.size()," mean_zero=",float(zeros)/(32*a.water.size())," first_faces=",first_faces," rejected=",b.ordered_face_rejects-rejected," builds=",b.ordered_face_checks-builds," proof=",b.native_face_proof_steps-native_before)
		# Alter the topology without changing its length; original order still matters.
		for g in [a,b]:
			check(g.restore_state(dry),"topology probe restore "+label)
			g.set_rainfall(0.0)
			g.faces.reverse()
			g.inject(g.solid.find(0),0.025)
			g.advance_weather(0.1)
		check(a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array(),"edited face order exact "+label)
		# Duplicated edges can exceed the lattice degree. Preserve the entire
		# reference traversal instead of silently dropping any duplicate.
		if a.water.size()>=1024:
			for g in [a,b]:
				check(g.restore_state(dry),"degree probe restore "+label)
				g.set_rainfall(0.0)
				var edge: Vector2i=g.faces[0]
				for j in 5: g.faces.append(edge)
				g.inject(edge.x,0.025)
			var before: int=b.ordered_face_steps
			for g in [a,b]: g.advance_weather(0.1)
			check(b.ordered_face_steps==before and not b.ordered_face_valid and a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array(),"duplicated edges exact "+label)
			for g in [a,b]:
				check(g.restore_state(dry),"rebuild probe restore "+label)
				g.set_rainfall(0.0)
				for j in 5: g.faces.pop_back()
				g.inject(g.faces[0].x,0.025)
			for g in [a,b]: g.advance_weather(0.1)
			check(b.ordered_face_steps==before and not b.ordered_face_valid and a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array(),"reversed topology fallback exact "+label)
		if a.water.size()>=1024:
			for g in [a,b]:
				check(g.restore_state(dry),"ordered topology restore "+label)
				g.set_rainfall(0.0)
				g.faces.reverse()
				g.faces.insert(0,g.faces[0])
				g.inject(g.faces[0].x,0.025)
			var before: int=b.ordered_face_steps
			for g in [a,b]: g.advance_weather(0.1)
			check(b.ordered_face_valid and b.ordered_face_steps==before+1 and a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array(),"ordered duplicates retained "+label)
			for g in [a,b]:
				check(g.restore_state(dry),"long edge probe restore "+label)
				g.set_rainfall(0.0)
				g.faces.insert(0,Vector2i(0,g.water.size()-1))
				g.inject(g.solid.find(0),0.025)
			before=b.ordered_face_steps
			for g in [a,b]: g.advance_weather(0.1)
			check(not b.ordered_face_valid and b.ordered_face_steps==before and a.export_state()==b.export_state() and a.flow.to_byte_array()==b.flow.to_byte_array(),"long edge fallback exact "+label)
	print("V149 NATIVE FACES RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
