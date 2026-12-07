extends Node3D
## Experimental benchmark-only batching of identical crowd pose meshes.
## One viewport/world; the original proxy remains the fallback for singletons.
const Vat = preload("res://testes/voxel_crowd_vat.gd")
var actors: Node3D
var vat_enabled := false
var vat_bulk := false
var vat_fast_sync := false
var vat_mesh_variants: Dictionary = {}
var vat_variant_reuses := 0
var bounds_writes := 0
var buffer_uploads := 0
var buffer_bytes := 0
var vat_cache: Dictionary = {}
var phase_writes := 0
# Zero cell size keeps the original global grouping for A/B comparisons.
var cell_size := 0.0
var min_batch_size := 2
var batches: Dictionary = {}
var suppressed: Array[MeshInstance3D] = []
var batched_actors := 0
var batch_count := 0
var singleton_count := 0
var sync_count := 0
var sync_usec := 0
var transform_writes := 0
var skipped_transform_writes := 0
const KEEP_UNUSED_FRAMES := 120

func _ready() -> void:
	process_priority = 100
	set_process(true)

func _process(_delta: float) -> void:
	sync()

func sync() -> void:
	var started := Time.get_ticks_usec()
	if not is_instance_valid(actors):
		release()
		return
	var grouped: Dictionary = {}
	var fallback_count := 0
	var local_from_world := global_transform.affine_inverse()
	for actor in actors.get_children():
		var rig: Node3D = actor.voxel_visual
		if not is_instance_valid(rig) or not rig.crowd_active or not rig.is_visible_in_tree():
			continue
		var proxy: MeshInstance3D = rig.crowd_proxy
		if not is_instance_valid(proxy) or proxy.mesh==null:
			continue
		# Preserve instance rendering state as well as exact mesh identity.
		# Material overrides/overlays cannot be represented by this batch.
		if proxy.material_override!=null or proxy.material_overlay!=null:
			fallback_count += 1
			continue
		var mesh_key := proxy.mesh.get_instance_id()
		if vat_enabled:
			var source_id := mesh_key
			if vat_fast_sync and vat_mesh_variants.has(source_id):
				mesh_key = vat_mesh_variants[source_id]
				vat_variant_reuses += 1
			else:
				var base: ArrayMesh = rig._crowd_mesh(0)
				mesh_key = base.get_instance_id()
				if vat_fast_sync:
					vat_mesh_variants[source_id] = mesh_key
			if not vat_cache.has(mesh_key):
				vat_cache[mesh_key] = Vat.bake(rig)
			if vat_cache[mesh_key].is_empty():
				fallback_count += 1
				continue
		var key := "%s:%s:%s" % [mesh_key,proxy.layers,proxy.cast_shadow]
		if cell_size>0.0:
			var p := proxy.global_position
			key += ":%d:%d:%d" % [floori(p.x/cell_size),floori(p.y/cell_size),floori(p.z/cell_size)]
		if not grouped.has(key):
			grouped[key] = []
		grouped[key].append(proxy)
	var next_suppressed: Array[MeshInstance3D] = []
	batched_actors = 0
	batch_count = 0
	singleton_count = fallback_count
	sync_count += 1
	for key in grouped:
		var members: Array = grouped[key]
		if members.size()<maxi(2,min_batch_size):
			singleton_count += members.size()
			continue
		var first: MeshInstance3D = members[0]
		var source_mesh: Mesh = first.mesh
		var source_bounds := source_mesh.get_aabb()
		if vat_enabled:
			var first_rig: Node3D = first.get_parent()
			var variant_id: int
			if vat_fast_sync:
				variant_id = vat_mesh_variants[first.mesh.get_instance_id()]
			else:
				variant_id = first_rig._crowd_mesh(0).get_instance_id()
			var baked: Dictionary = vat_cache[variant_id]
			source_mesh = baked["mesh"]
			source_bounds = baked["bounds"]
		var entry: Dictionary = batches.get(key,{})
		var instance: MultiMeshInstance3D
		if entry.is_empty():
			instance = MultiMeshInstance3D.new()
			instance.name = "CrowdBatch"
			var multimesh := MultiMesh.new()
			multimesh.transform_format = MultiMesh.TRANSFORM_3D
			multimesh.use_custom_data = vat_enabled
			multimesh.mesh = source_mesh
			instance.multimesh = multimesh
			instance.cast_shadow = first.cast_shadow
			instance.layers = first.layers
			add_child(instance)
			entry = {"node":instance,"last":sync_count,"transforms":[],"phases":[],"bounds":AABB(),"buffer":PackedFloat32Array()}
			batches[key] = entry
		else:
			instance = entry["node"]
			entry["last"] = sync_count
		var multi := instance.multimesh
		var previous: Array = entry["transforms"]
		var phases: Array = entry["phases"]
		var fast := vat_bulk and vat_fast_sync
		var data: PackedFloat32Array = entry["buffer"]
		if multi.instance_count<members.size():
			var capacity := 2
			while capacity<members.size():
				capacity *= 2
			multi.instance_count = capacity
			# Allocation resets the GPU buffer; force every transform to upload.
			previous.clear()
			phases.clear()
			if fast:
				data.resize(capacity*16)
				data.fill(0.0)
		var bounds := AABB()
		var bounds_dirty := previous.size()!=members.size()
		var phase_dirty := false
		for i in range(members.size()):
			var proxy: MeshInstance3D = members[i]
			var at := local_from_world*proxy.global_transform
			var transform_dirty: bool = i>=previous.size() or previous[i]!=at
			if i>=previous.size():
				previous.append(at)
				if not vat_bulk:
					multi.set_instance_transform(i,at)
				transform_writes += 1
				bounds_dirty = true
			elif previous[i]!=at:
				previous[i] = at
				if not vat_bulk:
					multi.set_instance_transform(i,at)
				transform_writes += 1
				bounds_dirty = true
			else:
				skipped_transform_writes += 1
			if vat_enabled:
				var rig: Node3D = proxy.get_parent()
				var frame: int = rig.crowd_frame
				var frame_dirty: bool = i>=phases.size() or phases[i]!=frame
				if fast and (transform_dirty or frame_dirty):
					write_vat_slot(data,i,at,frame)
				if i>=phases.size():
					phases.append(frame)
					if not vat_bulk:
						multi.set_instance_custom_data(i,Color(float(frame)/8.0,0,0,0))
					phase_dirty = true
					phase_writes += 1
				elif phases[i]!=frame:
					phases[i] = frame
					if not vat_bulk:
						multi.set_instance_custom_data(i,Color(float(frame)/8.0,0,0,0))
					phase_dirty = true
					phase_writes += 1
			if fast:
				var part_bounds := at*source_bounds
				bounds = part_bounds if i==0 else bounds.merge(part_bounds)
			next_suppressed.append(proxy)
		previous.resize(members.size())
		if vat_enabled:
			phases.resize(members.size())
		if vat_bulk and (bounds_dirty or phase_dirty):
			if not fast:
				data = pack_vat_buffer(previous,phases,multi.instance_count)
			else:
				entry["buffer"] = data
			multi.buffer = data
			buffer_uploads += 1
			buffer_bytes += data.size()*4
		if bounds_dirty:
			if not fast:
				for i in range(previous.size()):
					var at: Transform3D = previous[i]
					var part_bounds := at*source_bounds
					bounds = part_bounds if i==0 else bounds.merge(part_bounds)
			var old_bounds: AABB = entry["bounds"]
			# Loose conservative bounds absorb tiny translations without
			# invalidating the renderer's spatial index each frame.
			if not fast or not old_bounds.encloses(bounds):
				entry["bounds"] = bounds.grow(0.35 if fast else 0.01)
				multi.custom_aabb = entry["bounds"]
				bounds_writes += 1
		if multi.visible_instance_count!=members.size():
			multi.visible_instance_count = members.size()
		if not instance.visible:
			instance.visible = true
		batched_actors += members.size()
		batch_count += 1
	# Restore old singletons and promoted rigs; never re-show an inactive proxy.
	var next_ids: Dictionary = {}
	for proxy in next_suppressed:
		next_ids[proxy.get_instance_id()] = true
		if proxy.visible:
			proxy.visible = false
		if vat_bulk:
			var rig: Node3D = proxy.get_parent()
			if not vat_fast_sync or not rig.crowd_external_pose:
				rig.set_crowd_external_pose(true)
	for proxy in suppressed:
		if is_instance_valid(proxy) and not next_ids.has(proxy.get_instance_id()):
			var rig := proxy.get_parent()
			if is_instance_valid(rig) and vat_bulk:
				rig.set_crowd_external_pose(false)
			proxy.visible = is_instance_valid(rig) and rig.crowd_active
	suppressed = next_suppressed
	for key in batches.keys():
		var entry: Dictionary = batches[key]
		if entry["last"]==sync_count:
			continue
		var instance: MultiMeshInstance3D = entry["node"]
		if instance.visible:
			instance.visible = false
			instance.multimesh.visible_instance_count = 0
		if sync_count-int(entry["last"])>KEEP_UNUSED_FRAMES:
			instance.queue_free()
			batches.erase(key)
	sync_usec += Time.get_ticks_usec()-started

