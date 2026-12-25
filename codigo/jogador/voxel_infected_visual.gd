extends "res://codigo/jogador/voxel_survivor_visual.gd"
## Lightweight enemy rig. Reads the replicated sprite clock and combat state.
## No AI, collision, damage or network schema changes.
var infected_kind := "walker"
var appearance_variant := 0
var outfit_variant := 0
var jaw: Node3D
var cloth_flap: Node3D
var hair_lock: Node3D
var cloth_angles := Vector3.ZERO
var cloth_velocity := Vector3.ZERO
var hair_angles := Vector3.ZERO
var hair_velocity := Vector3.ZERO
var lod_previous_alert := ""
var gait_weight := 0.0
# Preserve follow-through before replacing an articulated rig with a proxy.
const COMBAT_RECOVERY_HOLD := 0.12
var combat_recovery_remaining := 0.0
var combat_recovery_holds := 0
var gait_signature := Vector3.ZERO
var stride_scale := 1.0
var adaptive_stride := false
var load_balance := 0.0
var landing_compression := 0.0
var foot_roll: Array[float] = [0.0,0.0]
var waist: Node3D
var waist_motion := Vector3.ZERO
var shoulder_motion := 0.0
var shoulder_rest: Array[Vector3] = []
var crawl_load := 0.0
var crawl_twist := 0.0
var crawl_drag: Array[float] = [0.0,0.0]
var finger_pivots: Array[Node3D] = []
var finger_meshes: Array[MeshInstance3D] = []
var finger_curl: Array[float] = [0.0,0.0]
var neck_pivot: Node3D
var look_direction := Vector3.ZERO
var neck_angles := Vector3.ZERO
var neck_velocity := Vector3.ZERO
var eyelids: Array[MeshInstance3D] = []
var lid_pivots: Array[Node3D] = []
var glove_meshes: Array[MeshInstance3D] = []
var trailing_meshes: Array[MeshInstance3D] = []
var eyelid_closure: Array[float] = [0.0,0.0]
var brows: Array[Node3D] = []
var cheeks: Array[Node3D] = []
var brow_rest: Array[Vector3] = []
var cheek_rest: Array[Vector3] = []
var face_tension: Array[float] = [0.0,0.0]
const FACIAL_INTENSITY := {"walker":0.76,"runner":0.90,"crawler":0.66,"special":1.0}
const LID_PROFILE := {
	"walker": Vector3(0.20,0.40,5.4),
	"runner": Vector3(0.06,0.19,3.6),
	"crawler": Vector3(0.30,0.48,4.8),
	"special": Vector3(0.38,0.62,6.3)
}
# World probes inform presentation only; never change collision or root motion.
var terrain_grade := Vector2.ZERO
var terrain_step := 0.0
var terrain_preview_valid := false
# Exact root probe reused only inside a single presentation update.
# No spatial approximation or cache surviving a physics step.
var contact_probe_scope := false
var center_probe_sampled := false
var center_probe_origin := Vector3.ZERO
var center_probe_hit: Dictionary = {}
var terrain_ray_count := 0
var terrain_ray_reuse := 0
var pivot_active := false
var pivot_progress := 0.0
var pivot_foot := 0
var pivot_start_yaw := 0.0
var pivot_end_yaw := 0.0
var pivot_anchors: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var pivot_forward: Array[Vector3] = [Vector3.BACK,Vector3.BACK]
var pivot_head_lead := 0.0
var ambient_clock := 0.0
var ambient_seed := 0.0
const OUTFITS := ["utility_jacket","work_shirt","hoodie","vest"]
var enemy_initialized := false
var collapse_progress := 0.0
var rise_support := 0.0
var rise_kneel := 0.0
var rise_hand := 0
var rise_contact := false
var rise_clearance_latched := false
var rise_clearance_turn := 0.0
# Presentation-only direction, latched at the beginning of a reaction.
var impact_travel := Vector3.ZERO
var impact_direction := Vector3.ZERO
var impact_latched := false
# Orthographic framing: preserve every on-screen silhouette, not just nearby actors.
var animation_lod := 0
# Budget applies only to presentation, never the gameplay physics clock.
const BUDGET_GROUP := &"voxel_infected_pose_budget"
const BUDGET_STAMP := &"_voxel_infected_budget_stamp"
const BUDGET_PROTECTED := 12
const BUDGET_OTHER_PER_TICK := 20
const BUDGET_MAX_INTERVAL := 6
const DENSE_BUDGET_MAX_INTERVAL := 12
var dense_budget_enabled := true
var budget_dense := false
var budget_smoothing_enabled := true
const DENSE_SMOOTH_LIMIT := 24
const CROWD_THRESHOLD := 280
const CROWD_FULL_RIGS := 48
const CROWD_PHASES := 8
var crowd_enabled := true
var crowd_preferred := false
var crowd_fast_path_enabled := true
var ranking_shared_projection := true
# Experimental exact-equivalence path; dynamic FPS gain not established.
var preparation_fast_enabled := false
var preparation_hash_skips := 0
var preparation_spring_reuses := 0
var preparation_budget_reset_skips := 0
var ranking_projection_reuses := 0
var ranking_refreshes := 0
var ranking_usec := 0
var crowd_heading_budget_enabled := true
# Experimental: coalesce height and heading changes into one transform write.
var crowd_combined_transform := false
var crowd_combined_writes := 0
var crowd_height_skips := 0
var crowd_heading_elapsed := 0.0
var crowd_heading_state := ""
var crowd_heading_skips := 0
var visual_cached_clip: StringName = &""
var visual_cached_frames: SpriteFrames
var visual_cached_state := ""
var visual_cached_count := 1
var crowd_park_body_enabled := true
var crowd_body_parked := false
var crowd_saved_body_transform := Transform3D.IDENTITY
var crowd_camera_tier := 0
var crowd_camera_stamp := -100
var crowd_camera_id := 0
var crowd_camera_reuses := 0
# Opt-in diagnostics; disabled during campaign play.
var motion_profile_enabled := false
var motion_profile_proxy_usec := 0
var motion_profile_full_usec := 0
var motion_profile_proxy_ticks := 0
var motion_profile_full_ticks := 0
var crowd_active := false
var crowd_proxy: MeshInstance3D
var crowd_frame := -1
# Experimental planar grounding for compact meshes. No collision changes.
var crowd_ground_enabled := false
var crowd_ground_pruned := true
var crowd_ground_reuse_enabled := true
var crowd_ground_physics_enabled := true
var crowd_ground_edge_guard_enabled := false
var crowd_ground_box_enabled := true
var crowd_ground_box_accepts := 0
var crowd_ground_box_cache_enabled := false
var crowd_ground_box_cache_hits := 0
var crowd_ground_box_cache_builds := 0
var crowd_box_cached_shape: CollisionShape3D
var crowd_box_cached_transform := Transform3D.IDENTITY
var crowd_box_cached_size := Vector3.ZERO
var crowd_box_cached_normal := Vector3.ZERO
var crowd_box_cached_radius := 0.0
var crowd_box_plane_point := Vector3.ZERO
var crowd_box_projection_x := Vector3.ZERO
var crowd_box_projection_z := Vector3.ZERO
var crowd_box_limits := Vector2.ZERO
var crowd_ground_edge_valid := false
var crowd_ground_edge_planar := false
var crowd_ground_edge_origin := Vector3.ZERO
var crowd_ground_edge_normal := Vector3.UP
var crowd_ground_edge_elapsed := 1.0
var crowd_ground_edge_probes := 0
var crowd_ground_edge_rejections := 0
var crowd_ground_from_physics := false
var crowd_ground_physics_reuses := 0
var crowd_ground_cache_frame := -1
var crowd_ground_cache_basis := Basis.IDENTITY
var crowd_ground_cache_root_basis := Basis.IDENTITY
var crowd_ground_cache_normal := Vector3.UP
var crowd_ground_cache_height := 0.0
var crowd_ground_reuses := 0
var crowd_ground_point_visits := 0
var crowd_ground_queries := 0
const CROWD_SUPPORT_SLOPE_LIMIT := 0.75
var crowd_ground_elapsed := 1.0
var crowd_ground_normal := Vector3.UP
var crowd_ground_origin := Vector3.ZERO
var crowd_ground_samples := 0
var crowd_ground_adjustments := 0
var crowd_pose_updates := 0
var crowd_mesh_swaps := 0
# Opt-in ownership by the experimental VAT manager; default campaign unchanged.
var crowd_external_pose := false
static var crowd_pose_cache: Dictionary = {}
static var crowd_material: StandardMaterial3D
var budget_smooth_priority := false
var smoothing_joints: Array[Node3D] = []
var smoothing_from: Array[Vector3] = []
var smoothing_to: Array[Vector3] = []
var smoothing_active := false
var smoothing_elapsed := 0.0
var smoothing_duration := 0.0
var smoothing_updates := 0
var budget_previous_dense := false
var animation_budget_enabled := true
var budget_interval := 1
var budget_slot := 0
var budget_previous_interval := 1
var body_pose_updates := 0
var lod_elapsed := 0.0
var lod_ticks := 0
# Count actual detailed pose evaluations for the headless workload check.
var detail_pose_updates := 0
var lod_previous_state := ""
var lod_previous_downed := false
var lod_started := false
const PALM_CENTER := Vector3(0,-0.034,-0.0525)
var palm_support: Array[float] = [1.0,1.0]
var palm_reentry_weight := 1.0
var palm_anchors: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var palm_planted: Array[bool] = [false,false]
var palm_valid: Array[bool] = [false,false]
var authored_shoulders: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
var authored_elbows: Array[float] = [0.0,0.0]
var flash_active := false
var enemy_meshes: Array[MeshInstance3D] = []
var full_detail_meshes: Array[ArrayMesh] = []
# Mesh resources are immutable after construction. Refresh on geometry LOD
# changes; joint transforms are still evaluated live for exact clearance.
var enemy_mesh_bounds: Array[AABB] = []
var cached_clearance_enabled := true
var motion_profile_prepare_usec := 0
var motion_profile_pose_usec := 0
var motion_profile_contact_usec := 0
var motion_profile_clearance_usec := 0
var motion_profile_clearance_calls := 0
var coarse_detail_active := false
static var coarse_mesh_specs: Dictionary = {}
static var coarse_meshes: Dictionary = {}
static var flash_material: StandardMaterial3D
const ATTACK_DURATION := {"walker":0.7,"runner":0.6,"crawler":0.85,"special":0.75}
# Campaign damage is resolved when the remaining windup reaches 0.12 s.
const IMPACT_REMAINING := 0.12
const PALETTES := {
	"walker": ["#656b58","#828673","#414a42","#555950","#383e39","#9ca184","#b4b99b","#757c68"],
	"runner": ["#82534d","#a57468","#563b39","#4b5057","#363940","#a79b7e","#bfb094","#796e60"],
	"crawler": ["#465761","#657680","#35434d","#54595e","#393f46","#8d9b9b","#a7b4b2","#627578"],
	"special": ["#4d424b","#695766","#352f39","#4c464e","#302d35","#9a8c81","#b8a698","#74635f"]
}

func _ready() -> void:
	add_to_group(BUDGET_GROUP)
	if not PALETTES.has(infected_kind):
		infected_kind = "walker"
	appearance_variant = posmod(appearance_variant,3)
	outfit_variant = posmod(outfit_variant,OUTFITS.size())
	ambient_seed = float(posmod(str(actor.get_meta("id","")).hash(),997))/997.0 if is_instance_valid(actor) else float(appearance_variant)/3.0
	# Mix sequential spawn IDs once, independently of clothing/face variants.
	var identity := str(actor.get_meta("id","")) if is_instance_valid(actor) else str(appearance_variant)
	var digest := ("infected-gait:"+identity).sha256_text()
	gait_signature = Vector3(
		float(digest.substr(0,4).hex_to_int())/65536.0,
		float(digest.substr(4,4).hex_to_int())/65536.0,
		float(digest.substr(8,4).hex_to_int())/65536.0)
	if materials.is_empty():
		_build_materials()
	_build_worn_materials()
	super._ready()
	# Resolve infected poses before the survivor samples their support bounds.
	# Actor physics runs earlier; only visual evaluation order changes.
	process_physics_priority = 9
	# Infected are civilians, not copies of the equipped survivor.
	for node: Node3D in [backpack,torso.get_node("Harness"),crowbar,head.get_node("FaceAndCap")]:
		node.get_parent().remove_child(node)
		node.queue_free()
	var palette: Array = PALETTES[infected_kind]
	var flesh := Color(palette[5])
	var pale := Color(palette[6])
	var shade := Color(palette[7])
	var hair := Color(["#393832","#51473f","#292e30"][appearance_variant])
	var eyes := Color("#c2bdb0")
	var face_boxes := [
		_raw_box(Vector3(0,0.19,0),Vector3(0.32,0.205,0.28),flesh,"skin",0.03),
		_raw_box(Vector3(0,0.080,-0.050),Vector3(0.23,0.065,0.14),shade,"skin"),
		_raw_box(Vector3(0,0.088,0.105),Vector3(0.17,0.035,0.075),Color("#38332f"),"skin"),

		_raw_box(Vector3(-0.077,0.185,0.158),Vector3(0.045,0.025,0.012),eyes,"skin"),
		_raw_box(Vector3(0.077,0.175,0.158),Vector3(0.045,0.025,0.012),eyes,"skin"),
		_raw_box(Vector3(0,0.125,0.166),Vector3(0.045,0.064,0.037),flesh,"skin"),

		_raw_box(Vector3(0,0.095,0.146),Vector3(0.107,0.014,0.018),Color("#b3ad92"),"skin"),
		_raw_box(Vector3(-0.164,0.13,0),Vector3(0.038,0.082,0.09),shade,"skin"),
		_raw_box(Vector3(0.164,0.13,0),Vector3(0.038,0.082,0.09),shade,"skin")]
	match appearance_variant:
		0:
			face_boxes.append_array([
				_raw_box(Vector3(0,0.286,-0.025),Vector3(0.33,0.07,0.25),hair,"cloth"),
				_raw_box(Vector3(-0.13,0.242,-0.065),Vector3(0.065,0.10,0.18),hair,"cloth"),
				_raw_box(Vector3(0.08,0.268,0.111),Vector3(0.14,0.055,0.06),hair,"cloth")])
		1:
			# Close-cropped scalp, broader jaw and beard stubble.
			face_boxes.append_array([
				_raw_box(Vector3(0,0.285,-0.025),Vector3(0.31,0.026,0.24),hair.lightened(0.12),"skin")])
			head.scale *= Vector3(1.05,0.97,1.02)
		2:
			# Uneven longer hair silhouette, not a recolored copy.
			face_boxes.append_array([
				_raw_box(Vector3(0,0.287,-0.02),Vector3(0.34,0.075,0.27),hair,"cloth"),
				_raw_box(Vector3(-0.151,0.255,-0.065),Vector3(0.055,0.065,0.18),hair,"cloth"),
				_raw_box(Vector3(0.10,0.22,-0.135),Vector3(0.16,0.17,0.07),hair,"cloth")])
			head.scale *= Vector3(0.95,1.04,0.98)
	_part(head,"InfectedFace",face_boxes)
	# Upper eyelids cover the existing pale eye geometry. The top edge stays
	# fixed while the lower edge travels down; each eye can narrow separately.
	for i in range(2):
		var side := -1.0 if i==0 else 1.0
		var lid := _joint(head,"LidPivot",Vector3(side*0.077,0.199 if i==0 else 0.189,0.166))
		_part(lid,"Eyelid",[_raw_box(Vector3(0,-0.015,0),Vector3(0.052,0.030,0.009),shade.lerp(flesh,0.45),"skin",0.002)])
		eyelids.append(lid.get_node("Eyelid") as MeshInstance3D)
		lid_pivots.append(lid)
		lid.scale.y = 0.03
		# Reuse the former fixed brow and cheek volumes as separate facial
		# joints. Their neutral silhouette and materials remain unchanged.
		var brow := _joint(head,"BrowPivot",Vector3(side*0.077,0.208 if i==0 else 0.198,0.150))
		_part(brow,"Brow",[_raw_box(Vector3.ZERO,Vector3(0.067,0.016,0.026),shade,"skin")])
		brows.append(brow)
		brow_rest.append(brow.position)
		var cheek := _joint(head,"CheekPivot",Vector3(side*0.078,0.144,0.137))
		_part(cheek,"Cheek",[_raw_box(Vector3.ZERO,Vector3(0.105,0.10,0.035),shade if i==0 else pale,"skin")])
		cheeks.append(cheek)
		cheek_rest.append(cheek.position)
	if appearance_variant==2:
		# Root overlaps the fixed hair cap, tips remain free.
		hair_lock = _joint(head,"HairLockPivot",Vector3(-0.166,0.24,-0.065))
		_part(hair_lock,"HairLock",[
			_raw_box(Vector3(-0.004,-0.064,0),Vector3(0.052,0.15,0.16),hair,"cloth",0.008),
			_raw_box(Vector3(-0.007,-0.137,-0.025),Vector3(0.046,0.035,0.09),hair.darkened(0.10),"cloth",0.006)])
	# Loose fabric attached at the back seam, not the whole jacket.
	var flap_side := -1.0 if appearance_variant%2==0 else 1.0
	cloth_flap = _joint(torso,"ClothFlapPivot",Vector3(flap_side*0.11,0.085,-0.118))
	_part(cloth_flap,"ClothFlap",[
		_box(Vector3(0,-0.035,-0.008),Vector3(0.068,0.08,0.022),JACKET_DARK,"cloth",0.005),
		_box(Vector3(flap_side*0.012,-0.078,-0.010),Vector3(0.039,0.025,0.018),JACKET,"cloth",0.004)])
	# Hinge near the rear of the jaw; positive X rotation lowers the chin.
	jaw = _joint(head,"JawPivot",Vector3(0,0.087,-0.045))
	var jaw_boxes := [
		_raw_box(Vector3(0,-0.044,0.07),Vector3(0.255,0.076,0.235),shade,"skin",0.018),
		_raw_box(Vector3(0,-0.012,0.171),Vector3(0.17,0.024,0.032),flesh,"skin"),
		_raw_box(Vector3(0,0.003,0.160),Vector3(0.105,0.012,0.018),Color("#a9a389"),"skin")]
	if appearance_variant==1:
		jaw_boxes.append(_raw_box(Vector3(0,-0.043,0.165),Vector3(0.22,0.046,0.045),hair.lightened(0.16),"skin"))
	_part(jaw,"Jaw",jaw_boxes)
	match infected_kind:
		"runner":
			scale = Vector3(0.90,1.04,0.92)
			head.scale *= Vector3(0.97,1.0,0.95)
		"crawler":
			scale = Vector3(0.94,0.94,0.94)
		"special":
			scale = Vector3(1.18,1.34,1.12)
			head.scale *= Vector3(0.88,0.88,0.90)
			for i in range(2):
				var side := -1.0 if i==0 else 1.0
				_part(shoulders[i],"Mutation",[
					_raw_box(Vector3(side*0.045,-0.04,0),Vector3(0.17,0.17,0.19),shade,"skin",0.025)])
				_part(hands[i],"Claws",[
					_raw_box(Vector3(-0.032,-0.10,0.018),Vector3(0.032,0.15,0.042),shade,"skin"),
					_raw_box(Vector3(0,-0.12,0.02),Vector3(0.029,0.18,0.037),pale,"skin"),
					_raw_box(Vector3(0.031,-0.10,0.02),Vector3(0.03,0.14,0.037),shade,"skin")])
	# Four shaped digits share one knuckle hinge to keep the horde mesh budget
	# bounded. The Special reuses its existing claw mesh.
	for i in range(2):
		var knuckle := _joint(hands[i],"KnucklePivot",Vector3(0,-0.064,0.006))
		finger_pivots.append(knuckle)
		if infected_kind=="special":
			var claws := hands[i].get_node("Claws") as MeshInstance3D
			claws.reparent(knuckle,false)
			claws.position -= knuckle.position
			finger_meshes.append(claws)
		else:
			var digits: Array = []
			for digit in range(4):
				var length: float = [0.044,0.057,0.053,0.039][digit]
				digits.append(_raw_box(Vector3((float(digit)-1.5)*0.023,-length*0.5,0),Vector3(0.020,length+0.010,0.031),flesh,"skin",0.004))
				digits.append(_raw_box(Vector3((float(digit)-1.5)*0.023,-length+0.008,0.017),Vector3(0.014,0.013,0.006),pale,"skin",0.002))
			_part(knuckle,"Fingers",digits)
			finger_meshes.append(knuckle.get_node("Fingers") as MeshInstance3D)
	# A lumbar pivot separates the belt/lower torso from the chest without
	# changing the leg hierarchy or adding a draw call.
	waist = _joint(pelvis,"LumbarPivot",Vector3(0,0.06,0))
	var hips := pelvis.get_node("BeltAndHips") as Node3D
	hips.reparent(waist,false)
	hips.position -= waist.position
	torso.reparent(waist,false)
	torso.position -= waist.position
	for shoulder in shoulders:
		shoulder_rest.append(shoulder.position)
	for hand in hands:
		glove_meshes.append(hand.get_node("Glove") as MeshInstance3D)
	# A cervical pivot carries the existing head and all face attachments.
	neck_pivot = _joint(torso,"CervicalPivot",head.position)
	head.reparent(neck_pivot,false)
	head.position = Vector3.ZERO
	# Arms and head are independent of foot contact on upright infected.
	# Crawlers and recovery poses never interpolate their support arms.
	smoothing_joints.assign([head,shoulders[0],shoulders[1]])
	for joint in smoothing_joints:
		smoothing_from.append(Vector3.ZERO)
		smoothing_to.append(Vector3.ZERO)
	# Cache node references once; flash never mutates shared mesh materials.
	for part: MeshInstance3D in find_children("*","MeshInstance3D",true,false):
		enemy_meshes.append(part)
		full_detail_meshes.append(part.mesh as ArrayMesh)
		enemy_mesh_bounds.append(part.mesh.get_aabb())
		if part.name not in ["Sleeve","Forearm","Glove","Fingers","Claws"]:
			trailing_meshes.append(part)
	if flash_material == null:
		flash_material = StandardMaterial3D.new()
		flash_material.albedo_color = Color(0.9,0.16,0.12,0.26)
		flash_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		flash_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		flash_material.disable_receive_shadows = true

