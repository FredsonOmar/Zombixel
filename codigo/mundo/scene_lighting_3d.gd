extends RefCounted
## Shared 3D lighting rig. Presentation only; the campaign owns time and weather.
## Screen-space GI is deliberate: SDFGI retains stale voxels on streamed cutaways.
var environment: Environment
var sky_material: ProceduralSkyMaterial
var sun: DirectionalLight3D
var moon: DirectionalLight3D
var _minute: float = -1.0

func setup(parent: Node3D) -> void:
	var world_environment := WorldEnvironment.new()
	world_environment.name = "WorldEnvironment"
	environment = Environment.new()
	environment.background_mode = Environment.BG_SKY
	sky_material = ProceduralSkyMaterial.new()
	sky_material.sky_curve = 0.18
	sky_material.ground_curve = 0.25
	sky_material.sun_angle_max = 5.0
	var sky := Sky.new()
	sky.sky_material = sky_material
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.ambient_light_sky_contribution = 1.0
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.tonemap_exposure = 1.0
	environment.tonemap_white = 6.0
	# Small-scale contact, not a dark halo around whole buildings.
	environment.ssao_enabled = true
	environment.ssao_radius = 0.65
	environment.ssao_intensity = 1.25
	environment.ssao_power = 1.3
	environment.ssao_light_affect = 0.12
	environment.ssil_enabled = true
	environment.ssil_radius = 2.5
	environment.ssil_intensity = 0.65
	environment.ssil_normal_rejection = 1.0
	# Restrained distance haze preserves near-field contrast and interior readability.
	environment.fog_enabled = true
	environment.fog_density = 0.0015
	environment.fog_sky_affect = 0.0
	environment.fog_aerial_perspective = 0.3
	world_environment.environment = environment
	parent.add_child(world_environment)
	sun = DirectionalLight3D.new()
	# Retain the established scene identifier for tools and old scene consumers.
	sun.name = "LateAfternoonSun"
	sun.light_angular_distance = 0.65
	sun.shadow_enabled = true
	# Grazing sunset rays need sufficient receiver separation. Tiny biases
	# produce diagonal self-shadow stripes even on an untextured flat floor.
	sun.shadow_bias = 0.2
	sun.shadow_normal_bias = 2.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_max_distance = 100.0
	sun.directional_shadow_fade_start = 0.85
	parent.add_child(sun)
	moon = DirectionalLight3D.new()
	moon.name = "Moonlight"
	moon.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	moon.light_color = Color("91afd4")
	moon.light_angular_distance = 0.55
	moon.shadow_enabled = true
	moon.shadow_bias = 0.1
	moon.shadow_normal_bias = 2.0
	moon.directional_shadow_blend_splits = true
	moon.directional_shadow_max_distance = 75.0
	parent.add_child(moon)
	set_time(840.0)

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
	sun.rotation_degrees = Vector3(-height * 58.0, lerpf(85.0, -95.0, phase), 0.0)
	sun.light_energy = direct * lerpf(1.35, 2.0, high_sun)
	sun.light_color = Color("ffc18c").lerp(Color("fff1df"), high_sun)
	sun.visible = sun.light_energy > 0.001
	moon.rotation_degrees = Vector3(-maxf(18.0, -height * 48.0), 125.0, 0.0)
	moon.light_energy = (1.0 - smoothstep(-0.2, 0.05, height)) * 0.6
	moon.visible = moon.light_energy > 0.001
	var horizon: Color = Color("a7becb").lerp(Color("d5ac8b"), (1.0 - high_sun) * daylight)
	sky_material.sky_top_color = Color("263650").lerp(Color("426d9e"), daylight)
	sky_material.sky_horizon_color = Color("526681").lerp(horizon, daylight)
	sky_material.ground_bottom_color = Color("202837").lerp(Color("454b45"), daylight)
	sky_material.ground_horizon_color = Color("303f56").lerp(horizon * Color(0.7, 0.74, 0.78), daylight)
	environment.ambient_light_energy = lerpf(0.65, 0.6, daylight)
	environment.background_energy_multiplier = lerpf(0.65, 1.0, daylight)
	# A bounded photographic exposure lift keeps moonlit navigation readable.
	# No automatic exposure: bright loot or UI cannot pump scene brightness.
	environment.tonemap_exposure = lerpf(2.8, 1.0, daylight)
	environment.fog_light_color = Color("17243d").lerp(horizon, daylight)
	environment.fog_light_energy = lerpf(0.25, 0.7, daylight)
