extends RefCounted
## Shared 3D lighting rig. Presentation only; the campaign owns time and weather.
## Screen-space GI is deliberate: SDFGI retains stale voxels on streamed cutaways.

const Perfil = preload("res://codigo/apresentacao/iluminacao/perfil_iluminacao.gd")
const PROFILE = preload("res://dados/iluminacao/campanha.tres")
const WindowApertures = preload("res://codigo/apresentacao/iluminacao/window_apertures.gd")
const CutawayShadows = preload("res://codigo/apresentacao/iluminacao/cutaway_shadows.gd")
const InteriorAmbient = preload("res://codigo/apresentacao/iluminacao/interior_ambient.gd")
const LocalReflectionCapture = preload("res://codigo/apresentacao/iluminacao/local_reflection_capture.gd")
const ProceduralPBR = preload("res://codigo/apresentacao/iluminacao/procedural_pbr.gd")
const InteriorOcclusion = preload("res://codigo/apresentacao/iluminacao/interior_occlusion.gd")
const CloudShadows = preload("res://codigo/apresentacao/iluminacao/cloud_shadows.gd")
const IrradianceBudget = preload("res://codigo/apresentacao/iluminacao/irradiance_budget.gd")
const ShelterLantern = preload("res://codigo/apresentacao/iluminacao/shelter_lantern.gd")

var profile: Perfil = PROFILE
var environment: Environment
var sky_material: ProceduralSkyMaterial
var _cloud_sky: ShaderMaterial
var _cloud_sky_snapshot: Array = []
var sun: DirectionalLight3D
var moon: DirectionalLight3D
var _cloud_transmitted_sun: DirectionalLight3D
var _unattenuated_sun_energy: float = 0.0
var weather_cloudiness: float = 0.5
var _weather_overcast: float = 0.0
var storm_strength: float = 0.0
var night_atmosphere_weight: float = 0.0
var _sky_moon_direction := Vector3.ZERO
var _clear_moon_energy: float = 0.0
var lunar_phase: float = 0.5
var lunar_rise: float = 0.0
var lunar_illumination: float = 1.0
var stellar_rotation: float = 0.0
var _cloud_gap_scatter: float = 0.0
var _weather_clock: float = -1.0
var _weather_seed: int = 0
var _front_segment: int = -1
var _front_seed: int = 0
var _front_start: float
var _front_end: float
var _weather_has_campaign: bool = false
var _minute: float = -1.0
var _exposure_ev := 0.0
var _exposure_last_frame := -1
var _exposure_base := 1.0
var _exposure_daylight := 1.0
var _cutaway_owner: WeakRef
var _fog_owner: WeakRef
var _temporal_viewport: WeakRef
var _temporal_previous_taa: bool = false
var _stratified_fog: FogVolume
var _stratified_material: ShaderMaterial
var _sheltered_haze_snapshot: Array = []
var _window_apertures := WindowApertures.new()
var _cutaway_shadows := CutawayShadows.new()
var _interior_ambient := InteriorAmbient.new()
var _interior_occlusion := InteriorOcclusion.new()
var _procedural_pbr := ProceduralPBR.new()
var _local_reflections: Node
var _cloud_shadows := CloudShadows.new()
var _shelter_lantern := ShelterLantern.new()
var _irradiance_budget: Node3D
static var _active_atlas_size: int = 0
static var _active_directional_filter: int = -1
static var _screen_space_quality_applied: bool = false