# Small shared PBR maps, generated once, never per actor or per frame.
# UVs are local to articulated parts, so stains move with the clothes.
const WEAR_REGIONS := ["cloth","mud_cloth","leather","skin"]
const WEAR_RESOLUTION := 96

static func _wear_key(region: String,variant: int) -> String:
	return "infected_"+region+"_"+str(variant)

func _build_worn_materials() -> void:
	if materials.has(_wear_key("cloth",0)):
		return
	for region: String in WEAR_REGIONS:
		for variant in range(3):
			var base: String = "cloth" if region=="mud_cloth" else region
			var mat := (materials[base] as StandardMaterial3D).duplicate() as StandardMaterial3D
			mat.resource_name = _wear_key(region,variant)
			mat.uv1_scale = Vector3(0.55,0.55,1.0)
			mat.uv1_offset = Vector3(0.13*variant,0.21*variant,0)
			mat.roughness = 1.0
			var albedo := Image.create(WEAR_RESOLUTION,WEAR_RESOLUTION,false,Image.FORMAT_RGB8)
			# Only the red channel is sampled by the existing PBR material.
			var roughness := Image.create(WEAR_RESOLUTION,WEAR_RESOLUTION,false,Image.FORMAT_R8)
			for y in range(WEAR_RESOLUTION):
				for x in range(WEAR_RESOLUTION):
					var u := TAU*float(x)/float(WEAR_RESOLUTION)
					var v := TAU*float(y)/float(WEAR_RESOLUTION)
					var shift := float(variant)*1.71
					# Seamless multi-scale patches and short broken fibers; no animated noise.
					var field := sin(u+sin(v*2.0+shift)*0.75+shift)*cos(v+shift)+0.32*sin(3.0*u-2.0*v+shift)+0.14*cos(7.0*u+5.0*v)
					var stain := smoothstep(0.16,0.78,field)
					var edge := smoothstep(0.42,0.56,field)*(1.0-smoothstep(0.56,0.70,field))
					var grain := float(posmod(x*37+y*73+x*y*17+variant*11,29))/28.0
					var fiber := float((x+y)%2)
					var color := Color.WHITE
					var rough := 0.9
					match region:
						"cloth","mud_cloth":
							var mud := region=="mud_cloth"
							color = Color(0.91,0.90,0.87).lerp(Color(0.52,0.46,0.37) if mud else Color(0.65,0.60,0.52),stain*(0.92 if mud else 0.78))
							# Short abrasions expose lighter fibers inside worn patches.
							var abrasion := smoothstep(0.78,0.98,cos(19.0*u+3.0*sin(v*4.0+shift)))*smoothstep(0.35,0.8,field)
							color = color.lerp(Color(0.98,0.96,0.90),edge*0.42+fiber*0.045+grain*0.035+abrasion*0.24)
							rough = lerpf(0.85,0.98,stain)
						"leather":
							color = Color(0.94,0.92,0.88).lerp(Color(0.53,0.47,0.40),stain*0.86)
							color = color.lerp(Color(0.99,0.95,0.86),edge*0.36+grain*0.035)
							rough = lerpf(0.66,0.94,stain)
						"skin":
							color = Color(0.98,0.96,0.93).lerp(Color(0.76,0.72,0.69),stain*0.65)
							color = color.lerp(Color(0.97,0.95,0.90),grain*0.08)
							rough = lerpf(0.77,0.91,stain)
					albedo.set_pixel(x,y,color)
					roughness.set_pixel(x,y,Color(rough,rough,rough))
			albedo.generate_mipmaps()
			roughness.generate_mipmaps()
			mat.albedo_texture = ImageTexture.create_from_image(albedo)
			mat.roughness_texture = ImageTexture.create_from_image(roughness)
			mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
			materials[mat.resource_name] = mat

# Replace the shared jacket geometry without creating extra draw nodes.
# The skeleton and contact surfaces remain identical across clothing variants.
func _part(parent: Node3D,label: String,boxes: Array) -> void:
	if label=="Jacket" and outfit_variant!=0:
		boxes = [
			_box(Vector3(0,0.18,0),Vector3(0.34,0.36,0.225),JACKET),
			_box(Vector3(0,0.38,0),Vector3(0.13,0.09,0.14),SKIN_DARK)]
		match outfit_variant:
			1:
				boxes.append_array([
					_box(Vector3(0,0.18,0.12),Vector3(0.027,0.32,0.018),JACKET_DARK),
					_box(Vector3(-0.095,0.24,0.125),Vector3(0.10,0.08,0.023),JACKET_LIGHT),
					_box(Vector3(-0.06,0.35,0.10),Vector3(0.09,0.065,0.06),JACKET_LIGHT),
					_box(Vector3(0.06,0.35,0.10),Vector3(0.09,0.065,0.06),JACKET_LIGHT)])
			2:
				boxes.append_array([
					_box(Vector3(0,0.34,-0.12),Vector3(0.25,0.15,0.12),JACKET_DARK),
					_box(Vector3(0,0.105,0.125),Vector3(0.23,0.10,0.035),JACKET_DARK),
					_box(Vector3(0,0.02,0),Vector3(0.34,0.055,0.23),JACKET_DARK),
					_box(Vector3(-0.042,0.27,0.125),Vector3(0.012,0.13,0.015),JACKET_LIGHT),
					_box(Vector3(0.042,0.28,0.125),Vector3(0.012,0.15,0.015),JACKET_LIGHT)])
			3:
				boxes.append_array([
					_box(Vector3(-0.105,0.18,0.015),Vector3(0.14,0.34,0.24),JACKET_DARK),
					_box(Vector3(0.105,0.18,0.015),Vector3(0.14,0.34,0.24),JACKET_DARK),
					_box(Vector3(-0.105,0.11,0.145),Vector3(0.10,0.10,0.025),JACKET_LIGHT),
					_box(Vector3(0.105,0.11,0.145),Vector3(0.10,0.10,0.025),JACKET_LIGHT)])
	elif label=="Forearm" and outfit_variant==1:
		# Rolled sleeves expose the forearms; hand and wrist dimensions stay fixed.
		boxes = [
			_box(Vector3(0,-0.07,0),Vector3(0.102,0.15,0.12),SKIN),
			_box(Vector3(0,0,0),Vector3(0.112,0.085,0.13),JACKET_DARK),
			_box(Vector3(0,-0.04,0),Vector3(0.115,0.04,0.135),JACKET_LIGHT)]
	boxes = _distress_clothing(parent,label,boxes)
	if label in ["BeltAndHips","Jacket","Thigh","Shin","Boot","Sleeve","Forearm","Glove","InfectedFace","Jaw","Mutation","Claws","ClothFlap","Fingers","Eyelid","Brow","Cheek"]:
		var worn: Array = []
		for source: Array in boxes:
			var spec := source.duplicate()
			var region: String = spec[3]
			# Keep eyes, hair and metal accents readable at gameplay scale.
			if region in WEAR_REGIONS and not (label=="InfectedFace" and (region=="cloth" or spec[2]==Color("#c2bdb0"))):
				if region=="cloth" and label in ["Thigh","Shin","BeltAndHips"]:
					region = "mud_cloth"
				spec[3] = _wear_key(region,appearance_variant)
			worn.append(spec)
		boxes = worn
	super._part(parent,label,boxes)
	# Store one construction recipe per shared source mesh, not per actor.
	# Equipment discarded by _ready does not need a coarse mesh.
	if label not in ["Harness","FaceAndCap","Pack","Crowbar"]:
		var instance := parent.get_node(NodePath(label)) as MeshInstance3D
		var source_mesh := instance.mesh as ArrayMesh
		if not coarse_mesh_specs.has(source_mesh):
			coarse_mesh_specs[source_mesh] = boxes

func _set_geometry_lod(coarse: bool) -> void:
	if coarse==coarse_detail_active:
		return
	coarse_detail_active = coarse
	for i in range(enemy_meshes.size()):
		var source := full_detail_meshes[i]
		if not coarse:
			enemy_meshes[i].mesh = source
			enemy_mesh_bounds[i] = source.get_aabb()
			continue
		if not coarse_meshes.has(source):
			var boxes: Array = []
			for spec: Array in coarse_mesh_specs.get(source,[]):
				var flat := spec.duplicate()
				flat[4] = 0.0
				boxes.append(flat)
			coarse_meshes[source] = _mesh_for_boxes(boxes) if not boxes.is_empty() else source
		var reduced: ArrayMesh = coarse_meshes[source]
		# All coarse geometry is opaque. Keep the same triangle positions
		# and surface ordering in the depth/shadow pass, but fuse vertices.
		if reduced!=source and reduced.shadow_mesh==null:
			_build_shadow_mesh(reduced)
		enemy_meshes[i].mesh = reduced
		enemy_mesh_bounds[i] = reduced.get_aabb()

func _build_shadow_mesh(source: ArrayMesh) -> void:
	# Surface correspondence is required by the renderer. Do not combine
	# surfaces or change triangle topology, and never mutate visible arrays.
	for surface in range(source.get_surface_count()):
		var material := source.surface_get_material(surface) as StandardMaterial3D
		if material==null or material.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:
			return
	var shadow := ArrayMesh.new()
	for surface in range(source.get_surface_count()):
		var arrays := source.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var unique := PackedVector3Array()
		var remap := PackedInt32Array()
		remap.resize(vertices.size())
		var lookup := {}
		for i in range(vertices.size()):
			var point := vertices[i]
			if not lookup.has(point):
				lookup[point] = unique.size()
				unique.append(point)
			remap[i] = int(lookup[point])
		var shadow_indices := PackedInt32Array()
		shadow_indices.resize(indices.size())
		for i in range(indices.size()):
			shadow_indices[i] = remap[indices[i]]
		var shadow_arrays := []
		shadow_arrays.resize(Mesh.ARRAY_MAX)
		shadow_arrays[Mesh.ARRAY_VERTEX] = unique
		shadow_arrays[Mesh.ARRAY_INDEX] = shadow_indices
		shadow.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,shadow_arrays)
	source.shadow_mesh = shadow

# Physical cloth gaps, not transparent decals. Keep the joints, feet and palm
# contact geometry unchanged; all pieces are merged into the existing part mesh.
func _distress_clothing(parent: Node3D,label: String,boxes: Array) -> Array:
	var torn_side := -1.0 if appearance_variant%2==0 else 1.0
	if label=="Sleeve" and signf(parent.position.x)==torn_side:
		# The exposed arm is narrower than the sleeve; the hem stops at three
		# different heights so the missing cloth is visible in silhouette.
		var result := [
			_box(Vector3(0,-0.095,0),Vector3(0.097,0.21,0.115),SKIN),
			_box(Vector3(0,-0.035,0),Vector3(0.14,0.075,0.16),JACKET_LIGHT)]
		var hems := [-0.112,-0.166,-0.135] if appearance_variant!=1 else [-0.158,-0.102,-0.146]
		for i in range(3):
			var bottom: float = hems[i]
			var top := -0.058
			var x := float(i-1)*0.041
			result.append(_box(Vector3(x,(top+bottom)*0.5,0),Vector3(0.043,top-bottom,0.151),JACKET, "cloth",0.004))
		return result
	if label=="Thigh" and signf(parent.position.x)==-torn_side:
		# Two uneven cloth panels around a missing strip, with an inset leg
		# underneath. Retain the original knee reinforcement.
		var result := [
			_box(Vector3(0,-0.12,0),Vector3(0.104,0.25,0.129),SKIN),
			boxes[1]]
		var upper_edges := [-0.085,-0.116,-0.072]
		var lower_edges := [-0.137,-0.160,-0.125]
		for i in range(3):
			var x := float(i-1)*0.045
			var upper: float = upper_edges[i]
			var lower: float = lower_edges[i]
			result.append(_box(Vector3(x,(-0.005+upper)*0.5,0),Vector3(0.046,-0.005-upper,0.165),PANTS,"cloth",0.004))
			result.append(_box(Vector3(x,(-0.245+lower)*0.5,0),Vector3(0.046,lower+0.245,0.165),PANTS_DARK,"cloth",0.004))
		return result
	if label=="Jacket":
		var result := boxes.duplicate()
		# Raised repair patch and three broad stitches on the back, readable
		# without another material or decal pass.
		result.append(_box(Vector3(-0.078,0.135,-0.117),Vector3(0.10,0.084,0.016),JACKET_DARK,"cloth",0.004))
		for i in range(3):
			result.append(_box(Vector3(-0.110+float(i)*0.032,0.168,-0.127),Vector3(0.019,0.009,0.008),JACKET_LIGHT,"cloth",0.002))
		return result
	return boxes

func _raw_box(at: Vector3,size: Vector3,tint: Color,finish: String,bevel: float=-1.0) -> Array:
	return [at,size,tint,finish,bevel]

func _box(at: Vector3,size: Vector3,tint: Color,finish: String="",bevel: float=-1.0) -> Array:
	var original := [JACKET,JACKET_LIGHT,JACKET_DARK,PANTS,PANTS_DARK,SKIN,SKIN_LIGHT,SKIN_DARK]
	var index := original.find(tint)
	var mapped := tint
	if index >= 0:
		mapped = Color(PALETTES[infected_kind][index])
		if index < 3:
			var cloth_tint := Color(["#687567","#84705c","#576671","#817e69"][outfit_variant])
			mapped = mapped.lerp(cloth_tint,0.32 if outfit_variant!=0 else 0.0)
		if index < 5:
			mapped = mapped.darkened(appearance_variant*0.045)
	return _raw_box(at,size,mapped,_finish(tint) if finish.is_empty() else finish,bevel)

# One shared, vertex-colored mesh per species/outfit/face/phase. These are
# deliberately simpler 3D crowd silhouettes, not replacements for the hero rig.
func _crowd_box(st: SurfaceTool,at: Transform3D,center: Vector3,size: Vector3,tint: Color) -> void:
	var half := size*0.5
	for axis in range(3):
		var u := (axis+1)%3
		var v := (axis+2)%3
		for sign_value: float in [-1.0,1.0]:
			var n := Vector3.ZERO
			n[axis] = sign_value
			var points: Array[Vector3] = []
			for uv: Vector2 in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
				var p := center
				p[axis] += half[axis]*sign_value
				p[u] += half[u]*uv.x
				p[v] += half[v]*uv.y
				points.append(at*p)
			_face(st,points,at.basis*n,tint)

# Nominal steady-state gait of the articulated rig. The compact mesh
# uses the same variant offset, limp, stance/swing and crawl drag.
# Deliberately excludes per-actor IK, inertia and speed adaptation.
func _crowd_limb_angles(frame: int,i: int) -> Vector4:
	var moving := frame>0
	var runner := infected_kind=="runner"
	var special := infected_kind=="special"
	var crawler := infected_kind=="crawler"
	var cycle := (float(frame-1)/CROWD_PHASES if moving else 0.0)+appearance_variant*0.117
	var t := cycle*TAU
	if moving and infected_kind=="walker":
		cycle += sin(t)*0.055+sin(2.0*t+0.4)*0.018
	t = cycle*TAU
	var side := -1.0 if i==0 else 1.0
	var lead := -1.0 if appearance_variant%2==0 else 1.0
	var limping := infected_kind=="walker" and side==lead
	var stance := 0.52 if runner else 0.67 if special else 0.72 if limping else 0.60
	var stride := _stride(cycle+0.5*i,stance) if moving else Vector2.ZERO
	var hip := stride.x*(0.76 if runner else 0.48 if special else 0.24 if limping else 0.40)
	var knee := 0.07+stride.y*(0.90 if runner else 0.44 if special else 0.19 if limping else 0.52)
	var arm := (-0.65 if i==0 else -0.29)-stride.x*(0.72 if runner else 0.13 if special else 0.28)
	var elbow := (-0.62 if runner else -0.23)-stride.y*(0.22 if runner else 0.10)
	if crawler:
		var pull := sin(t+PI*i+0.18*i) if moving else 0.0
		var drag := sin(t+PI*i-0.55) if moving else 0.0
		var recovery := smoothstep(-0.15,0.75,cos(t+PI*i-0.65)) if moving else 0.0
		hip = -0.12+0.13*drag-0.075*recovery
		knee = 0.18+0.15*maxf(0.0,-drag)+0.16*recovery
		arm = -1.10-0.52*pull
		elbow = -0.35-0.48*maxf(0.0,pull)
	return Vector4(hip,knee,arm,elbow)

# Pelvis-relative joint transforms, evaluated only when baking shared meshes.
# The reference branch is retained for geometric comparison in tests.
func _crowd_skeleton(frame: int,matched: bool = true) -> Array[Transform3D]:
	var moving := frame>0
	var crawler := infected_kind=="crawler"
	var runner := infected_kind=="runner"
	var special := infected_kind=="special"
	var cycle := (float(frame-1)/CROWD_PHASES if moving else 0.0)+appearance_variant*0.117
	var t := cycle*TAU
	if moving and infected_kind=="walker":
		cycle += sin(t)*0.055+sin(2.0*t+0.4)*0.018
		t = cycle*TAU
	var stagger := sin(t*2.0+0.5) if moving else sin(t)*0.35
	var lean := 0.33 if runner else 0.24 if special else 0.16
	var shift: float = (sin(t)*0.8+sin(2.0*t+0.4)*0.2)*(0.14 if infected_kind=="walker" else 0.055 if runner else 0.09 if special else 0.045)*[0.86,1.0,1.14][appearance_variant] if moving else 0.0
	var gait_pitch := stagger*(0.025 if runner else 0.075 if special else 0.045) if moving else 0.0
	var crawl_load_nominal := smoothstep(-0.35,0.35,cos(t))-smoothstep(-0.35,0.35,-cos(t)) if crawler and moving else 0.0
	var crawl_twist_nominal := -crawl_load_nominal*0.055
	var hip_base := Transform3D(Basis(Vector3.RIGHT,1.38 if crawler else 0.0),Vector3.ZERO)
	var spine := hip_base*Transform3D(Basis(Vector3.RIGHT,0.05 if crawler else lean),Vector3(0,0.09,0))
	var neck := spine*Transform3D(Basis(Vector3.RIGHT,-0.87 if crawler else -0.06),Vector3(0,0.40,0))
	if matched:
		hip_base.basis *= Basis(Vector3.UP,crawl_twist_nominal)
		var pitch := (0.05 if crawler else lean)+gait_pitch+((float(appearance_variant)-1.0)*0.026 if not crawler else 0.0)
		var spine_angles := Vector3(pitch,0.10*stagger+0.5*shift-crawl_twist_nominal*0.55,0.06*stagger+shift)
		spine = hip_base*Transform3D(Basis.from_euler(spine_angles),Vector3(crawl_load_nominal*0.018,0.09,0))
		var head_angles := Vector3((-0.87 if crawler else -lean*0.35)-gait_pitch*0.65,0.08*stagger-shift*0.35,0.09+0.04*stagger-shift*0.6)
		var head_scale := Vector3(0.92,0.94,0.94)
		if appearance_variant==1:
			head_scale *= Vector3(1.05,0.97,1.02)
		elif appearance_variant==2:
			head_scale *= Vector3(0.95,1.04,0.98)
		if runner:
			head_scale *= Vector3(0.97,1.0,0.95)
		elif special:
			head_scale *= Vector3(0.88,0.88,0.90)
		neck = spine*Transform3D(Basis.from_euler(head_angles)*Basis.from_scale(head_scale),Vector3(0,0.40,0))
	var joints: Array[Transform3D] = [hip_base,spine,neck]
	for i in range(2):
		var side := -1.0 if i==0 else 1.0
		var angles := _crowd_limb_angles(frame,i)
		var hip := hip_base*Transform3D(Basis(Vector3.RIGHT,angles.x),Vector3(side*0.079,0,0))
		var knee := hip*Transform3D(Basis(Vector3.RIGHT,angles.y),Vector3(0,-0.24,0))
		var drag := smoothstep(-0.15,0.75,cos(t+PI*i-0.65)) if matched and crawler and moving else 0.0
		var foot := knee*Transform3D(Basis(Vector3.RIGHT,-angles.x-angles.y+0.08*drag),Vector3(0,-0.22,0))
		var shoulder := spine*Transform3D(Basis.from_euler(Vector3(angles.z,0,side*(0.28 if special else 0.15))),Vector3(side*0.205,0.315,0))
		var elbow := shoulder*Transform3D(Basis(Vector3.RIGHT,angles.w),Vector3(0,-0.18,0))
		var hand := elbow*Transform3D(Basis.IDENTITY,Vector3(0,-0.16,0))
		joints.append_array([hip,knee,foot,shoulder,elbow,hand])
	return joints

