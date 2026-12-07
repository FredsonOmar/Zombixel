extends SceneTree
const WORLD:=preload("res://codigo/mundo/world_layout.gd")
const AUTO:=preload("res://cenas/prototipos/agua/campaign_flood_auto_planar.gd")
const GRASS:=preload("res://codigo/mundo/vegetacao/grass_contact_field.gd")
const RIG:=preload("res://codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd")
# Native terrain, trees and grass; only asset-heavy landmarks and shrubs excluded.
class TestStream extends "res://codigo/sistema/streamed_environment.gd":
	func _prefetch_landmarks(_centers: Dictionary) -> void: pass
	func _landmarks(_chunk: Node3D,_key: Vector2i) -> void: pass
	func _shrubs(_chunk: Node3D,_key: Vector2i) -> void: pass
var checks:=0
var failures:=0
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	print("PASS " if ok else "FAIL ",label)
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	var layout=WORLD.new()
	layout.generate(812)
	var stream:=TestStream.new()
	stream.layout=layout
	root.add_child(stream)
	var at:=Vector2(-2867,-1966)
	var center:=at+Vector2(8,8)
	var focus:=Vector3(center.x,layout.height_at(center),center.y)
	stream.refresh(focus)
	check(stream.enable_local_flood(at,Vector2i(32,32)),"native forest flood window")
	var grid=stream.flood_grid
	var adapter=stream.flood_renderer
	var tree_pos:=Vector2.ZERO
	var found:=false
	for tree in layout.vegetation_data(layout.chunk_key(center)):
		var p:=Vector2(tree.x,tree.z)
		if Rect2(at+Vector2(3,3),Vector2(10,10)).has_point(p):
			tree_pos=p
			found=true
			break
	check(found,"native tree located")
	if not found:
		quit(1)
		return
	var cell:=Vector2i(((tree_pos-at)/grid.DX).floor())
	check(grid.solid[cell.y*32+cell.x]!=0,"trunk is hydraulic solid")
	grid.enable_sediments()
	for z in range(cell.y-3,cell.y+4):
		for x in range(cell.x-5,cell.x-2):
			var i:=z*32+x
			if grid.solid[i]!=0: continue
			grid.inject(i,0.16)
			grid.add_sediment(i,0.01)
	for i in 40: grid.advance_weather(0.1)
	adapter.refresh_field()
	var state: Dictionary=grid.export_state()
	var nearby_speed:=0.0
	var nearby_foam:=0.0
	for z in range(cell.y-3,cell.y+4):
		for x in range(cell.x-3,cell.x+4):
			var i:=z*32+x
			nearby_speed=maxf(nearby_speed,grid.flow[i].length())
			nearby_foam=maxf(nearby_foam,grid.foam_fraction(i))
	print("NATIVE speed=",nearby_speed," foam fraction=",nearby_foam)
	check(nearby_speed>0.035 and nearby_foam>0.005,"real flow and transported foam near trunk")
	check(absf(grid.diagnostics().error_m3)<0.000001 and absf(grid.sediment_budget().error_kg)<0.00000001,"mass budgets conserved")
	var owner:=Node3D.new()
	root.add_child(owner)
	var rig:=RIG.new()
	rig.setup(owner)
	rig.set_time(720.0)
	var cam:=Camera3D.new()
	root.add_child(cam)
	var target:=Vector3(tree_pos.x,layout.height_at(tree_pos),tree_pos.y)
	cam.position=target+Vector3(4,7,5)
	cam.look_at(target)
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=7.5
	cam.current=true
	cam.environment=rig.environment
	stream.set_flood_sky_lights(rig.sun,rig.moon)
	adapter.sync_sky_reflection(cam)
	adapter.set_process(false)
	var mat: ShaderMaterial=adapter.water_mat
	check(mat.shader.code.contains("uniform bool obstacle_wakes"),"wake shader loaded")
	check(mat.shader.code.contains("uniform bool porous_foam"),"porous foam available")
	if not args.is_empty():
		mat.set_shader_parameter("clock",1.0)
		mat.set_shader_parameter("porous_foam",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v61_foam_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("porous_foam",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v61_foam_after.png"))==OK,"porous foam capture")
		rig.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		rig.environment.tonemap_exposure=1.0
		rig.environment.fog_enabled=false
		rig.environment.ambient_light_energy=0.0
		rig.sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",21)
		mat.set_shader_parameter("porous_foam",false)
		await frames()
		var old:=root.get_texture().get_image()
		mat.set_shader_parameter("porous_foam",true)
		await frames()
		var fresh:=root.get_texture().get_image()
		var sum_old:=0.0
		var sum_new:=0.0
		var count:=0
		var removed:=0
		var expanded:=0
		var bright_old:=0
		var bright_new:=0
		for y in old.get_height():
			for x in old.get_width():
				var p:=mask_value(old.get_pixel(x,y))
				var q:=mask_value(fresh.get_pixel(x,y))
				sum_old+=p
				sum_new+=q
				if p>0.03: count+=1
				if p-q>0.03: removed+=1
				if q>p+0.01: expanded+=1
				if p>0.60: bright_old+=1
				if q>0.60: bright_new+=1
		print("FOAM diagnostic sum old/new=",sum_old,"/",sum_new," support=",count," reduced=",removed," brighter=",expanded," strong old/new=",bright_old,"/",bright_new)
		check(count>100 and removed>100,"foam breakup visible")
		check(expanded==0,"no increase of foam intensity")
		check(sum_new>sum_old*0.40 and sum_new<sum_old*0.90,"bounded reduction retains foam")
		check(bright_new<bright_old and bright_old>20,"fewer strong foam pixels")
		check(old.save_png(args[0].path_join("v61_mask_before.png"))==OK and fresh.save_png(args[0].path_join("v61_mask_after.png"))==OK,"diagnostic captures")
		mat.set_shader_parameter("clock",1.6)
		await frames()
		check(root.get_texture().get_image().get_data()!=fresh.get_data(),"foam film moves with time")
		var blank:=Image.create_empty(32,32,false,Image.FORMAT_RGBAF)
		blank.fill(Color(0,0,0,0))
		mat.set_shader_parameter("tracer_field",ImageTexture.create_from_image(blank))
		await frames()
		var off:=root.get_texture().get_image()
		var residual:=0
		for y in off.get_height():
			for x in off.get_width():
				if mask_value(off.get_pixel(x,y))>0.03: residual+=1
		check(residual==0,"no foam with empty tracer")
		mat.set_shader_parameter("tracer_field",adapter.tracer_texture)
		mat.set_shader_parameter("optical_debug",0)

	check(grid.export_state()==state,"visual wake preserves hydraulic state")
	stream.free()
	owner.free()
	print("V61 FOAM RESULT checks=",checks," failures=",failures)
	quit(0 if failures==0 else 1)
func frames() -> void:
	for i in 8: await RenderingServer.frame_post_draw
func count_mask(img: Image,yellow: bool) -> int:
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if yellow:
				if minf(c.r,c.g)-c.b>0.03: n+=1
			elif c.g-maxf(c.r,c.b)>0.03: n+=1
	return n

func mask_value(c: Color) -> float:
	return maxf(0.0,c.r-maxf(c.g,c.b))
