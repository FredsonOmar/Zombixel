# Zombixel — estado verificado do design

Reconstrução de 2026-11-30 a partir do código. Cada afirmação tem caminho e linha.
O GDD original se perdeu; a intenção de design por trás das escolhas **não** é
recuperável e não foi reinventada aqui.

## Conceito (preservado no handoff)

Sobrevivência em mundo aberto, referências a Mini DAYZ e Death Road to Canada.
Direção aprovada: começar solo, coop como possibilidade futura — não parte do
primeiro protótipo. O jornal de 2026-10-22 registra essa decisão.

> Nota: o código hoje contém `codigo/sistema/campaign_network.gd` (547 linhas) e
> suítes `testes/ally_travel_coop_checks.gd`, então há trabalho de coop já
> implementado. Quando isso foi autorizado e em que estado está, **perdido** com o GDD.

## Motor e apresentação

| Item | Valor | Fonte |
|---|---|---|
| Motor | Godot 4.7, Forward Plus | `project.godot` `config/features` |
| Cena principal | `res://cenas/principal/expedition_campaign.tscn` | `project.godot` `run/main_scene` |
| Viewport | 640×360, override 1280×720, stretch `canvas_items`, escala inteira | `project.godot` `[display]` |
| Raiz | `Node3D` com câmera **ortográfica** (`size 18.5`, `far 300`) | `codigo/mundo/isometric_world_3d.gd:225-237`, `codigo/sistema/expedition_campaign.gd:112` |
| Unidades | 1 unidade = 1 metro | `codigo/mundo/world_layout.gd:2` |

As cenas em `cenas/` são cascas de 6-7 linhas que só anexa um script; o mundo é
construído em runtime. A direção visual nasceu 2D pixel art (jornal 2026-10-22) e
hoje é 3D isométrico — a transição não está documentada, **perdida**.

## Mundo

Gerado por `codigo/mundo/world_layout.gd` (RefCounted, dado puro) e renderizado por
`codigo/sistema/streamed_environment.gd`.

| Item | Valor | Fonte |
|---|---|---|
| Tamanho do mapa | 8192 × 8192 m | `world_layout.gd:5,33` |
| Chunk | 128 m; 3×3 por foco; máx. 72 chunks | `world_layout.gd:6`, `streamed_environment.gd:7-8` |
| Pé-direito | 3,2 m | `world_layout.gd:7` |
| Núcleo urbano | 2560 × 2048 m | `world_layout.gd:80` |
| Terreno | triângulos de 16 m, altura bilinear | `streamed_environment.gd:193-216`, `world_layout.gd:575-585` |
| Geração | versão 4, reproduzível por semente | `world_layout.gd:8,53-58` |

A versão de geração é o mecanismo do projeto para mudar o mundo sem invalidar
saves: `campaign_state.gd:1057` compara o layout regenerado com o salvo e exige
equivalência exata, então conteúdo novo de mundo pertence a uma versão nova.
A v4 acrescenta os marcos de assets 3D (`landmarks`); v1 a v3 continuam
regenerando exatamente o mundo que tinham. Ver `ASSET_INTEGRATION.md`.

**Distritos** (`world_layout.gd:81-114`): mata periférica, campos e sítios, vila
residencial, centro comercial, Hospital Santa Luz, e conforme a semente: terminal
rodoviário, depósito ferroviário, posto de segurança, quartel abandonado, centro
de serviços públicos, serviços municipais, cooperativa agrícola, fazendas do sul,
Rio das Pedras, várzea, litoral norte, Lago do Cedro.

**Edificações** (`world_layout.gd:9-21`): casa, mercearia de esquina, oficina e
depósito, clínica de bairro e Hospital Santa Luz (3 pavimentos). Ocupam parcelas
autorais de 14-48 m, não retângulos arbitrários sobre ruas (`world_layout.gd:124-141`).

**Água e travessias** (`world_layout.gd:_build_crossings`): o rio tem 56 m de
largura; três pontes de estrada em z = −2560, 0, 2560 e um vau raso em z = 1528.

O streaming libera e reconstrói chunks inteiros (`streamed_environment.gd:70-84`).

## Sistemas de jogo

Comandos aceitos por `expedition_campaign.gd:command()` (lista extraída das
`"op"` no arquivo): `ally`, `attack`, `barricade`, `buy`, `cancel_revive`, `carry`,
`close_entry`, `consume`, `context`, `craft_map`, `deposit`, `dodge`, `expand`,
`input`, `interact`, `minimap_orientation`, `panel`, `push`, `radio`, `release`,
`reload`, `repair`, `respawn`, `shoot`, `sleep`, `study`, `transfer`, `upgrade`,
`waypoints`, `withdraw`.

- **Sobreviventes**: até 8 posições humanas (`streamed_environment.gd:6`), `MAX_PLAYERS := 8` (`campaign_state.gd:4`)
- **Aliados/NPCs**: até 32 (`streamed_environment.gd:9`), com runtime próprio em `codigo/sistema/ally_travel_runtime.gd` (557 linhas)
- **Infectados**: `codigo/inimigos/urban_infected.gd` (74 linhas) e `codigo/inimigos/enemy.gd` (59 linhas). Perseguição direta, sem ocupação física entre infectados — confirmado no handoff
- **Combate**: `codigo/combate/campaign_combat.gd`, `survival_melee.gd`
- **Coleta/estoque**: `codigo/combate/pickup.gd`, `urban_loot.gd`; recipientes, camas, barricadas e sacos de morte em `Presentation` (`expedition_campaign.gd:1118-1250`)
- **Mapa de papel**: `codigo/mundo/campaign_map.gd` (559 linhas) é o modelo de conhecimento do jogador, com células visitadas/descobertas; materiais `paper`, `pencil`, `pen`, `map` (`campaign_state.gd:753`)
- **HUD**: `codigo/interface/full_campaign_hud.gd` (1160 linhas), painel de mapa de exploração, painel de habilidades
- **Save**: `SAVE_VERSION := 6` (`campaign_state.gd:752`), serializado por `world_layout.gd:to_dict()`