func _crowd_mesh(frame: int) -> ArrayMesh:
	var key := infected_kind+":"+str(appearance_variant)+":"+str(outfit_variant)+":"+str(frame)
	if crowd_pose_cache.has(key):
		return crowd_pose_cache[key]
	if crowd_material==null:
		crowd_material = StandardMaterial3D.new()
		crowd_material.vertex_color_use_as_albedo = true
		crowd_material.roughness = 0.94
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var palette: Array = PALETTES[infected_kind]
	var cloth := Color(palette[0]).lerp(Color(["#687567","#84705c","#576671","#817e69"][outfit_variant]),0.32 if outfit_variant!=0 else 0.0)
	var dark := Color(palette[2])
	var pants := Color(palette[3]).darkened(appearance_variant*0.045)
	var boots := Color("#353932")
	var skin := Color(palette[5])
	var shade := Color(palette[7])
	var hair := Color(["#393832","#51473f","#292e30"][appearance_variant])
	var special := infected_kind=="special"
	var joints := _crowd_skeleton(frame)
	var hip_base := joints[0]
	var spine := joints[1]
	_crowd_box(st,hip_base,Vector3(0,0.035,0),Vector3(0.285,0.12,0.20),pants)
	_crowd_box(st,spine,Vector3(0,0.18,0),Vector3(0.34,0.36,0.225),cloth)
	_crowd_box(st,spine,Vector3(0,0.31,0),Vector3(0.37,0.10,0.23),cloth.lightened(0.12))
	_crowd_box(st,spine,Vector3(0,0.17,0.118),Vector3(0.022,0.30,0.018),dark)
	var neck := joints[2]
	_crowd_box(st,neck,Vector3(0,0.15,0),Vector3(0.30,0.27,0.265),skin)
	_crowd_box(st,neck,Vector3(0,0.275,-0.018),Vector3(0.31,0.026 if appearance_variant==1 else 0.065,0.245),hair)
	if appearance_variant==2:
		_crowd_box(st,neck,Vector3(0.10,0.21,-0.13),Vector3(0.13,0.17,0.06),hair)
	_crowd_box(st,neck,Vector3(0,0.057,0.10),Vector3(0.21,0.055,0.08),shade)
	for i in range(2):
		var side := -1.0 if i==0 else 1.0
		_crowd_box(st,neck,Vector3(side*0.073,0.175,0.138),Vector3(0.042,0.020,0.012),Color("#c2bdb0"))
		var index := 3+i*6
		var hip := joints[index]
		var knee := joints[index+1]
		var foot := joints[index+2]
		_crowd_box(st,hip,Vector3(0,-0.12,0),Vector3(0.135,0.25,0.165),pants)
		_crowd_box(st,knee,Vector3(0,-0.105,0),Vector3(0.12,0.22,0.14),pants.darkened(0.12))
		_crowd_box(st,foot,Vector3(0,-0.023,0.045),Vector3(0.14,0.09,0.23),boots)
		var shoulder := joints[index+3]
		var elbow := joints[index+4]
		var hand := joints[index+5]
		_crowd_box(st,shoulder,Vector3(0,-0.09,0),Vector3(0.17,0.19,0.19) if special else Vector3(0.125,0.19,0.155),cloth)
		_crowd_box(st,elbow,Vector3(0,-0.075,0),Vector3(0.108,0.16,0.13),dark)
		_crowd_box(st,hand,Vector3(0,-0.05,0),Vector3(0.10,0.14 if special else 0.10,0.105),skin)
	st.index()
	var mesh := st.commit()
	mesh.surface_set_material(0,crowd_material)
	crowd_pose_cache[key] = mesh
	return mesh

func _set_crowd_pose(state: String,phase: float,yaw: float,delta: float,scheduled_heading: bool = false) -> void:
	if not is_instance_valid(crowd_proxy):
		crowd_proxy = MeshInstance3D.new()
		crowd_proxy.name = "CrowdProxy"
		add_child(crowd_proxy)
	if not crowd_active:
		body.visible = false
		crowd_proxy.visible = true
		crowd_proxy.rotation.y = body.rotation.y
		crowd_active = true
		crowd_frame = -1
		crowd_heading_elapsed = 0.0
		crowd_heading_state = ""
		crowd_ground_elapsed = 1.0
		crowd_ground_normal = Vector3.UP
		crowd_ground_cache_frame = -1
		crowd_ground_from_physics = false
		crowd_ground_edge_valid = false
		smoothing_active = false
		reset_terrain_contact()
		_reset_palm_contact()
		_clear_pivot()
		# Hidden render hierarchy must not inherit every root movement.
		# Preserve local pose, keep ownership and resources in the tree.
		if crowd_park_body_enabled:
			crowd_saved_body_transform = body.transform
			body.top_level = true
			crowd_body_parked = true
	var pending_height := 0.0
	var height_changed := false
	var frame := 0
	if state in ["walk","run","crouch_walk"]:
		# Nearest cyclic sample rather than always lagging by up to 1/8 cycle.
		frame = 1+posmod(roundi(_individual_gait_phase(phase)*CROWD_PHASES),CROWD_PHASES)
	if crowd_frame!=frame:
		crowd_frame = frame
		var pose_mesh := _crowd_mesh(frame)
		if not crowd_external_pose or crowd_proxy.mesh==null:
			crowd_proxy.mesh = pose_mesh
			crowd_mesh_swaps += 1
		var height := -pose_mesh.get_aabb().position.y+0.003
		if crowd_ground_enabled and crowd_ground_reuse_enabled:
			# Grounding writes the final height after heading has settled.
			pass
		elif crowd_combined_transform:
			height_changed = crowd_proxy.position.y!=height
			pending_height = height
			if not height_changed:
				crowd_height_skips += 1
		else:
			crowd_proxy.position.y = height
		crowd_pose_updates += 1
	var current_yaw := crowd_proxy.rotation.y
	var error := absf(wrapf(yaw-current_yaw,-PI,PI))
	# Compact actors retain every pose change; only small heading writes
	# are coalesced to 30 Hz. Sharp turns/state changes remain immediate.
	crowd_heading_elapsed += maxf(delta,0.0)
	var interval := 1.0/30.0
	if scheduled_heading and crowd_heading_budget_enabled and state==crowd_heading_state and error<0.25 and crowd_heading_elapsed+0.000001<interval:
		crowd_heading_skips += 1
		if height_changed:
			crowd_proxy.position.y = pending_height
		return
	if error>0.001:
		var next_yaw := lerp_angle(current_yaw,yaw,1.0-exp(-crowd_heading_elapsed*18.0))
		if height_changed:
			# Proxy has a pure yaw rotation and unit local scale by construction.
			# Retain the original local position on both horizontal axes.
			var at := crowd_proxy.position
			at.y = pending_height
			crowd_proxy.transform = Transform3D(Basis(Vector3.UP,next_yaw),at)
			crowd_combined_writes += 1
		else:
			crowd_proxy.rotation.y = next_yaw
	elif height_changed:
		crowd_proxy.position.y = pending_height
	crowd_heading_elapsed = 0.0
	crowd_heading_state = state

# Exact vertex support against a locally planar surface, in proxy-local
# units. The transpose handles nonuniform species scale and current yaw.
func _crowd_ground_height(mesh: ArrayMesh,normal: Vector3) -> float:
	var flat := -mesh.get_aabb().position.y+0.003
	var vertical := normal.dot(global_basis.y)
	if vertical<=0.001 or normal.y>=0.99999:
		return flat
	var direction := crowd_proxy.global_basis.transposed()*normal/vertical
	if not mesh.has_meta(&"_crowd_support_vertices"):
		var vertices: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var unique := {}
		for vertex in vertices:
			unique[vertex] = true
		var points := PackedVector3Array()
		for vertex in unique:
			points.append(vertex)
		mesh.set_meta(&"_crowd_support_vertices",points)
	var points: PackedVector3Array = mesh.get_meta(&"_crowd_support_vertices")
	# For a bounded slope disk, a vertex above another by more than
	# max_slope * horizontal_distance can never be the support minimum.
	# Prune using the lowest vertex; retain exact fallback outside the disk.
	if crowd_ground_pruned and Vector2(direction.x,direction.z).length_squared()<=CROWD_SUPPORT_SLOPE_LIMIT*CROWD_SUPPORT_SLOPE_LIMIT and absf(direction.y-1.0)<0.00001:
		if not mesh.has_meta(&"_crowd_support_lower"):
			var lowest := points[0]
			for point in points:
				if point.y<lowest.y:
					lowest = point
			var lower := PackedVector3Array()
			for point in points:
				var offset := point-lowest
				if offset.y<=CROWD_SUPPORT_SLOPE_LIMIT*Vector2(offset.x,offset.z).length()+0.00001:
					lower.append(point)
			mesh.set_meta(&"_crowd_support_lower",lower)
		points = mesh.get_meta(&"_crowd_support_lower")
	crowd_ground_queries += 1
	crowd_ground_point_visits += points.size()
	var minimum := INF
	for point in points:
		minimum = minf(minimum,direction.dot(point))
	var limit := 0.18 if infected_kind=="crawler" else 0.12
	return flat+clampf(0.003-minimum-flat,-limit,limit)

# A level-author-certified unobstructed box top can prove that the
# entire sampled disk lies within a planar face. Never infer this
# property from an arbitrary collider's AABB or mesh bounds.
func _crowd_box_interior(origin: Vector3,normal: Vector3,radius: float) -> bool:
	if not crowd_ground_box_enabled or not crowd_ground_from_physics:
		return false
	var shape_node: CollisionShape3D = actor.visual_floor_shape
	if not is_instance_valid(shape_node) or shape_node.disabled or not shape_node.shape is BoxShape3D:
		return false
	var transform := shape_node.global_transform
	var size: Vector3 = shape_node.shape.size
	if crowd_ground_box_cache_enabled:
		if crowd_box_cached_shape==shape_node and crowd_box_cached_transform==transform and crowd_box_cached_size==size and crowd_box_cached_normal==normal and crowd_box_cached_radius==radius:
			crowd_ground_box_cache_hits += 1
		else:
			if transform.basis.y.normalized().dot(normal)<0.99999 or absf(transform.basis.determinant())<0.000001:
				return false
			var inv := transform.basis.inverse()
			var row_x := Vector3(inv.x.x,inv.y.x,inv.z.x)
			var row_z := Vector3(inv.x.z,inv.y.z,inv.z.z)
			# Vertical projection onto the same face plane as V6.
			crowd_box_projection_x = row_x-normal*(row_x.y/normal.y)
			crowd_box_projection_z = row_z-normal*(row_z.y/normal.y)
			crowd_box_plane_point = transform.origin+transform.basis.y*size.y*0.5
			crowd_box_limits = Vector2(size.x,size.z)*0.5-Vector2(Vector2(crowd_box_projection_x.x,crowd_box_projection_x.z).length(),Vector2(crowd_box_projection_z.x,crowd_box_projection_z.z).length())*radius-Vector2.ONE*0.005
			crowd_box_cached_shape = shape_node
			crowd_box_cached_transform = transform
			crowd_box_cached_size = size
			crowd_box_cached_normal = normal
			crowd_box_cached_radius = radius
			crowd_ground_box_cache_builds += 1
		var offset := origin-crowd_box_plane_point
		return absf(normal.dot(offset))<=0.045 and absf(crowd_box_projection_x.dot(offset))<crowd_box_limits.x and absf(crowd_box_projection_z.dot(offset))<crowd_box_limits.y
	var local_normal := transform.basis.y.normalized()
	if local_normal.dot(normal)<0.99999:
		return false
	var half: Vector3 = shape_node.shape.size*0.5
	# Project the center onto the top plane along world vertical, as
	# in the original neighborhood rays.
	var projected := origin-Vector3.UP*(normal.dot(origin-transform.origin-transform.basis.y*half.y)/normal.y)
	var inv := transform.basis.inverse()
	var local := inv*(projected-transform.origin)
	# Bound the projected horizontal disk via the two inverse rows.
	var dx := inv*(Vector3.RIGHT-Vector3.UP*normal.x/normal.y)
	var dz := inv*(Vector3.BACK-Vector3.UP*normal.z/normal.y)
	var margin_x := radius*Vector2(dx.x,dz.x).length()+0.005
	var margin_z := radius*Vector2(dx.z,dz.z).length()+0.005
	return absf(normal.dot(projected-origin))<=0.045 and absf(local.x)+margin_x<half.x and absf(local.z)+margin_z<half.z

# Conservative four-point neighborhood check. This rejects extrapolation
# of a sloped plane at sampled discontinuities; it is not per-foot IK.
func _crowd_guard_ground(origin: Vector3,normal: Vector3,delta: float) -> Vector3:
	if not crowd_ground_edge_guard_enabled or normal.y>=0.99999:
		crowd_ground_edge_valid = false
		return normal
	var radius := 0.55 if infected_kind=="crawler" else 0.30
	if _crowd_box_interior(origin,normal,radius):
		crowd_ground_box_accepts += 1
		crowd_ground_edge_valid = false
		return normal
	crowd_ground_edge_elapsed += maxf(delta,0.0)
	if not crowd_ground_edge_valid or crowd_ground_edge_elapsed>=0.10 or origin.distance_squared_to(crowd_ground_edge_origin)>0.0064 or normal.dot(crowd_ground_edge_normal)<0.99999:
		crowd_ground_edge_valid = true
		crowd_ground_edge_elapsed = 0.0
		crowd_ground_edge_origin = origin
		crowd_ground_edge_normal = normal
		crowd_ground_edge_planar = true
		var low := INF
		var high := -INF
		for direction in [Vector3.RIGHT,Vector3.LEFT,Vector3.FORWARD,Vector3.BACK]:
			var hit := _ground_probe(origin+direction*radius)
			crowd_ground_edge_probes += 1
			if hit.is_empty() or Vector3(hit.normal).dot(normal)<0.995:
				crowd_ground_edge_planar = false
				break
			var residual := normal.dot(Vector3(hit.position)-origin)
			low = minf(low,residual)
			high = maxf(high,residual)
			if absf(residual)>0.045 or high-low>0.025:
				crowd_ground_edge_planar = false
				break
		if not crowd_ground_edge_planar:
			crowd_ground_edge_rejections += 1
	return normal if crowd_ground_edge_planar else Vector3.UP

func _update_crowd_ground(delta: float) -> void:
	crowd_ground_elapsed += maxf(delta,0.0)
	var origin := actor.global_position
	# Only consume a certificate from a completed local movement in this
	# exact physics tick and position. Replicas/teleports use the ray path.
	var fresh_contact: bool = crowd_ground_physics_enabled and actor.visual_floor_tick==Engine.get_physics_frames() and actor.visual_floor_position==origin
	if fresh_contact:
		var normal: Vector3 = actor.visual_floor_normal
		crowd_ground_normal = normal if normal.y>=0.85 else Vector3.UP
		crowd_ground_elapsed = 0.0
		crowd_ground_origin = origin
		crowd_ground_from_physics = true
		crowd_ground_physics_reuses += 1
	elif crowd_ground_from_physics or crowd_ground_elapsed>=0.10 or origin.distance_squared_to(crowd_ground_origin)>0.09 or (crowd_ground_edge_guard_enabled and absf(crowd_ground_normal.dot(origin-crowd_ground_origin))>0.025):
		crowd_ground_from_physics = false
		crowd_ground_elapsed = 0.0
		crowd_ground_origin = origin
		crowd_ground_normal = Vector3.UP
		var hit := _ground_probe(origin)
		crowd_ground_samples += 1
		if not hit.is_empty() and absf(float(hit.position.y)-origin.y)<0.045 and Vector3(hit.normal).y>=0.85:
			crowd_ground_normal = hit.normal
	var support_normal := _crowd_guard_ground(origin,crowd_ground_normal,delta) if crowd_ground_enabled else crowd_ground_normal
	var height := 0.0
	if crowd_ground_reuse_enabled:
		var proxy_basis := crowd_proxy.global_basis
		var root_basis := global_basis
		if crowd_ground_cache_frame==crowd_frame and crowd_ground_cache_normal==support_normal and crowd_ground_cache_basis==proxy_basis and crowd_ground_cache_root_basis==root_basis:
			height = crowd_ground_cache_height
			crowd_ground_reuses += 1
		else:
			height = _crowd_ground_height(_crowd_mesh(crowd_frame),support_normal)
			crowd_ground_cache_frame = crowd_frame
			crowd_ground_cache_basis = proxy_basis
			crowd_ground_cache_root_basis = root_basis
			crowd_ground_cache_normal = support_normal
			crowd_ground_cache_height = height
	else:
		height = _crowd_ground_height(_crowd_mesh(crowd_frame),support_normal)
	if absf(crowd_proxy.position.y-height)>0.00001:
		crowd_proxy.position.y = height
		crowd_ground_adjustments += 1

func set_crowd_external_pose(enabled: bool) -> void:
	if crowd_external_pose==enabled:
		return
	crowd_external_pose = enabled
	if not enabled and crowd_active and is_instance_valid(crowd_proxy) and crowd_frame>=0:
		var pose_mesh := _crowd_mesh(crowd_frame)
		if crowd_proxy.mesh!=pose_mesh:
			crowd_proxy.mesh = pose_mesh
			crowd_mesh_swaps += 1

func _restore_crowd_rig() -> bool:
	if not crowd_active:
		return false
	crowd_active = false
	crowd_external_pose = false
	crowd_proxy.visible = false
	if crowd_body_parked:
		body.top_level = false
		body.transform = crowd_saved_body_transform
		crowd_body_parked = false
	body.rotation.y = crowd_proxy.rotation.y
	body.visible = true
	enemy_initialized = false
	motion_initialized = false
	lod_elapsed = 0.0
	return true

