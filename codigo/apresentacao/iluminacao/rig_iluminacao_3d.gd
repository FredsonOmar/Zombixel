extends RefCounted
## Shared 3D lighting rig. Presentation only; the campaign owns time and weather.
## Screen-space GI is deliberate: SDFGI retains stale voxels on streamed cutaways.

const Perfil = preload("res://codigo/apresentacao/iluminacao/perfil_iluminacao.gd")
const PROFILE = preload("res://dados/iluminacao/campanha.tres")

var profile: Perfil = PROFILE
var environment: Environment
var sky_material: ProceduralSkyMaterial
var sun: DirectionalLight3D
var moon: DirectionalLight3D
var _minute: float = -1.0

func setup(parent: Node3D) -> void:
	var world_environment := WorldEnvironment.new()
	world_environment.name = "WorldEnvironment"
	environment = Environment.new()
	apply_profile(profile)
	var sky := Sky.new()
	sky.sky_material = sky_material
	environment.sky = sky
	world_environment.environment = environment
	parent.add_child(world_environment)
	sun = DirectionalLight3D.new()
	# Retain the established scene identifier for tools and old scene consumers.
	sun.name = "LateAfternoonSun"
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_blend_splits = true
	parent.add_child(sun)
	moon = DirectionalLight3D.new()
	moon.name = "Moonlight"
	moon.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	moon.directional_shadow_blend_splits = true
	parent.add_child(moon)
	apply_profile(profile)
	set_time(840.0)

func apply_profile(value: Perfil) -> void:
	profile = value
	sky_material = ProceduralSkyMaterial.new()
	sky_material.sky_curve = profile.sky_curve
	sky_material.ground_curve = profile.ground_curve
	sky_material.sun_angle_max = profile.sun_angle_max
	environment.background_mode = Environment.BG_SKY
	if environment.sky == null:
		environment.sky = Sky.new()
	environment.sky.sky_material = sky_material
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.ambient_light_sky_contribution = 1.0
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.tonemap_white = profile.tonemap_white
	environment.ssao_enabled = profile.ssao_enabled
	environment.ssao_radius = profile.ssao_radius
	environment.ssao_intensity = profile.ssao_intensity
	environment.ssao_power = profile.ssao_power
	environment.ssao_light_affect = profile.ssao_light_affect
	environment.ssil_enabled = profile.ssil_enabled
	environment.ssil_radius = profile.ssil_radius
	environment.ssil_intensity = profile.ssil_intensity
	environment.ssil_normal_rejection = profile.ssil_normal_rejection
	environment.fog_enabled = profile.fog_enabled
	environment.fog_density = profile.fog_density
	environment.fog_sky_affect = profile.fog_sky_affect
	environment.fog_aerial_perspective = profile.fog_aerial_perspective
	environment.sdfgi_enabled = profile.sdfgi_enabled
	environment.sdfgi_cascades = profile.sdfgi_cascades
	environment.sdfgi_min_cell_size = profile.sdfgi_min_cell_size
	environment.sdfgi_use_occlusion = profile.sdfgi_use_occlusion
	environment.sdfgi_read_sky_light = profile.sdfgi_read_sky_light
	environment.sdfgi_bounce_feedback = profile.sdfgi_bounce_feedback
	environment.sdfgi_energy = profile.sdfgi_energy
	if sun != null:
		sun.light_angular_distance = profile.sun_angular_distance
		sun.shadow_enabled = true
		sun.shadow_bias = profile.sun_shadow_bias
		sun.shadow_normal_bias = profile.sun_shadow_normal_bias
		sun.directional_shadow_max_distance = profile.sun_shadow_max_distance
		sun.directional_shadow_fade_start = profile.sun_shadow_fade_start
		sun.directional_shadow_mode = profile.sun_shadow_mode as DirectionalLight3D.ShadowMode
		sun.directional_shadow_blend_splits = profile.sun_shadow_blend_splits
	if moon != null:
		moon.light_color = profile.moon_color
		moon.light_angular_distance = profile.moon_angular_distance
		moon.shadow_enabled = true
		moon.shadow_bias = profile.moon_shadow_bias
		moon.shadow_normal_bias = profile.moon_shadow_normal_bias
		moon.directional_shadow_max_distance = profile.moon_shadow_max_distance
	_minute = -1.0

func set_time(minute: float) -> void:
	# Reapplying identical snapshots must not rebuild the sky radiance every frame.
	var wrapped: float = fposmod(minute, 1440.0)
	if is_equal_approx(wrapped, _minute): return
	_minute = wrapped
	var phase: float = (wrapped - 360.0) / 720.0
	var height: float = sin(phase * PI)
	var daylight: float = smoothstep(-0.12, 0.3, height)
	var direct: float = smoothstep(-0.03, 0.2, height)
	var high_sun: float = smoothstep(0.1, 0.65, height)
	sun.rotation_degrees = Vector3(-height * profile.sun_elevation_max, lerpf(85.0, -95.0, phase) + profile.sun_yaw_offset, 0.0)
	sun.light_energy = direct * lerpf(profile.sun_energy_low, profile.sun_energy_high, high_sun)
	sun.light_color = profile.sun_warm_color.lerp(profile.sun_high_color, high_sun)
	sun.visible = sun.light_energy > 0.001
	moon.rotation_degrees = Vector3(-maxf(18.0, -height * 48.0), 125.0, 0.0)
	moon.light_energy = (1.0 - smoothstep(-0.2, 0.05, height)) * profile.moon_energy
	moon.visible = moon.light_energy > 0.001
	var horizon: Color = profile.sky_horizon_base.lerp(profile.sky_day_horizon, (1.0 - high_sun) * daylight)
	sky_material.sky_top_color = profile.sky_night_top.lerp(profile.sky_day_top, daylight)
	sky_material.sky_horizon_color = profile.sky_night_horizon.lerp(horizon, daylight)
	sky_material.ground_bottom_color = profile.ground_night_bottom.lerp(profile.ground_day_bottom, daylight)
	sky_material.ground_horizon_color = profile.ground_night_horizon.lerp(horizon * Color(0.7, 0.74, 0.78), daylight)
	environment.ambient_light_energy = lerpf(profile.ambient_energy_night, profile.ambient_energy_day, daylight)
	environment.background_energy_multiplier = lerpf(profile.background_energy_night, profile.background_energy_day, daylight)
	# No automatic exposure: bright loot or UI cannot pump scene brightness.
	environment.tonemap_exposure = lerpf(profile.exposure_night, profile.exposure_day, daylight)
	environment.fog_light_color = profile.fog_night_color.lerp(horizon, daylight)
	environment.fog_light_energy = lerpf(profile.fog_light_energy_night, profile.fog_light_energy_day, daylight)
