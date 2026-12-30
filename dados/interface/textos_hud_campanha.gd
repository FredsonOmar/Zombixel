extends RefCounted
## Labels and instructions for the campaign interface.

const CONTAINER_NAMES := {"medical": "Suprimentos médicos", "pantry": "Despensa", "toolbox": "Ferramentas"}
const ITEM_NAMES := {"food": "Comida", "water": "Água", "medicine": "Kit médico", "scrap": "Sucata", "ammo": "Munição", "cure": "Tratamento", "manual_combat": "Manual • combate", "manual_stealth": "Manual • furtividade", "manual_survival": "Manual • sobrevivência", "manual_workshop": "Manual • oficina", "radio": "Rádio portátil", "paper": "Papel", "pencil": "Lápis", "pen": "Caneta", "map": "Mapa", "bed": "Cama"}
# Presentation categories only, independent of gameplay rules.
const RESOURCE_CATEGORIES := {
	"vitals": ["food", "water", "medicine", "cure"],
	"combat": ["ammo"],
	"materials": ["scrap", "radio", "bed"],
	"maps": ["paper", "pencil", "pen", "map"],
	"manuals": ["manual_combat", "manual_stealth", "manual_survival", "manual_workshop"]
}
const RESOURCE_CATEGORY_NAMES := {"all": "Todos", "vitals": "Consumíveis", "combat": "Combate", "materials": "Materiais e utilidades", "maps": "Cartografia", "manuals": "Manuais", "other": "Outros"}
const TABS := {"inventory": "Mochila [I]", "stock": "Depósito", "craft": "Criação", "workshop": "Oficina", "network": "Equipe", "skills": "Habilidades [K]"}
const TREES := {"combat": "Combate", "stealth": "Furtividade", "survival": "Sobrevivência", "workshop": "Oficina"}

const HELP_ENDED := "CAMPANHA ENCERRADA • [N] duas vezes: outra campanha do zero\nO checkpoint anterior é preservado • [F5] salvar encerramento"
const HELP_PAUSED := "PAUSADO • [Esc] continuar\nO tempo e as ameaças estão parados."
const HELP_SKILLS := "HABILIDADES • campanha pausada • [K] ou [Esc] voltar\nQuatro árvores • role a lista • pré-requisitos, custo e manuais em cada habilidade"
const HELP_DOWNED := "CAÍDO • um aliado com kit deve manter [F] para reanimar\nDano ou afastamento interrompem a ajuda • o kit só é gasto na conclusão"
const HELP_WAITING := "AGUARDANDO RETORNO • [Enter] tentar voltar quando o local estiver livre\nO retorno está bloqueado por ameaça • aliados podem limpar a área"
const HELP_DEAD := "MORTE DEFINITIVA • este sobrevivente não pode retornar\nA campanha continua enquanto houver outro sobrevivente recuperável"
const HELP_SLEEPING := "DORMINDO ATÉ A MANHÃ • [T] interromper • ameaças podem acordar você\nA infecção continua avançando; só o descanso no abrigo preserva fome e sede"
const HELP_WITH_COMBAT := "\nWASD mover • Shift correr • Ctrl agachar • Mouse tiro/empurrão • F interagir • I mochila • M mapa • K habilidades"
const HELP_PLAY := "WASD mover • Shift correr • Ctrl agachar • Mouse tiro/empurrão • Espaço golpe • R recarga\nF interagir • H abrigo • T dormir • Q/E combate • 1–4 usar • I mochila • O equipe • M mapa • K habilidades"
const INVENTORY_BUTTON := "Mochila [I]"
const TAB_NAVIGATION_TOOLTIP := "LB/RB: trocar de aba | B: voltar"
const INVENTORY_TOOLTIP := "Abrir mochila · [I] ou Menu no controle"
const CLOSE_TOOLTIP := "Voltar · [Esc] ou B no controle"
const MAP_SETTINGS := "Configurações do minimapa"
const MAP_REQUIRED := "Fabrique e carregue um mapa em Criação para consultar e registrar."
const CRAFT_MAP_TITLE := "MAPA  /  cartografia pessoal"
const CRAFT_MAP_RECIPE := "1 papel + 1 lápis ou caneta"
const CRAFT_MAP_USE := "Carregue o mapa para consultar e registrar suas anotações."
const CRAFT_MAP_ACTION := "Fabricar mapa"
const CRAFT_MAP_TOOLTIP := "Consome um papel e um lápis ou caneta da mochila."
const MAP_MOUSE := "Clique para selecionar e confirmar · Clique direito para remover uma marca próxima"
const MAP_CONTROLLER := "Direcional: mover · A: confirmar · X: remover · RB: voltar ao jogador · B: fechar"
const MAP_CONTROLLER_REPLACE := "Direcional: escolher marca · A: substituir · X: cancelar · B: voltar"

const ENTRY_STATUS := "ENTRADA MAIS PRÓXIMA  /  %s\nVida %.0f/100 • %s"
const ENTRY_REPAIR := "ENTRADA MAIS PRÓXIMA • %s • Vida %.0f/100\n%s"
const ENTRY_ATTACK := "Sob ataque. Aguarde o fim para reparar."
const BED_CRAFTED := "Cama fabricada e guardada na mochila."
const REPAIR_SHORT := "Reparar"
const REINFORCE_SHORT := "Reforçar"
const ENTRY_HINT := "Reforço opcional para proteger a entrada."
const ABANDON_HINT := "Esvazie o depósito para abandonar. A cama volta à mochila e as barricadas ficam."
const ABANDON_BLOCKED := "Retire os %d itens do depósito para abandonar. A cama volta à mochila e as barricadas ficam."
const ABANDON_CONFIRM := "A equipe perderá o abrigo. A cama volta à mochila e as barricadas ficam. Clique de novo para confirmar."