func _physics_process(delta: float) -> void:
	if not is_instance_valid(actor) or not is_instance_valid(actor.sprite):
		return
	var profile_start := Time.get_ticks_usec() if motion_profile_enabled else 0
	var sprite: AnimatedSprite3D = actor.sprite
	var clip := sprite.animation
	if clip!=visual_cached_clip or sprite.sprite_frames!=visual_cached_frames:
		visual_cached_clip = clip
		visual_cached_frames = sprite.sprite_frames
		var name := str(clip)
		visual_cached_state = name.trim_suffix("_"+name.get_slice("_",name.get_slice_count("_")-1))
		visual_cached_count = maxi(sprite.sprite_frames.get_frame_count(clip),1)
	var state := visual_cached_state
	var phase := (float(sprite.frame)+sprite.frame_progress)/float(visual_cached_count)
	var direction: Vector3 = actor.world_to_walk(actor.facing)
	var yaw := atan2(direction.x,direction.z) if direction.length_squared()>0.001 else (crowd_proxy.rotation.y if crowd_active else body.rotation.y)
	var downed: bool = not actor.active or actor.knockdown_time>0.0
	if state == "attack":
		var duration: float = ATTACK_DURATION[infected_kind]
		phase = clampf(1.0-actor.attack_time/duration,0.0,1.0)
	var camera := get_viewport().get_camera_3d()
	_refresh_animation_budget(camera)
	var hit_feedback := sprite.modulate.r>0.95 and sprite.modulate.g<0.7
	if downed:
		combat_recovery_remaining = 0.0
	elif state in ["attack","hurt"] or hit_feedback:
		combat_recovery_remaining = COMBAT_RECOVERY_HOLD
	else:
		combat_recovery_remaining = maxf(0.0,combat_recovery_remaining-maxf(delta,0.0))
	var recovering := combat_recovery_remaining>0.00001
	var crowd_safe := not downed and collapse_progress<=0.0 and not hit_feedback and state in ["idle","walk","run","crouch_walk"]
	if crowd_safe and recovering and crowd_enabled and crowd_preferred:
		combat_recovery_holds += 1
		crowd_safe = false
	if crowd_enabled and crowd_preferred and crowd_safe and animation_budget_enabled and is_physics_processing():
		# Cheap presentation path: no IK, joint hierarchy, spring or raycasts.
		# The ranking already projects each actor every six physics ticks.
		# Only the compact representation may reuse this cosmetic tier.
		# Full rigs and combat transitions still evaluate the live camera.
		if crowd_fast_path_enabled and is_instance_valid(camera) and crowd_camera_id==camera.get_instance_id() and Engine.get_physics_frames()-crowd_camera_stamp<6:
			animation_lod = crowd_camera_tier
			crowd_camera_reuses += 1
		else:
			animation_lod = _camera_animation_lod(camera)
		set_hit_flash(false)
		_set_crowd_pose(state,phase,yaw,delta,true)
		if crowd_ground_enabled:
			_update_crowd_ground(delta)
		# An ordinary locomotion state ends any earlier impact latch.
		impact_latched = false
		impact_direction = Vector3.ZERO
		var root_position := actor.global_position
		var displacement := root_position-last_actor_position
		var travel := displacement/maxf(delta,0.0001) if actor.is_physics_processing() else actor.velocity
		impact_travel = travel.limit_length(12.0) if motion_initialized and state!="idle" and displacement.length()<=0.75 else Vector3.ZERO
		last_actor_position = root_position
		motion_initialized = true
		if motion_profile_enabled:
			motion_profile_proxy_usec += Time.get_ticks_usec()-profile_start
			motion_profile_proxy_ticks += 1
		return
	var tier := _camera_animation_lod(camera)
	var promoted := _restore_crowd_rig()
	_capture_impact_travel(state,downed)
	_sample_infected_motion(state,yaw,delta,downed)
	_update_stride_scale(state,delta,downed)
	# Hit feedback is never throttled, including off-screen damage and death.
	set_hit_flash(hit_feedback)
	var alert: String = actor.alert_state
	var changed := promoted or not lod_started or tier!=animation_lod or state!=lod_previous_state or downed!=lod_previous_downed or alert!=lod_previous_alert
	lod_previous_alert = alert
	lod_started = true
	animation_lod = tier
	# Keep the original chamfered silhouettes through the entire near/mid
	# guard band, including on the tick an actor returns to the camera.
	_set_geometry_lod(tier==2)
	lod_previous_state = state
	lod_previous_downed = downed
	lod_elapsed += maxf(delta,0.0)
	lod_ticks += 1
	# Preserve the original offscreen schedule. Within the near guard band,
	# stagger less important actors when the number of visible rigs is high.
	var interval := 1 if tier==0 else 2 if tier==1 else 4
	var slot := 0
	# Near scheduled rigs use budget_slot below; interval one needs no hash.
	if not preparation_fast_enabled:
		slot = posmod(int(str(actor.get_meta("id","")).hash()),interval)
	var schedule_tick := lod_ticks
	var urgent := state in ["attack","hurt"] or (recovering and tier==0) or pivot_active or (downed and collapse_progress<1.0) or (not downed and collapse_progress>0.0)
	var dense := false
	var overdue := false
	if tier==0 and animation_budget_enabled and is_physics_processing() and is_instance_valid(camera):
		interval = 1 if urgent else budget_interval
		dense = budget_dense and not urgent and not downed
		changed = changed or dense!=budget_previous_dense
		slot = budget_slot
		schedule_tick = Engine.get_physics_frames()
		changed = changed or interval<budget_previous_interval
		overdue = lod_elapsed>=maxf(delta,0.0)*interval
	elif preparation_fast_enabled and interval>1:
		slot = posmod(int(str(actor.get_meta("id","")).hash()),interval)
	if preparation_fast_enabled and (tier==0 or interval==1):
		preparation_hash_skips += 1
	budget_previous_interval = interval
	budget_previous_dense = dense
	var smooth := budget_smoothing_enabled and budget_smooth_priority and dense and tier==0 and interval>1 and not downed and infected_kind!="crawler" and state in ["idle","walk","run","crouch_walk"]
	if not changed and not overdue and interval>1 and (schedule_tick+slot)%interval!=0:
		if smooth:
			_advance_pose_smoothing(delta)
		if motion_profile_enabled:
			var finished := Time.get_ticks_usec()
			motion_profile_prepare_usec += finished-profile_start
			motion_profile_full_usec += finished-profile_start
			motion_profile_full_ticks += 1
		return
	_prepare_pose_smoothing(smooth and not changed)
	body_pose_updates += 1
	var pose_delta := lod_elapsed
	lod_elapsed = 0.0
	ambient_clock += pose_delta
	_begin_contact_probes()
	var pose_yaw := _pivot_yaw(state,yaw,pose_delta,downed,tier)
	# aim_direction is already replicated. It describes heading, not a
	# guaranteed visible target; never query the player through walls.
	look_direction = actor.aim_direction if tier==0 else Vector3.ZERO
	_sample_terrain_preview(state,pose_yaw,pose_delta,downed,1 if dense else tier)
	# Resolve loose geometry before the pose's low-body clearance calculation.
	_update_fabric_motion(state,pose_delta,downed,1 if dense else tier,_ambient_wind() if tier==0 and not dense else Vector3.ZERO)
	if not downed and state in ["walk","run","crouch_walk"]:
		phase = _individual_gait_phase(phase)
	# Outside both visibility guard bands, settle small facial/hand joints
	# once per state transition. Combat and collapse retain their pose updates.
	var detailed := (tier==0 and not dense) or changed or state in ["attack","hurt"] or collapse_progress>0.0
	var pose_started := Time.get_ticks_usec() if motion_profile_enabled else 0
	if motion_profile_enabled:
		motion_profile_prepare_usec += pose_started-profile_start
	apply_infected_pose(state,phase,pose_yaw,pose_delta,downed,alert,ambient_clock,detailed,tier==0 and not dense)
	var contact_started := Time.get_ticks_usec() if motion_profile_enabled else 0
	if motion_profile_enabled:
		motion_profile_pose_usec += contact_started-pose_started
	if tier==0:
		_update_infected_contact(pose_delta,state,downed)
	else:
		reset_terrain_contact()
		_reset_palm_contact()
	if tier==0 and not downed and state not in ["attack","hurt"]:
		_early_rise_chest_clearance()
	_end_contact_probes()
	if smooth and not changed and not pivot_active:
		_finish_pose_smoothing(maxf(delta,0.0)*interval)
	if motion_profile_enabled:
		var finished := Time.get_ticks_usec()
		motion_profile_contact_usec += finished-contact_started
		motion_profile_full_usec += finished-profile_start
		motion_profile_full_ticks += 1

func _prepare_pose_smoothing(continuing: bool) -> void:
	if not continuing:
		smoothing_active = false
		return
	for i in range(smoothing_joints.size()):
		var joint := smoothing_joints[i]
		smoothing_from[i] = joint.rotation
		# Feed the last evaluated pose, not the interpolated display pose,
		# back to the procedural solver on the next evaluation.
		if smoothing_active:
			joint.rotation = smoothing_to[i]
	smoothing_active = false

func _finish_pose_smoothing(duration: float) -> void:
	for i in range(smoothing_joints.size()):
		var joint := smoothing_joints[i]
		smoothing_to[i] = joint.rotation
		joint.rotation = smoothing_from[i]
	smoothing_duration = maxf(duration,0.0001)
	smoothing_elapsed = 0.0
	smoothing_active = true

func _advance_pose_smoothing(delta: float) -> void:
	if not smoothing_active:
		return
	smoothing_elapsed = minf(smoothing_duration,smoothing_elapsed+maxf(delta,0.0))
	var weight := smoothing_elapsed/smoothing_duration
	for i in range(smoothing_joints.size()):
		var a := smoothing_from[i]
		var b := smoothing_to[i]
		smoothing_joints[i].rotation = Vector3(lerp_angle(a.x,b.x,weight),lerp_angle(a.y,b.y,weight),lerp_angle(a.z,b.z,weight))
	smoothing_updates += 1
	if weight>=1.0:
		smoothing_active = false

# One viewport-local ranking per six physics ticks, not one sort per rig.
# The viewport owns the timestamp, so unloading a scene cannot retain rigs.
func _refresh_animation_budget(camera: Camera3D) -> void:
	if not animation_budget_enabled or not is_physics_processing() or not is_instance_valid(camera):
		budget_interval = 1
		budget_slot = 0
		budget_dense = false
		budget_smooth_priority = false
		crowd_preferred = false
		return
	var viewport := get_viewport()
	var tick := Engine.get_physics_frames()
	var stamp: int = viewport.get_meta(BUDGET_STAMP,-100)
	var camera_id := camera.get_instance_id()
	if tick-stamp<6 and viewport.get_meta(&"_voxel_budget_camera",0)==camera_id:
		return
	var rank_started := Time.get_ticks_usec() if motion_profile_enabled else 0
	viewport.set_meta(BUDGET_STAMP,tick)
	viewport.set_meta(&"_voxel_budget_camera",camera_id)
	var ranked: Array = []
	var outside: Array = []
	var viewport_rect := viewport.get_visible_rect()
	var short_side := minf(viewport_rect.size.x,viewport_rect.size.y)
	var center := viewport_rect.get_center()
	for candidate in get_tree().get_nodes_in_group(BUDGET_GROUP):
		if not candidate.is_physics_processing() or candidate.get_viewport()!=viewport or not candidate.animation_budget_enabled or not candidate.visible:
			continue
		var point := Vector2.ZERO
		if ranking_shared_projection:
			var world_point: Vector3 = candidate.global_position+Vector3.UP*0.55
			if camera.is_position_behind(world_point):
				candidate.crowd_camera_tier = 2
			else:
				point = camera.unproject_position(world_point)
				candidate.crowd_camera_tier = candidate._classify_camera_point(point,viewport_rect,short_side)
				if candidate.crowd_camera_tier==0 and short_side>=1.0:
					ranking_projection_reuses += 1
		else:
			candidate.crowd_camera_tier = candidate._camera_animation_lod(camera)
		candidate.crowd_camera_stamp = tick
		candidate.crowd_camera_id = camera_id
		if candidate.crowd_camera_tier!=0:
			# Only excluded rigs need defaults; ranked rigs receive every field
			# in _assign_pose_budget below, without intermediate writes.
			candidate.budget_interval = 1
			candidate.budget_slot = 0
			candidate.budget_dense = false
			candidate.budget_smooth_priority = false
			candidate.crowd_preferred = false
			outside.append(candidate)
			continue
		preparation_budget_reset_skips += 1
		if not ranking_shared_projection:
			point = camera.unproject_position(candidate.global_position+Vector3.UP*0.55)
		ranked.append([point.distance_squared_to(center),candidate.get_instance_id(),candidate])
	ranked.sort_custom(func(a:Array,b:Array)->bool: return a[1]<b[1] if a[0]==b[0] else a[0]<b[0])
	_assign_pose_budget(ranked)
	if ranked.size()>=CROWD_THRESHOLD:
		for candidate in outside:
			candidate.crowd_preferred = candidate.crowd_enabled
	if motion_profile_enabled:
		ranking_refreshes += 1
		ranking_usec += Time.get_ticks_usec()-rank_started

func _assign_pose_budget(ranked: Array) -> void:
	var remaining := maxi(0,ranked.size()-BUDGET_PROTECTED)
	var dense_horde := ranked.size()>=120
	var interval := clampi(ceili(float(remaining)/BUDGET_OTHER_PER_TICK),1,BUDGET_MAX_INTERVAL)
	var dense_interval := clampi(ceili(float(remaining)/BUDGET_OTHER_PER_TICK),1,DENSE_BUDGET_MAX_INTERVAL)
	for i in range(ranked.size()):
		var rig: Node3D = ranked[i][2]
		rig.budget_dense = dense_horde and rig.dense_budget_enabled and i>=BUDGET_PROTECTED
		rig.budget_smooth_priority = rig.budget_dense and i<BUDGET_PROTECTED+DENSE_SMOOTH_LIMIT
		rig.crowd_preferred = rig.crowd_enabled and ranked.size()>=CROWD_THRESHOLD and i>=CROWD_FULL_RIGS
		rig.budget_interval = 1 if i<BUDGET_PROTECTED else dense_interval if rig.budget_dense else interval
		rig.budget_slot = 0 if i<BUDGET_PROTECTED else posmod(i-BUDGET_PROTECTED,rig.budget_interval)

func _begin_contact_probes() -> void:
	contact_probe_scope = true
	center_probe_sampled = false
	center_probe_hit = {}

func _end_contact_probes() -> void:
	contact_probe_scope = false
	center_probe_sampled = false
	center_probe_hit = {}

func _ground_probe(at: Vector3) -> Dictionary:
	# Root is queried by preview, pivot, replica floor confirmation and rise.
	# Keep limb/forward rays exact, and reject reuse if the actor moves.
	var origin := actor.global_position
	var root_query := contact_probe_scope and at.x==origin.x and at.z==origin.z
	if root_query and center_probe_sampled and center_probe_origin==origin:
		terrain_ray_reuse += 1
		return center_probe_hit
	terrain_ray_count += 1
	var hit := super._ground_probe(at)
	if root_query:
		center_probe_sampled = true
		center_probe_origin = origin
		center_probe_hit = hit
	return hit

# Deterministic but irregular blink placement within successive time windows.
# No random state, timers, per-frame allocations or additional network fields.
func _blink_amount(clock: float) -> float:
	if clock<0.0:
		return 0.0
	var profile: Vector3 = LID_PROFILE[infected_kind]
	var period := profile.z
	var time := clock+ambient_seed*period
	var window := floorf(time/period)
	var local := fposmod(time,period)
	var center := 0.45+fposmod(window*0.61803398875+gait_signature.y,1.0)*(period-0.90)
	var distance := local-center
	var duration := 0.19 if infected_kind=="runner" else 0.27
	return smoothstep(-duration*0.5,-0.025,distance)*(1.0-smoothstep(0.025,duration*0.5,distance))

func _update_eyelids(state: String,alert: String,clock: float,delta: float,downed: bool,windup: float,strike: float,recoil: float) -> void:
	var profile: Vector3 = LID_PROFILE[infected_kind]
	var blink := _blink_amount(clock) if state in ["idle","walk","run","crouch_walk"] and not downed else 0.0
	var base := profile.x
	if alert=="confirm":
		base *= 0.25
	elif alert=="chase":
		base = profile.y
	elif alert=="investigate":
		base *= 0.6
	if state=="attack":
		base = lerpf(profile.x,profile.y,maxf(windup,strike))
	elif state=="hurt":
		base = lerpf(profile.x,0.92,recoil)
	if downed:
		base = 0.94
	for i in range(2):
		var asymmetry := float(appearance_variant-1)*0.035*(1.0 if i==0 else -1.0)
		var target := clampf(lerpf(base+asymmetry,1.0,blink),0.03,1.0)
		eyelid_closure[i] = lerpf(eyelid_closure[i],target,1.0-exp(-maxf(delta,0.0)*42.0))
		lid_pivots[i].scale.y = maxf(0.03,eyelid_closure[i])

# Small facial joint displacements approximate expression without deforming
# the eye sockets, changing AI, or allocating per-frame geometry.
func _update_face_tension(state: String,alert: String,delta: float,downed: bool,windup: float,strike: float,recoil: float) -> void:
	var intensity: float = FACIAL_INTENSITY[infected_kind]
	var target := 0.12
	if alert=="confirm":
		target = -0.42
	elif alert=="investigate":
		target = -0.18
	elif alert=="chase":
		target = 0.48
	if state=="attack":
		target = lerpf(0.18,1.0,maxf(windup*0.65,strike))
	elif state=="hurt":
		target = lerpf(0.12,0.90,recoil)
	if downed:
		target = 0.0
	var dominant := 0 if appearance_variant%2==0 else 1
	for i in range(2):
		var side := -1.0 if i==0 else 1.0
		var asym := 1.0 if i==dominant else 0.73
		var value := target*intensity*(asym if target>0.0 else 1.0)
		face_tension[i] = lerpf(face_tension[i],value,1.0-exp(-maxf(delta,0.0)*24.0))
		var tension := face_tension[i]
		brows[i].rotation.z = side*clampf(tension*0.23,-0.12,0.23)
		brows[i].position = brow_rest[i]+Vector3(0,-tension*0.005,0)
		cheeks[i].position = cheek_rest[i]+Vector3(-side*maxf(tension,0.0)*0.003,maxf(tension,0.0)*0.006,maxf(tension,0.0)*0.003)

# Anticipate heading changes with a separate cervical joint and damped spring.
func _update_neck_pose(state: String,alert: String,clock: float,delta: float,downed: bool) -> void:
	if downed or state in ["attack","hurt"] or collapse_progress>0.0 or clock<0.0:
		neck_angles = Vector3.ZERO
		neck_velocity = Vector3.ZERO
		neck_pivot.rotation = Vector3.ZERO
		return
	var desired := Vector3.ZERO
	if alert in ["investigate","confirm","chase"] and look_direction.is_finite() and look_direction.length_squared()>0.01:
		var heading := atan2(look_direction.x,look_direction.z)
		var error := wrapf(heading-body.rotation.y,-PI,PI)
		var limit := 0.40 if alert=="investigate" or alert=="confirm" else 0.26
		desired.y = clampf(error,-limit,limit)*0.80
	# Bounded, seed-dependent inspection motions with a hold between turns.
	if alert=="idle" or alert=="investigate":
		var duration := 3.4+ambient_seed*1.6
		var p := fposmod(clock/duration+ambient_seed,1.0)
		var envelope := smoothstep(0.08,0.24,p)*(1.0-smoothstep(0.62,0.86,p))
		var sign := -1.0 if int(floor(clock/duration+ambient_seed))%2==0 else 1.0
		desired.y += sign*envelope*(0.12 if alert=="idle" else 0.075)
		desired.x = -0.035*envelope
		desired.z = sign*0.025*envelope
	if infected_kind=="crawler":
		desired *= 0.45
	var result := _spring(neck_angles,neck_velocity,desired,12.0,delta)
	neck_angles = result[0]
	neck_velocity = result[1]
	neck_pivot.rotation = neck_angles

# The campaign supplies a replicated weather category, not a physical wind
# vector. Use a modest cosmetic world-space breeze only in its wind condition.
func _ambient_wind() -> Vector3:
	if not is_instance_valid(actor) or not is_instance_valid(actor.home) or not actor.home.has_method("condition_index"):
		return Vector3.ZERO
	if int(actor.home.condition_index())!=1:
		return Vector3.ZERO
	var gust := 0.8+0.3*sin(ambient_clock*1.4)+0.15*sin(ambient_clock*3.1)
	return Vector3(0.8,0,0.6)*gust

func _reset_fabric_motion() -> void:
	cloth_angles = Vector3.ZERO
	cloth_velocity = Vector3.ZERO
	hair_angles = Vector3.ZERO
	hair_velocity = Vector3.ZERO
	if is_instance_valid(cloth_flap):
		cloth_flap.rotation = Vector3.ZERO
	if is_instance_valid(hair_lock):
		hair_lock.rotation = Vector3.ZERO

