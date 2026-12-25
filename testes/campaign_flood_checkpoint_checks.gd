extends SceneTree
# Full campaign integration fixture. Requires the project's imported assets.
var game
var checks:=0
var failures:=0
var passed_labels: Array[String] = []
var failed_labels: Array[String] = []
const PATH:="res://output/validation/flood-v39-checkpoint.json"
const LEGACY:="res://output/validation/flood-v39-legacy.json"
const BAD:="res://output/validation/flood-v39-invalid.json"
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
	game.automatic_persistence=false
	game.seed_override=812
	root.add_child(game)
	stop_actors()
	check(game.save_campaign(LEGACY)==OK,"legacy without flood")
	var stream: Node3D=game.environment_stream
	check(stream.enable_local_flood(Vector2(-1424,-944),Vector2i(32,32)),"local flood enabled")
	if stream.flood_grid==null:
		finish()
		return
	check(stream.start_local_storm(180.0,120.0,Vector2(3,-2)),"storm started")
	stream.enable_flood_contacts()
	stream.advance_local_flood_weather(0.637)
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
	check(stream.flood_grid!=null and stream.flood_grid.export_state()==state and stream.flood_weather_enabled and stream.flood_grid.contact_enabled,"storm and contacts restored")
	check(game.load_campaign(LEGACY)==OK and stream.flood_grid==null,"legacy save clears experimental flood")
	finish()
func finish() -> void:
	for path in [PATH,LEGACY,BAD]:
		if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	game.free()
	print("V39 CAMPAIGN RESULT checks=",checks," failures=",failures)
	print("RESULT ", JSON.stringify({"passed":passed_labels, "failed":failed_labels}))
	quit(0 if failures==0 else 1)