Condições de vitória/derrota não foram localizadas em `campaign_state.gd` por
busca de termos óbvios. O jornal de 2026-10-22 registra que o protótipo urbano
tinha vitória/derrota/reinício; onde isso mora na campanha atual precisa ser
levantado. **Pendente.**

## O que está pendente ou perdido

- **IA de hordas**: a pesquisa `docs/main/research/ZOMBIES_AND_HORDES.md` foi
  perdida. O comportamento coletivo não foi aprovado nem implementado; a IA segue
  em perseguição direta. Refazer a pesquisa do zero é trabalho novo, não restauração.
- **Ativo aprovado perdido**: a cadeira executiva ergonômica R88 (aprovada em
  2026-11-23) não existe mais no disco.
- **Recibos perdidos**: corrimãos da mercearia (prévia 52), beiral (prévia 99) e
  coluna da sacada estavam comprovados só por arquivos em `output/`, esvaziado.
- **Caminhos desatualizados no handoff**: as referências a `assets/environment_3d/…`
  hoje vivem em `assets/3d/mapas/environment_3d/…`.


## Experiência da expedição — proposta de critérios de aceite (TASK-024, rodada 1)

Referência inspecionada: `5d41b19`, 2026-12-07. Os comportamentos abaixo têm
referência no código ou nas suítes existentes nessa revisão. Os critérios
de experiência são uma **proposta para revisão humana**, não uma aprovação
de design nem uma afirmação de que a execução visual já passou. O GDD Vivo
continua sendo a fonte para mudanças locais e frentes paralelas posteriores.

### Ciclo principal

A expedição é uma sequência repetível de observar, decidir, agir e avaliar
as consequências: sair de um ponto inicial sem abrigo, explorar, obter e
administrar recursos, enfrentar ou evitar ameaças, estabelecer uma base
quando possível e preparar a próxima saída. O hospital oferece uma razão
para expedições de maior risco, mas a cura não é uma tela de vitória.
Não é obrigatório completar todas as etapas em uma ordem fixa.

| Momento | Comportamento de referência | Critério de experiência proposto |
|---|---|---|
| Início | Sobrevivente ao ar livre, sem abrigo nem mapa físico; semente identificável | O jogador consegue distinguir posição inicial de base segura e escolher uma primeira ação sem usar DEV. |
| Exploração e coleta | Recipientes compartilhados, inventário limitado; conhecimento cartográfico individual | A origem do recurso, o que entrou na mochila e o motivo de uma recusa são compreensíveis; mapa não revela locais desconhecidos. |
| Decisão sob pressão | Tempo, necessidades, combate e exposição; mapa não pausa o mundo no solo | O jogador entende quando continua exposto, quando precisa recuar e se uma ação teve efeito. |
| Abrigo | Inspeção física, ausência de infectados e cama colocada; barricadas não são pré-requisito de ativação | Cada impedimento é apresentado em linguagem clara; ativar a base não concede proteção que não existe. |
| Infecção e hospital | Dose transportável; tratamento pelo próprio paciente, sem encerrar a expedição | A obtenção da cura e a recuperação da infecção são distinguíveis; não se promete vitória definitiva. |
| Queda e recuperação | Reanimação, retorno condicionado e morte definitiva por infecção; término conforme estado do grupo | O jogador distingue queda recuperável, espera de retorno e morte definitiva; a próxima ação disponível é legível. |
| Continuidade | Checkpoints e identidades persistentes, com autoridade do anfitrião em coop | Retomar a sessão não duplica recursos, revela informação alheia ou ressuscita um personagem definitivamente perdido. |

### Contratos de referência

- Entrada, coleta, mapa, pausa e interação: [expedition_campaign.gd](../../codigo/sistema/expedition_campaign.gd), funções `simulation_paused`, `_unhandled_input`, `_interact`; [full_campaign_runtime_checks.gd](../../testes/full_campaign_runtime_checks.gd).
- Conhecimento individual: [campaign_map_full_checks.gd](../../testes/campaign_map_full_checks.gd), incluindo revelação por visita, observações antigas e isolamento entre sobreviventes.
- Base e impedimentos: [campaign_state.gd](../../codigo/sistema/campaign_state.gd), funções `shelter_status`, `activate_shelter`; [building_shelter_runtime_checks.gd](../../testes/building_shelter_runtime_checks.gd). Custos de receitas podem mudar; verificar os dados e a revisão testada, sem impor valores históricos.
- Hospital: [world_layout.gd](../../codigo/mundo/world_layout.gd), recipiente `hospital_cure`; [full_session.gd](../../codigo/sistema/full_session.gd), função `consume`; [campaign_state_checks.gd](../../testes/campaign_state_checks.gd), `_test_life`.
- Persistência e coop: [campaign_checkpoint_checks.gd](../../testes/campaign_checkpoint_checks.gd), [campaign_authority_lifecycle_checks.gd](../../testes/campaign_authority_lifecycle_checks.gd) e [campaign_coop_runtime_checks.gd](../../testes/campaign_coop_runtime_checks.gd).

O [roteiro de revisão](CHECKLIST.md#roteiro-de-aceite-da-expedição-task-024)
transforma esses critérios em observações reproduzíveis. A duração das
expedições, o ritmo de escassez, a dificuldade inicial e a quantidade de
orientação ainda são questões de design: esta rodada não fixa metas
numéricas nem modifica as regras de jogo.
