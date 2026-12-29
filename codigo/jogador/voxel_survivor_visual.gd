extends Node3D
## Native, lit 3D presentation. Gameplay capsule and legacy sprite clock are unchanged.
## Local +Z is forward. Each articulated segment uses shared, textured mesh surfaces.
const CampaignSteps = preload("res://codigo/apresentacao/audio/passos_campanha.gd")
const SPINE_HEIGHT := 0.09
var _landing_track := {}
var _landing_time := 0.0
var actor: CharacterBody3D
var body: Node3D
var pelvis: Node3D
var hip_mesh: Node3D
var torso: Node3D
var head: Node3D
var thighs: Array[Node3D] = []
var shins: Array[Node3D] = []
var feet: Array[Node3D] = []
var shoulders: Array[Node3D] = []
var forearms: Array[Node3D] = []
var hands: Array[Node3D] = []
var crowbar: Node3D
var reload_visual: Node3D
var backpack: Node3D
var motion_initialized := false
var last_actor_position := Vector3.ZERO
var filtered_velocity := Vector3.ZERO
var previous_yaw := 0.0
var inertia_angles := Vector3.ZERO
var inertia_velocity := Vector3.ZERO
var pack_angles := Vector3.ZERO
var pack_velocity := Vector3.ZERO
var pack_offset := Vector3.ZERO
var pack_offset_velocity := Vector3.ZERO
var locomotion_weight := 0.0
static var materials: Dictionary = {}
static var mesh_cache: Dictionary = {}
var initial_pose := true
var idle_turn_active := false
var idle_turn_elapsed := 0.0
var idle_turn_start := 0.0
var idle_turn_angle := 0.0
var idle_turn_foot := 0
var idle_turn_next := -1
var idle_pivot_valid := false
var idle_pivot_world := Vector3.ZERO
var pivot_handoff_index := -1
var pivot_handoff_world := Vector3.ZERO
var pivot_handoff_time := 0.0
const PIVOT_HANDOFF_TIME := 0.12
# Four 45-degree steps must finish within the 30-tick aiming settle
# window used by the live campaign's directional movement validation.
const IDLE_TURN_STEP_TIME := 0.11
const THIGH_LENGTH := 0.24
const SHIN_LENGTH := 0.22
const SOLE_DEPTH := 0.0725
const SOLE_CENTER := 0.045
const CONTACT_RANGE := 0.22
const SOLE_CORNERS := [
	Vector3(-0.075,-SOLE_DEPTH,SOLE_CENTER-0.12),
	Vector3(-0.075,-SOLE_DEPTH,SOLE_CENTER+0.12),
	Vector3(0.075,-SOLE_DEPTH,SOLE_CENTER-0.12),
	Vector3(0.075,-SOLE_DEPTH,SOLE_CENTER+0.12)
]
# Reuse query storage; the actor RID is stable for the lifetime of this rig.
var ground_ray: PhysicsRayQueryParameters3D
var ground_ray_owner: RID
var gait_hips: Array[float] = [0.0,0.0]
var gait_knees: Array[float] = [0.0,0.0]
var ground_offsets: Array[float] = [0.0,0.0]
var ground_normals: Array[Vector3] = [Vector3.UP,Vector3.UP]
# Distance along the facing axis, independent of the reversed sprite clock.
const BACK_STEP := 0.36
var back_distance := 0.0
var foot_anchors: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var anchored: Array[bool] = [false,false]
var stance_released: Array[bool] = [false,false]
var contact_valid: Array[bool] = [false,false]
var contact_targets: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var finish_edge_blocked := false
var finish_foot_offsets: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
const FINISH_FOOT_RETURN_SPEED := 2.4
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
	process_physics_priority = 10
	if materials.is_empty():
		_build_materials()
	body = _joint(self, "Body", Vector3.ZERO)
	pelvis = _joint(body, "Pelvis", Vector3(0, 0.52, 0))
	_part(pelvis, "BeltAndHips", [
		_box(Vector3(0,0.035,0), Vector3(0.285,0.12,0.20), PANTS),
		_box(Vector3(0,0.086,0), Vector3(0.30,0.035,0.21), BAG_DARK),
		_box(Vector3(0,0.086,0.115), Vector3(0.055,0.028,0.025), METAL)])
	hip_mesh = pelvis.get_node("BeltAndHips") as Node3D
	torso = _joint(pelvis, "Spine", Vector3(0,SPINE_HEIGHT,0))
	_part(torso, "Jacket", [
		_box(Vector3(0,0.18,0), Vector3(0.34,0.36,0.225), JACKET),
		_box(Vector3(0,0.32,0), Vector3(0.37,0.10,0.23), JACKET_LIGHT),
		_box(Vector3(0,0.02,0), Vector3(0.31,0.055,0.23), JACKET_DARK),
		_box(Vector3(0,0.17,0.12), Vector3(0.018,0.30,0.018), JACKET_DARK),
		_box(Vector3(-0.085,0.22,0.124), Vector3(0.115,0.095,0.02), JACKET_LIGHT),
		_box(Vector3(0.085,0.22,0.124), Vector3(0.115,0.095,0.02), JACKET_LIGHT),
		_box(Vector3(-0.085,0.272,0.14), Vector3(0.12,0.022,0.024), JACKET_DARK),
		_box(Vector3(0.085,0.272,0.14), Vector3(0.12,0.022,0.024), JACKET_DARK),
		_box(Vector3(-0.075,0.09,0.119), Vector3(0.10,0.048,0.022), JACKET_DARK),
		_box(Vector3(0.075,0.09,0.119), Vector3(0.10,0.048,0.022), JACKET_DARK),
		_box(Vector3(0,0.31,0.135), Vector3(0.025,0.035,0.016), METAL),
		_box(Vector3(-0.068,0.355,0.087), Vector3(0.085,0.055,0.08), JACKET_DARK),
		_box(Vector3(0.068,0.355,0.087), Vector3(0.085,0.055,0.08), JACKET_DARK),
		_box(Vector3(0,0.38,0), Vector3(0.13,0.09,0.14), SKIN_DARK)])
	# Front harness stays on the chest; the pack hangs from its upper attachment.
	_part(torso, "Harness", [
		_box(Vector3(-0.105,0.19,0.143), Vector3(0.032,0.33,0.019), STRAP),
		_box(Vector3(0.105,0.19,0.143), Vector3(0.032,0.33,0.019), STRAP),
		_box(Vector3(-0.105,0.22,0.158), Vector3(0.043,0.055,0.016), METAL),
		_box(Vector3(0.105,0.22,0.158), Vector3(0.043,0.055,0.016), METAL),
		_box(Vector3(-0.105,0.37,-0.012),Vector3(0.032,0.025,0.24),STRAP),
		_box(Vector3(0.105,0.37,-0.012),Vector3(0.032,0.025,0.24),STRAP)])
	backpack = _joint(torso,"PackPivot",Vector3(0,0.35,-0.10))
	_part(backpack, "Backpack", [
		_box(Vector3(0,-0.155,-0.065), Vector3(0.29,0.34,0.16), BAG),
		_box(Vector3(0,-0.07,-0.154), Vector3(0.25,0.12,0.035), BAG_DARK),
		_box(Vector3(0,-0.245,-0.157), Vector3(0.23,0.10,0.045), BAG_DARK),
		_box(Vector3(-0.085,-0.18,-0.185), Vector3(0.024,0.23,0.012), STRAP),
		_box(Vector3(0.085,-0.18,-0.185), Vector3(0.024,0.23,0.012), STRAP),
		_box(Vector3(-0.152,-0.235,-0.065), Vector3(0.04,0.15,0.13), BAG_DARK),
		_box(Vector3(0.152,-0.235,-0.065), Vector3(0.04,0.15,0.13), BAG_DARK),
		_box(Vector3(0,0.04,-0.06), Vector3(0.12,0.045,0.075), BAG_DARK)])
	head = _joint(torso, "Neck", Vector3(0,0.40,0))
	head.scale = Vector3(0.92,0.94,0.94)
	_part(head, "FaceAndCap", [
		_box(Vector3(0,0.15,0), Vector3(0.335,0.28,0.29), SKIN, "skin", 0.034),
		_box(Vector3(0,0.065,0.04), Vector3(0.285,0.10,0.23), SKIN_DARK),
		_box(Vector3(-0.087,0.12,0.132), Vector3(0.106,0.098,0.040), SKIN_LIGHT),
		_box(Vector3(0.087,0.12,0.132), Vector3(0.106,0.098,0.040), SKIN_LIGHT),
		_box(Vector3(0,0.18,-0.13), Vector3(0.34,0.20,0.045), CAP_DARK),
		_box(Vector3(-0.175,0.13,0), Vector3(0.04,0.085,0.09), SKIN_DARK),
		_box(Vector3(0.175,0.13,0), Vector3(0.04,0.085,0.09), SKIN_DARK),
		_box(Vector3(-0.078,0.165,0.163), Vector3(0.035,0.035,0.012), Color("#30332d")),
		_box(Vector3(0.078,0.165,0.163), Vector3(0.035,0.035,0.012), Color("#30332d")),
		_box(Vector3(-0.078,0.193,0.148), Vector3(0.063,0.016,0.027), CAP_DARK),
		_box(Vector3(0.078,0.193,0.148), Vector3(0.063,0.016,0.027), CAP_DARK),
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
			_box(Vector3(0,0.018,0.057),Vector3(0.075,0.02,0.095),BOOT),
			_box(Vector3(0,0.031,0.028),Vector3(0.070,0.009,0.012),STRAP),
			_box(Vector3(0,0.031,0.056),Vector3(0.070,0.009,0.012),STRAP),
			_box(Vector3(0,0.031,0.084),Vector3(0.070,0.009,0.012),STRAP)])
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
			_box(Vector3(-side*0.043,-0.015,0.018),Vector3(0.028,0.05,0.055),SKIN_DARK),
			_box(Vector3(0,-0.035,0.053),Vector3(0.070,0.012,0.009),SKIN_DARK)])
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

