extends RefCounted
## One explicitly owned survivor. Construction never reads the filesystem.
## Equipped weapon dictionaries are separate from the twelve carried item units.

const KINDS: Array[String] = ["food", "water", "medicine", "scrap", "ammo", "cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop", "radio", "paper", "pencil", "pen", "map", "bed"]
const MAX_JSON_INTEGER: float = 9007199254740991.0

var inventory: Dictionary = {}
var stash: Dictionary = {}
var capacity: int = 12
var health: float = 100.0
var hunger: float = 100.0
var thirst: float = 100.0
var stamina: float = 100.0
var minute: float = 960.0
var elapsed_minutes: float = 0.0
var infection: float = 0.0
var immunity_minutes: float = 0.0
var permadead: bool = false
var xp: int = 0
## Private progression receipts, never a source of consultable map knowledge.
var exploration_rewards: Dictionary = {}
var _exploration_cell_pattern: RegEx = RegEx.create_from_string("^cell:(0|[1-9][0-9]{0,2}),(0|[1-9][0-9]{0,2})$")
var skills: Dictionary = {}
var in_shelter: bool = false
var shelter_built: bool = false
var storage_level: int = 0
var weapons: Dictionary = {"melee": {}, "firearm": {}}
var radio_on: bool = false
var radio_charge: float = 100.0
var next_weapon_id: int = 1

func _init() -> void:
	for kind: String in KINDS:
		inventory[kind] = 0
		stash[kind] = 0
	inventory.food = 2
	inventory.water = 2
	inventory.medicine = 1
	inventory.ammo = 4
	replace_weapon("melee", "Pé de cabra")
	replace_weapon("firearm", "Pistola")

func bag_count() -> int:
	var total: int = 0
	for kind: String in KINDS:
		total += int(inventory.get(kind, 0))
	return total

func stash_count() -> int:
	var total: int = 0
	for kind: String in KINDS:
		total += int(stash.get(kind, 0))
	return total

func add_item(kind: String, count: int = 1) -> int:
	if permadead or not KINDS.has(kind) or count <= 0:
		return 0
	var accepted: int = mini(count, maxi(0, capacity - bag_count()))
	inventory[kind] += accepted
	return accepted

## Access depends only on carrying the physical object, never shared storage.
func has_map() -> bool:
	return int(inventory.map) > 0

func can_craft_map() -> bool:
	return not permadead and health > 0.0 and inventory.paper > 0 and (inventory.pencil > 0 or inventory.pen > 0) and bag_count() - 1 <= capacity

## Validate the complete net-slot recipe before changing any shared dictionary.
## Paper and the chosen writing tool are both consumed; pencil takes priority.
func craft_map() -> bool:
	if not can_craft_map():
		return false
	var tool: String = "pencil" if inventory.pencil > 0 else "pen"
	inventory.paper -= 1
	inventory[tool] -= 1
	inventory.map += 1
	return true

## An empty external configuration means recipe pending, never a free bed.
## Validate every input before spending anything; stored items are not materials.
func can_craft_bed(recipe: Dictionary) -> bool:
	if recipe.is_empty() or permadead or not health > 0.0:
		return false
	var spent: int = 0
	for kind: Variant in recipe:
		if not kind is String or not KINDS.has(kind) or kind == "bed" or not _whole_between(recipe[kind], 1.0, MAX_JSON_INTEGER):
			return false
		var count: int = int(recipe[kind])
		if int(inventory[kind]) < count:
			return false
		spent += count
	return bag_count() - spent + 1 <= capacity

## The caller owns recipe configuration. Success creates exactly one carried bed.
func craft_bed(recipe: Dictionary) -> bool:
	if not can_craft_bed(recipe):
		return false
	for kind: String in recipe:
		inventory[kind] -= int(recipe[kind])
	inventory.bed += 1
	return true

func has_weapon(kind: String) -> bool:
	return weapons.has(kind) and not weapons[kind].is_empty() and float(weapons[kind].get("durability", 0.0)) > 0.0

func weapon_durability(kind: String) -> float:
	return float(weapons[kind].durability) if has_weapon(kind) else 0.0

## Loot/replacement creates an identity distinct from every earlier local instance.
func replace_weapon(kind: String, title: String = "") -> bool:
	if permadead or not weapons.has(kind) or title.length() > 256 or next_weapon_id >= int(MAX_JSON_INTEGER):
		return false
	weapons[kind] = {"id": "%s-%d" % [kind, next_weapon_id], "title": title if not title.is_empty() else ("Arma corpo a corpo" if kind == "melee" else "Arma de fogo"), "durability": 100.0, "handling": 0}
	next_weapon_id += 1
	return true