func _update_fabric_motion(state: String,delta: float,downed: bool,tier: int,wind: Vector3) -> void:
	if not is_instance_valid(cloth_flap):
		return
	if downed or tier!=0 or state in ["attack","hurt"] or collapse_progress>0.0:
		_reset_fabric_motion()
		return
	var flow := body.global_basis.inverse()*(wind-filtered_velocity)
	var target := Vector3(clampf(-flow.z*0.055+inertia_angles.x*0.6,0.0,0.26),clampf(inertia_angles.y*0.6,-0.10,0.10),clampf(flow.x*0.055+inertia_angles.z*0.6,-0.14,0.14))
	if infected_kind=="crawler":
		target *= 0.40
	var result := _spring(cloth_angles,cloth_velocity,target,11.0,delta)
	cloth_angles = result[0]
	cloth_velocity = result[1]
	cloth_flap.rotation = cloth_angles
	if is_instance_valid(hair_lock):
		# Side lock can move outward and rearward but not into the skull.
		var hair_target := Vector3(clampf(-flow.z*0.045,-0.12,0.20),clampf(inertia_angles.y*0.4,-0.08,0.08),clampf(flow.x*0.035+inertia_angles.z*0.4,-0.13,0.0))
		if infected_kind=="crawler":
			hair_target *= 0.40
		result = _spring(hair_angles,hair_velocity,hair_target,16.0,delta)
		hair_angles = result[0]
		hair_velocity = result[1]
		hair_lock.rotation = hair_angles

# Look ahead only for visible actors during locomotion. A discontinuity is
# separated from a continuous ramp, so a stair does not create an extreme lean.
func _sample_terrain_preview(state: String,yaw: float,delta: float,downed: bool,tier: int) -> void:
	terrain_preview_valid = false
	var grade := Vector2.ZERO
	var step := 0.0
	if tier==0 and not downed and collapse_progress<=0.0 and not pivot_active and state in ["walk","run","crouch_walk"]:
		var origin := actor.global_position
		var center := _ground_probe(origin)
		if not center.is_empty() and absf(float(center.position.y)-origin.y)<0.045:
			var orientation := Basis(Vector3.UP,yaw)
			var normal: Vector3 = orientation.inverse()*Vector3(center.normal)
			grade = Vector2(-normal.x,-normal.z)/maxf(normal.y,0.65)
			grade = grade.limit_length(0.65)
			var distance := clampf(0.17+filtered_velocity.length()*0.07,0.17,0.40)
			var ahead := _ground_probe(origin+orientation.z*distance)
			if not ahead.is_empty():
				var rise := float(ahead.position.y)-float(center.position.y)
				var discontinuity := rise-grade.y*distance
				# Require a reachable surface, not a wall, drop or missing ground.
				if rise>0.015 and discontinuity>0.018:
					step = clampf(discontinuity,0.0,0.15)
			terrain_preview_valid = true
	if downed or tier!=0 or state in ["attack","hurt"] or pivot_active or (state in ["walk","run","crouch_walk"] and not terrain_preview_valid):
		terrain_grade = Vector2.ZERO
		terrain_step = 0.0
	else:
		var blend := 1.0-exp(-maxf(delta,0.0)*12.0)
		terrain_grade = terrain_grade.lerp(grade,blend)
		terrain_step = lerpf(terrain_step,step,blend)

# Short alternating pivot steps for stationary / slow turns. A moving actor
# keeps its normal gait; attack timing and authoritative facing stay untouched.
func _pivot_yaw(state: String,yaw: float,delta: float,downed: bool,tier: int) -> float:
	var allowed := tier==0 and infected_kind!="crawler" and not downed and collapse_progress<=0.0 and state in ["idle","walk","run"] and filtered_velocity.length()<0.65
	if not allowed or not enemy_initialized:
		_clear_pivot()
		return yaw
	var error := wrapf(yaw-body.rotation.y,-PI,PI)
	if pivot_active and absf(wrapf(yaw-pivot_end_yaw,-PI,PI))>1.2 and signf(error)!=signf(wrapf(pivot_end_yaw-pivot_start_yaw,-PI,PI)):
		_clear_pivot()
	if not pivot_active:
		if absf(error)<0.25:
			pivot_head_lead = move_toward(pivot_head_lead,0.0,delta*4.0)
			return yaw
		# Confirm support before committing to a world-space plant.
		var ground := _ground_probe(actor.global_position)
		if ground.is_empty() or absf(float(ground.position.y)-actor.global_position.y)>0.045:
			_clear_pivot()
			return yaw
		pivot_active = true
		pivot_progress = 0.0
		pivot_start_yaw = body.rotation.y
		pivot_end_yaw = pivot_start_yaw+clampf(error,-0.55,0.55)
		pivot_foot = 1-pivot_foot
		for i in range(2):
			pivot_anchors[i] = feet[i].to_global(Vector3(0,-SOLE_DEPTH,SOLE_CENTER))
			pivot_forward[i] = feet[i].global_basis.z.normalized()
		reset_terrain_contact()
	var duration := 0.15 if infected_kind=="runner" else 0.23 if infected_kind=="special" else 0.19
	pivot_progress = minf(1.0,pivot_progress+maxf(delta,0.0)/duration)
	pivot_head_lead = clampf(error,-0.35,0.35)*0.65
	return lerpf(pivot_start_yaw,pivot_end_yaw,smoothstep(0.0,1.0,pivot_progress))

func _clear_pivot() -> void:
	pivot_active = false
	pivot_progress = 0.0
	pivot_head_lead = 0.0

func _apply_pivot_contact() -> bool:
	var targets: Array[Vector3] = []
	var bases: Array[Basis] = []
	var body_basis := body.global_basis
	var progress := smoothstep(0.0,1.0,pivot_progress)
	for i in range(2):
		var nominal := body.to_global(Vector3(thighs[i].position.x,0,SOLE_CENTER))
		var at := pivot_anchors[i]
		if i==pivot_foot:
			at = at.lerp(nominal,progress)
		# Release rather than overextend when the real actor moves unexpectedly.
		var drift := at-nominal
		drift.y = 0.0
		at = nominal+drift.limit_length(0.12)
		var hit := _ground_probe(at)
		if hit.is_empty():
			return false
		var normal: Vector3 = (body_basis.transposed()*Vector3(hit.normal)).normalized()
		var heading := pivot_forward[i]
		if i==pivot_foot:
			heading = heading.slerp(body_basis.z.normalized(),progress)
		var local_heading := body_basis.inverse()*heading
		var forward := (local_heading-normal*local_heading.dot(normal)).normalized()
		var foot_basis := Basis(normal.cross(forward).normalized(),normal,forward)
		var sole := Vector3(0,-SOLE_DEPTH,SOLE_CENTER)
		at.y = float(hit.position.y)
		at -= body_basis*(foot_basis*sole)
		if i==pivot_foot:
			at.y += sin(PI*pivot_progress)*0.047*scale.y
		targets.append(body.to_local(at))
		bases.append(foot_basis)
	var height := pelvis.position.y
	var max_reach := THIGH_LENGTH+SHIN_LENGTH-0.001
	for i in range(2):
		var offset := targets[i]-thighs[i].position
		height = minf(height,offset.y+sqrt(maxf(0.0,max_reach*max_reach-offset.x*offset.x-offset.z*offset.z)))
	pelvis.position.y = height
	for i in range(2):
		_solve_pivot_leg(i,targets[i],bases[i])
	if pivot_progress>=1.0:
		pivot_active = false
	return true

func _solve_pivot_leg(i: int,target: Vector3,foot_basis: Basis) -> void:
	var origin := pelvis.position+thighs[i].position
	var direction := (target-origin).normalized()
	var distance := clampf(origin.distance_to(target),absf(THIGH_LENGTH-SHIN_LENGTH)+0.001,THIGH_LENGTH+SHIN_LENGTH-0.001)
	var pole := Vector3.BACK-direction*direction.z
	if pole.length_squared()<0.000001:
		pole = Vector3.RIGHT-direction*direction.x
	var along := (THIGH_LENGTH*THIGH_LENGTH-SHIN_LENGTH*SHIN_LENGTH+distance*distance)/(2.0*distance)
	var upper := (direction*along+pole.normalized()*sqrt(maxf(0.0,THIGH_LENGTH*THIGH_LENGTH-along*along))).normalized()
	var lower := (direction*distance-upper*THIGH_LENGTH).normalized()
	var axis := upper.cross(lower).normalized()
	var upper_basis := Basis(axis,-upper,axis.cross(-upper))
	var lower_basis := Basis(axis,-lower,axis.cross(-lower))
	thighs[i].basis = upper_basis
	shins[i].basis = upper_basis.inverse()*lower_basis
	feet[i].basis = lower_basis.inverse()*foot_basis

func _camera_animation_lod(camera: Camera3D) -> int:
	if not is_instance_valid(camera):
		return 0
	var center := global_position+Vector3.UP*0.55
	if camera.is_position_behind(center):
		return 2
	var viewport_rect := camera.get_viewport().get_visible_rect()
	var short_side := minf(viewport_rect.size.x,viewport_rect.size.y)
	if short_side<1.0:
		return 0
	var point := camera.unproject_position(center)
	return _classify_camera_point(point,viewport_rect,short_side)

func _classify_camera_point(point: Vector2,viewport_rect: Rect2,short_side: float) -> int:
	if short_side<1.0:
		return 0
	# Guard bands cover limbs and nearby cast shadows; wider exit bands avoid oscillation.
	var near_margin := short_side*(0.20 if animation_lod==0 else 0.15)
	var mid_margin := short_side*(0.50 if animation_lod<=1 else 0.42)
	if viewport_rect.grow(near_margin).has_point(point):
		return 0
	if viewport_rect.grow(mid_margin).has_point(point):
		return 1
	return 2

# There is no replicated damage-source direction. Preserve the last measured
# motion as a visual momentum cue instead of guessing the attacker's location.
func _capture_impact_travel(state: String,downed: bool) -> void:
	if downed or state=="hurt":
		if not impact_latched:
			impact_latched = true
			# Store world direction so a facing update during the fall cannot spin
			# the collapse into another direction.
			var travel := Vector3(impact_travel.x,0,impact_travel.z)
			impact_direction = travel.normalized() if travel.length()>0.35 else Vector3.ZERO
		return
	if collapse_progress>0.0:
		return
	impact_latched = false
	impact_direction = Vector3.ZERO
	impact_travel = filtered_velocity if state in ["walk","run","crouch_walk"] else Vector3.ZERO

func _sample_infected_motion(state: String,yaw: float,delta: float,downed: bool) -> void:
	var position := actor.global_position
	var displacement := position-last_actor_position
	# Snapshot clients move in discrete packets, not every physics tick.
	# Use their existing replicated velocity to avoid a false acceleration spike.
	var reset := not motion_initialized or downed or state in ["attack","hurt"] or displacement.length()>0.75
	last_actor_position = position
	if reset:
		reset_secondary_motion()
		_reset_fabric_motion()
		_clear_pivot()
		terrain_grade = Vector2.ZERO
		terrain_step = 0.0
		terrain_preview_valid = false
		previous_yaw = yaw
		motion_initialized = not downed and state not in ["attack","hurt"]
		return
	var sample := displacement/maxf(delta,0.0001) if actor.is_physics_processing() else actor.velocity
	if not actor.is_physics_processing() and state=="idle":
		sample = Vector3.ZERO
	_update_infected_inertia(sample,yaw,delta)

func _update_infected_inertia(sample: Vector3,yaw: float,delta: float) -> void:
	var dt := clampf(delta,0.0001,0.25)
	var previous := filtered_velocity
	filtered_velocity = filtered_velocity.lerp(Vector3(sample.x,0,sample.z).limit_length(12.0),1.0-exp(-dt*9.0))
	var acceleration := (filtered_velocity-previous)/dt
	var local_accel := Basis(Vector3.UP,yaw).inverse()*acceleration
	var speed := filtered_velocity.length()
	var turn := clampf(wrapf(yaw-previous_yaw,-PI,PI)/dt,-7.0,7.0)
	previous_yaw = yaw
	# Heavy special settles more slowly; crawler remains low to its support hands.
	var gain := 1.15 if infected_kind=="runner" else 1.3 if infected_kind=="special" else 0.45 if infected_kind=="crawler" else 1.0
	var frequency := 8.5 if infected_kind=="special" else 15.0 if infected_kind=="runner" else 12.0
	var target := Vector3(
		clampf(local_accel.z*0.015*gain,-0.17,0.17),
		clampf(-turn*0.016*gain,-0.11,0.11),
		clampf((-local_accel.x*0.013-turn*speed*0.007)*gain,-0.18,0.18))
	if preparation_fast_enabled:
		# Same closed-form spring as the shared helper. Avoid temporary array
		# allocation; keep both outputs based on the previous state.
		var error := inertia_angles-target
		var j := inertia_velocity+error*frequency
		var decay := exp(-frequency*dt)
		inertia_angles = target+(error+j*dt)*decay
		inertia_velocity = (inertia_velocity-j*frequency*dt)*decay
		preparation_spring_reuses += 1
	else:
		var result := _spring(inertia_angles,inertia_velocity,target,frequency,dt)
		inertia_angles = result[0]
		inertia_velocity = result[1]

func _update_infected_contact(delta: float,state: String,downed: bool) -> void:
	if infected_kind=="crawler" and (downed or collapse_progress>0.0 or state in ["attack","hurt"]):
		palm_reentry_weight = 0.0
	if downed or collapse_progress > 0.0 or state not in ["idle","walk","run","crouch_walk"]:
		_clear_pivot()
		reset_terrain_contact()
		_reset_palm_contact()
		if infected_kind=="crawler" and not downed and collapse_progress<=0.0 and state in ["attack","hurt"]:
			_crawler_body_wall(delta)
			var forward := body.global_basis.z.normalized()
			for i in range(2):
				var hand_transform := hands[i].global_transform
				var lift := _crawler_obstacle_lift(i,hand_transform,forward)
				if lift>0.0:
					_solve_crawler_arm(i,hand_transform.origin+Vector3.UP*lift,hand_transform.basis.orthonormalized())
				_crawler_wall_clearance(i)
			_crawler_finish_body_wall()
			_crawler_fold_trailing_legs(delta)
			if crawler_leg_bend[0].length_squared()>0.000001 or crawler_leg_bend[1].length_squared()>0.000001:
				_crawler_finish_body_wall()
			crawler_previous_retreat=global_basis*body.position
			crawler_previous_chest=torso.rotation-crawler_wall_torso_saved if crawler_wall_torso_active else Vector3.ZERO
			crawler_previous_waist=waist.rotation-crawler_wall_waist_saved if crawler_wall_waist_active else Vector3.ZERO
		if not downed and rise_support>0.001 and state in ["idle","walk","run","crouch_walk"]:
			_apply_rise_support()
		return
	if not actor.is_on_floor():
		# Replicas receive position snapshots rather than calling move_and_slide().
		# Require nearby ground before using local presentation-only foot probes.
		var floor_hit := _ground_probe(actor.global_position)
		if floor_hit.is_empty() or absf(float(floor_hit.position.y)-actor.global_position.y)>0.045:
			_clear_pivot()
			reset_terrain_contact()
			_reset_palm_contact()
			return
	var wall_handoff := infected_kind=="crawler" and (crawler_previous_chest.length_squared()>0.00000001 or crawler_previous_waist.length_squared()>0.00000001 or crawler_previous_retreat.length_squared()>0.00000001 or crawler_leg_bend[0].length_squared()>0.000001 or crawler_leg_bend[1].length_squared()>0.000001 or _crawler_near_wall())
	if infected_kind == "crawler":
		reset_terrain_contact()
		if wall_handoff: _crawler_body_wall(delta)
		palm_reentry_weight = move_toward(palm_reentry_weight,1.0,maxf(delta,0.0)/0.10)
		_apply_crawler_contact(state)
	else:
		if pivot_active:
			if _apply_pivot_contact():
				return
			_clear_pivot()
		_apply_terrain_contact(delta,state)
	if wall_handoff:
		for i in range(2): _crawler_wall_clearance(i)
		_crawler_scan_support_arms()
		_crawler_finish_body_wall()
		_crawler_fold_trailing_legs(delta)
		if crawler_leg_bend[0].length_squared()>0.000001 or crawler_leg_bend[1].length_squared()>0.000001:
			_crawler_finish_body_wall()
		# A wall-constrained arm may no longer reach the planted ground target.
		# Keep the ground hit as a candidate, but release any suspended anchor.
		for i in range(2):
			if not palm_planted[i]: continue
			var hit := _ground_probe(palm_anchors[i])
			if hit.is_empty():
				palm_planted[i]=false
				continue
			var normal: Vector3=hit.normal
			var plane: float=normal.dot(hit.position)
			var clearance:=INF
			for part in [glove_meshes[i],finger_meshes[i]]:
				clearance=minf(clearance,_projected_minimum(part.mesh.get_aabb(),part.global_transform,normal)-plane)
			if clearance>0.06*scale.y or clearance< -0.018:
				palm_planted[i]=false
		crawler_previous_retreat=global_basis*body.position
		crawler_previous_chest=torso.rotation-crawler_wall_torso_saved if crawler_wall_torso_active else Vector3.ZERO
		crawler_previous_waist=waist.rotation-crawler_wall_waist_saved if crawler_wall_waist_active else Vector3.ZERO

# Preserve the original survivor solver; infected use a longer support lock
# in the sagittal plane and release before a short leg would overextend.
func _stride_anchor(i: int,at: Vector3,sole_forward: Vector3,body_forward: Vector3,support: float,moving: bool) -> Vector3:
	if not adaptive_stride:
		return super._stride_anchor(i,at,sole_forward,body_forward,support,moving)
	var sole_at := at+sole_forward
	if not moving or support<0.45:
		anchored[i] = false
		return at
	if not anchored[i]:
		if support<0.85:
			return at
		foot_anchors[i] = sole_at
		anchored[i] = true
	var drift := foot_anchors[i]-sole_at
	drift.y = 0.0
	var longitudinal := drift.dot(body_forward)
	var lateral := (drift-body_forward*longitudinal).length()
	if absf(longitudinal)>0.24*scale.z or lateral>0.09*scale.x:
		anchored[i] = false
		return at
	var release := 1.0-smoothstep(0.16*scale.z,0.24*scale.z,absf(longitudinal))
	var weight := smoothstep(0.45,0.85,support)*release
	return at+body_forward*clampf(longitudinal,-0.16*scale.z,0.16*scale.z)*weight

func _update_stride_scale(state: String,delta: float,downed: bool) -> void:
	adaptive_stride = not downed and state in ["walk","run","crouch_walk"] and infected_kind!="crawler"
	var reference := 4.6 if infected_kind=="runner" else 5.7 if infected_kind=="special" else 1.05
	var target := clampf(sqrt(filtered_velocity.length()/reference),0.38,1.12) if adaptive_stride else 1.0
	stride_scale = lerpf(stride_scale,target,1.0-exp(-maxf(delta,0.0)*10.0))

# Smooth loading through stance and a short impact absorption pulse after
# touchdown. This is a pose cue, not a simulated mass or force.
func _stance_loading(phase: float,stance: float) -> Vector2:
	var p := fposmod(phase,1.0)
	var load := smoothstep(0.0,0.10,p)*(1.0-smoothstep(stance-0.12,stance,p))
	var impact := smoothstep(0.0,0.075,p)*(1.0-smoothstep(0.075,0.23,p))
	return Vector2(load,impact)

# Periodic heel strike, flat support and toe-off. The late swing prepares
# the heel for the next cycle without discontinuity at phase zero.
func _foot_roll_angle(phase: float,stance: float) -> float:
	var p := fposmod(phase,1.0)
	var heel := 1.0-smoothstep(0.0,0.17,p)
	heel += smoothstep(0.85,1.0,p)
	var toe := smoothstep(stance*0.65,stance,p)*(1.0-smoothstep(stance,lerpf(stance,1.0,0.42),p))
	var heel_angle := 0.23 if infected_kind=="runner" else 0.15 if infected_kind=="walker" else 0.18
	var toe_angle := 0.34 if infected_kind=="runner" else 0.24 if infected_kind=="walker" else 0.29
	return toe*toe_angle-heel*heel_angle

func _contact_ankle_pitch(index: int,support: float) -> float:
	return foot_roll[index]*smoothstep(0.12,0.85,support)

func _contact_pelvis_drop() -> float:
	return landing_compression

