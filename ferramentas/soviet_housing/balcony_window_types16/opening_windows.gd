extends "res://access_doors.gd"
## Inspector-only articulation of two additional balcony-window variants.
var window_records: Array[Dictionary] = []
var window_open := false
var window_progress := 0.0
var window_button: Button
var window_motion: Tween

func _ready() -> void:
	super._ready()
	var layer := CanvasLayer.new()
	layer.name="WindowControls"
	add_child(layer)
	window_button=Button.new()
	window_button.position=Vector2(16,152)
	window_button.pressed.connect(toggle_windows)
	layer.add_child(window_button)
	update_window_button()

func generate(seed_value: int, forced_variant: int = -1) -> void:
	super.generate(seed_value,forced_variant)
	window_records.clear()
	for unit in balcony_root.get_children():
		for player in unit.find_children("*","AnimationPlayer",true,false):
			player.stop()
		for name in ["Win16SlideLeft","Win16SlideRight","Win16OutLeft","Win16OutRight"]:
			var pivot := unit.find_child(name,true,false) as Node3D
			if pivot==null:continue
			window_records.append({"node":pivot,"base":pivot.position,"slide":-0.520 if name=="Win16SlideLeft" else (0.520 if name=="Win16SlideRight" else 0.0),"angle":-PI*0.5 if name=="Win16OutLeft" else (PI*0.5 if name=="Win16OutRight" else 0.0)})
	set_window_progress(window_progress)
	update_window_button()

func set_window_progress(value: float) -> void:
	window_progress=clampf(value,0.0,1.0)
	for record in window_records:
		var node := record["node"] as Node3D
		node.position=record["base"]+Vector3(float(record["slide"])*window_progress,0,0)
		node.rotation.y=float(record["angle"])*window_progress

func update_window_button() -> void:
	if window_button==null:return
	window_button.disabled=window_records.is_empty()
	window_button.text="Fechar janelas das sacadas (J)" if window_open else "Abrir janelas das sacadas (J)"
	if window_records.is_empty():window_button.text="Sem janelas móveis nesta seleção (J)"

func toggle_windows() -> void:
	if window_records.is_empty():return
	window_open=not window_open
	if window_motion!=null and window_motion.is_valid():window_motion.kill()
	window_motion=create_tween()
	window_motion.tween_method(set_window_progress,window_progress,1.0 if window_open else 0.0,0.75).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	update_window_button()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_J:
		toggle_windows()
		get_viewport().set_input_as_handled()
		return
	super._unhandled_input(event)
