extends SceneTree
var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
    run.call_deferred()

func check(ok: bool, label: String) -> void:
    (passed if ok else failed).append(label)
    print(("PASS " if ok else "FAIL ") + label)

func run() -> void:
    var game = load("res://cenas/principal/expedition_campaign.tscn").instantiate()
    game.automatic_persistence = false
    game.start_in_developer_mode = false
    game.seed_override = 17321
    root.add_child(game)
    current_scene = game
    var city: Rect2 = game.campaign.layout.city
    var spot := Vector2(city.end.x + 192.0, city.get_center().y)
    game.player.global_position = Vector3(spot.x,game.campaign.layout.height_at(spot)+0.02,spot.y)
    game.campaign.set_position(game.local_identity, game.player.global_position)
    game.refresh_stream(true)
    var world = game.environment_stream
    var weather = game.foliage_weather
    var field = world.grass_fields.values()[0]
    var shrub = world.shrub_fields.values()[0][0]
    check(field.detail.multimesh.instance_count > 0 and field._detail_slots.size() <= field.poses.size(), "capim complementar em lotes esparsos")
    var mat = field.detail.material_override
    check(mat.get_shader_parameter("pigment") != null and mat.get_shader_parameter("arm") != null and mat.get_shader_parameter("relief") != null, "texturas de cor, superfície e relevo")
    game.water_rain = 1.0
    game._update_grass_contact(0.1)
    var state: Vector3 = mat.get_shader_parameter("weather")
    check(state.z > 0.0 and state == field.material_override.get_shader_parameter("weather"), "chuva da campanha chega às duas camadas")
    game.paused = true
    game._update_grass_contact(0.5)
    check(state == mat.get_shader_parameter("weather"), "pausa congela tempo e umidade")
    game.paused = false
    game.player.global_position = shrub.global_position
    for i in 12:
        weather.advance(game, 0.05, 1.0, 1.0)
    check(shrub.sight.fade > 0.77 and shrub.sight.bounds.size.y > 0.61, "arbusto natural libera a visão no solo comum")
    var leaf = shrub.weather_materials.values().back()
    check(leaf.get_shader_parameter("weather").y == 0.0, "contato próximo tem prioridade sobre o vento")
    game.player.global_position += Vector3.RIGHT * 10.0
    weather.advance(game, 0.05, 1.0, 0.0)
    check(shrub.sight.fade > 0.0 and shrub.sight.fade < 0.78, "recuperação é gradual")
    for i in 7:
        weather.advance(game, 0.05, 1.0, 0.0)
    check(shrub.sight.fade == 0.0 and leaf.get_shader_parameter("weather").y > 0.75, "retorno da opacidade e do vento após saída")
    check(weather.moisture > 0.0 and weather.moisture < 0.25, "secagem gradual após chuva")
    weather.advance(game, 12.0, 0.15, 0.0)
    check(weather.moisture == 0.0, "fim da secagem")
    game.water_rain = 1.0
    game._update_grass_contact(0.05)
    check(weather.moisture > 0.0, "novo ciclo de chuva")
    game.water_rain = 0.12
    for i in 9:
        game._update_grass_contact(0.05)
    check(is_equal_approx(weather.moisture, 0.12) and is_equal_approx(world.water_fx.rain, weather.moisture), "mesma chuva parcial para água e folhagem")
    check(is_equal_approx(leaf.get_shader_parameter("weather").z, weather.moisture), "umidade alcança a copa")
    game.water_rain = 0.0
    game._update_grass_contact(0.05)
    check(world.water_fx.rain == 0.0 and weather.moisture > 0.0 and weather.moisture < 0.12, "superfície continua úmida depois da chuva")
    game.free()
    print("RESULT ", JSON.stringify({"passed":passed,"failed":failed}))
    quit(0 if failed.is_empty() else 1)