func setup(parent: Node3D) -> void:
	_release_local_reflections()
	_cutaway_owner=null
	_restore_temporal_stability()
	_sheltered_haze_snapshot.clear()
	_procedural_pbr.release()
	var previous_owner:Node3D=_fog_owner.get_ref() as Node3D if _fog_owner!=null else null
	if is_instance_valid(previous_owner) and previous_owner.tree_exiting.is_connected(_restore_temporal_stability):
		previous_owner.tree_exiting.disconnect(_restore_temporal_stability)
	if is_instance_valid(previous_owner) and previous_owner.tree_exiting.is_connected(_procedural_pbr.release):
		previous_owner.tree_exiting.disconnect(_procedural_pbr.release)
	_fog_owner = weakref(parent)
	if not parent.tree_exiting.is_connected(_restore_temporal_stability):
		parent.tree_exiting.connect(_restore_temporal_stability)
	if not parent.tree_exiting.is_connected(_procedural_pbr.release):
		parent.tree_exiting.connect(_procedural_pbr.release)
	# Only the streaming campaign exposes building residency; preview scenes stay independent.
	if "environment_stream" in parent:
		_cutaway_owner = weakref(parent)
	var world_environment := WorldEnvironment.new()
	world_environment.name = "WorldEnvironment"
	environment = Environment.new()
	apply_profile(profile)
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
	_release_local_reflections()
	profile = value
	if not profile.contextual_exposure_experimental:
		_exposure_ev=0.0
		if environment!=null:
			environment.tonemap_exposure=_exposure_base
	_exposure_last_frame=-1
	_sync_temporal_stability()
	# The atlas is global: only grow it once, never reallocate each time the clock ticks.
	if profile.directional_atlas_size > _active_atlas_size and RenderingServer.get_current_rendering_method() == "forward_plus" and DisplayServer.get_name() != "headless":
		var configured := int(ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/size", 4096))
		_active_atlas_size = maxi(configured, profile.directional_atlas_size)
		var use_16_bits := bool(ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/16_bits", true))
		RenderingServer.directional_shadow_atlas_set_size(_active_atlas_size, use_16_bits)
	# The filter is global; change only on profile changes, not clock updates.
	if RenderingServer.get_current_rendering_method() == "forward_plus" and DisplayServer.get_name() != "headless":
		var quality := profile.directional_shadow_filter_quality
		if quality < 0:
			quality = int(ProjectSettings.get_setting("rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality", 3))
		if quality != _active_directional_filter:
			RenderingServer.directional_soft_shadow_filter_set_quality(clampi(quality, 0, 5) as RenderingServer.ShadowQuality)
			_active_directional_filter = quality
	# Quality and resolution are renderer-wide, not properties of one Environment.
	# Preserve the existing streaming-safe screen-space GI approach.
	if profile.screen_space_full_resolution and not _screen_space_quality_applied and RenderingServer.get_current_rendering_method() == "forward_plus" and DisplayServer.get_name() != "headless":
		RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_HIGH, false, 0.5, 2, 50.0, 90.0)
		RenderingServer.environment_set_ssil_quality(RenderingServer.ENV_SSIL_QUALITY_HIGH, false, 0.5, 2, 50.0, 90.0)
		_screen_space_quality_applied = true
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
	# AgX compresses bright highlights without the strong hue shifts of ACES.
	environment.tonemap_mode = Environment.TONE_MAPPER_AGX if profile.tonemap_agx_enabled else Environment.TONE_MAPPER_ACES
	environment.tonemap_white = profile.tonemap_white
	environment.tonemap_agx_white = profile.tonemap_agx_white
	environment.tonemap_agx_contrast = profile.tonemap_agx_contrast
	environment.ssao_enabled = profile.ssao_enabled
	environment.ssao_radius = profile.ssao_radius
	environment.ssao_intensity = profile.ssao_intensity
	environment.ssao_power = profile.ssao_power
	environment.ssao_light_affect = profile.ssao_light_affect
	environment.ssao_detail = profile.ssao_detail
	environment.ssao_horizon = profile.ssao_horizon
	environment.ssao_sharpness = profile.ssao_sharpness
	environment.ssil_enabled = profile.ssil_enabled
	environment.ssil_radius = profile.ssil_radius
	environment.ssil_intensity = profile.ssil_intensity
	environment.ssil_normal_rejection = profile.ssil_normal_rejection
	environment.ssil_sharpness = profile.ssil_sharpness
	# SSR uses actual visible opaque geometry; the sky remains the fallback.
	# No persistent probes on streamed chunks, and no modifications to water shaders.
	environment.ssr_enabled = profile.ssr_enabled and RenderingServer.get_current_rendering_method() == "forward_plus"
	environment.ssr_max_steps = profile.ssr_max_steps
	environment.ssr_fade_in = profile.ssr_fade_in
	environment.ssr_fade_out = profile.ssr_fade_out
	environment.ssr_depth_tolerance = profile.ssr_depth_tolerance
	environment.fog_enabled = profile.fog_enabled
	environment.fog_density = profile.fog_density
	environment.fog_sky_affect = profile.fog_sky_affect
	environment.fog_aerial_perspective = profile.fog_aerial_perspective
	# Native participating medium, not a screen overlay. Limit depth to the gameplay view.
	environment.volumetric_fog_enabled = profile.volumetric_enabled and RenderingServer.get_current_rendering_method() == "forward_plus"
	environment.volumetric_fog_density = profile.volumetric_density_day
	environment.volumetric_fog_length = profile.volumetric_length
	environment.volumetric_fog_anisotropy = profile.volumetric_anisotropy
	environment.volumetric_fog_ambient_inject = profile.volumetric_ambient_inject
	environment.volumetric_fog_gi_inject = 0.0
	environment.volumetric_fog_detail_spread = 1.0
	environment.volumetric_fog_temporal_reprojection_enabled = true
	environment.volumetric_fog_temporal_reprojection_amount = profile.volumetric_reprojection
	_sync_stratified_fog()
	_sync_sheltered_haze()
	environment.sdfgi_enabled = profile.sdfgi_enabled
	environment.sdfgi_cascades = profile.sdfgi_cascades
	environment.sdfgi_min_cell_size = profile.sdfgi_min_cell_size
	environment.sdfgi_use_occlusion = profile.sdfgi_use_occlusion
	environment.sdfgi_read_sky_light = profile.sdfgi_read_sky_light
	environment.sdfgi_bounce_feedback = profile.sdfgi_bounce_feedback
	environment.sdfgi_energy = profile.sdfgi_energy
	if sun != null:
		sun.light_angular_distance = profile.sun_angular_distance
		sun.light_indirect_energy = profile.sun_indirect_energy
		sun.shadow_enabled = true
		sun.shadow_bias = profile.sun_shadow_bias
		sun.shadow_normal_bias = profile.sun_shadow_normal_bias
		sun.directional_shadow_max_distance = profile.sun_shadow_max_distance
		sun.directional_shadow_fade_start = profile.sun_shadow_fade_start
		sun.directional_shadow_mode = profile.sun_shadow_mode as DirectionalLight3D.ShadowMode
		sun.directional_shadow_blend_splits = profile.sun_shadow_blend_splits
		sun.directional_shadow_split_1 = profile.sun_shadow_split_1
		sun.shadow_blur = profile.sun_shadow_blur
		sun.light_volumetric_fog_energy = profile.volumetric_sun_energy
	if moon != null:
		moon.light_color = profile.moon_color
		moon.light_indirect_energy = profile.moon_indirect_energy
		moon.light_angular_distance = profile.moon_angular_distance
		moon.shadow_enabled = true
		moon.shadow_bias = profile.moon_shadow_bias
		moon.shadow_normal_bias = profile.moon_shadow_normal_bias
		moon.directional_shadow_max_distance = profile.moon_shadow_max_distance
		moon.directional_shadow_mode = profile.moon_shadow_mode as DirectionalLight3D.ShadowMode
		moon.directional_shadow_split_1 = profile.sun_shadow_split_1
		moon.shadow_blur = profile.moon_shadow_blur
		moon.light_volumetric_fog_energy = profile.volumetric_moon_energy
	_minute = -1.0

var _rain_amount := 0.0
var _solo_visibility := false
const PLAYER_CLOTH_MAX_ENERGY := 0.022
var _cloth_target: Node3D
var _player_cloth: StandardMaterial3D

func _release_player_cloth() -> void:
	if is_instance_valid(_cloth_target) and _player_cloth != null:
		for part: MeshInstance3D in _cloth_target.find_children("*", "MeshInstance3D", true, false):
			for i in range(part.get_surface_override_material_count()):
				if part.get_surface_override_material(i) == _player_cloth:
					part.set_surface_override_material(i, null)
	_cloth_target = null
	_player_cloth = null

func _sync_player_cloth(owner: Variant, minute: float, wet: float, solo: bool) -> void:
	# Fade in from 23:00 to midnight and out from 05:00 to 06:00.
	var t := fposmod(minute + 60.0, 1440.0)
	var target: Node3D
	if solo and t > 0.0 and t < 420.0 and is_instance_valid(owner) and "player" in owner:
		var player := owner.player as Node3D
		if is_instance_valid(player):
			target = player.get_node_or_null("VoxelSurvivor") as Node3D
	if not is_instance_valid(target) or not target.is_node_ready():
		if _player_cloth != null or is_instance_valid(_cloth_target):
			_release_player_cloth()
		return
	if target != _cloth_target:
		_release_player_cloth()
		_cloth_target = target
		# Meshes and their source materials are shared across survivors.
		var cloth: StandardMaterial3D
		for part: MeshInstance3D in target.find_children("*", "MeshInstance3D", true, false):
			if part.mesh == null or part.material_override != null:
				continue
			for i in range(part.mesh.get_surface_count()):
				if part.get_surface_override_material(i) != null:
					continue
				var source := part.get_active_material(i) as StandardMaterial3D
				if source == null or source.resource_name != "cloth" or source.emission_enabled:
					continue
				if cloth == null:
					cloth = source
					_player_cloth = cloth.duplicate() as StandardMaterial3D
					_player_cloth.emission_enabled = true
					_player_cloth.emission = Color(0.73, 0.88, 1.0)
				if source == cloth:
					part.set_surface_override_material(i, _player_cloth)
	if _player_cloth != null:
		var weight := smoothstep(0.0, 60.0, t) * (1.0 - smoothstep(360.0, 420.0, t))
		var energy := weight * lerpf(0.014, PLAYER_CLOTH_MAX_ENERGY, wet)
		if not is_equal_approx(_player_cloth.emission_energy_multiplier, energy):
			_player_cloth.emission_energy_multiplier = energy

func set_time(minute: float, rain: float = 0.0, solo_visibility := false) -> void:
	_sync_cutaway_shadows(minute)
	var owner: Variant = _fog_owner.get_ref() if _fog_owner != null else null
	if is_instance_valid(owner):
		_shelter_lantern.sync(owner,profile,minute)
	# Reapplying identical snapshots must not rebuild the sky radiance every frame.
	var wrapped: float = fposmod(minute, 1440.0)
	var context := _weather_context(wrapped)
	var clock: float = context.clock
	var seed: int = context.seed
	var has_campaign: bool = context.active
	var wet := clampf(rain, 0.0, 1.0)
	# The local survivor can change even while the clock is paused.
	_sync_player_cloth(owner, wrapped, wet, solo_visibility)
	if (is_equal_approx(wrapped, _minute) and absf(clock - _weather_clock) < 0.00001
			and seed == _weather_seed and has_campaign == _weather_has_campaign
			and is_equal_approx(wet, _rain_amount) and solo_visibility == _solo_visibility):
		_sync_cloud_shadows(wrapped)
		_sync_cloud_sky()
		_sync_window_dust()
		_sync_window_skylight(wrapped)
		_sync_irradiance_budget()
		_sync_contextual_exposure()
		_sync_sheltered_haze()
		_sync_local_reflections(wrapped)
		return
	_rain_amount = wet
	_solo_visibility = solo_visibility
	_minute = wrapped
	_weather_clock = clock
	_weather_seed = seed
	_weather_has_campaign = has_campaign
	weather_cloudiness = _weather_at(wrapped)
	if has_campaign and profile.weather_cloudiness_override < 0.0:
		weather_cloudiness = _multiday_weather(clock,seed)
	# Rain closes the cloud deck without replacing the seeded dry front.
	weather_cloudiness = lerpf(weather_cloudiness, 1.0, wet)
	var phase: float = (wrapped - 360.0) / 720.0
	var height: float = sin(phase * PI)
	if absf(height) < 0.00001:
		height = 0.0
	var daylight: float = smoothstep(-0.12, 0.3, height)
	# Direct sun starts at the horizon; diffuse sky twilight begins earlier.
	var direct: float = smoothstep(0.0, 0.18, height)
	var high_sun: float = smoothstep(0.1, 0.65, height)
	if profile.sun_shadow_normal_bias_high >= 0.0:
		# Reduce the contact gap at high elevations; keep the proven grazing-angle bias.
		sun.shadow_normal_bias = lerpf(profile.sun_shadow_normal_bias, profile.sun_shadow_normal_bias_high, smoothstep(0.35, 0.8, height))
	sun.rotation_degrees = Vector3(-height * profile.sun_elevation_max, lerpf(85.0, -95.0, phase) + profile.sun_yaw_offset, 0.0)
	sun.light_energy = direct * lerpf(profile.sun_energy_low, profile.sun_energy_high, high_sun)
	sun.light_color = profile.sun_warm_color.lerp(profile.sun_high_color, high_sun)
	if profile.atmospheric_extinction_enabled and height > 0.0:
		var transmission := _solar_transmission(maxf(0.0, height * profile.sun_elevation_max))
		# Normalize chromaticity separately from irradiance to avoid applying extinction twice.
		var peak := maxf(transmission.r, 0.0001)
		var tint := Color(transmission.r / peak, transmission.g / peak, transmission.b / peak).linear_to_srgb()
		sun.light_color = profile.sun_high_color * tint
		sun.light_energy *= peak
	var overcast := smoothstep(0.5, 1.0, weather_cloudiness) * smoothstep(0.0, 0.3, height)
	_weather_overcast = overcast
	# Moisture and storm intensity are continuous presentation parameters.
	# A broken cloud deck produces stronger shafts than a fully closed deck.
	storm_strength = 0.0
	_cloud_gap_scatter = 0.0
	if profile.storm_atmosphere_enabled and profile.weather_lighting_enabled:
		var sun_gate := smoothstep(0.0,0.3,height)
		storm_strength = smoothstep(0.76,0.98,weather_cloudiness) * sun_gate
		_cloud_gap_scatter = smoothstep(0.55,0.75,weather_cloudiness) * (1.0-smoothstep(0.83,0.98,weather_cloudiness)) * sun_gate
	sun.light_volumetric_fog_energy = profile.volumetric_sun_energy * lerpf(1.0,profile.cloud_gap_scatter_multiplier,_cloud_gap_scatter)
	sun.light_energy *= lerpf(1.0, profile.weather_overcast_direct, overcast) * (1.0 - 0.20 * wet)
	sun.light_angular_distance = lerpf(profile.sun_angular_distance, profile.sun_angular_distance * 2.5, overcast)
	_sync_contact_penumbra(height,overcast)
	sun.visible = sun.light_energy > 0.001
	_unattenuated_sun_energy = sun.light_energy
	_sync_cloud_shadows(wrapped)
	# Stylized opposing lunar arc, continuous through midnight, not a fixed lamp.
	moon.rotation_degrees = Vector3(-maxf(0.0, -height * 48.0), sun.rotation_degrees.y + 180.0, 0.0)
	moon.light_energy = smoothstep(0.0, 0.22, -height) * profile.moon_energy
	if profile.continuous_twilight_enabled:
		moon.light_energy = smoothstep(profile.moon_rise_start, profile.moon_rise_full, -height) * profile.moon_energy
	lunar_rise = clampf(moon.light_energy / maxf(profile.moon_energy,0.00001),0.0,1.0)
	lunar_phase = 0.5
	if profile.night_atmosphere_enabled and profile.lunar_cycle_enabled:
		if profile.lunar_phase_override >= 0.0:
			lunar_phase = fposmod(profile.lunar_phase_override,1.0)
		elif has_campaign:
			lunar_phase = fposmod(0.5 + clock / (29.53059 * 1440.0),1.0)
	lunar_illumination = 0.5 - 0.5*cos(TAU*lunar_phase)
	# A preview repeats every solar day. Campaign time keeps the sidereal drift.
	stellar_rotation = TAU * (fposmod(clock / 1436.068, 1.0) if has_campaign else wrapped / 1440.0)
	moon.light_energy *= lerpf(profile.lunar_minimum_light,1.0,pow(lunar_illumination,1.45)) if profile.lunar_cycle_enabled and profile.night_atmosphere_enabled else 1.0
	_clear_moon_energy = moon.light_energy
	night_atmosphere_weight = smoothstep(0.12,0.48,-height) if profile.night_atmosphere_enabled else 0.0
	moon.light_energy *= lerpf(1.0,profile.night_overcast_moon_transmission,night_atmosphere_weight*smoothstep(0.25,1.0,weather_cloudiness))
	_sky_moon_direction = moon.global_basis.z.normalized()
	moon.shadow_opacity = 0.10 if solo_visibility else 1.0
	if solo_visibility:
		# Fill only the playable scene, leaving the sky's phase and disc intact.
		# Use both solar components so cloud shadow splitting cannot pulse the fill.
		var dim := 1.0 - smoothstep(0.0, maxf(0.001, profile.sun_energy_low * 0.5), _unattenuated_sun_energy)
		var fill := profile.moon_energy * lerpf(0.65, 0.47, night_atmosphere_weight) * dim
		moon.light_energy = maxf(moon.light_energy, fill)
		moon.rotation_degrees.x = minf(moon.rotation_degrees.x, -18.0)
	_sync_nocturnal_contact(-height,weather_cloudiness)
	moon.visible = moon.light_energy > 0.001
	var horizon: Color = profile.sky_horizon_base.lerp(profile.sky_day_horizon, (1.0 - high_sun) * daylight)
	var twilight_weight := smoothstep(-0.32, -0.025, height) * (1.0 - smoothstep(0.02, 0.4, height))
	if profile.continuous_twilight_enabled:
		twilight_weight = smoothstep(-profile.twilight_extent, 0.0, height) * (1.0 - smoothstep(0.02, 0.4, height))
	sky_material.sky_top_color = profile.sky_night_top.lerp(profile.sky_day_top, daylight)
	sky_material.sky_horizon_color = profile.sky_night_horizon.lerp(horizon, daylight)
	sky_material.ground_bottom_color = profile.ground_night_bottom.lerp(profile.ground_day_bottom, daylight)
	sky_material.ground_horizon_color = profile.ground_night_horizon.lerp(horizon * Color(0.7, 0.74, 0.78), daylight)
	if profile.atmospheric_extinction_enabled:
		# Explicit civil twilight shoulder; the warmer horizon persists after sunset.
		sky_material.sky_top_color = sky_material.sky_top_color.lerp(profile.twilight_sky_top, twilight_weight * 0.65)
		sky_material.sky_horizon_color = sky_material.sky_horizon_color.lerp(profile.twilight_sky_horizon, twilight_weight * 0.65)
		var radiance := lerpf(profile.sky_radiance_night, 1.0, daylight)
		radiance = lerpf(radiance, profile.sky_radiance_twilight, twilight_weight)
		sky_material.sky_energy_multiplier = radiance
		sky_material.ground_energy_multiplier = radiance
	environment.ambient_light_energy = lerpf(profile.ambient_energy_night, profile.ambient_energy_day, daylight)
	if profile.atmospheric_extinction_enabled:
		environment.ambient_light_energy = lerpf(environment.ambient_light_energy, profile.twilight_ambient_energy, twilight_weight)
	# Broad diffuse sky replaces some direct light, without increasing exposure.
	if overcast > 0.0:
		environment.ambient_light_energy *= lerpf(1.0,profile.weather_overcast_ambient,overcast)
	# Keep indirect lighting tied to the day/night energy budget.
	environment.ssil_intensity = profile.ssil_intensity * lerpf(profile.ssil_night_multiplier, 1.0, daylight)
	if profile.ssil_night_refinement:
		var night := 1.0 - smoothstep(0.0,0.6,daylight)
		environment.ssil_radius = lerpf(profile.ssil_radius,profile.ssil_night_radius,night)
		environment.ssil_normal_rejection = lerpf(profile.ssil_normal_rejection,profile.ssil_night_normal_rejection,night)
		environment.ssil_sharpness = lerpf(profile.ssil_sharpness,profile.ssil_night_sharpness,night)
	environment.background_energy_multiplier = lerpf(profile.background_energy_night, profile.background_energy_day, daylight) * (1.0 - 0.35 * wet)
	# Fixed clock exposure remains the baseline. Optional bounded adaptation is
	# context-driven, never metered from loot, emissive pixels, or the HUD.
	_exposure_base=lerpf(profile.exposure_night, profile.exposure_day, daylight)
	_exposure_daylight=daylight
	if profile.hdr_contrast_experimental and profile.tonemap_agx_enabled:
		environment.tonemap_agx_contrast=lerpf(clampf(profile.hdr_contrast_night,1.0,1.5),clampf(profile.hdr_contrast_day,1.0,1.5),daylight)
	environment.tonemap_exposure=_exposure_base
	environment.fog_light_color = profile.fog_night_color.lerp(horizon, daylight)
	environment.fog_light_energy = lerpf(profile.fog_light_energy_night, profile.fog_light_energy_day, daylight)
	environment.fog_sun_scatter = profile.fog_sun_scatter * direct * (1.0 - 0.65 * overcast)
	environment.fog_density = profile.fog_density * lerpf(1.0,profile.storm_fog_multiplier,storm_strength)
	environment.fog_light_color = environment.fog_light_color.lerp(Color(0.49,0.54,0.60),storm_strength*0.65)
	if profile.local_interior_ambient:
		var local_sky := sky_material.sky_top_color.lerp(sky_material.sky_horizon_color, 0.55)
		_interior_ambient.set_daylight(local_sky, lerpf(profile.interior_ambient_night, profile.interior_ambient_day, daylight))
	if environment.volumetric_fog_enabled:
		# A little more suspended moisture near dawn and dusk, not a constant grey veil.
		var twilight := 1.0 - smoothstep(0.02, 0.42, absf(height))
		var base_density := lerpf(profile.volumetric_density_night, profile.volumetric_density_day, daylight)
		environment.volumetric_fog_density = lerpf(base_density, profile.volumetric_density_twilight, twilight) * (1.0 + 1.4*storm_strength + 0.65*_cloud_gap_scatter)
		environment.volumetric_fog_albedo = Color(0.88, 0.93, 1.0).lerp(Color(0.98, 0.96, 0.91), daylight)
		if is_instance_valid(_stratified_fog) and _stratified_fog.visible:
			var layer_base := lerpf(profile.stratified_density_night, profile.stratified_density_day, daylight)
			# The low-sun shoulder fades with daylight, not a blanket of bright midnight fog.
			var low_sun := twilight * smoothstep(-0.22, 0.12, height)
			var layer_density := lerpf(layer_base, profile.stratified_density_twilight, low_sun)
			_stratified_material.set_shader_parameter("layer_density", layer_density * (1.0 + 1.8*storm_strength + 0.8*_cloud_gap_scatter))
			_stratified_material.set_shader_parameter("scatter_color", environment.volumetric_fog_albedo)
			environment.volumetric_fog_anisotropy = lerpf(lerpf(profile.volumetric_anisotropy, profile.volumetric_twilight_anisotropy, low_sun),0.74,_cloud_gap_scatter)
	_sync_cloud_sky()
	_sync_window_dust()
	_sync_window_skylight(wrapped)
	_sync_irradiance_budget()
	_sync_contextual_exposure()
	_sync_sheltered_haze()
	_sync_local_reflections(wrapped)


# Kasten-Young (1989) relative airmass and Beer-Lambert transmission.
# Broad RGB representative wavelengths, not a spectral multiple-scattering solver.
func _solar_transmission(elevation: float) -> Color:
	var air_mass := 1.0 / (sin(deg_to_rad(elevation)) + 0.50572 * pow(elevation + 6.07995, -1.6364))
	var path := maxf(0.0, air_mass - 1.0)
	var aerosol := profile.aerosol_optical_depth
	var red := 0.046 + aerosol * pow(550.0 / 650.0, 1.3)
	var green := 0.097 + aerosol
	var blue := 0.221 + aerosol * pow(550.0 / 450.0, 1.3)
	return Color(exp(-red * path), exp(-green * path), exp(-blue * path), 1.0)


func _sync_cutaway_shadows(minute:float=0.0) -> void:
	if is_instance_valid(_local_reflections):_local_reflections.prepare_cutaways()
	if _cutaway_owner == null:
		return
	var owner: Node3D = _cutaway_owner.get_ref()
	if not is_instance_valid(owner):
		_window_apertures.sync({}, false)
		_cutaway_shadows.sync({}, false)
		_interior_ambient.sync({}, Vector3.ZERO, false)
		_interior_occlusion.sync({}, false, profile.interior_occlusion_factor)
		_procedural_pbr.release()
		return
	var stream: Node3D = owner.get("environment_stream")
	if not is_instance_valid(stream):
		_window_apertures.sync({}, false)
		_cutaway_shadows.sync({}, false)
		_interior_ambient.sync({}, Vector3.ZERO, false)
		_interior_occlusion.sync({}, false, profile.interior_occlusion_factor)
		_procedural_pbr.release()
		return
	if _procedural_pbr.sync(stream,profile.procedural_pbr_experimental):
		# Rebuild copied AO variants only when the palette changes.
		_interior_occlusion.sync({},false,profile.interior_occlusion_factor)
	_window_apertures.sync(stream.get("building_nodes"), profile.window_apertures_experimental, profile.window_optics_experimental)
	_cutaway_shadows.sync(stream.get("building_nodes"), profile.preserve_cutaway_shadows)
	var focus: Vector3 = stream.get("focus") if "focus" in stream else Vector3.ZERO
	_interior_ambient.sync(stream.get("building_nodes"), focus, profile.local_interior_ambient and RenderingServer.get_current_rendering_method() == "forward_plus")
	var solar_guard:=profile.structural_floor_guard_experimental and profile.preserve_cutaway_shadows and profile.window_apertures_experimental and sin((fposmod(minute,1440.0)-360.0)/720.0*PI)>0.08 and RenderingServer.get_current_rendering_method()=="forward_plus" and DisplayServer.get_name()!="headless"
	_interior_occlusion.sync(stream.get("building_nodes"), profile.interior_material_occlusion, profile.interior_occlusion_factor,solar_guard,profile.floor_depth_separation_experimental)


func _sync_stratified_fog() -> void:
	var enabled := profile.stratified_fog_enabled and environment.volumetric_fog_enabled and DisplayServer.get_name() != "headless"
	if not enabled:
		if is_instance_valid(_stratified_fog):
			_stratified_fog.visible = false
		return
	if _fog_owner == null:
		return
	var owner: Variant = _fog_owner.get_ref()
	if not is_instance_valid(owner):
		return
	if not is_instance_valid(_stratified_fog):
		_stratified_fog = FogVolume.new()
		_stratified_fog.name = "StratifiedAtmosphere"
		_stratified_fog.shape = RenderingServer.FOG_VOLUME_SHAPE_WORLD
		_stratified_material = ShaderMaterial.new()
		_stratified_material.shader = preload("res://codigo/apresentacao/iluminacao/stratified_atmosphere.gdshader")
		_stratified_fog.material = _stratified_material
		owner.add_child(_stratified_fog)
	_stratified_material.set_shader_parameter("scale_height", profile.stratified_scale_height)
	_stratified_fog.visible = true


func _sync_cloud_shadows(minute: float) -> void:
	if _fog_owner == null:
		return
	var owner: Variant = _fog_owner.get_ref()
	if is_instance_valid(owner):
		_cloud_shadows.sync(owner, sun, moon, profile, minute, weather_cloudiness, _weather_clock if _weather_has_campaign else -1.0)
		_sync_cloud_transmission(owner)


# Approximate thin-cloud transmission by splitting direct energy between two
# coincident lights. Both retain structural shadows; only one sees cloud casters.
func _sync_cloud_transmission(owner: Node3D) -> void:
	if not is_instance_valid(sun):
		return
	var enabled := profile.cloud_shadows_enabled and profile.cloud_transmission > 0.0 and RenderingServer.get_current_rendering_method() == "forward_plus" and DisplayServer.get_name() != "headless"
	var caster := owner.get_node_or_null("CloudShadowCaster") as MeshInstance3D
	var fraction := profile.cloud_transmission if enabled and is_instance_valid(caster) and caster.visible else 0.0
	if fraction > 0.0:
		fraction = lerpf(fraction, maxf(fraction,0.55), smoothstep(0.5,1.0,weather_cloudiness))
	sun.light_energy = _unattenuated_sun_energy * (1.0 - fraction)
	if fraction <= 0.0:
		if is_instance_valid(_cloud_transmitted_sun):
			_cloud_transmitted_sun.visible = false
		return
	if not is_instance_valid(_cloud_transmitted_sun):
		_cloud_transmitted_sun = DirectionalLight3D.new()
		_cloud_transmitted_sun.name = "CloudTransmittedSun"
		_cloud_transmitted_sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
		owner.add_child(_cloud_transmitted_sun)
	var fill := _cloud_transmitted_sun
	fill.rotation_degrees = sun.rotation_degrees
	fill.light_color = sun.light_color
	fill.light_energy = _unattenuated_sun_energy * fraction
	fill.light_indirect_energy = sun.light_indirect_energy
	# Transmitted diffuse light should not erase the shafts cast by the direct component.
	fill.light_volumetric_fog_energy = profile.volumetric_sun_energy * (1.0 - 0.55*_cloud_gap_scatter)
	fill.light_angular_distance = sun.light_angular_distance
	fill.shadow_enabled = sun.shadow_enabled
	fill.shadow_bias = sun.shadow_bias
	fill.shadow_normal_bias = sun.shadow_normal_bias
	fill.shadow_blur = sun.shadow_blur
	fill.directional_shadow_mode = sun.directional_shadow_mode
	fill.directional_shadow_blend_splits = sun.directional_shadow_blend_splits
	fill.directional_shadow_split_1 = sun.directional_shadow_split_1
	fill.directional_shadow_split_2 = sun.directional_shadow_split_2
	fill.directional_shadow_split_3 = sun.directional_shadow_split_3
	fill.directional_shadow_max_distance = sun.directional_shadow_max_distance
	fill.directional_shadow_fade_start = sun.directional_shadow_fade_start
	fill.shadow_caster_mask = sun.shadow_caster_mask & ~CloudShadows.CLOUD_LAYER
	fill.visible = true


func _sync_cloud_sky() -> void:
	if environment == null or environment.sky == null:
		return
	var owner: Variant = _fog_owner.get_ref() if _fog_owner != null else null
	var caster: MeshInstance3D = owner.get_node_or_null("CloudShadowCaster") if is_instance_valid(owner) else null
	var day_active := is_instance_valid(caster) and caster.visible
	var night_active := profile.night_atmosphere_enabled and night_atmosphere_weight > 0.0
	var enabled := profile.cloud_sky_enabled and (day_active or night_active) and is_instance_valid(owner) and RenderingServer.get_current_rendering_method() == "forward_plus" and DisplayServer.get_name() != "headless"
	if not enabled:
		if environment.sky.sky_material != sky_material:
			environment.sky.sky_material = sky_material
			environment.sky.process_mode = Sky.PROCESS_MODE_AUTOMATIC
		_cloud_sky_snapshot.clear()
		return
	var camera: Camera3D = owner.get_viewport().get_camera_3d()
	if not is_instance_valid(camera):
		return
	if _cloud_sky == null:
		_cloud_sky = ShaderMaterial.new()
		_cloud_sky.shader = preload("res://codigo/apresentacao/iluminacao/cloud_sky.gdshader")
		_cloud_sky.set_shader_parameter("cloud_density", preload("res://codigo/apresentacao/iluminacao/cloud_density.png"))
		_cloud_sky.set_shader_parameter("cloud_noise_3d", preload("res://codigo/apresentacao/iluminacao/cloud_noise_3d.res"))
	# Quantize observer to limit radiance refreshes during camera movement.
	var origin := camera.global_position.snapped(Vector3(0.5,0.5,0.5))
	var motion: float = _weather_clock if _weather_has_campaign else _minute
	var offset: Vector2 = Vector2(17.0,-11.0) + profile.cloud_shadow_velocity * motion
	var scale: float = profile.cloud_shadow_scale
	var threshold: float = CloudShadows.coverage_threshold(profile,_minute,weather_cloudiness)
	if day_active:
		var source := caster.material_override as ShaderMaterial
		offset = source.get_shader_parameter("cloud_offset")
		scale = source.get_shader_parameter("cloud_scale")
		threshold = source.get_shader_parameter("cloud_threshold")
	var params: Dictionary = {
		"observer":origin, "cloud_offset":offset, "cloud_scale":scale,
		"cloud_threshold":threshold, "cloud_height":profile.cloud_shadow_height,
		"sky_top":sky_material.sky_top_color.lerp(Color(0.58,0.61,0.65),_weather_overcast*0.88), "sky_horizon":sky_material.sky_horizon_color.lerp(Color(0.66,0.68,0.70),_weather_overcast*0.85),
		"ground_bottom":sky_material.ground_bottom_color, "ground_horizon":sky_material.ground_horizon_color,
		"sky_curve":profile.sky_curve,"ground_curve":profile.ground_curve,
		"radiance_energy":sky_material.sky_energy_multiplier,
		"sun_dir":sun.global_basis.z.normalized(), "sun_color":sun.light_color,
		"sun_energy":_unattenuated_sun_energy, "sun_angle":deg_to_rad(profile.sun_angle_max),
		"cloud_visibility":maxf(smoothstep(0.18,0.42,sun.global_basis.z.y),night_atmosphere_weight),
		"night_weight":night_atmosphere_weight,
		"moon_dir":_sky_moon_direction,
		"moon_color":moon.light_color,
		"moon_sky_energy":_clear_moon_energy,
		"moon_disc_energy":profile.night_moon_disc_energy,
		"star_intensity":profile.night_star_intensity,
		"lunar_phase":lunar_phase,
		"lunar_rise":lunar_rise,
		"lunar_illumination":lunar_illumination,
		"celestial_enabled":profile.lunar_cycle_enabled,
		"stellar_rotation":stellar_rotation if night_atmosphere_weight > 0.0 else 0.0,
		"galactic_band_intensity":profile.galactic_band_intensity,
		"cloud_volume_enabled":profile.cloud_volume_enabled,
		"cloud_volume_thickness":profile.cloud_volume_thickness * lerpf(1.0,profile.storm_cloud_thickness_multiplier,storm_strength),
		"cloud_volume_extinction":profile.cloud_volume_extinction * lerpf(1.0,profile.storm_cloud_extinction_multiplier,storm_strength),
		"storm_strength":storm_strength,
		"cloud_volume_detail_enabled":profile.cloud_volume_detail_enabled,
		"cloud_volume_erosion":profile.cloud_volume_erosion,
		"cloud_dense_optimization":profile.cloud_dense_optimization
	}
	var snapshot := params.values()
	if snapshot != _cloud_sky_snapshot:
		for key: String in params:
			_cloud_sky.set_shader_parameter(key,params[key])
		_cloud_sky_snapshot = snapshot
	if environment.sky.sky_material != _cloud_sky:
		environment.sky.process_mode = Sky.PROCESS_MODE_REALTIME
		environment.sky.sky_material = _cloud_sky


# Presentation-only deterministic weather preview; the campaign may supply a
# synchronized override later. No random state, frame accumulation or save changes.
func _weather_at(minute: float) -> float:
	if not profile.weather_lighting_enabled:
		return 0.5
	if profile.weather_cloudiness_override >= 0.0:
		return clampf(profile.weather_cloudiness_override,0.0,1.0)
	var t := fposmod(minute,1440.0)
	if t < 360.0:
		return lerpf(0.5,0.12,smoothstep(0.0,360.0,t))
	if t < 720.0:
		return lerpf(0.12,0.5,smoothstep(360.0,720.0,t))
	if t < 900.0:
		return lerpf(0.5,0.92,smoothstep(720.0,900.0,t))
	if t < 1080.0:
		return lerpf(0.92,0.35,smoothstep(900.0,1080.0,t))
	return lerpf(0.35,0.5,smoothstep(1080.0,1440.0,t))


# Read existing replicated campaign data; no extra network or save fields.
func _weather_context(minute: float) -> Dictionary:
	var fallback := {"clock":minute,"seed":0,"active":false}
	if not profile.weather_lighting_enabled or not profile.weather_multiday_enabled or _fog_owner == null:
		return fallback
	var owner: Variant = _fog_owner.get_ref()
	if not is_instance_valid(owner) or not "campaign" in owner:
		return fallback
	var state: Variant = owner.get("campaign")
	if state == null or not "elapsed_minutes" in state or not "layout" in state:
		return fallback
	var layout: Variant = state.layout
	if layout == null or not "seed_value" in layout:
		return fallback
	var elapsed: float = float(state.elapsed_minutes)
	if not is_finite(elapsed) or elapsed < 0.0:
		return fallback
	return {"clock":elapsed,"seed":int(layout.seed_value),"active":true}

# Smooth interpolation between deterministic weather fronts every six game hours.
# Stable on rejoin, save/load, sleep and reverse seeking.
func _multiday_weather(clock: float, seed: int) -> float:
	var segment := floori(clock / 360.0)
	# Only the blend changes within a six-hour front. Rebuild both ends on seeks.
	if segment != _front_segment or seed != _front_seed:
		_front_start = _weather_front(segment, seed)
		_front_end = _weather_front(segment + 1, seed)
		_front_segment = segment
		_front_seed = seed
	var blend := smoothstep(0.0, 360.0, fposmod(clock, 360.0))
	return lerpf(_front_start, _front_end, blend)

func _weather_front(index: int, seed: int) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed,index,18017])
	return rng.randf_range(0.06,0.98)

