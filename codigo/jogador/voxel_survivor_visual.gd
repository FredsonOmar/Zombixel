extends Node3D
## Native, lit 3D presentation. Gameplay capsule and legacy sprite clock are unchanged.
## Local +Z is forward. Each articulated segment has one vertex-colored mesh.
var actor: CharacterBody3D
var body: Node3D
var pelvis: Node3D
var torso: Node3D
var head: Node3D
var thighs: Array[Node3D] = []
var shins: Array[Node3D] = []
var feet: Array[Node3D] = []
var shoulders: Array[Node3D] = []
var forearms: Array[Node3D] = []
var hands: Array[Node3D] = []
var crowbar: Node3D
var material: StandardMaterial3D
var initial_pose := true
const JACKET := Color("#466873")
const JACKET_LIGHT := Color("#65828a")
const JACKET_DARK := Color("#344c52")
const PANTS := Color("#50574f")
const PANTS_DARK := Color("#363e39")
const BOOT := Color("#343632")
const SKIN := Color("#c99b70")
const SKIN_LIGHT := Color("#deb48a")
const SKIN_DARK := Color("#a77a55")
const CAP := Color("#b87c43")
const CAP_DARK := Color("#795336")
const BAG := Color("#646b4c")
const BAG_DARK := Color("#444b36")
const STRAP := Color("#94866a")
const METAL := Color("#9c9c91")

