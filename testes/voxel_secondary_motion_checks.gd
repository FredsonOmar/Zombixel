extends SceneTree
## Targeted presentation-only regression. No campaign save or input mutations.
var failures: Array[String] = []
var checks := 0
var passed_labels: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if ok: passed_labels.append(label)
	print(("PASS " if ok else "FAIL ") + label)
	if not ok:
		failures.append(label)

func _run() -> void:
	var script = load("res://codigo/jogador/voxel_survivor_visual.gd")
	var rig = script.new()
	root.add_child(rig)
	check(rig.backpack.get_parent() == rig.torso and rig.torso.has_node("Harness"), "backpack articulated independently of chest straps")
	rig.reset_secondary_motion()
	rig.previous_yaw = 0.0
	for i in range(8):
		rig._update_secondary_motion(Vector3(0,0,3.6),0.0,"walk",float(i)/40.0,1.0/60.0)
	check(rig.inertia_angles.x > 0.02 and rig.pack_angles.x < -0.01, "acceleration drives opposite torso and pack motion")
	check(rig.locomotion_weight > 0.3 and rig.locomotion_weight < 1.0, "upper body blends into movement")
	rig.apply_pose("walk",0.2,0.0,1.0)
	check(rig.backpack.rotation.is_equal_approx(rig.pack_angles), "secondary rotation reaches actual backpack node")
	for i in range(120):
		rig._update_secondary_motion(Vector3(0,0,3.6),0.0,"walk",float(i%40)/40.0,1.0/60.0)
	for i in range(14):
		rig._update_secondary_motion(Vector3.ZERO,0.0,"idle",0.0,1.0/60.0)
	check(rig.inertia_angles.x < -0.02 and rig.pack_angles.x > 0.01, "braking reverses torso and pack response")
	for i in range(120):
		rig._update_secondary_motion(Vector3.ZERO,0.0,"idle",0.0,1.0/60.0)
	check(rig.inertia_angles.length()<0.001 and rig.pack_angles.length()<0.001 and rig.pack_offset.length()<0.001, "inertia settles at rest")
	rig.reset_secondary_motion()
	rig.previous_yaw = PI-0.01
	rig._update_secondary_motion(Vector3.ZERO,-PI+0.01,"idle",0.0,1.0/60.0)
	check(absf(rig.inertia_angles.y)<0.002, "turn crossing pi uses shortest angular path")
	for i in range(12):
		rig._update_secondary_motion(Vector3(3.6,0,0),float(i)*0.08,"walk",0.2,1.0/60.0)
	check(absf(rig.inertia_angles.z)>0.025, "direction change produces lateral lean")
	check(rig.pack_angles.length()<0.22 and rig.pack_offset.length()<0.025, "pack displacement stays bounded")
	var full: Array[Vector3] = rig._spring(Vector3.ZERO,Vector3.ZERO,Vector3.ONE,9.5,0.2)
	var half: Array[Vector3] = rig._spring(Vector3.ZERO,Vector3.ZERO,Vector3.ONE,9.5,0.1)
	var twice: Array[Vector3] = rig._spring(half[0],half[1],Vector3.ONE,9.5,0.1)
	check(full[0].is_equal_approx(twice[0]) and full[1].is_equal_approx(twice[1]), "spring integration independent of step subdivision")
	rig.reset_secondary_motion()
	check(rig.pack_angles==Vector3.ZERO and rig.inertia_velocity==Vector3.ZERO and not rig.motion_initialized, "reset clears secondary motion history")
	print("ACTOR MOTION RESULT ",JSON.stringify({"checks":checks,"failed":failures}))
	# Standard conclusion marker for the central regression parser.
	print("RESULT ",JSON.stringify({"checks":checks,"passed":passed_labels,"failed":failures}))
	quit(0 if failures.is_empty() else 1)