# Explicit presentation registration; no automatic equipment or gameplay changes.
func register_irradiance_source(source: SpotLight3D) -> bool:
	var owner: Node3D = _fog_owner.get_ref() as Node3D if _fog_owner != null else null
	if not is_instance_valid(owner) or not is_instance_valid(source):
		return false
	if not is_instance_valid(_irradiance_budget):
		_irradiance_budget = IrradianceBudget.new()
		_irradiance_budget.name = "ExperimentalRoomIrradiance"
		owner.add_child(_irradiance_budget)
	return _irradiance_budget.register_source(source)

func unregister_irradiance_source(source: SpotLight3D) -> void:
	if is_instance_valid(_irradiance_budget):
		_irradiance_budget.unregister_source(source)

func _sync_irradiance_budget() -> void:
	var owner: Node3D = _cutaway_owner.get_ref() as Node3D if _cutaway_owner != null else null
	var stream: Node3D = owner.get("environment_stream") if is_instance_valid(owner) else null
	var window_active:=profile.window_bounce_experimental and profile.window_skylight_experimental and profile.window_apertures_experimental and profile.preserve_cutaway_shadows
	var supported:=is_instance_valid(stream) and RenderingServer.get_current_rendering_method()=="forward_plus"
	if supported and window_active and not is_instance_valid(_irradiance_budget):
		_irradiance_budget=IrradianceBudget.new()
		_irradiance_budget.name="ExperimentalRoomIrradiance"
		owner.add_child(_irradiance_budget)
	if not is_instance_valid(_irradiance_budget):
		return
	_irradiance_budget.sync_window_sources(_window_apertures._active,supported and window_active)
	_irradiance_budget.solar_source=sun if supported and window_active and profile.window_solar_bounce_experimental else null
	if not supported or not (profile.room_irradiance_experimental or window_active):
		_irradiance_budget.sync_regions({},Vector3.ZERO,false)
		return
	var focus: Vector3 = stream.get("focus") if "focus" in stream else Vector3.ZERO
	_irradiance_budget.manual_sources_enabled=profile.room_irradiance_experimental
	_irradiance_budget.window_inward_bounce=profile.window_spatial_bounce_experimental
	_irradiance_budget.portal_transfer_enabled=profile.room_portal_transfer_experimental
	_irradiance_budget.portal_aperture_geometry=profile.portal_aperture_geometry_experimental
	_irradiance_budget.sync_regions(stream.get("building_nodes"),focus,true)

