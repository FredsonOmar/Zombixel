extends "res://codigo/sistema/streamed_environment.gd"
## Review-only extension of the real streamer. Never modifies campaign layout.
const Preview = preload("res://assets/3d/mapas/colecao_vila_preview.gd")
const Placement = preload("res://assets/3d/mapas/colecao_vila_posicionamento.gd")
var proposals: Array[Dictionary] = []
var templates: Preview
var preview_instances: Dictionary = {}
var prepared_seed: int = -1
var prepared_source: int = -1
# Pure values outlive chunk nodes; never keep references to unloaded props.
const Interactions = preload("res://assets/3d/mapas/colecao_vila_interacoes.gd")
var container_state: Dictionary = {}
var inventory: Dictionary = {}
var cart_state: Dictionary = {}
var cart_speed := 0.0
var cart_blocked := false
var fall_angle := 0.0
var fall_target := 0.0
# Accumulate signed lateral overload rather than tipping on a single noisy sample.
const TIP_EXPOSURE := .18
var tip_exposure := 0.0
const CART_ID := "preview_servico_carrinho"
const WHEEL_OFFSETS := [Vector3(-.245,0,-.34),Vector3(-.245,0,.34),Vector3(.245,0,-.34),Vector3(.245,0,.34)]
const MAX_TILT := .12
const SUSPENSION_TRAVEL := .035
const CASTER_RATE := 5.0
const LOAD_LIMIT := .05
const LOAD_FREQUENCY := 10.0
var load_tilt := Vector2.ZERO
var load_velocity := Vector2.ZERO
const MAX_COAST_SPEED := 1.8
const SURFACES := {
	"asphalt":Vector2(.22,.0008),
	"urban":Vector2(.36,.002),
	"trail":Vector2(.48,.0035),
	"field":Vector2(.42,.005),
	"forest":Vector2(.65,.007)
}
var roughness := 0.0
const MAX_LATERAL_SPEED := .55
var lateral_speed := 0.0
# Preview weather input. A future campaign adapter may supply per-position moisture.
var preview_wetness := 0.0
var moisture_source: Callable
const EMPTY_MASS := 18.0
const EMPTY_COM := Vector3(0,.42,0)
const MAX_CARGO := 48.0
const CARGO_SLOTS := [Vector3(-.13,.59,-.19),Vector3(.13,.59,-.19),Vector3(-.13,.59,.19),Vector3(.13,.59,.19),Vector3(-.13,.77,-.19),Vector3(.13,.77,-.19),Vector3(-.13,.77,.19),Vector3(.13,.77,.19)]
var cargo: Array = []
# V27: settled spilled boxes are authoritative data, independent of chunk nodes.
const SPILL_SIZE := Vector3(.20,.16,.28)
# Stacks with independent yaw and a collision skin between resting faces.
const SPILL_STACK_STEP := .178
const SPILL_MAX_LEVEL := 3
const SPILL_SUPPORT_MARGIN := .012
const SPILL_MAX_OFFSET := Vector2(.065,.09)
var spilled_cargo: Array[Dictionary] = []
var spill_instances: Dictionary = {}
# Deterministic kinematic trajectories with reserved resting poses.
# Unloaded chunks freeze their trajectory clock until the body returns.
var spill_flights: Dictionary = {}
const SPILL_GRAVITY := 9.81
const SPILL_RESTITUTION := .28
const SPILL_SLIDE_TIME := .26
const SPILL_REDIRECT_LIMIT := 3
var spill_redirects := 0
const SPILL_PAIR_RESTITUTION := .18
const SPILL_GROUND_FRICTION := .42
var spill_transfers := 0
var spill_moving_contacts := 0
var spill_spin_transfers := 0
# Runtime-only metrics and immutable query shape; never serialized.
var spill_query_shape: BoxShape3D
var terrain_rid_cache: Dictionary = {}
var terrain_cache_hits := 0
var terrain_cache_misses := 0
var spill_overlap_queries := 0
var spill_sweep_queries := 0
var spill_tick_steps := 0
var spill_contact_skips := 0
# Whole synchronized rounds are admitted by a deterministic work budget.
# No collision sweep grows beyond 1/60 s to compensate for overload.
const SPILL_STEP_BUDGET := 24
const SPILL_MAX_DEBT := .1
var spill_step_budget := SPILL_STEP_BUDGET
var spill_time_debt := 0.0
var spill_budget_deferrals := 0
var spill_body_steps := 0
var spill_last_work := 0
var spill_peak_work := 0
# Distant, isolated, slow straight slides can use 30 Hz swept checks.
# Rotating, airborne and interacting boxes always keep 60 Hz.
const SPILL_LOD_NEAR := 24.0
const SPILL_LOD_FAR := 32.0
const SPILL_LOD_MAX_TRAVEL := .025
var spill_lod_enabled := true
var spill_lod_coarse := false
var spill_lod_focuses: Array[Vector3] = []
var spill_lod_coarse_steps := 0
var spill_lod_fallbacks := 0
# Per-box clock remainder for mixed-resolution rounds. Runtime scheduling
# only: the saved trajectory elapsed remains the authoritative pose.
var spill_lod_pending: Dictionary = {}
var spill_lod_members: Dictionary = {}
var spill_lod_mixed_steps := 0
# Optional device-local calibration for isolated single-body scheduling.
# Timing never changes collision eligibility or serialized trajectories.
var spill_lod_single_calibration := {}
var spill_lod_cost_fallbacks := 0
# Preview-only online controller. Timings are device-local, not save data.
# Rendering follows the last confirmed physics segment, never predicts a
# future collision. The mesh alone receives the interpolated transform.
var spill_visual_enabled := true
var spill_visual_segments: Dictionary = {}
const SPILL_VISUAL_MAX_INTERVAL := 1.0/30.0
var spill_visual_updates := 0
var spill_visual_carries := 0
var spill_visual_trims := 0
# Cosmetic bursts only; no collision objects, no persistent state.
const SPILL_FX_MAX_BURSTS := 8
const SPILL_FX_LIFETIME := .85
var spill_fx_enabled := true
var spill_fx_bursts: Array[Dictionary] = []
var spill_fx_events := 0
var spill_fx_dropped := 0
var spill_fx_dust_mesh: QuadMesh
var spill_fx_chip_mesh: BoxMesh
var spill_fx_water_mesh: SphereMesh
var spill_fx_trails := 0
const SPILL_FX_TRAIL_SPACING := .05
const SPILL_FX_MAX_PARTICLES := 27
const SPILL_FX_MAX_MARKS := 16
var spill_fx_marks: Array[Dictionary] = []
var spill_fx_mark_texture: GradientTexture2D
var spill_fx_ring_texture: GradientTexture2D
# The water adapter supplies actual local depth in metres, independently
# of moisture. Default to no standing water until an adapter is provided.
var spill_water_depth_source: Callable
var spill_fx_ripples := 0
const SPILL_RIPPLE_BANK_STEP := .025
const SPILL_RIPPLE_BANK_RAYS := 16
const SPILL_RIPPLE_MAX_RADIUS := .45
var spill_ripple_bank_samples := 0
const SPILL_RIPPLE_SECTORS := 16
var spill_ripple_shader: Shader
const RippleRecheck = preload("res://assets/3d/mapas/colecao_vila_ripple_recheck.gd")
const SPILL_RIPPLE_RECHECK_BUDGET := 192
const SPILL_RIPPLE_RECHECK_SLICE := 96
var spill_ripple_recheck_cursor := 0
var spill_ripple_recheck_samples := 0
var spill_ripple_recheck_rebuilds := 0
var spill_auto_enabled := true
var spill_auto_target_usec := 2000.0
var spill_auto_budget := SPILL_STEP_BUDGET
var spill_auto_high := 0
var spill_auto_low := 0
var spill_auto_adjustments := 0
var spill_auto_window := {}
var spill_auto_samples := {"fine":[],"coarse":[]}
var spill_auto_probe_coarse := false
var spill_auto_probe_windows := 0
var spill_auto_calibrations := 0
const SPILL_AUTO_SAMPLE_COUNT := 3
const SPILL_AUTO_REPROBE_WINDOWS := 24

func reset_spill_auto() -> void:
	spill_auto_budget = clampi(spill_step_budget,8,48)
	spill_auto_high = 0
	spill_auto_low = 0
	spill_auto_adjustments = 0
	spill_auto_window = {}
	spill_auto_samples = {"fine":[],"coarse":[]}
	spill_auto_probe_coarse = false
	spill_auto_probe_windows = 0
	spill_auto_calibrations = 0
	spill_lod_single_calibration.clear()

func spill_auto_record_cost(usec: float,work: int) -> void:
	if work<=0 or not is_finite(usec) or usec<0.0 or not is_finite(spill_auto_target_usec) or spill_auto_target_usec<=0.0:
		return
	var cap := clampi(spill_step_budget,8,48)
	spill_auto_budget = clampi(spill_auto_budget,8,cap)
	if usec>spill_auto_target_usec*1.25:
		spill_auto_high += 1
		spill_auto_low = 0
	elif usec<spill_auto_target_usec*.60:
		spill_auto_low += 1
		spill_auto_high = 0
	else:
		spill_auto_high = 0
		spill_auto_low = 0
	var previous := spill_auto_budget
	if spill_auto_high>=3:
		spill_auto_budget = maxi(8,spill_auto_budget-8)
		spill_auto_high = 0
	elif spill_auto_low>=12:
		spill_auto_budget = mini(cap,spill_auto_budget+8)
		spill_auto_low = 0
	if previous!=spill_auto_budget:
		spill_auto_adjustments += 1

func _spill_auto_median(values: Array) -> float:
	var sorted := values.duplicate()
	sorted.sort()
	return float(sorted[sorted.size()/2])

func _spill_auto_accept_sample(coarse: bool,usec: float) -> void:
	if not is_finite(usec) or usec<=0.0:
		return
	var key := "coarse" if coarse else "fine"
	spill_auto_samples[key].append(usec)
	spill_auto_probe_coarse = not coarse
	if spill_auto_samples.fine.size()>=SPILL_AUTO_SAMPLE_COUNT and spill_auto_samples.coarse.size()>=SPILL_AUTO_SAMPLE_COUNT:
		calibrate_spill_lod_single(_spill_auto_median(spill_auto_samples.fine),_spill_auto_median(spill_auto_samples.coarse))
		spill_auto_calibrations += 1
		spill_auto_samples = {"fine":[],"coarse":[]}
		spill_auto_probe_windows = SPILL_AUTO_REPROBE_WINDOWS

func calibrate_spill_lod_single(fine_usec: float,coarse_usec: float) -> bool:
	if not is_finite(fine_usec) or not is_finite(coarse_usec) or fine_usec<=0.0 or coarse_usec<=0.0:
		return false
	# Require a meaningful benefit to justify the coarser temporal sampling.
	spill_lod_single_calibration = {"fine":fine_usec,"coarse":coarse_usec,"prefer_coarse":coarse_usec<fine_usec*.90}
	return true
# Broad phase is transient and local to a scheduling round.
const SPILL_INDEX_CELL := 4.0
const SPILL_INDEX_MAX_CELLS := 64
var spill_spatial_revision := 0
var spill_index_builds := 0
var spill_index_candidates := 0
var spill_index_possible_pairs := 0
# Islands are derived from live reservations and support neighborhoods.
# Sleeping means no kinematic trajectory, not a disabled collider.
var spill_island_builds := 0
var spill_island_sleep_skips := 0
# Runtime cache: conservative bounds may shrink without rebuilding.
# A bounded shrink tolerance prevents long-lived false connections.
const SPILL_CACHE_SHRINK := .25
var spill_cached_index: Dictionary = {}
var spill_cached_graph: Dictionary = {}
var spill_cached_revision := -1
var spill_cached_active: Array = []
var spill_cached_dependencies: Dictionary = {}
var spill_index_reuses := 0
var spill_island_reuses := 0
var spill_index_dirty_entries := 0
# WorldLayout.height_at interpolates a fixed 16 m triangulated grid.
# Cache exact vertex heights, never rounded sample positions.
const SPILL_HEIGHT_GRID := 16.0
const SPILL_HEIGHT_CACHE_LIMIT := 256
var spill_height_vertices: Dictionary = {}
var spill_height_identity: Array = []
var spill_height_hits := 0
var spill_height_misses := 0
var spill_terrain_samples := 0
var spill_terrain_duplicates := 0
# Only certify fully clear layout cells. Uncertain cells always query the
# authoritative point predicate; live physics queries are never cached.
const SPILL_FREE_CELL := 1.0
const SPILL_FREE_LIMIT := 512
var spill_free_cells: Dictionary = {}
var spill_free_identity: Array = []
var spill_free_hits := 0
var spill_free_builds := 0
var spill_free_fallbacks := 0
# Dedicated synchronous query slots; never share mutable parameters
# between collision purposes or preserve exclusions between calls.
var spill_query_slots: Dictionary = {}
var spill_query_allocations := 0
var spill_query_reuses := 0
# Optional diagnostic timers; disabled during ordinary gameplay.
var spill_profile_enabled := false
var spill_profile_usec := {"terrain":0,"physics":0,"islands":0}
var spill_profile_calls := {"terrain":0,"physics":0,"islands":0}
const SPILL_CORNERS := [
	Vector3(-.10,-.08,-.14),Vector3(-.10,-.08,.14),
	Vector3(-.10,.08,-.14),Vector3(-.10,.08,.14),
	Vector3(.10,-.08,-.14),Vector3(.10,-.08,.14),
	Vector3(.10,.08,-.14),Vector3(.10,.08,.14)]
const CARGO_CLEARANCE := Vector2(.022,.028)
const CARGO_STATIC_FRICTION := 1.15
const CARGO_KINETIC_FRICTION := .85
const CARGO_BOUNCE := .12
var cargo_offsets: Array[Vector2] = [Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]
var cargo_velocities: Array[Vector2] = [Vector2.ZERO,Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]
var stability_margin := 1.0
# V22: bounded visual rocking, not a rigid-body rollover.
const ROCK_LIMIT := .10
const ROCK_RATE := 9.0
var support_projection := Vector2.ZERO
var wheel_support := Vector4(.25,.25,.25,.25)
var rock_tilt := Vector2.ZERO

static func support_point(center: Vector3,longitudinal: float,lateral: float,grade: float,cross_grade: float) -> Vector2:
	return Vector2(center.x-center.y*(lateral/9.81+tan(cross_grade)),center.z-center.y*(longitudinal/9.81+tan(grade)))

static func support_weights(point: Vector2) -> Vector4:
	var x := clampf(.5+point.x/.49,0.0,1.0)
	var z := clampf(.5+point.y/.68,0.0,1.0)
	return Vector4((1.0-x)*(1.0-z),(1.0-x)*z,x*(1.0-z),x*z)

static func rocking_target(point: Vector2) -> Vector2:
	var x := point.x/.245
	var z := point.y/.34
	var target := Vector2(signf(z)*smoothstep(.8,1.15,absf(z)),-signf(x)*smoothstep(.8,1.15,absf(x)))*ROCK_LIMIT
	return target.limit_length(ROCK_LIMIT)

func step_cart_support(acceleration: Vector2,grade: float,cross_grade: float,dt: float) -> void:
	if not acceleration.is_finite() or not is_finite(grade) or not is_finite(cross_grade) or not is_finite(dt) or dt<=0.0:
		return
	var center: Vector3 = cargo_properties().center
	var point := support_point(center,acceleration.y,acceleration.x,grade,cross_grade)
	# Limit exceptional impact projections before filtering to avoid long recovery.
	point = point.clamp(Vector2(-.49,-.68),Vector2(.49,.68))
	var blend := 1.0-exp(-ROCK_RATE*dt)
	support_projection = support_projection.lerp(point,blend)
	wheel_support = support_weights(support_projection)
	rock_tilt = rock_tilt.lerp(rocking_target(support_projection),blend)

static func rocking_lift(base: Basis,rocked: Basis,centers: Array[Vector3]) -> float:
	var lowest := INF
	for point in centers:
		lowest = minf(lowest,(rocked*point).y-(base*point).y)
	return -lowest if not centers.is_empty() else 0.0

func reset_cargo_positions() -> void:
	cargo_offsets.fill(Vector2.ZERO)
	cargo_velocities.fill(Vector2.ZERO)

# Each supported stack slides as a unit. Clearance is smaller than the
# gap between boxes and basket walls, even with opposite stack offsets.
func step_cargo_motion(acceleration: Vector2,grade: float,cross_grade: float,dt: float) -> void:
	if cargo.size()!=8 or not acceleration.is_finite() or not is_finite(grade) or not is_finite(cross_grade) or not is_finite(dt) or dt<=0.0:
		return
	var force := -acceleration-Vector2(sin(cross_grade),sin(grade))*9.81
	for i in range(4):
		if float(cargo[i])<=0.0:
			continue
		var velocity := cargo_velocities[i]
		if velocity.length()<.0001 and force.length()<=CARGO_STATIC_FRICTION:
			cargo_velocities[i] = Vector2.ZERO
			continue
		velocity = (velocity+force*dt).move_toward(Vector2.ZERO,CARGO_KINETIC_FRICTION*dt)
		var offset := cargo_offsets[i]+velocity*dt
		for axis in range(2):
			if absf(offset[axis])>CARGO_CLEARANCE[axis]:
				var boundary := signf(offset[axis])
				offset[axis] = boundary*CARGO_CLEARANCE[axis]
				if velocity[axis]*boundary>0.0:
					velocity[axis] *= -CARGO_BOUNCE
		cargo_offsets[i] = offset
		cargo_velocities[i] = velocity

static func cargo_valid(values: Variant) -> bool:
	if not values is Array or values.size()!=8:
		return false
	var total := 0.0
	for i in range(8):
		var mass: Variant = values[i]
		if not (mass is float or mass is int) or not is_finite(float(mass)) or float(mass)<0.0 or float(mass)>12.0:
			return false
		if i>=4 and float(mass)>0.0 and float(values[i-4])<=0.0:
			return false
		total += float(mass)
	return total<=MAX_CARGO

func cargo_properties() -> Dictionary:
	var mass := EMPTY_MASS
	var weighted := EMPTY_COM*mass
	for i in range(cargo.size()):
		var point: Vector3 = CARGO_SLOTS[i]
		var offset := cargo_offsets[i%4]
		point += Vector3(offset.x,0,offset.y)
		mass += float(cargo[i])
		weighted += point*float(cargo[i])
	return {"mass":mass,"center":weighted/mass,"response":EMPTY_MASS/mass}

func set_cart_cargo(actor: Vector3,values: Array) -> bool:
	var node: Node3D = preview_instances.get(CART_ID)
	if not spilled_cargo.is_empty() or fall_angle!=0.0 or fall_target!=0.0 or not _near(node,actor) or absf(cart_speed)>.05 or absf(lateral_speed)>.05 or not cargo_valid(values):
		return false
	cargo = values.duplicate()
	reset_cargo_positions()
	_apply_cart(node)
	return true

# Positive margin means effective gravity projects inside the wheel footprint.
static func tip_margin(center: Vector3,longitudinal: float,lateral: float,grade: float,cross_grade: float) -> float:
	var point := support_point(center,longitudinal,lateral,grade,cross_grade)
	return minf(1.0-absf(point.x)/.245,1.0-absf(point.y)/.34)

static func stable_turn(center: Vector3,speed: float,turn: float,cross_grade: float,dt: float) -> float:
	if absf(speed)<.001 or dt<=0.0:
		return 0.0
	# Reserve 20% of the wheelbase support width for disturbances.
	var allowed := maxf(0.0,(.245*.8-absf(center.x))/maxf(center.y,.01)*9.81-absf(9.81*tan(cross_grade)))
	return clampf(turn,-allowed*dt/absf(speed),allowed*dt/absf(speed))

func _apply_cargo(visual: Node3D) -> void:
	var holder := visual.get_node_or_null("Cargo") as Node3D
	if holder==null:
		holder = Node3D.new()
		holder.name = "Cargo"
		visual.add_child(holder)
		var material := StandardMaterial3D.new()
		material.albedo_color = Color("#927753")
		material.roughness = .92
		for i in range(8):
			var mesh := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(.20,.16,.28)
			mesh.mesh = box
			mesh.material_override = material
			mesh.position = CARGO_SLOTS[i]
			holder.add_child(mesh)
	for i in range(8):
		var mesh := holder.get_child(i) as MeshInstance3D
		var slot: Vector3 = CARGO_SLOTS[i]
		var offset := cargo_offsets[i%4]
		mesh.position = slot+Vector3(offset.x,0,offset.y)
		mesh.visible = i<cargo.size() and float(cargo[i])>0.0