func _box(at: Vector3, size: Vector3, tint: Color, finish: String = "", bevel: float = -1.0) -> Array:
	return [at, size, tint, finish, bevel]

func _build_materials() -> void:
	# Subtle neutral textures multiply the existing palette. Generate once, with
	# mipmaps so the isometric camera does not shimmer on the fine fabric pattern.
	for finish: String in ["cloth", "leather", "skin", "metal"]:
		var mat := StandardMaterial3D.new()
		mat.resource_name = finish
		mat.vertex_color_use_as_albedo = true
		mat.roughness = {"cloth":0.93,"leather":0.72,"skin":0.81,"metal":0.38}[finish]
		mat.metallic = 0.78 if finish == "metal" else 0.0
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var tex := Image.create(64,64,false,Image.FORMAT_RGB8)
		for y in range(64):
			for x in range(64):
				var noise := float(posmod(x*37+y*73+x*y*17,29))/28.0
				var v := 0.98
				match finish:
					"cloth": v = 0.91 + 0.04*noise + 0.045*float((x+y)%2)
					"leather": v = 0.92 + 0.07*noise
					"skin": v = 0.96 + 0.035*noise
					"metal": v = 0.90 + 0.06*float(y%4)/3.0 + 0.025*noise
				tex.set_pixel(x,y,Color(v,v,v))
		tex.generate_mipmaps()
		mat.albedo_texture = ImageTexture.create_from_image(tex)
		materials[finish] = mat

func _finish(tint: Color) -> String:
	if tint == METAL:
		return "metal"
	if tint in [SKIN,SKIN_LIGHT,SKIN_DARK]:
		return "skin"
	if tint in [BOOT,STRAP,CAP_DARK,BAG_DARK,Color("#262b28")]:
		return "leather"
	return "cloth"

func _part(parent: Node3D, label: String, boxes: Array) -> void:
	var instance := MeshInstance3D.new()
	instance.name = label
	instance.mesh = _mesh_for_boxes(boxes)
	parent.add_child(instance)

func _mesh_for_boxes(boxes: Array) -> ArrayMesh:
	# Identical parts across avatars share geometry and materials.
	var key := str(boxes)
	var mesh: ArrayMesh = mesh_cache.get(key)
	if mesh == null:
		var surfaces: Dictionary = {}
		for spec: Array in boxes:
			var tint: Color = spec[2]
			var finish: String = spec[3] if not str(spec[3]).is_empty() else _finish(tint)
			if not surfaces.has(finish):
				var st := SurfaceTool.new()
				st.begin(Mesh.PRIMITIVE_TRIANGLES)
				surfaces[finish] = st
			_chamfer_box(surfaces[finish],spec)
		mesh = ArrayMesh.new()
		for finish: String in surfaces:
			var st: SurfaceTool = surfaces[finish]
			st.index()
			st.commit(mesh)
			mesh.surface_set_material(mesh.get_surface_count()-1,materials[finish])
		mesh_cache[key] = mesh
	return mesh

func _face(st: SurfaceTool, points: Array[Vector3], normal: Vector3, tint: Color) -> void:
	var n := normal.normalized()
	# Godot front faces use clockwise winding. Keep all faces outward-facing.
	if (points[1]-points[0]).cross(points[2]-points[0]).dot(n) > 0.0:
		points.reverse()
	for i in range(1,points.size()-1):
		for p: Vector3 in [points[0],points[i],points[i+1]]:
			var uv := Vector2(p.x,p.y)
			if absf(n.y) >= maxf(absf(n.x),absf(n.z)):
				uv = Vector2(p.x,p.z)
			elif absf(n.x) > absf(n.z):
				uv = Vector2(p.z,p.y)
			st.set_uv(uv*6.0)
			st.set_normal(n)
			# Authored hex colors are sRGB; vertex colors and glTF COLOR_0 are linear.
			st.set_color(tint.srgb_to_linear())
			st.add_vertex(p)

func _chamfer_box(st: SurfaceTool, spec: Array) -> void:
	var center: Vector3 = spec[0]
	var half: Vector3 = spec[1]*0.5
	var tint: Color = spec[2]
	var requested: float = spec[4]
	var small := minf(half.x,minf(half.y,half.z))
	var bevel := minf(small*0.48,requested if requested >= 0.0 else minf(0.018,small*0.22))
	var inner := half-Vector3.ONE*bevel
	# Six planar faces, twelve bevel strips and eight corner facets.
	for axis in range(3):
		var u := (axis+1)%3
		var v := (axis+2)%3
		for sign_value: float in [-1.0,1.0]:
			var n := Vector3.ZERO
			n[axis] = sign_value
			var points: Array[Vector3] = []
			for uv: Vector2 in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
				var p := Vector3.ZERO
				p[axis] = half[axis]*sign_value
				p[u] = inner[u]*uv.x
				p[v] = inner[v]*uv.y
				points.append(center+p)
			_face(st,points,n,tint)
	# A zero bevel is a true twelve-triangle box, not a box plus
	# degenerate bevel strips and corner facets.
	if bevel<=0.0:
		return
	for a in range(3):
		var b := (a+1)%3
		var c := (a+2)%3
		for sa: float in [-1.0,1.0]:
			for sb: float in [-1.0,1.0]:
				var n := Vector3.ZERO
				n[a] = sa
				n[b] = sb
				var points: Array[Vector3] = []
				for edge: Vector2 in [Vector2(0,-1),Vector2(1,-1),Vector2(1,1),Vector2(0,1)]:
					var p := Vector3.ZERO
					p[a] = (half[a] if edge.x == 0.0 else inner[a])*sa
					p[b] = (inner[b] if edge.x == 0.0 else half[b])*sb
					p[c] = inner[c]*edge.y
					points.append(center+p)
				_face(st,points,n,tint)
	for sx: float in [-1.0,1.0]:
		for sy: float in [-1.0,1.0]:
			for sz: float in [-1.0,1.0]:
				var signs := Vector3(sx,sy,sz)
				var points: Array[Vector3] = []
				for axis in range(3):
					var p := inner*signs
					p[axis] = half[axis]*signs[axis]
					points.append(center+p)
				_face(st,points,signs,tint)

func _physics_process(delta: float) -> void:
	if not is_instance_valid(actor) or not is_instance_valid(actor.sprite):
		return
	var sprite: AnimatedSprite3D = actor.sprite
	var clip := str(sprite.animation)
	var state := clip.trim_suffix("_" + clip.get_slice("_", clip.get_slice_count("_") - 1))
	var count := maxi(sprite.sprite_frames.get_frame_count(clip), 1)
	var phase := (float(sprite.frame) + sprite.frame_progress) / float(count)
	var direction: Vector3 = actor.world_to_walk(actor.facing)
	var yaw := atan2(direction.x,direction.z) if direction.length_squared() > 0.001 else body.rotation.y
	if state == "attack" and actor.has_method("voxel_attack_phase"):
		phase = actor.voxel_attack_phase(phase)
	if actor.active and state!="hurt" and actor.has_method("voxel_dodge_pose"):
		var dodge: Vector4 = actor.voxel_dodge_pose()
		if dodge.w>0.0:
			state = "dodge"
			phase = 1.0-dodge.w
	if state=="hurt" and actor.has_method("voxel_hurt_phase"):
		phase = actor.voxel_hurt_phase(phase)
	var motion_delta := Vector3.ZERO
	if motion_initialized:
		motion_delta = actor.global_position-last_actor_position
	last_actor_position = actor.global_position
	if not actor.active or motion_delta.length() > 0.75 or not motion_initialized:
		reset_secondary_motion()
		reset_terrain_contact()
		previous_yaw = yaw
		motion_initialized = actor.active
	else:
		var velocity_sample := motion_delta/maxf(delta,0.0001)
		_update_secondary_motion(velocity_sample,yaw,state,phase,delta)
	_update_landing(state,delta)
	apply_pose(state,phase,yaw,delta,actor.active)
	if actor.active and actor.is_on_floor():
		if state=="walk" and sprite.speed_scale<0.0 and pivot_handoff_time<=0.0:
			back_distance += maxf(0.0,-motion_delta.dot(body.global_basis.z.normalized()))
		elif back_distance>0.0:
			anchored.fill(false)
			stance_released.fill(false)
			back_distance = 0.0
		_apply_terrain_contact(delta,state,true,phase)
	else:
		reset_terrain_contact()
	# The old sprite hid the separate rod while attacking. The articulated
	# weapon must instead remain in the hand during a real equipped melee swing.
	var reloading := false
	if actor.active and actor.has_method("voxel_context_action_pose"):
		var action: Vector2 = actor.voxel_context_action_pose()
		reloading = action.x==1.0
		if action.x==2.0 and actor.has_method("voxel_finish_visual_anchor"):
			var anchor: Node3D = actor.voxel_finish_visual_anchor()
			if is_instance_valid(anchor):
				_aim_finish_visual(anchor.to_global(Vector3(0,0.18,0)),action.y)
	if reloading and not is_instance_valid(reload_visual):
		# Generic voxel sidearm silhouette, attached only during reload.
		reload_visual = _joint(hands[1],"ReloadSidearm",Vector3(0,-0.045,0.045))
		_part(reload_visual,"SidearmSilhouette",[
			_box(Vector3(0,-0.085,0.015),Vector3(0.052,0.19,0.052),Color("#505655")),
			_box(Vector3(0,-0.025,-0.025),Vector3(0.058,0.065,0.10),Color("#343632"))])
	if is_instance_valid(reload_visual):
		reload_visual.visible = reloading
	crowbar.visible = not reloading and actor.active and actor.has_method("voxel_melee_equipped") and actor.voxel_melee_equipped()