# Godot RenderingServer expects row-major Transform3D followed by custom RGBA.
static func pack_vat_buffer(transforms: Array,phases: Array,capacity: int) -> PackedFloat32Array:
	var data := PackedFloat32Array()
	data.resize(capacity*16)
	for i in range(transforms.size()):
		write_vat_slot(data,i,transforms[i],phases[i])
	return data

static func write_vat_slot(data: PackedFloat32Array,i: int,at: Transform3D,phase: int) -> void:
	var offset := i*16
	data[offset] = at.basis.x.x
	data[offset+1] = at.basis.y.x
	data[offset+2] = at.basis.z.x
	data[offset+3] = at.origin.x
	data[offset+4] = at.basis.x.y
	data[offset+5] = at.basis.y.y
	data[offset+6] = at.basis.z.y
	data[offset+7] = at.origin.y
	data[offset+8] = at.basis.x.z
	data[offset+9] = at.basis.y.z
	data[offset+10] = at.basis.z.z
	data[offset+11] = at.origin.z
	data[offset+12] = float(phase)/8.0

func release() -> void:
	set_process(false)
	for proxy in suppressed:
		if is_instance_valid(proxy):
			var rig := proxy.get_parent()
			if is_instance_valid(rig) and vat_bulk:
				rig.set_crowd_external_pose(false)
			proxy.visible = is_instance_valid(rig) and rig.crowd_active
	suppressed.clear()
	for entry in batches.values():
		var instance: MultiMeshInstance3D = entry["node"]
		if is_instance_valid(instance):
			instance.visible = false
			instance.queue_free()
	batches.clear()
	batched_actors = 0
	batch_count = 0
	singleton_count = 0

func _exit_tree() -> void:
	# Children are already leaving the tree; restore surviving source proxies.
	for proxy in suppressed:
		if is_instance_valid(proxy):
			var rig := proxy.get_parent()
			if is_instance_valid(rig) and vat_bulk:
				rig.set_crowd_external_pose(false)
			proxy.visible = is_instance_valid(rig) and rig.crowd_active
	suppressed.clear()
