extends SceneTree
func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var shell := (load("res://secao_simetrica.glb") as PackedScene).instantiate()
	root.add_child(shell)
	await process_frame
	var players := shell.find_children("*","AnimationPlayer",true,false)
	assert(players.size()==1,"One imported animation player expected")
	var player := players[0] as AnimationPlayer
	var animation_name := ""
	for name in player.get_animation_list():
		if str(name).ends_with("BalconyDoorsOpen"):animation_name=name
	assert(not animation_name.is_empty(),"Embedded door animation imported")
	player.play(animation_name)
	var samples := 0
	for time in [0.0,0.25,0.5,0.75,1.0]:
		player.seek(time,true)
		player.advance(0)
		for floor_number in range(1,5):
			for side in ["left","right"]:
				var hinge := shell.find_child("BalconyDoor_%d_%s" % [floor_number,side],true,false) as Node3D
				assert(hinge!=null)
				assert(absf(hinge.rotation.y-time*PI*0.5)<0.002,"Imported animation matches authored inward swing")
				samples+=1
	player.stop()
	var file := FileAccess.open(OS.get_environment("DOOR_ANIMATION_REPORT"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"passed":true,"native_animation":animation_name,"hinge_pose_samples":samples,"runtime_overrides":false},"  "));file.close()
	print("DOOR_IMPORTED_ANIMATION_GREEN ",samples)
	quit(0)