func apply_pose(state: String, phase: float, yaw: float, delta: float, alive: bool = true) -> void:
	var snap_pose := initial_pose
	var blend := 1.0 if snap_pose else 1.0 - exp(-maxf(delta,0.0)*16.0)
	initial_pose = false
	var moving := state in ["walk","run","crouch_walk"]
	var running := state == "run"
	var crouch_weight := 1.0 if state in ["crouch_walk","crouch_idle"] else 0.0
	if alive and state in ["idle","walk","run","crouch_idle","crouch_walk"] and is_instance_valid(actor) and actor.is_on_floor() and actor.has_method("voxel_crouch_weight"):
		crouch_weight = actor.voxel_crouch_weight()
	if moving and alive and not snap_pose and is_instance_valid(actor) and actor.is_on_floor():
		if idle_pivot_valid:
			pivot_handoff_index = 1-idle_turn_foot
			pivot_handoff_world = idle_pivot_world
			pivot_handoff_time = PIVOT_HANDOFF_TIME
		else:
			pivot_handoff_time = maxf(0.0,pivot_handoff_time-maxf(delta,0.0))
			if pivot_handoff_time<=0.0:
				pivot_handoff_index = -1
	else:
		pivot_handoff_index = -1
		pivot_handoff_time = 0.0
	var t := phase * TAU
	# Blend upper-body gait continuously across starts, stops and gait changes.
	var swing := sin(t) if moving else 0.0
	var upper_swing := (swing*locomotion_weight if motion_initialized else swing) if alive else 0.0
	var lift := cos(t) if moving else 0.0
	var amplitude := lerpf(0.88 if running else 0.58,0.30,crouch_weight)
	# Match the pose excursion to measured motion, not just the selected clip.
	var stride_weight := 1.0
	if moving and motion_initialized:
		var reference := lerpf(5.94 if running else 3.6,1.8,crouch_weight)
		stride_weight = sqrt(clampf(filtered_velocity.length()/reference,0.0,1.0))
	var support_height := 0.0
	# On a large locomotion turn, shorten the stride while the visual body
	# catches up with gameplay facing. Never rotate the collision capsule.
	if moving and alive and not snap_pose:
		var yaw_error := wrapf(yaw-body.rotation.y,-PI,PI)
		stride_weight *= lerpf(1.0,0.25,smoothstep(deg_to_rad(20.0),deg_to_rad(110.0),absf(yaw_error)))
		var max_step := 22.0*maxf(delta,0.0)
		body.rotation.y += clampf(yaw_error*blend,-max_step,max_step)
	elif alive and not snap_pose and state in ["idle","crouch_idle"] and (not is_instance_valid(actor) or actor.is_on_floor()):
		_update_idle_turn(yaw,delta,blend)
	else:
		body.rotation.y = lerp_angle(body.rotation.y,yaw,blend)
	if moving or snap_pose or not alive or state not in ["idle","crouch_idle"] or (is_instance_valid(actor) and not actor.is_on_floor()):
		_clear_idle_turn()
	# Solve pelvis height from the lowest boot after the joint interpolation.
	body.rotation.z = lerp_angle(body.rotation.z,-PI*0.5 if not alive else 0.0,blend)
	body.position.y = lerpf(body.position.y,0.19 if not alive else 0.0,blend)
	var lean := lerpf(0.17 if running else 0.06 if moving else 0.0,0.32,crouch_weight)
	var dodge_load := 0.0
	var dodge_local := Vector3.ZERO
	if state=="dodge" and alive and is_instance_valid(actor) and actor.has_method("voxel_dodge_pose"):
		var dodge: Vector4 = actor.voxel_dodge_pose()
		dodge_local = Vector3(dodge.x,0.0,dodge.z).rotated(Vector3.UP,-yaw)
		dodge_load = smoothstep(0.0,0.18,phase)*(1.0-smoothstep(0.60,1.0,phase))
		lean = dodge_local.z*0.38*dodge_load
	var hurt_load := 0.0
	if state=="hurt" and alive and is_instance_valid(actor) and actor.has_method("voxel_hurt_phase"):
		var damage_phase: float = actor.voxel_hurt_phase(-1.0)
		if damage_phase>=0.0:
			hurt_load = smoothstep(0.0,0.14,damage_phase)*(1.0-smoothstep(0.32,1.0,damage_phase))
	# Rotate the visible belt opposite the shoulder girdle. The actual pelvis
	# joint remains in the sagittal IK plane so planted feet are not displaced.
	var hip_twist := upper_swing*lerpf(0.09 if running else 0.06,0.035,crouch_weight) if moving else 0.0
	if is_instance_valid(hip_mesh):
		hip_mesh.rotation.y = lerpf(hip_mesh.rotation.y,hip_twist,blend)
	var twist := -upper_swing*lerpf(0.15 if running else 0.10,0.055,crouch_weight) if moving else 0.0
	if state == "idle" or state == "crouch_idle":
		lean += sin(t)*0.012
		twist += sin(t+0.9)*0.012
	if state == "hurt":
		lean = -0.23 * sin(phase*PI)
		if hurt_load>0.0:
			lean = -0.48*hurt_load
	if state == "attack":
		twist = lerpf(-0.52,0.65,smoothstep(0.30,0.65,phase))*(1.0-smoothstep(0.70,1.0,phase))
		lean = 0.10 + 0.13*sin(phase*PI)
	var strike_kind := ""
	if state=="attack" and alive and is_instance_valid(actor) and actor.has_method("voxel_melee_pose_kind"):
		strike_kind = actor.voxel_melee_pose_kind()
	var strike := strike_kind in ["charge","normal","heavy","counter"]
	var action := Vector2.ZERO
	if alive and state not in ["hurt","dodge"] and is_instance_valid(actor) and actor.has_method("voxel_context_action_pose"):
		action = actor.voxel_context_action_pose()
	var finish_reach := 1.0
	if action.x==2.0 and actor.has_method("voxel_finish_visual_distance"):
		# Use stable actor spacing for posture; the fallen torso may extend
		# beyond its capsule and remains the separate visual aim reference.
		finish_reach = smoothstep(0.48,0.80,actor.voxel_finish_visual_distance())
	var action_load := sin(PI*action.y) if action.x>0.0 else 0.0
	var upper_blend := maxf(blend,1.0-exp(-maxf(delta,0.0)*50.0)) if strike or dodge_load>0.0 or hurt_load>0.0 or action.x>0.0 else blend
	var strike_pose := Vector4.ZERO
	if strike:
		strike_pose = _survivor_melee_pose(strike_kind,phase)
		lean = strike_pose.z
		twist = strike_pose.w
	if action.x==1.0:
		lean += 0.10*action_load
		twist = -0.18*action_load
	elif action.x==2.0:
		# Lower the shoulder through a supported forward bend instead of
		# translating the character or stretching the arm.
		lean = 0.18+lerpf(0.40,0.78,finish_reach)*smoothstep(0.62,0.92,action.y)
		twist = -0.28*(1.0-smoothstep(0.62,0.90,action.y))
	var clearance := Vector3.ZERO
	if alive and action.x==0.0 and state in ["idle","crouch_idle","hurt"] and actor.has_method("voxel_finish_upper_clearance"):
		clearance = body.global_basis.inverse()*actor.voxel_finish_upper_clearance()
	# Both rigs yield around the same recovery event, keeping leg IK independent.
	lean += 0.60*clearance.z
	var uphill := 0.0
	if clearance.length_squared()>0.000001 and actor.has_method("voxel_finish_uphill_weight"):
		uphill = actor.voxel_finish_uphill_weight()
	var clearance_mix := 0.0
	var clearance_side := 0.0
	if clearance.length_squared()>0.000001 and actor.has_method("voxel_finish_arm_clearance_mix"):
		clearance_mix = actor.voxel_finish_arm_clearance_mix()
		if clearance_mix>0.0 and actor.has_method("voxel_finish_arm_clearance_side"):
			clearance_side = actor.voxel_finish_arm_clearance_side()
	lean += 0.30*clearance.z*uphill
	var inertial := inertia_angles if state not in ["attack","hurt"] and alive else Vector3.ZERO
	torso.rotation = torso.rotation.lerp(Vector3(lean,twist,0.025*upper_swing-dodge_local.x*0.38*dodge_load-(0.60+0.30*uphill)*clearance.x)+inertial,upper_blend)
	var head_yaw_compensation := 0.70 if moving else 0.40
	# Preserve head clearance when the target pose is sampled in this tick.
	var head_clearance := Vector3(clearance.z,0,-clearance.x)*0.16*clearance_mix
	head.rotation = head.rotation.lerp(Vector3(-lean*0.55,-twist*head_yaw_compensation,0)-inertial*0.55+head_clearance,blend)
	backpack.rotation = pack_angles
	backpack.position = Vector3(0,0.35,-0.10)+pack_offset
	for i in range(2):
		var side := -1.0 if i == 0 else 1.0
		var gait := swing * side * stride_weight
		var hip := gait * amplitude - 0.85*crouch_weight
		var knee := maxf(0.0,-gait) * (0.95 if running else 0.60) + lerpf(0.05,1.55,crouch_weight)
		if action.x==2.0:
			var bend := smoothstep(0.10,0.45,action.y)
			var finish_load := smoothstep(0.55,0.92,action.y)
			var depth := lerpf(0.10,0.40,finish_reach)
			hip -= 0.40*bend+depth*finish_load
			knee += 0.82*bend+2.0*depth*finish_load
		if dodge_load>0.0:
			# Split the stance into a leading and trailing leg. For side steps,
			# select the leg on the direction of travel; for sagittal steps,
			# retain a small, readable fore-aft stagger.
			var lead_side := signf(dodge_local.x) if absf(dodge_local.x)>0.2 else signf(dodge_local.z)
			var lead := side*lead_side
			var stagger := 0.12*lead*dodge_load
			hip -= dodge_load*0.58+stagger
			knee += dodge_load*1.20+stagger*2.0
		if idle_turn_active and i==idle_turn_foot:
			var step_lift := sin(PI*clampf(idle_turn_elapsed/IDLE_TURN_STEP_TIME,0.0,1.0))
			hip -= step_lift*lerpf(0.18,0.08,crouch_weight)
			knee += step_lift*lerpf(0.65,0.28,crouch_weight)
		# Keep the authored gait separate from the terrain solution so IK never
		# feeds its previous correction back into the next animation sample.
		var leg_blend := maxf(blend,1.0-exp(-maxf(delta,0.0)*30.0)) if idle_turn_active or dodge_load>0.0 else blend
		gait_hips[i] = lerpf(gait_hips[i],hip,leg_blend)
		gait_knees[i] = lerpf(gait_knees[i],knee,leg_blend)
		thighs[i].rotation = Vector3(gait_hips[i],0,0)
		shins[i].rotation = Vector3(gait_knees[i],0,0)
		feet[i].rotation = Vector3(-gait_hips[i]-gait_knees[i],0,0)
		var reach := THIGH_LENGTH*cos(gait_hips[i]) + SHIN_LENGTH*cos(gait_hips[i]+gait_knees[i]) + SOLE_DEPTH
		support_height = maxf(support_height,reach)
		var arm_pose := _survivor_arm_pose(state,phase,i,alive,crouch_weight)
		var arm := arm_pose.x
		var elbow := arm_pose.y
		if state == "attack" and i == 1:
			arm = lerpf(0.35,-1.45,smoothstep(0.18,0.52,phase))
			arm = lerpf(arm,-0.08,smoothstep(0.65,1.0,phase))
			elbow = lerpf(-1.05,-0.15,smoothstep(0.25,0.60,phase))
		if strike:
			if i==1:
				arm = strike_pose.x
				elbow = strike_pose.y
			else:
				# Counterbalance the loaded weapon side without changing its grip.
				var brace := 1.0 if strike_kind=="charge" else (1.0-smoothstep(0.55,1.0,phase))
				arm -= brace*(0.38 if strike_kind in ["charge","heavy"] else 0.18)
				elbow -= brace*0.30
		if dodge_load>0.0:
			arm -= 0.44*dodge_load
			elbow -= 0.65*dodge_load
		if state == "hurt":
			arm = -0.45*sin(phase*PI)
			if hurt_load>0.0:
				arm = -0.68*hurt_load
				elbow -= 0.52*hurt_load
		var arm_roll := side*0.12
		var arm_yaw := 0.0
		if action.x==1.0:
			if i==1:
				arm_yaw = -0.65
			var insert := smoothstep(0.20,0.48,action.y)*(1.0-smoothstep(0.62,0.88,action.y))
			arm = -0.70 if i==1 else -0.55-0.38*insert
			# Tuck the held object into the reachable workspace of both hands.
			elbow = -1.82 if i==1 else -0.70-0.40*insert
			arm_roll = -side*(0.56 if i==1 else 0.50*insert+0.12)
		elif action.x==2.0:
			var drop := smoothstep(0.66,0.94,action.y)
			arm = lerpf(-2.05,-0.38,drop) if i==1 else -0.58
			elbow = lerpf(-0.85,-0.16,drop) if i==1 else -0.52
		var clearance_weight := clearance.length()
		if clearance_weight>0.0:
			arm += lerpf(0.70,0.80,clearance_mix)*clearance_weight
			arm_roll -= side*lerpf(0.10,0.20,clearance_mix)*clearance_weight
			arm_yaw -= side*0.30*(1.0-clearance_mix)*clearance_weight
			elbow = minf(0.0,elbow+lerpf(0.15,-0.40,clearance_mix)*clearance_weight)
			if uphill>0.0:
				arm += 1.2*uphill*clearance_weight
				elbow = clampf(elbow+0.5*uphill*clearance_weight,-1.8,0.0)
				arm_roll -= side*0.15*uphill*clearance_weight
			# Clear the near hand from the initial lateral head sweep.
			if side==clearance_side:
				var close_weight := clearance_weight*clearance_mix
				arm += 0.50*close_weight
				elbow = clampf(elbow+0.50*close_weight,-1.8,0.0)
		shoulders[i].rotation = shoulders[i].rotation.lerp(Vector3(arm,arm_yaw,arm_roll),upper_blend)
		forearms[i].rotation.x = lerpf(forearms[i].rotation.x,elbow,upper_blend)
		# The contextual arm solve can rotate all three axes. The authored
		# elbow remains sagittal when no auxiliary hand contact is requested.
		forearms[i].rotation.y = lerpf(forearms[i].rotation.y,0.0,upper_blend)
		forearms[i].rotation.z = lerpf(forearms[i].rotation.z,0.0,upper_blend)
		hands[i].quaternion = hands[i].quaternion.slerp(Quaternion.IDENTITY,upper_blend)
	if action.x==1.0:
		var grip_weight := smoothstep(0.20,0.45,action.y)*(1.0-smoothstep(0.65,0.88,action.y))
		if grip_weight>0.0:
			_solve_reload_support(grip_weight)
	pelvis.position.y = support_height + (0.008*absf(lift) if running else 0.0)
	# A small upper-body shift follows the supporting leg; never moves the capsule.
	var weight_shift := 0.018*upper_swing if moving else 0.0
	if idle_turn_active:
		weight_shift += (0.018 if idle_turn_foot==0 else -0.018)*sin(PI*clampf(idle_turn_elapsed/IDLE_TURN_STEP_TIME,0.0,1.0))
	weight_shift += dodge_local.x*0.024*dodge_load
	weight_shift -= inertial.z*0.12
	torso.position.x = lerpf(torso.position.x,weight_shift,blend)

