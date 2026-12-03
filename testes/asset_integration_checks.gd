extends SceneTree
## Integracao dos assets 3D aprovados na campanha: manifesto, colocacao deterministica,
## indexacao por chunk, colisao, escala em metros e residencia no streaming.
## Protocolo: RESULT JSON, como main_survival_checks.gd.

const Manifest = preload("res://codigo/mundo/landmark_manifest.gd")

var passed: Array[String] = []
var failed: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)

func _run() -> void:
	create_timer(180.0).timeout.connect(func(): push_error("ASSET INTEGRATION TIMEOUT"); quit(1))
	_manifesto()
	var layout := _layout()
	if layout != null:
		_colocacao(layout)
		_indexacao(layout)
		_serializacao(layout)
		for asset_id: String in ["torre_agua", "mercearia_sovietica", "passarela_metalica"]:
			await _residencia(layout, asset_id)
		await _footbridge_physics_checks(layout)
	_compatibilidade()
	_passarela()
	_travessias_livres()
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)

## A semente 12345 não gera rio, então só exercitaria o ramo negativo da passarela.
## O rio é opcional (60% das sementes), então procura uma que o produza em vez de
## fixar um número: a cobertura não pode depender de sorte.
## Marcos são conteúdo novo de geração, então pertencem à v4. Um save v3 precisa
## continuar regenerando o mesmo mundo que tinha: campaign_state.gd:1057 compara o
## layout regenerado com o salvo via _equivalent(), que exige dicionários de mesmo
## tamanho — serializar "landmarks" em v3 rejeitaria todo save anterior.
## Grama alta e arbustos são sorteados por chunk via _grass_site_clear(), que conhece
## ruas e building_at() mas não conhecia marcos: sem isto a vegetação nascia
## atravessando a base da torre. landmark_at() é o contrato que fecha isso.
func _exclusao_vegetacao(layout: RefCounted, landmark: Dictionary) -> void:
	var id := str(landmark.get("id", ""))
	var pos: Vector3 = landmark.position
	var centro := Vector2(pos.x, pos.z)
	var achado: Dictionary = layout.landmark_at(centro)
	check(not achado.is_empty() and str(achado.get("id", "")) == id,
		"landmark_at encontra o marco no próprio centro: " + id)
	var footprint: Vector2 = achado.get("footprint", Vector2.ZERO)
	check(footprint.x > 0.5 and footprint.y > 0.5, "marco tem footprint em metros para excluir vegetação: " + id)
	check(layout.landmark_at(centro + Vector2(600, 600)).is_empty(),
		"landmark_at não encontra nada longe do marco: " + id)

func _compatibilidade() -> void:
	var modelo: GDScript = load("res://codigo/mundo/world_layout.gd")
	for version: int in [1, 2, 3]:
		var antigo: RefCounted = modelo.new()
		antigo.generate(17321, version)
		check(antigo.landmarks.is_empty(), "geração v%d não coloca marcos novos" % version)
		check(not antigo.to_dict().has("landmarks"), "geração v%d não serializa marcos, preservando saves antigos" % version)
	var anterior: RefCounted = modelo.new()
	anterior.generate(17321, 4)
	check(anterior.landmarks.map(func(marco: Dictionary): return marco.id) == ["torre_agua"],
		"geração v4 preserva a torre como seu único marco")
	check(anterior.to_dict().has("landmarks"), "geração v4 serializa marcos")
	var atual: RefCounted = modelo.new()
	atual.generate(17321)
	check(atual.generation_version == 6, "nova campanha usa a geração v%d" % atual.generation_version)
	var v5: RefCounted = modelo.new()
	v5.generate(17321, 5)
	check(v5.landmarks.map(func(marco: Dictionary): return marco.id) == ["torre_agua", "mercearia_sovietica"],
		"geração v5 preserva torre e mercearia sem acrescentar a passarela")
	check(anterior.landmarks.size() == 1 and v5.landmarks.has(anterior.landmarks[0]),
		"geração v5 preserva a posição da torre da v4")
	check(atual.landmarks.slice(0, v5.landmarks.size()) == v5.landmarks, "geração v6 preserva as posições dos marcos da v5")
	check(atual.to_dict().has("landmarks"), "geração v6 serializa marcos")

