extends SceneTree
## Isolated render-resource lifecycle tests; no campaign or saved game.
const CrowdBatch = preload("res://testes/voxel_crowd_batch.gd")

class ProxyRig extends Node3D:
	var crowd_active := true
	var crowd_proxy: MeshInstance3D
	var crowd_external_pose := false
	var crowd_frame := 0
	var test_poses: Array[ArrayMesh] = []

	func _crowd_mesh(frame: int) -> ArrayMesh:
		return test_poses[frame]

	func set_crowd_external_pose(enabled: bool) -> void:
		crowd_external_pose = enabled
		if not enabled and crowd_active and not test_poses.is_empty():
			crowd_proxy.mesh = _crowd_mesh(crowd_frame)

class ProxyActor extends Node3D:
	var voxel_visual: ProxyRig

var failures: Array[String] = []
var checks := 0
var passed_labels: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool,label: String) -> void:
	checks += 1
	if ok: passed_labels.append(label)
	print(("PASS " if ok else "FAIL ")+label)
	if not ok:
		failures.append(label)

func make_proxy(parent: Node3D,mesh: Mesh,at: Vector3) -> ProxyActor:
	var actor := ProxyActor.new()
	var rig := ProxyRig.new()
	var proxy := MeshInstance3D.new()
	proxy.mesh = mesh
	actor.voxel_visual = rig
	rig.crowd_proxy = proxy
	actor.add_child(rig)
	rig.add_child(proxy)
	parent.add_child(actor)
	actor.position = at
	return actor