func _aim_finish_visual(target: Vector3,phase: float) -> void:
	# Presentation only: orient the existing articulated chain toward the
	# visible target, without moving the actor or extending any segment.
	var weight := smoothstep(0.66,0.92,phase)
	if weight<=0.0:
		return
	var shoulder := shoulders[1]
	var hand := hands[1]
	hand.quaternion = hand.quaternion.slerp(Quaternion(Vector3.RIGHT,deg_to_rad(55.0)),weight)
	var start := shoulder.position
	var tip := torso.to_local(crowbar.to_global(Vector3(0,0.02,0.38)))-start
	var desired := torso.to_local(target)-start
	if tip.length_squared()<0.000001 or desired.length_squared()<0.000001:
		return
	var correction := Quaternion(tip.normalized(),desired.normalized())
	shoulder.quaternion = Quaternion.IDENTITY.slerp(correction,weight)*shoulder.quaternion

func _solve_reload_support(weight: float) -> void:
	# Solve in torso space; the weapon hand is the reference, never moved.
	# Keep the auxiliary glove outside the held object's box bounds.
	# Solve for the actual wrist, allowing its palm to align with the surface.
	var upper_length := 0.18
	var lower_length := 0.16
	var shoulder := shoulders[0]
	var elbow := forearms[0]
	var start := shoulder.position
	# Withdraw along the surface normal before releasing the orientation.
	# The additional clearance protects the glove during the blend.
	var clearance := 0.12*sin(PI*weight)
	var palm := torso.to_local(hands[1].to_global(Vector3(-0.088-clearance,-0.15,0.06)))
	var hand_x := (torso.global_basis.inverse()*hands[1].global_basis.x).normalized()
	var hand_y := start-palm
	hand_y = (hand_y-hand_x*hand_y.dot(hand_x)).normalized()
	if hand_y.length_squared()<0.001:
		return
	var desired_hand := Basis(hand_x,hand_y,hand_x.cross(hand_y)).orthonormalized()
	var target := palm+desired_hand.y*0.034
	var offset := target-start
	if offset.length_squared()<0.000001:
		return
	var axis := offset.normalized()
	var reach := clampf(offset.length(),absf(upper_length-lower_length)+0.002,upper_length+lower_length-0.002)
	var pole := Vector3(-1.0,-0.45,-0.15)
	pole = (pole-axis*pole.dot(axis)).normalized()
	if pole.length_squared()<0.001:
		pole = (Vector3.DOWN-axis*Vector3.DOWN.dot(axis)).normalized()
	if pole.length_squared()<0.001:
		return
	var along := (upper_length*upper_length+reach*reach-lower_length*lower_length)/(2.0*reach)
	var bend := sqrt(maxf(0.0,upper_length*upper_length-along*along))
	var upper_dir := (axis*along+pole*bend).normalized()
	var lower_dir := (axis*reach-upper_dir*upper_length).normalized()
	var normal := lower_dir.cross(upper_dir).normalized()
	if normal.length_squared()<0.001:
		return
	var upper_y := -upper_dir
	var lower_y := -lower_dir
	var upper_basis := Basis(normal,upper_y,normal.cross(upper_y)).orthonormalized()
	var lower_basis := Basis(normal,lower_y,normal.cross(lower_y)).orthonormalized()
	var local_elbow := upper_basis.transposed()*lower_basis
	shoulder.quaternion = shoulder.quaternion.slerp(upper_basis.get_rotation_quaternion(),weight)
	elbow.quaternion = elbow.quaternion.slerp(local_elbow.get_rotation_quaternion(),weight)
	var wrist_basis := lower_basis.transposed()*desired_hand
	hands[0].quaternion = hands[0].quaternion.slerp(wrist_basis.get_rotation_quaternion(),weight)

