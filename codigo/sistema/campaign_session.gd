extends "res://codigo/sistema/survival_session.gd"
## Persistent progression for the same protagonist; no implicit filesystem reads.

const EXTRA_KINDS := ["cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop"]
const SKILLS := {
	"combat_1": {"tree": "combat", "title": "Golpe firme", "description": "+5 de dano corpo a corpo.", "cost": 8, "prerequisite": "", "manual": ""},
	"combat_2": {"tree": "combat", "title": "Desequilíbrio", "description": "+1 de pressão de derrubada.", "cost": 14, "prerequisite": "combat_1", "manual": ""},
	"combat_special": {"tree": "combat", "title": "Finalização", "description": "Finalização em 0,65 s em vez de 1 s.", "cost": 0, "prerequisite": "", "manual": "manual_combat"},
	"stealth_1": {"tree": "stealth", "title": "Passo leve", "description": "Ruído multiplicado por 0,8.", "cost": 8, "prerequisite": "", "manual": ""},
	"stealth_2": {"tree": "stealth", "title": "Sombra baixa", "description": "Alcance de visão agachado multiplicado por 0,8.", "cost": 14, "prerequisite": "stealth_1", "manual": ""},
	"stealth_special": {"tree": "stealth", "title": "Execução silenciosa", "description": "Execução furtiva em 0,7 s em vez de 1,1 s.", "cost": 0, "prerequisite": "", "manual": "manual_stealth"},
	"survival_1": {"tree": "survival", "title": "Racionamento", "description": "Consumo das necessidades multiplicado por 0,8.", "cost": 8, "prerequisite": "", "manual": ""},
	"survival_2": {"tree": "survival", "title": "Recuperação", "description": "+0,15 de cura natural por segundo.", "cost": 14, "prerequisite": "survival_1", "manual": ""},
	"survival_special": {"tree": "survival", "title": "Resistência", "description": "Progressão da infecção multiplicada por 0,8.", "cost": 0, "prerequisite": "", "manual": "manual_survival"},
	"workshop_1": {"tree": "workshop", "title": "Conservação", "description": "Desgaste das armas multiplicado por 0,8.", "cost": 8, "prerequisite": "", "manual": ""},
	"workshop_2": {"tree": "workshop", "title": "Recarga treinada", "description": "Tempo de recarga multiplicado por 0,85.", "cost": 14, "prerequisite": "workshop_1", "manual": ""},
	"workshop_special": {"tree": "workshop", "title": "Reparo econômico", "description": "Reparo custa uma sucata em vez de duas.", "cost": 0, "prerequisite": "", "manual": "manual_workshop"},
}
const SPECIALS := {"manual_combat": "combat_special", "manual_stealth": "stealth_special", "manual_survival": "survival_special", "manual_workshop": "workshop_special"}

var infection: float = 0.0
var immunity_minutes: float = 0.0
var permadead: bool = false
var elapsed_minutes: float = 0.0
var xp: int = 0
var skills: Dictionary = {}
## Unspent outing seconds toward the next survival point.
var survival_seconds: float = 0.0

func award_xp(source: String, amount: int = 1) -> void:
	if permadead or source not in ["explore", "discovery", "survival", "combat"] or amount <= 0:
		return
	xp += mini(amount, 1) if source == "combat" else amount

func has_skill(id: String) -> bool:
	return skills.get(id, false) == true

func buy_skill(id: String) -> bool:
	if permadead or not SKILLS.has(id) or has_skill(id):
		return false
	var skill: Dictionary = SKILLS[id]
	if skill.manual != "" or xp < skill.cost or (skill.prerequisite != "" and not has_skill(skill.prerequisite)):
		return false
	xp -= skill.cost
	skills[id] = true
	return true

func study_manual(kind: String) -> bool:
	if permadead or not in_shelter or not SPECIALS.has(kind) or stash[kind] <= 0 or has_skill(SPECIALS[kind]):
		return false
	stash[kind] -= 1
	skills[SPECIALS[kind]] = true
	return true

func reload_duration() -> float:
	return super.reload_duration() * (0.85 if has_skill("workshop_2") else 1.0)

func repair_weapon(kind: String) -> bool:
	var cost := 1 if has_skill("workshop_special") else 2
	if permadead or not in_shelter or stash.scrap < cost or kind not in ["firearm", "melee"]:
		return false
	if (firearm_durability if kind == "firearm" else melee_durability) >= 100.0:
		return false
	stash.scrap -= cost
	if kind == "firearm":
		firearm_durability = 100.0
	else:
		melee_durability = 100.0
	return true

