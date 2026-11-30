extends SceneTree
## Explicit authoring preview only. Not a regression suite or gameplay scene.
## Run Godot --path <isolated-project> --script res://assets/cartography/preview_props.gd
## Optional user argument: --output=C:/.../preview.png

class LetteringPreview extends Control:
	func _draw() -> void:
		var glyphs: GDScript = load("res://assets/cartography/handwritten_labels.gd")
		glyphs.draw_label(self, "Hospital São José / Clínica 2", Vector2.ZERO, 17.0, Color("#49483a"))

func _initialize() -> void:
	call_deferred("_render")

func _label(parent: Node, text: String, at: Vector2, size: int = 20) -> void:
	var label := Label.new()
	label.text = text
	label.position = at
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", Color("#ddd2b7"))
	parent.add_child(label)

func _texture(parent: Node, path: String, rect: Rect2) -> void:
	var view := TextureRect.new()
	view.position = rect.position
	view.size = rect.size
	view.texture = load(path)
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	parent.add_child(view)

func _render() -> void:
	var factory: GDScript = load("res://codigo/mundo/cartography_props.gd")
	root.size = Vector2i(1440, 1000)
	root.content_scale_size = Vector2i(1440, 1000)
	var ui := Control.new()
	root.add_child(ui)
	var background := ColorRect.new()
	background.color = Color("#252d2c")
	background.size = Vector2(1440, 1000)
	ui.add_child(background)
	_label(ui, "CARTOGRAFIA  /  malhas e vetores autorais locais", Vector2(34, 17), 26)
	_label(ui, "Preview de recursos isolados, nao da cena de gameplay. Folhas 3D sem dados geograficos.", Vector2(34, 54), 16)
	var index: int = 0
	for kind in ["map", "paper", "pencil", "pen"]:
		var x: float = 32 + index * 352
		var viewport := SubViewport.new()
		viewport.size = Vector2i(336, 300)
		viewport.own_world_3d = true
		viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(viewport)
		var environment := WorldEnvironment.new()
		var config := Environment.new()
		config.background_mode = Environment.BG_COLOR
		config.background_color = Color("#efeee8")
		config.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		config.ambient_light_color = Color("#e7e5dc")
		config.ambient_light_energy = 0.45
		environment.environment = config
		viewport.add_child(environment)
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = Vector3(-55.0, -30.0, 0.0)
		sun.light_energy = 0.7
		# Isolated geometry/material inspection; avoid sub-millimetre paper self-shadow
		# aliasing in the tiny orthographic tile. Production lighting is parent-owned.
		sun.shadow_enabled = false
		viewport.add_child(sun)
		var floor := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(4.0, 4.0)
		floor.mesh = plane
		var white := StandardMaterial3D.new()
		white.albedo_color = Color("#ebeae4")
		floor.material_override = white
		viewport.add_child(floor)
		var prop: Node3D = factory.create_prop(kind)
		prop.rotation_degrees.y = -10.0 if kind in ["map", "paper"] else -24.0
		viewport.add_child(prop)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.near = 0.01
		camera.far = 3.0
		camera.size = 0.47 if kind in ["map", "paper"] else 0.245
		viewport.add_child(camera)
		camera.position = Vector3(0.22, 0.36, 0.38)
		camera.look_at(Vector3(0.0, 0.015, 0.0))
		camera.current = true
		var tile := TextureRect.new()
		tile.position = Vector2(x, 91)
		tile.size = Vector2(336, 300)
		tile.texture = viewport.get_texture()
		ui.add_child(tile)
		_label(ui, kind.to_upper(), Vector2(x + 10, 398), 18)
		_texture(ui, factory.ICONS[kind], Rect2(x + 10, 429, 120, 120))
		index += 1
	_label(ui, "PAPEL ENVELHECIDO  /  bordas com fibras, vincos e manchas; centro limpo", Vector2(32, 565), 18)
	_texture(ui, factory.PAPER_BACKGROUND, Rect2(32, 600, 912, 365))
	var handwriting := LetteringPreview.new()
	handwriting.position = Vector2(250, 753)
	ui.add_child(handwriting)
	_label(ui, "Amostra de letras sobrepostas; textura original continua limpa", Vector2(230, 927), 13)
	_label(ui, "MINIATURA DA RECEITA", Vector2(980, 617), 18)
	_texture(ui, factory.RECIPE_THUMBNAIL, Rect2(980, 659, 420, 157))
	_label(ui, "Sem quantidades impressas", Vector2(980, 835), 16)
	for frame in range(12):
		await process_frame
	RenderingServer.force_draw(false)
	var output: String = "res://output/validation/cartography-props.png"
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--output="):
			output = argument.trim_prefix("--output=")
	DirAccess.make_dir_recursive_absolute(output.get_base_dir())
	var result: Error = root.get_texture().get_image().save_png(output)
	print("CARTOGRAPHY PREVIEW ", output, " error=", result)
	quit(0 if result == OK else 1)