## amount is the final resolved wear. Combat can use weapon_wear_scale(action).
## True only for the exact hit that destroys the equipped instance.
func damage_weapon(kind: String, amount: float) -> bool:
	if permadead or not has_weapon(kind) or not is_finite(amount) or amount <= 0.0:
		return false
	weapons[kind].durability = maxf(0.0, float(weapons[kind].durability) - amount)
	if weapons[kind].durability <= 0.0:
		weapons[kind] = {}
		return true
	return false

func repair_cost(kind: String) -> int:
	if not has_weapon(kind):
		return 0
	return int(ceil((100.0 - weapon_durability(kind)) * 0.08 * (0.5 if has_skill("workshop_special") else 1.0)))

func repair_weapon(kind: String) -> bool:
	var cost: int = repair_cost(kind)
	if permadead or not shelter_built or not in_shelter or cost <= 0 or stash.scrap < cost:
		return false
	stash.scrap -= cost
	weapons[kind].durability = 100.0
	return true

func upgrade_handling(kind: String = "firearm") -> bool:
	if permadead or not shelter_built or not in_shelter or not has_weapon(kind) or weapons[kind].handling != 0 or stash.scrap < 4:
		return false
	stash.scrap -= 4
	weapons[kind].handling = 1
	return true

func weapon_handling_scale(kind: String) -> float:
	if not has_weapon(kind) or int(weapons[kind].handling) <= 0:
		return 1.0
	return 1.5 / 2.2 if kind == "firearm" else 0.85

func melee_recovery_duration() -> float:
	return 0.55 * weapon_handling_scale("melee")

func reload_duration() -> float:
	return 2.2 * weapon_handling_scale("firearm") * (0.85 if has_skill("workshop_2") else 1.0)

const STORAGE_CAPACITIES: Array[int] = [24, 40, 64, 96]
const STORAGE_COSTS: Array[int] = [8, 16, 24]

func stash_capacity() -> int:
	return STORAGE_CAPACITIES[storage_level] if shelter_built else 0

func storage_expansion_cost() -> int:
	return STORAGE_COSTS[storage_level] if storage_level < STORAGE_COSTS.size() else 0

func expand_storage() -> bool:
	var cost: int = storage_expansion_cost()
	if permadead or not shelter_built or not in_shelter or cost <= 0 or stash.scrap < cost:
		return false
	stash.scrap -= cost
	storage_level += 1
	return true

## Deterministic KINDS order is also the batch UI's allocation order.
## A stale review is recalculated on confirmation; it never promises reserved slots.
func preview_deposit(selection: Dictionary) -> Dictionary:
	var result: Dictionary = {"accepted": {}, "excess": {}}
	for kind: Variant in selection:
		if not KINDS.has(kind) or not _whole_between(selection[kind], 0.0, MAX_JSON_INTEGER):
			return {"accepted": {}, "excess": {}, "error": ERR_INVALID_DATA}
	var free: int = maxi(0, stash_capacity() - stash_count()) if in_shelter and not permadead else 0
	for kind: String in KINDS:
		var wanted: int = int(selection.get(kind, 0))
		var accepted: int = mini(wanted, mini(int(inventory[kind]), free))
		if accepted > 0:
			result.accepted[kind] = accepted
			free -= accepted
		if wanted > accepted:
			result.excess[kind] = wanted - accepted
	return result

func confirm_deposit(selection: Dictionary) -> Dictionary:
	var result: Dictionary = preview_deposit(selection)
	for kind: String in result.accepted:
		var count: int = result.accepted[kind]
		inventory[kind] -= count
		stash[kind] += count
	return result

func withdraw_item(kind: String, count: int = 1) -> int:
	if permadead or not shelter_built or not in_shelter or not KINDS.has(kind) or count <= 0:
		return 0
	var accepted: int = add_item(kind, mini(count, int(stash[kind])))
	stash[kind] -= accepted
	return accepted

