extends Node

const PINTURA := preload("res://codigo/apresentacao/baliza_ponte.gdshader")
const ALCANCE := 1.8

var _campanha: Variant
var _guarda: MeshInstance3D
var _pintura := ShaderMaterial.new()

static func aplicavel(campanha: Node, trecho: Rect2, ponte: Rect2) -> bool:
	if campanha == null or campanha.get_script() == null:
		return false
	if campanha.get_script().resource_path != "res://codigo/sistema/expedition_campaign.gd":
		return false
	return trecho.position.x <= ponte.position.x + ALCANCE or trecho.end.x >= ponte.end.x - ALCANCE

func instalar(campanha: Node, guarda: MeshInstance3D, ponte: Rect2) -> void:
	_campanha = campanha
	_guarda = guarda
	_pintura.shader = PINTURA
	_pintura.set_shader_parameter("extremos_x", Vector2(ponte.position.x, ponte.end.x))
	_pintura.set_shader_parameter("alcance", ALCANCE)
	guarda.add_child(self)

func _ready() -> void:
	_atualizar()

func _process(_delta: float) -> void:
	_atualizar()

func _atualizar() -> void:
	var solo: bool = _campanha.authoritative and _campanha.network != null and not _campanha.network.active
	if solo and _guarda.material_overlay == null:
		_guarda.material_overlay = _pintura
	elif not solo and _guarda.material_overlay == _pintura:
		_guarda.material_overlay = null