func _sync_window_dust() -> void:
	_window_apertures.sync_scatter(profile.window_dust_experimental and profile.window_apertures_experimental and environment.volumetric_fog_enabled and profile.preserve_cutaway_shadows and DisplayServer.get_name()!="headless",sun,weather_cloudiness,profile.window_dust_density)

func _sync_window_skylight(minute: float) -> void:
	var height:=sin((fposmod(minute,1440.0)-360.0)/720.0*PI)
	var daylight:=smoothstep(-0.08,0.3,height)
	var sky_color:=sky_material.sky_top_color.lerp(sky_material.sky_horizon_color,0.5)
	var overcast:=smoothstep(0.5,1.0,weather_cloudiness)
	sky_color=sky_color.lerp(Color(0.68,0.71,0.75),overcast*0.85)
	_window_apertures.sync_skylight(profile.window_apertures_experimental and profile.window_skylight_experimental and profile.preserve_cutaway_shadows and RenderingServer.get_current_rendering_method()=="forward_plus",sky_color,daylight,profile.window_skylight_strength*lerpf(1.0,0.72,overcast),profile.window_sky_visibility_experimental)

# Native PCSS retains blocker-distance penumbrae. Keep the atlas and physical
# angular size unchanged; tune contact bias and near-cascade precision only.
func _sync_contact_penumbra(height: float, overcast: float) -> void:
	if not profile.contact_penumbra_experimental:
		return
	var high:=smoothstep(0.18,0.75,maxf(0.0,height))
	var cloud:=clampf(overcast,0.0,1.0)
	sun.shadow_bias=profile.sun_shadow_bias*lerpf(0.90,0.58,high)
	var grazing:=profile.sun_shadow_normal_bias
	var noon:=profile.sun_shadow_normal_bias_high if profile.sun_shadow_normal_bias_high>=0.0 else grazing
	sun.shadow_normal_bias=lerpf(grazing*0.88,noon*0.58,high)
	sun.shadow_blur=profile.sun_shadow_blur*lerpf(0.76,1.0,cloud)
	# Fixed split avoids temporal jumps as the clock advances.
	sun.directional_shadow_split_1=minf(profile.sun_shadow_split_1,0.32)