const SKILLS: Dictionary = {
	"combat_counter": {"tree": "combat", "title": "Contra-ataque", "description": "Esquiva perfeita abre contra-ataque pelo golpe normal.", "cost": 8, "prerequisites": [], "manual": ""},
	"combat_push": {"tree": "combat", "title": "Empurrão eficiente", "description": "Empurrar custa menos vigor e derruba andarilhos.", "cost": 8, "prerequisites": [], "manual": ""},
	"combat_wear": {"tree": "combat", "title": "Golpes controlados", "description": "Reduz o desgaste apenas dos golpes comuns.", "cost": 14, "prerequisites": ["combat_counter", "combat_push"], "manual": ""},
	"combat_heavy": {"tree": "combat", "title": "Golpe pesado", "description": "Segurar prepara e soltar desfere um golpe de alto custo.", "cost": 14, "prerequisites": ["combat_counter"], "manual": ""},
	"combat_still": {"tree": "combat", "title": "Mira firme", "description": "Reduz dispersão ao mirar parado, sem aumentar dano.", "cost": 8, "prerequisites": [], "manual": ""},
	"combat_move": {"tree": "combat", "title": "Mira em marcha", "description": "Reduz dispersão andando; correr ainda prejudica muito a mira.", "cost": 14, "prerequisites": ["combat_still"], "manual": ""},
	"combat_recover": {"tree": "combat", "title": "Retomar a mira", "description": "Recupera estabilidade mais rapidamente após o disparo.", "cost": 14, "prerequisites": ["combat_still"], "manual": ""},
	"combat_special": {"tree": "combat", "title": "Finalização", "description": "Execução no chão leva 0,65 s em vez de 1 s.", "cost": 0, "prerequisites": [], "manual": "manual_combat"},
	"stealth_1": {"tree": "stealth", "title": "Passo leve", "description": "Reduz ruído apenas agachado; não abafa disparos.", "cost": 8, "prerequisites": [], "manual": ""},
	"stealth_2": {"tree": "stealth", "title": "Sombra baixa", "description": "Dificulta detecção visual agachado, sem aumentar velocidade.", "cost": 14, "prerequisites": ["stealth_1"], "manual": ""},
	"stealth_special": {"tree": "stealth", "title": "Execução silenciosa", "description": "Execução furtiva leva 0,7 s em vez de 1,1 s.", "cost": 0, "prerequisites": [], "manual": "manual_stealth"},
	"survival_1": {"tree": "survival", "title": "Racionamento", "description": "Fome e sede caem 20% mais devagar; consumo continua manual.", "cost": 8, "prerequisites": [], "manual": ""},
	"survival_2": {"tree": "survival", "title": "Cura natural", "description": "Acelera a cura quando fome e sede estão ambas acima de 50%.", "cost": 14, "prerequisites": ["survival_1"], "manual": ""},
	"survival_effort": {"tree": "survival", "title": "Economia de esforço", "description": "Reduz o vigor gasto ao correr, esquivar e atacar.", "cost": 8, "prerequisites": [], "manual": ""},
	"survival_recovery": {"tree": "survival", "title": "Tomar fôlego", "description": "Acelera a recuperação de vigor somente ao parar.", "cost": 14, "prerequisites": ["survival_effort"], "manual": ""},
	"survival_special": {"tree": "survival", "title": "Resistência", "description": "Infecção progride 20% mais devagar; não concede imunidade.", "cost": 0, "prerequisites": [], "manual": "manual_survival"},
	"workshop_1": {"tree": "workshop", "title": "Conservação", "description": "Reduz desgaste de todas as armas em 20%.", "cost": 8, "prerequisites": [], "manual": ""},
	"workshop_2": {"tree": "workshop", "title": "Recarga treinada", "description": "Reduz tempo de recarga em 15%; não modifica dano ou munição.", "cost": 14, "prerequisites": ["workshop_1"], "manual": ""},
	"workshop_special": {"tree": "workshop", "title": "Reparo econômico", "description": "Reparo proporcional custa metade da sucata, arredondada para cima.", "cost": 0, "prerequisites": [], "manual": "manual_workshop"},
}
const SPECIALS: Dictionary = {"manual_combat": "combat_special", "manual_stealth": "stealth_special", "manual_survival": "survival_special", "manual_workshop": "workshop_special"}

func award_xp(source: String, amount: int = 1) -> void:
	if permadead or source not in ["explore", "discovery", "survival", "combat"] or amount <= 0:
		return
	var accepted: int = mini(amount, 1) if source == "combat" else amount
	xp += mini(accepted, int(MAX_JSON_INTEGER) - xp)

func has_skill(id: String) -> bool:
	return SKILLS.has(id) and skills.get(id, false) == true

## Physical exploration pays once per survivor, independent of carrying a map.
## Return the actual grant; award_xp remains the single unchanged XP policy.
func award_exploration(cell: String, pois: Array[String]) -> int:
	if permadead or health <= 0.0:
		return 0
	var before: int = xp
	var cell_id: String = "cell:" + cell
	if _valid_exploration_reward_id(cell_id) and not exploration_rewards.has(cell_id):
		exploration_rewards[cell_id] = true
		award_xp("explore", 2)
	for poi: String in pois:
		var id: String = "poi:" + poi
		if _valid_exploration_reward_id(id) and not exploration_rewards.has(id):
			exploration_rewards[id] = true
			award_xp("explore", 8)
	return xp - before

func buy_skill(id: String) -> bool:
	if permadead or not SKILLS.has(id) or has_skill(id):
		return false
	var definition: Dictionary = SKILLS[id]
	if not definition.manual.is_empty() or xp < int(definition.cost):
		return false
	for prerequisite: String in definition.prerequisites:
		if not has_skill(prerequisite):
			return false
	xp -= int(definition.cost)
	skills[id] = true
	return true