func tick(delta: float) -> void:
	if permadead or not is_finite(delta) or delta <= 0.0:
		return
	if infection > 0.0 and (infection >= 100.0 or health <= 0.0):
		permadead = true
		health = 0.0
		return
	if not in_shelter or resting or infection > 0.0 or immunity_minutes > 0.0:
		minute = fposmod(minute + delta * 1.5, 1440.0)
		elapsed_minutes += delta * 1.5
		immunity_minutes = maxf(0.0, immunity_minutes - delta * 1.5)
	if not in_shelter:
		survival_seconds += delta
		var points := int(floorf(survival_seconds / 30.0))
		if points > 0:
			award_xp("survival", points)
			survival_seconds = fposmod(survival_seconds, 30.0)
		var drain := 0.8 if has_skill("survival_1") else 1.0
		hunger = maxf(0.0, hunger - delta * 0.10 * drain)
		thirst = maxf(0.0, thirst - delta * 0.16 * drain)
		if infection <= 0.0 and hunger > 50.0 and thirst > 50.0:
			health = minf(100.0, health + delta * (0.40 if has_skill("survival_2") else 0.25))
	elif resting and infection <= 0.0:
		health = minf(100.0, health + delta * 2.0)
	if hunger <= 0.0 or thirst <= 0.0:
		health = maxf(0.0, health - delta * 0.8)
	if infection > 0.0:
		infection = minf(100.0, infection + delta * 0.035 * (0.8 if has_skill("survival_special") else 1.0))
		health = maxf(0.0, health - delta * 0.10)
		if infection >= 100.0 or health <= 0.0:
			permadead = true
			health = 0.0


func try_infect(roll: float) -> bool:
	if permadead or infection > 0.0 or immunity_minutes > 0.0 or not is_finite(roll) or roll >= 0.35:
		return false
	infection = 1.0
	return true

func consume(kind: String) -> bool:
	if permadead:
		return false
	if kind != "cure":
		return super.consume(kind)
	var source: Dictionary = stash if in_shelter else inventory
	if infection <= 0.0 or source.cure <= 0:
		return false
	source.cure -= 1
	infection = 0.0
	immunity_minutes = 4320.0
	return true

func begin_outing() -> void:
	if not permadead:
		super.begin_outing()

func return_home() -> void:
	if not permadead:
		super.return_home()

func upgrade_handling() -> bool:
	return false if permadead else super.upgrade_handling()

const BASE_SCRIPT = preload("res://codigo/sistema/survival_session.gd")
const CAMPAIGN_FIELDS := ["inventory", "stash", "xp", "skills", "infection", "immunity_minutes", "permadead", "elapsed_minutes", "survival_seconds"]

## Build the old envelope on a detached BASE instance, never on our extended bags.
func to_dict() -> Dictionary:
	var base = BASE_SCRIPT.new()
	for field in STATE_FIELDS:
		var value = get(field)
		if field in ["inventory", "stash"]:
			var counts: Dictionary = {}
			for kind in KINDS:
				counts[kind] = value.get(kind)
			base.set(field, counts)
		else:
			base.set(field, value.duplicate(true) if value is Dictionary else value)
	var campaign: Dictionary = {}
	for field in CAMPAIGN_FIELDS:
		var value = get(field)
		if field in ["inventory", "stash"]:
			var counts: Dictionary = {}
			for kind in EXTRA_KINDS:
				counts[kind] = value.get(kind)
			campaign[field] = counts
		else:
			campaign[field] = value.duplicate(true) if value is Dictionary else value
	return {"model": "campaign_session", "version": 2, "base": base.to_dict(), "campaign": campaign}

func _valid_extra_counts(value: Variant) -> bool:
	if not value is Dictionary or value.size() != EXTRA_KINDS.size():
		return false
	for kind in EXTRA_KINDS:
		if not _whole_between(value.get(kind), 0.0, MAX_JSON_INTEGER):
			return false
	return true

