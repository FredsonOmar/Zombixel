extends RefCounted
## Driven only by the active simulation, so pauses freeze both water and foliage.
const Visibility = preload("res://codigo/mundo/vegetacao/visao_quina.gd")
const LeafShader = preload("res://assets/shaders/foliage_weather.gdshader")
const WIND_RETURN_SECONDS := 0.35
var seconds := 0.0
var strength := 0.15
var moisture := 0.0

static func canopy(source: StandardMaterial3D, root: Vector3) -> ShaderMaterial:
    var mat := ShaderMaterial.new()
    mat.shader = LeafShader
    mat.set_shader_parameter("anchor", root)
    mat.set_shader_parameter("tint", source.albedo_color)
    mat.set_shader_parameter("base_roughness", source.roughness)
    if source.albedo_texture:
        mat.set_shader_parameter("is_leaf", true)
        mat.set_shader_parameter("pigment", source.albedo_texture)
        mat.set_shader_parameter("relief", source.normal_texture)
        mat.set_shader_parameter("arm", source.roughness_texture)
    return mat

func advance(game: Node, delta: float, wind: float, rain: float) -> void:
    if delta <= 0.0 or not is_finite(delta):
        return
    seconds += delta
    strength = lerpf(strength, clampf(wind, 0.0, 1.0), 1.0 - exp(-delta * 1.7))
    var target := clampf(rain, 0.0, 1.0)
    moisture = move_toward(moisture, target, delta * (0.35 if target > moisture else 0.035))
    var state := Vector3(seconds, strength, moisture)
    var stream: Node3D = game.environment_stream
    for field in stream.grass_fields.values():
        field.set_weather(state)
    var solo: bool = is_instance_valid(game.player) and is_instance_valid(game.camera) and is_instance_valid(game.network) and not game.network.active
    for group: Array in stream.shrub_fields.values():
        for shrub in group:
            var entry: Dictionary = shrub.sight
            var cover := false
            if solo and game.player.global_position.distance_squared_to(shrub.global_position) < 64.0:
                var bounds: AABB = shrub.global_transform * entry.bounds
                cover = Visibility.covers(bounds, game.player.global_position, game.camera.global_basis.z)
            Visibility.update_entry(entry, cover, delta)
            # No extra wind at collision time. The solver owns the entire connected crown.
            var factor := 1.0
            if solo:
                var gap: float = game.player.global_position.distance_to(shrub.global_position) - shrub.plant.radius
                factor = smoothstep(0.6, 1.6, gap)
            if is_instance_valid(shrub.plant.root):
                factor = 0.0
                if solo:
                    entry.wind_return_time = 0.0
            elif entry.has("wind_return_time"):
                var elapsed: float = entry.wind_return_time + delta
                if solo and elapsed < WIND_RETURN_SECONDS:
                    entry.wind_return_time = elapsed
                    factor *= smoothstep(0.0, WIND_RETURN_SECONDS, elapsed)
                else:
                    entry.erase("wind_return_time")
            var local_state := Vector3(seconds, strength * factor, moisture)
            for material: ShaderMaterial in shrub.weather_materials.values():
                material.set_shader_parameter("weather", local_state)