func _survivor_melee_pose(kind: String,phase: float) -> Vector4:
	# x: weapon shoulder, y: elbow, z: trunk pitch, w: trunk yaw.
	# Combat resolves at 0.20 s remaining of 0.38 s (phase 0.474).
	# Complete the extension just before that event to allow interpolation.
	var heavy := kind in ["charge","heavy"]
	var load := Vector4(0.86,-1.25,-0.08,-0.82) if heavy else Vector4(0.38,-0.95,0.04,-0.42)
	if kind=="charge":
		return load
	var contact := Vector4(-1.76,-0.12,0.36,0.83) if heavy else Vector4(-1.48,-0.18,0.22,0.52)
	if kind=="counter":
		load = Vector4(0.16,-0.82,0.02,-0.28)
		contact = Vector4(-1.68,-0.10,0.30,0.74)
	var release_start := 0.15 if heavy else 0.08
	var stroke := smoothstep(release_start,0.38,phase)
	var recovery := smoothstep(0.52,1.0,phase)
	return load.lerp(contact,stroke).lerp(Vector4(-0.08,-0.20,0.0,0.0),recovery)

func _clear_idle_turn() -> void:
	idle_pivot_valid = false
	idle_turn_active = false
	idle_turn_elapsed = 0.0
	idle_turn_next = -1

func _update_idle_turn(yaw: float,delta: float,blend: float) -> void:
	if not idle_turn_active:
		var error := wrapf(yaw-body.rotation.y,-PI,PI)
		if absf(error)<deg_to_rad(15.0):
			body.rotation.y = lerp_angle(body.rotation.y,yaw,blend)
			idle_turn_next = -1
			idle_pivot_valid = false
			return
		idle_turn_active = true
		idle_turn_elapsed = 0.0
		idle_turn_start = body.rotation.y
		idle_turn_angle = clampf(error,-deg_to_rad(45.0),deg_to_rad(45.0))
		idle_turn_foot = idle_turn_next if idle_turn_next>=0 else (1 if error>0.0 else 0)
		idle_turn_next = 1-idle_turn_foot
		idle_pivot_valid = false
		if is_instance_valid(actor):
			var sole := feet[idle_turn_next].to_global(Vector3(0,-SOLE_DEPTH,SOLE_CENTER))
			var hit := _ground_probe(sole)
			if not hit.is_empty() and absf(float(hit.position.y)-sole.y)<0.025:
				idle_pivot_world = sole
				idle_pivot_valid = true
	idle_turn_elapsed = minf(IDLE_TURN_STEP_TIME,idle_turn_elapsed+maxf(delta,0.0))
	var progress := idle_turn_elapsed/IDLE_TURN_STEP_TIME
	body.rotation.y = idle_turn_start+idle_turn_angle*smoothstep(0.0,1.0,progress)
	if progress>=1.0:
		idle_turn_active = false

func _survivor_arm_pose(state: String,phase: float,index: int,alive: bool,crouch_weight: float) -> Vector2:
	var running := state == "run"
	var moving := state in ["walk","run","crouch_walk"] and alive
	var weight := (locomotion_weight if motion_initialized else 1.0) if moving else 0.0
	var side := -1.0 if index==0 else 1.0
	# A small phase delay models the relaxed arm following the trunk.
	var swing := -sin(phase*TAU-0.12)*side*weight
	var amplitude := lerpf(0.74 if running else 0.36,0.19,crouch_weight)
	var arm := swing*amplitude-lerpf(0.08,0.27,crouch_weight)
	var elbow := lerpf(-0.85 if running else -0.20,-0.65,crouch_weight)
	# The forward-moving arm bends more than the rear arm.
	var flex := lerpf(0.30 if running else 0.16,0.08,crouch_weight)
	elbow -= maxf(0.0,-swing)*flex
	if alive and state not in ["attack","hurt"]:
		arm -= inertia_angles.x*0.30
		elbow -= inertia_angles.x*0.40
	return Vector2(arm,clampf(elbow,-1.35,-0.05))

func _update_landing(state: String, delta: float) -> void:
	if not actor.has_method("voxel_crouch_weight"):
		return
	var context := actor.get("home") as Node
	var game := context.get("controller") as Node if is_instance_valid(context) else null
	if not actor.active or not actor.controlled_locally or not is_instance_valid(game) or game.player != actor or not game.authoritative or not is_instance_valid(game.network) or game.network.active:
		_reset_landing()
		return
	if game.simulation_paused():
		return
	# Reuse the campaign contact rule without consuming the sound emitter's track.
	if _landing_track.is_empty() and actor.is_on_floor():
		_landing_track.air_time = 0.0
	var landed := CampaignSteps._landed(_landing_track,actor,delta)
	var combat = game.combat
	if not actor.is_on_floor() or state not in ["idle","walk","run","crouch_idle","crouch_walk"] or combat == null or combat.reload_remaining > 0.0 or combat.swing_remaining > 0.0 or combat.dodge_remaining > 0.0 or combat.mode in ["charge","finish","stealth","struggle"]:
		_landing_time = 0.0
	elif landed:
		_landing_time = 0.18
	_landing_time = maxf(0.0,_landing_time - delta)
	var t := 0.18 - _landing_time
	var load := smoothstep(0.0,0.05,t) * (1.0 - smoothstep(0.05,0.18,t))
	torso.position.y = SPINE_HEIGHT - 0.035 * load

func _reset_landing() -> void:
	_landing_track.clear()
	_landing_time = 0.0
	if is_instance_valid(torso):
		torso.position.y = SPINE_HEIGHT

func reset_secondary_motion() -> void:
	_reset_landing()
	_clear_idle_turn()
	motion_initialized = false
	filtered_velocity = Vector3.ZERO
	inertia_angles = Vector3.ZERO
	inertia_velocity = Vector3.ZERO
	pack_angles = Vector3.ZERO
	pack_velocity = Vector3.ZERO
	pack_offset = Vector3.ZERO
	pack_offset_velocity = Vector3.ZERO
	locomotion_weight = 0.0

static func _spring(value: Vector3, velocity: Vector3, target: Vector3, frequency: float, delta: float) -> Array[Vector3]:
	# Closed-form critically damped spring: stable even after a long frame.
	var dt := clampf(delta,0.0,0.25)
	var error := value-target
	var j := velocity+error*frequency
	var decay := exp(-frequency*dt)
	return [target+(error+j*dt)*decay,(velocity-j*frequency*dt)*decay]

func _update_secondary_motion(sample: Vector3,yaw: float,state: String,phase: float,delta: float) -> void:
	var dt := clampf(delta,0.0001,0.25)
	var previous := filtered_velocity
	filtered_velocity = filtered_velocity.lerp(Vector3(sample.x,0,sample.z),1.0-exp(-dt*10.0))
	var acceleration := (filtered_velocity-previous)/dt
	var local_accel := Basis(Vector3.UP,yaw).inverse()*acceleration
	var turn_rate := clampf(wrapf(yaw-previous_yaw,-PI,PI)/dt,-8.0,8.0)
	previous_yaw = yaw
	var speed := filtered_velocity.length()
	var moving := state in ["walk","run","crouch_walk"]
	locomotion_weight = lerpf(locomotion_weight,clampf(speed/1.0,0.0,1.0) if moving else 0.0,1.0-exp(-dt*9.0))
	# Forward acceleration inclines torso; braking reverses it. Curve lean is
	# derived from lateral acceleration and signed angular velocity.
	var target := Vector3(clampf(local_accel.z*0.012,-0.13,0.13),clampf(-turn_rate*0.013,-0.09,0.09),clampf(-local_accel.x*0.011-turn_rate*speed*0.006,-0.15,0.15))
	var result := _spring(inertia_angles,inertia_velocity,target,13.0,dt)
	inertia_angles = result[0]
	inertia_velocity = result[1]
	var rhythm := phase*TAU
	var step_bounce := cos(rhythm*2.0)*locomotion_weight
	var pack_target := Vector3(clampf(-local_accel.z*0.010+step_bounce*0.025,-0.12,0.12),clampf(-turn_rate*0.011,-0.09,0.09),clampf(local_accel.x*0.009+sin(rhythm)*0.035*locomotion_weight,-0.12,0.12))
	result = _spring(pack_angles,pack_velocity,pack_target,9.5,dt)
	pack_angles = result[0]
	pack_velocity = result[1]
	var offset_target := Vector3(0,0.012*step_bounce,clampf(-local_accel.z*0.0009,-0.012,0.012))
	result = _spring(pack_offset,pack_offset_velocity,offset_target,12.0,dt)
	pack_offset = result[0]
	pack_offset_velocity = result[1]

func reset_terrain_contact() -> void:
	back_distance = 0.0
	finish_edge_blocked = false
	if is_instance_valid(body):
		body.position.x = 0.0
		body.position.z = 0.0
	pivot_handoff_index = -1
	pivot_handoff_time = 0.0
	idle_pivot_valid = false
	for i in range(2):
		ground_offsets[i] = 0.0
		ground_normals[i] = Vector3.UP
		anchored[i] = false
		stance_released[i] = false
		contact_valid[i] = false
		finish_foot_offsets[i] = Vector3.ZERO