func set_preview_wetness(value: float) -> void:
	if is_finite(value):
		preview_wetness = clampf(value,0.0,1.0)

func cart_wetness(position: Vector3) -> float:
	if moisture_source.is_valid():
		var value: Variant = moisture_source.call(position)
		if (value is float or value is int) and is_finite(float(value)):
			return clampf(float(value),0.0,1.0)
	return preview_wetness

static func traction_profile(surface: Vector2,wetness: float) -> Vector3:
	var wet := clampf(wetness,0.0,1.0)
	var porous := smoothstep(.002,.007,surface.y)
	# x: rolling resistance; y: lateral grip acceleration; z: brake multiplier
	return Vector3(surface.x*(1.0+wet*porous*.6),lerpf(4.0,2.6,porous)*lerpf(1.0,.22,wet),lerpf(1.0,.48,wet))

static func lateral_step(speed: float,forward_speed: float,turn: float,grade: float,grip: float,dt: float) -> float:
	var unconstrained := speed-forward_speed*sin(turn)-9.81*sin(grade)*dt
	return clampf(move_toward(unconstrained,0.0,grip*dt),-MAX_LATERAL_SPEED,MAX_LATERAL_SPEED)

func prepare() -> bool:
	if layout == null:
		return false
	if prepared_source == layout.get_instance_id() and prepared_seed == int(layout.seed_value) and proposals.size()==7 and is_instance_valid(templates):
		return true
	var candidate := Placement.propose(layout)
	if candidate.size()!=7:
		proposals.clear()
		return false
	if not is_instance_valid(templates):
		var fresh := Preview.new()
		if not fresh.build():
			fresh.free()
			proposals.clear()
			return false
		templates = fresh
	proposals = candidate
	# A different world is a new preview session, not the old world's loot.
	container_state.clear()
	inventory.clear()
	cart_state.clear()
	fall_angle = 0.0
	fall_target = 0.0
	cargo = [0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0]
	spilled_cargo.clear()
	spill_instances.clear()
	spill_visual_segments.clear()
	clear_spill_fx()
	set_process(false)
	spill_flights.clear()
	spill_redirects = 0
	spill_transfers = 0
	spill_moving_contacts = 0
	spill_spin_transfers = 0
	terrain_rid_cache.clear()
	spill_time_debt = 0.0
	spill_lod_coarse = false
	spill_lod_focuses.clear()
	spill_lod_pending.clear()
	spill_lod_members.clear()
	reset_spill_auto()
	reset_spill_metrics()
	reset_cargo_positions()
	cart_speed = 0.0
	cart_blocked = false
	reset_cart_load()
	for entry in proposals:
		if entry.asset_id == "Carrinho":
			cart_state = {"position":entry.position,"distance":0.0,"yaw":entry.rotation_y,"wheels":[0.0,0.0,0.0,0.0],"casters":[0.0,0.0,0.0,0.0]}
		if entry.asset_id in ["Armario","Caixa","Contentor"]:
			container_state[entry.id] = {"fraction":0.0,"target":0.0,"claimed":false}
	prepared_source = layout.get_instance_id()
	prepared_seed = int(layout.seed_value)
	return true

func _build_chunk(key: Vector2i) -> void:
	super._build_chunk(key)
	for entry in proposals:
		var owner: Vector2i = entry.chunk
		if entry.asset_id == "Carrinho":
			owner = cart_chunk(cart_state.position)
		if owner != key:
			continue
		var source := templates.get_node(entry.asset_id) as Node3D
		var instance := source.duplicate() as Node3D
		instance.name = entry.id
		chunks[key].add_child(instance)
		instance.global_position = entry.position
		instance.rotation.y = entry.rotation_y
		preview_instances[entry.id] = instance
		if container_state.has(entry.id):
			_apply_container(entry.id,instance)
		elif entry.asset_id == "Carrinho":
			_apply_cart(instance)
	for item in spilled_cargo:
		var point := spill_position(item)
		if cart_chunk(point)==key:
			_spawn_spill(item)

func _refresh_positions(positions: Array[Vector3], force: bool) -> void:
	# Refresh proposals before the base streamer creates replacement chunks.
	# A failed proposal leaves the official environment intact and adds no props.
	if layout != null and not prepare():
		push_warning("Village preview placement unavailable for this layout")
		force = true
	# The base streamer can free and recreate terrain bodies, even at the
	# same coordinates. Never keep old RIDs across a refresh.
	terrain_rid_cache.clear()
	if force:
		clear_spill_height_cache()
		clear_spill_free_cache()
	var old_chunks := {}
	for key in chunks:
		if is_instance_valid(chunks[key]):
			old_chunks[key] = chunks[key].get_instance_id()
	spill_lod_focuses.clear()
	if layout!=null:
		spill_lod_focuses.assign(positions.filter(func(p):return p.is_finite() and layout.bounds.has_point(Vector2(p.x,p.z))))
	super._refresh_positions(positions,force)
	var changed := old_chunks.size()!=chunks.size()
	for key in chunks:
		if old_chunks.get(key,-1)!=chunks[key].get_instance_id():
			changed = true
			break
	if changed:
		spill_spatial_revision += 1
		spill_auto_window = {}
		_prune_spill_fx()
	for id in preview_instances.keys():
		if not is_instance_valid(preview_instances[id]):
			preview_instances.erase(id)
	for id in spill_instances.keys():
		if not is_instance_valid(spill_instances[id]):
			spill_instances.erase(id)
			spill_visual_segments.erase(id)
			spill_lod_pending.erase(id)
			spill_lod_members.erase(id)
	if spill_instances.is_empty():
		spill_time_debt = 0.0
		spill_lod_coarse = false
	if not preview_instances.has(CART_ID):
		cart_speed = 0.0
		cart_blocked = false
		reset_cart_load()

func _entry(id: String) -> Dictionary:
	for entry in proposals:
		if entry.id == id:
			return entry
	return {}

func _near(node: Node3D, actor: Vector3) -> bool:
	return is_instance_valid(node) and actor.is_finite() and node.global_position.distance_to(actor)<=Interactions.REACH

func _apply_container(id: String, node: Node3D) -> void:
	var state: Dictionary = container_state[id]
	var asset_id: String = _entry(id).asset_id
	for animation in templates.animations:
		if animation.id != asset_id:
			continue
		var player := node.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
		if player.assigned_animation != animation.clip or player.is_playing():
			player.play(animation.clip)
			player.pause()
		player.seek(float(animation.pose)*float(state.fraction),true)
		break
	for mesh in node.find_children("Loot_*","MeshInstance3D",true,false):
		mesh.visible = not state.claimed

func toggle_container(id: String, actor: Vector3) -> bool:
	var node: Node3D = preview_instances.get(id)
	if not container_state.has(id) or not _near(node,actor):
		return false
	var state: Dictionary = container_state[id]
	state.target = 0.0 if state.target>.5 else 1.0
	return true

func collect_container(id: String, actor: Vector3) -> Dictionary:
	var node: Node3D = preview_instances.get(id)
	if not container_state.has(id) or not _near(node,actor):
		return {}
	var state: Dictionary = container_state[id]
	var loot: Dictionary = Interactions.LOOT.get(_entry(id).asset_id,{})
	if loot.is_empty() or state.claimed or state.fraction<.999 or state.target<.999:
		return {}
	state.claimed = true
	for item in loot:
		inventory[item] = int(inventory.get(item,0))+int(loot[item])
	_apply_container(id,node)
	return loot.duplicate()

func _occupied(node: Node3D) -> bool:
	for moving in node.find_children("*","AnimatableBody3D",true,false):
		for child in moving.get_children():
			var shape := child as CollisionShape3D
			var query := PhysicsShapeQueryParameters3D.new()
			query.shape = shape.shape
			query.transform = shape.global_transform
			query.collision_mask = 2
			query.margin = .015
			if not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty():
				return true
	return false

func step_containers(delta: float) -> void:
	for id in container_state:
		var node: Node3D = preview_instances.get(id)
		if not is_instance_valid(node):
			continue
		var state: Dictionary = container_state[id]
		var goal := move_toward(float(state.fraction),float(state.target),maxf(delta,0.0)*Interactions.DOOR_SPEED)
		while not is_equal_approx(float(state.fraction),goal):
			var previous: float = state.fraction
			state.fraction = move_toward(previous,goal,.01)
			_apply_container(id,node)
			if _occupied(node):
				state.fraction = previous
				_apply_container(id,node)
				break

# Cart ownership follows its current position, not its original placement.
func cart_chunk(position: Vector3) -> Vector2i:
	return layout.chunk_key(Vector2(position.x,position.z))

func cart_ground_valid(position: Vector3, yaw: float, require_loaded: bool = false) -> bool:
	if not position.is_finite() or not is_finite(yaw):
		return false
	for offset in [Vector3.ZERO,Vector3(-.31,0,-.54),Vector3(.31,0,-.54),Vector3(-.31,0,.44),Vector3(.31,0,.44)]:
		var at: Vector3 = position+offset.rotated(Vector3.UP,yaw)
		var p := Vector2(at.x,at.z)
		if not layout.passable(p) or absf(layout.height_at(p)-position.y)>.04:
			return false
		if require_loaded and not chunks.has(cart_chunk(at)):
			return false
	return true

# Four ground samples yield a bounded chassis tilt and independent
# residual wheel travel. The physics holder remains upright and conservative.
static func suspension_pose(heights: Array) -> Dictionary:
	var pitch := clampf(atan2((heights[1]+heights[3]-heights[0]-heights[2])*.5,.68),-MAX_TILT,MAX_TILT)
	var roll := clampf(atan2((heights[2]+heights[3]-heights[0]-heights[1])*.5,.49),-MAX_TILT,MAX_TILT)
	var tilt := Basis.from_euler(Vector3(-pitch,0,roll))
	var mean: float = (heights[0]+heights[1]+heights[2]+heights[3])*.25
	var residuals := []
	for i in range(4):
		residuals.append(clampf(float(heights[i])-mean-(tilt*WHEEL_OFFSETS[i]).y,-SUSPENSION_TRAVEL,SUSPENSION_TRAVEL))
	return {"basis":tilt,"lift":clampf(mean,-SUSPENSION_TRAVEL,SUSPENSION_TRAVEL),"travel":residuals}

func ground_pose(position: Vector3,yaw: float) -> Dictionary:
	var heights := []
	for offset in WHEEL_OFFSETS:
		var p: Vector3 = position+offset.rotated(Vector3.UP,yaw)
		heights.append(layout.height_at(Vector2(p.x,p.z))-position.y)
	return suspension_pose(heights)

# Match the road rectangles used by the base renderer, then blend the
# procedural biome weights for the remaining terrain.
func cart_surface(position: Vector3) -> Vector2:
	var p := Vector2(position.x,position.z)
	var trail := false
	for road: Dictionary in layout.chunk_data(layout.chunk_key(p)).roads:
		var strip := Rect2(road.a,Vector2.ZERO).expand(road.b).grow(float(road.width)*.5)
		if strip.has_point(p):
			if road.get("type","road")!="trail":
				return SURFACES.asphalt
			trail = true
	if trail:
		return SURFACES.trail
	var weights: Vector3 = layout.biome_weights(p)
	return SURFACES.forest*weights.x+SURFACES.field*weights.y+SURFACES.urban*weights.z

func cart_grade(position: Vector3,yaw: float) -> float:
	var p := Vector2(position.x,position.z)
	var along := Vector2(sin(yaw),cos(yaw))*.4
	return atan2(layout.height_at(p+along)-layout.height_at(p-along),.8)

static func surface_speed(speed: float,input: float,brake: bool,drag: float,grade: float,dt: float,brake_factor: float = 1.0,mass_response: float = 1.0) -> float:
	# Signed downhill acceleration; rolling resistance can hold gentle grades.
	var gravity := -9.81*sin(grade)
	if brake:
		return move_toward(speed,0.0,maxf(Interactions.CART_BRAKE*brake_factor*mass_response-absf(gravity),.15)*dt)
	if is_zero_approx(input):
		return clampf(move_toward(speed+gravity*dt,0.0,drag*dt),-MAX_COAST_SPEED,MAX_COAST_SPEED)
	var rate := Interactions.CART_BRAKE*brake_factor if speed*input<0.0 else Interactions.CART_ACCEL
	var target := input*Interactions.CART_SPEED
	var next := move_toward(speed,target,rate*mass_response*dt)+gravity*dt
	return clampf(next,-MAX_COAST_SPEED,MAX_COAST_SPEED)

static func wheel_rumble(position: Vector3,yaw: float,index: int,amplitude: float) -> float:
	var offset: Vector3 = WHEEL_OFFSETS[index]
	var p := position+offset.rotated(Vector3.UP,yaw)
	# Spatial, not temporal noise: reversals revisit the same surface.
	return amplitude*(.65*sin(p.x*43.0+p.z*31.0)+.35*sin(p.x*81.0-p.z*53.0))

func _apply_cart(node: Node3D) -> void:
	node.global_position = cart_state.position
	node.rotation.y = cart_state.yaw
	var visual := node.get_node_or_null("CartVisual") as Node3D
	if visual == null:
		var player := node.find_children("*","AnimationPlayer",true,false)[0] as AnimationPlayer
		player.play("Girar_rodas")
		player.pause()
		player.seek(0.0,true)
		# Disable the baked clip before changing its target hierarchy.
		player.active = false
		var model := player.get_parent() as Node3D
		while model.get_parent()!=node:
			model = model.get_parent() as Node3D
		visual = Node3D.new()
		visual.name = "CartVisual"
		node.add_child(visual)
		model.reparent(visual,true)
		var i := 0
		for side in ["L","R"]:
			for axle in ["Back","Front"]:
				var wheel := visual.find_child("Wheel_"+side+"_"+axle,true,false) as Node3D
				var pivot := Node3D.new()
				pivot.name = "Caster_%s" % i
				visual.add_child(pivot)
				pivot.position = visual.to_local(wheel.global_position)
				pivot.set_meta("rest",pivot.position)
				wheel.reparent(pivot,true)
				var fork := visual.find_child("ForkPivot_"+side+"_"+axle,true,false) as Node3D
				fork.reparent(pivot,true)
				i += 1
	_apply_cargo(visual)
	var body := node.get_node("FixedCollision") as StaticBody3D
	var shape := body.get_child(0) as CollisionShape3D
	var box := shape.shape as BoxShape3D
	body.transform = side_fall_pose(box.size,shape.position,fall_angle)
	if fall_angle!=0.0:
		visual.transform = body.transform
		for i in range(4):
			var pivot := visual.get_node("Caster_%s" % i) as Node3D
			pivot.position = pivot.get_meta("rest")
			pivot.rotation.y = float(cart_state.casters[i])
			var wheel := pivot.find_child("Wheel_*",true,false) as Node3D
			if wheel!=null:
				wheel.rotation.x = float(cart_state.wheels[i])
		return
	var pose := ground_pose(cart_state.position,float(cart_state.yaw))
	var ground_basis: Basis = pose.basis
	var angles := ground_basis.get_euler()
	angles.x = clampf(angles.x+load_tilt.x,-MAX_TILT,MAX_TILT)
	angles.z = clampf(angles.z+load_tilt.y,-MAX_TILT,MAX_TILT)
	var loaded_basis := Basis.from_euler(angles)
	var rocked_basis := loaded_basis*Basis.from_euler(Vector3(rock_tilt.x,0,rock_tilt.y))
	var wheel_centers: Array[Vector3] = []
	var i := 0
	for side in ["L","R"]:
		for axle in ["Back","Front"]:
			var pivot := visual.get_node("Caster_%s" % i) as Node3D
			var rest: Vector3 = pivot.get_meta("rest")
			# Compensate the wheel travel for inertial chassis motion.
			var offset: Vector3 = WHEEL_OFFSETS[i]
			var difference: float = (ground_basis*offset).y-(loaded_basis*offset).y
			var jitter := wheel_rumble(cart_state.position,float(cart_state.yaw),i,roughness)
			pivot.position = rest+Vector3.UP*clampf(float(pose.travel[i])+difference+jitter,-SUSPENSION_TRAVEL,SUSPENSION_TRAVEL)
			wheel_centers.append(pivot.position)
			pivot.rotation.y = float(cart_state.casters[i])
			var wheel := pivot.get_node("Wheel_"+side+"_"+axle) as Node3D
			wheel.rotation.x = float(cart_state.wheels[i])
			i += 1
	# Rock around the lowest remaining support rather than sinking into the ground.
	visual.transform = Transform3D(rocked_basis,Vector3.UP*(float(pose.lift)+rocking_lift(loaded_basis,rocked_basis,wheel_centers)))

# The upright proxy is supported by sampled terrain, not its bottom face.
# Exclude only the terrain trimeshes from the obstacle sweep; walls, trees,
# water barriers, other props and actors remain solid.
func reset_spill_metrics() -> void:
	terrain_cache_hits = 0
	terrain_cache_misses = 0
	spill_overlap_queries = 0
	spill_sweep_queries = 0
	spill_tick_steps = 0
	spill_contact_skips = 0
	spill_budget_deferrals = 0
	spill_body_steps = 0
	spill_last_work = 0
	spill_peak_work = 0
	spill_lod_coarse_steps = 0
	spill_lod_fallbacks = 0
	spill_lod_mixed_steps = 0
	spill_lod_cost_fallbacks = 0
	spill_index_builds = 0
	spill_index_candidates = 0
	spill_index_possible_pairs = 0
	spill_island_builds = 0
	spill_island_sleep_skips = 0
	spill_index_reuses = 0
	spill_island_reuses = 0
	spill_index_dirty_entries = 0
	spill_height_hits = 0
	spill_height_misses = 0
	spill_terrain_samples = 0
	spill_terrain_duplicates = 0
	spill_free_hits = 0
	spill_free_builds = 0
	spill_free_fallbacks = 0
	spill_query_allocations = 0
	spill_query_reuses = 0
	spill_query_slots.clear()
	reset_spill_profile()
	clear_spill_free_cache()
	clear_spill_height_cache()
	clear_spill_spatial_cache()

func clear_spill_spatial_cache() -> void:
	spill_cached_index = {}
	spill_cached_graph = {}
	spill_cached_revision = -1
	spill_cached_active = []
	spill_cached_dependencies = {}

func spill_shape() -> BoxShape3D:
	if spill_query_shape==null:
		spill_query_shape = BoxShape3D.new()
		spill_query_shape.size = SPILL_SIZE
	return spill_query_shape

func cart_terrain_exclusions(position: Vector3) -> Array[RID]:
	var key := cart_chunk(position)
	if terrain_rid_cache.has(key):
		terrain_cache_hits += 1
		# Callers append exclusions. Never let them mutate the cache.
		return terrain_rid_cache[key].duplicate()
	terrain_cache_misses += 1
	var result: Array[RID] = []
	for x in range(key.x-1,key.x+2):
		for z in range(key.y-1,key.y+2):
			var chunk: Node3D = chunks.get(Vector2i(x,z))
			if not is_instance_valid(chunk):
				continue
			var ground := chunk.get_node_or_null("Terrain")
			if ground!=null:
				for child in ground.get_children():
					if child is StaticBody3D:
						result.append(child.get_rid())
	terrain_rid_cache[key] = result.duplicate()
	return result

# V23 preflight: a side fall rotates the existing conservative box about
# its lower outer edge. No state or collision object is moved by this query.
static func side_fall_pose(size: Vector3,center: Vector3,angle: float) -> Transform3D:
	var edge := Vector3(center.x-signf(angle)*size.x*.5,center.y-size.y*.5,center.z)
	var basis := Basis(Vector3.BACK,angle)
	return Transform3D(basis,edge-basis*edge)

