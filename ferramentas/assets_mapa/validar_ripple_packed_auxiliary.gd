extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
var checks := 0
var failures := 0
var gate := .35
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func make(packed: bool,mask: int) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.packed_sweep_enabled = packed
	m.turbulence_enabled = true
	m.circulation_enabled = bool(mask&1)
	m.foam_enabled = bool(mask&2)
	m.particles_enabled = bool(mask&4)
	m.foam.generation_enabled = true
	m.foam.retention_enabled = true
	m.foam.aging_enabled = true
	m.foam.deformation_enabled = true
	m.foam.packing_enabled = true
	m.impact(Vector2i(6,7),.002)
	return m
func equal_state(a: Model,b: Model) -> bool:
	return a.cells==b.cells and a.edges==b.edges and a.steps==b.steps and a.debt==b.debt and a.dropped_time==b.dropped_time and a.volume()==b.volume() and a.energy()==b.energy() and a.turbulence_loss==b.turbulence_loss and a.circulation_loss==b.circulation_loss and a.foam.mass==b.foam.mass and a.foam.retained==b.foam.retained and a.foam.mature==b.foam.mature and a.foam.mature_retained==b.foam.mature_retained and a.foam.packing==b.foam.packing and a.foam.deformation==b.foam.deformation and a.foam.total==b.foam.total and a.tracers.particles==b.tracers.particles
func _initialize() -> void:
	for mask in range(1,8):
		gate = .35
		var a := make(false,mask)
		var b := make(true,mask)
		var exact := true
		for i in range(24):
			if i==8 or i==16:
				gate = 0.0 if i==8 else 1.0
				exact = exact and a.refresh_faces(depth,opening)==b.refresh_faces(depth,opening)
			if i%6==0:
				a.impact(Vector2i(6,7),.001)
				b.impact(Vector2i(6,7),.001)
			var dt: float = [Model.STEP,4.0*Model.STEP,.05][i%3]
			var ca := a.advance(dt)
			var cb := b.advance(dt)
			exact = exact and ca==cb and equal_state(a,b)
		check("all state exact for auxiliary mask "+str(mask),exact and b.packed_sweep_steps==b.steps and a.steps>0)
		if mask==7:
			check("all auxiliary solvers exercised",a.circulation_loss>0 and a.foam.total>0 and not a.tracers.particles.is_empty())
	for mask in [1,2,4,7]:
		var results := [[],[]]
		for mode in [0,1,1,0]:
			gate = .35
			var m := make(mode==1,mask)
			for i in range(18):
				if i%4==0:
					m.impact(Vector2i(6,7),.001)
				var start := Time.get_ticks_usec()
				m.advance(4.0*Model.STEP)
				var elapsed := Time.get_ticks_usec()-start
				if i>=6:
					results[mode].append(elapsed)
		for samples in results:
			samples.sort()
		var legacy: float = results[0][12]
		var packed: float = results[1][12]
		print("AUX_MASK=",mask," LEGACY_US=",legacy," PACKED_US=",packed," RATIO=",packed/legacy)
		check("measured both paths for mask "+str(mask),legacy>0 and packed>0)
	print("PACKED_AUXILIARY_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==12 and failures==0 else 1)