func _footbridge_physics_checks(layout: RefCounted) -> void:
	var crossing: Dictionary = {}
	for entry: Dictionary in layout.crossings:
		if entry.type == "footbridge":
			crossing = entry
			break
	check(not crossing.is_empty(), "campaign generates the metal footbridge crossing")
	if crossing.is_empty():
		return
	var stream: Node3D = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	var body := CharacterBody3D.new()
	body.floor_snap_length = 0.4
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.7
	collider.shape = capsule
	collider.position.y = 0.85
	body.add_child(collider)
	root.add_child(body)
	var center: Vector2 = crossing.rect.get_center()
	var at := Vector3(center.x, 0.0, center.y)
	stream.refresh(at, true)
	await physics_frame
	await physics_frame
	var west := at - Vector3(11.0, 0.0, 0.0)
	var east := at + Vector3(11.0, 0.0, 0.0)
	body.position = west + Vector3.UP * 0.1
	body.velocity = Vector3.ZERO
	check(await _walk_footbridge(body, at + Vector3.UP * 0.8), "survivor capsule climbs the west ramp onto the metal deck")
	check(await _walk_footbridge(body, east), "survivor capsule descends the east ramp onto the opposite bank")
	check(await _walk_footbridge(body, west), "survivor capsule returns across the complete footbridge from the east")
	body.position = west + Vector3(0.0, 0.1, 8.0)
	body.velocity = Vector3.ZERO
	for frame in range(120):
		await physics_frame
		body.velocity.x = 8.0
		body.velocity.y -= 18.0 / 60.0
		body.move_and_slide()
	check(body.position.x < at.x - 4.0 and absf(body.position.y) < 0.1, "drainage channel blocks the capsule beside the footbridge")
	var water_point := at + Vector3(0.0, 0.0, 8.0)
	var ray := PhysicsRayQueryParameters3D.create(water_point - Vector3.UP * 0.05, water_point - Vector3.UP, 1)
	ray.hit_from_inside = false
	var bed: Dictionary = stream.get_world_3d().direct_space_state.intersect_ray(ray)
	check(not bed.is_empty() and absf(bed.position.y + 0.65) < 0.03, "the streamed channel has a recessed bed below the water")
	body.free()
	stream.free()

func _walk_footbridge(body: CharacterBody3D, target: Vector3) -> bool:
	for frame in range(250):
		await physics_frame
		var direction := Vector2(target.x - body.position.x, target.z - body.position.z)
		if direction.length() < 0.18 and absf(body.position.y - target.y) < 0.18:
			body.velocity = Vector3.ZERO
			return true
		var pace := direction.limit_length(1.0) * 6.0
		body.velocity = Vector3(pace.x, body.velocity.y - 18.0 / 60.0, pace.y)
		body.move_and_slide()
	print("WALK BLOCKED feet=%s target=%s" % [body.position, target])
	return false

func _passarela() -> void:
	for seed_value in range(1, 25):
		var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
		layout.generate(seed_value)
		var channels: Array = layout.water.filter(func(body: Dictionary): return body.type == "drainage_channel")
		var crossings: Array = layout.crossings.filter(func(crossing: Dictionary): return crossing.type == "footbridge")
		check(channels.size() == 1 and crossings.size() == 1, "canal e travessia únicos na semente %d" % seed_value)
		if channels.size() != 1 or crossings.size() != 1:
			continue
		var channel: Dictionary = channels[0]
		var crossing: Dictionary = crossings[0]
		var center: Vector2 = channel.rect.get_center()
		check(channel.rect.size.x == 8.0 and crossing.water == channel.id and crossing.rect.get_center() == center
			and layout.landmark_at(center).get("id") == crossing.id and layout.passable(center)
			and not layout.passable(center + Vector2(0.0, 8.0)),
			"passarela ocupa o vão de 8 m e deixa o canal intransitável fora do tabuleiro na semente %d" % seed_value)

