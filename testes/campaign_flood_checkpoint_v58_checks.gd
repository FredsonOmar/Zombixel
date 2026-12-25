extends SceneTree
# Full campaign integration fixture. Requires the project's imported assets.
var game
var checks:=0
var failures:=0
var passed_labels: Array[String] = []
var failed_labels: Array[String] = []
const PATH:="res://output/validation/flood-v58-checkpoint.json"
const LEGACY:="res://output/validation/flood-v58-legacy.json"
const BAD:="res://output/validation/flood-v58-invalid.json"
func _initialize() -> void: call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok: failures+=1
	(passed_labels if ok else failed_labels).append(label)
	print("PASS " if ok else "FAIL ",label)
func stop_actors() -> void:
	game.set_physics_process(false)
	for actor: CharacterBody3D in game.survivors.values(): actor.set_physics_process(false)
	for actor: CharacterBody3D in game.enemies: actor.set_physics_process(false)
func run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PATH.get_base_dir()))
	game=load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.start_in_developer_mode=false
	game.credentials_path="res://output/validation/flood-v58-unused-credentials.json"
	game.automatic_persistence=false
	game.seed_override=812
	root.add_child(game)
	stop_actors()
	check(game.save_campaign(LEGACY)==OK,"legacy without flood")
	var stream: Node3D=game.environment_stream
	var target:=Vector3(-1416,game.campaign.layout.height_at(Vector2(-1416,-936)),-936)
	game.campaign.players[game.local_identity].position=target
	game.player.position=target
	game.refresh_stream(true)
	check(stream.enable_local_flood(Vector2(-1424,-944),Vector2i(32,32)),"local flood enabled")
	if stream.flood_grid==null:
		finish()
		return
	check(not stream.flood_renderer.chunks.is_empty(),"flood surface resident at saved actor location")
	check(stream.start_local_storm(180.0,120.0,Vector2(3,-2)),"storm started")
	stream.enable_flood_contacts()
	var grid=stream.flood_grid
	grid.enable_sediments()
	var injected:=0
	for z in range(8,16):
		for x in range(8,16):
			var i:=z*32+x
			if grid.solid[i]!=0: continue
			grid.inject(i,0.035)
			grid.add_sediment(i,0.01)
			injected+=1
	check(injected>0,"controlled water and sediment source")
	stream.advance_local_flood_weather(0.637)
	check(grid.sediment_budget().suspended_kg>0.0,"suspended sediment before save")
	var state: Dictionary=stream.flood_grid.export_state()
	check(game.save_campaign(PATH)==OK,"atomic campaign checkpoint with flood")
	var document: Variant=JSON.parse_string(FileAccess.get_file_as_string(PATH))
	check(document is Dictionary and document.get("version")==3 and document.has("flood"),"version three envelope")
	if not document is Dictionary or not document.has("flood"):
		finish()
		return
	var bad: Dictionary=document.duplicate(true)
	bad.flood.payload="invalid"
	var file:=FileAccess.open(BAD,FileAccess.WRITE)
	file.store_string(JSON.stringify(bad))
	file.close()
	check(game.load_campaign(BAD)==ERR_INVALID_DATA and stream.flood_grid.export_state()==state,"invalid flood rejected without replacing live campaign")
	stream.advance_local_flood_weather(1.0)
	check(game.load_campaign(PATH)==OK,"reload real campaign checkpoint")
	stop_actors()
	check(stream.flood_grid!=null and stream.flood_grid.export_state()==state and stream.flood_weather_enabled and stream.flood_grid.contact_enabled,"storm contacts and sediment restored")
	if stream.flood_grid!=null:
		check(not stream.flood_renderer.chunks.is_empty(),"resident flood surface rebuilt after load")
		check(game.player.position.distance_to(target)<0.001,"actor location restored")
		var restored=stream.flood_grid
		var control=preload("res://cenas/prototipos/agua/campaign_flood_checkpoint.gd").decode(game.campaign.layout,document.flood).grid
		control.advance_weather(0.363)
		stream.advance_local_flood_weather(0.363)
		check(restored.export_state()==control.export_state(),"exact continued simulation after reload")
		check(absf(restored.diagnostics().error_m3)<0.000001 and absf(restored.sediment_budget().error_kg)<0.00000001,"restored mass budgets conserved")
	check(game.load_campaign(LEGACY)==OK and stream.flood_grid==null,"legacy save clears experimental flood")
	check(not is_instance_valid(stream.flood_renderer),"legacy save removes renderer")
	check_native_tree_flow(game.campaign.layout)
	finish()
func check_native_tree_flow(layout: RefCounted) -> void:
	var at:=Vector2(-2867,-1966)
	var grid=preload("res://cenas/prototipos/agua/campaign_flood_grid.gd").new(layout,at,Vector2i(32,32))
	var tree_pos:=Vector2.ZERO
	var found:=false
	for tree in layout.vegetation_data(layout.chunk_key(at+Vector2(8,8))):
		var p:=Vector2(tree.x,tree.z)
		if Rect2(at+Vector2(3,3),Vector2(10,10)).has_point(p):
			tree_pos=p
			found=true
			break
	check(found,"native tree found in forest window")
	if not found: return
	var cell:=Vector2i(((tree_pos-at)/grid.DX).floor())
	check(cell.x>=5 and cell.x<=27 and cell.y>=4 and cell.y<=27,"tree fixture sampling bounds")
	if cell.x<5 or cell.x>27 or cell.y<4 or cell.y>27: return
	var trunk:=cell.y*32+cell.x
	check(grid.solid[trunk]!=0 and not grid.inject(trunk,0.1),"native trunk excludes water injection")
	var blocked_faces:=0
	for face in grid.faces:
		if grid.solid[face.x]!=0 or grid.solid[face.y]!=0: blocked_faces+=1
	check(blocked_faces==0,"no hydraulic faces through solid geometry")
	grid.enable_sediments()
	var source_volume:=0.0
	for z in range(cell.y-3,cell.y+4):
		for x in range(cell.x-5,cell.x-2):
			var i:=z*32+x
			if grid.solid[i]!=0: continue
			grid.inject(i,0.08)
			grid.add_sediment(i,0.005)
			source_volume+=0.08
	for step in 400: grid.advance_weather(0.1)
	var sides:=Vector2.ZERO
	var downstream:=0.0
	for z in range(cell.y-4,cell.y+5):
		for x in range(cell.x,cell.x+5):
			var i:=z*32+x
			if z<cell.y: sides.x+=grid.water[i]
			if z>cell.y: sides.y+=grid.water[i]
			if x>cell.x+1: downstream+=grid.water[i]
	var d: Dictionary=grid.diagnostics()
	print("TREE flow source=",source_volume," side volumes=",sides," downstream=",downstream," solid=",d.solid_m3)
	check(sides.x>0.001 and sides.y>0.001 and downstream>0.001,"flow reaches both sides and downstream of native trunk")
	check(d.solid_m3==0.0 and absf(d.error_m3)<0.000001,"native obstacle water budget conserved")
	check(absf(grid.sediment_budget().error_kg)<0.00000001,"native obstacle sediment budget conserved")
func finish() -> void:
	for path in [PATH,LEGACY,BAD]:
		if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	game.free()
	print("V58 CAMPAIGN RESULT checks=",checks," failures=",failures)
	print("RESULT ", JSON.stringify({"passed":passed_labels, "failed":failed_labels}))
	quit(0 if failures==0 else 1)
