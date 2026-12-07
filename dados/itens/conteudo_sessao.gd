extends RefCounted
## Static survivor content and protocol data. No behavior or filesystem access.

const KINDS: Array[String] = ["food", "water", "medicine", "scrap", "ammo", "cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop", "radio", "paper", "pencil", "pen", "map", "bed"]
const MAX_JSON_INTEGER: float = 9007199254740991.0
const STORAGE_CAPACITIES: Array[int] = [24, 40, 64, 96]
const STORAGE_COSTS: Array[int] = [8, 16, 24]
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
## Below this reserve, physical effort gets progressively more expensive.
const EFFORT_RESERVE_THRESHOLD: float = 60.0
const EFFORT_HUNGER_SURCHARGE: float = 0.20
const EFFORT_THIRST_SURCHARGE: float = 0.30
const GAME_MINUTES_PER_SECOND: float = 1.5
## 80 -> 100 at 0.1/game-minute leaves 200 game-minutes, never <180.
const INFECTION_PER_MINUTE: float = 0.1
const IMMUNITY_DURATION: float = 4320.0
const RADIO_DRAIN_PER_SECOND: float = 0.2
const SAVE_MODEL: String = "full_session"
const SAVE_VERSION: int = 5
const V4_KINDS: Array[String] = ["food", "water", "medicine", "scrap", "ammo", "cure", "manual_combat", "manual_stealth", "manual_survival", "manual_workshop", "radio", "paper", "pencil", "pen", "map"]
const STATE_FIELDS: Array[String] = ["inventory", "stash", "capacity", "health", "hunger", "thirst", "stamina", "minute", "elapsed_minutes", "infection", "immunity_minutes", "permadead", "xp", "exploration_rewards", "skills", "in_shelter", "shelter_built", "storage_level", "weapons", "radio_on", "radio_charge", "next_weapon_id", "survival_seconds"]
const LEGACY_COMBAT_IDS: Dictionary = {"combat_1": "combat_counter", "combat_2": "combat_push"}