func cart_fall_clear(node: Node3D,from_angle: float,to_angle: float) -> bool:
	if not is_instance_valid(node) or not is_finite(from_angle) or not is_finite(to_angle):
		return false
	if absf(from_angle)>PI*.5+.000001 or absf(to_angle)>PI*.5+.000001:
		return false
	var body := node.get_node("FixedCollision") as StaticBody3D
	var shape := body.get_child(0) as CollisionShape3D
	var box := shape.shape as BoxShape3D
	if box==null:
		return false
	var half := box.size*.5
	var center := shape.position
	var origin := node.global_transform
	var exclusions := cart_terrain_exclusions(node.global_position)
	exclusions.append(body.get_rid())
	var steps := maxi(1,ceili(absf(to_angle-from_angle)/deg_to_rad(2.0)))
	for i in range(steps+1):
		var angle := lerpf(from_angle,to_angle,float(i)/steps)
		var pose := origin*side_fall_pose(box.size,center,angle)*shape.transform
		# All projected corners must stay in loaded, passable terrain. A
		# slope may reject the fall rather than allowing penetration.
		for x in [-1.0,1.0]:
			for y in [-1.0,1.0]:
				for z in [-1.0,1.0]:
					var corner := pose*Vector3(half.x*x,half.y*y,half.z*z)
					var point := Vector2(corner.x,corner.z)
					if not chunks.has(cart_chunk(corner)) or not layout.passable(point) or corner.y<layout.height_at(point)-.025:
						return false
		var query := PhysicsShapeQueryParameters3D.new()
		query.shape = box
		query.transform = pose
		query.collision_mask = 3
		query.exclude = exclusions
		# Small conservative skin accounts for finite angular sampling.
		query.margin = .018
		if not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty():
			return false
	return true

# Signed seconds of excess lateral load. Reverse overload first cancels old exposure.
static func lateral_tip_exposure(previous: float,point_x: float,dt: float) -> float:
	var ratio := point_x/.245
	if absf(ratio)<=1.08:
		return move_toward(previous,0.0,2.0*dt)
	return clampf(previous+signf(ratio)*clampf((absf(ratio)-1.0)*2.0,.2,3.0)*dt,-TIP_EXPOSURE,TIP_EXPOSURE)

# Conservative energy test for a sudden lateral stop. The available kinetic
# energy per unit mass must exceed the rise of the center of mass to the edge.
static func lateral_impact_can_tip(center: Vector3,side_speed: float,cross_grade: float) -> bool:
	if absf(side_speed)<.001:
		return false
	var reach := maxf(.0,.245-signf(side_speed)*center.x)
	var height := maxf(.01,center.y)
	var barrier := maxf(0.0,sqrt(reach*reach+height*height)-height+reach*sin(cross_grade)*signf(side_speed))
	return .5*side_speed*side_speed>=9.81*barrier

func evaluate_auto_tip(node: Node3D,acceleration: Vector2,grade: float,cross_grade: float,dt: float,impact_side: float = 0.0) -> bool:
	if fall_angle!=0.0 or fall_target!=0.0 or not is_instance_valid(node) or not acceleration.is_finite() or not is_finite(grade) or not is_finite(cross_grade) or not is_finite(dt) or dt<=0.0 or not is_finite(impact_side):
		return false
	var center: Vector3 = cargo_properties().center
	var point := support_point(center,acceleration.y,acceleration.x,grade,cross_grade)
	if impact_side!=0.0 and lateral_impact_can_tip(center,impact_side,cross_grade):
		tip_exposure = signf(impact_side)*TIP_EXPOSURE
	else:
		tip_exposure = lateral_tip_exposure(tip_exposure,point.x,minf(dt,1.0/60.0))
	if absf(tip_exposure)<TIP_EXPOSURE:
		return false
	# Positive roll drops the negative-X side, hence the opposite sign.
	var direction := -signf(tip_exposure)
	var started := _begin_side_fall(node,direction)
	tip_exposure = 0.0
	return started

## Preview-only deliberate side tip and manual recovery; sweep before changing state.
func tip_cart(actor: Vector3,direction: float) -> bool:
	var node: Node3D = preview_instances.get(CART_ID)
	if not _near(node,actor):
		return false
	return _begin_side_fall(node,direction)

func _begin_side_fall(node: Node3D,direction: float) -> bool:
	if fall_angle!=0.0 or fall_target!=0.0 or not is_instance_valid(node) or not is_finite(direction) or absf(direction)<.001:
		return false
	var target := signf(direction)*PI*.5
	if not cart_fall_clear(node,0.0,target):
		return false
	fall_target = target
	cart_speed = 0.0
	reset_cart_load()
	return true

func recover_cart(actor: Vector3) -> bool:
	var node: Node3D = preview_instances.get(CART_ID)
	if not spill_flights.is_empty() or fall_angle==0.0 or not _near(node,actor) or not cart_fall_clear(node,fall_angle,0.0):
		return false
	fall_target = 0.0
	reset_cart_load()
	return true

func step_fall(delta: float) -> void:
	var node: Node3D = preview_instances.get(CART_ID)
	if not is_instance_valid(node) or not is_finite(delta) or delta<=0.0 or fall_angle==fall_target:
		return
	var rate := 2.4 if fall_target!=0.0 else 1.4*float(cargo_properties().response)
	var next := move_toward(fall_angle,fall_target,rate*minf(delta,.1))
	if not cart_fall_clear(node,fall_angle,next):
		fall_target = fall_angle
		return
	fall_angle = next
	_apply_cart(node)
	if absf(fall_angle)>=PI*.5-.000001 and absf(fall_target)>=PI*.5-.000001:
		spill_cart_payload(node)

func spill_position(item: Dictionary) -> Vector3:
	var point := Vector2(float(item.x),float(item.z))
	return Vector3(point.x,layout.height_at(point)+SPILL_SIZE.y*.5+.006+int(item.get("level",0))*SPILL_STACK_STEP,point.y)

func spill_ground_valid(item: Dictionary,require_loaded: bool = false) -> bool:
	var center := spill_position(item)
	var basis := Basis(Vector3.UP,float(item.yaw))
	for x in [-1.0,1.0]:
		for z in [-1.0,1.0]:
			var corner := center+basis*Vector3(x*SPILL_SIZE.x*.5,0,z*SPILL_SIZE.z*.5)
			var point := Vector2(corner.x,corner.z)
			if (require_loaded and not chunks.has(cart_chunk(corner))) or not layout.passable(point) or absf(layout.height_at(point)-(center.y-SPILL_SIZE.y*.5-.006-int(item.get("level",0))*SPILL_STACK_STEP))>.025:
				return false
	return true

func _spawn_spill(item: Dictionary) -> void:
	var id := int(item.slot)
	var position := spill_position(item)
	var key := cart_chunk(position)
	if not chunks.has(key):
		return
	var body := AnimatableBody3D.new()
	body.sync_to_physics = false
	body.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	body.name = "SpilledCargo_%s" % id
	body.collision_layer = 1
	body.collision_mask = 3
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = SPILL_SIZE
	shape.shape = box
	body.add_child(shape)
	var mesh := MeshInstance3D.new()
	mesh.name = "CargoVisual"
	var cube := BoxMesh.new()
	cube.size = SPILL_SIZE
	mesh.mesh = cube
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#927753")
	material.roughness = .92
	mesh.material_override = material
	body.add_child(mesh)
	chunks[key].add_child(body)
	body.global_position = position
	body.rotation.y = float(item.yaw)
	spill_instances[id] = body
	spill_visual_segments.erase(id)
	if spill_flights.has(id):
		var flight: Dictionary = spill_flights[id]
		body.global_transform = spill_flight_pose(flight,float(flight.elapsed))

# Separating-axis check for two flat boxes, including a small contact skin.
static func spill_rect_overlap(a: Dictionary,b: Dictionary) -> bool:
	var delta := Vector2(float(b.x)-float(a.x),float(b.z)-float(a.z))
	var ax := Vector2(cos(float(a.yaw)),-sin(float(a.yaw)))
	var az := Vector2(-ax.y,ax.x)
	var bx := Vector2(cos(float(b.yaw)),-sin(float(b.yaw)))
	var bz := Vector2(-bx.y,bx.x)
	for axis in [ax,az,bx,bz]:
		var radius := (absf(axis.dot(ax))+absf(axis.dot(bx)))*SPILL_SIZE.x*.5+(absf(axis.dot(az))+absf(axis.dot(bz)))*SPILL_SIZE.z*.5+.018
		if absf(delta.dot(axis))>=radius:
			return false
	return true

static func spill_volume_overlap(a: Dictionary,b: Dictionary) -> bool:
	return int(a.get("level",0))==int(b.get("level",0)) and spill_rect_overlap(a,b)

static func spill_local_offset(base: Dictionary,upper: Dictionary) -> Vector2:
	var delta := Vector3(float(upper.x)-float(base.x),0,float(upper.z)-float(base.z)).rotated(Vector3.UP,-float(base.yaw))
	return Vector2(delta.x,delta.z)

# Contact polygon in the local XZ frame of the upper box. Clip the
# lower rectangle against its four sides, preserving convex CCW order.
static func spill_contact_polygon(upper: Dictionary,lower: Dictionary = {}) -> PackedVector2Array:
	var half := Vector2(SPILL_SIZE.x,SPILL_SIZE.z)*.5
	var corners := PackedVector2Array([Vector2(-half.x,-half.y),Vector2(half.x,-half.y),Vector2(half.x,half.y),Vector2(-half.x,half.y)])
	if lower.is_empty():
		return corners
	var offset := spill_local_offset(upper,lower)
	var angle := -angle_difference(float(upper.yaw),float(lower.yaw))
	var polygon := PackedVector2Array()
	for corner in corners:
		polygon.append(offset+corner.rotated(angle))
	for normal in [Vector2.RIGHT,Vector2.LEFT,Vector2.DOWN,Vector2.UP]:
		var limit := half.x if absf(normal.x)>.5 else half.y
		var clipped := PackedVector2Array()
		if polygon.is_empty():
			break
		var previous := polygon[polygon.size()-1]
		var previous_d := previous.dot(normal)-limit
		for point in polygon:
			var d := point.dot(normal)-limit
			if (d<=0.0)!=(previous_d<=0.0):
				clipped.append(previous.lerp(point,previous_d/(previous_d-d)))
			if d<=0.0:
				clipped.append(point)
			previous = point
			previous_d = d
		polygon = clipped
	return polygon

static func spill_polygon_area(polygon: PackedVector2Array) -> float:
	var area := 0.0
	for i in range(polygon.size()):
		area += polygon[i].cross(polygon[(i+1)%polygon.size()])
	return absf(area)*.5

static func spill_polygon_margin(polygon: PackedVector2Array,point: Vector2) -> float:
	if polygon.size()<3:
		return -INF
	var margin := INF
	for i in range(polygon.size()):
		var edge := polygon[(i+1)%polygon.size()]-polygon[i]
		if edge.length_squared()>.0000000001:
			margin = minf(margin,edge.cross(point-polygon[i])/edge.length())
	return margin

# Find the first supporting edge reached by a ray from the mass projection.
# Polygon points are CCW in local XZ coordinates.
static func spill_tip_edge(polygon: PackedVector2Array,center: Vector2,direction: Vector2) -> Dictionary:
	if polygon.size()<3 or not center.is_finite() or not direction.is_finite() or direction.length_squared()<.000001:
		return {}
	if spill_polygon_margin(polygon,center)<0.0:
		return {}
	var axis := direction.normalized()
	var distance := INF
	var result := {}
	for i in range(polygon.size()):
		var a := polygon[i]
		var edge := polygon[(i+1)%polygon.size()]-a
		if edge.length_squared()<.0000000001:
			continue
		var outward := Vector2(edge.y,-edge.x).normalized()
		var projected := outward.dot(axis)
		if projected<=.00001:
			continue
		var travel := outward.dot(a-center)/projected
		if travel<distance:
			distance = travel
			var contact := center+axis*travel
			result = {"pivot":Vector3(contact.x,-SPILL_SIZE.y*.5,contact.y),"axis":Vector3(-edge.x,0,-edge.y).normalized(),"distance":outward.dot(a-center),"normal":outward}
	return result

static func spill_tip_pose(start: Transform3D,edge: Dictionary,angle: float) -> Transform3D:
	var pivot: Vector3 = edge.pivot
	var rotation := Basis(Vector3(edge.axis),angle)
	return start*Transform3D(rotation,pivot-rotation*pivot)

static func spill_supports(base: Dictionary,upper: Dictionary) -> bool:
	var offset := spill_local_offset(base,upper).abs()
	return int(upper.get("level",0))==int(base.get("level",0))+1 and offset.x<=SPILL_MAX_OFFSET.x+.00001 and offset.y<=SPILL_MAX_OFFSET.y+.00001 and spill_polygon_area(spill_contact_polygon(upper,base))>=.020

# Contact patch for independently rotated boxes. The upper substack's mass projection
# must remain inside every supporting patch, not just the bottom footprint.
static func spill_stack_stability(members: Array[Dictionary]) -> Dictionary:
	var margin := INF
	var pressure := 0.0
	for i in range(members.size()):
		var base := members[i]
		var polygon := spill_contact_polygon(base,members[i-1] if i>0 else {})
		var first := i
		var mass := 0.0
		var center := Vector2.ZERO
		for j in range(first,members.size()):
			var m := float(members[j].mass)
			mass += m
			center += spill_local_offset(base,members[j])*m
		if mass<=0.0:
			return {"stable":false,"margin":-INF,"pressure":INF}
		center /= mass
		var clearance := spill_polygon_margin(polygon,center)
		margin = minf(margin,clearance)
		var area := spill_polygon_area(polygon)
		pressure = maxf(pressure,mass*SPILL_GRAVITY/maxf(area,.000001))
	return {"stable":margin>=SPILL_SUPPORT_MARGIN,"margin":margin,"pressure":pressure}

# Build a unique linear chain of neighboring supports; ambiguous contacts
# are rejected rather than assigning a box to two different stacks.
static func spill_chain(items: Array[Dictionary],item: Dictionary) -> Array[Dictionary]:
	var result: Array[Dictionary] = [item]
	while int(result[0].get("level",0))>0:
		var below := items.filter(func(other):return spill_supports(other,result[0]))
		if below.size()!=1:
			return []
		result.push_front(below[0])
	while int(result.back().get("level",0))<SPILL_MAX_LEVEL:
		var above := items.filter(func(other):return spill_supports(result.back(),other))
		if above.is_empty():
			break
		if above.size()!=1:
			return []
		result.append(above[0])
	return result

func _spill_has_upper(item: Dictionary) -> bool:
	for other in spilled_cargo:
		if spill_supports(item,other):
			return true
	return false

# Deliberate local placement of a loose box onto a settled, empty support.
func stack_spilled_cargo(id: int,base_id: int,actor: Vector3,offset: Vector2 = Vector2.ZERO,relative_yaw: float = 0.0) -> bool:
	if id==base_id or spill_flights.has(id) or spill_flights.has(base_id) or not offset.is_finite() or not is_finite(relative_yaw) or absf(offset.x)>SPILL_MAX_OFFSET.x or absf(offset.y)>SPILL_MAX_OFFSET.y:
		return false
	var item := _spill_item(id)
	var base := _spill_item(base_id)
	var body: AnimatableBody3D = spill_instances.get(id)
	var support: AnimatableBody3D = spill_instances.get(base_id)
	if item.is_empty() or base.is_empty() or not _near(body,actor) or not _near(support,actor):
		return false
	if int(item.get("level",0))!=0 or int(base.get("level",0))>=SPILL_MAX_LEVEL or _spill_has_upper(item) or _spill_has_upper(base):
		return false
	var candidate := item.duplicate()
	var world_offset := Vector3(offset.x,0,offset.y).rotated(Vector3.UP,float(base.yaw))
	candidate.x = float(base.x)+world_offset.x
	candidate.z = float(base.z)+world_offset.z
	candidate.yaw = wrapf(float(base.yaw)+relative_yaw,-PI,PI)
	candidate.level = int(base.get("level",0))+1
	var chain := spill_stack_members(base)
	if chain.is_empty() or chain.any(func(member):return spill_flights.has(int(member.slot))):
		return false
	var proposed: Array[Dictionary] = []
	for other in spilled_cargo:
		if int(other.slot)!=id:
			proposed.append(other)
	proposed.append(candidate)
	chain = spill_chain(proposed,candidate)
	if chain.is_empty() or not chain.any(func(member):return int(member.slot)==base_id) or not spill_stack_stability(chain).stable or not spill_stack_ground_aligned(chain) or not _spill_landing_clear(candidate,id,body.get_rid()):
		return false
	for member in proposed:
		if spill_chain(proposed,member).is_empty():
			return false
	item.merge(candidate,true)
	var owner: Node3D = chunks[cart_chunk(spill_position(item))]
	if body.get_parent()!=owner:
		body.reparent(owner,true)
	body.global_transform = Transform3D(Basis(Vector3.UP,float(item.yaw)),spill_position(item))
	_snap_spill_visual(id)
	return true

func spill_stack_members(item: Dictionary) -> Array[Dictionary]:
	return spill_chain(spilled_cargo,item)

func spill_stack_ground_aligned(members: Array[Dictionary]) -> bool:
	if members.is_empty():
		return false
	var height: float = layout.height_at(Vector2(float(members[0].x),float(members[0].z)))
	var key := cart_chunk(spill_position(members[0]))
	for item in members:
		if cart_chunk(spill_position(item))!=key or absf(layout.height_at(Vector2(float(item.x),float(item.z)))-height)>.002:
			return false
	return true

# Center of mass above the ground and ideal impulse needed to reach the
# tipping energy barrier. This is a conservative preview approximation.
static func spill_stack_properties(members: Array[Dictionary],direction: Vector3) -> Dictionary:
	var mass := 0.0
	var weighted := 0.0
	var horizontal := Vector2.ZERO
	for member in members:
		var m := float(member.mass)
		mass += m
		weighted += m*(SPILL_SIZE.y*.5+int(member.get("level",0))*SPILL_STACK_STEP)
		horizontal += spill_local_offset(members[0],member)*m
	if mass<=0.0:
		return {"mass":0.0,"height":0.0,"threshold":INF}
	var height := weighted/mass
	var local := direction.normalized().rotated(Vector3.UP,-float(members[0].yaw))
	var center := horizontal/mass
	var reach := maxf(0.0,absf(local.x)*SPILL_SIZE.x*.5+absf(local.z)*SPILL_SIZE.z*.5-center.dot(Vector2(local.x,local.z)))
	var barrier := sqrt(height*height+reach*reach)-height
	var stability := spill_stack_stability(members)
	return {"mass":mass,"height":height,"center":center,"threshold":mass*sqrt(2.0*SPILL_GRAVITY*barrier),"margin":stability.margin,"pressure":stability.pressure}

# Removing a support lowers every box above it by one level; no gaps
# are left in the persistent stack, even if the chunk unloads mid-fall.
func _release_spill_support(base: Dictionary,members: Array[Dictionary]) -> void:
	for item in members:
		var level := int(item.get("level",0))
		if level<=int(base.get("level",0)):
			continue
		var id := int(item.slot)
		var body: AnimatableBody3D = spill_instances.get(id)
		var origin := spill_position(item)
		if level==1:
			item.erase("level")
		else:
			item.level = level-1
		var landing := spill_position(item)
		if is_instance_valid(body):
			spill_flights[id] = {"origin":origin,"landing":landing,"yaw":float(item.yaw),"duration":sqrt(2.0*SPILL_STACK_STEP/SPILL_GRAVITY),"elapsed":0.0,"vertical_drop":true}

# Convert a subcritical energy fraction to a rocking angle. The energy
# barrier is the rise of the box center of mass above the pivot.
static func spill_rock_peak(distance: float,height: float,ratio: float) -> float:
	if not is_finite(distance) or not is_finite(height) or not is_finite(ratio) or distance<=0.0 or height<=0.0 or ratio<=0.0:
		return 0.0
	var critical := atan2(distance,height)
	var energy := (sqrt(distance*distance+height*height)-height)*pow(clampf(ratio,0.0,.98),2.0)
	var lo := 0.0
	var hi := critical
	for i in range(20):
		var mid := (lo+hi)*.5
		var rise := distance*sin(mid)+height*(cos(mid)-1.0)
		if rise<energy:
			lo = mid
		else:
			hi = mid
	return minf((lo+hi)*.5,.35)

# A sequence of same-edge rebounds with exponential loss per contact.
# Each pulse starts and ends flat; no negative tilt through the support.
static func spill_rock_angle(time: float,peak: float,period: float) -> float:
	if time<=0.0 or period<=0.0 or time>=period*3.0:
		return 0.0
	var cycle := floorf(time/period)
	var phase := fposmod(time,period)/period
	return peak*pow(.38,cycle)*sin(PI*phase)*sin(PI*phase)