func study_manual(kind: String) -> bool:
	if permadead or not shelter_built or not in_shelter or not SPECIALS.has(kind) or has_skill(SPECIALS[kind]):
		return false
	# Carrying/looting never unlocks a skill. Delivery and an explicit sheltered
	# study action are both required, and consume exactly one stored manual.
	if int(stash[kind]) <= 0:
		return false
	stash[kind] -= 1
	skills[SPECIALS[kind]] = true
	return true

func effort_cost(action: String) -> float:
	var base: float = float({"attack": 12.0, "normal": 12.0, "heavy": 28.0, "execution": 20.0, "sprint": 10.0, "dodge": 22.0, "push": 18.0}.get(action, 0.0))
	return base * (0.6 if action == "push" and has_skill("combat_push") else 1.0) * (0.8 if has_skill("survival_effort") else 1.0)

func counter_window_duration() -> float:
	return 0.7 if has_skill("combat_counter") else 0.0

func weapon_wear_scale(action: String = "normal") -> float:
	return (0.8 if has_skill("workshop_1") else 1.0) * (0.5 if action == "normal" and has_skill("combat_wear") else 1.0)

func aim_spread_scale(moving: bool, sprinting: bool) -> float:
	if sprinting:
		return 4.5
	if moving:
		return 0.85 if has_skill("combat_move") else 1.5
	return 0.55 if has_skill("combat_still") else 1.0

func stability_recovery_scale() -> float:
	return 1.6 if has_skill("combat_recover") else 1.0

func noise_scale(crouched: bool) -> float:
	return 0.8 if crouched and has_skill("stealth_1") else 1.0

func detection_scale(crouched: bool) -> float:
	return 0.8 if crouched and has_skill("stealth_2") else 1.0

func needs_drain_scale() -> float:
	return 0.8 if has_skill("survival_1") else 1.0

func natural_healing_rate() -> float:
	return 0.4 if has_skill("survival_2") else 0.25

func infection_progress_scale() -> float:
	return 0.8 if has_skill("survival_special") else 1.0

func execution_duration() -> float:
	return 0.65 if has_skill("combat_special") else 1.0

func stealth_execution_duration() -> float:
	return 0.7 if has_skill("stealth_special") else 1.1

## Numeric/boolean snapshot for presentation, not mutable survivor state.
func skill_effects() -> Dictionary:
	return {"combat_counter": counter_window_duration(), "combat_push": effort_cost("push"), "combat_wear": weapon_wear_scale("normal"), "combat_heavy": has_skill("combat_heavy"), "combat_still": aim_spread_scale(false, false), "combat_move": aim_spread_scale(true, false), "combat_recover": stability_recovery_scale(), "combat_special": execution_duration(), "stealth_1": noise_scale(true), "stealth_2": detection_scale(true), "stealth_special": stealth_execution_duration(), "survival_1": needs_drain_scale(), "survival_2": natural_healing_rate(), "survival_effort": effort_cost("sprint"), "survival_recovery": recovery_rate(false), "survival_special": infection_progress_scale(), "workshop_1": weapon_wear_scale("heavy"), "workshop_2": reload_duration(), "workshop_special": has_skill("workshop_special")}

func stamina_limit() -> float:
	var disease_scale: float = 0.2 if infection >= 80.0 else (0.5 if infection >= 35.0 else (0.8 if infection > 0.0 else 1.0))
	return 100.0 * (0.4 + 0.6 * minf(hunger, thirst) / 100.0) * disease_scale

func recovery_rate(moving: bool) -> float:
	var disease_scale: float = 0.25 if infection >= 80.0 else (0.5 if infection >= 35.0 else (0.75 if infection > 0.0 else 1.0))
	return (6.0 if moving else 18.0) * (1.5 if not moving and has_skill("survival_recovery") else 1.0) * (0.5 + 0.5 * minf(hunger, thirst) / 100.0) * disease_scale

func mobility_scale() -> float:
	return 0.3 if infection >= 80.0 else (0.7 if infection >= 35.0 else 1.0)

func infection_stage() -> String:
	if permadead:
		return "dead"
	if infection >= 80.0:
		return "terminal"
	if infection >= 35.0:
		return "severe"
	if infection > 0.0:
		return "initial"
	return "immune" if immunity_minutes > 0.0 else "healthy"

func try_infect(roll: float) -> bool:
	if permadead or infection > 0.0 or immunity_minutes > 0.0 or not _number_between(roll, 0.0, 1.0) or roll >= 0.35:
		return false
	infection = 1.0
	stamina = minf(stamina, stamina_limit())
	return true

const GAME_MINUTES_PER_SECOND: float = 1.5
## 80 -> 100 at 0.1/game-minute leaves 200 game-minutes, never <180.
const INFECTION_PER_MINUTE: float = 0.1
const IMMUNITY_DURATION: float = 4320.0
var survival_seconds: float = 0.0