# Opt-in viewport-local temporal AA: preserve the existing MSAA, camera and
# logical HUD. No camera quantization and no renderer-wide quality changes.
func _sync_temporal_stability() -> void:
	var owner:Node3D=_fog_owner.get_ref() as Node3D if _fog_owner!=null else null
	var vp:Viewport=owner.get_viewport() if is_instance_valid(owner) and owner.is_inside_tree() else null
	var previous:Viewport=_temporal_viewport.get_ref() as Viewport if _temporal_viewport!=null else null
	var active:=profile.temporal_shadow_stability_experimental and is_instance_valid(vp) and RenderingServer.get_current_rendering_method()=="forward_plus" and DisplayServer.get_name()!="headless"
	if is_instance_valid(previous) and (not active or previous!=vp):
		_restore_temporal_stability()
	if not active:
		return
	if previous!=vp or _temporal_viewport==null:
		_temporal_previous_taa=vp.use_taa
		_temporal_viewport=weakref(vp)
	vp.use_taa=true

func _restore_temporal_stability() -> void:
	var vp:Viewport=_temporal_viewport.get_ref() as Viewport if _temporal_viewport!=null else null
	if is_instance_valid(vp):
		vp.use_taa=_temporal_previous_taa
	_temporal_viewport=null

# Lunar shadows are independent from the solar elevation/energy. Preserve the
# physical angular diameter and photometry; allocate near-cascade precision.
func _sync_nocturnal_contact(height: float, cloudiness: float) -> void:
	if not profile.nocturnal_contact_shadows_experimental:
		return
	var high:=smoothstep(0.18,0.75,maxf(0.0,height))
	var cloud:=smoothstep(0.5,1.0,cloudiness)
	moon.shadow_bias=profile.moon_shadow_bias*lerpf(0.90,0.58,high)
	moon.shadow_normal_bias=profile.moon_shadow_normal_bias*lerpf(0.88,0.42,high)
	moon.shadow_blur=profile.moon_shadow_blur*lerpf(0.76,1.0,cloud)
	moon.directional_shadow_split_1=minf(profile.sun_shadow_split_1,0.32)