func try_spill_stack_rock(id: int,direction: Vector3,impulse: float) -> bool:
	var item := _spill_item(id)
	var axis := direction.slide(Vector3.UP)
	if item.is_empty() or not axis.is_finite() or axis.length_squared()<.000001 or not is_finite(impulse) or impulse<=0.0:
		return false
	var members := spill_stack_members(item)
	if members.size()<2 or members.any(func(member):return spill_flights.has(int(member.slot))):
		return false
	var properties := spill_stack_properties(members,axis)
	var ratio := impulse/maxf(float(properties.threshold),.00001)
	if ratio<.15 or ratio>=1.0:
		return false
	var upper: Dictionary = members.back()
	var upper_id := int(upper.slot)
	var body: AnimatableBody3D = spill_instances.get(upper_id)
	if not is_instance_valid(body):
		return false
	var start := body.global_transform
	var lower: Dictionary = members[members.size()-2]
	var local_axis := start.basis.inverse()*axis.normalized()
	var edge := spill_tip_edge(spill_contact_polygon(upper,lower),Vector2.ZERO,Vector2(local_axis.x,local_axis.z))
	if edge.is_empty():
		return false
	var peak := spill_rock_peak(float(edge.distance),SPILL_SIZE.y*.5,ratio)
	if peak<.005:
		return false
	var period := clampf(2.0*PI*sqrt(SPILL_SIZE.y*.5/SPILL_GRAVITY),.25,.65)
	for fraction in [1.0,.65,.35]:
		var flight := {"rock":true,"tip_start":start,"tip_edge":edge,"peak":peak*float(fraction),"period":period,"duration":period*3.0,"elapsed":0.0,"landing":start.origin,"yaw":float(upper.yaw),"rock_axis":axis.normalized(),"rock_impulse":impulse*sqrt(float(fraction)),"rock_threshold":float(properties.threshold),"rock_pending":0.0}
		if _flight_path_clear(flight,body.get_rid()):
			spill_flights[upper_id] = flight
			return true
	return false

# Approximate phase-sensitive momentum coupling. Incoming impulses aligned
# with the direction of motion reinforce it, opposing impulses damp it.
static func spill_rock_coupling(elapsed: float,period: float,alignment: float) -> float:
	if not is_finite(elapsed) or not is_finite(period) or not is_finite(alignment) or period<=0.0:
		return 0.0
	return clampf(alignment,-1.0,1.0)*cos(PI*fposmod(elapsed,period)/period)

static func spill_rock_residual(impulse: float,completed_cycles: int) -> float:
	return maxf(0.0,impulse)*pow(sqrt(.38),maxi(0,completed_cycles))

# Approximate transmission through successive support interfaces. The
# first interface uses the existing two-box calibration; each additional
# interface attenuates momentum according to its relative contact area.
static func spill_stack_transmission(members: Array[Dictionary],hit_level: int) -> float:
	var transmission := 1.0
	for i in range(maxi(1,hit_level+2),members.size()):
		var area := spill_polygon_area(spill_contact_polygon(members[i],members[i-1]))
		transmission *= .85*sqrt(clampf(area/(SPILL_SIZE.x*SPILL_SIZE.z),0.0,1.0))
	return transmission

# Dissipate the threshold energy and part of the remaining energy before
# transferring to a smaller stack. This is an effective energy budget,
# not a rigid-body contact solver.
static func spill_cascade_residual(impulse: float,threshold: float,mass: float,next_mass: float) -> float:
	if not is_finite(impulse) or not is_finite(threshold) or not is_finite(mass) or not is_finite(next_mass) or mass<=0.0 or next_mass<=0.0 or impulse<=threshold or threshold<0.0:
		return 0.0
	return sqrt(maxf(0.0,(impulse*impulse-threshold*threshold)*next_mass/mass))*.72

func _dispatch_stack_impact(members: Array[Dictionary],axis: Vector3,impulse: float) -> bool:
	var top: Dictionary = members.back()
	var top_id := int(top.slot)
	var properties := spill_stack_properties(members,axis)
	if try_spill_stack_impact(top_id,axis,impulse):
		if members.size()>2:
			var ids: Array[int] = []
			for i in range(members.size()-1):
				ids.append(int(members[i].slot))
			var flight: Dictionary = spill_flights[top_id]
			var residual := spill_cascade_residual(impulse,float(properties.threshold),float(properties.mass),float(properties.mass)-float(top.mass))
			if residual>.00001:
				flight.cascade_ids = ids
				flight.cascade_axis = axis
				flight.cascade_impulse = residual
		return true
	return try_spill_stack_rock(top_id,axis,impulse)

func _continue_spill_cascade(flight: Dictionary) -> void:
	if not flight.has("cascade_ids"):
		return
	var ids: Array = flight.cascade_ids
	var top := _spill_item(int(ids.back()))
	if top.is_empty():
		return
	var members := spill_stack_members(top)
	if members.size()!=ids.size():
		return
	for i in range(ids.size()):
		if int(members[i].slot)!=int(ids[i]) or spill_flights.has(int(ids[i])) or not is_instance_valid(spill_instances.get(int(ids[i]))):
			return
	_dispatch_stack_impact(members,flight.cascade_axis,float(flight.cascade_impulse))

# Queue additional impulse while the box is tilted. Apply it at the next
# checked flat contact so a restart never snaps the collider to another pose.
func register_spill_stack_impact(id: int,direction: Vector3,impulse: float) -> bool:
	var item := _spill_item(id)
	var axis := direction.slide(Vector3.UP)
	if item.is_empty() or not axis.is_finite() or axis.length_squared()<.000001 or not is_finite(impulse) or impulse<=0.0:
		return false
	var members := spill_stack_members(item)
	if members.size()<2:
		return false
	impulse *= spill_stack_transmission(members,int(item.get("level",0)))
	var upper_id := int(members.back().slot)
	var flight: Dictionary = spill_flights.get(upper_id,{})
	if flight.get("rock",false) and not flight.get("rock_reverse",false):
		var original_axis: Vector3 = flight.rock_axis
		var alignment := original_axis.dot(axis.normalized())
		var coupling := spill_rock_coupling(float(flight.elapsed),float(flight.period),alignment)
		if absf(coupling)<.05:
			return false
		var cap := float(flight.rock_threshold)*3.0
		flight.rock_pending = clampf(float(flight.rock_pending)+impulse*coupling,-cap,cap)
		return true
	return _dispatch_stack_impact(members,axis.normalized(),impulse)

func _apply_queued_rock(id: int,flight: Dictionary,cycles: int) -> void:
	var axis: Vector3 = flight.rock_axis
	var effective := spill_rock_residual(float(flight.rock_impulse),cycles)+float(flight.rock_pending)
	spill_flights.erase(id)
	if absf(effective)<.00001:
		return
	register_spill_stack_impact(id,axis*signf(effective),absf(effective))

# Strong lateral impacts may dislodge the top box, but only along a
# completely checked path. Lower supports stay fixed.
func try_spill_stack_impact(id: int,direction: Vector3,impulse: float) -> bool:
	var item := _spill_item(id)
	var axis := direction.slide(Vector3.UP)
	if item.is_empty() or not axis.is_finite() or axis.length_squared()<.000001 or not is_finite(impulse):
		return false
	var members := spill_stack_members(item)
	if members.size()<2 or members.any(func(member):return spill_flights.has(int(member.slot))):
		return false
	var properties := spill_stack_properties(members,axis)
	if impulse<float(properties.threshold):
		return false
	var upper: Dictionary = members.back()
	var upper_id := int(upper.slot)
	var body: AnimatableBody3D = spill_instances.get(upper_id)
	if not is_instance_valid(body):
		return false
	var origin := body.global_position
	var start := body.global_transform
	var lower: Dictionary = members[members.size()-2]
	var local_axis := start.basis.inverse()*axis.normalized()
	var edge := spill_tip_edge(spill_contact_polygon(upper,lower),Vector2.ZERO,Vector2(local_axis.x,local_axis.z))
	for angle in [0.0,.6,-.6,1.2,-1.2]:
		for distance in [.48,.65,.82]:
			var candidate := upper.duplicate()
			candidate.erase("level")
			var point := origin+axis.normalized().rotated(Vector3.UP,angle)*float(distance)
			candidate.x = point.x
			candidate.z = point.z
			if not _spill_landing_clear(candidate,upper_id,body.get_rid()):
				continue
			var landing := spill_position(candidate)
			var flight := {}
			if not edge.is_empty():
				# Rotate about the actual support edge first, then continue with
				# a checked ballistic trajectory from the tilted transform.
				var critical := atan2(float(edge.distance),SPILL_SIZE.y*.5)
				for fraction in [1.0,.65,.35]:
					var tilt := minf(.45,critical*1.10)*float(fraction)
					var tipped := spill_tip_pose(start,edge,tilt)
					var arc := spill_flight(tipped.origin,landing,float(candidate.yaw),0.0,1.15)
					arc.flat_release = true
					arc.start_basis = tipped.basis
					var prelude := .16
					var planned := {"tip_start":start,"tip_edge":edge,"tip_angle":tilt,"tip_duration":prelude,"arc":arc,"duration":prelude+float(arc.duration),"elapsed":0.0,"landing":landing,"yaw":float(candidate.yaw)}
					if _flight_path_clear(planned,body.get_rid()):
						flight = planned
						break
			if flight.is_empty():
				# Preserve the previously checked lift-off when an overhang
				# makes the angular sweep unsafe.
				flight = spill_flight(origin,landing,float(candidate.yaw),0.0,1.15)
				flight.flat_release = true
				if not _flight_path_clear(flight,body.get_rid()):
					continue
			upper.erase("level")
			upper.merge(candidate,true)
			spill_flights[upper_id] = flight
			var owner: Node3D = chunks[cart_chunk(landing)]
			if body.get_parent()!=owner:
				body.reparent(owner,true)
			return true
	return false

func _spill_query(slot: String,pose: Transform3D,mask: int,margin: float,exclusions: Array[RID]) -> PhysicsShapeQueryParameters3D:
	var query: PhysicsShapeQueryParameters3D = spill_query_slots.get(slot)
	if query==null:
		query = PhysicsShapeQueryParameters3D.new()
		spill_query_slots[slot] = query
		spill_query_allocations += 1
	else:
		spill_query_reuses += 1
	# Reset every mutable field, especially motion after cast_motion.
	query.shape = spill_shape()
	query.transform = pose
	query.motion = Vector3.ZERO
	query.collision_mask = mask
	query.margin = margin
	query.exclude = exclusions
	query.collide_with_bodies = true
	query.collide_with_areas = false
	return query

func _spill_landing_clear(item: Dictionary,ignore_id: int = -1,exclude: RID = RID()) -> bool:
	if not spill_ground_valid(item,true):
		return false
	var position := spill_position(item)
	for existing in spilled_cargo:
		if int(existing.slot)!=ignore_id and spill_volume_overlap(existing,item):
			return false
	var exclusions := cart_terrain_exclusions(position)
	if exclude.is_valid():
		exclusions.append(exclude)
	var query := _spill_query("landing",Transform3D(Basis(Vector3.UP,float(item.yaw)),position),3,.012,exclusions)
	return get_world_3d().direct_space_state.intersect_shape(query,1).is_empty()

# A gravity-driven first arc, restitution bounce and decelerating slide.
# The horizontal launch speed is chosen to reach the checked resting pose.
static func spill_flight(origin: Vector3,landing: Vector3,yaw: float,spin: float,launch_y: float = .35) -> Dictionary:
	var height := maxf(0.0,origin.y-landing.y)
	var impact := sqrt(launch_y*launch_y+2.0*SPILL_GRAVITY*height)
	var air := (launch_y+impact)/SPILL_GRAVITY
	var rebound := impact*SPILL_RESTITUTION
	var bounce := 2.0*rebound/SPILL_GRAVITY
	return {"origin":origin,"landing":landing,"yaw":yaw,"spin":spin,"air":air,"bounce":bounce,"rebound":rebound,"duration":air+bounce+SPILL_SLIDE_TIME,"elapsed":0.0,"launch_y":launch_y}

static func spill_flight_pose(flight: Dictionary,time: float) -> Transform3D:
	var t := clampf(time,0.0,float(flight.duration))
	if flight.get("rock",false):
		return spill_tip_pose(flight.tip_start,flight.tip_edge,spill_rock_angle(t,float(flight.peak),float(flight.period)))
	if flight.has("tip_edge"):
		var duration: float = flight.tip_duration
		if t<duration:
			var angle := float(flight.tip_angle)*smoothstep(0.0,duration,t)
			return spill_tip_pose(flight.tip_start,flight.tip_edge,angle)
		return spill_flight_pose(flight.arc,t-duration)
	if flight.get("vertical_drop",false):
		var start: Vector3 = flight.origin
		var landing: Vector3 = flight.landing
		start.y = maxf(landing.y,start.y-.5*SPILL_GRAVITY*t*t)
		return Transform3D(Basis(Vector3.UP,float(flight.yaw)),start)
	if flight.get("ground_slide",false):
		var fraction := t/maxf(float(flight.duration),.001)
		var start: Vector3 = flight.origin
		var end: Vector3 = flight.landing
		var progress := 1.0-(1.0-fraction)*(1.0-fraction)
		var yaw := float(flight.yaw)+float(flight.get("spin",0.0))*(1.0-progress)
		return Transform3D(Basis(Vector3.UP,yaw),start.lerp(end,progress))
	var air: float = flight.air
	var bounce: float = flight.bounce
	var origin: Vector3 = flight.origin
	var landing: Vector3 = flight.landing
	var slide := clampf(t-air-bounce,0.0,SPILL_SLIDE_TIME)
	var progress := (minf(t,air+bounce)+slide-slide*slide/(2.0*SPILL_SLIDE_TIME))/(air+bounce+SPILL_SLIDE_TIME*.5)
	var point := origin.lerp(landing,clampf(progress,0.0,1.0))
	if t<air:
		point.y = origin.y+float(flight.get("launch_y",.35))*t-.5*SPILL_GRAVITY*t*t
	elif t<air+bounce:
		var after := t-air
		point.y = landing.y+float(flight.rebound)*after-.5*SPILL_GRAVITY*after*after
	else:
		point.y = landing.y
	var rotation := float(flight.yaw)+float(flight.spin)*(1.0-smoothstep(0.0,float(flight.duration),t))
	# Tilt during each airborne arc, returning to a flat face at contact.
	var tumble := sin(PI*t/maxf(air,.001)) if t<air else (.35*sin(PI*(t-air)/maxf(bounce,.001)) if t<air+bounce else 0.0)
	if flight.get("flat_release",false):
		tumble = 0.0
	var basis := Basis.from_euler(Vector3(.32*tumble,rotation,-signf(float(flight.spin))*.44*tumble))
	if flight.has("start_basis"):
		var start: Basis = flight.start_basis
		basis = start.slerp(basis,smoothstep(0.0,minf(.12,float(flight.duration)),t))
	var half := SPILL_SIZE*.5
	var extent := absf(basis.x.y)*half.x+absf(basis.y.y)*half.y+absf(basis.z.y)*half.z
	point.y = maxf(point.y,landing.y+extent-half.y)
	return Transform3D(basis,point)

func _spill_pose_loaded(pose: Transform3D) -> bool:
	var center_key := cart_chunk(pose.origin)
	if not chunks.has(center_key):
		return false
	# Fast conservative envelope: most cargo remains far from a chunk
	# seam. Only boundary cases require eight individual transforms.
	var half := SPILL_SIZE*.5
	var extent := pose.basis.x.abs()*half.x+pose.basis.y.abs()*half.y+pose.basis.z.abs()*half.z+Vector3.ONE*.001
	if cart_chunk(pose.origin-extent)==center_key and cart_chunk(pose.origin+extent)==center_key:
		return true
	for offset in SPILL_CORNERS:
		if not chunks.has(cart_chunk(pose*offset)):
			return false
	return true

func clear_spill_height_cache() -> void:
	spill_height_vertices.clear()
	spill_height_identity.clear()

func _spill_height_vertex(point: Vector2) -> float:
	if spill_height_vertices.has(point):
		spill_height_hits += 1
		return float(spill_height_vertices[point])
	spill_height_misses += 1
	var height: float = layout.height_at(point)
	if spill_height_vertices.size()>=SPILL_HEIGHT_CACHE_LIMIT:
		spill_height_vertices.clear()
	spill_height_vertices[point] = height
	return height

func spill_terrain_height(point: Vector2) -> float:
	var identity := [layout.get_instance_id(),int(layout.seed_value),int(layout.generation_version)]
	if spill_height_identity!=identity:
		clear_spill_height_cache()
		spill_height_identity = identity
	var base := (point/SPILL_HEIGHT_GRID).floor()*SPILL_HEIGHT_GRID
	var t := (point-base)/SPILL_HEIGHT_GRID
	var a := _spill_height_vertex(base)
	var b := _spill_height_vertex(base+Vector2(SPILL_HEIGHT_GRID,0))
	var c := _spill_height_vertex(base+Vector2(0,SPILL_HEIGHT_GRID))
	var d := _spill_height_vertex(base+Vector2.ONE*SPILL_HEIGHT_GRID)
	if t.x+t.y<=1.0:
		return a+(b-a)*t.x+(c-a)*t.y
	return d+(c-d)*(1.0-t.x)+(b-d)*(1.0-t.y)

func clear_spill_free_cache() -> void:
	spill_free_cells.clear()
	spill_free_identity.clear()

# Strictly conservative: reject certification for all building parcels,
# water (including bridges), cliffs and tree proximity. The exact original
# predicate decides each point in these uncertain cells.
func _spill_certify_free(cell: Rect2) -> bool:
	var guarded := cell.grow(.0001)
	if not layout.bounds.grow(-.5).encloses(guarded):
		return false
	for cliff in layout.cliffs:
		if guarded.intersects(cliff.grow(.35),true):
			return false
	for water in layout.water:
		if guarded.intersects(water.rect,true):
			return false
	var low: Vector2i = layout.chunk_key(guarded.position)
	var high: Vector2i = layout.chunk_key(guarded.end)
	for x in range(low.x-1,high.x+2):
		for z in range(low.y-1,high.y+2):
			var key := Vector2i(x,z)
			for building in layout.chunk_data(key).buildings:
				var center := Vector2(building.position.x,building.position.z)
				var parcel := Rect2(center-Vector2(building.size)*.5,building.size).grow(.5)
				if guarded.intersects(parcel,true):
					return false
			if x>=low.x and x<=high.x and z>=low.y and z<=high.y:
				for tree in layout.vegetation_data(key):
					if guarded.grow(.56).has_point(Vector2(tree.x,tree.z)):
						return false
	return true

func spill_layout_passable(point: Vector2) -> bool:
	var identity := [layout.get_instance_id(),int(layout.seed_value),int(layout.generation_version)]
	if spill_free_identity!=identity:
		clear_spill_free_cache()
		spill_free_identity = identity
	var key := Vector2i((point/SPILL_FREE_CELL).floor())
	if not spill_free_cells.has(key):
		if spill_free_cells.size()>=SPILL_FREE_LIMIT:
			spill_free_cells.clear()
		spill_free_builds += 1
		spill_free_cells[key] = _spill_certify_free(Rect2(Vector2(key)*SPILL_FREE_CELL,Vector2.ONE*SPILL_FREE_CELL))
	if bool(spill_free_cells[key]):
		spill_free_hits += 1
		return true
	spill_free_fallbacks += 1
	return layout.passable(point)

func reset_spill_profile() -> void:
	for key in spill_profile_usec:
		spill_profile_usec[key] = 0
		spill_profile_calls[key] = 0

func _spill_profile_record(key: String,started: int) -> void:
	spill_profile_usec[key] += Time.get_ticks_usec()-started
	spill_profile_calls[key] += 1

func _spill_terrain_clear(pose: Transform3D) -> bool:
	if not spill_profile_enabled:
		return _spill_terrain_check(pose)
	var started := Time.get_ticks_usec()
	var clear := _spill_terrain_check(pose)
	_spill_profile_record("terrain",started)
	return clear