func _ground_probe(at: Vector3) -> Dictionary:
	# Only physical world geometry (layer 1), not the actor or other characters.
	var origin_y: float = actor.global_position.y
	var owner := actor.get_rid()
	if ground_ray==null or ground_ray_owner!=owner:
		ground_ray = PhysicsRayQueryParameters3D.new()
		ground_ray.collision_mask = 1
		ground_ray.exclude = [owner]
		# A ray starting inside a tall obstruction returns a zero normal and is rejected.
		ground_ray.hit_from_inside = true
		ground_ray_owner = owner
	ground_ray.from = Vector3(at.x,origin_y+CONTACT_RANGE+0.07,at.z)
	ground_ray.to = Vector3(at.x,origin_y-CONTACT_RANGE-0.04,at.z)
	var hit := actor.get_world_3d().direct_space_state.intersect_ray(ground_ray)
	if hit.is_empty():
		return {}
	var normal: Vector3 = hit.normal
	var point: Vector3 = hit.position
	if normal.y < 0.65 or absf(point.y-origin_y) > CONTACT_RANGE:
		return {}
	return hit

func _foot_basis(normal: Vector3) -> Basis:
	var forward := body.global_basis.z.normalized()
	forward = (forward-normal*forward.dot(normal)).normalized()
	var right := normal.cross(forward).normalized()
	return Basis(right,normal,forward).orthonormalized()

func _apply_terrain_contact(delta: float, state: String, survivor_lock: bool = false, phase: float = -1.0) -> void:
	var moving := state in ["walk","run","crouch_walk"]
	var blend := 1.0-exp(-maxf(delta,0.0)*22.0)
	var nominal_pelvis := pelvis.position.y
	var targets: Array[Vector3] = []
	var target_bases: Array[Basis] = []
	var finish_bounds: Array[AABB] = []
	var finish_adjusted := [false,false]
	var finish_rising := false
	var finish_prebrace := false
	var future_bounds: Array[AABB] = []
	if survivor_lock and actor.has_method("voxel_finish_visual_bounds"):
		finish_bounds = actor.voxel_finish_visual_bounds()
		finish_rising = actor.has_method("voxel_finish_support_rising") and actor.voxel_finish_support_rising()
		finish_prebrace = not moving and actor.has_method("voxel_finish_support_prebrace") and actor.voxel_finish_support_prebrace()
	if survivor_lock and not moving and not finish_bounds.is_empty() and actor.has_method("voxel_finish_predicted_bounds"):
		future_bounds = actor.voxel_finish_predicted_bounds()
	# Small root retreat only when the existing workspace cannot clear the fallen target.
	var root_target := Vector3(body.position.x,0,body.position.z)
	if not survivor_lock or moving or finish_bounds.is_empty():
		finish_edge_blocked = false
		root_target = Vector3.ZERO
	elif state in ["idle","crouch_idle","attack","hurt"] and not finish_rising:
		for i in range(2):
			var at := feet[i].global_position
			var safe := _finish_safe_ankle(i,at,finish_bounds)
			if _finish_boot_overlap(i,safe,finish_bounds)>(0.001 if root_target.length_squared()>0.000001 else 0.025):
				root_target = -body.basis.z.normalized()*0.18
				break
	var current_root := Vector3(body.position.x,0,body.position.z)
	var next_root := current_root.move_toward(root_target,(1.2 if root_target.length_squared()>0.000001 else 1.0)*maxf(delta,0.0))
	# Do not advance the presentation root over a ledge. Regular contact
	# resolution still checks the individual displaced soles below.
	if next_root.length_squared()>current_root.length_squared()+0.000001:
		var world_step := global_basis*(next_root-current_root)
		for i in range(2):
			# A supported sole center can still leave the heel over the ledge.
			# Reserve the rear portion plus a recovery margin before retreating.
			# This lets the staggered support engage before exhausting the root budget.
			var next_ankle := feet[i].global_position+world_step
			var forward := body.global_basis.z
			if _ground_probe(next_ankle+forward*SOLE_CENTER).is_empty() or _ground_probe(next_ankle+forward*(SOLE_CENTER-0.14)).is_empty():
				finish_edge_blocked = true
				next_root = current_root
				break
	body.position.x = next_root.x
	body.position.z = next_root.z
	var offsets_sum := 0.0
	var supported_weight := 0.0
	var support_weights := Vector2.ZERO
	var body_basis := body.global_basis
	var body_forward := body_basis.z.normalized()
	var sole_forward := body_basis.z * SOLE_CENTER
	var vertical_scale := body_basis.y.length()
	var lowest := minf(feet[0].global_position.y,feet[1].global_position.y)
	var pivot_index := 1-idle_turn_foot if survivor_lock and idle_pivot_valid and state in ["idle","crouch_idle"] else -1
	var handoff := survivor_lock and moving and pivot_handoff_index>=0 and pivot_handoff_time>0.0
	var pivot_weight := 1.0
	var pivot_world := idle_pivot_world
	if handoff:
		pivot_index = pivot_handoff_index
		pivot_world = pivot_handoff_world
		pivot_weight = smoothstep(0.0,PIVOT_HANDOFF_TIME,pivot_handoff_time)
	for i in range(2):
		var at := feet[i].global_position
		var clearance := maxf(0.0,at.y-lowest)
		var support := 1.0-smoothstep(0.015,0.065,clearance)
		# Keep a planted foot approximately still along the stride direction.
		# Release before the short stylized legs would overextend.
		var nominal_at := at
		if survivor_lock and back_distance>0.0:
			# Alternate short steps within leg reach. Start halfway through
			# stance from rest. Only the airborne boot travels to its next mark.
			var cycle := back_distance/BACK_STEP+0.5
			var u := fposmod(cycle+float(1-i),2.0)
			var planted := u<=1.0
			var swing := maxf(0.0,u-1.0)
			var along := u-0.5
			if not planted:
				along -= 2.0*smoothstep(0.0,1.0,swing)
			var lift := 0.055*sin(PI*swing)
			if cycle<1.0 and not planted:
				lift *= smoothstep(0.5,0.75,cycle)
			at = body.to_global(Vector3(thighs[i].position.x,SOLE_DEPTH,0.0))+body_forward*(along*BACK_STEP)
			at.y += lift
			support = 1.0 if planted else 0.0
			anchored[i] = planted
			stance_released[i] = not planted
			foot_anchors[i] = at+sole_forward
		elif survivor_lock:
			var anchor_support := support
			if phase >= 0.0 and moving:
				# Geometric clearance alone can leave both short legs classified
				# as grounded indefinitely. The swing phase must rearm the latch.
				var foot_phase := fposmod(phase+(0.5 if i==0 else 0.0),1.0)
				anchor_support *= 1.0-smoothstep(0.45,0.60,foot_phase)
			if handoff and i==pivot_index:
				# Avoid competing longitudinal and lateral constraints until release.
				anchored[i] = false
				stance_released[i] = true
			else:
				at = _survivor_stride_anchor(i,at,sole_forward,body_forward,anchor_support,moving)
		else:
			at = _stride_anchor(i,at,sole_forward,body_forward,support,moving)
		if i==pivot_index:
			var correction := pivot_world-(at+sole_forward)
			correction.y = 0.0
			if correction.length()<=(0.20 if handoff else 0.14):
				at += correction*pivot_weight
			else:
				idle_pivot_valid = false
				pivot_handoff_index = -1
				pivot_handoff_time = 0.0
				pivot_index = -1
		if survivor_lock:
			var shift := finish_foot_offsets[i]
			var return_speed := 3.0 if moving else FINISH_FOOT_RETURN_SPEED
			if not finish_bounds.is_empty():
				var safe_at := _finish_safe_ankle(i,at,finish_bounds)
				var desired := body_basis.inverse()*(safe_at-at)
				if finish_prebrace:
					var brace := Vector3(-0.24 if i==0 else 0.24,0,-0.08)
					if _finish_boot_overlap(i,at+body_basis*brace,finish_bounds,true)<=0.0 and not _ground_probe(at+body_basis*brace+sole_forward).is_empty():
						desired = brace
				# The rising silhouette is moving through the previous support
				# area. Keep a safe stationary stance until it has cleared.
				if finish_rising and not finish_prebrace and not moving and _finish_boot_overlap(i,at+body_basis*shift,finish_bounds,true)<=0.0:
					desired = shift
				if not future_bounds.is_empty():
					desired = _finish_predict_ankle(i,at,desired,finish_bounds,future_bounds)
				var next := shift.move_toward(desired,return_speed*maxf(delta,0.0))
				# Safety wins over smoothing if the previous stance already intersects.
				if _finish_boot_overlap(i,at+body_basis*next,finish_bounds,true)>0.0:
					# A new gait sample can prefer a different escape direction.
					# Keep the previous safe offset rather than jumping across the target.
					if (moving or finish_rising) and shift.length_squared()>0.000001:
						if _finish_boot_overlap(i,at+body_basis*shift,finish_bounds,true)<=0.0:
							next = shift
						else:
							next = body_basis.inverse()*(_finish_safe_ankle(i,at,finish_bounds,shift,finish_rising and not moving)-at)
					else:
						next = desired
				# A large reactive correction can cross the entire stance in one tick.
				# Prefer a supported short step during recovery; retain the original
				# escape when the local workspace has no ground support.
				var recovery_step := 3.3*maxf(delta,0.0)
				if finish_rising and not moving and next.distance_to(shift)>recovery_step+0.005:
					next = _finish_bounded_recovery(i,at,shift,next,finish_bounds,recovery_step)
				shift = next
			else:
				shift = shift.move_toward(Vector3.ZERO,return_speed*maxf(delta,0.0))
			finish_foot_offsets[i] = shift
			finish_adjusted[i] = shift.length_squared()>0.000001
			at += body_basis*shift
		var sole_at := at + sole_forward
		var hit := _ground_probe(sole_at)
		if survivor_lock and hit.is_empty():
			if i==pivot_index:
				idle_pivot_valid = false
				pivot_handoff_index = -1
				pivot_handoff_time = 0.0
				pivot_index = -1
			# Never hold a planted foot over an unsupported ledge.
			if anchored[i]:
				anchored[i] = false
				stance_released[i] = true
			if not at.is_equal_approx(nominal_at):
				at = nominal_at
				finish_foot_offsets[i] = Vector3.ZERO
				finish_adjusted[i] = false
				hit = _ground_probe(at+sole_forward)
		contact_valid[i] = not hit.is_empty()
		var offset := 0.0
		var normal := Vector3.UP
		if contact_valid[i]:
			var point: Vector3 = hit.position
			normal = hit.normal
			offset = point.y-actor.global_position.y
		# Lift immediately enough to prevent sinking, relax downward smoothly.
		ground_offsets[i] = maxf(offset,lerpf(ground_offsets[i],offset,blend)) if contact_valid[i] else lerpf(ground_offsets[i],0.0,blend)
		ground_normals[i] = ground_normals[i].lerp(normal,blend).normalized()
		# Work in the rig's local metric, including nonuniformly scaled variants.
		var normal_local := (body_basis.transposed()*Vector3.UP.lerp(ground_normals[i],support)).normalized()
		var forward_local := (Vector3.BACK-normal_local*normal_local.z).normalized()
		var ankle_basis := Basis(normal_local.cross(forward_local).normalized(),normal_local,forward_local)
		var sole_local := Vector3(0,-SOLE_DEPTH,SOLE_CENTER)
		var sole_adjust := -(body_basis*(ankle_basis*sole_local-sole_local)).y
		at.y += ground_offsets[i]+sole_adjust
		# Roll about the supporting edge of the boot, not the ankle origin.
		var pitch := 0.0
		if contact_valid[i] and back_distance<=0.0:
			pitch = _survivor_foot_pitch(i,state,phase,support) if survivor_lock and phase >= 0.0 else _contact_ankle_pitch(i,support)
		if handoff and i==pivot_index:
			pitch *= 1.0-pivot_weight
		if absf(pitch)>0.0001:
			var edge := Vector3(0,-SOLE_DEPTH,SOLE_CENTER+signf(pitch)*0.12)
			var can_roll := true
			if survivor_lock:
				# A center probe alone cannot establish support at a stair edge.
				var edge_world := at+body_basis*(ankle_basis*edge)
				var edge_hit := _ground_probe(edge_world)
				can_roll = not edge_hit.is_empty() and absf(float(edge_hit.position.y)-edge_world.y) <= 0.035
			if can_roll:
				var rolled := ankle_basis*Basis(Vector3.RIGHT,pitch)
				at += body_basis*(ankle_basis*edge-rolled*edge)
				ankle_basis = rolled
		if survivor_lock and contact_valid[i]:
			# The central probe cannot see a curb underneath the toe, nor
			# the uphill corners while the ground normal is still blending.
			at.y += _survivor_sole_clearance(at,body_basis*ankle_basis)
			# An uphill surface can consume the authored knee lift. Reserve a
			# small clearance for the stepping sole relative to the actual floor.
			if idle_turn_active and i==idle_turn_foot and state in ["idle","crouch_idle"]:
				var progress := clampf(idle_turn_elapsed/IDLE_TURN_STEP_TIME,0.0,1.0)
				var step_gap := sin(PI*progress)*(0.022 if state=="crouch_idle" else 0.040)
				var sole_y := (at+body_basis*(ankle_basis*sole_local)).y
				at.y += maxf(0.0,float(hit.position.y)+step_gap-sole_y)
		targets.append(body.to_local(at))
		target_bases.append(ankle_basis)
		contact_targets[i] = at
		if contact_valid[i]:
			offsets_sum += ground_offsets[i]*support
			supported_weight += support
			if survivor_lock:
				support_weights[i] = support
	if supported_weight <= 0.001 and not contact_valid.has(true):
		return
	var desired_pelvis := nominal_pelvis + (offsets_sum/maxf(supported_weight,0.001)/vertical_scale if supported_weight > 0.001 else 0.0)
	# Cap the pelvis by each ankle's reachable vertical extent.
	var max_reach := THIGH_LENGTH+SHIN_LENGTH-0.0005
	for i in range(2):
		var dz := targets[i].z-thighs[i].position.z
		var dx := targets[i].x-thighs[i].position.x if i==pivot_index or finish_adjusted[i] else 0.0
		var vertical := sqrt(maxf(0.0,max_reach*max_reach-dz*dz-dx*dx))
		desired_pelvis = minf(desired_pelvis,targets[i].y+vertical)
	# Optional presentation-only compression, after targets are captured so
	# the planted soles do not move with the pelvis.
	if survivor_lock and phase >= 0.0:
		var load := _survivor_support_load(state,phase,support_weights)
		desired_pelvis -= load.x
		if moving:
			# Shift the upper body rather than the hips: the sagittal IK cannot
			# preserve lateral foot anchors if we translate the whole pelvis.
			torso.position.x = lerpf(torso.position.x,load.y-inertia_angles.z*0.12,blend)
	else:
		desired_pelvis -= _contact_pelvis_drop()
	pelvis.position.y = clampf(desired_pelvis,nominal_pelvis-CONTACT_RANGE,nominal_pelvis+CONTACT_RANGE)
	for i in range(2):
		_solve_leg(i,targets[i],target_bases[i],i==pivot_index or finish_adjusted[i])