## Travessias são rotas de gameplay. Nenhum marco pode ocupar uma, senão a cápsula do
## jogador não atravessa — foi exatamente assim que a passarela no vau reprovou.
func _travessias_livres() -> void:
	var verificados := 0
	for seed_value in range(1, 12):
		var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
		layout.generate(seed_value)
		if layout.crossings.is_empty():
			continue
		verificados += 1
		var bloqueadas := 0
		for landmark: Dictionary in layout.landmarks:
			var pos: Vector3 = landmark.position
			var footprint: Vector2 = landmark.get("footprint", Vector2(6, 6))
			var rect := Rect2(Vector2(pos.x, pos.z) - footprint * 0.5, footprint).grow(1.0)
			for crossing: Dictionary in layout.crossings:
				if crossing.rect.intersects(rect) and not (crossing.type == "footbridge" and crossing.id == landmark.id):
					bloqueadas += 1
		check(bloqueadas == 0, "nenhum marco bloqueia travessia na semente %d" % seed_value)
	check(verificados > 0, "invariante de travessia livre exercitado em sementes com travessias")

func _manifesto() -> void:
	var entries: Array = Manifest.entries()
	check(entries.size() == 3, "manifesto lista os três assets aprovados (obtido: %d)" % entries.size())
	for item: Dictionary in entries:
		var id := str(item.get("id", ""))
		check(FileAccess.file_exists(str(item.get("model", ""))), "modelo presente no disco: " + id)
		check(Manifest.verify(id), "sha256 do manifesto confere com o disco: " + id)
		check(Manifest.height_m(id) > 0.5, "altura em metros declarada no manifesto: " + id)

func _layout() -> RefCounted:
	var layout: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	layout.generate(12345)
	check(layout.landmarks.size() >= 1, "layout gera marcos integrados (obtido: %d)" % layout.landmarks.size())
	return layout

func _colocacao(layout: RefCounted) -> void:
	var by_asset := {}
	for landmark: Dictionary in layout.landmarks:
		by_asset[str(landmark.get("asset_id", ""))] = landmark
	check(by_asset.has("torre_agua"), "torre de agua e um marco permanente do mundo")
	check(by_asset.has("mercearia_sovietica"), "mercearia soviética é um marco permanente do mundo")
	check(by_asset.has("passarela_metalica"), "passarela metálica é um marco permanente do mundo")
	if by_asset.has("mercearia_sovietica"):
		var pos: Vector3 = by_asset.mercearia_sovietica.position
		var front := Vector2(pos.x, pos.z + 5.43)
		check(layout.landmark_at(front).get("id", "") == "mercearia_sovietica",
			"exclusão de vegetação cobre a escada adiante do pivô da mercearia")
	for landmark: Dictionary in layout.landmarks:
		var id := str(landmark.get("id", ""))
		var pos: Vector3 = landmark.get("position", Vector3.ZERO)
		check(Manifest.entry(str(landmark.get("asset_id", ""))).size() > 0, "marco referencia asset do manifesto: " + id)
		check(layout.bounds.grow(-8.0).has_point(Vector2(pos.x, pos.z)), "marco dentro dos limites do mapa: " + id)
		check(absf(pos.y - layout.height_at(Vector2(pos.x, pos.z))) < 0.01, "marco apoiado na altura do terreno: " + id)
		_exclusao_vegetacao(layout, landmark)
	var replays: RefCounted = load("res://codigo/mundo/world_layout.gd").new()
	replays.generate(12345)
	check(replays.landmarks.size() == layout.landmarks.size(), "mesma semente reproduz os mesmos marcos")
	if replays.landmarks.size() == layout.landmarks.size():
		var identicos := true
		for i in range(layout.landmarks.size()):
			if Vector3(layout.landmarks[i].position).distance_to(Vector3(replays.landmarks[i].position)) > 0.001:
				identicos = false
		check(identicos, "colocacao dos marcos e deterministica, nao aleatoria por execucao")

func _indexacao(layout: RefCounted) -> void:
	var indexados := 0
	for landmark: Dictionary in layout.landmarks:
		var pos: Vector3 = landmark.position
		var key: Vector2i = layout.chunk_key(Vector2(pos.x, pos.z))
		for encontrado: Dictionary in layout.chunk_data(key).get("landmarks", []):
			if str(encontrado.get("id", "")) == str(landmark.get("id", "")):
				indexados += 1
	check(indexados == layout.landmarks.size(),
		"todo marco e indexado no chunk da sua posicao (%d de %d)" % [indexados, layout.landmarks.size()])
	check(layout.chunk_data(Vector2i(9999, 9999)).has("landmarks"), "chunk vazio expoe lista de marcos vazia")