func _spill_terrain_check(pose: Transform3D) -> bool:
	if not chunks.has(cart_chunk(pose.origin)):
		return false
	# A level box has four distinct XZ corners, rather than eight.
	# Passability is always evaluated at exact coordinates for this pose.
	# Exact vertical basis: top and bottom have identical XZ. Only
	# the bottom can penetrate the terrain; no temporary dictionary.
	if pose.basis.y.x==0.0 and pose.basis.y.z==0.0 and pose.basis.y.y>0.0:
		for i in [0,1,4,5]:
			var corner: Vector3 = pose*SPILL_CORNERS[i]
			var ground := Vector2(corner.x,corner.z)
			spill_terrain_samples += 1
			if not chunks.has(cart_chunk(corner)) or not spill_layout_passable(ground) or corner.y<spill_terrain_height(ground)-.025:
				return false
			spill_terrain_duplicates += 1
		return true
	var samples := {}
	for offset in SPILL_CORNERS:
		var corner: Vector3 = pose*offset
		var ground := Vector2(corner.x,corner.z)
		if not samples.has(ground):
			spill_terrain_samples += 1
			if not chunks.has(cart_chunk(corner)) or not spill_layout_passable(ground):
				return false
			samples[ground] = spill_terrain_height(ground)
		else:
			spill_terrain_duplicates += 1
		if corner.y<float(samples[ground])-.025:
			return false
	return true

func _spill_flight_clear(pose: Transform3D,previous: Transform3D,exclude: RID = RID(),plan_contacts: bool = false) -> bool:
	if not _spill_terrain_clear(pose):
		return false
	if not spill_profile_enabled:
		return _spill_physics_check(pose,previous,exclude,plan_contacts)
	var started := Time.get_ticks_usec()
	var clear := _spill_physics_check(pose,previous,exclude,plan_contacts)
	_spill_profile_record("physics",started)
	return clear

func _spill_physics_check(pose: Transform3D,previous: Transform3D,exclude: RID,plan_contacts: bool) -> bool:
	var point := pose.origin
	var exclusions := cart_terrain_exclusions(point)
	if exclude.is_valid():
		exclusions.append(exclude)
	if plan_contacts:
		# Planning may anticipate another cargo contact, but execution never
		# excludes other boxes from collision queries.
		for body in spill_instances.values():
			if is_instance_valid(body) and not exclusions.has(body.get_rid()):
				exclusions.append(body.get_rid())
	var query := _spill_query("flight",pose,3,.012,exclusions)
	var space := get_world_3d().direct_space_state
	spill_overlap_queries += 1
	if not space.intersect_shape(query,1).is_empty():
		return false
	query.transform = previous
	query.motion = point-previous.origin
	if query.motion.length_squared()>.00000001:
		spill_sweep_queries += 1
		var result := space.cast_motion(query)
		if result.size()!=2 or result[0]<.999:
			return false
	return true

func _flight_path_clear(flight: Dictionary,exclude: RID = RID(),plan_contacts: bool = false) -> bool:
	var steps := maxi(1,ceili(float(flight.duration)*60.0))
	var previous := spill_flight_pose(flight,0.0)
	for i in range(steps+1):
		var pose := spill_flight_pose(flight,float(flight.duration)*float(i)/steps)
		if not _spill_flight_clear(pose,previous,exclude,plan_contacts):
			return false
		previous = pose
	return true

func _plan_spill_flight(node: Node3D,item: Dictionary,local: Vector3) -> Dictionary:
	var landing := spill_position(item)
	var launch := local
	launch.x = signf(local.x)*maxf(1.53,absf(local.x)-.42)
	var origin := node.to_global(launch)
	origin.y = landing.y+.32
	# A small spin keeps the swept footprint bounded.
	var flight := spill_flight(origin,landing,float(item.yaw),signf(local.x)*.45)
	return flight if _flight_path_clear(flight) else {}

# One-dimensional normal impulse; tangential velocity is unchanged.
# The impulse calculation conserves momentum and dissipates kinetic energy.
static func spill_pair_impulse(speed_a: float,speed_b: float,mass_a: float,mass_b: float,restitution: float = SPILL_PAIR_RESTITUTION) -> Vector2:
	if not is_finite(speed_a) or not is_finite(speed_b) or not is_finite(mass_a) or not is_finite(mass_b) or mass_a<=0.0 or mass_b<=0.0 or speed_a<=speed_b:
		return Vector2(speed_a,speed_b)
	var impulse := (1.0+clampf(restitution,0.0,1.0))*(speed_a-speed_b)/(1.0/mass_a+1.0/mass_b)
	return Vector2(speed_a-impulse/mass_a,speed_b+impulse/mass_b)

static func spill_slide_distance(speed: float) -> float:
	return minf(.65,speed*speed/(2.0*SPILL_GROUND_FRICTION*SPILL_GRAVITY))

# Approximate yaw inertia of a uniform rectangular box.
static func spill_angular_impulse(mass: float,lever: Vector3,impulse: Vector3) -> float:
	if mass<=0.0 or not is_finite(mass) or not lever.is_finite() or not impulse.is_finite():
		return 0.0
	var inertia := mass*(SPILL_SIZE.x*SPILL_SIZE.x+SPILL_SIZE.z*SPILL_SIZE.z)/12.0
	return clampf(lever.cross(impulse).y/inertia,-8.0,8.0)

static func spill_velocity(flight: Dictionary) -> Vector3:
	if flight.is_empty():
		return Vector3.ZERO
	var t := float(flight.elapsed)
	var dt := minf(.001,maxf(0.0,float(flight.duration)-t))
	if dt<=0.0:
		return Vector3.ZERO
	return (spill_flight_pose(flight,t+dt).origin-spill_flight_pose(flight,t).origin)/dt

func _spill_item(id: int) -> Dictionary:
	for item in spilled_cargo:
		if int(item.slot)==id:
			return item
	return {}

func _spill_contact_id(body: AnimatableBody3D,pose: Transform3D) -> int:
	# Conservative bounding spheres: skip the narrow phase only when no
	# other loaded cargo collider can possibly touch this pose.
	var reach := SPILL_SIZE.length()+.06
	var nearby := false
	for other in spill_instances.values():
		if is_instance_valid(other) and other!=body and other.global_position.distance_squared_to(pose.origin)<=reach*reach:
			nearby = true
			break
	if not nearby:
		spill_contact_skips += 1
		return -1
	var query := _spill_query("contact",pose,1,.025,[body.get_rid()])
	var best := -1
	var distance := INF
	for hit in get_world_3d().direct_space_state.intersect_shape(query,16):
		for id in spill_instances:
			if spill_instances[id]==hit.get("collider"):
				var d: float = body.global_position.distance_squared_to(spill_instances[id].global_position)
				if d<distance or (is_equal_approx(d,distance) and int(id)<best):
					best = int(id)
					distance = d
	return best

# Transfer normal momentum to a resting or moving box near the ground.
# The struck box may slide only if the entire new path and destination are safe.
func _transfer_spill_impulse(id: int,body: AnimatableBody3D,flight: Dictionary,pose: Transform3D,dt: float) -> bool:
	var target_id := _spill_contact_id(body,pose)
	if target_id<0 or target_id in flight.get("hit_ids",[]):
		return false
	var source := _spill_item(id)
	var target := _spill_item(target_id)
	var other: AnimatableBody3D = spill_instances.get(target_id)
	if source.is_empty() or target.is_empty() or not is_instance_valid(other):
		return false
	if int(target.get("level",0))>0 or _spill_has_upper(target):
		var direction := (pose.origin-body.global_position).slide(Vector3.UP)
		var speed := direction.length()/maxf(dt,.0001)
		var members := spill_stack_members(target)
		if members.is_empty():
			return false
		var mass: float = spill_stack_properties(members,direction).mass
		var impulse := (1.0+SPILL_PAIR_RESTITUTION)*speed/(1.0/float(source.mass)+1.0/maxf(mass,.001))
		if register_spill_stack_impact(target_id,direction,impulse):
			flight.redirect_scale = .5
			var hits: Array = flight.get("hit_ids",[])
			for member in members:
				if not hits.has(int(member.slot)):
					hits.append(int(member.slot))
			flight.hit_ids = hits
			spill_transfers += 1
			return true
		return false
	# Use the dominant local face of the struck box to estimate contact normal.
	var offset := other.global_basis.inverse()*(body.global_position-other.global_position)
	var face := Vector3.RIGHT*signf(offset.x) if absf(offset.x)/SPILL_SIZE.x>absf(offset.z)/SPILL_SIZE.z else Vector3.BACK*signf(offset.z)
	var normal := (-(other.global_basis*face)).slide(Vector3.UP).normalized()
	var velocity := (pose.origin-body.global_position)/maxf(dt,.0001)
	var speed := velocity.dot(normal)
	var moving := spill_flights.has(target_id)
	var other_flight: Dictionary = spill_flights.get(target_id,{})
	var other_velocity := spill_velocity(other_flight).slide(Vector3.UP)
	if absf(other.global_position.y-spill_position(target).y)>.035 or speed-other_velocity.dot(normal)<=.05 or normal.length_squared()<.5:
		return false
	var response := spill_pair_impulse(speed,other_velocity.dot(normal),float(source.mass),float(target.mass))
	var target_velocity := other_velocity+normal*(response.y-other_velocity.dot(normal))
	var distance := spill_slide_distance(target_velocity.length())
	var lever := other.global_basis*Vector3(clampf(offset.x,-SPILL_SIZE.x*.5,SPILL_SIZE.x*.5),0,clampf(offset.z,-SPILL_SIZE.z*.5,SPILL_SIZE.z*.5))
	var angular := spill_angular_impulse(float(target.mass),lever,normal*float(target.mass)*(response.y-other_velocity.dot(normal)))
	if distance<.015:
		return false
	var origin := other.global_position
	for factor in [1.0,.75,.5,.25]:
		var travel := distance*float(factor)
		if travel<.015:
			continue
		var candidate := target.duplicate()
		var point := origin+target_velocity.normalized()*travel
		candidate.x = point.x
		candidate.z = point.z
		if not _spill_landing_clear(candidate,target_id,other.get_rid()):
			continue
		var landing := spill_position(candidate)
		var duration := maxf(.08,2.0*travel/target_velocity.length())
		var yaw := other.global_basis.get_euler().y
		candidate.yaw = wrapf(yaw+clampf(angular*duration*.5,-.65,.65),-PI,PI)
		if not _spill_landing_clear(candidate,target_id,other.get_rid()):
			continue
		var slide := {"origin":origin,"landing":landing,"yaw":float(candidate.yaw),"spin":angle_difference(float(candidate.yaw),yaw),"duration":duration,"elapsed":0.0,"ground_slide":true}
		if not _flight_path_clear(slide,other.get_rid(),true):
			continue
		target.x = candidate.x
		target.z = candidate.z
		target.yaw = candidate.yaw
		spill_flights[target_id] = slide
		_snap_spill_visual(target_id)
		var owner: Node3D = chunks[cart_chunk(landing)]
		if other.get_parent()!=owner:
			other.reparent(owner,true)
		var hits: Array = flight.get("hit_ids",[])
		hits.append(target_id)
		flight.hit_ids = hits
		# Limit the next deflection by the remaining incoming normal speed.
		flight.redirect_scale = clampf(absf(response.x)/maxf(absf(speed),.05),.15,1.0)
		spill_transfers += 1
		if moving:
			spill_moving_contacts += 1
		if absf(angular)>.05:
			spill_spin_transfers += 1
		return true
	return false

# On a newly occupied trajectory, try a short reflected or tangential arc.
# Commit the replacement resting pose only after checking the entire path.
func _redirect_spill(id: int,body: AnimatableBody3D,flight: Dictionary,blocked: Transform3D) -> bool:
	if int(flight.get("redirects",0))>=SPILL_REDIRECT_LIMIT:
		return false
	var origin := body.global_position
	var incoming := blocked.origin-origin
	var horizontal := Vector3(incoming.x,0,incoming.z)
	if horizontal.length_squared()<.00000001:
		var toward: Vector3 = flight.landing-origin
		horizontal = Vector3(toward.x,0,toward.z)
	if horizontal.length_squared()<.00000001:
		horizontal = body.global_basis.x
	horizontal = horizontal.normalized()
	var tangent := Vector3.UP.cross(horizontal)
	var item: Dictionary = {}
	for entry in spilled_cargo:
		if int(entry.slot)==id:
			item = entry
			break
	if item.is_empty():
		return false
	for direction in [-horizontal,tangent,-tangent]:
		for distance in [.22,.44,.66]:
			var candidate := item.duplicate()
			var point: Vector3 = origin+direction*float(distance)*float(flight.get("redirect_scale",1.0))
			candidate.x = point.x
			candidate.z = point.z
			if not _spill_landing_clear(candidate,id,body.get_rid()):
				continue
			var landing := spill_position(candidate)
			if landing.y>origin.y+.001:
				continue
			var spin := angle_difference(float(candidate.yaw),body.global_basis.get_euler().y)
			var replacement := spill_flight(origin,landing,float(candidate.yaw),spin)
			replacement.redirects = int(flight.get("redirects",0))+1
			replacement.start_basis = body.global_basis
			replacement.hit_ids = flight.get("hit_ids",[]).duplicate()
			if not _flight_path_clear(replacement,body.get_rid()):
				continue
			var new_start := spill_flight_pose(replacement,0.0)
			if not _spill_flight_clear(new_start,body.global_transform,body.get_rid()):
				continue
			item.x = candidate.x
			item.z = candidate.z
			spill_flights[id] = replacement
			_snap_spill_visual(id)
			var owner: Node3D = chunks[cart_chunk(landing)]
			if body.get_parent()!=owner:
				body.reparent(owner,true)
			spill_redirects += 1
			return true
	return false

# If a ground slide is blocked and cannot be redirected, keep the current
# checked resting pose instead of repeatedly replaying the same contact.
func _settle_blocked_slide(id: int,body: AnimatableBody3D,flight: Dictionary) -> bool:
	if not flight.get("ground_slide",false):
		return false
	var item := _spill_item(id)
	if item.is_empty():
		return false
	var candidate := item.duplicate()
	candidate.x = body.global_position.x
	candidate.z = body.global_position.z
	candidate.yaw = body.global_basis.get_euler().y
	if absf(body.global_position.y-spill_position(candidate).y)>.008 or not _spill_landing_clear(candidate,id,body.get_rid()):
		return false
	item.x = candidate.x
	item.z = candidate.z
	item.yaw = candidate.yaw
	var owner: Node3D = chunks[cart_chunk(spill_position(item))]
	if body.get_parent()!=owner:
		body.reparent(owner,true)
	body.global_transform = Transform3D(Basis(Vector3.UP,float(item.yaw)),spill_position(item))
	_snap_spill_visual(id)
	spill_flights.erase(id)
	return true

# Conservative XZ corridors cover the current center and remaining
# reservation. Vertical separation is intentionally ignored in broad phase.
func _spill_corridor(id: int) -> Rect2:
	var body: AnimatableBody3D = spill_instances[id]
	var point := Vector2(body.global_position.x,body.global_position.z)
	var bounds := Rect2(point,Vector2.ZERO)
	var padding := 1.0
	if spill_flights.has(id):
		var flight: Dictionary = spill_flights[id]
		var landing: Vector3 = flight.landing
		bounds = bounds.expand(Vector2(landing.x,landing.z))
		if not flight.get("ground_slide",false):
			padding += .5
	return bounds.grow(padding)

static func spill_index_cells(bounds: Rect2) -> Array[Vector2i]:
	var low := Vector2i((bounds.position/SPILL_INDEX_CELL).floor())
	var high := Vector2i((bounds.end/SPILL_INDEX_CELL).floor())
	var result: Array[Vector2i] = []
	if (high.x-low.x+1)*(high.y-low.y+1)>SPILL_INDEX_MAX_CELLS:
		return result
	for x in range(low.x,high.x+1):
		for z in range(low.y,high.y+1):
			result.append(Vector2i(x,z))
	return result

static func spill_make_index(corridors: Dictionary) -> Dictionary:
	var buckets := {}
	var overflow: Array[int] = []
	for id in corridors:
		var cells := spill_index_cells(corridors[id])
		if cells.is_empty():
			overflow.append(int(id))
		for cell in cells:
			if not buckets.has(cell):
				buckets[cell] = []
			buckets[cell].append(int(id))
	return {"buckets":buckets,"overflow":overflow,"corridors":corridors}

static func spill_index_neighbors(index: Dictionary,id: int,stats: Dictionary = {}) -> Array[int]:
	var bounds: Rect2 = index.corridors[id]
	var cells := spill_index_cells(bounds)
	var candidates := {}
	if cells.is_empty():
		for other in index.corridors:
			candidates[other] = true
	else:
		for other in index.overflow:
			candidates[other] = true
		for cell in cells:
			for other in index.buckets.get(cell,[]):
				candidates[other] = true
	candidates.erase(id)
	stats.tested = candidates.size()
	var result: Array[int] = []
	for other in candidates:
		if bounds.intersects(index.corridors[other],true):
			result.append(int(other))
	result.sort()
	return result

# Copy-on-write bucket updates preserve old snapshots and touch only cells
# belonging to changed, added or removed corridors.
static func spill_update_index(previous: Dictionary,corridors: Dictionary,stats: Dictionary = {}) -> Dictionary:
	if previous.is_empty():
		stats.dirty = corridors.size()
		return spill_make_index(corridors)
	var buckets: Dictionary = previous.buckets.duplicate()
	var overflow: Array = previous.overflow.duplicate()
	var dirty := {}
	for id in previous.corridors:
		if not corridors.has(id) or previous.corridors[id]!=corridors[id]:
			dirty[id] = true
	for id in corridors:
		if not previous.corridors.has(id) or previous.corridors[id]!=corridors[id]:
			dirty[id] = true
	for id in dirty:
		if previous.corridors.has(id):
			overflow.erase(id)
			for cell in spill_index_cells(previous.corridors[id]):
				var entries: Array = buckets.get(cell,[]).duplicate()
				entries.erase(id)
				if entries.is_empty():
					buckets.erase(cell)
				else:
					buckets[cell] = entries
		if corridors.has(id):
			var cells := spill_index_cells(corridors[id])
			if cells.is_empty():
				overflow.append(int(id))
			for cell in cells:
				var entries: Array = buckets.get(cell,[]).duplicate()
				entries.append(int(id))
				entries.sort()
				buckets[cell] = entries
	overflow.sort()
	stats.dirty = dirty.size()
	return {"buckets":buckets,"overflow":overflow,"corridors":corridors}

func _spill_spatial_index(context: Dictionary) -> Dictionary:
	if context.get("revision",-1)==spill_spatial_revision and context.has("index"):
		return context.index
	var corridors := {}
	var same_revision := spill_cached_revision==spill_spatial_revision
	for id in spill_instances:
		if not is_instance_valid(spill_instances[id]):
			continue
		var actual := _spill_corridor(int(id))
		if same_revision and not spill_cached_index.is_empty() and spill_cached_index.corridors.has(id):
			var old: Rect2 = spill_cached_index.corridors[id]
			if old.encloses(actual) and actual.grow(SPILL_CACHE_SHRINK).encloses(old):
				actual = old
		corridors[id] = actual
	if same_revision and not spill_cached_index.is_empty() and spill_cached_index.corridors==corridors:
		spill_index_reuses += 1
	else:
		var stats := {}
		spill_cached_index = spill_update_index(spill_cached_index,corridors,stats)
		spill_cached_revision = spill_spatial_revision
		spill_cached_graph = {}
		spill_index_builds += 1
		spill_index_dirty_entries += int(stats.dirty)
	context.revision = spill_spatial_revision
	context.index = spill_cached_index
	return spill_cached_index

# Deterministic connected components of conservative contact corridors.
# Explicit dependencies (e.g. an ongoing cascade) join otherwise distant
# members. Stationary members stay in the graph as solid obstacles.
static func spill_make_islands(index: Dictionary,active: Array,dependencies: Dictionary = {}) -> Dictionary:
	var ids: Array = index.corridors.keys()
	ids.sort()
	var links := {}
	var tested := {}
	for id in ids:
		var stats := {}
		links[id] = spill_index_neighbors(index,int(id),stats)
		tested[id] = int(stats.tested)
	for id in dependencies:
		if not links.has(id):
			continue
		for other in dependencies[id]:
			if links.has(other) and other!=id:
				if not links[id].has(other):
					links[id].append(int(other))
				if not links[other].has(id):
					links[other].append(int(id))
	var visited := {}
	var groups: Array[Dictionary] = []
	var membership := {}
	for root in ids:
		if visited.has(root):
			continue
		var queue: Array[int] = [int(root)]
		var members: Array[int] = []
		var moving: Array[int] = []
		visited[root] = true
		while not queue.is_empty():
			var id: int = queue.pop_front()
			members.append(id)
			if active.has(id):
				moving.append(id)
			for other in links[id]:
				if not visited.has(other):
					visited[other] = true
					queue.append(other)
		members.sort()
		moving.sort()
		var island := {"id":members[0],"members":members,"active":moving,"sleeping":moving.is_empty()}
		groups.append(island)
		for id in members:
			membership[id] = island
	return {"groups":groups,"membership":membership,"tested":tested}