# Use the actual streamed plan and occupied floor, not the camera's elevated
# position or the cutaway margin. Smooth near the facade; exclude exterior,
# stairs without room data, and invalid/unloaded buildings.
func _interior_exposure_weight() -> float:
	var owner:Node3D=_cutaway_owner.get_ref() as Node3D if _cutaway_owner!=null else null
	var stream:Node3D=owner.get("environment_stream") if is_instance_valid(owner) else null
	if not is_instance_valid(stream):
		return 0.0
	var focus:Vector3=stream.get("focus")
	if not focus.is_finite():
		return 0.0
	var best:=0.0
	for b in stream.get("building_nodes").values():
		if not is_instance_valid(b) or not b.is_inside_tree():
			continue
		var state:Vector2i=b.get_meta("cutaway",Vector2i.ZERO)
		if state.x!=1:
			continue
		var local:Vector3=b.to_local(focus)
		var plan:Dictionary=b.get_meta("plan",{})
		var size:Vector2=plan.get("size",Vector2.ZERO)
		if state.y<0 or state.y>=int(plan.get("floors",0)) or local.y<float(state.y)*3.2-0.25 or local.y>=float(state.y+1)*3.2:
			continue
		var horizontal:=Vector2(local.x,local.z)
		var bounds:=Rect2(-size*0.5,size)
		if not bounds.has_point(horizontal):
			continue
		var in_room:=false
		for room:Dictionary in plan.get("rooms",[]):
			if int(room.floor)==state.y and Rect2(room.rect).has_point(horizontal):
				in_room=true
				break
		if not in_room:
			continue
		var margin:=minf(minf(horizontal.x-bounds.position.x,bounds.end.x-horizontal.x),minf(horizontal.y-bounds.position.y,bounds.end.y-horizontal.y))
		best=maxf(best,smoothstep(0.45,4.5,margin))
	return best

