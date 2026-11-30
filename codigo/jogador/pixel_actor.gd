extends AnimatedSprite2D

var kind := "survivor"

func _ready() -> void:
	centered = false
	position = Vector2(-20,-44)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/actors/animations.json"))
	var atlas: Texture2D = load("res://assets/actors/" + kind + "_atlas.png")
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	for key: String in data.animations:
		var clip: Dictionary = data.animations[key]
		frames.add_animation(key)
		frames.set_animation_speed(key,float(clip.fps))
		frames.set_animation_loop(key,bool(clip.loop))
		for index in range(int(clip.frames)):
			var texture := AtlasTexture.new()
			texture.atlas = atlas
			texture.region = Rect2(index * 40, int(clip.row) * 48, 40, 48)
			frames.add_frame(key,texture)
	sprite_frames = frames
	play("idle_south")

func pose(state: String, facing: Vector2) -> void:
	var direction: String
	if absf(facing.x) > 0.4:
		direction = "east" if facing.x > 0 else "west"
	else:
		direction = "south" if facing.y >= 0 else "north"
	var next := state + "_" + direction
	if animation != next:
		play(next)