func _run() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var actors := Node3D.new()
	stage.add_child(actors)
	actors.position = Vector3(15,2,-7)
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.3,1.2,0.4)
	var other_mesh := BoxMesh.new()
	var a := make_proxy(actors,mesh,Vector3(1,0,0))
	var b := make_proxy(actors,mesh,Vector3(4,0,1))
	var c := make_proxy(actors,other_mesh,Vector3(7,0,0))
	var d := make_proxy(actors,mesh,Vector3(10,0,0))
	d.voxel_visual.crowd_proxy.layers = 2
	var e := make_proxy(actors,mesh,Vector3(12,0,0))
	e.voxel_visual.crowd_proxy.material_override = StandardMaterial3D.new()
	var manager = CrowdBatch.new()
	manager.actors = actors
	stage.add_child(manager)
	manager.position = Vector3(-3,0.5,6)
	manager.rotation.y = 0.35
	manager.set_process(false)
	a.rotation.y = 0.6
	b.scale = Vector3(1.1,1.2,0.9)
	manager.sync()
	check(manager.batched_actors==2 and manager.batch_count==1 and manager.singleton_count==3,"only identical render-compatible proxies are grouped")
	check(not a.voxel_visual.crowd_proxy.visible and not b.voxel_visual.crowd_proxy.visible and c.voxel_visual.crowd_proxy.visible and d.voxel_visual.crowd_proxy.visible and e.voxel_visual.crowd_proxy.visible,"individual visibility has no duplicate or missing proxy")
	var batch_key: String = manager.batches.keys()[0]
	var batch: MultiMeshInstance3D = manager.batches[batch_key]["node"]
	var multi := batch.multimesh
	var expected_a: Transform3D = manager.global_transform.affine_inverse()*a.voxel_visual.crowd_proxy.global_transform
	var expected_b: Transform3D = manager.global_transform.affine_inverse()*b.voxel_visual.crowd_proxy.global_transform
	check(multi.visible_instance_count==2 and multi.get_instance_transform(0).is_equal_approx(expected_a) and multi.get_instance_transform(1).is_equal_approx(expected_b),"batch preserves world transforms under different parent transforms")
	check(multi.custom_aabb.encloses(expected_a*mesh.get_aabb()) and multi.custom_aabb.encloses(expected_b*mesh.get_aabb()),"custom AABB encloses all transformed geometry")
	check(batch.layers==1 and batch.cast_shadow==a.voxel_visual.crowd_proxy.cast_shadow,"batch preserves layers and cast-shadow mode")
	var writes: int = manager.transform_writes
	manager.sync()
	check(manager.transform_writes==writes and manager.skipped_transform_writes==2,"static batch avoids redundant transform writes")
	b.position.x += 2.0
	manager.sync()
	check(manager.transform_writes==writes+1 and multi.custom_aabb.encloses(multi.get_instance_transform(1)*mesh.get_aabb()),"moving one actor updates only its transform and bounds")
	var f := make_proxy(actors,mesh,Vector3(20,0,0))
	writes = manager.transform_writes
	manager.sync()
	check(multi.instance_count>=3 and multi.visible_instance_count==3 and manager.transform_writes==writes+3,"capacity growth repopulates entire GPU transform buffer")
	b.voxel_visual.crowd_active = false
	b.voxel_visual.crowd_proxy.visible = false
	manager.sync()
	check(manager.batched_actors==2 and not b.voxel_visual.crowd_proxy.visible,"promotion never restores an inactive proxy")
	f.voxel_visual.crowd_proxy.mesh = other_mesh
	manager.sync()
	check(a.voxel_visual.crowd_proxy.visible and not f.voxel_visual.crowd_proxy.visible and not c.voxel_visual.crowd_proxy.visible,"phase migration restores old singleton and groups new phase")
	f.free()
	manager.sync()
	check(c.voxel_visual.crowd_proxy.visible and manager.batched_actors==0,"removed actor cannot leave a ghost instance")
	a.voxel_visual.crowd_proxy.mesh = other_mesh
	manager.sync()
	check(manager.batched_actors==2 and manager.batch_count==1,"cached batch can be reused")
	manager.release()
	check(a.voxel_visual.crowd_proxy.visible and c.voxel_visual.crowd_proxy.visible and not b.voxel_visual.crowd_proxy.visible and not manager.is_processing() and manager.batches.is_empty(),"release restores live proxies and stops processing")
	# Same mesh, but distant actors should never share a spatial batch.
	var spatial = CrowdBatch.new()
	spatial.actors = actors
	spatial.cell_size = 8.0
	spatial.min_batch_size = 3
	stage.add_child(spatial)
	spatial.set_process(false)
	a.position = Vector3(0,0,0)
	c.position = Vector3(0.4,0,0)
	var nearby := make_proxy(actors,other_mesh,Vector3(0.8,0,0))
	var distant := make_proxy(actors,other_mesh,Vector3(32,0,0))
	spatial.sync()
	check(spatial.batched_actors==3 and spatial.batch_count==1 and distant.voxel_visual.crowd_proxy.visible,"spatial batches keep distant geometry individual")
	nearby.position.x += 32.0
	spatial.sync()
	check(spatial.batched_actors==0 and a.voxel_visual.crowd_proxy.visible and nearby.voxel_visual.crowd_proxy.visible,"below-minimum spatial groups restore all members")
	spatial.release()
	# Real renderer readback verifies row-major packing and custom phase data.
	var packed_multi := MultiMesh.new()
	packed_multi.transform_format = MultiMesh.TRANSFORM_3D
	packed_multi.use_custom_data = true
	packed_multi.mesh = mesh
	packed_multi.instance_count = 4
	var t0 := Transform3D(Basis.from_euler(Vector3(0.2,0.7,-0.3)).scaled(Vector3(0.7,1.3,1.1)),Vector3(3,-2,7))
	var t1 := Transform3D(Basis.from_euler(Vector3(-0.4,0.1,0.8)),Vector3(-8,2,4))
	packed_multi.buffer = CrowdBatch.pack_vat_buffer([t0,t1],[3,8],4)
	packed_multi.visible_instance_count = 2
	check(packed_multi.get_instance_transform(0).is_equal_approx(t0) and packed_multi.get_instance_transform(1).is_equal_approx(t1),"bulk VAT buffer preserves rotated scaled transforms")
	check(is_equal_approx(packed_multi.get_instance_custom_data(0).r,0.375) and is_equal_approx(packed_multi.get_instance_custom_data(1).r,1.0) and packed_multi.visible_instance_count==2,"bulk VAT buffer preserves phase and visible capacity")
	# Synthetic identical topology with nine translated poses. Exercise the
	# persistent buffer and conservative bounds via actual renderer readback.
	var pose_meshes: Array[ArrayMesh] = []
	for frame in range(9):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for v in [Vector3.ZERO,Vector3.RIGHT,Vector3.UP]:
			st.set_normal(Vector3.FORWARD)
			st.set_color(Color.WHITE)
			st.add_vertex(v+Vector3(0,0,float(frame)*0.01))
		st.index()
		pose_meshes.append(st.commit())
	var fast_actors := Node3D.new()
	stage.add_child(fast_actors)
	var va := make_proxy(fast_actors,pose_meshes[0],Vector3(1,0,0))
	var vb := make_proxy(fast_actors,pose_meshes[3],Vector3(3,0,0))
	for actor in [va,vb]:
		actor.voxel_visual.test_poses = pose_meshes
	vb.voxel_visual.crowd_frame = 3
	var fast = CrowdBatch.new()
	fast.actors = fast_actors
	fast.vat_enabled = true
	fast.vat_bulk = true
	fast.vat_fast_sync = true
	stage.add_child(fast)
	fast.set_process(false)
	fast.sync()
	check(fast.batched_actors==2 and fast.batch_count==1 and fast.vat_cache.size()==1,"fast VAT groups different phase resources by variant")
	var fast_key: String = fast.batches.keys()[0]
	var fast_node: MultiMeshInstance3D = fast.batches[fast_key]["node"]
	var fm := fast_node.multimesh
	check(fm.get_instance_transform(0).is_equal_approx(va.voxel_visual.crowd_proxy.global_transform) and is_equal_approx(fm.get_instance_custom_data(1).r,0.375),"fast VAT uploads initial transforms and phases")
	var uploads: int = fast.buffer_uploads
	var bounds_count: int = fast.bounds_writes
	fast.sync()
	check(fast.buffer_uploads==uploads and fast.bounds_writes==bounds_count and fast.vat_variant_reuses>=2,"static fast VAT reuses variant and buffer")
	va.position.x += 0.05
	vb.voxel_visual.crowd_frame = 6
	fast.sync()
	check(fast.buffer_uploads==uploads+1 and fast.bounds_writes==bounds_count and fm.get_instance_transform(0).is_equal_approx(va.voxel_visual.crowd_proxy.global_transform) and is_equal_approx(fm.get_instance_custom_data(1).r,0.75),"small movement and phase change patch buffer without rewriting bounds")
	vb.position.x += 3.0
	fast.sync()
	check(fast.bounds_writes==bounds_count+1 and fm.custom_aabb.encloses(fm.get_instance_transform(1)*fm.mesh.get_aabb()),"movement beyond padding expands bounds")
	var vc := make_proxy(fast_actors,pose_meshes[0],Vector3(-2,0,0))
	vc.voxel_visual.test_poses = pose_meshes
	fast.sync()
	check(fm.instance_count>=3 and fm.visible_instance_count==3 and fm.get_instance_transform(2).is_equal_approx(vc.voxel_visual.crowd_proxy.global_transform),"fast VAT reallocates correctly when capacity grows")
	va.voxel_visual.crowd_active = false
	fast.sync()
	check(fm.visible_instance_count==2 and fm.get_instance_transform(0).is_equal_approx(vb.voxel_visual.crowd_proxy.global_transform) and is_equal_approx(fm.get_instance_custom_data(0).r,0.75),"fast VAT compacts slots after promotion")
	fast.release()
	check(not vb.voxel_visual.crowd_external_pose and vb.voxel_visual.crowd_proxy.visible and vb.voxel_visual.crowd_proxy.mesh==pose_meshes[6],"fast VAT releases current pose to individual proxy")
	print("CROWD BATCH RESULT ",JSON.stringify({"checks":checks,"failed":failures}))
	# Standard conclusion marker for the central regression parser.
	print("RESULT ",JSON.stringify({"checks":checks,"passed":passed_labels,"failed":failures}))
	quit(0 if failures.is_empty() else 1)