func _sync_contextual_exposure() -> void:
	if not profile.contextual_exposure_experimental:
		return
	var owner:Node3D=_fog_owner.get_ref() as Node3D if _fog_owner!=null else null
	var frame:=Engine.get_process_frames()
	if frame!=_exposure_last_frame:
		_exposure_last_frame=frame
		var delta:=clampf(owner.get_process_delta_time(),0.0,0.1) if is_instance_valid(owner) else 0.0
		_step_contextual_exposure(delta)
	else:
		environment.tonemap_exposure=_exposure_base*pow(2.0,_exposure_ev)

func _step_contextual_exposure(delta: float) -> void:
	if not profile.contextual_exposure_experimental:
		_exposure_ev=0.0
	else:
		var cap:=lerpf(clampf(profile.interior_exposure_night_ev,0.0,0.25),clampf(profile.interior_exposure_day_ev,0.0,0.5),_exposure_daylight)
		var target:=cap*_interior_exposure_weight()
		var tau:=profile.exposure_dark_tau if target>_exposure_ev else profile.exposure_bright_tau
		_exposure_ev=lerpf(_exposure_ev,target,1.0-exp(-clampf(delta,0.0,0.1)/maxf(0.1,tau)))
		# The absolute maximum is bounded even when transitioning from day to night.
		_exposure_ev=clampf(_exposure_ev,0.0,cap)
	environment.tonemap_exposure=_exposure_base*pow(2.0,_exposure_ev)

