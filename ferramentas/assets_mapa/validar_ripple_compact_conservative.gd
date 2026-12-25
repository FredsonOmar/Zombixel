extends SceneTree
const Model = preload("res://assets/3d/mapas/colecao_vila_ripple_compartments.gd")
const Shore = preload("res://assets/3d/mapas/colecao_vila_ripple_compartment_shore.gd")
const Wave = preload("res://assets/3d/mapas/colecao_vila_ripple_interference.gd")
var checks := 0
var failures := 0
var gate := 0.0
func check(label: String,ok: bool) -> void:
	checks += 1
	failures += int(not ok)
	print("PASS " if ok else "FAIL ",label)
func depth(p: Vector2) -> float:
	return 0.0 if p.x>.4 and p.y>.4 else .025+.02*p.x
func opening(a: Vector2,b: Vector2) -> float:
	return gate if a.x<.28 and b.x>=.28 else 1.0
func _initialize() -> void:
	call_deferred("_run")
func capture() -> Image:
	for i in range(4):
		await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()
func same_fields(a: Image,b: Image,n: int) -> bool:
	for i in range(n):
		var c := a.get_pixel(i,0)
		if c.r!=b.get_pixel(i,0).r or c.b!=b.get_pixel(i,1).r or c.a!=b.get_pixel(i,2).r:
			return false
	return true
func _run() -> void:
	var m := Model.new()
	m.build(Rect2(0,0,.6,.6),Vector2i(15,15),depth,opening)
	var full := Shore.new()
	var compact := Shore.new()
	var ma := Wave.make_material([])
	var mb := Wave.make_material([])
	for mat in [ma,mb]:
		mat.set_shader_parameter("compartment_active",true)
		mat.set_shader_parameter("compartment_shore_active",true)
	for s in [full,compact]:
		s.setup(m)
		s.gpu_cell_field_enabled = true
		s.gpu_temporal_enabled = true
		s.gpu_cubic_enabled = true
		s.gpu_conservative_enabled = true
	compact.gpu_conservative_compact_enabled = true
	if DisplayServer.get_name()=="headless":
		check("headless avoids compact allocation",compact.update_gpu_mesh(mb)==null and compact.gpu_field==null)
		print("RIPPLE_COMPACT_CHECKS=",checks," FAILURES=",failures)
		quit(failures)
		return
	for cell in m.cells:
		cell.h = .0015*sin(float(cell.id.x)*.7)*cos(float(cell.id.y)*.5)
	full.update_gpu_mesh(ma)
	compact.update_gpu_mesh(mb)
	var first := compact.gpu_field
	var n := m.cells.size()
	check("compact uses exact wet count by three RF rows",first.get_width()==n and first.get_height()==3 and first.get_image().get_format()==Image.FORMAT_RF)
	check("payload excludes velocities and unused cells",compact.gpu_payload_bytes==n*12 and full.gpu_payload_bytes==4096)
	check("initial snapshots match exactly",same_fields(full.gpu_field.get_image(),first.get_image(),n))
	m.advance(4.0*Model.STEP)
	var energy := m.energy()
	var volume := m.volume()
	full.update_gpu_mesh(ma)
	compact.update_gpu_mesh(mb)
	var second := compact.gpu_field
	check("compact retains conservative interpolation",mb.get_shader_parameter("compartment_gpu_conservative") and mb.get_shader_parameter("compartment_gpu_conservative_compact") and compact.gpu_conservative_blends==1)
	check("controls and heights are bit-exact after compacting",same_fields(full.gpu_field.get_image(),second.get_image(),n) and same_fields(full.gpu_temporal_previous.get_image(),compact.gpu_temporal_previous.get_image(),n))
	check("physical state unchanged and components remain separate",m.energy()==energy and m.volume()==volume and compact._gpu_components.size()==2)
	var world := Node3D.new()
	root.add_child(world)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(.35,.8,.5)
	camera.look_at(Vector3.ZERO)
	camera.make_current()
	var light := DirectionalLight3D.new()
	world.add_child(light)
	light.rotation_degrees = Vector3(-55,-30,0)
	var node := MeshInstance3D.new()
	node.position.y = .0045
	world.add_child(node)
	full.advance_gpu_temporal(1.0/60.0,ma)
	compact.advance_gpu_temporal(1.0/60.0,mb)
	node.mesh = full.gpu_mesh
	node.material_override = ma
	var a := await capture()
	node.mesh = compact.gpu_mesh
	node.material_override = mb
	var b := await capture()
	var aa := a.get_data()
	var bb := b.get_data()
	var large := 0
	var diff := 0.0
	for i in range(aa.size()):
		var d := absi(int(aa[i])-int(bb[i]))
		diff += d
		large += int(d>8)
	print("COMPACT_RENDER_MEAN_ERROR=",diff/aa.size()," LARGE_CHANNELS=",large," WET_CELLS=",n," FULL_BYTES=",full.gpu_payload_bytes," COMPACT_BYTES=",compact.gpu_payload_bytes)
	check("rendered compact midpoint equals full precision reference",diff/aa.size()<.01 and large==0)
	for s in [full,compact]:
		s.advance_gpu_temporal(1.0/60.0,ma if s==full else mb)
	m.advance(4.0*Model.STEP)
	full.update_gpu_mesh(ma)
	compact.update_gpu_mesh(mb)
	check("compact ping-pong textures are reused",compact.gpu_field==first and compact.gpu_temporal_previous==second and same_fields(full.gpu_field.get_image(),compact.gpu_field.get_image(),n))
	gate = 1.0
	m.refresh_faces(depth,opening)
	compact.refresh_topology(m)
	compact.update_gpu_mesh(mb)
	check("topology reset preserves compact layout without blending",compact._gpu_components.size()==1 and compact.gpu_temporal_alpha==1.0 and not mb.get_shader_parameter("compartment_gpu_conservative"))
	compact.gpu_conservative_compact_enabled = false
	compact.advance_gpu_temporal(.001,mb)
	compact.update_gpu_mesh(mb)
	check("format switch safely returns to RGBAF",compact.gpu_field.get_image().get_format()==Image.FORMAT_RGBAF and compact.gpu_payload_bytes==4096 and compact.gpu_temporal_alpha==1.0)
	compact.gpu_conservative_compact_enabled = true
	compact.update_gpu_mesh(mb)
	check("compact reenable starts a new baseline",compact.gpu_field.get_image().get_format()==Image.FORMAT_RF and compact.gpu_temporal_alpha==1.0)
	world.queue_free()
	await process_frame
	print("RIPPLE_COMPACT_CHECKS=",checks," FAILURES=",failures)
	quit(0 if checks==11 and failures==0 else 1)