# During the support portion of getting up, plant a hand only if the floor
# is within the actual arm reach. Solve in the shoulder parent's local
# metric to preserve limb lengths for nonuniformly scaled infected.
func _apply_rise_support() -> void:
	var center := _ground_probe(actor.global_position)
	if center.is_empty() or absf(float(center.position.y)-actor.global_position.y)>0.045:
		return
	var i := rise_hand
	var shoulder := shoulders[i]
	var parent := shoulder.get_parent() as Node3D
	var wrist := hands[i]
	var current := wrist.to_global(PALM_CENTER)
	var root := shoulder.global_position
	var horizontal := Vector3(current.x-root.x,0,current.z-root.z).limit_length(0.13*scale.y)
	var at := Vector3(root.x,actor.global_position.y,root.z)+horizontal
	var hit := _ground_probe(at)
	if hit.is_empty():
		return
	var normal: Vector3 = hit.normal
	var forward := body.global_basis.z.normalized()
	forward = (forward-normal*forward.dot(normal)).normalized()
	var world_palm := Basis(normal.cross(forward).normalized(),-forward,normal)
	var palm_local := (parent.global_basis.inverse()*world_palm).orthonormalized()
	var target := parent.to_local(Vector3(hit.position)+normal*0.004)-palm_local*PALM_CENTER
	var origin := shoulder.position
	var offset := target-origin
	var distance := offset.length()
	if distance>0.339 or distance<0.025:
		return
	var direction := offset/distance
	var pole := parent.to_local(forearms[i].global_position)-origin
	pole -= direction*pole.dot(direction)
	if pole.length_squared()<0.000001:
		pole = Vector3.RIGHT-direction*direction.x
	if pole.length_squared()<0.000001:
		return
	var along := (0.18*0.18-0.16*0.16+distance*distance)/(2.0*distance)
	var upper := (direction*along+pole.normalized()*sqrt(maxf(0.0,0.18*0.18-along*along))).normalized()
	var lower := (offset-upper*0.18).normalized()
	var axis := lower.cross(upper).normalized()
	var upper_basis := Basis(axis,-upper,axis.cross(-upper))
	var lower_basis := Basis(axis,-lower,axis.cross(-lower))
	var original_shoulder := shoulder.basis
	var original_elbow := forearms[i].basis
	var original_wrist := wrist.basis
	var weight := rise_support
	shoulder.basis = original_shoulder.slerp(upper_basis,weight)
	forearms[i].basis = original_elbow.slerp(upper_basis.inverse()*lower_basis,weight)
	wrist.basis = original_wrist.slerp(lower_basis.inverse()*palm_local,weight)
	# Reject support poses that push the glove through the reference floor.
	if _lowest_mesh_y(actor.global_position.y-0.006)<actor.global_position.y-0.006:
		shoulder.basis = original_shoulder
		forearms[i].basis = original_elbow
		wrist.basis = original_wrist
		return
	# Partial blends are reaches, not contacts. Report contact only near floor.
	rise_contact = absf((wrist.to_global(PALM_CENTER)-Vector3(hit.position)).dot(normal))<0.035

# Exact minimum of transformed mesh AABBs, including animated child joints.
# Optional threshold permits the same early rejection used by rise support.
func _lowest_mesh_y(stop_below: float = -INF) -> float:
	var started := Time.get_ticks_usec() if motion_profile_enabled else 0
	var lowest := INF
	if cached_clearance_enabled:
		for i in range(enemy_meshes.size()):
			var bounds: AABB = enemy_meshes[i].global_transform*enemy_mesh_bounds[i]
			lowest = minf(lowest,bounds.position.y)
			if lowest<stop_below:
				break
	else:
		for part: MeshInstance3D in enemy_meshes:
			var bounds: AABB = part.global_transform*part.mesh.get_aabb()
			lowest = minf(lowest,bounds.position.y)
			if lowest<stop_below:
				break
	if motion_profile_enabled:
		motion_profile_clearance_usec += Time.get_ticks_usec()-started
		motion_profile_clearance_calls += 1
	return lowest

func _reset_palm_contact() -> void:
	for i in range(2):
		palm_valid[i] = false
		palm_planted[i] = false

# Predict nearby elevated treads without changing support ownership. The
# full correction is required at the mesh center; farther samples fade out.
func _crawler_obstacle_lift(i: int,at: Transform3D,forward: Vector3,center_hits: Array[Dictionary]=[]) -> float:
	var lift := 0.0
	var base_y := actor.global_position.y
	for part_index in range(2):
		var part: MeshInstance3D = glove_meshes[i] if part_index==0 else finger_meshes[i]
		var local_transform: Transform3D = part.transform if part==glove_meshes[i] else finger_pivots[i].transform*part.transform
		var mesh_transform := at*local_transform
		var bounds: AABB = part.mesh.get_aabb()
		var center := mesh_transform*bounds.get_center()
		var minimum := _projected_minimum(bounds,mesh_transform,Vector3.UP)
		# No accepted ray can exceed the actor-relative contact range.
		if minimum>base_y+CONTACT_RANGE+0.004:
			continue
		for offset: float in [0.0,0.035,-0.035,0.07,-0.07]:
			var hit: Dictionary = center_hits[part_index] if offset==0.0 and center_hits.size()==2 else _ground_probe(center+forward*offset)
			if hit.is_empty() or float(hit.position.y)-base_y<0.035 or hit.normal.y<0.999: continue
			var clearance := minimum-float(hit.position.y)
			var weight := 1.0-absf(offset)/0.10
			lift = maxf(lift,maxf(0.0,0.004-clearance)*weight)
	return lift

# Combat poses do not plant hands, but must not reach through world walls.
var crawler_wall_ray: PhysicsRayQueryParameters3D
var crawler_wall_waist_saved:=Vector3.ZERO
var crawler_wall_waist_active:=false
var crawler_wall_torso_saved:=Vector3.ZERO
var crawler_wall_torso_active:=false
var crawler_body_plane: Dictionary = {}
var crawler_previous_retreat:=Vector3.ZERO
var crawler_previous_bend:=Vector3.ZERO
var crawler_previous_chest:=Vector3.ZERO
var crawler_previous_waist:=Vector3.ZERO
var crawler_wall_planes: Array[Dictionary] = []

func _crawler_add_wall_plane(hit: Dictionary) -> void:
	if hit.is_empty() or absf(hit.normal.y)>0.20: return
	var n:Vector3=hit.normal
	for plane in crawler_wall_planes:
		if n.dot(plane.normal)>0.999 and absf(n.dot(hit.position-plane.position))<0.01: return
	if crawler_wall_planes.size()<4: crawler_wall_planes.append(hit)

# Project the preferred retreat onto every detected half-space. The vector
# is world-space and horizontal; the actor's collision body never moves.
func _crawler_wall_translation(include_hands: bool, current: Vector3) -> Vector3:
	var normals: Array[Vector3] = []
	var required: Array[float] = []
	for plane in crawler_wall_planes:
		var n:Vector3=plane.normal
		var h:=Vector3(n.x,0,n.z).normalized()
		var depth:float=-INF
		var wall_limit:float=n.dot(plane.position)+0.004
		for index in range(enemy_meshes.size()):
			var part:=enemy_meshes[index]
			if not include_hands and (part.name == &"Glove" or part.name == &"Fingers"): continue
			var bounds:=enemy_mesh_bounds[index] if cached_clearance_enabled else part.mesh.get_aabb()
			depth=maxf(depth,wall_limit-_projected_minimum(bounds,part.global_transform,n))
		normals.append(h)
		required.append(depth/maxf(n.dot(h),0.001)+(global_basis*body.position).dot(h))
	var shift:=current
	for pass_index in range(8):
		var before:=shift
		for i in range(normals.size()):
			shift+=normals[i]*maxf(0.0,required[i]-shift.dot(normals[i]))
		# An identical full pass will repeat the same projections.
		if shift == before: break
	return shift

func _crawler_multi_wall(delta: float) -> void:
	var original:=torso.rotation
	var waist_base:=waist.rotation
	crawler_wall_waist_saved=waist_base
	crawler_wall_waist_active=true
	crawler_wall_torso_saved=original
	crawler_wall_torso_active=true
	var best:=original
	var best_waist:=waist_base
	var best_shift:=Vector3.ZERO
	var best_cost:=INF
	var best_required:=INF
	var preferred:=crawler_previous_retreat.move_toward(Vector3.ZERO,maxf(delta,0.0)*1.2)
	for share:float in [0.50,0.35,0.0]:
		for pitch:float in [0.0,-0.25,-0.50,-0.75,-1.0,-1.25,-1.50,-1.75]:
			for roll:float in [0.0,-0.25,0.25,-0.50,0.50]:
				var change:=Vector3(pitch,0,roll)
				# All remaining cost terms are nonnegative; this lower bound is safe.
				var angular_cost:float=change.length()*0.12+maxf((change*share).length(),(change*(1.0-share)).length())*0.30+change.distance_to(crawler_previous_bend)*0.15+(change.distance_to(crawler_previous_bend)*0.40+maxf(0.0,change.distance_to(crawler_previous_bend)-0.35)*3.0 if crawler_previous_bend.length_squared()>0.0001 else 0.0)
				if angular_cost>=best_cost: continue
				waist.rotation=waist_base+change*share
				torso.rotation=original+change*(1.0-share)
				var required:=_crawler_wall_translation(false,preferred)
				var shift:=required.limit_length(0.16)
				var cost:=maxf(0.0,required.length()-0.16)*30.0+shift.length()*4.0+shift.distance_to(crawler_previous_retreat)*5.0+angular_cost
				if cost<best_cost and _lowest_mesh_y()>=global_position.y-0.012:
					best_cost=cost
					best_required=required.length()
					best=torso.rotation
					best_waist=waist.rotation
					best_shift=shift
		# A feasible balanced posture makes alternative distributions unnecessary.
		if best_required<=0.16 and best_shift.distance_to(crawler_previous_retreat)<=0.06: break
	torso.rotation=best
	waist.rotation=best_waist
	crawler_previous_bend=best-original+best_waist-waist_base
	body.position+=global_basis.inverse()*best_shift

func _crawler_near_wall() -> bool:
	if crawler_wall_ray==null:
		crawler_wall_ray=PhysicsRayQueryParameters3D.new()
		crawler_wall_ray.collision_mask=1
		crawler_wall_ray.exclude=[actor.get_rid()]
	var world:=actor.get_world_3d().direct_space_state
	var forward:=body.global_basis.z.normalized()
	var right:=body.global_basis.x.normalized()
	var start:=actor.global_position+Vector3.UP*0.35*scale.y
	crawler_wall_ray.from=start
	for side:float in [0.0,-0.65,0.65]:
		crawler_wall_ray.to=start+(forward+right*side).normalized()*1.10*scale.y
		var hit:=world.intersect_ray(crawler_wall_ray)
		if not hit.is_empty() and absf(hit.normal.y)<=0.20: return true
	# Shorter radial checks cover side and trailing extremities without
	# extending the long forward search to all directions.
	for direction:Vector3 in [right,-right,-forward,(right-forward).normalized(),(-right-forward).normalized()]:
		crawler_wall_ray.to=start+direction*0.70*scale.y
		var hit:=world.intersect_ray(crawler_wall_ray)
		if not hit.is_empty() and absf(hit.normal.y)<=0.20: return true
	return false

func _crawler_body_wall(delta: float) -> void:
	crawler_body_plane = {}
	crawler_wall_planes.clear()
	if crawler_wall_ray==null:
		crawler_wall_ray=PhysicsRayQueryParameters3D.new()
		crawler_wall_ray.collision_mask=1
		crawler_wall_ray.exclude=[actor.get_rid()]
	var world := actor.get_world_3d().direct_space_state
	var wall_hit: Dictionary = {}
	var worst := 0.0
	for part: MeshInstance3D in trailing_meshes:
		var bounds := part.mesh.get_aabb()
		var center := part.global_transform*bounds.get_center()
		var start:=Vector3(actor.global_position.x,center.y,actor.global_position.z)
		var direction := (center-start).normalized()
		if direction.length_squared()<0.001: continue
		crawler_wall_ray.from=start
		crawler_wall_ray.to=center+direction*((part.global_transform*bounds).size.length()*0.5+0.004)
		var hit:=world.intersect_ray(crawler_wall_ray)
		_crawler_add_wall_plane(hit)
		if crawler_wall_planes.size()<2 or hit.is_empty() or absf(hit.normal.y)>0.20:
			var envelope: AABB=part.global_transform*bounds
			for x in [envelope.position.x,envelope.end.x]:
				for z in [envelope.position.z,envelope.end.z]:
					crawler_wall_ray.to=Vector3(x,center.y,z)
					var edge:=world.intersect_ray(crawler_wall_ray)
					_crawler_add_wall_plane(edge)
					if not edge.is_empty() and absf(edge.normal.y)<=0.20 and (hit.is_empty() or absf(hit.normal.y)>0.20):
						hit=edge
		if hit.is_empty() or absf(hit.normal.y)>0.20: continue
		var n:Vector3=hit.normal
		var depth:=0.004+n.dot(hit.position)-_projected_minimum(bounds,part.global_transform,n)
		if depth>worst:
			worst=depth
			wall_hit=hit
	if not crawler_wall_planes.is_empty() and crawler_previous_waist.length_squared()>0.00000001:
		crawler_body_plane=crawler_wall_planes[0]
		_crawler_multi_wall(delta)
		return
	if wall_hit.is_empty():
		body.position=global_basis.inverse()*crawler_previous_retreat.move_toward(Vector3.ZERO,maxf(delta,0.0)*1.2)
		crawler_previous_bend=Vector3.ZERO
		# Only decay a previous correction when no wall plane remains detected.
		if crawler_wall_planes.is_empty() and (crawler_previous_chest.length_squared()>0.00000001 or crawler_previous_waist.length_squared()>0.00000001):
			var chest_release:=crawler_previous_chest.move_toward(Vector3.ZERO,maxf(delta,0.0)*7.5)
			var waist_release:=crawler_previous_waist.move_toward(Vector3.ZERO,maxf(delta,0.0)*7.5)
			var chest_base:=torso.rotation
			var waist_base:=waist.rotation
			torso.rotation=chest_base+chest_release
			waist.rotation=waist_base+waist_release
			if _lowest_mesh_y()>=global_position.y-0.012:
				crawler_wall_torso_saved=chest_base
				crawler_wall_waist_saved=waist_base
				crawler_wall_torso_active=chest_release.length_squared()>0.00000001
				crawler_wall_waist_active=waist_release.length_squared()>0.00000001
				crawler_previous_bend=chest_release+waist_release
			else:
				torso.rotation=chest_base
				waist.rotation=waist_base
		return
	var normal:Vector3=wall_hit.normal
	var plane:float=normal.dot(wall_hit.position)+0.004
	crawler_body_plane=wall_hit
	if crawler_wall_planes.size()>1:
		_crawler_multi_wall(delta)
		return
	var original:=torso.rotation
	crawler_wall_torso_saved=original
	crawler_wall_torso_active=true
	var best:=original
	var best_shift:=Vector3.ZERO
	var best_cost:=INF
	var horizontal:=Vector3(normal.x,0,normal.z).normalized()
	var retained:=maxf(0.0,crawler_previous_retreat.dot(horizontal)-maxf(delta,0.0)*1.2)
	# Prefer the previous correction, allowing the retreat to release gradually.
	# Preserve pelvis and legs; raise/reorient the chest around the lumbar joint.
	for pitch:float in [0.0,-0.25,-0.50,-0.75,-1.0,-1.25]:
		for roll:float in [0.0,-0.25,0.25,-0.50,0.50]:
			torso.rotation=original+Vector3(pitch,0,roll)
			var depth:=0.0
			for part: MeshInstance3D in enemy_meshes:
				if part.name in ["Glove","Fingers"]: continue
				depth=maxf(depth,plane-_projected_minimum(part.mesh.get_aabb(),part.global_transform,normal))
			var required:=depth/maxf(normal.dot(horizontal),0.001)
			var shift:=horizontal*minf(maxf(required,retained),0.16)
			var cost:=maxf(0.0,depth-0.16)*20.0+shift.length()*4.0+Vector2(pitch,roll).length()*0.25+shift.distance_to(crawler_previous_retreat)*3.0+Vector3(pitch,0,roll).distance_to(crawler_previous_bend)*0.15
			if cost<best_cost and _lowest_mesh_y()>=global_position.y-0.012:
				best_cost=cost
				best=torso.rotation
				best_shift=shift
	torso.rotation=best
	crawler_previous_bend=best-original
	body.position+=global_basis.inverse()*best_shift

# The support IK can move a sleeve into a lateral wall after the body scan.
func _crawler_scan_support_arms() -> void:
	var world := actor.get_world_3d().direct_space_state
	for part: MeshInstance3D in enemy_meshes:
		if part.name not in ["Sleeve","Forearm"]: continue
		var bounds := part.mesh.get_aabb()
		var envelope: AABB=part.global_transform*bounds
		var center:=envelope.get_center()
		crawler_wall_ray.from=Vector3(actor.global_position.x,center.y,actor.global_position.z)
		for x in [envelope.position.x,envelope.end.x]:
			for z in [envelope.position.z,envelope.end.z]:
				crawler_wall_ray.to=Vector3(x,center.y,z)
				var hit:=world.intersect_ray(crawler_wall_ray)
				if hit.is_empty() or absf(hit.normal.y)>0.20: continue
				if hit.normal.dot(body.global_basis.z.normalized())< -0.35: continue
				var n:Vector3=hit.normal
				if n.dot(hit.position)+0.004>_projected_minimum(bounds,part.global_transform,n):
					_crawler_add_wall_plane(hit)
					if crawler_body_plane.is_empty(): crawler_body_plane=hit

# Fold trailing knees only when the bounded visual retreat cannot clear a rear wall.
var crawler_leg_bend: Array[Vector2] = [Vector2.ZERO,Vector2.ZERO]
func _crawler_fold_trailing_legs(delta: float) -> void:
	if crawler_body_plane.is_empty() or crawler_body_plane.normal.dot(body.global_basis.z.normalized())<0.10:
		for i in range(2):
			if crawler_leg_bend[i].length_squared()<0.00000001: continue
			crawler_leg_bend[i]=crawler_leg_bend[i].move_toward(Vector2.ZERO,maxf(delta,0.0)*9.0)
			thighs[i].rotation.x+=crawler_leg_bend[i].x
			shins[i].rotation.x+=crawler_leg_bend[i].y
			if _lowest_mesh_y()<global_position.y-0.018:
				thighs[i].rotation.x-=crawler_leg_bend[i].x
				shins[i].rotation.x-=crawler_leg_bend[i].y
				crawler_leg_bend[i]=Vector2.ZERO
		return
	var n:Vector3=crawler_body_plane.normal
	var plane:float=n.dot(crawler_body_plane.position)+0.004
	for i in range(2):
		var parts: Array[MeshInstance3D] = []
		var initial_depth:=-INF
		for part: MeshInstance3D in trailing_meshes:
			if thighs[i].is_ancestor_of(part):
				parts.append(part)
				initial_depth=maxf(initial_depth,plane-_projected_minimum(part.mesh.get_aabb(),part.global_transform,n))
		if initial_depth< -0.13 and crawler_leg_bend[i].length_squared()<0.000001: continue
		var hip_base:=thighs[i].rotation
		var knee_base:=shins[i].rotation
		var best_hip:=hip_base
		var best_knee:=knee_base
		var best_cost:=INF
		var previous:=crawler_leg_bend[i]
		var retreat:=maxf(0.0,(global_basis*body.position).dot(n))
		var prepare:=smoothstep(0.015,0.15,retreat)
		var rear_alignment:=n.dot(body.global_basis.z.normalized())
		var preferred:=Vector2(0.75,0.90)*prepare*smoothstep(0.10,0.35,rear_alignment)
		var remaining:=maxf(0.0,0.16-(global_basis*body.position).length())
		var best_change:=Vector2.ZERO
		for hip:float in [0.0,0.15,0.30,0.45,0.60,0.75]:
			thighs[i].rotation=hip_base+Vector3(hip,0,0)
			for bend:float in [0.0,0.15,0.30,0.45,0.60,0.75,0.90,1.05,1.20,1.35,1.50]:
				var change:=Vector2(hip,bend)
				var angular_cost:=change.length()*0.08+change.distance_to(preferred)*2.0+change.distance_to(previous)*0.30+maxf(0.0,change.distance_to(previous)-0.21)*5.0
				if angular_cost>=best_cost: continue
				shins[i].rotation=knee_base+Vector3(bend,0,0)
				var depth:=-INF
				var lowest:=INF
				for part in parts:
					var bounds:=part.mesh.get_aabb()
					depth=maxf(depth,plane-_projected_minimum(bounds,part.global_transform,n))
					lowest=minf(lowest,_projected_minimum(bounds,part.global_transform,Vector3.UP))
				var cost:=maxf(0.0,depth-remaining)*2000.0+maxf(0.0,depth)*0.5+angular_cost
				if cost<best_cost and lowest>=global_position.y-0.018:
					best_cost=cost
					best_hip=thighs[i].rotation
					best_knee=shins[i].rotation
					best_change=change
		thighs[i].rotation=best_hip
		shins[i].rotation=best_knee
		crawler_leg_bend[i]=best_change