## The world/actor owns action locks and stamina regeneration. This model owns
## needs/time, and clamps vigor to the needs-dependent limit, never double-recovers.
## Split at disease boundaries so accelerated sleep cannot skip a stage or use
## its previous stage's symptoms across a complete treatment/death interval.
func tick(delta: float, safe_sleep: bool = false) -> void:
	if permadead or not is_finite(delta) or delta <= 0.0 or delta > (MAX_JSON_INTEGER - elapsed_minutes) / GAME_MINUTES_PER_SECOND:
		return
	var remaining: float = delta
	while remaining > 0.0 and not permadead:
		if infection >= 100.0:
			permadead = true
			health = 0.0
			stamina = 0.0
			radio_on = false
			break
		var step: float = remaining
		var boundary: float = 100.0 if infection >= 80.0 else (80.0 if infection >= 35.0 else 35.0)
		var progression: float = GAME_MINUTES_PER_SECOND * INFECTION_PER_MINUTE * infection_progress_scale()
		var reaches_boundary: bool = false
		if infection > 0.0:
			var seconds_to_boundary: float = (boundary - infection) / progression
			reaches_boundary = seconds_to_boundary <= remaining
			step = minf(step, seconds_to_boundary)
		_tick_needs(step, safe_sleep)
		immunity_minutes = maxf(0.0, immunity_minutes - step * GAME_MINUTES_PER_SECOND)
		if infection > 0.0:
			infection = boundary if reaches_boundary else minf(boundary, infection + step * progression)
		remaining = maxf(0.0, remaining - step)
		if infection >= 100.0:
			permadead = true
			health = 0.0
			stamina = 0.0
			radio_on = false
	stamina = minf(stamina, stamina_limit())

func _tick_needs(delta: float, safe_sleep: bool) -> void:
	minute = fposmod(minute + delta * GAME_MINUTES_PER_SECOND, 1440.0)
	elapsed_minutes += delta * GAME_MINUTES_PER_SECOND
	var sheltered_sleep: bool = safe_sleep and shelter_built and in_shelter
	var food_rate: float = 0.0 if sheltered_sleep else 0.10 * needs_drain_scale()
	var water_rate: float = 0.0 if sheltered_sleep else 0.16 * needs_drain_scale()
	var healing_seconds: float = delta if hunger > 50.0 and thirst > 50.0 else 0.0
	if food_rate > 0.0:
		healing_seconds = minf(healing_seconds, maxf(0.0, (hunger - 50.0) / food_rate))
	if water_rate > 0.0:
		healing_seconds = minf(healing_seconds, maxf(0.0, (thirst - 50.0) / water_rate))
	var critical_at: float = delta
	if hunger <= 0.0 or thirst <= 0.0:
		critical_at = 0.0
	elif food_rate > 0.0 and water_rate > 0.0:
		critical_at = minf(delta, minf(hunger / food_rate, thirst / water_rate))
	hunger = maxf(0.0, hunger - food_rate * delta)
	thirst = maxf(0.0, thirst - water_rate * delta)
	if health > 0.0:
		if infection < 35.0:
			health = minf(100.0, health + (delta * 2.0 if sheltered_sleep else healing_seconds * natural_healing_rate()))
		else:
			# Disease debilitates, but its fatal timer (not symptom HP drain)
			# decides permanent death. Ordinary starvation/attacks may still down.
			health = minf(health, maxf(1.0, health - delta * (0.2 if infection >= 80.0 else 0.1)))
		health = maxf(0.0, health - (delta - critical_at) * 0.8)
	stamina = minf(stamina, stamina_limit())
	if not in_shelter and health > 0.0:
		var total_seconds: float = survival_seconds + delta
		award_xp("survival", int(floorf(total_seconds / 30.0)))
		survival_seconds = fposmod(total_seconds, 30.0)

## Portable provisions prefer carried items. Stored items require the constructed
## base. The caller blocks food/water during sprint/combat, not medical treatment.
func consume(kind: String) -> bool:
	if permadead or health <= 0.0 or kind not in ["food", "water", "medicine", "cure"]:
		return false
	if kind == "cure" and (infection <= 0.0 or immunity_minutes > 0.0):
		return false
	if (kind == "food" and hunger >= 100.0) or (kind == "water" and thirst >= 100.0) or (kind == "medicine" and health >= 100.0):
		return false
	var carried: bool = int(inventory[kind]) > 0
	if not carried and (not shelter_built or not in_shelter or int(stash[kind]) <= 0):
		return false
	var source: Dictionary = inventory if carried else stash
	source[kind] -= 1
	match kind:
		"food": hunger = minf(100.0, hunger + 35.0)
		"water": thirst = minf(100.0, thirst + 40.0)
		"medicine": health = minf(100.0, health + 35.0)
		"cure":
			infection = 0.0
			immunity_minutes = IMMUNITY_DURATION
	return true

