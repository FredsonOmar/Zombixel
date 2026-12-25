extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
var checks := 0
var failures := 0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func _initialize() -> void:
	var m := Model.new()
	var domain := Rect2(0,0,.48,.48)
	m.build(domain,Vector2i(12,12),func(p: Vector2):return (.012 if p.y>.24 else .06) if p.x<.24 or p.y<.24 else 0.0,func(p: Vector2,q: Vector2):return not (p.x<.12 and q.x>=.12))
	var s := Shore.new()
	check("shore topology built",s.setup(m) and s.center_data.size()==108)
	check("shallow water damps displacement",Shore.displacement_weight(Vector2(.035,.012))<Shore.displacement_weight(Vector2(.035,.06)))
	for cell in m.cells:
		cell.h=.001 if cell.id.x<3 else 0.0
	var energy := m.energy()
	var queries := m.samples
	var mesh := s.update_mesh()
	var a := mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var normals: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	check("centre samples preserve narrow wet response",verts.size()==540 and a[Mesh.ARRAY_INDEX].size()==1296)
	var edges := 0
	var dry := true
	var valid := true
	var blocked := true
	var boundary_zero := true
	for i in range(verts.size()):
		var v := verts[i]
		var p := Vector2(v.x,v.z)+domain.get_center()
		dry = dry and not (p.x>.24001 and p.y>.24001)
		valid = valid and v.is_finite() and normals[i].is_finite() and uv[i].x>=0.0 and uv[i].x<=.03501
		var cell: Dictionary = m.cells[i/4 if i<432 else i-432]
		if cell.id.x>=3:
			blocked = blocked and absf(v.y)<1e-9
		if uv[i].x<.00001:
			edges += 1
			boundary_zero = boundary_zero and absf(v.y)<1e-9
	check("dry edge displacement vanishes",edges>40 and boundary_zero)
	check("geometry does not extend onto dry quadrant",dry and valid)
	check("closed wet partition does not borrow height",blocked)
	var wall_corner := 0.0
	for i in range(432):
		var v := verts[i]
		if absf(v.x+.12)<.00001 and absf(v.z)<.02:
			wall_corner = maxf(wall_corner,uv[i].x)
	check("closed wet wall is not mistaken for dry shoreline",wall_corner>.034)
	var seam := true
	for group in s.groups:
		var first: int = group.vertices[0]
		for i in group.vertices:
			seam = seam and verts[first].y==verts[i].y and normals[first]==normals[i] and uv[first]==uv[i]
	check("shared corner data identical across wet faces",seam)
	var cache := s.shore_queries
	check("animation reuses shore cache and mesh",s.update_mesh()==mesh and s.shore_queries==cache)
	check("visual taper never changes model state",m.energy()==energy and m.samples==queries)
	print("RIPPLE_SHORE_V81 wet_cells=",m.cells.size()," vertices=",verts.size()," dry_edge_vertices=",edges," shore_segments=",s.shore_segments.size()," cached_tests=",cache)
	print("RIPPLE_SHORE_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==10 and failures==0 else 1)
