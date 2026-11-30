extends RefCounted
## Fonte de verdade dos assets 3D aprovados para integracao na campanha.
## Os .asset.json da biblioteca tem schema inconsistente e nenhum marca aprovacao,
## entao a aprovacao e fixada por SHA-256 no manifesto autoral.

const MANIFEST := "res://assets/3d/mapas/landmark_manifest.json"

static var _cache: Dictionary = {}

static func entries() -> Array:
	if _cache.is_empty():
		_cache = _read()
	return _cache.get("entries", [])

static func entry(asset_id: String) -> Dictionary:
	for item: Dictionary in entries():
		if str(item.get("id", "")) == asset_id:
			return item
	return {}

static func _read() -> Dictionary:
	if not FileAccess.file_exists(MANIFEST):
		push_error("Manifesto de marcos ausente: " + MANIFEST)
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("Manifesto de marcos nao e um objeto JSON: " + MANIFEST)
		return {}
	return parsed

## Confere o SHA-256 gravado no manifesto contra o arquivo no disco.
## Falha de hash e erro real, nao aviso: um asset trocado nao pode entrar no jogo.
static func verify(asset_id: String) -> bool:
	var item := entry(asset_id)
	if item.is_empty():
		push_error("Marco nao listado no manifesto: " + asset_id)
		return false
	var model := str(item.get("model", ""))
	if not FileAccess.file_exists(model):
		push_error("Modelo do marco nao existe no disco: " + model)
		return false
	var expected := str(item.get("sha256", ""))
	var actual := FileAccess.get_sha256(model)
	if actual != expected:
		push_error("SHA-256 divergente para %s: manifesto %s, disco %s" % [asset_id, expected, actual])
		return false
	return true

## Altura em metros no eixo Y do Godot: o manifesto grava Z-up (Blender).
static func height_m(asset_id: String) -> float:
	var dims: Variant = entry(asset_id).get("dimensions_m_z_up", [])
	if typeof(dims) != TYPE_ARRAY or dims.size() < 3:
		return 0.0
	return float(dims[2])