## Receiving has no battery cost. World/network chooses the recipients and calls
## transmit_radio only for authenticated push-to-talk radio audio, never proximity.
const RADIO_DRAIN_PER_SECOND: float = 0.2

func radio_ready() -> bool:
	return not permadead and health > 0.0 and inventory.radio > 0 and radio_on and radio_charge > 0.0

func set_radio_on(enabled: bool) -> bool:
	if not enabled:
		radio_on = false
		return true
	if permadead or health <= 0.0 or inventory.radio <= 0 or radio_charge <= 0.0:
		return false
	radio_on = true
	return true

func transmit_radio(delta: float) -> bool:
	if not radio_ready() or not is_finite(delta) or delta <= 0.0:
		return false
	radio_charge = maxf(0.0, radio_charge - delta * RADIO_DRAIN_PER_SECOND)
	if radio_charge <= 0.0:
		radio_on = false
	return true

const SAVE_MODEL: String = "full_session"
const SAVE_VERSION: int = 5
## Historical whitelists are fixed protocol data, not derived from current KINDS.
const V4_KINDS: Array[String] = ["food", "water", "medicine", "scrap", "ammo", "cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop", "radio", "paper", "pencil", "pen", "map"]
const STATE_FIELDS: Array[String] = ["inventory", "stash", "capacity", "health", "hunger", "thirst", "stamina", "minute", "elapsed_minutes", "infection", "immunity_minutes", "permadead", "xp", "exploration_rewards", "skills", "in_shelter", "shelter_built", "storage_level", "weapons", "radio_on", "radio_charge", "next_weapon_id", "survival_seconds"]

## Detached JSON-only envelope; construction and serialization never touch disk.
func to_dict() -> Dictionary:
	var state: Dictionary = {}
	for field: String in STATE_FIELDS:
		var value: Variant = get(field)
		state[field] = value.duplicate(true) if value is Dictionary else value
	return {"model": SAVE_MODEL, "version": SAVE_VERSION, "state": state}

func apply_dict(data: Dictionary) -> Error:
	var document: Dictionary = _migrate_legacy(data) if data.get("model") in ["survival_session", "campaign_session"] else _migrate_full_v4(_migrate_full_v3(data))
	if not _valid_document(document):
		return ERR_INVALID_DATA
	var state: Dictionary = document.state.duplicate(true)
	for container: String in ["inventory", "stash"]:
		for kind: String in KINDS:
			state[container][kind] = int(state[container][kind])
	for field: String in ["capacity", "xp", "storage_level", "next_weapon_id"]:
		state[field] = int(state[field])
	for kind: String in ["melee", "firearm"]:
		if not state.weapons[kind].is_empty():
			state.weapons[kind].handling = int(state.weapons[kind].handling)
	# Every validation has completed before even the first live field changes.
	for field: String in STATE_FIELDS:
		set(field, state[field])
	return OK

## V3 -> V4 adds only the four physical-map counts and private reward receipts.
## The fixed original whitelist stays independent of later item additions.
func _migrate_full_v3(data: Dictionary) -> Dictionary:
	if data.get("model") != SAVE_MODEL or not _whole_between(data.get("version"), 3.0, 3.0):
		return data
	if not data.get("state") is Dictionary or data.state.has("exploration_rewards") or data.state.size() != STATE_FIELDS.size() - 1:
		return {}
	var added_kinds: Array[String] = ["paper", "pencil", "pen", "map"]
	var migrated: Dictionary = data.duplicate(true)
	for container: String in ["inventory", "stash"]:
		var counts: Variant = migrated.state.get(container)
		if not counts is Dictionary or counts.size() != V4_KINDS.size() - added_kinds.size():
			return {}
		for kind: String in V4_KINDS:
			if not added_kinds.has(kind) and not counts.has(kind):
				return {}
		for kind: String in added_kinds:
			counts[kind] = 0
	migrated.state.exploration_rewards = {}
	migrated.version = 4
	return migrated

## V4 -> V5 permits exactly the historical fifteen keys, never a supplied bed.
## The complete current validator still checks every old count/field and total
## before apply_dict mutates live state; malformed inputs are never repaired.
func _migrate_full_v4(data: Dictionary) -> Dictionary:
	if data.get("model") != SAVE_MODEL or not _whole_between(data.get("version"), 4.0, 4.0):
		return data
	if not data.get("state") is Dictionary:
		return {}
	for container: String in ["inventory", "stash"]:
		var counts: Variant = data.state.get(container)
		if not counts is Dictionary or counts.size() != V4_KINDS.size():
			return {}
		for kind: String in V4_KINDS:
			if not _whole_between(counts.get(kind), 0.0, MAX_JSON_INTEGER):
				return {}
	var migrated: Dictionary = data.duplicate(true)
	for container: String in ["inventory", "stash"]:
		migrated.state[container].bed = 0
	migrated.version = SAVE_VERSION
	return migrated

