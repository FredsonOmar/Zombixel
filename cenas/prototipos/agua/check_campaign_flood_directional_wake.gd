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
	var control=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd").new(layout,at,Vector2i(32,32))
	control.enable_sediments()
	control.bed.fill(0.0)
	control.weather_bed.fill(0.0)
	control.natural_bed.fill(0.0)
	control.paved.fill(0)
	var near: int=-1
	var far: int=-1
	for i in control.water.size():
		if control.solid[i]!=0: continue
		control.inject(i,0.05)
		control.foam_mass[i]=0.025
		if control.foam_lifetime(i,0.0)>5.9: near=i
		else: far=i
	check(near>=0 and far>=0,"sheltered and open cells available")
	if near>=0 and far>=0:
		check(control.foam_lifetime(near,0.5)==4.0 and control.foam_lifetime(far,0.0)==4.0,"fast and open water retain original lifetime")
		for i in 40: control.advance_weather(0.1)
		var sheltered_fraction: float=control.foam_fraction(near)
		var open_fraction: float=control.foam_fraction(far)
		print("RETENTION 4s sheltered/open ",sheltered_fraction,"/",open_fraction)
		check(absf(sheltered_fraction-0.5*exp(-4.0/6.0))<0.0001 and absf(open_fraction-0.5*exp(-1.0))<0.0001,"actual solver decay matches both lifetimes")
		check(absf(control.diagnostics().error_m3)<0.000001,"retention water budget unchanged")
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
	if not args.is_empty():
		mat.set_shader_parameter("clock",1.0)
		mat.set_shader_parameter("directional_wakes",false)
		await frames()
		var before:=root.get_texture().get_image()
		check(before.save_png(args[0].path_join("v60_trunk_before.png"))==OK,"baseline capture")
		mat.set_shader_parameter("directional_wakes",true)
		await frames()
		var after:=root.get_texture().get_image()
		check(after.save_png(args[0].path_join("v60_trunk_after.png"))==OK,"wake capture")
		var changed:=0
		for y in after.get_height():
			for x in after.get_width():
				var a:=before.get_pixel(x,y)
				var b:=after.get_pixel(x,y)
				if absf(a.r-b.r)+absf(a.g-b.g)+absf(a.b-b.b)>0.008: changed+=1
		print("ACTUAL changed pixels=",changed)
		check(changed>50,"actual wake changes visible pixels")
		rig.environment.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		rig.environment.tonemap_exposure=1.0
		rig.environment.fog_enabled=false
		rig.environment.ambient_light_energy=0.0
		rig.sun.visible=false
		root.use_taa=false
		mat.set_shader_parameter("optical_debug",17)
		await frames()
		var wake:=root.get_texture().get_image()
		var active:=count_mask(wake,false)
		check(active>100,"native wake diagnostic pixels="+str(active))
		check(wake.save_png(args[0].path_join("v60_wake_debug.png"))==OK,"wake mask capture")
		mat.set_shader_parameter("optical_debug",18)
		await frames()
		var bubbles:=root.get_texture().get_image()
		var count:=count_mask(bubbles,true)
		check(count>20,"existing foam enhances local wake pixels="+str(count))
		check(bubbles.save_png(args[0].path_join("v60_foam_debug.png"))==OK,"foam mask capture")
		mat.set_shader_parameter("clock",1.6)
		await frames()
		var shifted:=root.get_texture().get_image()
		check(shifted.get_data()!=bubbles.get_data(),"advected foam detail changes over time")
		mat.set_shader_parameter("optical_debug",19)
		await frames()
		var bank:=root.get_texture().get_image()
		var bank_count:=count_color(bank,0)
		check(bank_count>20,"sheltered foam pixels="+str(bank_count))
		check(bank.save_png(args[0].path_join("v60_bank_debug.png"))==OK,"bank capture")
		mat.set_shader_parameter("optical_debug",20)
		await frames()
		var filaments:=root.get_texture().get_image()
		mat.set_shader_parameter("directional_wakes",false)
		await frames()
		var filament_off:=root.get_texture().get_image()
		var filament_count:=0
		for y in filaments.get_height():
			for x in filaments.get_width():
				var a:=filaments.get_pixel(x,y)
				var b:=filament_off.get_pixel(x,y)
				if minf(a.g-b.g,a.b-b.b)>0.03 and absf(a.r-b.r)<0.03: filament_count+=1
		check(filament_count>20 and filament_count<active*1.2,"directional filament pixels="+str(filament_count))
		mat.set_shader_parameter("directional_wakes",true)
		check(filaments.save_png(args[0].path_join("v60_filaments_debug.png"))==OK,"filaments capture")
		mat.set_shader_parameter("optical_debug",18)
		var blank:=Image.create_empty(32,32,false,Image.FORMAT_RGBAF)
		blank.fill(Color(0,0,0,0))
		mat.set_shader_parameter("tracer_field",ImageTexture.create_from_image(blank))
		await frames()
		check(count_mask(root.get_texture().get_image(),true)==0,"no extra foam without tracer")
		mat.set_shader_parameter("optical_debug",19)
		await frames()
		check(count_color(root.get_texture().get_image(),0)==0,"no bank foam without tracer")
		mat.set_shader_parameter("tracer_field",adapter.tracer_texture)
		mat.set_shader_parameter("optical_debug",17)
		mat.set_shader_parameter("flow_enabled",false)
		await frames()
		check(count_mask(root.get_texture().get_image(),false)==0,"stationary water has no obstacle wake")
		mat.set_shader_parameter("flow_enabled",true)
		mat.set_shader_parameter("obstacle_wakes",false)
		await frames()
		check(count_mask(root.get_texture().get_image(),false)==0,"wake disabled control")
		mat.set_shader_parameter("obstacle_wakes",true)
		mat.set_shader_parameter("optical_debug",0)
	check(grid.export_state()==state,"visual wake preserves hydraulic state")
	stream.free()
	owner.free()
	print("V60 WAKE RESULT checks=",checks," failures=",failures)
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

func count_color(img: Image,mode: int) -> int:
	var n:=0
	for y in img.get_height():
		for x in img.get_width():
			var c:=img.get_pixel(x,y)
			if mode==0 and minf(c.r,c.b)-c.g>0.03: n+=1
			if mode==1 and minf(c.g,c.b)-c.r>0.03: n+=1
	return n
