extends "res://testes/isometric_3d_test.gd"
## Diagnostic A/B: change only survivor crowbar transform and shadow within one physics tick.
const OUTPUT := "res://output/validation/isometric-grip-ab/"
const LEGACY_POSITION := Vector3(0.30, 0.48, 0.0)
var records: Array[Dictionary] = []

func snapshot(path: String) -> bool:
	# Allow deferred Sprite3D geometry updates while physics is paused.
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	return img != null and img.save_png(OUTPUT + path) == OK

func pair(direction: String, tick: int, sprite: AnimatedSprite3D) -> void:
	var clip := sprite.animation
	var idx := sprite.frame
	var progress := sprite.frame_progress
	var weapon: MeshInstance3D = game.player.weapon
	var corrected := weapon.transform
	var corrected_shadow := weapon.cast_shadow
	var before_position: Vector3 = game.player.global_position
	var before_camera: Transform3D = game.camera.global_transform
	var center: Vector2 = game.camera.unproject_position(sprite.global_position)
	var stem := "%s-%02d" % [direction,idx]
	var new_path := stem+"-after.png"
	var old_path := stem+"-before.png"
	paused = true
	sprite.pause()
	var ok: bool = await snapshot(new_path)
	weapon.position = LEGACY_POSITION
	weapon.rotation = Vector3(0.0, 0.0, deg_to_rad(18.0))
	weapon.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	ok = (await snapshot(old_path)) and ok
	weapon.transform = corrected
	weapon.cast_shadow = corrected_shadow
	sprite.play(clip)
	sprite.set_frame_and_progress(idx,progress)
	paused = false
	check(ok and game.player.global_position == before_position and game.camera.global_transform == before_camera and sprite.animation == clip and sprite.frame == idx and weapon.transform.is_equal_approx(corrected) and weapon.cast_shadow == corrected_shadow, stem+" paired at identical pose and camera")
	records.append({"direction":direction,"tick":tick,"frame":idx,"before":old_path,"after":new_path,"center":[center.x,center.y],"viewport":[root.get_visible_rect().size.x,root.get_visible_rect().size.y],"position":[before_position.x,before_position.y,before_position.z]})

func _run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("A/B requires graphical renderer")
		quit(1)
		return
	create_timer(60).timeout.connect(func(): push_error("GRIP AB TIMEOUT"); quit(2))
	root.size = Vector2i(1280,720)
	root.set_flag(Window.FLAG_NO_FOCUS,true)
	root.mouse_passthrough = true
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT))
	game = load("res://cenas/prototipos/isometric_3d.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await frames(8)
	for enemy in game.enemies:
		enemy.set_physics_process(false)
		enemy.sprite.pause()
	var sprite: AnimatedSprite3D = game.player.sprite
	for spec in [["east","move_right"],["west","move_left"],["north","move_up"],["south","move_down"]]:
		var name: String = spec[0]
		var action: String = spec[1]
		game.player.global_position = game.START
		await frames(8)
		Input.action_press(action)
		var seen: Array[int] = []
		for tick in range(1,49):
			await frames(1)
			if sprite.animation == "walk_"+name and not seen.has(sprite.frame):
				seen.append(sprite.frame)
				await pair(name,tick,sprite)
		Input.action_release(action)
		await frames(3)
		check(seen.size()==8 and sprite.animation=="idle_"+name,name+" full cycle and directional idle")
	var file := FileAccess.open(OUTPUT+"manifest.json",FileAccess.WRITE)
	check(file != null,"manifest written")
	if file != null:
		file.store_string(JSON.stringify({"records":records,"camera_size":game.camera.size}))
		file.close()
	game.free()
	await process_frame
	print("RESULT ",JSON.stringify({"passed":passed,"failed":failed}))
	quit(0 if failed.is_empty() else 1)