const LEGACY_SURVIVOR: GDScript = preload("res://codigo/sistema/survival_session.gd")
const LEGACY_CAMPAIGN: GDScript = preload("res://codigo/sistema/campaign_session.gd")
const LEGACY_COMBAT_IDS: Dictionary = {"combat_1": "combat_counter", "combat_2": "combat_push"}

## Only known historical envelopes, using their original validators. No paths or
## resource names from the document are ever loaded/executed. Conversion happens
## on detached instances; the user's old file is never rewritten by loading it.
func _migrate_legacy(data: Dictionary) -> Dictionary:
	var campaign: bool = data.get("model") == "campaign_session"
	var source: Variant = LEGACY_CAMPAIGN.new() if campaign else LEGACY_SURVIVOR.new()
	if source.apply_dict(data) != OK:
		return {}
	var migrated: Variant = get_script().new()
	for container: String in ["inventory", "stash"]:
		for kind: String in KINDS:
			migrated.get(container)[kind] = int(source.get(container).get(kind, 0))
	for field: String in ["health", "hunger", "thirst", "minute", "in_shelter"]:
		migrated.set(field, source.get(field))
	# The legacy slice already owned a base, even while outside it. This does
	# not grant a base to new survivors, only preserves that historical base.
	migrated.shelter_built = true
	while migrated.stash_count() > migrated.stash_capacity():
		if migrated.storage_level >= STORAGE_CAPACITIES.size() - 1:
			return {} # Refuse a lossy migration; never discard excess old items.
		migrated.storage_level += 1
	for kind: String in ["melee", "firearm"]:
		var durability: float = float(source.get(kind + "_durability"))
		if durability <= 0.0:
			migrated.weapons[kind] = {}
		else:
			migrated.weapons[kind].durability = durability
			migrated.weapons[kind].handling = int(source.handling_level) if kind == "firearm" else 0
	if campaign:
		for field: String in ["xp", "infection", "immunity_minutes", "permadead", "elapsed_minutes", "survival_seconds"]:
			migrated.set(field, source.get(field))
		for id: String in source.skills:
			if source.skills[id]:
				# Old damage/pressure perks no longer exist. Preserve their paid
				# first/second melee-node progression as counter/push, not all
				# descendants. Manuals in containers never unlock anything here.
				migrated.skills[LEGACY_COMBAT_IDS.get(id, id)] = true
		if source.permadead or source.infection >= 100.0:
			migrated.permadead = true
			migrated.infection = 100.0
			migrated.health = 0.0
	migrated.stamina = 0.0 if migrated.permadead else migrated.stamina_limit()
	return migrated.to_dict()

func _valid_counts(value: Variant, limit: int) -> bool:
	if not value is Dictionary or value.size() != KINDS.size():
		return false
	var total: float = 0.0
	for kind: String in KINDS:
		if not _whole_between(value.get(kind), 0.0, float(limit)):
			return false
		total += float(value[kind])
	return total <= float(limit)

func _valid_skills(value: Variant) -> bool:
	if not value is Dictionary:
		return false
	for id: Variant in value:
		if not id is String or not SKILLS.has(id) or typeof(value[id]) != TYPE_BOOL or not value[id]:
			return false
		for prerequisite: String in SKILLS[id].prerequisites:
			if value.get(prerequisite) != true:
				return false
	return true

func _valid_exploration_reward_id(id: Variant) -> bool:
	if not id is String:
		return false
	if id.begins_with("poi:"):
		return id.length() > 4 and id.length() <= 260
	var matched: RegExMatch = _exploration_cell_pattern.search(id)
	return matched != null and matched.get_string(0) == id and int(matched.get_string(1)) < 512 and int(matched.get_string(2)) < 512

func _valid_exploration_rewards(value: Variant) -> bool:
	if not value is Dictionary:
		return false
	for id: Variant in value:
		if not _valid_exploration_reward_id(id) or typeof(value[id]) != TYPE_BOOL or not value[id]:
			return false
	return true

func _valid_weapons(value: Variant, next_id: int) -> bool:
	if not value is Dictionary or value.size() != 2 or not value.has("melee") or not value.has("firearm"):
		return false
	var identities: Array[String] = []
	for kind: String in ["melee", "firearm"]:
		var weapon: Variant = value[kind]
		if not weapon is Dictionary:
			return false
		if weapon.is_empty():
			continue
		if weapon.size() != 4 or not weapon.get("id") is String or not weapon.get("title") is String:
			return false
		if weapon.id.is_empty() or weapon.id.length() > 128 or weapon.title.is_empty() or weapon.title.length() > 256 or identities.has(weapon.id):
			return false
		if not _number_between(weapon.get("durability"), 0.0, 100.0) or float(weapon.durability) <= 0.0 or not _whole_between(weapon.get("handling"), 0.0, 1.0):
			return false
		identities.append(weapon.id)
		# Generated identities must stay behind the persistent sequence. Opaque
		# loot IDs are also accepted, but never executable resource references.
		if weapon.id.begins_with(kind + "-"):
			var suffix: String = weapon.id.trim_prefix(kind + "-")
			if suffix.is_valid_int() and (int(suffix) < 1 or int(suffix) >= next_id):
				return false
	return true