func _release_local_reflections()->void:
	if is_instance_valid(_local_reflections):
		_local_reflections.release()
		_local_reflections.free()
	_local_reflections=null

func _sync_local_reflections(minute:float)->void:
	var owner:Node3D=_cutaway_owner.get_ref() as Node3D if _cutaway_owner!=null else null
	var stream:Node3D=owner.get("environment_stream") if is_instance_valid(owner) else null
	var enabled:=profile.local_reflections_experimental and profile.procedural_pbr_experimental and profile.preserve_cutaway_shadows and not profile.local_interior_ambient and is_instance_valid(stream) and RenderingServer.get_current_rendering_method()=="forward_plus" and DisplayServer.get_name()!="headless"
	if not enabled:
		_release_local_reflections()
		return
	if not is_instance_valid(_local_reflections):
		_local_reflections=LocalReflectionCapture.new()
		_local_reflections.name="ExperimentalLocalReflections"
		_local_reflections.cache_enabled=true
		_local_reflections.adaptive_refresh=true
		owner.add_child(_local_reflections)
	var palette:Dictionary=stream.get("_materials")
	var metal:Material=palette.get("metal")
	_local_reflections.automatic_metal.clear()
	if metal!=null:
		_local_reflections.automatic_metal.append(metal)
		var ao_variant:Material=_interior_occlusion._variants.get(metal.get_instance_id())
		if ao_variant!=null:_local_reflections.automatic_metal.append(ao_variant)
	_local_reflections.sync(stream,environment,minute,weather_cloudiness,true)

# Reduce only the exterior stratified layer inside an occupied building envelope.
# Native distance fog, base volumetric medium and local window dust remain unchanged.
func _sheltered_bounds()->AABB:
	var owner:Node3D=_cutaway_owner.get_ref() as Node3D if _cutaway_owner!=null else null
	var stream:Node3D=owner.get("environment_stream") if is_instance_valid(owner) else null
	if not is_instance_valid(stream):return AABB()
	var focus:Vector3=stream.get("focus")
	if not focus.is_finite():return AABB()
	for b in stream.get("building_nodes").values():
		if not is_instance_valid(b) or not b.is_inside_tree() or not b.global_basis.is_equal_approx(Basis.IDENTITY):continue
		var state:Vector2i=b.get_meta("cutaway",Vector2i.ZERO)
		if state.x!=1:continue
		var plan:Dictionary=b.get_meta("plan",{})
		var size:Vector2=plan.get("size",Vector2.ZERO)
		var floors:int=plan.get("floors",0)
		if floors<1 or minf(size.x,size.y)<2.0:continue
		var local:Vector3=b.to_local(focus)
		var rect:=Rect2(-size*0.5,size).grow(-0.12)
		if not rect.has_point(Vector2(local.x,local.z)) or local.y< -0.25 or local.y>=floors*3.2:continue
		return AABB(b.to_global(Vector3(rect.position.x,-0.10,rect.position.y)),Vector3(rect.size.x,floors*3.2+0.10,rect.size.y))
	return AABB()

func _sync_sheltered_haze()->void:
	if not is_instance_valid(_stratified_fog) or _stratified_material==null:return
	var box:=_sheltered_bounds() if profile.sheltered_haze_experimental and profile.preserve_cutaway_shadows and _stratified_fog.visible else AABB()
	var reduction:=clampf(profile.sheltered_haze_reduction,0.0,1.0) if box.has_volume() else 0.0
	var snapshot:Array=[box.position,box.end,reduction]
	if snapshot==_sheltered_haze_snapshot:return
	_sheltered_haze_snapshot=snapshot
	_stratified_material.set_shader_parameter("sheltered_min",box.position)
	_stratified_material.set_shader_parameter("sheltered_max",box.end)
	_stratified_material.set_shader_parameter("sheltered_reduction",reduction)
