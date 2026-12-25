extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Smooth = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_smooth.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
var gate := 1.0
var checks := 0
var failures := 0
func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func equivalent(a: Smooth,b: Smooth) -> bool:
	var aa := a.update_mesh().surface_get_arrays(0)
	var bb := b.update_mesh().surface_get_arrays(0)
	return a.groups==b.groups and a.corner_groups==b.corner_groups and aa==bb
func _initialize() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	m.impact(Vector2i(6,7),.002)
	m.advance(.05)
	var s := Shore.new()
	s.setup(m)
	var plain := Smooth.new()
	plain.setup(m)
	var mesh := s.update_mesh()
	var plain_mesh := plain.update_mesh()
	var old_group := s.groups[0]
	var queries := s.shore_queries
	var centers := s.center_data.duplicate()
	var segments := s.shore_segments.duplicate()
	gate = .25
	m.refresh_faces(depth,opening)
	check("partial aperture reuses smooth and shore geometry",s.refresh_topology(m) and plain.refresh_topology(m) and s.last_corner_rebuilds==0 and plain.last_corner_rebuilds==0 and s.shore_queries==queries)
	check("partial aperture preserves both mesh resources",s.update_mesh()==mesh and plain.update_mesh()==plain_mesh)
	gate = 0.0
	m.refresh_faces(depth,opening)
	check("closing refreshes only affected corners",s.refresh_topology(m) and plain.refresh_topology(m) and s.last_corner_rebuilds==16 and plain.last_corner_rebuilds==16)
	var fresh := Shore.new()
	fresh.setup(m)
	var fresh_plain := Smooth.new()
	fresh_plain.setup(m)
	check("closed gate shore geometry exactly matches rebuild",equivalent(s,fresh))
	check("closed gate plain geometry exactly matches rebuild",equivalent(plain,fresh_plain))
	check("unaffected groups and shoreline centers reused",is_same(s.groups[0],old_group) and s.center_data==centers and s.shore_segments==segments and s.update_mesh()==mesh)
	check("only a small fraction of shoreline queries repeated",s.shore_queries-queries<fresh.shore_queries/10)
	gate = 1.0
	m.refresh_faces(depth,opening)
	s.refresh_topology(m)
	plain.refresh_topology(m)
	fresh.setup(m)
	fresh_plain.setup(m)
	check("reopening merges corner groups exactly",equivalent(s,fresh) and equivalent(plain,fresh_plain))
	check("reopening preserves mesh identity",s.update_mesh()==mesh and plain.update_mesh()==plain_mesh)
	var old_queries := s.shore_queries
	m.advance(.025)
	check("new physical state still matches fresh geometry",equivalent(s,fresh) and s.shore_queries==old_queries)
	check("unrelated model rejected",not s.refresh_topology(Model.new()))
	var timings := {"full":[],"local":[]}
	for mode in ["full","local","local","full"]:
		for trial in range(5):
			var surf := Shore.new()
			gate = 1.0
			m.refresh_faces(depth,opening)
			surf.setup(m)
			var elapsed := 0
			for i in range(12):
				gate = 0.0 if i%2==0 else 1.0
				m.refresh_faces(depth,opening)
				var start := Time.get_ticks_usec()
				if mode=="full":
					surf.setup(m)
				else:
					surf.refresh_topology(m)
				elapsed += Time.get_ticks_usec()-start
			timings[mode].append(float(elapsed)/12.0)
	for mode in ["full","local"]:
		var values: Array = timings[mode]
		values.sort()
		print("SURFACE_MODE=",mode," MEDIAN_US=",(values[4]+values[5])*.5," SAMPLES=",values.size())
	print("SHORE_QUERY_INITIAL=",queries," SHORE_QUERY_DELTA=",s.shore_queries-queries)
	print("RIPPLE_SURFACE_CACHE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==11 and failures==0 else 1)
