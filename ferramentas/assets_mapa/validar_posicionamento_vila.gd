extends SceneTree
const Layout = preload("res://codigo/mundo/world_layout.gd")
const Placement = preload("res://assets/3d/mapas/colecao_vila_posicionamento.gd")
var checks := 0
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)
func _run() -> void:
	var reports := []
	for seed_value in [12345,42,20261206]:
		var layout := Layout.new()
		layout.generate(seed_value)
		var before := layout.to_dict()
		var entries := Placement.propose(layout)
		check("seven props "+str(seed_value),entries.size()==7)
		check("deterministic "+str(seed_value),entries==Placement.propose(layout))
		check("world unchanged "+str(seed_value),before==layout.to_dict())
		var ids := {}
		for entry in entries:
			var pos: Vector3 = entry.position
			var p := Vector2(pos.x,pos.z)
			var site: Rect2 = entry.site
			check(entry.id+" district and ground",layout.region_at(p).id==entry.district and absf(pos.y-layout.height_at(p))<.001)
			check(entry.id+" site clear",Placement.site_clear(layout,site,entry.district))
			check(entry.id+" chunk and approval",entry.chunk==layout.chunk_key(p) and entry.status=="pending_user_approval" and not ids.has(entry.id))
			check(entry.id+" model hash",FileAccess.get_sha256(entry.model)==entry.sha256)
			ids[entry.id]=true
			reports.append({"seed":seed_value,"id":entry.id,"district":entry.district,"position":[pos.x,pos.y,pos.z],"chunk":[entry.chunk.x,entry.chunk.y]})
			print("PLACEMENT ",seed_value," ",entry.id," ",pos)
	var args := OS.get_cmdline_user_args()
	if args.size()==1:
		var file := FileAccess.open(args[0],FileAccess.WRITE)
		if file==null:
			quit(1)
			return
		file.store_string(JSON.stringify({"status":"preview_only","placements":reports,"checks":checks,"failures":failures},"  "))
		file.close()
	print("PLACEMENT_CHECKS=",checks," FAILURES=",failures)
	quit(0 if failures==0 and checks==93 else 1)
