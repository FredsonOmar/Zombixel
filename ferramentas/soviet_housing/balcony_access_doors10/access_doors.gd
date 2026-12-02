extends "res://balcony_generator.gd"
## Actual authored door articulation; inspection only, not campaign interaction.
var door_hinges: Array[Node3D] = []
var door_open := false
var door_progress := 0.0
var door_button: Button
var door_motion: Tween

func _ready() -> void:
	super._ready()
	for floor_number in range(1,5):
		for side in ["left","right"]:
			var hinge := get_node("ModeloCorrigido").find_child("BalconyDoor_%d_%s" % [floor_number,side],true,false) as Node3D
			assert(hinge != null,"Missing balcony door hinge")
			door_hinges.append(hinge)
	# Prevent imported autoplay from competing with inspector controls.
	for player in get_node("ModeloCorrigido").find_children("*","AnimationPlayer",true,false):
		player.stop()
	var layer := CanvasLayer.new()
	layer.name = "DoorControls"
	add_child(layer)
	door_button = Button.new()
	door_button.text = "Abrir portas das sacadas (P)"
	door_button.position = Vector2(16,116)
	door_button.pressed.connect(toggle_doors)
	layer.add_child(door_button)
	set_door_progress(0.0)

func set_door_progress(value: float) -> void:
	door_progress = clampf(value,0.0,1.0)
	for hinge in door_hinges:
		hinge.rotation.y = door_progress * PI * 0.5

func toggle_doors() -> void:
	door_open = not door_open
	if door_motion != null and door_motion.is_valid():
		door_motion.kill()
	door_motion = create_tween()
	door_motion.tween_method(set_door_progress,door_progress,1.0 if door_open else 0.0,0.75).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	door_button.text = "Fechar portas das sacadas (P)" if door_open else "Abrir portas das sacadas (P)"

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_P:
		toggle_doors()
		get_viewport().set_input_as_handled()
		return
	super._unhandled_input(event)