## Validate both supported envelopes without modifying live state.
func _valid_document(document: Variant) -> bool:
	if not document is Dictionary:
		return false
	var base = BASE_SCRIPT.new()
	if document.get("model") == "survival_session":
		return base._valid_document(document)
	if document.size() != 4 or document.get("model") != "campaign_session" or not _whole_between(document.get("version"), 2.0, 2.0):
		return false
	if not base._valid_document(document.get("base")):
		return false
	var campaign = document.get("campaign")
	if not campaign is Dictionary or campaign.size() != CAMPAIGN_FIELDS.size():
		return false
	for field in CAMPAIGN_FIELDS:
		if not campaign.has(field):
			return false
	if not _valid_extra_counts(campaign.inventory) or not _valid_extra_counts(campaign.stash):
		return false
	var total := 0.0
	for count in document.base.state.inventory.values():
		total += float(count)
	for count in campaign.inventory.values():
		total += float(count)
	if total > 8.0 or not _whole_between(campaign.xp, 0.0, MAX_JSON_INTEGER):
		return false
	if not _number_between(campaign.infection, 0.0, 100.0) or typeof(campaign.permadead) != TYPE_BOOL:
		return false
	for field in ["immunity_minutes", "elapsed_minutes", "survival_seconds"]:
		if not _number_between(campaign[field], 0.0, MAX_JSON_INTEGER):
			return false
	if float(campaign.survival_seconds) >= 30.0:
		return false
	if campaign.permadead and float(document.base.state.health) != 0.0:
		return false
	if not campaign.skills is Dictionary:
		return false
	for id in campaign.skills:
		if not id is String or not SKILLS.has(id) or typeof(campaign.skills[id]) != TYPE_BOOL:
			return false
		var prerequisite: String = SKILLS[id].prerequisite
		if campaign.skills[id] and prerequisite != "" and not campaign.skills.get(prerequisite, false):
			return false
	return true

func apply_dict(data: Dictionary) -> Error:
	if not _valid_document(data):
		return ERR_INVALID_DATA
	# Validation completes before mutation. The temporary model handles legacy integer conversion.
	var base = BASE_SCRIPT.new()
	var legacy: bool = data.model == "survival_session"
	var error: Error = base.apply_dict(data if legacy else data.base)
	if error != OK:
		return error
	for field in STATE_FIELDS:
		var value = base.get(field)
		set(field, value.duplicate(true) if value is Dictionary else value)
	var defaults = get_script().new() if legacy else null
	for field in CAMPAIGN_FIELDS:
		if field in ["inventory", "stash"]:
			var target: Dictionary = get(field)
			for kind in EXTRA_KINDS:
				target[kind] = 0 if legacy else int(data.campaign[field][kind])
		else:
			var value = defaults.get(field) if legacy else data.campaign[field]
			set(field, value.duplicate(true) if value is Dictionary else value)
	return OK

## Own writer keeps exact fractional progression as well as the base sidecar policy.
func save_to(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var document := to_dict()
	if not _valid_document(document):
		return ERR_INVALID_DATA
	var temporary := path + ".tmp"
	if FileAccess.file_exists(temporary) or DirAccess.dir_exists_absolute(temporary):
		return ERR_ALREADY_EXISTS
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(document, "", true, true))
	file.flush()
	var error := file.get_error()
	file.close()
	if error != OK:
		_discard_temporary(temporary)
		return error
	error = DirAccess.rename_absolute(temporary, path)
	if error != OK:
		_discard_temporary(temporary)
	return error

func load_from(path: String) -> Error:
	return super.load_from(path)

func _init() -> void:
	for kind in EXTRA_KINDS:
		inventory[kind] = 0
		stash[kind] = 0

func bag_count() -> int:
	var total := super.bag_count()
	for kind in EXTRA_KINDS:
		total += inventory[kind]
	return total

func collect(id: String, kind: String) -> bool:
	if permadead or id.is_empty() or (kind not in KINDS and kind not in EXTRA_KINDS) or collected.has(id) or bag_count() >= capacity:
		return false
	inventory[kind] += 1
	collected[id] = true
	return true

func deposit() -> void:
	if permadead:
		return
	super.deposit()
	for kind in EXTRA_KINDS:
		stash[kind] += inventory[kind]
		inventory[kind] = 0

func die() -> void:
	# This path is ordinary combat death. Disease death is decided by tick(),
	# before rescue, and retained through permadead. Infection alone is not fatal.
	if infection >= 100.0:
		permadead = true
		health = 0.0
	if permadead:
		return
	super.die()
	for kind in EXTRA_KINDS:
		inventory[kind] = 0
	health = 30.0