func _spill_islands(context: Dictionary = {}) -> Dictionary:
	if not spill_profile_enabled:
		return _spill_islands_cached(context)
	var started := Time.get_ticks_usec()
	var graph := _spill_islands_cached(context)
	_spill_profile_record("islands",started)
	return graph

func _spill_islands_cached(context: Dictionary) -> Dictionary:
	var index := _spill_spatial_index(context)
	if context.has("islands") and context.get("island_revision",-1)==spill_spatial_revision:
		return context.islands
	var active: Array = []
	var dependencies := {}
	for id in spill_flights:
		if not index.corridors.has(id):
			continue
		active.append(id)
		var flight: Dictionary = spill_flights[id]
		if flight.has("cascade_ids"):
			dependencies[id] = flight.cascade_ids
	active.sort()
	if not spill_cached_graph.is_empty() and spill_cached_active==active and spill_cached_dependencies==dependencies:
		spill_island_reuses += 1
	else:
		spill_cached_graph = spill_make_islands(index,active,dependencies)
		spill_cached_active = active.duplicate()
		spill_cached_dependencies = dependencies.duplicate(true)
		spill_island_builds += 1
	context.islands = spill_cached_graph
	context.island_revision = spill_spatial_revision
	return spill_cached_graph

# Use the nearest of all survivor/NPC interests, not just the first focus.
# Only singleton islands can use the isolated coarse clock; any connected
# component retains the original synchronized fine contact order.
func _spill_lod_eligible(ids: Array,context: Dictionary = {}) -> bool:
	if not spill_lod_enabled or spill_lod_focuses.is_empty() or ids.is_empty():
		return false
	for id in ids:
		var radius := SPILL_LOD_NEAR if spill_lod_coarse or spill_lod_members.has(id) else SPILL_LOD_FAR
		var flight: Dictionary = spill_flights[id]
		if not flight.get("ground_slide",false) or absf(float(flight.get("spin",0)))>.000001 or flight.has("cascade_ids"):
			return false
		var body: AnimatableBody3D = spill_instances[id]
		var current := body.global_position
		var landing: Vector3 = flight.landing
		for at in spill_lod_focuses:
			if Vector2(at.x-current.x,at.z-current.z).length_squared()<radius*radius or Vector2(at.x-landing.x,at.z-landing.z).length_squared()<radius*radius:
				return false
		var islands := _spill_islands(context)
		var index: Dictionary = context.index
		var island: Dictionary = islands.membership[id]
		spill_index_possible_pairs += index.corridors.size()-1
		spill_index_candidates += int(islands.tested[id])
		if island.members.size()>1:
			return false
		var next := spill_flight_pose(flight,minf(float(flight.duration),float(flight.elapsed)+1.0/30.0))
		if current.distance_to(next.origin)>SPILL_LOD_MAX_TRAVEL or not next.basis.is_equal_approx(body.global_basis):
			return false
	return true

# The coarse path is still swept against live obstacles. Check the same
# intermediate terrain samples as the fine path before accepting a round.
# A rejected candidate falls back to the original 60 Hz contact logic.
func _spill_lod_round(ids: Array,dt: float) -> Dictionary:
	var poses := {}
	for id in ids:
		var body: AnimatableBody3D = spill_instances[id]
		var flight: Dictionary = spill_flights[id]
		var elapsed := float(flight.elapsed)
		var middle := spill_flight_pose(flight,minf(elapsed+dt*.5,float(flight.duration)))
		var end := spill_flight_pose(flight,minf(elapsed+dt,float(flight.duration)))
		if not _spill_pose_loaded(body.global_transform) or not _spill_terrain_clear(middle) or not _spill_flight_clear(end,body.global_transform,body.get_rid()):
			return {}
		poses[id] = end
	return poses

func step_spill_flights(delta: float) -> void:
	if not spill_auto_enabled or not is_finite(delta) or delta<=0.0 or spill_flights.is_empty() or spill_instances.is_empty():
		spill_auto_window = {}
		_step_spill_flights(delta)
		return
	var started := Time.get_ticks_usec()
	# Sample only uninterrupted, eligible singleton slides, on exactly
	# two 60 Hz callbacks. Do not replay physics or probe near actors.
	var probe := false
	var id := -1
	var flight: Dictionary = {}
	if spill_lod_enabled and spill_flights.size()==1 and is_equal_approx(delta,1.0/60.0) and spill_lod_pending.is_empty():
		id = int(spill_flights.keys()[0])
		if is_instance_valid(spill_instances.get(id)) and _spill_lod_eligible([id]):
			flight = spill_flights[id]
			probe = float(flight.duration)-float(flight.elapsed)>1.0/30.0
	if not probe:
		spill_auto_window = {}
	elif not spill_auto_window.is_empty() and (not is_same(spill_auto_window.flight,flight) or spill_auto_window.revision!=spill_spatial_revision):
		spill_auto_window = {}
	if probe and spill_auto_window.is_empty() and is_zero_approx(spill_time_debt):
		var learning := spill_auto_probe_windows==0
		var coarse := spill_auto_probe_coarse if learning else bool(spill_lod_single_calibration.get("prefer_coarse",false))
		spill_auto_window = {"flight":flight,"id":id,"revision":spill_spatial_revision,"elapsed":float(flight.elapsed),"coarse":coarse,"learning":learning,"ticks":0,"usec":0.0,"queries":spill_overlap_queries}
	_step_spill_flights(delta)
	var usec := float(Time.get_ticks_usec()-started)
	if not spill_auto_window.is_empty():
		spill_auto_window.ticks += 1
		spill_auto_window.usec += usec
		if spill_auto_window.ticks>=2:
			var window := spill_auto_window
			spill_auto_window = {}
			if spill_flights.has(id) and is_same(spill_flights[id],window.flight) and window.revision==spill_spatial_revision and is_zero_approx(spill_time_debt) and is_equal_approx(float(flight.elapsed)-float(window.elapsed),1.0/30.0) and spill_overlap_queries-int(window.queries)==(1 if window.coarse else 2):
				if window.learning:
					_spill_auto_accept_sample(bool(window.coarse),float(window.usec))
				else:
					spill_auto_probe_windows = maxi(0,spill_auto_probe_windows-1)
	spill_auto_record_cost(usec,spill_last_work)

func _step_spill_flights(delta: float) -> void:
	if not is_finite(delta) or delta<=0.0:
		return
	spill_last_work = 0
	if spill_flights.is_empty() or spill_instances.is_empty():
		spill_time_debt = 0.0
		spill_lod_coarse = false
		spill_lod_pending.clear()
		spill_lod_members.clear()
		return
	for id in spill_lod_pending.keys():
		if not spill_flights.has(id) or not is_instance_valid(spill_instances.get(id)) or not is_same(spill_lod_pending[id].flight,spill_flights[id]):
			spill_lod_pending.erase(id)
			spill_lod_members.erase(id)
	# Keep contact order and all resident objects synchronized. If a whole
	# round cannot fit, defer time rather than skipping selected boxes.
	var budget := clampi(spill_step_budget,8,48)
	if spill_auto_enabled:
		budget = mini(budget,clampi(spill_auto_budget,8,48))
	var remaining := minf(delta,.1)+spill_time_debt
	spill_time_debt = 0.0
	while remaining>.000001:
		var spatial_context := {}
		var islands := _spill_islands(spatial_context)
		var ids: Array = []
		for island in islands.groups:
			if island.sleeping:
				spill_island_sleep_skips += 1
				continue
			ids.append_array(island.active)
		if ids.is_empty():
			return
		if spill_last_work+ids.size()>budget:
			spill_time_debt = minf(remaining,SPILL_MAX_DEBT)
			spill_budget_deferrals += 1
			return
		var dt := minf(remaining,1.0/60.0)
		var eligible: Array = []
		var prefer_coarse := bool(spill_lod_single_calibration.get("prefer_coarse",true))
		if spill_auto_enabled and not spill_auto_window.is_empty() and ids.size()==1 and int(ids[0])==int(spill_auto_window.id):
			prefer_coarse = bool(spill_auto_window.coarse)
		if spill_lod_enabled and ids.size()==1 and not prefer_coarse:
			spill_lod_cost_fallbacks += 1
		elif spill_lod_enabled:
			for id in ids:
				if _spill_lod_eligible([id],spatial_context):
					eligible.append(id)
		# A mixed round may need two fine checks per body when a coarse
		# candidate is rejected. Reserve that extra work before proceeding.
		var mixed := (eligible.size()>0 and eligible.size()<ids.size() and budget>=16) or not spill_lod_pending.is_empty()
		if mixed:
			var extra := 0
			for id in ids:
				if spill_lod_pending.has(id):
					extra += 1
			if spill_last_work+ids.size()+extra>budget:
				# Flush at most the already deferred half-steps if a caller
				# lowered the budget below the mixed-round minimum.
				if spill_last_work==0:
					for id in ids:
						if spill_lod_pending.has(id):
							var owed: float = spill_lod_pending[id].time
							spill_lod_pending.erase(id)
							_step_spill_one(int(id),owed)
							_count_spill_work(1)
				spill_time_debt = minf(remaining,SPILL_MAX_DEBT)
				spill_budget_deferrals += 1
				return
			spill_lod_coarse = false
			spill_lod_mixed_steps += 1
			remaining -= dt
			spill_tick_steps += 1
			_sort_spill_ids(ids)
			for id in ids:
				if not spill_flights.has(id):
					continue
				var flight: Dictionary = spill_flights[id]
				var owed := 0.0
				if spill_lod_pending.has(id):
					if is_same(spill_lod_pending[id].flight,flight):
						owed = float(spill_lod_pending[id].time)
					spill_lod_pending.erase(id)
				# Recheck isolation after earlier fine bodies moved or
				# redirected; never use a stale coarse classification.
				if eligible.has(id) and _spill_lod_eligible([id],spatial_context):
					spill_lod_members[id] = true
					if owed<=.000001:
						spill_lod_pending[id] = {"time":dt,"flight":flight}
						continue
					if owed+dt>=1.0/30.0-.000001:
						var poses := _spill_lod_round([id],owed+dt)
						if poses.has(id):
							_step_spill_one(int(id),owed+dt,poses)
							_count_spill_work(1)
							spill_lod_coarse_steps += 1
							continue
						spill_lod_fallbacks += 1
				spill_lod_members.erase(id)
				if owed>.000001:
					_step_spill_one(int(id),owed)
					_count_spill_work(1)
				if spill_flights.has(id):
					_step_spill_one(int(id),dt)
					_count_spill_work(1)
			continue
		var coarse_poses := {}
		spill_lod_coarse = eligible.size()==ids.size()
		spill_lod_members.clear()
		# At normal 60 Hz callbacks, accumulate at most one coarse interval.
		# A nearby focus immediately releases the deferred time at fine steps.
		if spill_lod_coarse and remaining<1.0/30.0-.000001:
			spill_time_debt = remaining
			return
		if spill_lod_coarse:
			coarse_poses = _spill_lod_round(ids,minf(remaining,1.0/30.0))
			if not coarse_poses.is_empty():
				dt = minf(remaining,1.0/30.0)
				spill_lod_coarse_steps += 1
			else:
				spill_lod_coarse = false
				spill_lod_fallbacks += 1
		remaining -= dt
		_count_spill_work(ids.size())
		spill_tick_steps += 1
		_sort_spill_ids(ids)
		for id in ids:
			_step_spill_one(int(id),dt,coarse_poses)

func _count_spill_work(count: int) -> void:
	spill_last_work += count
	spill_body_steps += count
	spill_peak_work = maxi(spill_peak_work,spill_last_work)

func _sort_spill_ids(ids: Array) -> void:
	ids.sort_custom(func(a,b):
		var fa: Dictionary = spill_flights[a]
		var fb: Dictionary = spill_flights[b]
		if fa.get("vertical_drop",false) and fb.get("vertical_drop",false):
			var ya: float = fa.landing.y
			var yb: float = fb.landing.y
			if not is_equal_approx(ya,yb):
				return ya<yb
		elif fa.get("vertical_drop",false)!=fb.get("vertical_drop",false):
			return fa.get("vertical_drop",false)
		return int(a)<int(b))

func _step_spill_one(id: int,dt: float,coarse_poses: Dictionary = {}) -> void:
	if not spill_flights.has(id):
		return
	var body: AnimatableBody3D = spill_instances.get(id)
	if not is_instance_valid(body):
		return
	var flight: Dictionary = spill_flights[id]
	var reversing := bool(flight.get("rock_reverse",false))
	var next := maxf(0.0,float(flight.elapsed)-dt) if reversing else minf(float(flight.elapsed)+dt,float(flight.duration))
	var queued_contact := false
	var completed_cycles := 0
	if flight.get("rock",false) and not reversing and absf(float(flight.get("rock_pending",0.0)))>.00001:
		var period: float = flight.period
		completed_cycles = floori((float(flight.elapsed)+.000001)/period)+1
		var boundary := float(completed_cycles)*period
		if next>=boundary-.000001:
			next = boundary
			queued_contact = true
	var pose: Transform3D = coarse_poses[id] if coarse_poses.has(id) else spill_flight_pose(flight,next)
	if not coarse_poses.has(id) and (not _spill_pose_loaded(pose) or not _spill_pose_loaded(body.global_transform)):
		return
	if not coarse_poses.has(id) and not _spill_flight_clear(pose,body.global_transform,body.get_rid()):
		# A collision may change another box's trajectory as well.
		_snap_spill_visual(id)
		spill_spatial_revision += 1
		if flight.get("rock",false):
			flight.rock_reverse = true
			return
		var transferred := _transfer_spill_impulse(id,body,flight,pose,dt)
		var redirected := _redirect_spill(id,body,flight,pose)
		var settled := false
		if not redirected:
			settled = _settle_blocked_slide(id,body,flight)
		if spill_fx_enabled and (transferred or redirected or settled):
			var velocity := (pose.origin-body.global_position)/maxf(dt,.0001)
			_spill_obstacle_fx(id,body.global_position,velocity)
		return
	var previous_elapsed := float(flight.elapsed)
	var previous_pose := body.global_transform
	body.global_transform = pose
	flight.elapsed = next
	_record_spill_visual(id,flight,previous_elapsed,next,previous_pose,pose,dt)
	if spill_fx_enabled and not reversing:
		_spill_ground_fx(id,flight,previous_elapsed,next)
		_spill_slide_fx(id,flight,previous_elapsed,next)
	# A reversing or curved path may escape the cached envelope. Invalidate
	# before any later member can use the round's isolation classification.
	if not spill_cached_index.is_empty() and spill_cached_index.corridors.has(id) and not Rect2(spill_cached_index.corridors[id]).encloses(_spill_corridor(id)):
		spill_spatial_revision += 1
	if queued_contact:
		spill_spatial_revision += 1
		_apply_queued_rock(id,flight,completed_cycles)
		return
	if next>=float(flight.duration) or (reversing and next<=0.0):
		spill_flights.erase(id)
		spill_lod_pending.erase(id)
		spill_lod_members.erase(id)
		spill_spatial_revision += 1
		if not reversing and flight.has("cascade_ids"):
			_continue_spill_cascade(flight)

# Transfer only after a complete checked fall. A blocked landing leaves the
# relevant box in the basket; process upper layers before their supports.
func spill_cart_payload(node: Node3D) -> int:
	if not is_instance_valid(node) or absf(fall_angle)<PI*.5-.000001:
		return 0
	var dropped := 0
	for i in range(7,-1,-1):
		if float(cargo[i])<=0.0 or (i<4 and float(cargo[i+4])>0.0):
			continue
		var slot: Vector3 = CARGO_SLOTS[i]
		var id := i
		while spilled_cargo.any(func(item):return int(item.slot)==id):
			id = (id+1)%8
		for attempt in range(8):
			var local := Vector3(-signf(fall_angle)*(1.58+.39*float(i%2)+.42*floorf(float(attempt)/2.0)),0,slot.z*2.0+(.42 if i>=4 else 0.0)+.42*float(attempt%2))
			var point := node.to_global(local)
			var item := {"slot":id,"mass":float(cargo[i]),"x":point.x,"z":point.z,"yaw":float(cart_state.yaw)}
			if not _spill_landing_clear(item):
				continue
			var flight := _plan_spill_flight(node,item,local)
			if flight.is_empty():
				continue
			spilled_cargo.append(item)
			cargo[i] = 0.0
			if i<4:
				cargo_offsets[i] = Vector2.ZERO
				cargo_velocities[i] = Vector2.ZERO
			_spawn_spill(item)
			spill_flights[id] = flight
			spill_instances[id].global_transform = spill_flight_pose(flight,0.0)
			dropped += 1
			break
	_apply_cart(node)
	return dropped

func recover_spilled_cargo(id: int,actor: Vector3) -> bool:
	var cart: Node3D = preview_instances.get(CART_ID)
	var box: Node3D = spill_instances.get(id)
	if spill_flights.has(id) or fall_angle!=0.0 or fall_target!=0.0 or absf(cart_speed)>.05 or absf(lateral_speed)>.05 or not _near(cart,actor) or not _near(box,actor):
		return false
	for i in range(spilled_cargo.size()):
		var item := spilled_cargo[i]
		if int(item.slot)!=id:
			continue
		var members := spill_stack_members(item)
		if members.is_empty() or members.any(func(member):return spill_flights.has(int(member.slot))):
			return false
		# Middle removal is allowed only if the remaining chain stays stable
		# after lowering the upper levels without horizontal teleportation.
		var remaining: Array[Dictionary] = []
		for member in members:
			if int(member.slot)==id:
				continue
			var next := member.duplicate()
			if int(next.get("level",0))>int(item.get("level",0)):
				next.level = int(next.level)-1
			remaining.append(next)
		for j in range(1,remaining.size()):
			if not spill_supports(remaining[j-1],remaining[j]):
				return false
		if not remaining.is_empty() and not spill_stack_stability(remaining).stable:
			return false
		for next in remaining:
			for other in spilled_cargo:
				if not members.has(other) and spill_volume_overlap(next,other):
					return false
		var candidate := cargo.duplicate()
		for slot in range(8):
			if float(candidate[slot])>0.0 or (slot>=4 and float(candidate[slot-4])<=0.0):
				continue
			candidate[slot] = float(item.mass)
			if not cargo_valid(candidate):
				return false
			cargo = candidate
			spilled_cargo.remove_at(i)
			spill_instances.erase(id)
			spill_visual_segments.erase(id)
			box.free()
			_release_spill_support(item,members)
			_apply_cart(cart)
			return true
	return false

func push_preview_cart(id: String, actor: Vector3, distance: float, turn: float = 0.0) -> float:
	var entry := _entry(id)
	var node: Node3D = preview_instances.get(id)
	if fall_angle!=0.0 or fall_target!=0.0 or entry.get("asset_id")!="Carrinho" or not _near(node,actor) or not is_finite(distance) or not is_finite(turn):
		return 0.0
	var travel := clampf(distance,-.1,.1)
	return travel if _try_cart_motion(node,travel,clampf(turn,-.025,.025),0.0) else 0.0