func _valid_document(data: Dictionary) -> bool:
	if data.size() != 3 or data.get("model") != SAVE_MODEL or not _whole_between(data.get("version"), float(SAVE_VERSION), float(SAVE_VERSION)):
		return false
	var state: Variant = data.get("state")
	if not state is Dictionary or state.size() != STATE_FIELDS.size():
		return false
	for field: String in STATE_FIELDS:
		if not state.has(field):
			return false
	for field: String in ["health", "hunger", "thirst", "stamina", "radio_charge", "infection"]:
		if not _number_between(state[field], 0.0, 100.0):
			return false
	for field: String in ["in_shelter", "shelter_built", "permadead", "radio_on"]:
		if typeof(state[field]) != TYPE_BOOL:
			return false
	if not _whole_between(state.capacity, 12.0, 12.0) or not _whole_between(state.storage_level, 0.0, float(STORAGE_CAPACITIES.size() - 1)):
		return false
	if not _whole_between(state.xp, 0.0, MAX_JSON_INTEGER) or not _whole_between(state.next_weapon_id, 1.0, MAX_JSON_INTEGER):
		return false
	if not _number_between(state.minute, 0.0, 1440.0) or float(state.minute) >= 1440.0:
		return false
	if not _number_between(state.elapsed_minutes, 0.0, MAX_JSON_INTEGER) or not _number_between(state.immunity_minutes, 0.0, IMMUNITY_DURATION):
		return false
	if not _number_between(state.survival_seconds, 0.0, 30.0) or float(state.survival_seconds) >= 30.0:
		return false
	if state.in_shelter and not state.shelter_built:
		return false
	if not state.shelter_built and int(state.storage_level) != 0:
		return false
	var stored_limit: int = STORAGE_CAPACITIES[int(state.storage_level)] if state.shelter_built else 0
	if not _valid_counts(state.inventory, 12) or not _valid_counts(state.stash, stored_limit):
		return false
	if not _valid_skills(state.skills) or not _valid_weapons(state.weapons, int(state.next_weapon_id)) or not _valid_exploration_rewards(state.exploration_rewards):
		return false
	if float(state.infection) > 0.0 and float(state.immunity_minutes) > 0.0:
		return false
	if state.permadead != (float(state.infection) >= 100.0) or (state.permadead and (float(state.health) != 0.0 or state.radio_on)):
		return false
	if state.radio_on and float(state.radio_charge) <= 0.0:
		return false
	return true

## Explicit paths only. Write/flush a sibling we own, then a single rename
## replaces the target. Validation failure never truncates the previous save.
func save_to(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var document: Dictionary = to_dict()
	if not _valid_document(document):
		return ERR_INVALID_DATA
	var temporary: String = path + ".tmp"
	if FileAccess.file_exists(temporary) or DirAccess.dir_exists_absolute(temporary):
		return ERR_ALREADY_EXISTS
	if DirAccess.dir_exists_absolute(path):
		return ERR_FILE_CANT_WRITE
	var file: FileAccess = FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(document, "", true, true))
	file.flush()
	var error: Error = file.get_error()
	file.close()
	if error != OK:
		_discard_temporary(temporary)
		return error
	error = DirAccess.rename_absolute(temporary, path)
	if error != OK:
		_discard_temporary(temporary)
	return error

func load_from(path: String) -> Error:
	if path.is_empty():
		return ERR_INVALID_PARAMETER
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	var text: String = file.get_as_text()
	var error: Error = file.get_error()
	file.close()
	if error != OK and error != ERR_FILE_EOF:
		return error
	var parser: JSON = JSON.new()
	error = parser.parse(text)
	if error != OK:
		return error
	if not parser.data is Dictionary:
		return ERR_INVALID_DATA
	return apply_dict(parser.data)

func _discard_temporary(path: String) -> void:
	var error: Error = DirAccess.remove_absolute(path)
	if error != OK:
		push_warning("FullSession could not remove its temporary checkpoint: %s (%s)" % [path, error_string(error)])

func _number_between(value: Variant, minimum: float, maximum: float) -> bool:
	return (typeof(value) == TYPE_INT or typeof(value) == TYPE_FLOAT) and is_finite(float(value)) and float(value) >= minimum and float(value) <= maximum

func _whole_between(value: Variant, minimum: float, maximum: float) -> bool:
	return _number_between(value, minimum, maximum) and float(value) == floorf(float(value))
