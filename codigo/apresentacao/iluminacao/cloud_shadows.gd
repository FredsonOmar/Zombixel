extends RefCounted
## Invisible, world-anchored alpha-cutout caster. Uses native directional shadows.
## No material edits to receivers; no time-dependent random samples.
const CLOUD_LAYER := 1 << 19
var _mesh: MeshInstance3D
var _material: ShaderMaterial
var _moon_mask: int = -1
var _last_parameters: Array = []

func sync(owner: Node3D, sun: DirectionalLight3D, moon: DirectionalLight3D, profile: Resource, minute: float, cloudiness: float = 0.5, motion_clock: float = -1.0) -> void:
	var enabled: bool = profile.cloud_shadows_enabled and RenderingServer.get_current_rendering_method() == "forward_plus" and DisplayServer.get_name() != "headless"
	if not enabled:
		if is_instance_valid(_mesh): _mesh.visible = false
		_last_parameters.clear()
		if _moon_mask >= 0 and is_instance_valid(moon):
			moon.shadow_caster_mask = _moon_mask
			_moon_mask = -1
		return
	if not is_instance_valid(owner) or not is_instance_valid(sun) or not is_instance_valid(moon):
		return
	if not is_instance_valid(_mesh):
		_mesh = MeshInstance3D.new()
		_mesh.name = "CloudShadowCaster"
		var plane := PlaneMesh.new()
		plane.size = Vector2(96.0,96.0)
		_mesh.mesh = plane
		_mesh.layers = CLOUD_LAYER
		_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		_mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		_material = ShaderMaterial.new()
		_material.shader = preload("res://codigo/apresentacao/iluminacao/cloud_shadow.gdshader")
		_material.set_shader_parameter("cloud_density", preload("res://codigo/apresentacao/iluminacao/cloud_density.png"))
		_mesh.material_override = _material
		owner.add_child(_mesh)
	if _moon_mask < 0:
		_moon_mask = moon.shadow_caster_mask
		moon.shadow_caster_mask &= ~CLOUD_LAYER
	var direction := sun.global_basis.z.normalized()
	var camera := owner.get_viewport().get_camera_3d()
	_mesh.visible = sun.visible and direction.y > 0.18 and is_instance_valid(camera)
	if not _mesh.visible:
		return
	# Shift caster over the camera's ground footprint towards the sun.
	var focus := camera.global_position - camera.global_basis.z * 20.0
	var height: float = profile.cloud_shadow_height
	var projected := focus + direction * ((height - focus.y) / direction.y)
	var center := Vector3(snappedf(projected.x, 8.0), height, snappedf(projected.z, 8.0))
	if _mesh.global_position != center:
		_mesh.global_position = center
	var motion: float = motion_clock if motion_clock >= 0.0 else minute
	var offset: Vector2 = Vector2(17.0, -11.0) + profile.cloud_shadow_velocity * motion
	var scale: float = profile.cloud_shadow_scale
	var threshold: float = lerpf(1.0, coverage_threshold(profile,minute,cloudiness), smoothstep(0.18, 0.42, direction.y))
	var parameters: Array = [offset, scale, threshold]
	if parameters != _last_parameters:
		_material.set_shader_parameter("cloud_offset", offset)
		_material.set_shader_parameter("cloud_scale", scale)
		_material.set_shader_parameter("cloud_threshold", threshold)
		_last_parameters = parameters


static func coverage_threshold(profile: Resource, minute: float, cloudiness: float) -> float:
	# Slowly evolving coverage, periodic over the game day, independent of camera.
	var variation: float = profile.cloud_coverage_variation * sin(TAU * minute / 1440.0 + 0.7)
	var weather_threshold: float = profile.cloud_shadow_threshold
	if profile.weather_lighting_enabled:
		weather_threshold = lerpf(0.96, profile.cloud_shadow_threshold, cloudiness*2.0) if cloudiness < 0.5 else lerpf(profile.cloud_shadow_threshold,0.28,(cloudiness-0.5)*2.0)
	return clampf(weather_threshold + variation, 0.1, 0.99)
