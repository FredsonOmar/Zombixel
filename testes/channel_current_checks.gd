extends SceneTree

const World = preload("res://codigo/mundo/world_layout.gd")
const Stream = preload("res://codigo/sistema/streamed_environment.gd")
const Materials = preload("res://codigo/mundo/streamed_materials.gd")
var passed: Array[String] = []
var failed: Array[String] = []

func check(ok: bool, label: String) -> void:
	(passed if ok else failed).append(label)
	print(("PASS " if ok else "FAIL ") + label)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var world := World.new()
	world.generate(229, 6)
	var stream := Stream.new()
	stream.layout = world
	stream._materials = Materials.create()
	var found := false
	for area: Dictionary in world.water:
		if area.id != "canal_passarela":
			continue
		found = true
		var rect: Rect2 = area.rect
		print("CANAL ", rect)
		for cycle in 2:
			var chunk := Node3D.new()
			root.add_child(chunk)
			stream._water_and_cliffs(chunk, rect.grow(8.0))
			var surface := chunk.get_node("ChannelWater") as MeshInstance3D
			var mat := surface.material_override
			print("MATERIAL ", mat.get_class(), " ", surface.position, " ", surface.mesh.size)
			check(mat is ShaderMaterial, "corrente %d" % cycle)
			if mat is ShaderMaterial:
				check(mat.get_shader_parameter("inner_half_size").is_equal_approx(Vector2(3.76,23.76)), "margem %d" % cycle)
				check(mat.get_shader_parameter("water_color") == stream._materials.water.albedo_color, "cor %d" % cycle)
				check(mat.shader.get_shader_uniform_list().size() >= 3, "uniformes %d" % cycle)
			check(surface.mesh.size.is_equal_approx(Vector3(8,0.025,48)) and is_equal_approx(surface.position.y,-0.36), "geometria %d" % cycle)
			check(chunk.has_node("ChannelBedBody") and chunk.has_node("FootbridgeRampBody"), "leito e rampa %d" % cycle)
			check(chunk.get_node("DeepWaterBarrierBody/DeepWaterBarrier").material_override == stream._materials.water, "barreira %d" % cycle)
			var banks := 0
			var wet := 0
			var water_y := surface.position.y + surface.mesh.get_aabb().end.y
			for child in chunk.get_children():
				if not child is MeshInstance3D or child.material_override != stream._materials.concrete:
					continue
				banks += 1
				var overlay := child.material_overlay as ShaderMaterial
				if overlay != null and overlay.shader.resource_path.ends_with("/channel_damp.gdshader") and is_equal_approx(overlay.get_shader_parameter("water_y"), water_y):
					wet += 1
			check(banks == 4 and wet == banks, "umidade nas quatro margens %d" % cycle)
			check(surface.material_overlay == null and stream._materials.concrete.next_pass == null, "sem umidade global %d" % cycle)
			for offset: float in [0.12, -0.12, 0.0]:
				surface.position.y = -0.36 + offset
				await process_frame
				var level := surface.global_position.y + surface.mesh.get_aabb().end.y
				var following := 0
				for bank in chunk.get_children():
					if bank is MeshInstance3D and bank.material_override == stream._materials.concrete:
						var layer := bank.material_overlay as ShaderMaterial
						if layer != null and is_equal_approx(layer.get_shader_parameter("water_y"), level):
							following += 1
				check(following == 4, "nivel %.3f ciclo %d" % [level, cycle])
			chunk.free()
	check(found, "canal da campanha")
	stream.free()
	print("RESULT ", JSON.stringify({"failed":failed,"passed":passed}))
	quit(0 if failed.is_empty() else 1)