func _try_cart_motion(node: Node3D,travel: float,turn: float,side_travel: float) -> bool:
	var yaw := wrapf(float(cart_state.yaw)+turn,-PI,PI)
	var forward := Vector3.BACK.rotated(Vector3.UP,yaw)
	var right := Vector3.RIGHT.rotated(Vector3.UP,yaw)
	var destination := node.global_position+forward*travel+right*side_travel
	destination.y = layout.height_at(Vector2(destination.x,destination.z))
	if absf(destination.y-node.global_position.y)>.02 or not cart_ground_valid(destination,yaw,true):
		return false
	var body := node.get_node("FixedCollision") as StaticBody3D
	body.collision_mask = 3
	# Check the small rotation and translation with the real collision shape.
	var shape := body.get_child(0) as CollisionShape3D
	var pose := Transform3D(Basis(Vector3.UP,yaw),destination)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape.shape
	query.transform = pose*body.transform*shape.transform
	query.transform.origin.y += .005
	query.collision_mask = 3
	var exclusions := cart_terrain_exclusions(destination)
	var query_exclusions := exclusions.duplicate()
	query_exclusions.append(body.get_rid())
	query.exclude = query_exclusions
	if not get_world_3d().direct_space_state.intersect_shape(query,1).is_empty():
		return false
	var motion_test := PhysicsTestMotionParameters3D.new()
	motion_test.from = Transform3D(Basis(Vector3.UP,yaw),node.global_position)*body.transform
	motion_test.motion = destination-node.global_position
	motion_test.margin = .001
	motion_test.exclude_bodies = exclusions
	if PhysicsServer3D.body_test_motion(body.get_rid(),motion_test):
		return false
	var yaw_delta := angle_difference(float(cart_state.yaw),yaw)
	var i := 0
	for side in ["L","R"]:
		for axle in ["Back","Front"]:
			var offset: Vector3 = WHEEL_OFFSETS[i]
			var longitudinal := travel-yaw_delta*offset.x
			var sideways := side_travel+yaw_delta*offset.z
			if absf(longitudinal)+absf(sideways)>.000001:
				var desired := atan2(sideways,longitudinal)
				# Casters swivel towards the local direction of travel.
				var current: float = cart_state.casters[i]
				# A wheel can roll backwards without spinning its fork 180 degrees.
				if absf(angle_difference(current,desired))>PI*.5:
					desired = wrapf(desired+PI,-PI,PI)
				var max_step := CASTER_RATE*maxf(Vector2(travel,side_travel).length()/Interactions.CART_SPEED,absf(yaw_delta)/Interactions.CART_TURN)
				cart_state.casters[i] = wrapf(current+clampf(angle_difference(current,desired),-max_step,max_step),-PI,PI)
			var caster: float = cart_state.casters[i]
			var rolling := longitudinal*cos(caster)+sideways*sin(caster)
			cart_state.wheels[i] = fposmod(float(cart_state.wheels[i])+rolling/Interactions.WHEEL_RADIUS,TAU)
			i += 1
	cart_state.position = destination
	cart_state.yaw = yaw
	cart_state.distance = fposmod(float(cart_state.distance)+travel,TAU*Interactions.WHEEL_RADIUS)
	var owner: Node3D = chunks[cart_chunk(destination)]
	if node.get_parent()!=owner:
		node.reparent(owner,true)
	_apply_cart(node)
	return true

func reset_cart_load() -> void:
	load_tilt = Vector2.ZERO
	load_velocity = Vector2.ZERO
	roughness = 0.0
	lateral_speed = 0.0
	cargo_velocities.fill(Vector2.ZERO)
	stability_margin = 1.0
	support_projection = Vector2.ZERO
	wheel_support = Vector4(.25,.25,.25,.25)
	rock_tilt = Vector2.ZERO
	tip_exposure = 0.0

# Analytic critically damped response; no overshoot for a step from rest.
# Pitch and roll represent bounded visual load transfer, not mass simulation.
func step_cart_load(acceleration: float, lateral: float, delta: float) -> void:
	var center: Vector3 = cargo_properties().center
	var target := Vector2(clampf(-acceleration*.018*center.y/EMPTY_COM.y,-LOAD_LIMIT,LOAD_LIMIT),clampf(lateral*.024*center.y/EMPTY_COM.y,-LOAD_LIMIT,LOAD_LIMIT))
	var error := load_tilt-target
	var decay := exp(-LOAD_FREQUENCY*delta)
	var combined := load_velocity+error*LOAD_FREQUENCY
	load_tilt = target+(error+combined*delta)*decay
	load_velocity = (load_velocity-combined*LOAD_FREQUENCY*delta)*decay

# Call once per physics tick; zero input allows the cart to coast.
# Substeps keep each movement within the collision-tested V14 limits.
func drive_cart(actor: Vector3, throttle: float, steer: float, delta: float, brake: bool = false) -> float:
	var node: Node3D = preview_instances.get(CART_ID)
	if fall_angle!=0.0 or fall_target!=0.0 or not is_instance_valid(node) or not is_finite(delta) or delta<=0.0 or not is_finite(throttle) or not is_finite(steer):
		return 0.0
	var remaining := minf(delta,.25)
	var traveled := 0.0
	cart_blocked = false
	while remaining>0.000001:
		var dt := minf(remaining,1.0/60.0)
		remaining -= dt
		var reachable := _near(node,actor)
		var input := clampf(throttle,-1.0,1.0) if reachable and not brake else 0.0
		var surface := cart_surface(node.global_position)
		var grade := cart_grade(node.global_position,float(cart_state.yaw))
		var previous_speed := cart_speed
		var traction := traction_profile(surface,cart_wetness(node.global_position))
		var properties := cargo_properties()
		var center: Vector3 = properties.center
		cart_speed = surface_speed(cart_speed,input,brake and reachable,traction.x,grade,dt,traction.z,properties.response)
		var turn := clampf(clampf(steer,-1.0,1.0)*Interactions.CART_TURN*dt*cart_speed/Interactions.CART_SPEED,-.025,.025) if reachable and not brake else 0.0
		var cross_grade := cart_grade(node.global_position,float(cart_state.yaw)+PI*.5)
		turn = stable_turn(center,cart_speed,turn,cross_grade,dt)
		turn *= 1.0-.5*clampf(rock_tilt.length()/ROCK_LIMIT,0.0,1.0)
		var previous_lateral := lateral_speed
		lateral_speed = lateral_step(lateral_speed,cart_speed,turn,cross_grade,traction.y,dt)
		var acceleration := Vector2(cart_speed*turn/dt+(lateral_speed-previous_lateral)/dt,(cart_speed-previous_speed)/dt)
		var amplitude := surface.y*clampf(Vector2(cart_speed,lateral_speed).length()/Interactions.CART_SPEED,0.0,1.0)
		roughness = lerpf(roughness,amplitude,1.0-exp(-18.0*dt))
		if absf(cart_speed)<.00001 and absf(lateral_speed)<.00001:
			step_cargo_motion(acceleration,grade,cross_grade,dt)
			step_cart_support(acceleration,grade,cross_grade,dt)
			stability_margin = tip_margin(cargo_properties().center,acceleration.y,acceleration.x,grade,cross_grade)
			step_cart_load(acceleration.y,acceleration.x,dt)
			_apply_cart(node)
			if evaluate_auto_tip(node,acceleration,grade,cross_grade,dt):
				break
			continue
		var travel := cart_speed*dt
		# One combined collision sweep prevents lateral slip through obstacles.
		if not _try_cart_motion(node,travel,turn,lateral_speed*dt):
			cart_speed = 0.0
			lateral_speed = 0.0
			cart_blocked = true
			roughness = 0.0
			var impact := -Vector2(previous_lateral,previous_speed)/dt
			step_cargo_motion(impact,grade,cross_grade,dt)
			step_cart_support(impact,grade,cross_grade,dt)
			stability_margin = tip_margin(cargo_properties().center,impact.y,impact.x,grade,cross_grade)
			step_cart_load(impact.y,impact.x,dt)
			_apply_cart(node)
			evaluate_auto_tip(node,impact,grade,cross_grade,dt,previous_lateral)
			break
		step_cargo_motion(acceleration,grade,cross_grade,dt)
		step_cart_support(acceleration,grade,cross_grade,dt)
		stability_margin = tip_margin(cargo_properties().center,acceleration.y,acceleration.x,grade,cross_grade)
		step_cart_load(acceleration.y,acceleration.x,dt)
		_apply_cart(node)
		traveled += travel
		if evaluate_auto_tip(node,acceleration,grade,cross_grade,dt):
			break
	return traveled

# Energy is a bounded visual proxy, not a new physical impulse.
static func spill_fx_profile(energy: float,surface: Vector2,wet: float,ground: bool = true) -> Dictionary:
	var strength := clampf(sqrt(maxf(energy,0.0)/20.0),0.0,1.0)
	var porous := smoothstep(.0008,.007,surface.y)
	var moisture := clampf(wet,0.0,1.0)
	var dust := roundi(22.0*strength*lerpf(.25,1.0,porous)*(1.0-moisture)*float(ground))
	var chips := roundi(5.0*strength*lerpf(.4,1.0,porous)) if ground else roundi(3.0*strength)
	# Wetness is a surface moisture proxy, not a measured puddle depth.
	var splash := roundi(14.0*strength*smoothstep(.25,1.0,moisture)*float(ground))
	splash = mini(splash,SPILL_FX_MAX_PARTICLES-dust-chips)
	return {"dust":dust,"chips":chips,"splash":splash,"strength":strength,"wetness":moisture,"color":Color("#99958b").lerp(Color("#a18a6a"),porous).darkened(moisture*.35)}

func _spill_obstacle_fx(id: int,at: Vector3,velocity: Vector3) -> void:
	var item := _spill_item(id)
	if item.is_empty():
		return
	var floor_y: float = layout.height_at(Vector2(at.x,at.z))
	var ground := at.y-floor_y<.20
	var point := at if not ground else Vector3(at.x,floor_y+.035,at.z)
	_emit_spill_fx(point,-velocity,.5*float(item.mass)*velocity.length_squared(),ground)

func _spill_ground_fx(id: int,flight: Dictionary,previous: float,next: float) -> void:
	if flight.get("rock",false) or flight.get("ground_slide",false):
		return
	var offset := 0.0
	var arc := flight
	if flight.has("tip_edge"):
		offset = float(flight.tip_duration)
		arc = flight.arc
	var contact_times: Array[float] = []
	if arc.get("vertical_drop",false):
		contact_times.append(float(arc.duration)+offset)
	elif arc.has("air"):
		contact_times.append(float(arc.air)+offset)
		if float(arc.bounce)>.001:
			contact_times.append(float(arc.air)+float(arc.bounce)+offset)
	for time in contact_times:
		if previous>=time or next<time:
			continue
		var item := _spill_item(id)
		if item.is_empty():
			continue
		var speed := SPILL_GRAVITY*float(arc.duration) if arc.get("vertical_drop",false) else absf(SPILL_GRAVITY*float(arc.air)-float(arc.get("launch_y",.35)))
		if contact_times.size()>1 and time==contact_times[1]:
			speed = float(arc.rebound)
		var at := spill_flight_pose(flight,time).origin
		var floor_y: float = layout.height_at(Vector2(at.x,at.z))
		var ground := at.y-floor_y<.20
		var point := Vector3(at.x,floor_y+.035,at.z) if ground else at-Vector3.UP*SPILL_SIZE.y*.5
		_emit_spill_fx(point,Vector3.UP,.5*float(item.mass)*speed*speed,ground)

# Distance-based puffs only on accepted straight ground slides. No
# particles are produced by predictive trajectory checks or idle frames.
func _spill_slide_fx(id: int,flight: Dictionary,previous: float,next: float) -> void:
	if not flight.get("ground_slide",false):
		return
	var origin: Vector3 = flight.origin
	var a := spill_flight_pose(flight,previous).origin
	var b := spill_flight_pose(flight,next).origin
	var start_distance := Vector2(a.x-origin.x,a.z-origin.z).length()
	var end_distance := Vector2(b.x-origin.x,b.z-origin.z).length()
	var first := floori((start_distance+.00001)/SPILL_FX_TRAIL_SPACING)+1
	var last := floori((end_distance+.00001)/SPILL_FX_TRAIL_SPACING)
	if last<first or end_distance-start_distance<.00001:
		return
	var item := _spill_item(id)
	if item.is_empty():
		return
	# Reserve two burst slots for stronger impacts. At most one puff per
	# confirmed substep, even during a large movement.
	if spill_fx_bursts.size()>=SPILL_FX_MAX_BURSTS-2:
		return
	var fraction := clampf((last*SPILL_FX_TRAIL_SPACING-start_distance)/(end_distance-start_distance),0.0,1.0)
	var point := a.lerp(b,fraction)
	# Emit at the trailing contact edge rather than inside the cargo.
	var travel := (b-a).slide(Vector3.UP).normalized()
	var basis := spill_flight_pose(flight,next).basis
	var half_extent := absf(travel.dot(basis.x))*SPILL_SIZE.x*.5+absf(travel.dot(basis.z))*SPILL_SIZE.z*.5
	point -= travel*(half_extent+.025)
	if not chunks.has(cart_chunk(point)) or not layout.passable(Vector2(point.x,point.z)):
		return
	var floor_y: float = layout.height_at(Vector2(point.x,point.z))
	if point.y-floor_y>.20:
		return
	point.y = floor_y+.025
	var energy := clampf(float(item.mass)*SPILL_GRAVITY*SPILL_FX_TRAIL_SPACING*SPILL_GROUND_FRICTION,.3,3.0)
	if _emit_spill_fx(point,a-b,energy,true,true):
		spill_fx_trails += 1

func _spill_fx_mesh(kind: String) -> Mesh:
	if kind=="dust":
		if spill_fx_dust_mesh==null:
			spill_fx_dust_mesh = QuadMesh.new()
			spill_fx_dust_mesh.size = Vector2(.11,.11)
			var gradient := Gradient.new()
			gradient.offsets = PackedFloat32Array([0.0,.3,.7,1.0])
			gradient.colors = PackedColorArray([Color(1,1,1,.8),Color(1,1,1,.58),Color(1,1,1,.12),Color(1,1,1,0)])
			var texture := GradientTexture2D.new()
			texture.gradient = gradient
			texture.width = 64
			texture.height = 64
			texture.fill = GradientTexture2D.FILL_RADIAL
			texture.fill_from = Vector2(.5,.5)
			texture.fill_to = Vector2(1,.5)
			var mat := StandardMaterial3D.new()
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.albedo_texture = texture
			mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mat.vertex_color_use_as_albedo = true
			mat.disable_receive_shadows = true
			spill_fx_dust_mesh.material = mat
		return spill_fx_dust_mesh
	if kind=="splash":
		if spill_fx_water_mesh==null:
			spill_fx_water_mesh = SphereMesh.new()
			spill_fx_water_mesh.radius = .007
			spill_fx_water_mesh.height = .026
			spill_fx_water_mesh.radial_segments = 6
			spill_fx_water_mesh.rings = 3
			var mat := StandardMaterial3D.new()
			mat.vertex_color_use_as_albedo = true
			mat.roughness = .12
			mat.metallic = 0.0
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.albedo_color = Color(1,1,1,.78)
			mat.clearcoat_enabled = true
			mat.clearcoat = .6
			spill_fx_water_mesh.material = mat
		return spill_fx_water_mesh
	if spill_fx_chip_mesh==null:
		spill_fx_chip_mesh = BoxMesh.new()
		spill_fx_chip_mesh.size = Vector3(.018,.012,.024)
		var mat := StandardMaterial3D.new()
		mat.vertex_color_use_as_albedo = true
		mat.roughness = 1.0
		spill_fx_chip_mesh.material = mat
	return spill_fx_chip_mesh

func _spill_fx_emitter(count: int,kind: String,profile: Dictionary,direction: Vector3) -> CPUParticles3D:
	var dust := kind=="dust"
	var splash := kind=="splash"
	var emitter := CPUParticles3D.new()
	emitter.name = "Dust" if dust else ("Splash" if splash else "Chips")
	emitter.emitting = false
	emitter.one_shot = true
	emitter.amount = count
	emitter.lifetime = .68 if dust else (.24 if splash else .27)
	emitter.explosiveness = 1.0
	emitter.local_coords = false
	emitter.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	emitter.emission_box_extents = Vector3(.025,.004,.025) if profile.get("trail",false) else Vector3(.13,.008,.16)
	emitter.mesh = _spill_fx_mesh(kind)
	emitter.direction = (Vector3.UP+direction.normalized()*.5).normalized()
	emitter.spread = 75.0 if dust else (65.0 if splash else 50.0)
	emitter.gravity = Vector3(0,-.18 if dust else -9.81,0)
	emitter.initial_velocity_min = .08 if dust else .35
	emitter.initial_velocity_max = lerpf(.20,.65,float(profile.strength)) if dust else lerpf(.65,1.35 if not splash else 1.6,float(profile.strength))
	emitter.damping_min = .12 if dust else .0
	emitter.damping_max = .36 if dust else .12
	emitter.scale_amount_min = .5
	emitter.scale_amount_max = 1.5
	emitter.angular_velocity_min = -150.0 if not dust else -30.0
	emitter.angular_velocity_max = 150.0 if not dust else 30.0
	emitter.color = Color(1,1,1,1)
	var color: Color = profile.color
	if dust:
		var ramp := Gradient.new()
		ramp.offsets = PackedFloat32Array([0.0,.15,.65,1.0])
		ramp.colors = PackedColorArray([Color(color,.0),Color(color,.60),Color(color,.24),Color(color,0.0)])
		emitter.color_ramp = ramp
		var scale := Curve.new()
		scale.add_point(Vector2(0,.4))
		scale.add_point(Vector2(1,1.9))
		emitter.scale_amount_curve = scale
	elif splash:
		emitter.color = Color("#b8c4c8").lerp(color,.25)
		emitter.scale_amount_max = 1.1
		emitter.particle_flag_align_y = true
		emitter.angular_velocity_min = 0.0
		emitter.angular_velocity_max = 0.0
		emitter.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	else:
		emitter.color = color.darkened(.22)
	return emitter

func _emit_spill_fx(point: Vector3,direction: Vector3,energy: float,ground: bool = true,trail: bool = false) -> bool:
	if not spill_fx_enabled or not point.is_finite() or not direction.is_finite() or not is_finite(energy) or energy<.1 or layout==null:
		return false
	var owner: Node3D = chunks.get(cart_chunk(point))
	if not is_instance_valid(owner):
		return false
	_prune_spill_fx()
	if spill_fx_bursts.size()>=SPILL_FX_MAX_BURSTS:
		spill_fx_dropped += 1
		return false
	var profile := spill_fx_profile(energy,cart_surface(point),cart_wetness(point),ground)
	profile.trail = trail
	if trail:
		profile.dust = mini(int(profile.dust),4)
		profile.splash = mini(int(profile.splash),3)
		profile.chips = 0
	if int(profile.dust)+int(profile.chips)+int(profile.splash)==0:
		return false
	var burst := Node3D.new()
	burst.name = "CargoImpactFX"
	owner.add_child(burst)
	burst.global_position = point
	for kind in ["dust","chips","splash"]:
		var count := int(profile[kind])
		if count<=0:
			continue
		var emitter := _spill_fx_emitter(count,kind,profile,direction)
		burst.add_child(emitter)
		emitter.emitting = true
	spill_fx_bursts.append({"node":burst,"remaining":SPILL_FX_LIFETIME,"profile":profile,"trail":trail})
	spill_fx_events += 1
	if ground:
		_emit_spill_mark(point,direction,energy,trail)
	set_process(true)
	return true

func spill_water_depth(point: Vector3) -> float:
	if spill_water_depth_source.is_valid():
		var value: Variant = spill_water_depth_source.call(point)
		if (value is float or value is int) and is_finite(float(value)):
			return clampf(float(value),0.0,2.0)
	return 0.0

func _spill_mark_texture(ring: bool) -> GradientTexture2D:
	var cached := spill_fx_ring_texture if ring else spill_fx_mark_texture
	if cached!=null:
		return cached
	var gradient := Gradient.new()
	if ring:
		# A weaker trailing crest and a sharper leading crest, each
		# separated by transparent troughs.
		gradient.offsets = PackedFloat32Array([0.0,.34,.43,.51,.61,.69,.77,.85,.94,1.0])
		gradient.colors = PackedColorArray([Color(1,1,1,0),Color(1,1,1,0),Color(1,1,1,.36),Color(1,1,1,.06),Color(1,1,1,0),Color(1,1,1,.12),Color(1,1,1,.85),Color(1,1,1,.27),Color(1,1,1,0),Color(1,1,1,0)])
	else:
		gradient.offsets = PackedFloat32Array([0.0,.35,.7,1.0])
		gradient.colors = PackedColorArray([Color(1,1,1,.8),Color(1,1,1,.7),Color(1,1,1,.22),Color(1,1,1,0)])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.width = 64
	texture.height = 64
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(.5,.5)
	texture.fill_to = Vector2(1,.5)
	if ring:
		spill_fx_ring_texture = texture
	else:
		spill_fx_mark_texture = texture
	return texture

