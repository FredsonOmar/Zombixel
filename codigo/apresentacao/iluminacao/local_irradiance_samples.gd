extends Node3D
## Experimental diffuse virtual lights sampled at explicit static surfaces.
## One incident ray per sample per update; native shadows on the outgoing light.
## Markers point their local -Z into the room. Caller provides collidable occluders.
@export_range(0.0, 1.0, 0.01) var bounce_gain: float = 0.12
@export_range(0.5, 8.0, 0.1) var bounce_range: float = 3.0
@export_flags_3d_physics var occluder_mask: int = 1
@export_flags_3d_render var receiver_mask: int = 1
const MAX_SAMPLES := 4
var _source: WeakRef
var _samples: Array[Dictionary] = []
var _clock := 0.0
const MAX_ENERGY_FRACTION := 0.25

func bind_source(source: SpotLight3D) -> void:
	_source = weakref(source) if is_instance_valid(source) else null

func add_sample(marker: Node3D, albedo: Color, area: float = 1.0) -> bool:
	if not is_inside_tree() or not is_instance_valid(marker) or not marker.is_inside_tree() or marker.get_world_3d() != get_world_3d():
		return false
	for sample in _samples:
		if sample.marker.get_ref() == marker:
			return false
	if _samples.size() >= MAX_SAMPLES or not is_finite(area):
		return false
	var lamp := SpotLight3D.new()
	lamp.name = "DiffuseBounce"
	lamp.spot_angle = 75.0
	lamp.spot_angle_attenuation = 0.8
	lamp.spot_attenuation = 2.0
	lamp.spot_range = bounce_range
	lamp.light_specular = 0.0
	lamp.light_indirect_energy = 0.0
	lamp.light_volumetric_fog_energy = 0.0
	lamp.light_bake_mode = Light3D.BAKE_DISABLED
	lamp.light_cull_mask = receiver_mask
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.025
	lamp.shadow_normal_bias = 0.15
	lamp.light_energy = 0.0
	lamp.hide()
	add_child(lamp)
	_samples.append({"marker":weakref(marker),"albedo":albedo.srgb_to_linear().clamp(),"area":clampf(area,0.0,2.0),"lamp":lamp,"target":0.0})
	return true

func _physics_process(delta: float) -> void:
	_clock += delta
	if _clock >= 0.1:
		_clock = fposmod(_clock,0.1)
		sample_incident()
	for sample in _samples:
		var lamp: SpotLight3D = sample.lamp
		lamp.light_energy = lerpf(lamp.light_energy,float(sample.target),1.0-exp(-delta*12.0))
		lamp.visible = lamp.light_energy > 0.0005

func sample_incident() -> void:
	var source: SpotLight3D = _source.get_ref() as SpotLight3D if _source != null else null
	for i in range(_samples.size()-1,-1,-1):
		var sample := _samples[i]
		var marker: Node3D = sample.marker.get_ref() as Node3D
		if not is_instance_valid(marker) or not marker.is_inside_tree():
			sample.lamp.hide()
			sample.lamp.queue_free()
			_samples.remove_at(i)
			continue
		var lamp: SpotLight3D = sample.lamp
		var normal := -marker.global_basis.z.normalized()
		var pos := marker.global_position + normal*0.08
		lamp.global_transform = Transform3D(marker.global_basis.orthonormalized(),pos)
		sample.target = 0.0
		if not is_instance_valid(source) or not source.is_inside_tree() or source.get_world_3d()!=get_world_3d() or not source.is_visible_in_tree() or source.light_energy<=0.0:
			continue
		var ray := source.global_position-pos
		var distance := ray.length()
		if distance < 0.05 or distance >= source.spot_range:
			continue
		var direction := ray/distance
		var incidence := maxf(0.0,normal.dot(direction))
		var cone := source.global_basis.z.normalized().dot(direction)
		var edge := cos(deg_to_rad(source.spot_angle))
		if incidence <= 0.0 or cone <= edge:
			continue
		var query := PhysicsRayQueryParameters3D.create(source.global_position,pos,occluder_mask)
		query.hit_from_inside = true
		if not get_world_3d().direct_space_state.intersect_ray(query).is_empty():
			continue
		var color: Color = sample.albedo * source.light_color.srgb_to_linear()
		var peak := maxf(color.r,maxf(color.g,color.b))
		if peak <= 0.0001:
			continue
		lamp.light_color = (color/peak).linear_to_srgb()
		var angular := smoothstep(edge,1.0,cone)
		var range_weight := 1.0-smoothstep(source.spot_range*0.65,source.spot_range,distance)
		sample.target = minf(source.light_energy*MAX_ENERGY_FRACTION,source.light_energy*bounce_gain*float(sample.area)*peak*incidence*angular*range_weight/maxf(1.0,distance*distance))

	# Bound aggregate energy even when many surfaces are registered.
	if is_instance_valid(source):
		var total := 0.0
		for sample in _samples:
			total += float(sample.target)
		var budget := maxf(0.0,source.light_energy)*MAX_ENERGY_FRACTION
		if total > budget and total > 0.0:
			for sample in _samples:
				sample.target = float(sample.target)*budget/total

func clear_samples() -> void:
	for sample in _samples:
		sample.lamp.free()
	_samples.clear()