func _finish_bounded_recovery(index: int,at: Vector3,previous: Vector3,desired: Vector3,bounds: Array[AABB],step: float) -> Vector3:
	# Search the previous support's local neighborhood, minimizing remaining
	# overlap first and distance to the original escape second. The bounded
	# step may retain transient overlap if no reachable clear candidate exists.
	var basis := body.global_basis
	var best := desired
	var best_cost := INF
	var side := -1.0 if index==0 else 1.0
	var candidates: Array[Vector3] = [previous.move_toward(desired,step),previous]
	for angle in range(32):
		for fraction in [0.5,1.0]:
			candidates.append(previous+Vector3(cos(TAU*angle/32.0),0,sin(TAU*angle/32.0))*step*fraction)
	for candidate in candidates:
		if candidate.length()>0.34 or candidate.x*side< -0.001 or candidate.z>(maxf(previous.z,desired.z)+0.001 if finish_edge_blocked else 0.001):
			continue
		var point := at+basis*candidate
		var score := _finish_boot_overlap(index,point,bounds)+0.001*candidate.distance_to(desired)
		if score<best_cost and not _ground_probe(point+basis.z*SOLE_CENTER).is_empty():
			best=candidate
			best_cost=score
	return best

func _finish_reach_height(index: int,point: Vector3) -> float:
	# Match the lateral reach cap in the final leg solve. This is an
	# estimate before terrain correction, not a forced pelvis position.
	var local := body.to_local(point)-thighs[index].position
	var reach := THIGH_LENGTH+SHIN_LENGTH-0.0005
	return local.y+sqrt(maxf(0.0,reach*reach-local.x*local.x-local.z*local.z))

func _finish_predict_ankle(index: int,at: Vector3,shift: Vector3,bounds: Array[AABB],future: Array[AABB]) -> Vector3:
	# Keep the reactive support as fallback. Anticipation may only choose
	# currently clear, supported candidates with a similar vertical reach.
	var basis := body.global_basis
	var present := at+basis*shift
	var reach_height := _finish_reach_height(index,present)
	var risk := _finish_boot_overlap(index,present,future)
	if risk<=0.0:
		return shift
	var best := shift
	var best_cost := risk*6.0+_finish_boot_overlap(index,present,bounds)*50.0
	var side := -1.0 if index==0 else 1.0
	for back in [0.0,0.08,0.16,0.24,0.32]:
		for outward in [0.0,0.08,0.16,0.24,0.32]:
			var candidate := Vector3(side*outward,0,-back)
			if candidate.length()>0.34:
				continue
			var distance := candidate.distance_to(shift)
			if distance>=best_cost:
				continue
			var point := at+basis*candidate
			if _finish_reach_height(index,point)<reach_height-0.01:
				continue
			if _finish_boot_overlap(index,point,bounds,true)>0.0:
				continue
			var cost := _finish_boot_overlap(index,point,future)*6.0+distance
			if cost<best_cost and not _ground_probe(point+basis.z*SOLE_CENTER).is_empty():
				best = candidate
				best_cost = cost
	return best

func _finish_boot_overlap(index: int,at: Vector3,bounds: Array[AABB],positive_only: bool=false) -> float:
	var boot: MeshInstance3D = feet[index].get_node("Boot")
	var box := Transform3D(body.global_basis,at)*boot.get_aabb()
	# Inclined soles and height correction make the flat boot estimate less
	# conservative. Reserve extra clearance only on a physical slope.
	var margin := 0.02 if actor.is_on_floor() and actor.get_floor_normal().y<0.999 else 0.004
	# A flat tread can still sit below a higher target. Preserve the
	# slope margin, and add a height-weighted reserve on flat supports.
	if margin==0.004 and actor.has_method("voxel_finish_uphill_weight"):
		margin=lerpf(0.004,0.03,actor.voxel_finish_uphill_weight())
	var overlap := 0.0
	for other in bounds:
		var hit := box.intersection(other.grow(margin))
		if hit.has_volume():
			if positive_only:
				# Boolean callers do not need the maximum penetration depth.
				return minf(hit.size.x,minf(hit.size.y,hit.size.z))
			overlap = maxf(overlap,minf(hit.size.x,minf(hit.size.y,hit.size.z)))
	return overlap