func _serializacao(layout: RefCounted) -> void:
	var data: Dictionary = layout.to_dict()
	check(data.has("landmarks"), "to_dict serializa os marcos para o save")
	if data.has("landmarks"):
		check(Array(data["landmarks"]).size() == layout.landmarks.size(), "save preserva a contagem de marcos")

func _residencia(layout: RefCounted, asset_id: String) -> void:
	var stream: Node3D = load("res://codigo/sistema/streamed_environment.gd").new()
	stream.layout = layout
	root.add_child(stream)
	var alvo: Dictionary = {}
	for landmark: Dictionary in layout.landmarks:
		if str(landmark.get("asset_id", "")) == asset_id:
			alvo = landmark
			break
	if alvo.is_empty():
		check(false, "marco localizado para o teste de residencia: " + asset_id)
		stream.queue_free()
		return
	var pos: Vector3 = alvo.position
	var key: Vector2i = layout.chunk_key(Vector2(pos.x, pos.z))
	if asset_id == "mercearia_sovietica":
		stream.refresh(pos + Vector3(layout.CHUNK * 2.0, 0.0, 0.0), true)
		check(not stream.chunks.has(key) and stream._pending_landmark_paths.has(asset_id),
			"aproximação inicia leitura da mercearia antes de seu chunk entrar no raio")
	stream.refresh(pos, true)
	await process_frame
	await process_frame
	var chunk: Node3D = stream.chunks.get(key)
	check(chunk != null, "chunk do marco foi construido pelo streaming")
	if chunk == null:
		stream.queue_free()
		return
	var no: Node = chunk.get_node_or_null(NodePath(str(alvo.get("node_name", "Landmark"))))
	check(no != null, "marco instanciado como no do chunk: " + str(alvo.get("id", "")))
	if no == null:
		stream.queue_free()
		return
	var corpos := _count_static_bodies(no)
	check(corpos > 0, "marco tem colisao StaticBody3D (obtido: %d)" % corpos)
	check(_all_layer_one(no), "colisao do marco fica na layer 1 do mundo estatico")
	var altura := _aabb_height(no)
	var esperada := Manifest.height_m(str(alvo.get("asset_id", "")))
	check(absf(altura - esperada) < maxf(1.0, esperada * 0.2),
		"marco entra em escala real de metros (altura %.2f m, manifesto %.2f m)" % [altura, esperada])
	var distant: Vector2 = layout.bounds.position + Vector2.ONE * layout.CHUNK
	stream.refresh(Vector3(distant.x, 0.0, distant.y), true)
	await process_frame
	check(not stream.chunks.has(key), "chunk do marco e liberado quando sai do raio de streaming")
	stream.refresh(pos, true)
	await process_frame
	await process_frame
	var reconstruido: Node3D = stream.chunks.get(key)
	check(reconstruido != null and reconstruido.get_node_or_null(NodePath(str(alvo.get("node_name", "Landmark")))) != null,
		"marco volta a existir quando o chunk retorna ao raio de streaming")
	stream.queue_free()

func _count_static_bodies(no: Node) -> int:
	var total := 0
	if no is StaticBody3D:
		total += 1
	for filho in no.get_children():
		total += _count_static_bodies(filho)
	return total

func _all_layer_one(no: Node) -> bool:
	if no is StaticBody3D and no.collision_layer != 1:
		return false
	for filho in no.get_children():
		if not _all_layer_one(filho):
			return false
	return true

func _aabb_height(no: Node3D) -> float:
	var caixa := AABB()
	var achou := false
	var pilha: Array[Node] = [no]
	while not pilha.is_empty():
		var atual: Node = pilha.pop_back()
		if atual is VisualInstance3D:
			var local: AABB = atual.get_aabb()
			var global: AABB = atual.global_transform * local
			caixa = global if not achou else caixa.merge(global)
			achou = true
		for filho in atual.get_children():
			pilha.append(filho)
	return caixa.size.y if achou else 0.0