# Shallow-water wave speed approximation, bounded for cosmetic use.
static func spill_ripple_profile(depth: float,strength: float) -> Dictionary:
	var h := clampf(depth,.005,.2)
	return {"speed":clampf(sqrt(SPILL_GRAVITY*h),.18,.9),"lifetime":lerpf(.40,.82,smoothstep(.005,.12,h)),"radius":lerpf(.055,.115,clampf(strength,0.0,1.0))}

# Conservative circular clipping: stop expansion at the first sampled
# dry bank, different water level or unloaded chunk. No physics queries.
# This deliberately truncates the entire circle, not just a wet sector.
func spill_ripple_limit(center: Vector3,surface_y: float,maximum: float) -> float:
	var safe := 0.0
	maximum = clampf(maximum,0.0,SPILL_RIPPLE_MAX_RADIUS)
	var count := ceili(maximum/SPILL_RIPPLE_BANK_STEP)
	for step in range(1,count+1):
		var radius := minf(float(step)*SPILL_RIPPLE_BANK_STEP,maximum)
		for ray in range(SPILL_RIPPLE_BANK_RAYS):
			var angle := TAU*float(ray)/float(SPILL_RIPPLE_BANK_RAYS)
			var p := Vector2(center.x,center.z)+Vector2(cos(angle),sin(angle))*radius
			if not chunks.has(cart_chunk(Vector3(p.x,center.y,p.y))):
				return safe
			var floor_y := spill_terrain_height(p)
			var depth := spill_water_depth(Vector3(p.x,floor_y,p.y))
			spill_ripple_bank_samples += 1
			if depth<.005 or absf(floor_y+depth-surface_y)>.025:
				return safe
		safe = radius
	return safe

# Sample each direction independently, including sector midpoints.
# Stop a ray at its first dry sample, even if water resumes behind it.
func spill_ripple_sectors(center: Vector3,surface_y: float,maximum: float) -> PackedFloat32Array:
	maximum = clampf(maximum,0.0,SPILL_RIPPLE_MAX_RADIUS)
	var rays := PackedFloat32Array()
	for ray in range(SPILL_RIPPLE_SECTORS*2):
		var angle := TAU*float(ray)/float(SPILL_RIPPLE_SECTORS*2)
		var axis := Vector2(cos(angle),sin(angle))
		var safe := 0.0
		for step in range(1,ceili(maximum/SPILL_RIPPLE_BANK_STEP)+1):
			var radius := minf(float(step)*SPILL_RIPPLE_BANK_STEP,maximum)
			var p := Vector2(center.x,center.z)+axis*radius
			if not chunks.has(cart_chunk(Vector3(p.x,center.y,p.y))):
				break
			var floor_y := spill_terrain_height(p)
			var depth := spill_water_depth(Vector3(p.x,floor_y,p.y))
			spill_ripple_bank_samples += 1
			if depth<.005 or absf(floor_y+depth-surface_y)>.025:
				break
			safe = radius
		rays.append(safe)
	var sectors := PackedFloat32Array()
	for i in range(SPILL_RIPPLE_SECTORS):
		sectors.append(minf(rays[i*2],minf(rays[i*2+1],rays[(i*2+2)%rays.size()])))
	return sectors

# Fixed conservative sector geometry; the crests travel through it
# instead of shrinking or stretching to fit every shoreline.
# Neighbor caps allow the shader to absorb the wave before a sector
# discontinuity. Keep the conservative triangle geometry unchanged.
static func spill_ripple_sector_mesh(sectors: PackedFloat32Array) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	for i in range(sectors.size()):
		var cap := float(sectors[i])
		if cap<SPILL_RIPPLE_BANK_STEP:
			continue
		var a := TAU*float(i)/float(sectors.size())
		var b := TAU*float(i+1)/float(sectors.size())
		vertices.append_array(PackedVector3Array([Vector3.ZERO,Vector3(cos(a),0,sin(a))*cap,Vector3(cos(b),0,sin(b))*cap]))
		var previous := minf(cap,sectors[posmod(i-1,sectors.size())])
		var following := minf(cap,sectors[(i+1)%sectors.size()])
		for vertex in range(3):
			normals.append(Vector3.UP)
			uv.append(Vector2(following,float(i)))
			uv2.append(Vector2(cap,previous))
	var mesh := ArrayMesh.new()
	if not vertices.is_empty():
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uv
		arrays[Mesh.ARRAY_TEX_UV2] = uv2
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	return mesh

func _spill_ripple_material(tint: Color,radius: float) -> ShaderMaterial:
	if spill_ripple_shader==null:
		spill_ripple_shader = Shader.new()
		spill_ripple_shader.code = """
shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_burley, specular_schlick_ggx;
uniform vec4 tint : source_color = vec4(0.4,0.47,0.49,0.4);
uniform float wave_radius = 0.1;
varying vec2 local_xz;
varying vec4 bank;
void vertex() {
	local_xz = VERTEX.xz;
	bank = vec4(UV2.x,UV2.y,UV.x,UV.y);
}
void fragment() {
	float r = length(local_xz);
	float angle = atan(local_xz.y, local_xz.x);
	float sector_angle = 6.28318530718 / 16.0;
	float middle = (bank.w+0.5)*sector_angle;
	float offset = atan(sin(angle-middle),cos(angle-middle));
	float fraction = clamp(offset/sector_angle+0.5,0.0,1.0);
	float shore = bank.x;
	shore = mix(bank.y,shore,smoothstep(0.0,0.32,fraction));
	shore = mix(shore,bank.z,smoothstep(0.68,1.0,fraction));
	// Account for the chord of the triangle rather than its vertex radius.
	float chord = bank.x*cos(sector_angle*0.5)/max(cos(offset),0.01);
	shore = min(shore,chord);
	float edge = smoothstep(0.0,0.045,shore-r);
	float irregular = sin(angle*5.0 + wave_radius*13.0)*0.003 + sin(angle*9.0-wave_radius*7.0)*0.0015;
	float lead_distance = (r-wave_radius-irregular)/0.012;
	float trail_distance = (r-wave_radius+0.045-irregular)/0.018;
	float leading = exp(-lead_distance*lead_distance);
	float trailing = exp(-trail_distance*trail_distance)*0.38;
	float variation = 0.78+0.22*sin(angle*3.0+wave_radius*10.0);
	// Analytic slope of the two crests, expressed as a view-space normal.
	// No emissive white ring: scene lights determine the specular glint.
	float slope = (-2.0*lead_distance*leading*0.26-2.0*trail_distance*trailing*0.18)*edge;
	vec2 radial = local_xz/max(r,0.0001);
	vec3 wave_normal = normalize(vec3(-radial.x*slope,1.0,-radial.y*slope));
	NORMAL = normalize((VIEW_MATRIX*vec4(wave_normal,0.0)).xyz);
	ALBEDO = tint.rgb;
	ROUGHNESS = 0.18;
	METALLIC = 0.0;
	SPECULAR = 0.5;
	float fresnel = pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),3.0);
	ALPHA = tint.a * max(leading,trailing) * edge * variation * mix(0.65,1.0,fresnel);
}
"""
	var mat := ShaderMaterial.new()
	mat.shader = spill_ripple_shader
	mat.render_priority = 2
	mat.set_shader_parameter("tint",tint)
	mat.set_shader_parameter("wave_radius",radius)
	return mat

func _emit_spill_mark(point: Vector3,direction: Vector3,energy: float,trail: bool) -> void:
	if spill_fx_marks.size()>=SPILL_FX_MAX_MARKS:
		return
	var owner: Node3D = chunks.get(cart_chunk(point))
	if not is_instance_valid(owner):
		return
	var p := Vector2(point.x,point.z)
	var height: float = layout.height_at(p)
	var depth := spill_water_depth(Vector3(point.x,height,point.z))
	var ring := depth>=.005
	var strength := clampf(sqrt(maxf(energy,0.0)/20.0),.15,1.0)
	var wave := spill_ripple_profile(depth,strength) if ring else {}
	var bank_limit := 0.0
	var sectors := PackedFloat32Array()
	if ring:
		var maximum := minf(SPILL_RIPPLE_MAX_RADIUS,float(wave.radius)+float(wave.speed)*float(wave.lifetime))
		sectors = spill_ripple_sectors(Vector3(point.x,height,point.z),height+depth,maximum)
		for cap in sectors:
			bank_limit = maxf(bank_limit,cap)
		if bank_limit<SPILL_RIPPLE_BANK_STEP:
			return
	# A tiny sloped patch follows the terrain normal. Skip dry marks
	# on steep or obstructed surfaces instead of floating through walls.
	var normal := Vector3(float(layout.height_at(p-Vector2(.08,0)))-float(layout.height_at(p+Vector2(.08,0))),.16,float(layout.height_at(p-Vector2(0,.08)))-float(layout.height_at(p+Vector2(0,.08)))).normalized()
	if not ring and (normal.y<.92 or not layout.passable(p)):
		return
	var mark := MeshInstance3D.new()
	mark.name = "CargoRipple" if ring else "CargoContactMark"
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE
	mark.mesh = plane
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_texture = _spill_mark_texture(ring)
	var tint := Color("#778d91") if ring else Color("#493e31").lerp(Color("#302a23"),cart_wetness(point))
	tint.a = (.56 if ring else .24)*strength
	mat.albedo_color = tint
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	if ring:
		mark.mesh = spill_ripple_sector_mesh(sectors)
		mark.material_override = _spill_ripple_material(tint,float(wave.radius))
	else:
		mark.material_override = mat
	owner.add_child(mark)
	mark.global_position = Vector3(point.x,height+depth+.004 if ring else height+.006,point.z)
	var forward := direction.slide(normal).normalized()
	if forward.length_squared()<.5:
		forward = Vector3.FORWARD.slide(normal).normalized()
	if not ring:
		mark.global_basis = Basis(forward.cross(normal).normalized(),normal,-forward)
	var size := 2.0*minf(float(wave.radius),bank_limit) if ring else lerpf(.11,.24,strength)
	var width := size*.55 if trail and not ring else size
	if not ring:
		mark.scale = Vector3(width,1,size)
	var lifetime := float(wave.lifetime) if ring else .80
	spill_fx_marks.append({"node":mark,"ring":ring,"age":0.0,"lifetime":lifetime,"size":size,"width":width,"tint":tint,"bank_limit":bank_limit,"sectors":sectors,"radius":float(wave.get("radius",0.0)),"speed":float(wave.get("speed",0.0)),"surface_y":height+depth,"ground_y":height})
	if ring:
		spill_fx_ripples += 1

func _prune_spill_fx() -> void:
	for i in range(spill_fx_bursts.size()-1,-1,-1):
		if not is_instance_valid(spill_fx_bursts[i].node):
			spill_fx_bursts.remove_at(i)
	for i in range(spill_fx_marks.size()-1,-1,-1):
		if not is_instance_valid(spill_fx_marks[i].node):
			spill_fx_marks.remove_at(i)

func clear_spill_fx() -> void:
	for burst in spill_fx_bursts:
		if is_instance_valid(burst.node):
			burst.node.free()
	spill_fx_bursts.clear()
	for mark in spill_fx_marks:
		if is_instance_valid(mark.node):
			mark.node.free()
	spill_fx_marks.clear()
	if spill_visual_segments.is_empty():
		set_process(false)

# Recheck active footprints with a shared, rotating sample budget.
# Only contract existing geometry; stable water never rebuilds a mesh.
func _step_spill_ripple_banks() -> void:
	var count := spill_fx_marks.size()
	if count == 0:
		spill_ripple_recheck_cursor = 0
		return
	var budget := SPILL_RIPPLE_RECHECK_BUDGET
	var start := posmod(spill_ripple_recheck_cursor,count)
	var visited := 0
	while visited < count and budget > 0:
		var mark: Dictionary = spill_fx_marks[(start+visited)%count]
		visited += 1
		if not mark.ring or not is_instance_valid(mark.node):
			continue
		var node: MeshInstance3D = mark.node
		var center := node.global_position
		var surface_y := float(mark.surface_y)
		var job: RippleRecheck = mark.get("bank_recheck")
		if job == null:
			job = RippleRecheck.new()
			mark.bank_recheck = job
		var previous: PackedFloat32Array = mark.sectors
		if job.complete:
			job.begin(previous,Vector2(center.x,center.z),SPILL_RIPPLE_BANK_STEP)
		var wet := func(p: Vector2) -> bool:
			if not chunks.has(cart_chunk(Vector3(p.x,center.y,p.y))):
				return false
			var floor_y := spill_terrain_height(p)
			var depth := spill_water_depth(Vector3(p.x,floor_y,p.y))
			return depth >= .005 and absf(floor_y+depth-surface_y) <= .025
		var used := job.advance(wet,mini(budget,SPILL_RIPPLE_RECHECK_SLICE))
		budget -= used
		spill_ripple_recheck_samples += used
		if job.caps != previous:
			mark.sectors = job.caps.duplicate()
			var maximum := 0.0
			for cap in job.caps:
				maximum = maxf(maximum,cap)
			mark.bank_limit = maximum
			if maximum < SPILL_RIPPLE_BANK_STEP:
				node.free()
			else:
				node.mesh = spill_ripple_sector_mesh(job.caps)
				spill_ripple_recheck_rebuilds += 1
	spill_ripple_recheck_cursor = (start+maxi(visited,1))%count
	_prune_spill_fx()

func step_spill_fx(delta: float) -> void:
	if not spill_fx_enabled:
		clear_spill_fx()
		return
	if not is_finite(delta) or delta<0.0:
		return
	_prune_spill_fx()
	for i in range(spill_fx_bursts.size()-1,-1,-1):
		var burst: Dictionary = spill_fx_bursts[i]
		burst.remaining = float(burst.remaining)-delta
		if float(burst.remaining)<=0.0:
			burst.node.free()
			spill_fx_bursts.remove_at(i)
	for i in range(spill_fx_marks.size()-1,-1,-1):
		var mark: Dictionary = spill_fx_marks[i]
		mark.age = float(mark.age)+delta
		if float(mark.age)>=float(mark.lifetime):
			mark.node.free()
			spill_fx_marks.remove_at(i)
			continue
		var phase := float(mark.age)/float(mark.lifetime)
		var node: MeshInstance3D = mark.node
		if mark.ring:
			var center := node.global_position
			var depth := spill_water_depth(Vector3(center.x,float(mark.ground_y),center.z))
			if depth<.005 or absf(float(mark.ground_y)+depth-float(mark.surface_y))>.025:
				node.free()
				spill_fx_marks.remove_at(i)
				continue
		var tint: Color = mark.tint
		tint.a *= 1.0-smoothstep(.15,1.0,phase) if mark.ring else (1.0-phase)*(1.0-phase)
		if mark.ring:
			var material := node.material_override as ShaderMaterial
			material.set_shader_parameter("tint",tint)
			material.set_shader_parameter("wave_radius",float(mark.radius)+float(mark.speed)*float(mark.age))
		else:
			node.material_override.albedo_color = tint
	if delta > 0.0:
		_step_spill_ripple_banks()
	if spill_fx_bursts.is_empty() and spill_fx_marks.is_empty() and spill_visual_segments.is_empty():
		set_process(false)

func _snap_spill_visual(id: int) -> void:
	spill_visual_segments.erase(id)
	var body: AnimatableBody3D = spill_instances.get(id)
	if is_instance_valid(body):
		var mesh := body.get_node_or_null("CargoVisual") as MeshInstance3D
		if mesh!=null:
			mesh.transform = Transform3D.IDENTITY

func clear_spill_visuals() -> void:
	for id in spill_visual_segments.keys():
		_snap_spill_visual(int(id))
	spill_visual_segments.clear()
	set_process(not spill_fx_bursts.is_empty() or not spill_fx_marks.is_empty())

static func spill_visual_pose_equal(a: Transform3D,b: Transform3D) -> bool:
	return a.origin.distance_squared_to(b.origin)<=.0000000001 and a.basis.is_equal_approx(b.basis)

func _record_spill_visual(id: int,flight: Dictionary,from_time: float,to_time: float,from_pose: Transform3D,to_pose: Transform3D,dt: float) -> void:
	if not spill_visual_enabled or spill_visual_pose_equal(from_pose,to_pose) or dt<=0.0:
		_snap_spill_visual(id)
		return
	var body: AnimatableBody3D = spill_instances.get(id)
	if not is_instance_valid(body):
		return
	var mesh := body.get_node_or_null("CargoVisual") as MeshInstance3D
	if mesh==null:
		return
	# A new physics segment must begin at its checked origin, not at an
	# obsolete pose from another trajectory or a different chunk instance.
	if not spill_visual_pose_equal(spill_flight_pose(flight,from_time),from_pose):
		_snap_spill_visual(id)
		return
	# Carry the displayed time across adjacent approved segments of the
	# same trajectory. This avoids snapping to the last collider pose
	# when a new physics sample arrives before the old animation finishes.
	var visual_from := from_time
	var duration := minf(dt,SPILL_VISUAL_MAX_INTERVAL)
	var previous: Dictionary = spill_visual_segments.get(id,{})
	if not previous.is_empty() and is_instance_valid(previous.body) and previous.body==body and is_same(previous.flight,flight) and is_equal_approx(float(previous.to),from_time) and spill_visual_pose_equal(previous.target,from_pose):
		var old_direction := signf(float(previous.to)-float(previous.from))
		var direction := signf(to_time-from_time)
		if direction!=0.0 and direction==old_direction:
			var alpha := clampf(float(previous.elapsed)/float(previous.duration),0.0,1.0)
			var cursor := lerpf(float(previous.from),float(previous.to),alpha)
			# Never exceed one coarse interval of visual delay. If physics
			# catches up in a burst, discard only the oldest excess history.
			visual_from = maxf(cursor,to_time-SPILL_VISUAL_MAX_INTERVAL) if direction>0.0 else minf(cursor,to_time+SPILL_VISUAL_MAX_INTERVAL)
			if not is_equal_approx(visual_from,cursor):
				spill_visual_trims += 1
			else:
				spill_visual_carries += 1
			duration = minf(SPILL_VISUAL_MAX_INTERVAL,maxf(duration,absf(to_time-visual_from)))
	spill_visual_segments[id] = {"body":body,"flight":flight,"from":visual_from,"to":to_time,"target":to_pose,"duration":duration,"elapsed":0.0}
	mesh.global_transform = spill_flight_pose(flight,visual_from)
	set_process(true)

func step_spill_visuals(delta: float) -> void:
	if not spill_visual_enabled:
		clear_spill_visuals()
		return
	if not is_finite(delta) or delta<0.0:
		return
	for id in spill_visual_segments.keys():
		var segment: Dictionary = spill_visual_segments[id]
		var body: AnimatableBody3D = spill_instances.get(id)
		if not is_instance_valid(body) or not is_instance_valid(segment.body) or body!=segment.body:
			spill_visual_segments.erase(id)
			continue
		if not spill_visual_pose_equal(body.global_transform,segment.target) or (spill_flights.has(id) and not is_same(spill_flights[id],segment.flight)):
			_snap_spill_visual(int(id))
			continue
		var mesh := body.get_node_or_null("CargoVisual") as MeshInstance3D
		if mesh==null:
			spill_visual_segments.erase(id)
			continue
		segment.elapsed = minf(float(segment.elapsed)+delta,float(segment.duration))
		var alpha := float(segment.elapsed)/float(segment.duration)
		if alpha>=1.0:
			_snap_spill_visual(int(id))
			continue
		# Evaluate the actual arc/rock/slide, including rotation, at a
		# time strictly between the two accepted physics samples.
		mesh.global_transform = spill_flight_pose(segment.flight,lerpf(float(segment.from),float(segment.to),alpha))
		spill_visual_updates += 1
	if spill_visual_segments.is_empty() and spill_fx_bursts.is_empty() and spill_fx_marks.is_empty():
		set_process(false)

func _process(delta: float) -> void:
	step_spill_visuals(delta)
	step_spill_fx(delta)

func _physics_process(delta: float) -> void:
	step_containers(delta)
	step_fall(delta)
	step_spill_flights(delta)

func _exit_tree() -> void:
	super._exit_tree()
	if is_instance_valid(templates):
		templates.free()
