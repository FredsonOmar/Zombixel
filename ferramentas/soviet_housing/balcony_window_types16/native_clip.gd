extends SceneTree
## Embedded GLB clips, tested without the inspector's procedural controller.
var checks := 0
var cases: Array = []
func _initialize() -> void:call_deferred("run")
func check(ok: bool, label: String) -> void:
	if not ok:
		push_error("WINDOW16_CLIP_FAIL "+label)
		quit(1)
		assert(false,label)
	checks+=1
func pane_of(pivot: Node3D) -> MeshInstance3D:
	for mesh in pivot.find_children("*","MeshInstance3D",true,false):
		if mesh.get_active_material(0).resource_name=="glass_blue_gray":return mesh
	return null
func run() -> void:
	for asset in ["glazed_slide4","glazed_outward2"]:
		var model := (load("res://%s.glb" % asset) as PackedScene).instantiate()
		root.add_child(model)
		await process_frame
		check(model.get_script()==null,"no inspector script on raw model")
		var players := model.find_children("*","AnimationPlayer",true,false)
		check(players.size()==1,"one native AnimationPlayer")
		var player := players[0] as AnimationPlayer
		var expected := "BalconySlideOpen" if asset=="glazed_slide4" else "BalconyOutwardOpen"
		var animation := ""
		for name in player.get_animation_list():
			if str(name).ends_with(expected):animation=name
		check(not animation.is_empty(),"embedded clip imported")
		var node_names := ["Win16SlideLeft","Win16SlideRight"] if asset=="glazed_slide4" else ["Win16OutLeft","Win16OutRight"]
		var nodes: Array[Node3D]=[]
		var centers: Array[Vector3]=[]
		for name in node_names:
			var pivot := model.find_child(name,true,false) as Node3D
			check(pivot!=null,"motion node present")
			var pane := pane_of(pivot)
			check(pane!=null,"glass carried by motion node")
			nodes.append(pivot);centers.append(pane.to_global(pane.get_aabb().get_center()))
		var fixed_nodes: Array[Node3D]=[]
		var fixed_transforms: Array[Transform3D]=[]
		if asset=="glazed_slide4":
			for name in ["Win16FixedLeft","Win16FixedRight"]:
				var n := model.find_child(name,true,false) as Node3D
				check(n!=null,"fixed side leaf present")
				fixed_nodes.append(n);fixed_transforms.append(n.global_transform)
		player.play(animation)
		for time in [0.0,0.25,0.5,0.75,1.0]:
			player.seek(time,true)
			player.advance(0)
			for i in range(2):
				var side := -1.0 if i==0 else 1.0
				if asset=="glazed_slide4":check(absf(nodes[i].position.x-side*.520*time)<0.00001,"imported linear slide")
				else:check(absf(nodes[i].rotation.y-side*PI*.5*time)<0.002,"imported outward rotation")
				if time==1.0:
					var pane := pane_of(nodes[i])
					var actual := pane.to_global(pane.get_aabb().get_center())
					check(actual.distance_to(centers[i])>.45,"native clip moves rendered pane")
			for i in range(fixed_nodes.size()):check(fixed_nodes[i].global_transform==fixed_transforms[i],"native clip keeps outer leaves fixed")
		player.stop()
		cases.append({"asset":asset,"animation":animation,"sampled_times":[0,.25,.5,.75,1]})
		model.queue_free()
		await process_frame
	var file := FileAccess.open(OS.get_environment("WINDOW16_CLIP_REPORT"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"passed":true,"checks":checks,"cases":cases,"runtime_controller_loaded":false,"human_approval":false},"  "));file.close()
	print("WINDOW16_IMPORTED_CLIP_GREEN ",checks)
	quit(0)
