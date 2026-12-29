extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []
var game
func _initialize() -> void: call_deferred("run")
func check(ok: bool, text: String) -> void:
	(passed if ok else failed).append(text)
	print(("PASS " if ok else "FAIL ") + text)
func run() -> void:
	create_timer(45).timeout.connect(func(): push_error("ALLY GROUP TIMEOUT"); quit(1))
	game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
	game.automatic_persistence = false
	game.start_in_developer_mode = false
	game.seed_override = 17321
	root.add_child(game)
	for i in range(3): await physics_frame
	game.set_physics_process(false)
	game.player.set_physics_process(false)
	for enemy in game.enemies.duplicate(): game.damage_enemy(enemy, 10000)
	var origin: Vector3 = game.player.position
	var rt = game.ally_runtime
	var start := origin + Vector3(0,0,3)
	check(game.register_existing_ally("scout","Ana",game.local_identity,start),"witness registered")
	check(game.register_existing_ally("peer","Lia",game.local_identity,start+Vector3.RIGHT*2),"recipient registered")
	await physics_frame
	var scout = rt.nodes.scout
	var peer = rt.nodes.peer
	var goal: Vector3 = rt.state.records.peer.target
	var threat := start + Vector3.FORWARD*4
	game._spawn_enemy_record("group_walker",threat,"walker",50)
	var enemy = game.enemies.back()
	enemy.set_physics_process(false)
	rt._avoid_infected("scout",scout,Vector3.FORWARD)
	check(rt._threat_memory.has("scout"),"real walker seen")
	game.damage_enemy(enemy,10000)
	rt._share_sightings()
	check(rt._threat_memory.get("peer",{}).get("shared",false),"nearby ally warned")
	var heading: Vector3 = rt._avoid_infected("peer",peer,Vector3.FORWARD)
	check(heading != Vector3.FORWARD and rt.motion_status.peer=="warned","warning changes approach")
	check(rt.state.records.peer.target==goal,"destination preserved")
	rt._threat_memory.erase("scout")
	rt._share_sightings()
	check(not rt._threat_memory.has("scout"),"no echo")
	rt._age_threat_memory(rt.THREAT_MEMORY_SECONDS)
	check(rt._avoid_infected("peer",peer,Vector3.FORWARD)==Vector3.FORWARD and not rt._threat_memory.has("peer"),"resume after warning expires")
	rt._threat_memory.scout={"position":threat,"remaining":rt.THREAT_MEMORY_SECONDS}
	peer.owner_identity="unrelated"
	rt._share_sightings()
	check(not rt._threat_memory.has("peer"),"other team excluded")
	peer.owner_identity=game.local_identity
	peer.global_position=start+Vector3.UP*3
	rt._share_sightings()
	check(not rt._threat_memory.has("peer"),"other floor excluded")
	peer.global_position=start+Vector3.RIGHT*7
	rt._share_sightings()
	check(not rt._threat_memory.has("peer"),"out of range excluded")
	peer.global_position=start+Vector3.RIGHT*2
	rt._threat_memory.peer={"position":start,"remaining":0.5}
	rt._share_sightings()
	check(rt._threat_memory.peer.position==start,"direct knowledge preserved")
	rt._threat_memory.clear()
	peer.velocity=Vector3.LEFT*2.6
	scout.drive(0.25,Vector3.ZERO,0.0)
	var turn: Vector3 = rt._pass_allies("scout",scout,Vector3.RIGHT)
	check(turn.x>0 and absf(turn.z)>0.3,"head-on sidestep retains progress")
	peer.velocity=Vector3.RIGHT*2.6
	check(rt._pass_allies("scout",scout,Vector3.RIGHT)==Vector3.RIGHT,"parallel path unchanged")
	peer.velocity=Vector3.LEFT*2.6
	var wall := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size=Vector3(0.12,2,3)
	collision.shape=box
	wall.add_child(collision)
	game.add_child(wall)
	wall.global_position=start+Vector3(1,0.6,0)
	await physics_frame
	rt._threat_memory.scout={"position":threat,"remaining":rt.THREAT_MEMORY_SECONDS}
	rt._share_sightings()
	check(not rt._threat_memory.has("peer"),"no warning through wall")
	check(rt._pass_allies("scout",scout,Vector3.RIGHT)==Vector3.RIGHT,"no response through wall")
	rt.dispose()
	check(rt._threat_memory.is_empty(),"no stale warning after disposal")
	game.queue_free()
	await process_frame
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
