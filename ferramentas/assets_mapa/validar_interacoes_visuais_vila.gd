extends SceneTree
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
var checks := 0
var failures := 0
var loot_triangles: Dictionary = {}

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("PASS " if ok else "FAIL ",label)

func triangles(mesh: MeshInstance3D) -> int:
	var count := 0
	for i in range(mesh.mesh.get_surface_count()):
		var a := mesh.mesh.surface_get_arrays(i)
		var indices: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var vertices: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		count += (indices.size() if not indices.is_empty() else vertices.size()) / 3
	return count

func _run() -> void:
	for optimized in [false,true]:
		var demo := Interactions.new()
		root.add_child(demo)
		if not demo.build(optimized):
			quit(1)
			return
		demo.set_physics_process(false)
		await physics_frame
		await physics_frame
		for id in ["Armario","Caixa"]:
			var holder := demo.preview.get_node(id) as Node3D
			var contents: Array = demo.loot_meshes[id]
			var tris := 0
			var visible_before := true
			for mesh: MeshInstance3D in contents:
				tris += triangles(mesh)
				visible_before = visible_before and mesh.visible
			check(id+" contents visible before pickup",visible_before and tris>0)
			if not optimized:
				loot_triangles[id] = tris
			else:
				check(id+" identical collectible triangle count",tris==loot_triangles[id])
			demo.toggle(id,holder.global_position)
			demo.step_doors(1.0)
			check(id+" collect",not demo.collect(id,holder.global_position).is_empty())
			var hidden := true
			var kept := true
			for mesh: MeshInstance3D in holder.find_children("*","MeshInstance3D",true,false):
				if mesh in contents:
					hidden = hidden and not mesh.visible
				else:
					kept = kept and mesh.visible
			check(id+" loot gone only",hidden and kept)
			demo.toggle(id,holder.global_position)
			demo.step_doors(1.0)
			demo.toggle(id,holder.global_position)
			demo.step_doors(1.0)
			check(id+" stays empty",demo.collect(id,holder.global_position).is_empty() and not contents[0].visible)
		# Real physics actor test in the sweep of each panel, both directions.
		for entry in demo.preview.moving_colliders:
			var id: String = entry["id"]
			var state: Dictionary = demo.states[id]
			var player: AnimationPlayer = state["player"]
			var body: AnimatableBody3D = entry["body"]
			var panel := body.get_child(0) as CollisionShape3D
			state["fraction"] = 0.0
			state["target"] = 0.0
			player.seek(float(state["pose"])*.5,true)
			var obstacle_position := panel.global_position
			player.seek(0.0,true)
			var actor := CharacterBody3D.new()
			actor.collision_layer = 2
			actor.collision_mask = 1
			var shape := CollisionShape3D.new()
			var sphere := SphereShape3D.new()
			sphere.radius = .10
			shape.shape = sphere
			actor.add_child(shape)
			root.add_child(actor)
			actor.global_position = obstacle_position
			await physics_frame
			await physics_frame
			state["target"] = 1.0
			demo.step_doors(1.0)
			check(id+" opening stops",demo.blocked[id] and float(state["fraction"])<.5 and not demo.overlaps_actor(id))
			actor.global_position = Vector3(100,0,100)
			await physics_frame
			await physics_frame
			demo.step_doors(1.0)
			check(id+" resumes",is_equal_approx(float(state["fraction"]),1.0))
			actor.global_position = obstacle_position
			await physics_frame
			await physics_frame
			state["target"] = 0.0
			demo.step_doors(1.0)
			check(id+" closing stops",demo.blocked[id] and float(state["fraction"])>.5 and not demo.overlaps_actor(id))
			actor.queue_free()
			await process_frame
			await physics_frame
			demo.step_doors(1.0)
			check(id+" finishes closing",is_zero_approx(float(state["fraction"])))
		demo.queue_free()
		await process_frame
		await physics_frame
	print("VISUAL_INTERACTION_CHECKS=",checks," FAILURES=",failures," LOOT_TRIANGLES=",loot_triangles)
	quit(0 if failures==0 and checks==42 else 1)