func _crawler_finish_body_wall() -> void:
	if crawler_body_plane.is_empty(): return
	if crawler_wall_planes.size()>1 or crawler_wall_waist_active:
		var current:=global_basis*body.position
		var correction:=_crawler_wall_translation(true,current)
		body.position=global_basis.inverse()*correction.limit_length(0.16)
		return
	var normal:Vector3=crawler_body_plane.normal
	var plane:float=normal.dot(crawler_body_plane.position)+0.004
	var depth:=0.0
	for part: MeshInstance3D in enemy_meshes:
		depth=maxf(depth,plane-_projected_minimum(part.mesh.get_aabb(),part.global_transform,normal))
	var remaining:=maxf(0.0,0.16-body.position.length()*scale.y)
	var horizontal:=Vector3(normal.x,0,normal.z).normalized()
	body.position+=global_basis.inverse()*(horizontal*minf(depth/maxf(normal.dot(horizontal),0.001),remaining))

func _crawler_wall_clearance(i: int) -> void:
	if crawler_wall_ray==null:
		crawler_wall_ray=PhysicsRayQueryParameters3D.new()
		crawler_wall_ray.collision_mask=1
		crawler_wall_ray.exclude=[actor.get_rid()]
	var world := actor.get_world_3d().direct_space_state
	for pass_index in range(3):
		var correction := Vector3.ZERO
		for part in [glove_meshes[i],finger_meshes[i]]:
			var bounds: AABB=part.mesh.get_aabb()
			var center: Vector3=part.global_transform*bounds.get_center()
			var start:=Vector3(actor.global_position.x,center.y,actor.global_position.z)
			var direction:Vector3=(center-start).normalized()
			if direction.length_squared()<0.001: continue
			var extent: float = (part.global_transform*bounds).size.length()*0.5
			crawler_wall_ray.from=start
			crawler_wall_ray.to=center+direction*(extent+0.004)
			var hit:=world.intersect_ray(crawler_wall_ray)
			if hit.is_empty() or absf(hit.normal.y)>0.20:
				# A grazing wall can miss the radial ray but touch a glove corner.
				var world_bounds: AABB=part.global_transform*bounds
				for x in [world_bounds.position.x,world_bounds.end.x]:
					for z in [world_bounds.position.z,world_bounds.end.z]:
						crawler_wall_ray.to=Vector3(x,center.y,z)
						var corner_hit:=world.intersect_ray(crawler_wall_ray)
						if not corner_hit.is_empty() and absf(corner_hit.normal.y)<=0.20:
							hit=corner_hit
							break
					if not hit.is_empty() and absf(hit.normal.y)<=0.20: break
			if hit.is_empty() or absf(hit.normal.y)>0.20: continue
			var normal:Vector3=hit.normal
			var depth:=0.004+normal.dot(hit.position)-_projected_minimum(bounds,part.global_transform,normal)
			if depth>correction.length(): correction=normal*depth
		if correction.length_squared()<0.00000001: break
		var wrist:=hands[i].global_transform
		_solve_crawler_arm(i,wrist.origin+correction,wrist.basis.orthonormalized())

func _apply_crawler_contact(state: String) -> void:
	var wrist_targets: Array[Vector3] = [Vector3.ZERO,Vector3.ZERO]
	var wrist_bases: Array[Basis] = [Basis.IDENTITY,Basis.IDENTITY]
	var unit := scale.y
	var arm_length := 0.34*unit-0.001
	var drop := 0.0
	var edge_clearance: Array[bool] = [false,false]
	var moving := state != "idle"
	var forward := body.global_basis.z.normalized()
	for i in range(2):
		var wrist := hands[i].global_position
		var at := wrist+forward*0.034*unit
		var weight := palm_support[i]*palm_reentry_weight
		if moving and weight>0.8:
			if not palm_planted[i] or Vector2(at.x-palm_anchors[i].x,at.z-palm_anchors[i].z).length()>0.12:
				palm_anchors[i] = at
				palm_planted[i] = true
			var drift := palm_anchors[i]-at
			drift.y = 0.0
			var release := 1.0-smoothstep(0.07,0.12,drift.length())
			at += drift.limit_length(0.07)*weight*release
		else:
			palm_planted[i] = false
		var hit := _ground_probe(at)
		palm_valid[i] = not hit.is_empty()
		if not palm_valid[i]:
			palm_planted[i] = false
			# The palm anchor may be over empty space while a digit overlaps
			# the next tread. Keep the hand unplanted; only lift its envelope.
			var lift := 0.0
			for part in [glove_meshes[i],finger_meshes[i]]:
				var bounds: AABB = part.mesh.get_aabb()
				var at_mesh: Transform3D = part.global_transform
				var edge_hit := _ground_probe(at_mesh*bounds.get_center())
				if edge_hit.is_empty(): continue
				var edge_normal: Vector3 = edge_hit.normal
				var clearance := _projected_minimum(bounds,at_mesh,edge_normal)-edge_normal.dot(edge_hit.position)
				lift = maxf(lift,(0.004-clearance)/edge_normal.y)
			if lift>0.0:
				wrist_targets[i] = wrist+Vector3.UP*lift
				wrist_bases[i] = hands[i].global_basis.orthonormalized()
				edge_clearance[i] = true
			continue
		var normal: Vector3 = hit.normal
		var along := (forward-normal*forward.dot(normal)).normalized()
		var right := normal.cross(along).normalized()
		var palm_basis := Basis(right,-along,normal)
		var target: Vector3 = hit.position+normal*0.004-palm_basis*PALM_CENTER*unit
		target = wrist.lerp(target,weight)
		var hand_basis := hands[i].global_basis.orthonormalized().slerp(palm_basis,weight)
		# Swing hands also need clearance. Project the glove envelope
		# onto the detected support plane before solving the wrist position.
		var glove := glove_meshes[i]
		var digit_mesh := finger_meshes[i]
		var digit_transform := finger_pivots[i].transform*digit_mesh.transform
		var projection := hand_basis.transposed()*normal*unit
		var minimum := minf(_projected_minimum(glove.mesh.get_aabb(),glove.transform,projection),_projected_minimum(digit_mesh.mesh.get_aabb(),digit_transform,projection))
		var plane_height := (target-Vector3(hit.position)).dot(normal)+minimum
		var clearance_target := 0.004+0.012*(1.0-weight)
		target += normal*maxf(0.0,clearance_target-plane_height)
		# A planted anchor can lie on the lower tread while the fingers cross
		# a higher one. Validate the two predicted mesh centers independently.
		var hand_transform := Transform3D(hand_basis.scaled(Vector3.ONE*unit),target)
		var support_lift := 0.0
		var center_hits: Array[Dictionary] = []
		for part in [glove,digit_mesh]:
			var local_transform: Transform3D = glove.transform if part==glove else digit_transform
			var predicted := hand_transform*local_transform
			var bounds: AABB = part.mesh.get_aabb()
			var edge_hit := _ground_probe(predicted*bounds.get_center())
			center_hits.append(edge_hit)
			if edge_hit.is_empty(): continue
			var edge_normal: Vector3 = edge_hit.normal
			var edge_point: Vector3 = edge_hit.position
			if (edge_point-Vector3(hit.position)).dot(normal)<=0.002 and edge_normal.dot(normal)>0.999: continue
			var clearance := _projected_minimum(bounds,predicted,edge_normal)-edge_normal.dot(edge_point)
			support_lift = maxf(support_lift,(clearance_target-clearance)/edge_normal.y)
		target.y += maxf(support_lift,_crawler_obstacle_lift(i,hand_transform,forward,center_hits))
		wrist_targets[i] = target
		wrist_bases[i] = hand_basis
		var offset := target-shoulders[i].global_position
		var horizontal := Vector2(offset.x,offset.z).length()
		var vertical := sqrt(maxf(0.0,arm_length*arm_length-horizontal*horizontal))
		drop = maxf(drop,maxf(0.0,-offset.y-vertical)*weight)
	# Preserve the low trailing body; limit any downward compensation to clearance
	# available under non-arm geometry on the actor's reference plane.
	# With no requested drop, the clearance scan cannot change the result.
	if drop>0.0:
		var clearance := INF
		var floor_y := global_position.y
		for part: MeshInstance3D in trailing_meshes:
			clearance = minf(clearance,(part.global_transform*part.mesh.get_aabb()).position.y-floor_y)
		pelvis.position.y -= minf(drop,minf(0.075,maxf(0.0,clearance-0.003)))/unit
	for i in range(2):
		if palm_valid[i] or edge_clearance[i]:
			_solve_crawler_arm(i,wrist_targets[i],wrist_bases[i])

# Exact support function of a transformed AABB. Select the extremal
# corner in local space instead of transforming all eight corners.
static func _projected_minimum(bounds: AABB,at: Transform3D,axis: Vector3) -> float:
	var local_axis := at.basis.transposed()*axis
	return (at*bounds.get_support(-local_axis)).dot(axis)

func _solve_crawler_arm(i: int,target: Vector3,palm_basis: Basis) -> void:
	var shoulder := shoulders[i]
	var elbow := forearms[i]
	var wrist := hands[i]
	var origin := shoulder.global_position
	var upper := 0.18*scale.y
	var lower := 0.16*scale.y
	var delta := target-origin
	if delta.length_squared()<0.000001:
		return
	var direction := delta.normalized()
	var distance := clampf(delta.length(),absf(upper-lower)+0.001,upper+lower-0.001)
	var pole := elbow.global_position-origin
	pole -= direction*pole.dot(direction)
	if pole.length_squared()<0.000001:
		pole = body.global_basis.z.normalized().cross(direction)
	if pole.length_squared()<0.000001:
		pole = body.global_basis.x.normalized().cross(direction)
	var along := (upper*upper-lower*lower+distance*distance)/(2.0*distance)
	var bend := sqrt(maxf(0.0,upper*upper-along*along))
	var upper_direction := (direction*along+pole.normalized()*bend).normalized()
	var lower_direction := (direction*distance-upper_direction*upper).normalized()
	var axis := lower_direction.cross(upper_direction).normalized()
	var upper_basis := Basis(axis,-upper_direction,axis.cross(-upper_direction))
	var lower_basis := Basis(axis,-lower_direction,axis.cross(-lower_direction))
	shoulder.basis = (shoulder.get_parent().global_basis.inverse()*upper_basis).orthonormalized()
	elbow.basis = (shoulder.global_basis.inverse()*lower_basis).orthonormalized()
	# Orientation was blended in world space before the clearance projection.
	wrist.basis = (elbow.global_basis.inverse()*palm_basis).orthonormalized()

func set_hit_flash(enabled: bool) -> void:
	if enabled == flash_active:
		return
	flash_active = enabled
	for part: MeshInstance3D in enemy_meshes:
		part.material_overlay = flash_material if enabled else null

## x = fore/aft stride, y = knee lift. A full cycle closes continuously.
func _stride(cycle: float,stance: float) -> Vector2:
	var p := fposmod(cycle,1.0)
	if p < stance:
		return Vector2(-cos(PI*p/stance),0.0)
	var recovery := (p-stance)/(1.0-stance)
	return Vector2(cos(PI*recovery),sin(PI*recovery))

# Continuous periodic phase offset and bounded intra-stride cadence variation.
# One sprite cycle remains exactly one gait cycle, so speed scaling, replication
# and LOD skips cannot accumulate a divergent private animation clock.
func _individual_gait_phase(phase: float) -> float:
	var shifted := phase+gait_signature.x
	var warp := (gait_signature.y*2.0-1.0)*0.028
	return fposmod(shifted+warp*sin(TAU*shifted),1.0)

# Slow independent breathing and occasional short, smoothly enveloped twitches.
# Cosmetic only: the local clock never feeds the AI, gait phase or combat timer.
func _ambient_pose(clock: float) -> Vector3:
	var breathing := sin(TAU*(clock/(2.7+ambient_seed*1.2)+ambient_seed))
	var period := 5.2+ambient_seed*3.8
	var window := fposmod(clock+ambient_seed*period,period)
	var burst := smoothstep(0.0,0.09,window)*(1.0-smoothstep(0.12,0.48,window))
	var twitch := burst*sin(window*TAU*5.0)
	return Vector3(breathing,twitch,burst)

func _early_rise_chest_cost(boots: Array[AABB]) -> float:
	# Comparison envelopes already include the fixed clearance margin.
	var score := 0.0
	for part: MeshInstance3D in enemy_meshes:
		if not is_instance_valid(part) or not part.is_visible_in_tree(): continue
		var box := part.global_transform*part.get_aabb()
		for boot in boots:
			var hit := box.intersection(boot)
			if hit.has_volume(): score=maxf(score,minf(hit.size.x,minf(hit.size.y,hit.size.z)))
	return score

func _early_rise_chest_clearance() -> void:
	# Correct only the tracked target's first recovery samples. The last
	# survivor pose supplies conservative boot and arm envelopes; this is
	# not a physics collision response or a change to the recovery clock.
	if infected_kind=="crawler" or not is_instance_valid(actor):
		return
	if collapse_progress<0.83 or collapse_progress>=1.0 or absf(rise_clearance_turn)<0.01 or not actor.has_method("voxel_rise_boot_bounds") or not actor.has_method("voxel_rise_arm_bounds"):
		return
	var boots: Array[AABB] = actor.voxel_rise_boot_bounds()
	if boots.is_empty():
		return
	for i in range(boots.size()):
		boots[i]=boots[i].grow(0.004)
	var base := torso.rotation
	var cost := _early_rise_chest_cost(boots)
	if cost<0.008:
		return
	var arms: Array[AABB] = actor.voxel_rise_arm_bounds()
	for i in range(arms.size()):
		arms[i]=arms[i].grow(0.004)
	var arm_cost := _early_rise_chest_cost(arms)
	var best := base
	# Search two local tilt axes; keep yaw unchanged. Only the initial
	# obstructed recovery samples reach this bounded 25-candidate search.
	for pitch in [-0.30,-0.15,0.0,0.15,0.30]:
		for roll in [-0.30,-0.15,0.0,0.15,0.30]:
			var change := Vector3(pitch,0.0,roll)
			if change.length()>0.45:
				continue
			torso.rotation=base+change
			var score: float = _early_rise_chest_cost(boots)+change.length()*0.01
			# Arm penalty cannot reduce the cost: reject non-improving candidates.
			if score>=cost:
				continue
			score+=maxf(0.0,_early_rise_chest_cost(arms)-arm_cost)*0.25
			if score<cost and _lowest_mesh_y()>=global_position.y-0.006:
				best=torso.rotation
				cost=score
	torso.rotation=best
	# Reserve a second joint for the first obstructed recovery sample only.
	# The chest solution is retained when the lumbar search cannot improve
	# the conservative overlap/arm cost without lowering a mesh into ground.
	if collapse_progress>0.93 and _early_rise_chest_cost(boots)>0.02:
		var waist_base := waist.rotation
		var waist_best := waist_base
		var waist_cost := _early_rise_chest_cost(boots)
		var current_arms := _early_rise_chest_cost(arms)
		for pitch in [-0.45,-0.225,0.0,0.225,0.45]:
			for roll in [-0.45,-0.225,0.0,0.225,0.45]:
				var change := Vector3(pitch,0.0,roll)
				waist.rotation=waist_base+change
				var score: float = _early_rise_chest_cost(boots)+change.length()*0.01
				if score>=waist_cost:
					continue
				score+=maxf(0.0,_early_rise_chest_cost(arms)-current_arms)*0.25
				if score<waist_cost and _lowest_mesh_y()>=global_position.y-0.006:
					waist_best=waist.rotation
					waist_cost=score
		waist.rotation=waist_best
		# Transfer up to one quarter of a large lumbar correction to the chest.
		# Retain the accepted two-joint pose if no conservative alternative exists.
		var original_waist := waist_best-waist_base
		if original_waist.length()>0.50:
			var chest_best := torso.rotation
			var best_depth := _early_rise_chest_cost(boots)
			var best_arm := _early_rise_chest_cost(arms)
			var original_cost := original_waist.length()+(chest_best-base).length()
			var chosen_waist := waist_best
			var chosen_chest := chest_best
			waist.rotation=waist_base+original_waist*0.75
			for transfer in [0.75,1.0,1.25,1.5]:
				torso.rotation=chest_best+original_waist*0.25*transfer
				if (torso.rotation-base).length()>0.5 or (waist.rotation-waist_base).length()+(torso.rotation-base).length()>=original_cost:
					continue
				if _early_rise_chest_cost(boots)<=best_depth+0.001 and _early_rise_chest_cost(arms)<=best_arm+0.002 and _lowest_mesh_y()>=global_position.y-0.006:
					chosen_waist=waist.rotation
					chosen_chest=torso.rotation
					break
			waist.rotation=chosen_waist
			torso.rotation=chosen_chest