func _ready() -> void:
	process_priority = 10
	material = StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = 0.88
	body = _joint(self, "Body", Vector3.ZERO)
	pelvis = _joint(body, "Pelvis", Vector3(0, 0.52, 0))
	_part(pelvis, "BeltAndHips", [
		_box(Vector3(0,0.035,0), Vector3(0.285,0.12,0.20), PANTS),
		_box(Vector3(0,0.086,0), Vector3(0.30,0.035,0.21), BAG_DARK),
		_box(Vector3(0,0.086,0.115), Vector3(0.055,0.028,0.025), METAL)])
	torso = _joint(pelvis, "Spine", Vector3(0,0.09,0))
	_part(torso, "Jacket", [
		_box(Vector3(0,0.18,0), Vector3(0.34,0.36,0.225), JACKET),
		_box(Vector3(0,0.32,0), Vector3(0.37,0.10,0.23), JACKET_LIGHT),
		_box(Vector3(0,0.02,0), Vector3(0.31,0.055,0.23), JACKET_DARK),
		_box(Vector3(0,0.17,0.12), Vector3(0.018,0.30,0.018), JACKET_DARK),
		_box(Vector3(-0.085,0.22,0.124), Vector3(0.115,0.095,0.02), JACKET_LIGHT),
		_box(Vector3(0.085,0.22,0.124), Vector3(0.115,0.095,0.02), JACKET_LIGHT),
		_box(Vector3(-0.085,0.272,0.14), Vector3(0.12,0.022,0.024), JACKET_DARK),
		_box(Vector3(0.085,0.272,0.14), Vector3(0.12,0.022,0.024), JACKET_DARK),
		_box(Vector3(0,0.38,0), Vector3(0.13,0.09,0.14), SKIN_DARK)])
	_part(torso, "Backpack", [
		_box(Vector3(0,0.195,-0.165), Vector3(0.29,0.34,0.16), BAG),
		_box(Vector3(0,0.28,-0.254), Vector3(0.25,0.12,0.035), BAG_DARK),
		_box(Vector3(0,0.105,-0.257), Vector3(0.23,0.10,0.045), BAG_DARK),
		_box(Vector3(-0.085,0.17,-0.285), Vector3(0.024,0.23,0.012), STRAP),
		_box(Vector3(0.085,0.17,-0.285), Vector3(0.024,0.23,0.012), STRAP),
		_box(Vector3(-0.105,0.19,0.143), Vector3(0.032,0.33,0.019), STRAP),
		_box(Vector3(0.105,0.19,0.143), Vector3(0.032,0.33,0.019), STRAP),
		_box(Vector3(0,0.39,-0.16), Vector3(0.12,0.045,0.075), BAG_DARK)])
	head = _joint(torso, "Neck", Vector3(0,0.40,0))
	_part(head, "FaceAndCap", [
		_box(Vector3(0,0.15,0), Vector3(0.335,0.28,0.29), SKIN),
		_box(Vector3(0,0.065,0.04), Vector3(0.285,0.10,0.23), SKIN_DARK),
		_box(Vector3(0,0.12,0.14), Vector3(0.28,0.14,0.035), SKIN_LIGHT),
		_box(Vector3(0,0.18,-0.13), Vector3(0.34,0.20,0.045), CAP_DARK),
		_box(Vector3(-0.175,0.13,0), Vector3(0.04,0.085,0.09), SKIN_DARK),
		_box(Vector3(0.175,0.13,0), Vector3(0.04,0.085,0.09), SKIN_DARK),
		_box(Vector3(-0.078,0.165,0.163), Vector3(0.035,0.035,0.012), Color("#30332d")),
		_box(Vector3(0.078,0.165,0.163), Vector3(0.035,0.035,0.012), Color("#30332d")),
		_box(Vector3(0,0.12,0.18), Vector3(0.048,0.058,0.035), SKIN),
		_box(Vector3(0,0.072,0.165), Vector3(0.078,0.012,0.012), SKIN_DARK),
		_box(Vector3(0,0.28,0), Vector3(0.37,0.115,0.32), CAP),
		_box(Vector3(0,0.346,-0.015), Vector3(0.31,0.035,0.27), CAP),
		_box(Vector3(0,0.237,0.09), Vector3(0.375,0.035,0.39), CAP_DARK),
		_box(Vector3(0,0.29,0.168), Vector3(0.085,0.05,0.015), Color("#d4b47d"))])
	for side: float in [-1.0, 1.0]:
		var thigh := _joint(pelvis, "Hip", Vector3(side*0.079,0,0))
		thighs.append(thigh)
		_part(thigh,"Thigh",[
			_box(Vector3(0,-0.12,0),Vector3(0.135,0.25,0.165),PANTS),
			_box(Vector3(0,-0.23,0),Vector3(0.115,0.115,0.125),PANTS_DARK),
			_box(Vector3(side*0.069,-0.11,0),Vector3(0.018,0.12,0.12),PANTS_DARK)])
		var shin := _joint(thigh,"Knee",Vector3(0,-0.24,0))
		shins.append(shin)
		_part(shin,"Shin",[
			_box(Vector3(0,-0.105,0),Vector3(0.12,0.22,0.14),PANTS_DARK),
			_box(Vector3(0,0,0),Vector3(0.109,0.10,0.119),PANTS_DARK),
			_box(Vector3(0,-0.025,0.073),Vector3(0.10,0.075,0.024),PANTS),
			_box(Vector3(0,-0.17,0),Vector3(0.13,0.09,0.15),BOOT)])
		var foot := _joint(shin,"Ankle",Vector3(0,-0.22,0))
		feet.append(foot)
		_part(foot,"Boot",[
			_box(Vector3(0,-0.023,0.045),Vector3(0.14,0.09,0.23),BOOT),
			_box(Vector3(0,-0.06,0.045),Vector3(0.15,0.025,0.24),Color("#262b28")),
			_box(Vector3(0,0.018,0.057),Vector3(0.075,0.02,0.095),STRAP)])
		var shoulder := _joint(torso,"Shoulder",Vector3(side*0.205,0.315,0))
		shoulders.append(shoulder)
		_part(shoulder,"Sleeve",[
			_box(Vector3(0,-0.09,0),Vector3(0.125,0.19,0.155),JACKET),
			_box(Vector3(0,-0.17,0),Vector3(0.105,0.105,0.12),JACKET_DARK),
			_box(Vector3(0,-0.035,0),Vector3(0.14,0.075,0.16),JACKET_LIGHT)])
		var forearm := _joint(shoulder,"Elbow",Vector3(0,-0.18,0))
		forearms.append(forearm)
		_part(forearm,"Forearm",[
			_box(Vector3(0,-0.07,0),Vector3(0.108,0.15,0.13),JACKET_DARK),
			_box(Vector3(0,0,0),Vector3(0.10,0.10,0.115),JACKET_DARK),
			_box(Vector3(0,-0.145,0),Vector3(0.113,0.035,0.135),JACKET_LIGHT)])
		var hand := _joint(forearm,"Wrist",Vector3(0,-0.16,0))
		hands.append(hand)
		_part(hand,"Glove",[
			_box(Vector3(0,-0.034,0),Vector3(0.095,0.085,0.105),SKIN),
			_box(Vector3(-side*0.043,-0.015,0.018),Vector3(0.028,0.05,0.055),SKIN_DARK)])
	crowbar = _joint(hands[1],"Crowbar",Vector3(0,-0.04,0.05))
	_part(crowbar,"Steel",[
		_box(Vector3(0,-0.05,0.16),Vector3(0.025,0.027,0.44),METAL),
		_box(Vector3(0,-0.015,0.38),Vector3(0.025,0.09,0.027),METAL),
		_box(Vector3(0,0.02,0.36),Vector3(0.028,0.026,0.06),METAL),
		_box(Vector3(0,-0.05,0.01),Vector3(0.035,0.035,0.14),CAP_DARK)])
	crowbar.visible = false

