extends SceneTree
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
const Save = preload("res://assets/3d/mapas/colecao_vila_persistencia.gd")
var save_path := "user://zombixel_vila_preview.json"
var demo: Interactions
var actor: CharacterBody3D
var hud: Label
var camera: Camera3D
var previous: Dictionary = {}
var message := "Aproxime-se de um objeto."

func _initialize() -> void:
	call_deferred("_run")

func mesh_box(parent: Node3D, pos: Vector3, size: Vector3, color: Color) -> void:
	var mesh := MeshInstance3D.new()
	var geometry := BoxMesh.new()
	geometry.size = size
	mesh.mesh = geometry
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = .9
	mesh.material_override = material
	parent.add_child(mesh)
	mesh.position = pos

func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	demo = Interactions.new()
	world.add_child(demo)
	if not demo.build():
		quit(1)
		return
	mesh_box(world,Vector3(0,-.12,0),Vector3(12,.24,10),Color("#777a70"))
	for z in [-3.7,3.7]:
		mesh_box(world,Vector3(0,.04,z),Vector3(10,.08,1.4),Color("#969487"))
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#343b40")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("#b4c4cd")
	env.environment.ambient_light_energy = .55
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50,-30,0)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	world.add_child(sun)
	actor = CharacterBody3D.new()
	actor.name = "PreviewPlayer"
	actor.motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	actor.collision_layer = 2
	actor.collision_mask = 1
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = .25
	capsule.height = 1.6
	shape.shape = capsule
	shape.position.y = .8
	actor.add_child(shape)
	world.add_child(actor)
	actor.position = Vector3(0,0,0)
	mesh_box(actor,Vector3(0,.7,0),Vector3(.38,.75,.28),Color("#345f82"))
	mesh_box(actor,Vector3(0,1.22,0),Vector3(.32,.32,.32),Color("#b38d67"))
	mesh_box(actor,Vector3(-.1,.2,0),Vector3(.15,.4,.19),Color("#33383a"))
	mesh_box(actor,Vector3(.1,.2,0),Vector3(.15,.4,.19),Color("#33383a"))
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 9.5
	world.add_child(camera)
	camera.position = Vector3(7,10,10)
	camera.look_at(Vector3(0,.3,0))
	camera.make_current()
	var canvas := CanvasLayer.new()
	root.add_child(canvas)
	hud = Label.new()
	canvas.add_child(hud)
	hud.position = Vector2(18,14)
	hud.add_theme_font_size_override("font_size",18)
	hud.add_theme_color_override("font_outline_color",Color.BLACK)
	hud.add_theme_constant_override("outline_size",6)
	physics_frame.connect(_tick)
	var args := OS.get_cmdline_user_args()
	if args.size() == 2 and args[0] == "--save":
		save_path = args[1]
	if args.size() == 2 and args[0] == "--smoke":
		for i in range(8):
			await process_frame
		await RenderingServer.frame_post_draw
		var result := root.get_texture().get_image().save_png(args[1])
		print("INTERACTION_DEMO_CAPTURE=",result)
		quit(0 if result == OK else 1)

func pressed(key: Key) -> bool:
	var current := Input.is_physical_key_pressed(key)
	var fresh := current and not bool(previous.get(key,false))
	previous[key] = current
	return fresh

func _tick() -> void:
	if actor == null:
		return
	var delta := 1.0/Engine.physics_ticks_per_second
	var forward := -camera.global_basis.z
	forward.y = 0
	forward = forward.normalized()
	var right := camera.global_basis.x
	right.y = 0
	right = right.normalized()
	var motion := right*(float(Input.is_physical_key_pressed(KEY_D))-float(Input.is_physical_key_pressed(KEY_A)))+forward*(float(Input.is_physical_key_pressed(KEY_W))-float(Input.is_physical_key_pressed(KEY_S)))
	actor.velocity = motion.normalized()*2.8
	actor.move_and_slide()
	actor.position.x = clampf(actor.position.x,-5.5,5.5)
	actor.position.z = clampf(actor.position.z,-4.5,4.5)
	var nearest := ""
	var best := Interactions.REACH
	for id in ["Armario","Caixa","Contentor","Carrinho"]:
		var offset: Vector3 = demo.preview.get_node(id).global_position-actor.global_position
		offset.y = 0
		if offset.length() <= best:
			best = offset.length()
			nearest = id
	if pressed(KEY_E):
		message = "Abrindo / fechando." if demo.toggle(nearest,actor.global_position) else "Sem recipiente ao alcance."
	if pressed(KEY_F):
		var loot := demo.collect(nearest,actor.global_position)
		message = "Coletado: "+str(loot) if not loot.is_empty() else "Nada disponivel; abra o recipiente."
	var push := float(Input.is_physical_key_pressed(KEY_R))-float(Input.is_physical_key_pressed(KEY_Q))
	var steer := float(Input.is_physical_key_pressed(KEY_RIGHT))-float(Input.is_physical_key_pressed(KEY_LEFT))
	demo.push_cart(actor.global_position,push,delta,steer)
	if pressed(KEY_F5):
		var err := Save.save_file(demo,save_path)
		message = "Demonstracao salva." if err == OK else "Falha ao salvar: "+error_string(err)
	if pressed(KEY_F9):
		var err := Save.load_file(demo,save_path)
		message = "Demonstracao restaurada." if err == OK else "Falha ao carregar: "+error_string(err)
	if pressed(KEY_ESCAPE):
		quit()
	hud.text = "WASD mover | E abrir/fechar | F coletar | R/Q mover carrinho | Setas esquerda/direita virar | Esc sair\nF5 salvar | F9 carregar\nAlvo: "+(nearest if nearest != "" else "-")+"\n"+message+"\nInventario de teste: "+str(demo.inventory)