func apply_infected_pose(state: String,phase: float,yaw: float,delta: float,downed: bool=false,alert: String="idle",clock: float=-1.0,detail_update: bool=true,detail_ambient: bool=true) -> void:
	if crawler_wall_waist_active:
		waist.rotation=crawler_wall_waist_saved
		crawler_wall_waist_active=false
	if crawler_wall_torso_active:
		torso.rotation=crawler_wall_torso_saved
		crawler_wall_torso_active=false
		body.position.x=0.0
		body.position.z=0.0
	elif crawler_previous_retreat.length_squared()>0.0:
		body.position.x=0.0
		body.position.z=0.0
	if infected_kind!="crawler" or state not in ["attack","hurt","idle","walk","run","crouch_walk"] or downed or collapse_progress>0.0:
		crawler_previous_retreat=Vector3.ZERO
		crawler_previous_bend=Vector3.ZERO
		crawler_previous_chest=Vector3.ZERO
		crawler_previous_waist=Vector3.ZERO
	if state not in ["attack","hurt","idle","walk","run","crouch_walk"] or downed or collapse_progress>0.0:
		crawler_leg_bend=[Vector2.ZERO,Vector2.ZERO]
	var attacking := state == "attack" and not downed
	# Faster response during the strike keeps the silhouette close to the hit timer.
	var blend := 1.0 if not enemy_initialized else 1.0-exp(-maxf(delta,0.0)*(28.0 if attacking else 13.0))
	var moving := state in ["walk","run","crouch_walk"]
	var gait_target := 1.0 if moving and not downed else 0.0
	var ramp := 0.14 if infected_kind=="runner" else 0.24 if infected_kind=="special" else 0.19
	gait_weight = gait_target if not enemy_initialized or attacking or state=="hurt" or downed else move_toward(gait_weight,gait_target,maxf(delta,0.0)/ramp)
	enemy_initialized = true
	var gait_gain := smoothstep(0.0,1.0,gait_weight)
	var runner := infected_kind == "runner"
	var crawler := infected_kind == "crawler"
	var special := infected_kind == "special"
	var cycle := phase+appearance_variant*0.117
	var t := cycle*TAU
	# Deterministic rhythm distortion, periodic at the replicated animation boundary.
	if moving and infected_kind == "walker":
		cycle += sin(t)*0.055+sin(2.0*t+0.4)*0.018
		t = cycle*TAU
	var swing := sin(t)*gait_gain if moving else 0.0
	var stagger := sin(t*2.0+0.5)*gait_gain if moving else sin(t)*0.35
	var sway := (sin(t)*0.8+sin(2.0*t+0.4)*0.2)*gait_gain if moving else 0.0
	var sway_scale := 0.14 if infected_kind == "walker" else 0.055 if runner else 0.09 if special else 0.045
	sway_scale *= [0.86,1.0,1.14][appearance_variant]
	var individual_motion := (gait_signature.z*2.0-1.0) if clock>=0.0 and moving else 0.0
	sway_scale *= 1.0+individual_motion*0.12
	var lean := 0.33 if runner else 0.24 if special else 0.16
	var reach := 0.0
	var impact := 1.0-IMPACT_REMAINING/float(ATTACK_DURATION[infected_kind])
	var windup := 0.0
	var strike := 0.0
	var lead := -1.0 if appearance_variant%2==0 else 1.0
	# Presentation only: falling is quicker than standing up. Keep the gameplay timer authoritative.
	var was_collapsing := collapse_progress > 0.0
	var transition_time := (0.16 if special else 0.23) if downed else 0.30
	collapse_progress = move_toward(collapse_progress,1.0 if downed else 0.0,maxf(delta,0.0)/transition_time)
	var collapse := smoothstep(0.0,1.0,collapse_progress)
	var brace := sin(collapse_progress*PI)
	# Separate getting up from falling: reach first, tuck a knee, then extend.
	# Keep the existing 0.30 s visual recovery and let an attack take priority.
	var rising := not downed and not attacking and state!="hurt" and collapse_progress>0.0
	var rise_phase := 1.0-collapse_progress
	rise_support = smoothstep(0.04,0.22,rise_phase)*(1.0-smoothstep(0.48,0.77,rise_phase)) if rising else 0.0
	rise_kneel = smoothstep(0.12,0.40,rise_phase)*(1.0-smoothstep(0.56,0.97,rise_phase)) if rising else 0.0
	rise_contact = false
	body.rotation = Vector3(0.0,yaw if pivot_active else lerp_angle(body.rotation.y,yaw,blend),0.0)
	var directional := impact_direction.length_squared()>0.001 and (state=="hurt" or downed or collapse_progress>0.0)
	var local_impact := Vector3.ZERO
	if directional:
		local_impact = body.global_basis.inverse()*impact_direction
		local_impact.y = 0.0
		local_impact = local_impact.normalized()
	var fall_direction := local_impact if directional else Vector3.RIGHT
	# Roll to a free side before extending, rather than sweeping the head
	# straight through the survivor. The recovery clock is unchanged.
	if not rising:
		rise_clearance_latched = false
		rise_clearance_turn = 0.0
	elif not rise_clearance_latched:
		rise_clearance_latched = true
		if not crawler and directional and is_instance_valid(actor) and actor.has_method("voxel_rise_clearance_direction"):
			var away: Vector3 = body.global_basis.inverse()*actor.voxel_rise_clearance_direction()
			away.y = 0.0
			if away.length_squared()>0.001 and fall_direction.dot(away.normalized())< -0.3:
				var turn := fall_direction.signed_angle_to(away.normalized(),Vector3.UP)
				rise_clearance_turn = clampf(turn,-1.85,1.85)
	if rising:
		# Advance the initial arc gently: the face otherwise sweeps through
		# the nearby survivor before the lateral roll has developed.
		var clearance_arc := pow(smoothstep(0.0,0.45,rise_phase),0.55)
		fall_direction = fall_direction.rotated(Vector3.UP,rise_clearance_turn*clearance_arc)
	rise_hand = 1 if fall_direction.x>0.15 else 0 if fall_direction.x< -0.15 else (0 if appearance_variant%2==0 else 1)
	if attacking:
		# Prepare, accelerate, then follow through; no damage or root-motion changes.
		# Reach a readable silhouette sooner, holding it until acceleration.
		var cue_end := 0.27 if runner else 0.28 if crawler else 0.30
		windup = smoothstep(0.0,cue_end,phase)*(1.0-smoothstep(0.48,impact-0.07,phase))
		strike = smoothstep(0.48,impact-0.06,phase)*(1.0-smoothstep(impact,1.0,phase))
		stagger = 0.0
	# A short recoil followed by a slower recovery, driven by the existing hurt clip.
	var recoil := 0.0
	if state == "hurt" and not downed:
		recoil = smoothstep(0.0,0.18,phase)*(1.0-smoothstep(0.24,1.0,phase))
		lean += recoil*(0.23 if special else 0.40)*(local_impact.z if directional else -1.0)
		stagger = (local_impact.x if directional else lead)*recoil*(0.45 if special else 1.0)
	# Compose the prone crawler pose with a horizontal-axis fall. All rotations
	# remain visual; ground clearance is still resolved from the mesh envelope.
	var base_pitch := lerpf(1.38 if crawler else 0.0,0.0,collapse)
	# The prone body rolls about its longitudinal axis, opposite the reaching arm.
	# Drive the cue from the same phase as palm support, not a separate clock.
	var crawl_gain := gait_gain if crawler and moving and not downed and collapse_progress<=0.0 and clock>=0.0 else 0.0
	var crawl_target := (smoothstep(-0.35,0.35,cos(t))-smoothstep(-0.35,0.35,-cos(t)))*crawl_gain
	var settle_secondary := state=="idle" and not downed and collapse_progress<=0.0 and not pivot_active and clock>=0.0
	# Release locomotion cues during anticipation, never past the strike.
	var attack_settle := attacking and phase<0.22 and collapse_progress<=0.0 and not pivot_active and clock>=0.0
	var secondary_blend := maxf(blend,smoothstep(0.06,0.22,phase)) if attack_settle else blend
	settle_secondary = settle_secondary or attack_settle
	crawl_load = lerpf(crawl_load,crawl_target,secondary_blend) if crawl_gain>0.0 or settle_secondary else 0.0
	crawl_twist = lerpf(crawl_twist,-crawl_load*0.055,blend) if crawl_gain>0.0 else (lerpf(crawl_twist,0.0,secondary_blend) if settle_secondary else 0.0)
	if directional:
		var fall_axis := Vector3(fall_direction.z,0,-fall_direction.x).normalized()
		pelvis.basis = Basis(fall_axis,PI*0.5*collapse)*Basis(Vector3.RIGHT,base_pitch)
	elif crawl_gain>0.0 or (settle_secondary and crawler):
		pelvis.basis = Basis(Vector3.RIGHT,base_pitch)*Basis(Vector3.UP,crawl_twist)
	else:
		pelvis.rotation = Vector3(base_pitch,0,-PI*0.5*collapse)
	var attack_lean := -(0.32 if special else 0.25 if runner else 0.57 if crawler else 0.28)*windup+(0.36 if special else 0.12 if crawler else 0.24)*strike
	var twist := lead*(0.25*windup-0.22*strike)*(0.35 if special or crawler else 1.0)
	twist += (local_impact.x if directional else lead)*recoil*(0.10 if special else 0.23)
	var recoil_roll := -local_impact.x*recoil*(0.20 if special else 0.34) if directional else 0.0
	var gait_pitch := stagger*(0.025 if runner else 0.075 if special else 0.045)*(1.0 if moving else 0.0)
	if adaptive_stride and moving and clock>=0.0:
		gait_pitch *= stride_scale
		lean += 0.065*smoothstep(0.65,1.12,stride_scale) if runner or special else 0.0
	var posture_bias := (float(appearance_variant)-1.0)*0.026 if not crawler and state not in ["attack","hurt"] else 0.0
	posture_bias += individual_motion*0.025*gait_gain if not crawler else 0.0
	var terrain_gain := gait_gain*(1.0-collapse) if moving and not downed and not pivot_active else 0.0
	var terrain_lean := Vector3(terrain_grade.y*0.20,0,-terrain_grade.x*0.16)*terrain_gain
	if crawler:
		terrain_lean *= 0.35
	# Share weight between stance legs, then absorb touchdown via the terrain
	# IK solver. Keep the sagittal leg targets independent of torso sway.
	var weight_enabled := adaptive_stride and clock>=0.0 and moving and not downed and collapse_progress<=0.0 and not pivot_active
	load_balance = 0.0
	landing_compression = 0.0
	if weight_enabled:
		var stance_left := 0.52 if runner else 0.67 if special else 0.72 if lead<0.0 else 0.60
		var stance_right := 0.52 if runner else 0.67 if special else 0.72 if lead>0.0 else 0.60
		var left := _stance_loading(cycle,stance_left)
		var right := _stance_loading(cycle+0.5,stance_right)
		var load_gain := gait_gain*clampf(stride_scale,0.0,1.0)
		load_balance = (right.x-left.x)/maxf(left.x+right.x,0.35)*load_gain
		landing_compression = maxf(left.y,right.y)*(0.020 if runner else 0.032 if special else 0.016)*load_gain
	torso.position.x = lerpf(torso.position.x,load_balance*(0.019 if runner else 0.028 if special else 0.023)+crawl_load*0.018,blend)
	var torso_pitch := lerpf((0.05 if crawler else lean)+attack_lean+gait_pitch+posture_bias,0.08,collapse)+0.20*brace
	torso_pitch += rise_kneel*(0.10 if crawler else 0.24)
	var weight_shift := sway*sway_scale*(1.0-collapse)
	var inertial := inertia_angles*(1.0-collapse) if not downed and state not in ["attack","hurt"] else Vector3.ZERO
	var ambient := Vector3.ZERO
	if clock>=0.0 and not downed and state in ["idle","walk","run","crouch_walk"]:
		ambient = _ambient_pose(clock)*(1.0-collapse)
		# Keep the crawler's hand reach and the walking silhouette stable.
		ambient *= 0.45 if crawler else 1.0
		ambient.y *= 1.0-gait_gain
		ambient.z *= 1.0-gait_gain
	# Opposed lumbar/chest twist and shoulder-girdle travel. Suppress the
	# extra layer on crawlers, pivots and combat/recovery poses.
	var spine_gain := gait_gain*(1.0-collapse) if weight_enabled else 0.0
	var axial := sin(t)*(0.072 if runner else 0.045 if special else 0.060)*spine_gain
	var waist_target := Vector3(0.015*cos(t*2.0)*spine_gain,axial,load_balance*0.025*spine_gain)
	waist_motion = waist_motion.lerp(waist_target,secondary_blend) if spine_gain>0.0 or settle_secondary else Vector3.ZERO
	waist.rotation = waist_motion
	shoulder_motion = lerpf(shoulder_motion,-sin(t)*spine_gain,secondary_blend) if spine_gain>0.0 or settle_secondary else 0.0
	var chest_counter := Vector3(-waist_motion.x*0.6,-waist_motion.y*1.65-crawl_twist*0.55,-waist_motion.z*0.6)
	var ambient_torso := Vector3(ambient.x*0.012,ambient.y*0.025,ambient.y*0.018)
	var clearance_torso := Vector3.ZERO
	if rising and not crawler and is_instance_valid(actor) and actor.has_method("voxel_rise_clearance_direction"):
		var away: Vector3 = waist.global_basis.inverse()*actor.voxel_rise_clearance_direction()
		var amount := 0.50*sin(PI*rise_phase)
		if absf(rise_clearance_turn)>0.01:
			# Lead the lateral roll with the chest to clear the near hand.
			amount = 0.65*sqrt(maxf(0.0,sin(PI*rise_phase)))
		clearance_torso = Vector3(away.z,0,-away.x)*amount
	torso.rotation = torso.rotation.lerp(Vector3(torso_pitch,0.10*stagger+twist+0.12*brace+0.5*weight_shift,0.06*stagger-0.10*brace+weight_shift+recoil_roll-load_balance*0.055)+inertial+ambient_torso+terrain_lean+chest_counter+clearance_torso,blend)
	var expression := Vector3.ZERO
	var opening := 0.04+0.035*float(appearance_variant)+0.025*(0.5+0.5*sin(t))
	match alert:
		"investigate":
			expression = Vector3(-0.045,0.12*sin(t),lead*0.065)
			opening += 0.055
		"confirm":
			expression = Vector3(-0.13,0,lead*0.12)
			opening += 0.17
		"chase":
			expression = Vector3(0.09,0,-0.06)
			opening += 0.16+0.045*(0.5+0.5*sin(t))
	if attacking:
		expression = Vector3(-0.10*windup+0.12*strike,0,0)
		opening = 0.08+0.32*windup+0.55*strike
	elif state=="hurt":
		expression = Vector3(-0.09*recoil,0,recoil_roll*0.35)
		opening = 0.07+0.23*recoil
	if downed or collapse_progress>0.0:
		expression *= 1.0-collapse
		opening = lerpf(opening,0.10,collapse)
	expression += Vector3(ambient.x*-0.006,ambient.y*0.045+pivot_head_lead,ambient.y*0.035)
	var jaw_limit := 0.72 if special else 0.62
	jaw.rotation.x = lerpf(jaw.rotation.x,clampf(opening,0.0,jaw_limit),blend)
	var detail_delta := delta if detail_ambient or attacking or state=="hurt" or collapse_progress>0.0 else 1.0
	var detail_clock := clock if detail_ambient else -1.0
	if detail_update:
		detail_pose_updates += 1
		_update_eyelids(state,alert,detail_clock,detail_delta,downed,windup,strike,recoil)
		_update_face_tension(state,alert,detail_delta,downed,windup,strike,recoil)
	head.rotation = head.rotation.lerp(Vector3(lerpf(-0.87 if crawler else -lean*0.35,-0.12,collapse)-attack_lean*0.4-gait_pitch*0.65-rise_kneel*0.13,0.08*stagger-twist*0.6-weight_shift*0.35,0.09+0.04*stagger-weight_shift*0.6)+expression-inertial*0.55-terrain_lean*0.45+Vector3(0,waist_motion.y*0.35,load_balance*0.028),blend)
	for i in range(2):
		var side := -1.0 if i==0 else 1.0
		var limping := infected_kind == "walker" and side == lead
		var stance := 0.52 if runner else 0.67 if special else 0.72 if limping else 0.60
		foot_roll[i] = _foot_roll_angle(cycle+0.5*i,stance)*gait_gain*clampf(stride_scale,0.0,1.0) if weight_enabled else 0.0
		var stride := _stride(cycle+0.5*i,stance)*gait_gain if moving else Vector2.ZERO
		var gait := stride.x
		var amplitude := stride_scale if adaptive_stride and clock>=0.0 else 1.0
		var hip := gait*(0.76 if runner else 0.48 if special else 0.24 if limping else 0.40)*amplitude
		var knee := 0.07+stride.y*(0.90 if runner else 0.44 if special else 0.19 if limping else 0.52)*lerpf(0.45,1.0,amplitude)
		# Increase clearance only during swing. Support feet retain normal IK.
		var step_lift := stride.y*terrain_step*terrain_gain
		if not crawler:
			knee += step_lift*3.4
			hip -= step_lift*1.7
		var arm := (-0.65 if i==0 else -0.29)-gait*(0.72 if runner else 0.13 if special else 0.28)*(1.0+individual_motion*0.10)
		var elbow := -0.62 if runner else -0.23
		if moving:
			elbow -= stride.y*(0.22 if runner else 0.10)
		if crawler:
			# Arms pull while the legs trail; offset the dragging cycle from the arm reach.
			gait = sin(t+PI*i+0.18*i)*gait_gain if moving else 0.0
			var drag := sin(t+PI*i-0.55)*gait_gain if moving else 0.0
			# Trailing leg bends after the opposite arm pulls; a longer extension
			# phase makes the feet drag rather than mimic upright walking.
			var recovery := smoothstep(-0.15,0.75,cos(t+PI*i-0.65))*crawl_gain
			crawl_drag[i] = lerpf(crawl_drag[i],recovery,secondary_blend) if crawl_gain>0.0 or settle_secondary else 0.0
			hip = -0.12+0.13*drag-0.075*crawl_drag[i]
			knee = 0.18+0.15*maxf(0.0,-drag)+0.16*crawl_drag[i]
			arm = -1.10-0.52*gait
			elbow = -0.35-0.48*maxf(0.0,gait)
			# The reaching arm flexes a little more before a low ledge.
			elbow -= terrain_step*terrain_gain*maxf(0.0,cos(t+PI*i))*1.5
		var spread := 0.28 if special else 0.15
		# Arms lag the torso slightly and open on turns to suggest balance.
		arm -= inertial.x*0.30
		spread += absf(inertial.z)*0.28
		# Brief asymmetric shoulder twitch, suppressed as locomotion takes over.
		spread += ambient.x*0.004+ambient.z*(0.026 if side==lead else 0.006)
		if attacking:
			var primary := side == lead or special
			if crawler:
				# Prone chest rotates the shoulder frame by ~90 degrees.
				# Reach farther in that frame, while the other arm braces.
				arm = lerpf(arm,0.12 if primary else -1.10,windup)
				arm = lerpf(arm,-2.55 if primary else -0.95,strike)
				elbow = lerpf(elbow,-1.30 if primary else -0.32,windup)
				elbow = lerpf(elbow,-0.08 if primary else -0.42,strike)
				spread += (0.34 if primary else 0.08)*windup-0.08*strike
			else:
				var pull := 0.48 if special else 0.42 if primary else -0.12
				var extension := -1.80 if special else -1.58 if runner else -1.48
				arm = lerpf(arm,pull,windup)
				arm = lerpf(arm,extension if primary else extension+0.38,strike)
				elbow = lerpf(elbow,-1.12 if primary else -0.82,windup)
				elbow = lerpf(elbow,-0.10 if primary else -0.32,strike)
				spread += (0.58 if special else 0.26)*windup-0.08*strike
			if not crawler:
				hip += side*lead*(-0.12*windup+0.14*strike)
				knee += (0.23 if runner else 0.19 if special else 0.17)*windup+0.07*strike
		if recoil > 0.0:
			# Brace asymmetrically without changing the actor's authoritative position.
			var reaction_side := signf(local_impact.x) if directional and absf(local_impact.x)>0.2 else lead
			arm -= recoil*(0.25 if side == reaction_side else 0.48)
			elbow -= recoil*0.34
			spread += recoil*(0.12 if special else 0.25)
			if not crawler:
				knee += recoil*(0.10 if special else 0.20)
		if collapse_progress > 0.0:
			hip = lerpf(hip,-0.14+0.18*i,collapse)-0.25*brace
			knee = lerpf(knee,0.28+0.13*i,collapse)+0.50*brace
			var brace_side := -signf(fall_direction.x) if directional and absf(fall_direction.x)>0.2 else -1.0
			arm = lerpf(arm,-0.24-0.32*i,collapse)-brace*(0.60 if side==brace_side else 0.25)
			elbow = lerpf(elbow,-0.52,collapse)-0.26*brace
			spread += 0.22*brace
		if rising:
			var primary := i==rise_hand
			if not crawler:
				hip -= rise_kneel*(0.43 if primary else 0.24)
				knee += rise_kneel*(0.62 if primary else 0.36)
			arm -= rise_support*(0.48 if primary else 0.15)
			elbow -= rise_support*(0.20 if primary else 0.08)
			spread += rise_support*(0.19 if primary else 0.07)
		# Keep the authored joint history separate from last frame's IK solution.
		gait_hips[i] = lerpf(gait_hips[i],hip,blend)
		gait_knees[i] = lerpf(gait_knees[i],knee,blend)
		thighs[i].rotation = Vector3(gait_hips[i],0,0)
		shins[i].rotation = Vector3(gait_knees[i],0,0)
		var hip_angle := gait_hips[i]
		var knee_angle := gait_knees[i]
		feet[i].rotation = Vector3(-hip_angle-knee_angle+0.08*crawl_drag[i],0,0)
		reach = maxf(reach,THIGH_LENGTH*cos(hip_angle)+SHIN_LENGTH*cos(hip_angle+knee_angle)+SOLE_DEPTH)
		authored_shoulders[i] = authored_shoulders[i].lerp(Vector3(arm,0,side*spread),blend)
		authored_elbows[i] = lerpf(authored_elbows[i],elbow,blend)
		# Small scapular glide retains overlap with the sleeve/chest seam.
		shoulders[i].position = shoulder_rest[i]+Vector3(0,absf(shoulder_motion)*0.005,side*shoulder_motion*(0.015 if runner else 0.011))
		shoulders[i].rotation = authored_shoulders[i]
		forearms[i].rotation = Vector3(authored_elbows[i],0,0)
		hands[i].rotation = Vector3.ZERO
		if crawler:
			if moving:
				palm_support[i] = lerpf(1.0,smoothstep(-0.35,0.35,-cos(t+PI*i)),gait_gain)
			elif state=="idle" and settle_secondary:
				palm_support[i] = lerpf(palm_support[i],1.0,blend)
			else:
				palm_support[i] = 1.0
		if detail_update:
			# Open on reach, curl through the follow-through; no gameplay grab.
			var curl := 0.20+0.04*float(appearance_variant)
			if alert=="chase":
				curl += 0.10
			if attacking:
				curl = lerpf(0.42,0.025,maxf(windup,strike))
				curl = lerpf(curl,0.68,smoothstep(impact,1.0,phase))
			elif crawler:
				curl = 0.28*(1.0-palm_support[i]) if detail_ambient else 0.08
			elif rising:
				curl *= 1.0-rise_support
			if downed:
				curl = 0.36
			var finger_blend := blend if detail_delta==delta else 1.0
			finger_curl[i] = lerpf(finger_curl[i],curl,finger_blend)
			finger_pivots[i].rotation.x = finger_curl[i]
	var target_height := lerpf(0.21+0.013*absf(swing) if crawler else reach,0.20,collapse)
	if detail_update:
		_update_neck_pose(state,alert,detail_clock,detail_delta,downed)
	# The joint angles are already blended; applying a second height lag makes boots float or sink.
	pelvis.position.y = lerpf(pelvis.position.y,target_height,blend) if crawler or collapse_progress > 0.0 else target_height
	# Bound the actual transformed mesh envelope when lying down or crawling.
	# Only low postures need this; standing locomotion uses the analytic legs.
	if crawler or collapse_progress > 0.0 or was_collapsing:
		var lowest := _lowest_mesh_y()
		if is_finite(lowest):
			pelvis.position.y += (global_position.y-lowest+0.003)/scale.y
