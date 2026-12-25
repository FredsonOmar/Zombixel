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
func make(fused: bool,mask: int,packed: bool=true) -> Model:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.packed_sweep_enabled = packed
	m.turbulence_enabled = true
	m.circulation_enabled = true
	m.foam_enabled = true
	m.particles_enabled = true
	m.foam.fused_faces_enabled = fused
	m.foam.generation_enabled = bool(mask&1)
	m.foam.retention_enabled = bool(mask&2)
	m.foam.deformation_enabled = bool(mask&4)
	m.foam.packing_enabled = bool(mask&8)
	m.foam.aging_enabled = true
	m.impact(Vector2i(6,7),.002)
	return m
func same(a: Model,b: Model) -> bool:
	return a.cells==b.cells and a.edges==b.edges and a.steps==b.steps and a.debt==b.debt and a.energy()==b.energy() and a.volume()==b.volume() and a.circulation_loss==b.circulation_loss and a.turbulence_loss==b.turbulence_loss and a.foam.mass==b.foam.mass and a.foam.retained==b.foam.retained and a.foam.mature==b.foam.mature and a.foam.mature_retained==b.foam.mature_retained and a.foam.deformation==b.foam.deformation and a.foam.packing==b.foam.packing and a.foam.total==b.foam.total and a.tracers.particles==b.tracers.particles and not b.foam._fused_active
func _initialize() -> void:
	for mask in range(16):
		gate = .35
		var a := make(false,mask,mask%2==0)
		var b := make(true,mask,mask%2==0)
		var exact := true
		for i in range(12):
			if i==4 or i==8:
				gate = 0.0 if i==4 else 1.0
				exact = exact and a.refresh_faces(depth,opening)==b.refresh_faces(depth,opening)
			if i%4==0:
				a.impact(Vector2i(6,7),.001)
				b.impact(Vector2i(6,7),.001)
			var dt: float = [Model.STEP,4.0*Model.STEP,.05][i%3]
			var ca := a.advance(dt)
			var cb := b.advance(dt)
			exact = exact and ca==cb and same(a,b)
		var multiple := mask!=0 and (mask&(mask-1))!=0
		check("exact all-state equivalence mask "+str(mask),exact and (b.foam.fused_face_passes==b.steps if multiple else b.foam.fused_face_passes==0))
	var a := make(false,15)
	var b := make(true,15)
	a.foam_enabled = false
	b.foam_enabled = false
	a.advance(.05)
	b.advance(.05)
	check("particle-only deformation uses specialized path",same(a,b) and b.foam.fused_face_passes==0)
	a.foam_enabled = true
	b.foam_enabled = true
	a.foam.mass.fill(0.0)
	b.foam.mass.fill(0.0)
	a.foam.total = 0.0
	b.foam.total = 0.0
	a.advance(.05)
	b.advance(.05)
	check("empty foam and generation exact",same(a,b))
	b.foam.fused_faces_enabled = false
	a.advance(.05)
	b.advance(.05)
	check("disable restores reference path",same(a,b))
	for mask in [1,2,4,8,15]:
		var results := [[],[]]
		for mode in [0,1,1,0]:
			gate = .35
			var m := make(mode==1,mask)
			for i in range(14):
				if i%4==0:
					m.impact(Vector2i(6,7),.001)
				var start := Time.get_ticks_usec()
				m.advance(4.0*Model.STEP)
				var elapsed := Time.get_ticks_usec()-start
				if i>=4:
					results[mode].append(elapsed)
		for samples in results:
			samples.sort()
		var legacy: float = results[0][10]
		var fused: float = results[1][10]
		print("FOAM_MASK=",mask," LEGACY_US=",legacy," FUSED_US=",fused," RATIO=",fused/legacy)
		check("both timings positive mask "+str(mask),legacy>0 and fused>0)
	print("FUSED_FOAM_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==24 and failures==0 else 1)
