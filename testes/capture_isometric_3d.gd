extends SceneTree

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var scene := load("res://cenas/prototipos/isometric_3d.tscn") as PackedScene
	var instance := scene.instantiate()
	root.add_child(instance)
	await create_timer(2.0).timeout
	await RenderingServer.frame_post_draw
	for actor in instance.get_node("Actors").get_children():
		var sprite = actor.get_node_or_null("PixelSprite")
		if sprite != null:
			var texture = sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
			print("ACTOR ", actor.name, " pos=", actor.global_position, " visible=", sprite.is_visible_in_tree(), " anim=", sprite.animation, " frame=", sprite.frame, " tex=", texture.get_size(), " pixel_size=", sprite.pixel_size, " billboard=", sprite.billboard, " alpha=", sprite.alpha_cut)
	var image := root.get_viewport().get_texture().get_image()
	var path := "C:/Users/Freds/AppData/Local/hermes/cache/scratch/isometric-3d-prototype.png"
	var result := image.save_png(path)
	print("CAPTURE ", path, " size=", image.get_size(), " result=", result)
	quit(0 if result == OK else 1)