func _joint(parent: Node3D, label: String, at: Vector3) -> Node3D:
	var result := Node3D.new()
	result.name = label
	result.position = at
	parent.add_child(result, true)
	return result

func _box(at: Vector3, size: Vector3, tint: Color) -> Array:
	return [at, size, tint]

func _part(parent: Node3D, label: String, boxes: Array) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for spec: Array in boxes:
		var center: Vector3 = spec[0]
		var size: Vector3 = spec[1]
		var tint: Color = spec[2]
		var box := BoxMesh.new()
		box.size = size
		var arrays := box.get_mesh_arrays()
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for index: int in indices:
			st.set_normal(normals[index])
			st.set_color(tint)
			st.add_vertex(verts[index] + center)
	var mesh := st.commit()
	var instance := MeshInstance3D.new()
	instance.name = label
	instance.mesh = mesh
	instance.material_override = material
	parent.add_child(instance)

func _process(delta: float) -> void:
	if not is_instance_valid(actor) or not is_instance_valid(actor.sprite):
		return
	var sprite: AnimatedSprite3D = actor.sprite
	var clip := str(sprite.animation)
	var state := clip.trim_suffix("_" + clip.get_slice("_", clip.get_slice_count("_") - 1))
	var count := maxi(sprite.sprite_frames.get_frame_count(clip), 1)
	var phase := (float(sprite.frame) + sprite.frame_progress) / float(count)
	var direction: Vector3 = actor.world_to_walk(actor.facing)
	var yaw := atan2(direction.x,direction.z) if direction.length_squared() > 0.001 else body.rotation.y
	apply_pose(state,phase,yaw,delta,actor.active)
	crowbar.visible = is_instance_valid(actor.weapon) and actor.weapon.visible and actor.active

func apply_pose(state: String, phase: float, yaw: float, delta: float, alive: bool = true) -> void:
	var blend := 1.0 if initial_pose else 1.0 - exp(-maxf(delta,0.0)*16.0)
	initial_pose = false
	var moving := state in ["walk","run","crouch_walk"]
	var running := state == "run"
	var crouched := state in ["crouch_walk","crouch_idle"]
	var t := phase * TAU
	var swing := sin(t) if moving else 0.0
	var lift := cos(t) if moving else 0.0
	var amplitude := 0.88 if running else 0.30 if crouched else 0.58
	var support_height := 0.0
	# Solve pelvis height from the lowest boot after the joint interpolation.
	body.rotation.y = lerp_angle(body.rotation.y,yaw,blend)
	body.rotation.z = lerp_angle(body.rotation.z,-PI*0.5 if not alive else 0.0,blend)
	body.position.y = lerpf(body.position.y,0.19 if not alive else 0.0,blend)
	var lean := 0.32 if crouched else 0.17 if running else 0.06 if moving else 0.0
	var twist := swing * (0.13 if running else 0.08) if moving else 0.0
	if state == "hurt":
		lean = -0.23 * sin(phase*PI)
	if state == "attack":
		twist = sin(phase*TAU)*0.55
		lean = 0.12
	torso.rotation = torso.rotation.lerp(Vector3(lean,twist,0.025*swing),blend)
	head.rotation = head.rotation.lerp(Vector3(-lean*0.55,-twist*0.40,0),blend)
	for i in range(2):
		var side := -1.0 if i == 0 else 1.0
		var gait := swing * side
		var hip := gait * amplitude - (0.85 if crouched else 0.0)
		var knee := maxf(0.0,-gait) * (0.95 if running else 0.60) + (1.55 if crouched else 0.05)
		thighs[i].rotation.x = lerpf(thighs[i].rotation.x,hip,blend)
		shins[i].rotation.x = lerpf(shins[i].rotation.x,knee,blend)
		feet[i].rotation.x = -thighs[i].rotation.x-shins[i].rotation.x
		var reach := 0.24*cos(thighs[i].rotation.x) + 0.22*cos(thighs[i].rotation.x+shins[i].rotation.x) + 0.0725
		support_height = maxf(support_height,reach)
		var arm := -gait * (0.78 if running else 0.37) - (0.27 if crouched else 0.08)
		var elbow := -0.95 if running else -0.65 if crouched else -0.20
		if state == "attack" and i == 1:
			arm = -0.25 - 1.65*sin(phase*PI)
			elbow = -0.8 * (1.0-phase)
		if state == "hurt":
			arm = -0.45*sin(phase*PI)
		shoulders[i].rotation = shoulders[i].rotation.lerp(Vector3(arm,0,side*0.12),blend)
		forearms[i].rotation.x = lerpf(forearms[i].rotation.x,elbow,blend)
	pelvis.position.y = support_height + (0.008*absf(lift) if running else 0.0)