func _finish_safe_ankle(index: int,at: Vector3,bounds: Array[AABB],preferred: Vector3=Vector3.ZERO,refine: bool=false) -> Vector3:
	# Only adjust the visual support where the fallen mesh occupies it.
	# Search short backward/outward placements, accepting supported terrain.
	var score := _finish_boot_overlap(index,at,bounds)
	if score<=0.0 and not refine:
		return at
	var best := at
	var best_cost := INF
	var side := -1.0 if index==0 else 1.0
	# Refine only an obstructed, already displaced recovery stance. Keep
	# the normal entry and locomotion search inexpensive and unchanged.
	var grid := [0.0,0.08,0.16,0.24,0.32]
	if refine:
		grid = [0.0,0.02,0.04,0.06,0.08,0.10,0.12,0.14,0.16,0.18,0.20,0.22,0.24,0.26,0.28,0.30,0.32]
	for back in grid:
		for outward in grid:
			var shift := Vector3(side*outward,0,-back)
			if shift.length()>0.34:
				continue
			# Overlap is nonnegative: distance alone is a lower bound.
			# Preserve traversal order and strict tie-breaking, but skip
			# candidates that cannot improve the supported incumbent.
			var distance := shift.distance_to(preferred)
			if distance>=best_cost:
				continue
			var candidate := at+body.global_basis*shift
			var overlap := _finish_boot_overlap(index,candidate,bounds)
			var cost := overlap*10.0+distance
			if cost>=best_cost or _ground_probe(candidate+body.global_basis.z*SOLE_CENTER).is_empty():
				continue
			if cost<best_cost:
				best = candidate
				best_cost = cost
	# If the regular search cannot clear the silhouette, consider lateral
	# and forward staggered supports within the original reach envelope.
	if finish_edge_blocked and _finish_boot_overlap(index,best,bounds)>0.008:
		for forward in [0.0,0.04,0.08,0.12,0.16,0.20,0.24,0.28,0.32]:
			for outward in [0.0,0.04,0.08,0.12,0.16,0.20,0.24,0.28,0.32]:
				var shift := Vector3(side*outward,0,forward)
				if shift.length()>0.34:
					continue
				var distance := shift.distance_to(preferred)
				if distance>=best_cost:
					continue
				var candidate := at+body.global_basis*shift
				var cost := _finish_boot_overlap(index,candidate,bounds)*10.0+distance
				if cost>=best_cost:
					continue
				if _ground_probe(candidate+body.global_basis.z*SOLE_CENTER).is_empty() or _ground_probe(candidate+body.global_basis.z*(SOLE_CENTER-0.08)).is_empty():
					continue
				best=candidate
				best_cost=cost
	return best

func _survivor_sole_clearance(at: Vector3,ankle_world: Basis) -> float:
	# Match the actual boot sole bounds. Ignore unsupported corners rather
	# than creating a virtual floor across a gap. Never pull a foot down.
	var lift := 0.0
	var ceiling := actor.global_position.y+CONTACT_RANGE
	for local_corner: Vector3 in SOLE_CORNERS:
		var corner := at+ankle_world*local_corner
		# The ground probe rejects hits above this ceiling. Skip only if no
		# accepted hit could increase the correction already found.
		if corner.y+lift >= ceiling:
			continue
		var hit := _ground_probe(corner)
		if not hit.is_empty():
			lift = maxf(lift,float(hit.position.y)-corner.y)
	return clampf(lift,0.0,CONTACT_RANGE)

func _survivor_support_load(state: String,phase: float,weights: Vector2) -> Vector2:
	if state not in ["walk","run","crouch_walk"]:
		return Vector2.ZERO
	var support := weights.clamp(Vector2.ZERO,Vector2.ONE)
	var total := maxf(1.0,support.x+support.y)
	var compression := 0.0
	for i in range(2):
		var p := fposmod(phase+(0.5 if i==0 else 0.0),1.0)
		var loading := smoothstep(0.0,0.08,p)*(1.0-smoothstep(0.08,0.24,p))
		compression += loading*support[i]/total
	var drop := 0.024 if state=="run" else 0.009 if state=="crouch_walk" else 0.015
	var sway := 0.030 if state=="run" else 0.012 if state=="crouch_walk" else 0.022
	return Vector2(compression*drop,(support.y-support.x)/total*sway)

func _survivor_foot_pitch(index: int,state: String,phase: float,support: float) -> float:
	if state not in ["walk","run","crouch_walk"]:
		return 0.0
	# The straightening leg enters support on the positive half of its gait.
	# Fade at the cycle seam and at lift-off; the opposite leg is half a cycle late.
	var p := fposmod(phase+(0.5 if index==0 else 0.0),1.0)
	var heel := smoothstep(0.0,0.045,p)*(1.0-smoothstep(0.06,0.19,p))
	var toe := smoothstep(0.30,0.45,p)*(1.0-smoothstep(0.47,0.60,p))
	var heel_angle := 0.18 if state=="run" else 0.07 if state=="crouch_walk" else 0.14
	var toe_angle := 0.28 if state=="run" else 0.10 if state=="crouch_walk" else 0.20
	return (toe*toe_angle-heel*heel_angle)*smoothstep(0.25,0.85,support)

func _contact_ankle_pitch(_index: int,_support: float) -> float:
	return 0.0

func _contact_pelvis_drop() -> float:
	return 0.0

func _survivor_stride_anchor(i: int,at: Vector3,sole_forward: Vector3,body_forward: Vector3,support: float,moving: bool) -> Vector3:
	# The two-link solver is sagittal: release sideways targets rather than
	# asking the leg to reach positions it cannot solve. Terrain height is
	# handled independently by the ground probe and pelvis adjustment.
	if not moving or support < 0.45:
		anchored[i] = false
		stance_released[i] = false
		return at
	if stance_released[i]:
		return at
	var sole_at := at+sole_forward
	if not anchored[i]:
		if support < 0.85:
			return at
		foot_anchors[i] = sole_at
		anchored[i] = true
	var drift := foot_anchors[i]-sole_at
	drift.y = 0.0
	var forward := Vector3(body_forward.x,0,body_forward.z).normalized()
	var longitudinal := drift.dot(forward)
	var lateral := (drift-forward*longitudinal).length()
	if absf(longitudinal) >= 0.24 or lateral >= 0.09:
		anchored[i] = false
		stance_released[i] = true
		return at
	# Hold the planted target longer, but preserve the hard release at 24 cm.
	# The pelvis reach cap and the lateral release still protect the short legs.
	var release := (1.0-smoothstep(0.16,0.24,absf(longitudinal)))*(1.0-smoothstep(0.04,0.09,lateral))
	var weight := smoothstep(0.45,0.85,support)*release
	return at+forward*clampf(longitudinal,-0.20,0.20)*weight

# Legacy contact remains available for the infected rig and its override.
func _stride_anchor(i: int,at: Vector3,sole_forward: Vector3,body_forward: Vector3,support: float,moving: bool) -> Vector3:
	var sole_at := at+sole_forward
	if moving and support>0.8:
		if not anchored[i] or sole_at.distance_to(foot_anchors[i])>0.13:
			foot_anchors[i] = sole_at
			anchored[i] = true
		var anchor_delta := foot_anchors[i]-sole_at
		var drift := anchor_delta.dot(body_forward)
		var release := 1.0-smoothstep(0.08,0.13,anchor_delta.length())
		return at+body_forward*clampf(drift,-0.07,0.07)*support*release
	anchored[i] = false
	return at

func _solve_leg(index: int, target: Vector3, ankle_basis: Basis, lateral_pivot: bool = false) -> void:
	# Analytic two-link IK; only the stationary pivot may tilt the leg plane.
	# Bone lengths remain constant in both paths.
	var hip_y := pelvis.position.y+thighs[index].position.y
	var down := hip_y-target.y
	var lateral := target.x-thighs[index].position.x if lateral_pivot else 0.0
	var roll := atan2(lateral,down) if lateral_pivot else 0.0
	if lateral_pivot:
		down = Vector2(down,lateral).length()
	var forward := target.z-thighs[index].position.z
	var distance := clampf(Vector2(down,forward).length(),absf(THIGH_LENGTH-SHIN_LENGTH)+0.001,THIGH_LENGTH+SHIN_LENGTH-0.0005)
	var knee := acos(clampf((distance*distance-THIGH_LENGTH*THIGH_LENGTH-SHIN_LENGTH*SHIN_LENGTH)/(2.0*THIGH_LENGTH*SHIN_LENGTH),-1.0,1.0))
	var hip := atan2(-forward,down)-atan2(SHIN_LENGTH*sin(knee),THIGH_LENGTH+SHIN_LENGTH*cos(knee))
	if lateral_pivot:
		thighs[index].rotation = (Basis(Vector3.BACK,roll)*Basis(Vector3.RIGHT,hip)).get_euler()
	else:
		thighs[index].rotation = Vector3(hip,0,0)
	shins[index].rotation = Vector3(knee,0,0)
	var shin_local := (body.global_basis.inverse()*shins[index].global_basis).orthonormalized()
	feet[index].basis = (shin_local.inverse()*ankle_basis).orthonormalized()
