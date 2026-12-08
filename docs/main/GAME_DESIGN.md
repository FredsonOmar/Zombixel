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
| Exploração e coleta | Saque dos recipientes por sobrevivente, inventário limitado; conhecimento cartográfico individual | A origem do recurso, o que entrou na mochila e o motivo de uma recusa são compreensíveis; mapa não revela locais desconhecidos. |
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


## Progressão, escassez e risco/recompensa (TASK-024, rodada 2)

Base de regras: `5d41b19`. Valores são parâmetros existentes ou cálculos
derivados, não metas aprovadas. A progressão proposta é horizontal:
ganhar opções e eficiência sem eliminar a vulnerabilidade do sobrevivente.
As fases abaixo são momentos de experiência, não níveis obrigatórios.

| Fase | Decisão central | Recompensa | Risco a preservar |
|---|---|---|---|
| Primeira saída | Priorizar água, alimento, proteção ou orientação | Suprimentos e descoberta | Mochila limitada, exposição e retorno incerto |
| Autonomia | Escolher abrigo e rotas alternativas | Estoque, descanso e oficina | Custo de instalação e manutenção; ameaças externas |
| Especialização | Investir XP e buscar manuais úteis ao estilo de jogo | Eficiência em combate, furtividade, sobrevivência ou oficina | Escolhas concorrentes e necessidade de sair da base |
| Expedição de alto risco | Decidir se vale avançar até áreas médicas ou de outros recursos | Cura, equipamentos e materiais | Consumo durante o deslocamento, infecção e perda de carga |
| Continuidade | Reabastecer, reparar, replanejar ou mudar de base | Conhecimento e capacidade logística | Estoque não equivale a invulnerabilidade |

### Orçamento de sobrevivência: referência quantitativa

No modelo `full_session.gd` a escala é 1,5 minuto de jogo por segundo
simulado. A tabela supõe tempo ativo na escala normal, personagem sem
habilidades, necessidades inicialmente em 100 e nenhum consumo. Não
representa tempo de parede durante pausas, sono acelerado, tela de
carregamento ou sessão desconectada.

| Evento | Segundos simulados | Minutos no jogo |
|---|---:|---:|
| Sede chega a 50 (0,16 ponto/s) | 312,5 | 468,75 |
| Fome chega a 50 (0,10 ponto/s) | 500 | 750 |
| Sede chega a zero | 625 | 937,5 |
| Fome chega a zero | 1.000 | 1.500 |
| Infecção inicial de 1 chega a 35 | 226,67 | 340 |
| Infecção inicial de 1 chega a 80 | 526,67 | 790 |
| Infecção inicial de 1 chega a 100 | 660 | 990 |
| Imunidade após cura (4.320 minutos) | 2.880 | 4.320 |

Alimento recupera até 35 pontos de saciedade; água, até 40 de hidratação;
medicamento, até 35 de saúde. Uma água corresponde a 250 segundos de
drenagem normal se aproveitada integralmente; um alimento, 350 segundos.
A habilidade Racionamento reduz ambas as drenagens a 80% do valor base,
aumentando a duração teórica de cada recurso em 25%. Resistência reduz
a progressão da infecção em 20%, sem conceder imunidade. A cura zera
a infecção e concede imunidade temporária.

Sono seguro no abrigo suspende o consumo das necessidades, mas não
a evolução da infecção. Abaixo de 35% de infecção, a cura natural
ordinária depende de fome e sede acima de 50; a recuperação durante
sono seguro tem regra própria. A partir de 35% a mobilidade é reduzida
a 70% e a partir de 80% a 30%; limites e recuperação do vigor também
diminuem. O relógio fatal pode tornar o retorno mais difícil justamente
quando ele é mais necessário.

### Economia e progressão existentes

- Mochila: 12 unidades no modelo; armas equipadas não ocupam essas
  unidades. O estoque de abrigo progride de 24 para 40, 64 e 96 unidades,
  com custos sucessivos de 8, 16 e 24 sucatas.
- XP: 2 por primeira visita válida a uma célula e 8 por primeiro POI
  válido reconhecido pelo sistema; a recompensa independe do mapa físico,
  mas o mapa só registra o conhecimento quando disponível. Repetição
  da visita não remunera novamente. Sobrevivência fora do abrigo rende
  1 XP por 30 segundos elegíveis; combate aceita até 1 XP por chamada
  válida de concessão.
- Existem 19 habilidades: 15 compradas com XP (8 ou 14 por nó) e quatro
  especiais obtidas por estudo de manuais. O estudo exige abrigo ativo,
  presença nele e manual no estoque; não basta coletá-lo.
- Saque pessoal: cada sobrevivente mantém a própria depleção dos
  recipientes e recebe conteúdo por ciclo determinístico. O estoque
  da base é compartilhado. Recipientes têm intervalos gerados entre
  720 e 2.400 minutos do jogo (8 a 26 min 40 s simulados à escala
  normal). A renovação não deve revelar automaticamente a situação
  de um recipiente distante ao mapa pessoal.
- Hospital: o recipiente `hospital_cure` contém uma dose por ciclo,
  não uma dose única para toda a campanha. Outros recipientes médicos
  têm probabilidade de 10% de incluir cura em ciclos posteriores ao
  inicial; portanto não documentar o hospital como única fonte possível.

Fontes: [dados de sessão](../../dados/itens/conteudo_sessao.gd),
[modelo de sobrevivência](../../codigo/sistema/full_session.gd)
(`tick`, `_tick_needs`, `consume`, `award_exploration`, `buy_skill`,
`study_manual`), [geografia e loot](../../codigo/mundo/world_layout.gd)
(`_add_container`, `refill_contents`),
[estado da campanha](../../codigo/sistema/campaign_state.gd)
(`tick`, `_refill`).

### Hipóteses de balanceamento a testar, não mudanças autorizadas

| Hipótese | Sinal de desequilíbrio | Medida a colher |
|---|---|---|
| Água condiciona o alcance da saída | Sede inevitavelmente zera antes do primeiro suprimento ou nunca importa | Tempo até primeira água; sede mínima; margem no retorno |
| Espaço gera decisões | Todas as escolhas cabem sempre ou itens essenciais não cabem | Ocupação máxima, itens recusados e motivo da escolha |
| Especialização muda comportamento | Uma única árvore domina todos os estilos | XP por fonte, primeira compra, ações e recursos gastos |
| Infecção cria urgência recuperável | Cura trivial ou tratamento inalcançável antes da morte | Tempo até tratamento, estágio ao chegar, deslocamento restante |
| Base sustenta novas saídas | Esperar renovação domina a exploração ou estoque só cresce | Saldo de recursos por expedição, espera, manutenção e deslocamento |
| Coop mantém decisões individuais | Entrar novamente duplica itens ou suprimentos crescem sem contrapartida | Estoque por jogador, consumo por pessoa, transferências e reconexão |

Primeiro medir a base em campanhas normais; só depois propor alterações de
taxas, quantidades, intervalos ou custos. Não usar uma única semente
como evidência de equilíbrio global. Ver
[roteiro de balanceamento](CHECKLIST.md#roteiro-de-balanceamento-task-024).


## Identidade, ambientação e narrativa ambiental (TASK-024, rodada 3)

Proposta de direção criativa para revisão humana, baseada na geografia
e nos sistemas da revisão `5d41b19`. Não estabelece cânone novo nem
pressupõe que as propostas de composição visual já foram implementadas.
As frentes paralelas de arte, água, iluminação, áudio e IA conservam
seus próprios escopos e critérios técnicos.

### Identidade da experiência

**Sobreviver em lugares reconhecíveis que perderam sua normalidade.**
O cenário deve parecer ter sido habitado antes do colapso. O jogador
não precisa conhecer previamente a história de cada distrito: entende
sua antiga função pela arquitetura e pelo cotidiano interrompido.
A tensão nasce da diferença entre um lugar aparentemente familiar e a
incerteza de atravessá-lo agora.

Quatro pilares propostos:

- **Mundo plausível:** edifícios, caminhos, mobiliário, drenagem e vegetação
  têm função e contexto; ruína não é uma decoração distribuída ao acaso.
- **Ameaças legíveis:** a atmosfera pode ocultar informação, mas não deve
  contradizer a geometria física nem transformar todo perigo em surpresa
  sem pistas. Não revelar inimigos fora do conhecimento do jogador.
- **Histórias inferidas:** objetos e sua disposição sugerem acontecimentos,
  sem depender de textos expositivos ou afirmar fatos que o jogo não
  confirma.
- **Sobrevivência emergente:** escassez, relógio, infecção, ruído e rotas
  de retorno produzem histórias diferentes sem exigir roteiro linear.

Não definir nesta rodada data ou causa do colapso, antagonista,
facções, cronologia oficial, identidade dos ocupantes anteriores ou
destino final da humanidade. Esses temas precisam de escolha criativa
posterior; não são lacunas a preencher com fatos inventados.

### Gramática dos distritos

Os valores abaixo são os metadados `danger` e `resources` registrados
por `world_layout.gd`, não probabilidades medidas de morte ou garantias
de encontrar suprimentos em cada recipiente. As composições narrativas
são sugestões; não são uma lista de assets aprovados.

| Região | Perigo nominal | Recursos de referência | Composição ambiental proposta |
|---|---:|---|---|
| Mata periférica | 1 | Água, sucata | Trilhas e sinais de manutenção humana entre vegetação natural; distinguir passagem de obstáculo |
| Campos e sítios | 1 | Alimento, água | Cercas, áreas de cultivo e depósitos que indiquem atividade rural interrompida |
| Vila residencial | 2 | Alimento, água | Quintais e objetos domésticos com arranjos distintos, preservando entradas e circulação |
| Centro comercial | 3 | Alimento, água, sucata | Fachadas legíveis, estoque e áreas de atendimento que revelem a função anterior |
| Hospital Santa Luz | 4 | Medicamento, cura | Separação visual entre circulação, atendimento e laboratório, sem denunciar a sala da cura |
| Transporte (opcional) | 3 | Sucata, alimento | Fluxo de passageiros ou carga interrompido, rotas e acessos reconhecíveis |
| Segurança (opcional) | 5 | Sucata, munição | Controle de acesso e organização de equipamentos, sem presumir facção ou evento específico |
| Serviços públicos (opcional) | 2 | Medicamento, água, sucata | Áreas de atendimento e manutenção associadas às antigas funções municipais |
| Rural (opcional) | 1 | Alimento, água; sucata na cooperativa | Infraestrutura agrícola vinculada ao terreno e à atividade local |
| Rio, várzea, litoral e lago (opcionais) | 1–3 | Água | Margens e travessias coerentes com o relevo; presença de água não garante água potável |

As cinco regiões essenciais existem em todas as sementes. As demais
dependem da versão e da semente. Marcos como torre d'água, mercearia e
passarela são referências espaciais possíveis nas versões que os
incluem (v4, v5 e v6, respectivamente); não substituem o mapa físico
nem devem aparecer como descoberta antes da observação exigida pelo jogo.

### Como construir uma micro-história ambiental

Cada composição candidata deve ter uma antiga função identificável,
uma alteração plausível e uma consequência perceptível. Exemplo
conceitual: em uma mercearia, disposição do caixa e das prateleiras
estabelece a função; objetos deslocados sugerem interrupção; o jogador
pode procurar outra saída ao notar acesso estreito. A composição não
cria automaticamente bloqueio, loot, ruído, NPC ou evento de gameplay.

| Camada | Informação ao jogador | Restrição |
|---|---|---|
| Silhueta e fachada | Tipo de edifício, acesso provável | Sem confundir entradas decorativas com utilizáveis |
| Interior e objetos | Uso anterior, direção de circulação | Preservar colisões e passagem existentes; objetos narrativos não concedem itens sem regra |
| Desgaste e vegetação | Exposição, manutenção interrompida, contexto | Variar com material e local; não aplicar a mesma sujeira a tudo |
| Luz e som | Hora, exposição e pistas de presença | Separar atmosfera de sinais de gameplay; som decorativo não simula ameaça real por acidente |
| Estado dinâmico | Ação recente observável: coleta, barricada ou passagem | Representar estado autorizado; não reconstruir uma história contraditória após streaming |

### Exploração emergente e continuidade

Em vez de garantir um acontecimento em cada saída, combinar objetivos
do jogador com situações já sustentadas pelo runtime: uma rota pode
ser interrompida por uma ameaça; um som audível pode provocar investigação;
a perda de suprimentos pode levar à mudança de plano. O mapa mantém
conhecimento pessoal e observações sujeitas a envelhecimento. Não
converter essa informação em rastreador onisciente.

Uma composição futura deverá distinguir:
(1) cenário estático derivado da semente e versão;
(2) estado dinâmico autoritativo já persistido;
(3) efeito visual transitório sem consequência de gameplay.
Se um detalhe mudar navegação, recursos, geometria ou o estado
serializado, deve ser avaliado na frente responsável, considerando
compatibilidade de geração e saves. A rodada documental não autoriza
novo formato de persistência nem gerador de eventos.

### Evidências existentes e próximos passos

- [Geografia](../../codigo/mundo/world_layout.gd) (`_region`,
  `_build_landmarks`, `region_at`) e [dados do mundo](../../dados/mundo/conteudo_mundo.gd).
- [Integração de assets](ASSET_INTEGRATION.md) e
  [manifesto](../../dados/mundo/landmark_manifest.json): distinção entre
  proposta artística e asset registrado.
- [Ruído e investigação](../../testes/campaign_noise_travel_checks.gd),
  [arquitetura](../../testes/building_architecture_checks.gd),
  [iluminação](../../testes/lighting_runtime_checks.gd) e
  [conhecimento cartográfico](../../testes/campaign_map_full_checks.gd):
  contratos funcionais existentes, não validação estética desta proposta.
- [Roteiro de revisão ambiental](CHECKLIST.md#roteiro-de-revisão-ambiental-task-024):
  selecionar locais existentes, capturar vistas comparáveis e avaliar a
  legibilidade antes de solicitar novos assets ou sistemas.


## Sobreviventes, relações sociais e autonomia (TASK-024, rodada 4)

Direção proposta: um aliado deve parecer uma pessoa tentando sobreviver,
não um item de inventário nem uma extensão infalível dos comandos do
jogador. Esta rodada não cria atributos de personalidade, reputação,
fome de NPC, diálogos ou regras de deserção.

### Contrato existente e diferenças entre revisões

A base commitada `5d41b19` oferece registro de aliados existentes,
identidade, nome, responsável, saúde inteira de 0 a 100, posição,
destino, ordem e eventos persistentes. O limite de 32 aliados é uma
proteção de validação/transporte, não uma decisão de tamanho ideal
do grupo. O anfitrião executa a simulação e valida as ordens.

O modelo distingue sete estados:

| Estado | Significado na base | Transição de referência |
|---|---|---|
| `following` | Acompanha o responsável | Enviar ao abrigo |
| `to_shelter` | Viaja fisicamente até a base | Chegada efetiva |
| `waiting` | Aguarda na base | Chamado autorizado |
| `returning` | Retorna ao grupo | Chegada efetiva ao destino atualizado |
| `trapped` | Preso em encontro de perigo | Resgate verificado ou morte |
| `kidnapped` | Capturado em encontro de perigo | Resgate verificado ou morte |
| `dead` | Saúde zero, estado terminal | Nenhuma transição de recuperação na campanha |

Fuga, desvio de infectados e bloqueios de rota são estados de movimento,
não novos estados persistentes de relacionamento. A rota pode ficar
bloqueada por ausência de responsável, abrigo ou passagem; ordem recebida
não significa chegada. Na base, chamar exige estado de espera; o
GDD Vivo registra ampliação posterior desse comportamento.

Os encontros de perigo durante viagem solo existem, porém a configuração
padrão está desabilitada e a taxa inicial é zero. Quando configurados,
só iniciam após presença física de ameaças válidas, com posição
aproximada e prazo; resgate exige verificação do mundo e encaminha o
aliado ao abrigo. Os prazos padrão de 120 segundos de cada tipo e o
raio aproximado de 30 m são parâmetros do modelo, não metas aprovadas
de dificuldade. Não confundir tempo do evento com minutos do calendário.

**Integração posterior relatada:** o [GDD Vivo](../GDD.md) da pasta
principal, consultado em 2026-12-07, registra T18–T29: recrutamento de
Lia por conversa e confirmação, pista no painel de Aliados, fuga e
defesa, mudança de abrigo, reconexão, chamada durante a ida à base e
replicação de saúde e animações. Esses itens não estão todos na base
commitada desta branch. Validá-los no código efetivamente integrado
antes de tratá-los como contratos de uma versão entregue. A frente
`multi-ia/aliados-npc` também tem trabalho próprio e não foi alterada.

### Dimensões de personalidade propostas

| Dimensão | Manifestação observável | Limite de design |
|---|---|---|
| Prudência | Prefere evitar contato e procurar uma rota alternativa | Não detectar perigo atrás de obstáculos sem evidência |
| Coragem | Tolera exposição necessária para cumprir um objetivo | Não equivale a invulnerabilidade ou agressão automática |
| Sociabilidade | Inicia ou responde a interações coerentes com o contexto | Não obrigar conversa durante urgência |
| Competência | Favorece tarefas que sabe executar | Não conceder recursos ou habilidades inexistentes |
| Confiabilidade | Mantém compromissos e comunica impedimentos | Não confundir indisponibilidade física com deslealdade |

Estas dimensões são vocabulário para avaliação de personagens, não
campos de save, escalas numéricas ou árvores de habilidade. Não
atribuir traços específicos a Lia sem revisão do usuário.

### Recrutamento e relações: fluxo proposto

1. **Encontrar:** perceber uma presença humana por pistas legítimas,
   sem revelar o mundo inteiro.
2. **Conversar:** compreender o que a pessoa precisa ou oferece e
   distinguir conversa de aceitação de convite.
3. **Convidar:** confirmar explicitamente a intenção; em coop, resolver
   concorrência no anfitrião, sem duplicar NPC ou responsável.
4. **Cooperar:** emitir ordens compreensíveis, observar deslocamento,
   saúde, bloqueio e chegada; deixar decisões de autopreservação
   perceptíveis.
5. **Reavaliar:** responder a mudanças de abrigo, ausência do responsável,
   perigo e perda. Não inventar traição, abandono definitivo ou
   transferências automáticas de responsabilidade.

Confiança, se futuramente aprovada, deve resultar de acontecimentos
observáveis, não de bônus invisíveis por repetição de conversa. Uma
promessa cumprida, ajuda recebida ou exposição recorrente a risco são
candidatos a eventos relevantes; uma ordem impedida por colisão ou
desconexão não é evidência de quebra de confiança. Primeiro avaliar
a autonomia e a legibilidade existentes, depois decidir se um sistema
de confiança acrescentaria decisões reais.

### Conflitos e dilemas de sobrevivência

| Situação | Escolha interessante proposta | Proteção contra arbitrariedade |
|---|---|---|
| Aliado ferido e objetivo distante | Interromper a expedição ou aceitar a exposição restante | Saúde e impedimento visíveis conforme conhecimento disponível |
| Base mudou durante o trajeto | Redefinir o destino ou manter o grupo reunido | Deslocamento contínuo, sem teleporte |
| Pedido de resgate | Comparar provisões, prazo e chance de alcançar a pessoa | Ameaça real e condição de resgate verificável |
| Dois humanos convidam a mesma pessoa | Resolver uma única relação de responsabilidade | Resultado autoritativo, sem corrida de criação de registros |
| Recursos comuns escassos | Negociar prioridades de uso e retorno | Estoque real; não fabricar consumo de NPC ainda inexistente |

Nenhuma dessas escolhas implica uma mecânica de moralidade. Evitar
reputação global, facções, romances, traições aleatórias e punições
sociais automáticas antes de definir sua utilidade. Hostilidade dos
guardas em encontros configurados não prova existência de facções.

### Critérios de autonomia e continuidade

A intenção da ordem, o motivo de interrupção e o resultado devem poder
ser distinguidos. Uma decisão de autopreservação não deve apagar o
destino original silenciosamente; a retomada precisa respeitar a situação
real. A apresentação do cliente coop não toma decisões autoritativas.
Mudanças de persistência, novos campos sociais, consumo, combate ou
transferência de responsável pertencem à implementação futura e exigem
contrato de migração, validação de identidade e revisão da informação
exposta a cada jogador.

Referências da base: [modelo](../../codigo/sistema/ally_travel_state.gd),
[runtime](../../codigo/sistema/ally_travel_runtime.gd),
[ator](../../codigo/jogador/ally_travel_actor.gd),
[integração na campanha](../../codigo/sistema/expedition_campaign.gd),
[teste de modelo](../../testes/ally_travel_model_checks.gd),
[percepção](../../testes/ally_travel_perception_checks.gd),
[resgate](../../testes/ally_travel_rescue_checks.gd) e
[coop](../../testes/ally_travel_coop_checks.gd).
Ver [roteiro de revisão social](CHECKLIST.md#roteiro-de-revisão-social-task-024).


## Ecossistema de infectados e pressão dinâmica (TASK-024, rodada 5)

Proposta de design baseada na campanha 3D da revisão `5d41b19`.
O comportamento dos protótipos 2D não é evidência do runtime principal.
A frente `multi-ia/infectados-ia`, inspecionada em `64a6dfb`, possui
alterações próprias de antecipação de golpes e oclusão em 2D; não foi
modificada nesta rodada.

### Contrato atual da campanha 3D

A campanha instancia `campaign_actor.gd`, derivado de
`survival_actor_3d.gd`. Existem quatro tipos de infectados. Os tempos
abaixo são a preparação nominal do ataque no ator da campanha, não
a duração total de uma luta nem garantia de dano.

| Tipo | Preparação | Dano nominal por impacto | Papel de experiência proposto |
|---|---:|---:|---|
| Andarilho | 0,70 s | 12 | Pressão persistente; exige administração de distância |
| Corredor | 0,60 s | 12 | Reduz tempo disponível para reorganizar a rota |
| Rastejante | 0,85 s | 12 | Ameaça baixa que exige leitura do chão e do entorno |
| Especial | 0,75 s | 20 | Risco elevado, carga e possibilidade de infecção |

O corredor confirma visualmente o alvo por 0,55 s antes de iniciar
a perseguição. O especial tem janela de ataque mais longa em alcance,
resistência diferenciada à interrupção e tentativa de infecção após
golpe humano não evitado; o modelo rejeita a infecção se já houver
doença ou imunidade e aceita rolagem válida inferior a 0,35.

O ator usa quatro estados de alerta: `idle`, `investigate`,
`confirm` e `chase`. Visão depende de distância, diferença de altura,
postura e oclusão por geometria. O ruído audível pode iniciar viagem
até sua origem, sem fornecer automaticamente visão atual do emissor.
Na campanha, o orçamento de investigação sonora é limitado entre
6 e 90 segundos, conforme distância horizontal e margem de desvio;
ao chegar sem alvo visível, resta uma busca de até 6 segundos.
A memória de alvo visível é atualizada para 4 segundos. Não tratar
esses parâmetros como dificuldade já validada.

### População e continuidade

Na base, a campanha considera focos dos sobreviventes e aliados
vivos ao manter infectados no mundo. Edificações relevantes a até
160 m podem originar um guardião com ID derivado da edificação.
Novos aparecimentos evitam proximidade inferior a 18 m de sobrevivente;
registros persistidos não usam essa regra para apagar ameaças existentes.
A criação é limitada a 16 novos registros por passagem da rotina,
não a 16 infectados simultâneos no mundo. Fora de 200 m de todos os
focos, o ator é removido e seu registro conserva posição, tipo e saúde.
Morte registra identidade terminal e impede nova criação daquele guardião.
Não se infere daí uma população global em migração.

A pressão coletiva pode surgir de vários atores reagindo ao mesmo
ruído. Isso não comprova coordenação de horda, contágio de alerta entre
infectados, separação física coletiva ou simulação de migração fora dos
chunks. Esses comportamentos precisam de validação própria se forem
propostos pela frente de IA.

### Hordas: direção proposta em etapas

O objetivo é criar pressão espacial compreensível sem fabricar
ameaças invisíveis ou punir o jogador por informação que nunca teve.
Uma horda é, para fins de design, uma aglomeração de infectados
convergindo fisicamente para um estímulo ou área, não um novo tipo
de inimigo com saúde compartilhada.

| Etapa candidata | Comportamento desejado | Critério de proteção |
|---|---|---|
| 1. Convergência | Vários atores investigam uma origem audível | Cada ator tem evidência local; sem teleporte |
| 2. Circulação | Aglomeração contorna obstáculos e disputa passagem | Sem sobreposição que esconda ataques ou atravesse paredes |
| 3. Dispersão | Após perder estímulo, atores retomam busca limitada ou se afastam | Não rastrear alvo oculto indefinidamente |
| 4. Persistência | Pressão já existente mantém consequências ao sair e voltar | Identidades, morte e ferimentos não são recriados arbitrariamente |
| 5. Migração | Se aprovada, movimento entre zonas altera risco local ao longo do tempo | Exige contrato de população, autoridade, custo e persistência antes de implementar |

Nenhuma etapa obriga criar um gestor global, um diretor de dificuldade
ou novos campos de save. A primeira prova deve usar o menor cenário
possível com atores existentes. Só introduzir uma estrutura coletiva
quando a observação demonstrar um problema que a IA individual não resolve.

### Pressão e contrajogo

- **Ruído:** disparos e ações ruidosas podem atrair ameaças; o jogador
  deve perceber o benefício imediato e o risco posterior. Furtividade
  não elimina automaticamente o ruído de um disparo.
- **Noite e visibilidade:** alterações de percepção e iluminação
  devem ser distinguíveis. Atmosfera não justifica ataque sem pista
  ou aquisição de alvo através de geometria.
- **Abrigo:** pressão em uma entrada deve ter causa física; barricadas
  danificadas não devem voltar intactas por mudança de chunk.
- **Fuga:** saída lateral, quebra de linha de visão e silêncio são
  hipóteses de contrajogo a observar; abandonar a luta é opção legítima.
- **Coop:** host resolve aquisição de alvo, movimento, impactos e morte.
  Cliente representa o estado recebido, sem criar sua própria população.

Não fixar frequência, tamanho ideal de horda, população por distrito,
tempo de recuperação entre encontros ou escalonamento conforme progresso
sem medir as condições atuais. Danger nominal do distrito não é
probabilidade de ataque; evitar convertê-lo diretamente em multiplicador.

### Métricas para comparar alternativas

Registrar origem do estímulo, atores elegíveis, tempo até investigação,
tempo até chegada, distância percorrida, concentração máxima, bloqueios,
contatos e impactos; distinguir causa de alerta e consequência. Para
uma expedição, registrar duração ativa, recursos gastos, dano recebido,
possibilidade de fuga e motivo do encontro. Para desempenho, anotar
número de atores ativos, custo de simulação e tempo de frame p50/p95,
na mesma máquina, revisão e resolução. Não estabelecer um orçamento
de desempenho sem referência da frente responsável.

Fontes da base: [ator da campanha](../../codigo/jogador/campaign_actor.gd),
[ator 3D](../../codigo/jogador/survival_actor_3d.gd),
[contexto autoritativo](../../codigo/sistema/campaign_avatar_context.gd),
[campanha](../../codigo/sistema/expedition_campaign.gd),
[modelo de infecção](../../codigo/sistema/full_session.gd),
[ruído](../../testes/campaign_noise_travel_checks.gd),
[combate](../../testes/campaign_combat_full_checks.gd),
[percepção de aliados](../../testes/ally_travel_perception_checks.gd).
Ver [roteiro de revisão dos infectados](CHECKLIST.md#roteiro-de-revisão-dos-infectados-task-024).


## Ecossistema ambiental, clima e ciclos naturais (TASK-024, rodada 6)

Direção proposta: o ambiente deve oferecer condições legíveis que
influenciem a escolha de rota, horário e abrigo. Realismo visual não
implica, sozinho, uma nova regra de sobrevivência. A base verificada
é `5d41b19`; melhorias paralelas são identificadas separadamente.

### Calendário e condições existentes

O relógio compartilhado avança 1,5 minuto de jogo por segundo simulado
em velocidade normal. Um dia corresponde a 960 segundos simulados
(16 minutos); seis horas correspondem a 240 segundos (4 minutos).
Pausas e aceleração do sono alteram a relação com o tempo de parede.

A condição ambiental é calculada por
`posmod(seed + floor(elapsed_minutes / 360), 3)` e alterna
entre calma, vento e agitação em intervalos de seis horas do jogo.
É reproduzível por semente e tempo acumulado, sem sorteio independente
no cliente. Não constitui um simulador meteorológico.

| Condição | Raio efetivo do ruído | Alcance visual nominal do infectado |
|---|---:|---:|
| Calma, dia | 1,00 × raio base | 6,5 m |
| Vento, dia | 0,70 × raio base | 6,5 m |
| Agitação, dia | 1,00 × raio base | 7,7 m |
| Calma, noite | 1,20 × raio base | 8,5 m |
| Vento, noite | 0,84 × raio base | 8,5 m |
| Agitação, noite | 1,20 × raio base | 9,7 m |

A janela noturna dessa regra é das 18h às 6h. Os alcances são
anteriores aos demais fatores de exposição, postura, oclusão e
diferença de altura; não são distâncias garantidas de detecção.
A iluminação tem contrato próprio de sol, lua e sombras, e não
deve ser confundida com a fórmula de percepção.

### Água, solo e vegetação na base

A geografia v6 define corpos d'água, canal e travessias. A rotina
de streaming cria superfícies e barreiras de água profunda,
subtraindo as áreas de travessia; pontes, vau e passarela têm
tratamento específico. A consulta de passagem considera água,
paredes, penhascos, limites e árvores. Não deduzir possibilidade
de nadar, beber diretamente do rio, correnteza que arraste
personagens ou mudança dinâmica de navegabilidade a partir
da mera aparência da superfície.

Grama e arbustos reagem localmente à cápsula real do personagem,
mantendo raízes e conexões. A deformação temporária se recupera,
respeita pausa e é liberada junto ao chunk. Na base essa interação
não concede coleta, dano ou novas regras de deslocamento. A
reconstrução do chunk preserva a composição estática da semente,
não acumula deformação visual histórica.

Não foram encontrados campos de temperatura corporal, hipotermia
ou umidade do personagem nos modelos de sessão e campanha
inspecionados. Isso não exclui efeitos visuais de água ou chuva
em outras frentes; não documentá-los como mecânicas fisiológicas.

### Frentes paralelas consultadas em 2026-12-07

| Frente | Revisão observada | Evidência e limite |
|---|---|---|
| Água e canal | `0e6857c` | V101: grid de inundação, adaptador de streaming, perfil/empacotamento de texturas e testes novos no protótipo |
| Vegetação | `8cbf5d9` | Refinamento de gradiente e translucidez no shader de grama |
| Iluminação | `4b6fa93` | Referência ancestral da base; não representa por si só todas as alterações locais |
| Materiais e efeitos | `6bbf019` | Topologia de fraturas e relevo aparente de solo no shader residencial |

São revisões de branches locais, não uma composição integrada
validada. O [GDD Vivo](../GDD.md) deve ser consultado para mudanças
posteriores. Esta tarefa não importa assets nem modifica os
worktrees responsáveis.

### Proposta de integração ambiental

| Camada | Consequência desejada | Condição para evoluir |
|---|---|---|
| Iluminação e clima | Hora e exposição reconhecíveis por sinais coerentes | Preservar leitura e autoridade do relógio; não alterar regras por um shader |
| Chuva e umidade | Superfícies respondem de modo gradual e localizado | Distinguir água superficial, umidade residual e efeito transitório |
| Hidrologia | Água pode ocupar áreas baixas e alterar rotas, se aprovada | Provar continuidade entre chunks, balanço hídrico e passagem efetiva |
| Vento e vegetação | Movimento natural e resposta localizada ao contato | Não criar deslocamento, dano ou coleta sem contrato de gameplay |
| Temperatura | Possível incentivo para buscar proteção ou planejar horário | Só introduzir se houver decisão útil; validar causa, feedback, recursos e recuperação |
| Abrigo e exposição | Diferenciar local protegido de exterior | Não confundir cobertura visual com proteção funcional; exigir regra verificável |

Temperatura e umidade corporal, se forem aprovadas, exigem definição
de unidade, fontes, limites, atualização pelo relógio, proteção,
recuperação, persistência e comportamento em coop. Não estabelecer
estações, temperaturas reais, taxas de chuva, punições ou custos
antes de medir e aprovar o efeito na experiência.

### Contrato de integração e continuidade

Separar três níveis de responsabilidade:

1. **Apresentação:** luz, reflexos, chuva, umidade aparente, vento e
   deformações transitórias. Não escrevem saúde, inventário ou passagem.
2. **Ambiente simulado:** parâmetros compartilhados, estado físico
   persistente quando necessário e consulta de condições locais.
   Qualquer dado que altere gameplay deve ter autoridade definida.
3. **Gameplay:** consequências verificáveis sobre deslocamento,
   exposição ou recursos. Depende de critérios aprovados e não de
   aparência da superfície ou leitura direta de uma textura.

O jogador precisa perceber uma mudança que afete decisões antes
de sofrer sua consequência. Se uma inundação futura bloquear
uma passagem, a navegação, a colisão e o feedback devem concordar;
se o efeito for apenas visual, a travessia original deve continuar
válida. Evitar duplicação de relógios, clima local divergente em
coop e persistência de deformações que deveriam ser transitórias.

Fontes da base: [campanha](../../codigo/sistema/expedition_campaign.gd),
[percepção](../../codigo/sistema/campaign_avatar_context.gd),
[sessão](../../codigo/sistema/full_session.gd),
[dados de sessão](../../dados/itens/conteudo_sessao.gd),
[geografia](../../codigo/mundo/world_layout.gd),
[streaming](../../codigo/sistema/streamed_environment.gd),
[perfil de iluminação](../../dados/iluminacao/campanha.tres).
Ver [roteiro de revisão ambiental integrada](CHECKLIST.md#roteiro-de-revisão-ambiental-integrada-task-024).


## Construção, fortificação e infraestrutura de abrigo (TASK-024, rodada 7)

Direção proposta: uma base deve ser uma conquista logística, não uma
zona de invulnerabilidade. Construir significa adaptar um edifício
existente, investir recursos e preservar a possibilidade de sair.
A referência funcional é a revisão `5d41b19`, separada das evoluções
registradas no GDD Vivo e na frente de construção.

### Ciclo de estabelecimento e mudança

| Etapa | Contrato da base | Critério de experiência |
|---|---|---|
| Reconhecer | Inspeção pessoal das salas por visita física | Distinguir sala visitada de ameaça eliminada |
| Preparar | Fabricar cama com receita configurada e espaço disponível | Exibir custo e motivo de recusa; sem fabricar itens grátis |
| Instalar | Uma cama por edifício; área válida de 1 × 2 m no piso | Não bloquear parede, escada ou ultrapassar interior |
| Ativar | Todas as salas inspecionadas pelo ator, cama, proximidade e ameaça autoritativamente descartada | Explicar impedimento; barricada não é requisito |
| Operar | Uma base ativa compartilhada; acesso ao estoque pelo interior | Distinguir inventário pessoal, estoque comum e capacidade |
| Defender | Fechar ou reforçar entrada e reparar quando permitido | Indicar proteção efetiva, dano e risco de bloquear saída |
| Transferir | Esvaziar estoque, recuperar cama e ativar outro local | Não perder materiais silenciosamente nem transferir investimento do edifício |

O modelo rejeita ativação quando já existe outro abrigo ativo.
Inspeção não depende de possuir mapa; um integrante não usa a inspeção
pessoal de outro para ativar. A propriedade histórica da cama não
implica propriedade exclusiva da base. Morte definitiva de seu
instalador não apaga o abrigo da equipe.

### Economia de construção: distinguir revisões

| Ação | Base desta branch | Padrão posterior relatado no GDD Vivo |
|---|---|---|
| Fabricar cama | Receita vazia, indisponível em modo normal | 2 sucatas |
| Reforçar entrada | 1 sucata | 1 sucata |
| Reparar barricada | Receita vazia, indisponível em modo normal | 1 sucata |
| Expandir depósito | 8, 16 e 24 sucatas, sucessivamente | Consultar revisão integrada |

O T14 do [GDD Vivo](../GDD.md), consultado em 2026-12-07, registra
as receitas padrão posteriores e a preservação das receitas
personalizadas ao carregar checkpoints. Não importar esses valores
nesta branch documental nem interpretar custo vazio como gratuito.
A fabricação de cama e o reforço/ reparo usam materiais carregados;
a expansão usa sucata do depósito compartilhado.

O depósito tem capacidade inicial 24 e amplia para 40, 64 e 96.
O investimento acumulado para a capacidade máxima é 48 sucatas,
excluindo outros gastos. Ao abandonar uma base, o nível de
armazenamento fica associado ao edifício, assim como as barricadas
existentes; o jogador recupera a cama se houver espaço. O estoque
precisa estar vazio antes do abandono; nenhuma transferência
automática é criada. Abandono de base legada sem cama não inventa
uma restituição.

### Defesa e manutenção

Porta comum fechada tem 30 HP; reforço tem 100 HP e fica fechado.
Reforçar emite ruído com raio base de 20 m. Na rotina de dano
da campanha, um infectado elegível a até 1,5 m causa 12 HP/s
à entrada fechada (especial: 20 HP/s). Inatividade, cooldown,
atordoamento e queda impedem a contribuição daquele atacante.
A zero HP, a entrada destruída deixa de existir no registro.

| Resistência inicial | Um atacante comum | Um especial |
|---|---:|---:|
| Porta de 30 HP | 2,5 s | 1,5 s |
| Reforço de 100 HP | 8,33 s | 5 s |

Os tempos são limites teóricos sob contribuição contínua de um
único atacante, sem reparo ou mudança de elegibilidade. Não são
durações medidas nem promessa de proteção. A rotina pode receber
contribuições de vários atacantes elegíveis. Reparo exige entrada
reforçada danificada ainda existente, proximidade, receita não
vazia, materiais e verificação de ausência de ataque; restaura
100 HP. Não recria barreira destruída.

### Descanso e segurança operacional

Na base, dormir em piso válido não exige ativar abrigo; uma ameaça
detectada impede início e interrompe sono. A aceleração até 60 vezes
depende de todos os jogadores ativos conectados dormirem; o alvo do
sono é 6h do relógio do jogo. Sono em abrigo ativo suspende fome e
sede e tem recuperação de saúde própria, mas a infecção continua.
Isso não transforma a base em imunidade a ataques.

A branch independente `multi-ia/abrigo-construcao` foi observada
em `9c20738`, com avaliação de defesas ativas e interrupção de
sono inseguro, incluindo testes do modelo. O contrato detalhado de
segurança deve ser revisto na versão integrada; não assumir que
essa evolução já está nesta base documental.

### Infraestrutura futura: priorizar decisões, não quantidade de objetos

| Camada candidata | Valor de gameplay | Dependências e limites |
|---|---|---|
| Proteção de entradas | Ganhar tempo de reação | Colisão, acesso, dano e fuga verificáveis |
| Depósito e oficina | Sustentar saídas e manutenção | Estoque único, custos reais, acesso autorizado |
| Zonas de descanso | Escolher momento e local de recuperação | Exposição, ameaça e relógio compartilhado |
| Água e energia | Planejar abastecimento e autonomia | Só após contrato de recurso e uso; sem gerar suprimentos grátis |
| Organização de aliados | Preparar expedição e coordenar retorno | Preservar responsabilidade e movimento físico; tarefas de NPC não aprovadas |
| Expansão física | Adaptar o local a novas necessidades | Exige validação de geometria, navegação, streaming e persistência |

Não fixar receitas de novos objetos, geradores elétricos, estações
de tratamento, produção agrícola ou postos de guarda nesta rodada.
Antes de introduzir qualquer infraestrutura, explicar qual escolha
ela acrescenta, o que custa, o que acontece na falha e como a base
permanece migrável. Evitar cadeia obrigatória de fabricação que
bloqueie a sobrevivência inicial sem alternativa.

Fontes: [estado da campanha](../../codigo/sistema/campaign_state.gd),
[runtime](../../codigo/sistema/expedition_campaign.gd),
[modelo de sessão](../../codigo/sistema/full_session.gd),
[dados de sessão](../../dados/itens/conteudo_sessao.gd),
[modelo de abrigo](../../testes/building_shelter_model_checks.gd),
[abrigo no runtime](../../testes/building_shelter_runtime_checks.gd).
Ver [roteiro de revisão de bases](CHECKLIST.md#roteiro-de-revisão-de-bases-task-024).


## Combate, ferimentos e sobrevivência tática (TASK-024, rodada 8)

Direção proposta: lutar deve ser uma decisão de sobrevivência, não
a forma obrigatória de avançar. A ameaça deve ser legível e o jogador
deve poder comparar esforço, exposição, ruído, desgaste e possibilidade
de abandonar o confronto. Referência funcional: campanha 3D na revisão
`5d41b19`; parâmetros abaixo não são balanceamento aprovado.

### Orçamento de ações do jogador

Valores nominais, sem habilidades, condições ambientais ou modificadores.
Desgaste é medido em pontos de durabilidade de uma instância de arma.

| Ação | Vigor inicial | Dano nominal | Desgaste | Raio base de ruído |
|---|---:|---:|---:|---:|
| Golpe comum | 12 | 25 | 4 | 3,5 m |
| Golpe pesado acertado | 28 | 55 | 9 | 3,5 m |
| Empurrão | 18 | Não aplica dano direto | 0 | 4 m |
| Esquiva | 22 | Não aplica dano direto | 0 | — |
| Finalização ou execução furtiva concluída | 20 | Elimina alvo elegível | 8 | 1,8 m |
| Disparo | Sem cobrança por `_pay` | 35 | 2 | 32 m |

O golpe comum possui animação de 0,38 s, impacto quando restam
0,20 s e cooldown nominal de 0,55 s. Golpe pesado exige habilidade,
cobra esforço ao iniciar a preparação e depende de segurar por
pelo menos 0,40 s antes de soltar. Soltar cedo produz golpe comum
sem restituição do esforço inicial. Golpe comum que erra ainda
desgasta a arma; pesado que erra não cobra desgaste no impacto.
Interrupção e falha não são sinônimos de erro de alcance.

A esquiva dura 0,28 s; a janela inicial de 0,14 s pode abrir
contra-ataque com habilidade. Empurrão e contra-ataque possuem
efeitos distintos conforme tipo de infectado. O especial não admite
finalização contextual, e sua interrupção por empurrão ou golpe
pesado depende da preparação do ataque.

Execução exige arma e alvo elegível, proximidade e linha livre;
execução furtiva exige postura agachada e abordagem traseira de alvo
que não esteja perseguindo nem confirmando. A duração base é 1 s
para finalização e 1,1 s para furtividade. Interrupção pode produzir
ruído de 12 m e, em furtividade, disputa temporária. Não prometer
morte silenciosa quando uma ação foi interrompida.

### Armamento e logística

A arma de fogo usa carregador de quatro munições no runtime e
recarga nominal de 2,2 s, com consumo de munição da mochila na
conclusão. Um dano que interrompe recarga não transfere munição.
O disparo tem cooldown de 0,4 s, desgaste e ruído mesmo sem acerto;
dispersão depende de movimento, corrida, habilidade e recuo. A linha
de colisão pode impedir acerto; não há bônus de dano por habilidade
de mira no modelo inspecionado.

Armas equipadas possuem identidade, durabilidade inicial 100 e
manuseio por instância. Destruição remove a instância e sua melhoria.
Reparo de arma existente usa sucata do depósito em abrigo ativo:
arredondar para cima (100 menos durabilidade) vezes 0,08, com
multiplicador 0,5 após especialização de oficina. Melhoria de
manuseio custa quatro sucatas e não pode ser comprada duas vezes
para a mesma instância.

Exemplo de cálculo, não previsão de encontro: uma arma a 75%
de durabilidade custa duas sucatas para reparar (uma com a
especialização). Um carregador completo, se todos os disparos
ocorrerem, consome quatro munições e oito pontos de durabilidade
antes dos modificadores; não equivale a quatro acertos.

### Consequências físicas e recuperação

Na base, saúde é um valor geral, e dano interrompe ações de combate,
sono e ajuda em andamento conforme o controlador. A infecção possui
progressão própria (V2 e V5); não confundir ferimento ordinário,
queda e morte definitiva. Saúde zero inicia queda recuperável com
15 segundos simulados. Expirada a janela, a carga e armas existentes
são deixadas em bolsa quando houver conteúdo, e o retorno depende
de local sem ameaça. A bolsa expira após 720 minutos de jogo.
A morte definitiva por infecção segue contrato separado.

Não há modelo de ferimentos anatômicos, sangramento localizado,
fraturas ou tratamento de membros nos campos de sessão inspecionados.
Essas ideias são opcionais: antes de introduzir qualquer uma, definir
causa observável, efeito funcional, tratamento, recuperação, limites
de acumulação e persistência. Evitar duplicar a função da infecção
ou transformar todo golpe em incapacidade prolongada.

### Divergências para revisão técnica

- `counter_window_duration()` anuncia 0,70 s quando habilitada, mas
  `receive_attack()` no runtime atribui 0,85 s ao contra-ataque.
- `melee_recovery_duration()` calcula recuperação com manuseio,
  porém `_start_swing()` fixa cooldown em 0,55 s.
- `detection_scale()` expõe 0,80 para a habilidade de detecção
  agachada; `campaign_actor.can_see_player()` aplica 0,65 ao alcance
  quando a habilidade está presente.

Registrar essas diferenças como pendências de coerência entre modelo,
runtime e apresentação, não como correções já executadas. A decisão
sobre valores finais pertence à frente de combate/percepção. A branch
`multi-ia/combate-armas` foi observada em `7276836`, com alterações
de impacto pesado e preservação do alvo de contra-ataque; reavaliar
as divergências na revisão integrada antes de abrir correção.

### Escolhas e critérios de experiência

| Situação | Decisão a preservar | Sinal de desequilíbrio |
|---|---|---|
| Ameaça isolada | Evitar ou lutar conforme recursos | Combate sempre mais vantajoso que evitar |
| Vários infectados | Recuar, reorganizar ou enfrentar | Sequências sem espaço para resposta |
| Arma próxima de quebrar | Reparar, trocar ou conservar | Destruição inesperada sem indicação |
| Pouca munição | Reservar ou gastar sob risco | Disparo sem consequência logística |
| Ferimento durante ação | Interromper, recuperar ou buscar apoio | Ação concluída apesar de interrupção |
| Retorno após queda | Buscar carga ou preservar segurança | Retorno ou recuperação sem risco verificável |

Medir recursos e dano por encontro, tempo de exposição, ações
interrompidas, custo por eliminação, possibilidade de fuga e
compreensão do feedback. Não definir taxa ideal de sucesso,
multiplicador de dano ou novos ferimentos sem ensaio humano.

Fontes: [combate da campanha](../../codigo/combate/campaign_combat.gd),
[modelo de sessão](../../codigo/sistema/full_session.gd),
[ator](../../codigo/jogador/campaign_actor.gd),
[estado](../../codigo/sistema/campaign_state.gd),
[runtime](../../codigo/sistema/expedition_campaign.gd),
[combate funcional](../../testes/campaign_combat_full_checks.gd),
[combate jogável](../../testes/campaign_playable_combat_checks.gd).
Ver [roteiro tático](CHECKLIST.md#roteiro-de-revisão-tática-task-024).


## Economia de sobrevivência, fabricação e logística (TASK-024, rodada 9)

Direção proposta: a economia deve recompensar a preparação, a
diversidade de rotas e o uso responsável dos recursos, não a
repetição mecânica da coleta. Referência funcional: `5d41b19`.
Não introduz moeda, comércio, produção automática ou receitas novas.

### Classificação dos recursos

O catálogo possui 16 tipos de itens carregáveis/armazenáveis. Armas
equipadas têm instâncias próprias, separadas das unidades da mochila.

| Grupo | Tipos existentes | Papel econômico |
|---|---|---|
| Provisões | food, water, medicine | Consumo e recuperação |
| Tratamento especial | cure | Resolver infecção; imunidade temporária |
| Materiais | scrap, ammo | Construção, manutenção, melhoria, recarga |
| Conhecimento | quatro manual_* | Habilidade especial após estudo no abrigo |
| Comunicação | radio | Comunicação com carga limitada |
| Cartografia | paper, pencil, pen, map | Fabricação e acesso ao mapa pessoal |
| Infraestrutura | bed | Instalação de abrigo |

O sobrevivente inicial solo começa com 2 alimentos, 2 águas, 1 medicamento e
4 unidades de munição de reserva: 9 das 12 unidades da mochila,
além de duas armas equipadas. O carregador inicial de quatro
munições é estado separado do combate, não parte das nove unidades.
A capacidade restante inicial é três unidades. Não interpretar a
capacidade por unidade como peso em quilogramas ou volume físico.

### Oferta: estoque inicial e renovação

| Recipiente | Estoque básico inicial | Renovação por ciclo |
|---|---|---|
| Despensa | 1–3 alimentos, 1–2 águas | Mesmas faixas, novo conteúdo determinístico |
| Médico comum | 1–3 medicamentos, 1 água | Mesmas faixas; chance de cura de 10% |
| Ferramentas/outros | 1–4 sucatas | Mesma faixa |
| Ferramentas/outros em segurança | Sucata e 2–5 munições | Mesmas faixas |
| Recipiente hospital_cure | 1 cura e 2 medicamentos | 1 cura e 1–3 medicamentos |

Despensas e caixas de ferramentas dos distritos residencial e
comercial incluem papel e uma ferramenta de escrita, inclusive
na renovação. Recipientes gerados sem conteúdo fixo têm sorteios
iniciais de 4% para um manual entre quatro tipos e 2,5% para rádio;
o método de renovação inspecionado não repete esses sorteios.
São probabilidades por recipiente elegível, não por expedição;
não garantem disponibilidade de um manual específico em cada semente.

O ciclo de reposição substitui o saldo restante, não soma uma
entrega ao estoque anterior. Intervalos variam de 720 a 2.400 minutos
de jogo. Semente, ID do recipiente e ciclo determinam seu conteúdo.
O saque é individual por sobrevivente, enquanto armas encontradas
no cenário são recursos discretos compartilhados. A entrada de uma
identidade nova inicializa seu saque no ciclo vigente; reconexão
não equivale a uma nova identidade ou a nova geração de estoque.

### Transformações e consumo

| Operação | Entrada | Saída ou efeito |
|---|---|---|
| Fabricar mapa | 1 papel + 1 lápis ou caneta | 1 mapa; libera uma unidade líquida da mochila |
| Fabricar cama | Receita configurada, em itens carregados | 1 cama; receita vazia não autoriza fabricação |
| Estudar manual | 1 manual do estoque, abrigo ativo e presença nele | Habilidade especial, sem compra por XP |
| Reparar arma | Sucata do depósito conforme desgaste | Restaura instância existente |
| Melhorar manuseio | 4 sucatas do depósito | Uma melhoria por instância |
| Recarregar | Munição da mochila | Munição no carregador, só na conclusão |
| Consumir provisão | Item carregado ou armazenado quando autorizado | Recuperação limitada ao teto do atributo |
| Transmitir rádio | Carga, rádio carregado e ligado | Comunicação; desgaste de 0,2 ponto/s de transmissão |

O primeiro mapa recebe prioridade automática na coleta somente
quando todos os ingredientes faltantes podem ser completados e
cabem na mochila. Lápis tem preferência sobre caneta. A receita
consome ambos os ingredientes, não apenas o papel.

O rádio inicia com carga 100; à taxa nominal, 500 segundos de
transmissão contínua esgotariam a carga. Recepção não cobra essa
taxa. Não inferir recarga, baterias fabricáveis ou restauração
da carga pela troca de rádio sem um contrato explícito.

### Fluxo de estoque e perdas

A prévia de depósito não reserva espaço nem modifica o estado.
A confirmação recalcula o que cabe e transfere apenas o aceito,
em ordem determinística do catálogo; excesso permanece na mochila.
A retirada é limitada pelo saldo e espaço carregável. Em coop,
o depósito é compartilhado e não deve ser contabilizado uma vez
por jogador ao medir a riqueza do grupo.

Uma bolsa deixada após queda expirada mantém itens e armas
existentes até recuperação ou expiração. Recuperação de itens
pode ser parcial; arma da bolsa exige slot equipado vazio e
preserva identidade e desgaste. Arma nova encontrada no cenário
substitui a instância equipada, sem operação de troca ou reserva
da anterior neste caminho. Reavaliar se o feedback comunica essa
perda antes da substituição; não documentar devolução inexistente.

### Contabilidade para avaliação

Para cada tipo de item, registrar estoque inicial, fontes externas,
consumo, materiais transformados, perdas e saldo final. Transferência
entre recipiente, mochila, depósito e bolsa não é geração de item.
Na renovação, a substituição de saldo é uma entrada/saída explícita;
não contar cada unidade gerada como coletada. Para armas, distinguir
instância, durabilidade e melhoria; para munição, incluir carregador.
XP e saúde são métricas separadas, não moedas fungíveis.

Para saldo de mochila + depósito + bolsas, aplicar:
saldo final = saldo inicial + coleta externa + saídas de fabricação
- consumo - insumos de fabricação - perdas. Contar cada estoque
comum uma única vez; não incluir recipientes no saldo transportado.
Na munição, incluir carregador ou tratar carregamento/disparo como
eventos separados para não confundir transferência e consumo.

### Cadeias produtivas propostas

Priorizar expansão apenas quando uma necessidade real não for
atendida pelas receitas existentes. Antes de propor nova cadeia,
identificar fonte do insumo, ação de transformação, capacidade,
produto, custo de oportunidade e falha. Exemplos candidatos:
tratamento de água, manutenção especializada e produção de
provisões em abrigo. Nenhum deles possui receita aprovada nesta rodada.

Evitar ciclos produtivos que gerem recursos sem contrapartida,
receitas circulares sem fonte inicial e dependências obrigatórias
de uma única fonte aleatória. Comparar solo e coop considerando
que a oferta pessoal pode crescer com novas identidades enquanto
a infraestrutura comum tem capacidade fixa. Não concluir que
isso constitui exploração indevida antes de medir a política de
entrada de jogadores e os custos reais do grupo.

Fontes: [dados](../../dados/itens/conteudo_sessao.gd),
[sessão](../../codigo/sistema/full_session.gd),
[oferta](../../codigo/mundo/world_layout.gd),
[estado](../../codigo/sistema/campaign_state.gd),
[runtime](../../codigo/sistema/expedition_campaign.gd),
[combate](../../codigo/combate/campaign_combat.gd),
[saque pessoal](../../testes/physical_personal_loot_checks.gd).
Ver [roteiro econômico](CHECKLIST.md#roteiro-de-revisão-econômica-task-024).


## Exploração, geração procedural e orientação (TASK-024, rodada 10)

Direção proposta: conhecer o mundo deve ser parte da sobrevivência.
Variar a geografia sem perder rotas possíveis, referências espaciais
ou recursos essenciais. A exploração deve produzir decisões, não
apenas preencher porcentagens. Referência funcional: revisão
`5d41b19`, geração v6.

### Escala e identidade do mundo

O mapa mede 8.192 × 8.192 m (67,108864 km² de área nominal),
dividido em chunks de 128 m, ou 64 × 64 = 4.096 chunks teóricos.
A área urbana nominal mede 2.560 × 2.048 m; seu deslocamento
varia em múltiplos de 128 m. Há oito locais de retorno rodoviário
distintos, e o hospital pode ocupar o lado norte ou sul da cidade.
Não interpretar área total como área efetivamente caminhável.

Semente e versão de geração são parte da identidade persistente.
O gerador oferece as versões 1 a 6; semente zero solicita uma
semente automática não nula. Uma mesma semente e versão devem
reproduzir geografia, edifícios, conteúdo inicial e marcos
compatíveis. Uma alteração que muda a geografia persistida não
deve ser distribuída como mera substituição cosmética.

### Diversidade condicionada

Mata, campos, vila residencial, centro comercial e Hospital
Santa Luz são regiões garantidas. As condições abaixo são
probabilidades nominais do código, não frequências observadas
em uma amostra de mundos.

| Região opcional | Primeiro sorteio | Segundo sorteio condicionado | Chance marginal do segundo |
|---|---:|---:|---:|
| Transporte | 55% | Depósito ferroviário: 40% | 22% |
| Segurança | 12% | Quartel: 15% | 1,8% |
| Serviços públicos | 65% | Segundo distrito: 45% | 29,25% |
| Rural | 60% | Fazendas do sul: 45% | 27% |
| Rio | 60% | Várzea: 45% | 27% |
| Litoral | 30% | — | — |
| Lago | 35% | — | — |

Clínica de bairro e pátio industrial têm sorteios próprios de
60% cada. A oficina periférica e a casa rural são garantidas
como referências de suprimentos. A cura inicial do hospital
fica em uma sala médica/laboratório de piso superior escolhida
pela semente. Esses dados servem à revisão interna, não devem
ser expostos como coordenadas ou spoilers no mapa do jogador.

Variar a exploração pela combinação de presença de regiões,
lotes, caminhos, travessias, conteúdo e risco. Não confundir
variação estatística com qualidade espacial: um lote diferente
que impede uma passagem necessária é falha, não diversidade.

### Garantias de navegabilidade

O gerador mantém rede arterial, ruas, caminhos e travessias,
com consultas de passagem e rota. Em distâncias inferiores a
240 m pode aceitar rota local válida; a consulta de longa
distância usa acesso à rede rodoviária. Isso não equivale a
um itinerário de navegação exibido ao jogador nem garante
passagem após qualquer mudança dinâmica futura.

A rota para o hospital deve ser possível a partir dos oito
retornos, com portas, corredores e escadas fisicamente
utilizáveis. Travessias de rio têm alternativas conforme
geografia; árvores, paredes e penhascos não devem contradizer
a consulta de passagem. Marcos da v4–v6 são posicionados
após os refinamentos de lotes; não deslocar conteúdo
persistente para encaixar um asset sem avaliar geração.

### Cartografia: conhecimento versus progressão

| Camada | Regra existente |
|---|---|
| Progressão física | Célula de exploração de 16 m e POIs próximos até 32 m da área do edifício; recompensa pessoal independente da posse de mapa |
| Registro pessoal | Requer mapa físico carregado; registra terreno percorrido e traços de ruas/interiores |
| Interior | Registro de sala por posição e piso válidos; traço interno em células de 2 m |
| Observações | Informação com horário; obsoleta após mais de 60 minutos de jogo |
| Anotações | Até 10 pontos, um destino ativo; direção geométrica, não rota calculada |

Sem mapa, a exploração física continua válida para progressão,
mas não acumula conhecimento cartográfico oculto a liberar
depois. Proximidade que concede XP de POI não é necessariamente
descoberta de interior no mapa: a visita registra edifício e
sala conforme posição/piso. A consulta de regiões conhecidas
não fornece geografia previamente revelada.

O runtime conta infectados num raio de 20 m para a observação
regional quando o ator carrega mapa; essa rotina não verifica
linha de visão para cada contado. Registrar a diferença entre
contagem de proximidade e observação sensorial: se a proposta
exigir apenas ameaças efetivamente vistas, isso precisa de
revisão de gameplay, não mudança de texto que prometa oclusão.
A observação envelhecida não é localização em tempo real.

A seta de destino aponta na direção direta do ponto marcado.
Não promete caminho livre, ponte disponível ou interior
acessível. O mapa deve deixar claro seu caráter de referência
pessoal; evitar introduzir GPS, radar de inimigos ou descoberta
automática do mapa inteiro.

### Experiência de exploração proposta

Três escalas devem cooperar: no horizonte, referências de
distrito e marcos; no trajeto, estradas, cruzamentos e
mudanças de terreno; no local, portas, corredores, placas e
suprimentos. A orientação deve funcionar mesmo antes de
fabricar mapa, sem revelar informações fora do campo de
conhecimento previsto. Registrar desorientação produtiva
(uma escolha) separadamente de desorientação por ilegibilidade
ou geometria incoerente.

Comparar rotas alternativas por tempo ativo, distância
percorrida, desvios, suprimentos encontrados, exposição,
facilidade de retorno e conhecimento adquirido. Não exigir
que todos os distritos opcionais estejam presentes ou que
todas as saídas tenham igual rendimento. Não acrescentar
novos biomas, veículos ou missões por esta documentação.

### Streaming e integração

A frente independente `multi-ia/mundo-streaming` foi observada
em `648ce6b`, com prefetch de grids de terreno dentro de
orçamento limitado e testes adicionais de refinamento.
Essa revisão não foi integrada aqui. Streaming deve preservar
suporte físico sob atores, identidade da composição estática,
estado dinâmico autorizado e capacidade de liberar chunks.
Não confundir área carregada com área descoberta, nem usar
prefetch para antecipar conhecimento cartográfico.

Fontes: [gerador](../../codigo/mundo/world_layout.gd),
[dados do mundo](../../dados/mundo/conteudo_mundo.gd),
[cartografia](../../codigo/mundo/campaign_map.gd),
[runtime](../../codigo/sistema/expedition_campaign.gd),
[streaming](../../codigo/sistema/streamed_environment.gd),
[refinamento procedural](../../testes/procedural_refinement_checks.gd),
[progressão física](../../testes/physical_map_progression_checks.gd).
Ver [roteiro de exploração](CHECKLIST.md#roteiro-de-revisão-da-exploração-task-024).


## Interface, acessibilidade e experiência do usuário (TASK-024, rodada 11)

Direção proposta: reduzir ruído visual sem esconder informações
necessárias para decidir. A interface deve apresentar o estado real
da campanha, não uma simulação independente. Referência funcional:
revisão `5d41b19`; interfaces de protótipos e alterações paralelas
não constituem evidência de uma versão integrada.

### Hierarquia do HUD existente

O HUD usa uma tela lógica de 640 × 360. O modo compacto ocupa
32 px no topo (8,89% da altura lógica), com quatro barras de
sobrevivência e valores identificados. F1 ou o botão de detalhes
expande o topo para 64 px (17,78%), mostrando condições, XP,
relógio, semente e instruções. A área de ajuda tem 40 px de altura
quando exibida. Esses valores são dimensões lógicas, não tamanhos
físicos garantidos de fonte em qualquer monitor.

| Informação | Regra de apresentação |
|---|---|
| Saúde, fome, sede, vigor | Valores legíveis no modo compacto |
| Munição carregada | Contagem mínima quando há arma de fogo, sem duplicar o modo detalhado |
| Minimap e direção | Dependem do mapa físico e destino marcado; não são radar universal |
| Estado crítico | Queda, espera de retorno, morte, pausa e encerramento permanecem explícitos |
| Arma perto de quebrar | Aviso não depende de ativar detalhes |
| Mensagem de ação | Aviso transitório nominal de 4.000 ms de relógio real, não tempo da campanha |
| Informações extensas | Acessíveis por detalhes ou páginas próprias |

Aviso transitório não deve apagar um problema persistente:
um SOS de aliado continua disponível no registro de aliados,
mesmo após desaparecer a notificação breve. O jogador deve
distinguir uma atualização de estado de um novo acontecimento.

### Navegação e relógio

Na base, há seis abas principais: Mochila, Depósito, Criação,
Oficina, Equipe e Habilidades. Mapa, configurações, abrigo e
aliados são páginas adicionais. O GDD Vivo registra reorganização
posterior com abas próprias de Abrigo e Aliados (T25); avaliar
a composição efetivamente integrada antes de alterar textos.

| Contexto | Tempo da campanha | Interação esperada |
|---|---|---|
| Gameplay normal | Ativo | Controles permitidos conforme estado do ator |
| Mochila, criação, depósito, oficina, equipe | Ativo | Consultas e comandos permitidos conforme contexto |
| Mapa | Ativo | Consulta e marcações; movimento e combate bloqueados |
| Abrigo e aliados | Ativo | Comandos validados; não assumir proteção pela abertura do menu |
| Habilidades | Pausado pelo anfitrião, inclusive consulta remota | Consulta e aquisição autorizada |
| Pausa explícita | Pausado | Retorno pelo comando previsto |

A abertura de página zera velocidade local e interrompe
ações de combate pelo controlador. A regra central de pausa
considera consulta de habilidades de qualquer participante,
pausa explícita e presença de jogadores conectados. O cliente
não executa a simulação autoritativa; isso não significa que
o mundo do anfitrião esteja pausado. Testar cada combinação
de página, modo e condição, não inferir invulnerabilidade
porque uma interface modal cobre a cena.

### Dispositivos de entrada

A base possui foco de controles Godot, navegação circular
horizontal nas seis abas e atalhos de controle: Start abre
mochila ou fecha página, Y alterna mapa, B fecha a página
aberta. Mapa aceita seleção, confirmação e remoção de marca
por mouse ou controle. Acesso sem mapa físico é recusado
com explicação da receita. F1 alterna detalhes; I, M, K, H
e J são referências de navegação da campanha, não substitutos
da inspeção do mapeamento real de entrada.

Direção proposta: toda ação necessária deve ter um caminho
descobrível e operável no dispositivo suportado. Ao recusar
uma ação, explicar o requisito faltante (material, proximidade,
ameaça, permissão, espaço, estado). Ao trocar ou reconstruir
página, manter foco em controle válido e nunca permitir que
uma linha removida herde permissão de outra. O foco visual
e o estado habilitado precisam ser distinguíveis.

### Acessibilidade e comunicação de risco

| Dimensão proposta | Critério verificável |
|---|---|
| Legibilidade | Texto, números e símbolos não cortados, sobrepostos ou ilegíveis na escala testada |
| Contraste | Medir texto e elementos essenciais contra fundos reais; não depender apenas de cor |
| Alternativas sensoriais | Ações críticas e alertas sonoros têm informação visual ou textual correspondente, quando coerente com conhecimento do jogador |
| Entrada | Navegação completa por teclado/mouse e controle nos fluxos suportados, com foco visível e saída possível |
| Movimento visual | Avaliar tremor, flashes, transições e animações; considerar redução opcional sem ocultar informação de combate |
| Carga cognitiva | Priorizar estado crítico, custo, consequência e próximo passo; detalhes disponíveis sob demanda |
| Idioma | Texto consistente, unidades e atalhos corretos; prever expansão sem cortar rótulos |

Metas propostas para avaliação de contraste: 4,5:1 para texto
comum e 3:1 para elementos gráficos essenciais; não são
certificação de conformidade nem medições já realizadas.
Não assumir que remapeamento completo, legendas, ajuste de
tamanho de texto, modo para daltonismo ou redução de movimento
já existem. São candidatos a revisão, não funcionalidades
implementadas por esta rodada.

### Feedback sensorial e imersão

Uma ação deve comunicar intenção (preparação), andamento
(quando houver duração), conclusão ou recusa e consequência.
O feedback deve refletir o estado do anfitrião em coop.
Áudio, animação, cor e texto podem se complementar, mas
não criar um segundo resultado de gameplay. Evitar informar
ameaças invisíveis por um alerta que ultrapasse a percepção
permitida. Áudio de ambiente não deve mascarar sinais de
risco indispensáveis.

A frente `multi-ia/ui-menus` foi observada em `04760f2`,
com recuperação de foco após mudanças de estado e testes.
A frente `multi-ia/audio` foi observada em `c5903a0`,
com integração de ambiência local na expedição e probe próprio.
O [GDD Vivo](../GDD.md) também relata o redesign T25.
Não combinar essas revisões nem afirmar aceite visual aqui.

Fontes: [HUD](../../codigo/interface/full_campaign_hud.gd),
[layout](../../codigo/interface/campaign_hud_layout.gd),
[navegação](../../codigo/interface/campaign_hud_navigation.gd),
[textos](../../dados/interface/textos_hud_campanha.gd),
[controlador](../../codigo/sistema/expedition_campaign.gd),
[HUD compacto](../../testes/clean_hud_checks.gd),
[HUD funcional](../../testes/full_campaign_hud_checks.gd).
Ver [roteiro de revisão de interface](CHECKLIST.md#roteiro-de-revisão-de-interface-task-024).


## Design sonoro, acústica e comunicação (TASK-024, rodada 12)

Direção proposta: o som deve reforçar identidade ambiental, leitura
espacial e decisões de sobrevivência, sem revelar informação que
o personagem não poderia obter. Referência funcional: `5d41b19`.
Separar voz humana, ruído de gameplay e apresentação sonora.

### Três contratos independentes

| Camada | Responsabilidade | Autoridade |
|---|---|---|
| Ruído de gameplay | Estímulo que pode iniciar investigação dos infectados | Host; origem, raio e condições compartilhadas |
| Apresentação sonora | Ambiência, efeitos, distância audível e mixagem | Reprodução local; não cria efeito de gameplay por si só |
| Comunicação humana | Voz de proximidade e rádio mediante consentimento | Host autoriza audiência; cliente captura e reproduz |

Na base, `emit_noise()` envia origem e raio efetivo aos infectados.
Condição de vento aplica fator 0,7; noite aplica fator 1,2.
Habilidades de furtividade podem reduzir ações pertinentes,
mas não o raio base de disparo. O modelo de audição considera
distância até a origem; não há cálculo de transmissão acústica
por materiais ou percurso de som nessa rotina. Uma parede que
bloqueia visão não garante bloqueio sonoro.

A transmissão de voz não chama `emit_noise()` no fluxo
inspecionado. Não prometer que falar atrai infectados ou que
sussurrar reduz ameaça. Se essa regra for desejada, exige
decisão explícita de gameplay e alternativa de comunicação
para quem não usa microfone; não inferir intensidade acústica
do personagem pelo volume real da voz do usuário.

### Comunicação: parâmetros da base

| Parâmetro | Valor ou comportamento |
|---|---|
| Captura | Consentimento explícito, somente em runtime |
| Proximidade | V pressionado; autorização até 18 m |
| Rádio | B pressionado; prevalece se V também estiver pressionado |
| Rádio elegível | Carregado, ligado, carga positiva e sobrevivente apto |
| Carga | 100 inicialmente; transmissão autorizada custa 0,2 ponto/s; recepção não cobra carga |
| Formato de voz | PCM16 mono, 24.000 amostras/s |
| Pacote | Até 480 amostras ou 960 bytes, 20 ms |
| Buffers | 0,12 s de captura e 0,12 s de reprodução |
| Reprodução | AudioStreamPlayer não posicional; ganho local para proximidade |
| Mixagem | Bus Voz com limitador de pico, teto -1 dB |
| Limpeza | Speaker sem atividade por mais de 2.000 ms é liberado |

Fluxo nominal de PCM contínuo por transmissor: 48.000 bytes/s,
384 kbit/s de carga útil, antes de cabeçalhos, transporte,
retransmissões ou distribuição pelo host. Não equivale a
largura de banda medida. Um pacote cheio representa 0,02 s
e, via rádio, débito nominal de 0,004 ponto. A duração é
calculada pela quantidade de bytes recebidos dividida por 48.000.
Os buffers não são uma promessa de latência de ponta a ponta.

O ganho local de proximidade é linear: clamp(1 - distância/22, 0, 1).
A autorização do host usa limite de 18 m. Logo, no limite de
autorização, ganho teórico é aproximadamente 0,182 (18,2%);
logo além dele o host deixa de encaminhar novas amostras.
Essa diferença entre atenuação e audiência pode gerar transição
abrupta; medir antes de decidir se limites devem coincidir ou
se um pequeno fade local é suficiente. Não estender audiência
para corrigir apresentação sem decisão de rede e privacidade.

A reprodução de rádio usa ganho nominal 1, sem atenuação de
proximidade. Não há localização estéreo por direção nem oclusão
de voz por paredes nesse fluxo. Descrever voz como baseada em
distância, não áudio espacial completo.

### Consentimento, segurança e continuidade

Abrir menu, iniciar sessão ou pressionar PTT não concede
consentimento. A captura cria bus privado silenciado para
evitar monitoramento local; sem PTT ativo o buffer é limpo.
Perda de foco encerra transmissão; revogação ou encerramento
da sessão interrompe captura, limpa estado e remove bus
privado. Áudio recebido pode ser reproduzido sem habilitar
o próprio microfone. Não usar teste sintético como evidência
de permissão concedida pelo sistema operacional.

O host deve manter destinatários limitados à audiência
autorizada, sem eco ao emissor nem acesso de outros pares.
Em revisão humana, distinguir microfone ativo, transmissão
ativa, rádio indisponível, recepção e erro. Não persistir
consentimento ou gravar conversas como recurso implícito.
Qualquer recurso futuro de gravação exigiria escopo e
consentimento próprios.

### Ambiência: frente paralela

A branch `multi-ia/audio` foi observada em `c5903a0`
(TASK-007 V3), com integração local na cena de campanha.
Seu README descreve três loops mono PCM16 a 24 kHz e nove
eventos curtos sintéticos, quatro players locais, suavização
de ganho de 2,5 s, intervalos de eventos de 12–30 s e
amostragem do contexto a cada 0,25 s. A água usa proximidade
ao retângulo mais próximo, com alcance de atenuação de 45 m.
A ambiência é não posicional e não replica eventos ou cria
ruído de gameplay.

O bus Ambiente é descrito com -3 dB e o limitador de Master
com teto -0,5 dB; Voz permanece separada. O probe headless
e o probe de integração são específicos daquela revisão e
não provam escuta humana, latência real ou multiplayer
ativo. Clima, interiores, emissores posicionais e gravações
de campo não fazem parte daquele protótipo. Nenhum asset
ou ajuste dessa frente foi importado nesta documentação.

### Evolução acústica proposta

| Etapa candidata | Valor de experiência | Limite de integração |
|---|---|---|
| 1. Identidade local | Diferenciar mata, campo, cidade, água e noite | Variação suave; evitar repetição perceptível |
| 2. Eventos físicos | Passos, portas, contato, combate e água coerentes | Sincronizar evento confirmado; não duplicar impacto |
| 3. Direção e distância | Identificar origem de sons próximos | Emissores posicionais limitados e perfil auditivo legível |
| 4. Oclusão e interior | Distinguir exterior, parede, abertura e cômodo | Medir filtros e transições; não criar visibilidade artificial |
| 5. Propagação de gameplay | Se aprovada, som contorna obstáculos de maneira previsível | Contrato de autoridade, custo, percepção e persistência |

Não exigir simulação de ondas completa, reverberação física
ou gravações externas como pré-requisito. Separar som percebido
pelo jogador e estímulo da IA; se ambos divergirem, documentar
a intenção e oferecer feedback adequado. Avaliar mixagem em
cena silenciosa e densa, com voz e efeitos simultâneos.
Priorizar inteligibilidade, conforto e resposta previsível;
não definir loudness final, latência máxima ou orçamento de
emissores sem medição no dispositivo-alvo.

Fontes: [voz](../../codigo/sistema/campaign_voice.gd),
[perfil](../../dados/audio/perfil_voz.gd),
[mixagem](../../dados/audio/mixagem.tres),
[rede](../../codigo/sistema/campaign_network.gd),
[estado](../../codigo/sistema/campaign_state.gd),
[sessão](../../codigo/sistema/full_session.gd),
[runtime](../../codigo/sistema/expedition_campaign.gd),
[ruído](../../testes/campaign_noise_travel_checks.gd),
[rede e voz](../../testes/campaign_network_checks.gd).
Ver [roteiro de revisão sonora](CHECKLIST.md#roteiro-de-revisão-sonora-task-024).


## Multiplayer, cooperação e continuidade da campanha (TASK-024, rodada 13)

Direção proposta: cooperar deve ampliar as escolhas de sobrevivência,
sem eliminar escassez, responsabilidade pessoal ou consequências.
Referência funcional: campanha privada na revisão `5d41b19`.
A frente de rede possui evolução própria ainda não incorporada
neste worktree.

### Entrada, identidade e autoridade

A sessão privada usa ENet, com até oito participantes no total
(anfitrião e sete convidados), endereço IP, porta e código de acesso.
Identidade de sobrevivente é distinta do identificador transitório
do peer. Reconectar requer a credencial privada da identidade
existente; o cliente não escolhe livremente o personagem de outro.
O protocolo autentica a entrada, mas isso não constitui por si só
garantia de criptografia de todo o tráfego ou auditoria de segurança.

O modelo limita a campanha a oito registros de sobreviventes,
não apenas oito conexões simultâneas. O controlador distingue
convidado novo de sobrevivente retornando: ao entrar pela primeira
vez, o convidado recebe mochila e slots de armas vazios, embora
tenha oferta pessoal de saque no ciclo atual. O kit inicial solo
da V9 não deve ser multiplicado pelo número de entradas.
A reconexão preserva o registro existente, inclusive inventário
vazio, ferimento e progressão; não cria uma vida nova.

### Propriedade dos estados

| Estado | Escopo | Regra de cooperação |
|---|---|---|
| Identidade, saúde, necessidades, XP, armas, mochila | Pessoal | Host valida comandos e atualiza o registro do ator |
| Cartografia, observações, inspeções e saldo de recipientes | Pessoal | Snapshot destinado ao proprietário; não compartilhar descoberta automaticamente |
| Relógio, geografia e versão de geração | Comum | Uma referência autoritativa para a campanha |
| Abrigo, estoque, barricadas, bolsas e armas encontradas | Comum | Transações únicas; sem duplicação por cliente |
| Infectados, aliados e consequências físicas | Comum/autoritativo | Host resolve ações; apresentação replica entidades e permissões |
| Foco, detalhes do HUD e áudio cosmético | Local | Não altera por si só o estado comum |
| Voz e rádio | Audiência autorizada | Consentimento local, alcance e carga validados pelo host |

Uma solicitação deve representar intenção de ação, não resultado.
Identidade ou posição alegada no payload não substitui o peer
autenticado e o registro de posição mantido pelo host. O cliente
não aplica dano, consome estoque comum ou decide a conclusão
de uma ajuda por conta própria.

### Cooperação física e divisão de responsabilidades

A base oferece transferência direta de itens entre sobreviventes
próximos; limita quantidade pelo saldo do remetente e espaço do
destinatário. Reanimação exige ajudante ativo e conectado,
proximidade, alvo caído e medicamento carregado. O progresso
contínuo de três segundos consome um medicamento somente na
conclusão e restaura 50 de saúde ao alvo. A janela de queda
é de 15 segundos simulados. Dano, perda de elegibilidade
ou afastamento interrompem a ajuda.

O transporte físico é permitido para alvo caído ou ativo com
infecção de pelo menos 80%, sujeito a proximidade e estado.
Não admite encadeamento de carregadores nem teleporte entre
abrigos. Transferência, reanimação e transporte têm finalidades
diferentes: não descrever transporte como tratamento.

| Responsabilidade candidata | Contribuição | Dependência |
|---|---|---|
| Orientação | Planejar ida e retorno, compartilhar referências por comunicação | Conhecimento pessoal permanece individual |
| Suprimentos | Escolher provisões e materiais; distribuir conforme espaço | Transferência física ou depósito comum |
| Proteção | Observar risco, abrir caminho, proteger retirada | Sem classe exclusiva ou bônus inventado |
| Apoio médico | Carregar medicamento, reanimar e acompanhar vulneráveis | Proximidade, tempo e custo existentes |
| Logística de abrigo | Organizar estoque, manutenção e retorno | Um abrigo ativo, regras comuns |

São papéis emergentes sugeridos, não classes obrigatórias.
Não fixar comandante, permissões sociais exclusivas, divisão
automática de loot, XP coletivo ou bônus de equipe sem aprovação.
Evitar obrigar uso de microfone; ações essenciais devem continuar
disponíveis por controles e feedback de estado.

### Cadência e limites do protocolo de referência

| Fluxo | Limite ou intervalo nominal |
|---|---|
| Comando | Até 4.096 bytes; 90 comandos/s por peer remoto |
| Snapshot | Até 196.608 bytes; envio nominal a cada 0,15 s quando ativo |
| Entrada de movimento do cliente | A cada 0,05 s |
| Voz | Até 960 bytes de PCM; 65 pacotes/s por peer remoto |
| Autenticação | 3 s de timeout; carga de autenticação até 2.048 bytes |
| Conexão | 7 s de timeout |

As cadências nominais correspondem a cerca de 6,67 snapshots/s
e 20 entradas/s; não são taxas medidas, latência garantida
ou orçamento de tráfego. A rotina de observação/streaming
também pode antecipar um snapshot. Comandos e snapshots usam
envio confiável em canais separados; voz usa envio não
confiável ordenado. Limite máximo de pacote não representa
tamanho típico. Medir distribuição real e rejeições.

A publicação é personalizada por destinatário. Reconstrução de
layout, aplicação de estado e apresentação de entidades devem
respeitar identidade, semente, versão, dados pessoais e validação
de payload. Um erro de atualização deve ser visível e não
produzir uma segunda autoridade de gameplay no cliente.

### Desconexão, pausa e retomada

Na base, desconectar preserva o sobrevivente no mundo, marca
conexão falsa, limpa entrada e cancela sono e ajuda; também
libera quem estava sendo carregado pelo desconectado.
Enquanto houver alguém conectado e a simulação estiver ativa,
necessidades e ciclo de vida dos registros não mortos continuam
avançando, inclusive os desconectados. Não vender desconexão
como pausa ou refúgio pessoal. Quando nenhum permanece conectado,
o mundo pausa pelo contrato comum. A consulta de Habilidades
também é uma pausa de autoridade, conforme V11.

Fechamento ou perda do anfitrião encerra a sessão sem migração
de autoridade na base. O checkpoint do anfitrião e as
credenciais privadas permitem retomada conforme regras de
persistência; falha de escrita deve ser comunicada. Não
prometer recuperação do último segundo sem salvar, migração
de host ou continuidade automática em outro computador.

A branch `multi-ia/rede-coop` foi observada em `56f974e`:
reconexão automática autenticada opcional, com atrasos de
500, 1.000, 2.000 e 4.000 ms, quatro tentativas candidatas
e cancelamento quando identidade/credencial não correspondem.
A soma dos atrasos é 7,5 s, excluindo conexão e autenticação
de cada tentativa; não é tempo máximo de recuperação.
O opt-in está desabilitado por padrão e depende de a cena
tratar os sinais de ciclo de vida. Não afirmar que o fluxo
está ativo na campanha integrada.

### Critérios de experiência multiplayer

Medir separadamente cooperação próxima e expedições separadas.
O grupo deve conseguir reorganizar suprimentos, comunicar
ameaças, retirar-se e ajudar um caído sem depender de ações
privadas invisíveis. Avaliar justiça percebida na distribuição
de recursos e risco de perda após desconexão. Registrar
diferença entre resposta local, confirmação do host e
atualização visual do cliente. Nenhum objetivo de latência,
escala ou disponibilidade é aprovado apenas por esta análise.

Fontes: [rede](../../codigo/sistema/campaign_network.gd),
[identidade](../../codigo/sistema/campaign_identity.gd),
[replicação](../../codigo/sistema/campaign_replication.gd),
[codec](../../codigo/sistema/campaign_snapshot_codec.gd),
[estado](../../codigo/sistema/campaign_state.gd),
[runtime](../../codigo/sistema/expedition_campaign.gd),
[coop jogável](../../testes/campaign_coop_runtime_checks.gd),
[ciclo de autoridade](../../testes/campaign_authority_lifecycle_checks.gd).
Ver [roteiro de revisão multiplayer](CHECKLIST.md#roteiro-de-revisão-multiplayer-task-024).


## Eventos dinâmicos, objetivos emergentes e rejogabilidade (TASK-024, rodada 14)

Direção proposta: a história de uma campanha deve surgir das decisões,
do mundo e das consequências persistentes. Eventos especiais podem
variar a experiência, mas não devem substituir a exploração com uma
lista obrigatória de tarefas. Referência funcional: revisão
`5d41b19`. Não há aprovação de um diretor global de eventos nesta rodada.

### Acontecimentos existentes e disponibilidade

| Acontecimento | Origem | Consequência persistente ou funcional |
|---|---|---|
| Descoberta de rota ou edifício | Movimento real do sobrevivente | Conhecimento com mapa e progressão física individual |
| Renovação de recipiente | Relógio, semente, ID e ciclo | Novo saldo pessoal; oportunidade de retorno |
| Investigação de ruído | Ação e percepção dos infectados | Mudança de comportamento, posição e risco local |
| Queda e recuperação | Saúde e estado de sobrevivente | Ajuda, perda de carga, retorno ou espera |
| Infecção e tratamento | Exposição, tempo e consumo de cura | Infecção, imunidade ou morte definitiva |
| Transferência de abrigo | Decisão da equipe e validações físicas | Novo local ativo; investimento anterior preservado |
| Perigo de aliado em viagem | Sorteio explicitamente habilitado | Evento persistente de cerco ou sequestro |

Os seis primeiros decorrem de contratos de gameplay descritos nas
rodadas anteriores, respeitando seus requisitos. O último possui
modelo e runtime de resgate, porém não é um acontecimento aleatório
habilitado por padrão. Não contar fixtures de resgate como frequência
real de eventos da campanha.

### Ciclo de vida do evento de aliado

Na configuração inicial, enabled é falso e rate_per_second é zero.
Somente aliados em viagem para abrigo ou retorno, sem evento
pendente, são elegíveis ao sorteio quando configurado. A rotina
resolve chegadas físicas antes do sorteio. Aliados esperando ou
seguindo o responsável não recebem esse sorteio.

A probabilidade condicional por passo é
p = 1 - exp(-rate_per_second × delta), com delta em segundos
diretos da rotina. Uma segunda rolagem válida divide os tipos
trapped e kidnapped em duas metades nominais. Para taxa constante
r e tempo total elegível t, a probabilidade de pelo menos um
sorteio seria 1 - exp(-r × t), sob amostras independentes e
ausência de outras mudanças de elegibilidade. A taxa inicial zero
implica probabilidade zero. Não definir taxa recomendada sem
avaliar duração real das viagens e viabilidade de resgate.

| Etapa | Contrato existente |
|---|---|
| Elegibilidade | Viagem em andamento, configuração ativa e taxa positiva |
| Pendente | ID único e tipo; ainda não iniciou prazo do resgate |
| Ativação | Posição real, guardas válidos e pista aproximada dentro do limite |
| Perigo ativo | Estado, prazo restante e guardas persistentes |
| Resgate | Responsável autorizado, abrigo ativo, proximidade e verificação física |
| Expiração | Morte do aliado; não reabrir evento por ordem atrasada |

A configuração de referência usa 120 segundos para cada tipo
de perigo e raio aproximado máximo de 30 m. O runtime tenta
posições de guardas livres com suporte físico, linha livre e
separação; procura até dois guardas, podendo criar apenas um
se houver posição válida. O limite de quatro guardas no modelo
é de validação, não meta de dificuldade. Sem posição válida,
o evento permanece pendente; não iniciar contagem regressiva
para um perigo que não foi materializado.

Resgate exige aproximação de até 2,5 m e linha livre ao aliado.
Guardas ativos que detectem o responsável impedem resgate.
Cerco por infectados exige eliminar os guardas; sequestro admite
resgate furtivo agachado quando as demais condições forem
satisfeitas. A conclusão manda o aliado seguir fisicamente ao
abrigo ativo, não para o grupo por teleporte. O relógio de
perigo usa segundos da atualização do runtime, não minutos
do relógio de campanha; não aplicar automaticamente o fator
de aceleração do sono. O runtime respeita a pausa comum.

### Estrutura candidata para novos acontecimentos

| Classe candidata | Gatilho observável | Escolha do jogador | Requisito antes de implementar |
|---|---|---|---|
| Oportunidade de suprimento | Informação pessoal envelhecida ou nova oferta | Retornar ou buscar outra rota | Não criar conhecimento remoto automático |
| Ameaça local crescente | Movimento e concentração de infectados | Evitar, defender ou mudar plano | População e percepção verificáveis; sem horda inventada |
| Alteração ambiental | Condição simulada que muda passagem | Esperar, contornar ou abandonar percurso | Água e navegação concordam na revisão integrada |
| Pedido de ajuda | Estado real de sobrevivente ou aliado | Intervir, adiar ou preservar o grupo | Prazo viável, autoridade e consequência explícita |
| Descoberta ambiental | Lugar, vestígio ou objeto coerente | Investigar ou prosseguir | Não impor nova história canônica nem prêmio gratuito |

Estas classes não são missões implementadas, nem uma lista
de eventos aprovada. Preferir acontecimentos que decorram
de estados reais antes de acrescentar sorteio independente.
Um evento futuro precisa especificar elegibilidade, frequência,
local possível, aviso, ações permitidas, resolução, falha,
concorrência, persistência e limpeza. Não iniciar prazo
invisível, gerar ameaças em local impossível ou repetir
recompensa após recarga. Identidade de evento é distinta
da identidade dos atores e de cada guarda associado.

### Objetivos e encerramento

Encontrar a cura é um objetivo de sobrevivência, não vitória
automática. O consumo resolve infecção conforme regra médica;
não encerra o mundo. Sobreviventes escolhem próximos objetivos:
exploração, abastecimento, abrigo, recuperação de aliados e
manutenção. Não impor campanha com capítulos, marcador universal
ou missão diária apenas para prolongar tempo de jogo.

Na avaliação de fim da campanha da base, ausência de sobreviventes
ativos e ausência de estado caído recuperável encerram a campanha,
após as tentativas de retorno do ciclo de vida. Um sobrevivente
aguardando retorno bloqueado não mantém indefinidamente a sessão
sem alguém ativo. Morte definitiva não é revertida por checkpoint
anterior durante a campanha em andamento. Nova campanha explícita
reinicia o ciclo; não tratar um evento perdido como motivo para
reset automático ou para oferecer recursos de compensação.

### Rejogabilidade e integração

Distinguir variação de semente (geografia e oferta), variação de
trajetória (decisões e recursos) e variação de eventos configurados
(risco emergente). Medir diversidade de resultados, não somente
quantidade de eventos. O mesmo local pode gerar experiências
distintas por condições, recursos, grupo e escolhas, sem exigir
mais conteúdo aleatório.

A frente `multi-ia/aliados-npc` foi observada em `752ab58`,
com isolamento de identidade de guardas em resgates simultâneos.
A frente `multi-ia/campanha-checkpoints` foi observada em
`be39ae5`, com nomeação, arquivamento e proteção de gerações
salvas. Essas alterações são referências paralelas, não
evidência de integração neste worktree. Rever concorrência
de eventos, arquivamento e nova campanha na revisão composta.

Fontes: [modelo de aliados](../../codigo/sistema/ally_travel_state.gd),
[runtime de aliados](../../codigo/sistema/ally_travel_runtime.gd),
[estado da campanha](../../codigo/sistema/campaign_state.gd),
[controlador](../../codigo/sistema/expedition_campaign.gd),
[progressão](../../codigo/sistema/full_session.gd),
[geração](../../codigo/mundo/world_layout.gd),
[modelo de eventos](../../testes/ally_travel_model_checks.gd),
[resgate físico](../../testes/ally_travel_rescue_checks.gd).
Ver [roteiro de acontecimentos](CHECKLIST.md#roteiro-de-revisão-de-acontecimentos-task-024).


## Direção artística, identidade visual e qualidade gráfica (TASK-024, rodada 15)

Direção proposta: preservar a identidade isométrica de sobrevivência
do Zombixel, com materiais e iluminação verossímeis, silhuetas
claras e detalhes compatíveis com a distância normal da câmera.
Realismo de superfície não exige abandonar a estilização. Referência
funcional: revisão `5d41b19`; não aprova uma mudança de estilo
nem substitui a aprovação humana dos assets.

### Linguagem visual da base

| Camada | Referência existente | Critério artístico proposto |
|---|---|---|
| Câmera | Ortográfica, tamanho 18,5; offset (10, 16, 10) | Composição estável, leitura de rotas e atores |
| Mundo | Geometria 3D em metros, lotes e interiores procedurais | Proporções coerentes, referências reconhecíveis |
| Personagens | AnimatedSprite3D com atlas, billboard em Y e filtro nearest | Silhueta legível, contato com piso, movimento reconhecível |
| Materiais | Texturas e tintas locais, variantes de condição | Desgaste coerente com material, uso e ambiente |
| Iluminação | Perfil solar/lunar e ambiente parametrizado | Luz e sombra coerentes sem ocultar ameaças legíveis |
| Interface | Tela lógica 640 × 360, HUD compacto | Hierarquia discreta conforme V11 |

A campanha amplia o plano distante da câmera para 300 m; o
construtor genérico usa 80 m. Esses valores são parâmetros de
renderização, não alcance visual de gameplay. O recorte de
telhado facilita leitura interior sem eliminar colisão de
paredes. Não usar a apresentação para conceder conhecimento
que a cartografia ou a percepção não autorizam.

### Escala, personagens e animação

Na cadeia campaign_actor -> survival_actor_3d -> isometric_actor_3d,
a base utiliza atlas com quadros de 40 × 48 pixels, pixel_size
0,043, filtragem nearest, sprite sem iluminação direta e sombra
de contato separada. A dimensão nominal do quadro antes de
escalas é 1,72 × 2,064 m, incluindo áreas transparentes;
não é altura anatômica do personagem. A cápsula do construtor
tem raio 0,24 m e altura 0,8 m; não alterar colisão para
igualar automaticamente o tamanho visual do quadro.

O especial tem escala vertical de sprite 1,45 e silhueta
adicional; corredor usa modulação de cor, rastejante é
comprimido verticalmente. As diferenças devem ser reconhecíveis
também por postura, movimento e forma, sem depender só de cor.
A representação voxel 3D em desenvolvimento é separada da
base de sprites. Qualquer substituição deve preservar identidade,
estado, alcance de interação, temporização e leitura dos ataques.

| Movimento | Critério de revisão visual |
|---|---|
| Idle e giro | Postura estável; direção consistente com intenção |
| Caminhada e corrida | Contato alternado dos pés, velocidade visual compatível com avanço |
| Agachamento e escada | Centro de massa e altura plausíveis; sem atravessar piso |
| Golpe, recarga e esquiva | Preparação, impacto, recuperação e cancelamento reconhecíveis |
| Dano, queda e retorno | Estado legível; sem reiniciar clipe incorreto a cada atualização |
| Movimento replicado | Identidade visual estável; apresentação não cria dano nem movimento autoritativo |

Medir deslizamento do pé em relação ao chão durante apoio,
descontinuidade de pose, alinhamento de arma e mão, clipping
de membros e transição de estados. Não escolher FPS final
ou tolerâncias universais antes de medir os clipes reais.
Um teste de animação do protótipo 2D não aprova caminhada 3D.

### Materiais e iluminação

O gerador de materiais da base usa rugosidade nominal 0,96
e, quando há textura, filtragem linear com mipmaps,
triplanar em coordenadas de mundo e escala UV 0,2 nos três eixos.
Concreto, tijolo, asfalto e outros recebem tintas locais;
variantes abandoned e overgrown multiplicam a cor de base.
Não confundir essas aproximações com um conjunto PBR completo.

O perfil da campanha habilita SSAO (raio 0,65; intensidade
1,25), SSIL (raio 2,5; intensidade 0,65) e neblina de densidade
0,0015. Luz solar tem energia baixa/alta 1,35/2,0; a lua,
0,75. Exposição nominal dia/noite 1,0/3,1. Esses números
pertencem ao perfil, não são medições fotométricas nem garantia
de que o renderer oferece os mesmos efeitos em todo hardware.

Propor desgaste por causa: umidade nas zonas expostas,
sujeira em contato e reentrâncias, erosão em superfícies
utilizadas, vegetação em áreas compatíveis. Evitar aplicar
a mesma sujeira, relevo ou brilho a todos os materiais.
Testar textura em distância normal e próxima, comparando
repetição, cintilação, sombras de contato, normais, costuras
e leitura durante movimento. Não usar iluminação de estúdio
como única evidência de qualidade na campanha.

### Assets e aprovação

A integração é regida por [ASSET_INTEGRATION.md](ASSET_INTEGRATION.md)
e pelo manifesto autoral vinculado a SHA-256. Sidecars com
aprovação pendente não substituem evidência humana. A biblioteca
de estudos não equivale ao catálogo integrado. Na referência
inspecionada existem três entradas no manifesto:

| Marco | Dimensões declaradas em m (comprimento/largura/altura, Z-up) | Triângulos declarados | Geração |
|---|---|---:|---|
| Torre de água | 6,05 × 6,05 × 12,72 | 5.068 | v4 |
| Mercearia | 13,23 × 8,92 × 5,045 | 79.792 | v5 |
| Passarela | 9,4 × 2,45 × 1,885 | 1.164 | v6 |

Dimensões e complexidade são metadados do manifesto, não
novas medições de malha nesta rodada. O eixo vertical é Z
no dado de autoria e Y no Godot. As três gerações preservam
a colocação dos marcos anteriores conforme testes de integração.
O caso da passarela exige travessia física e canal compatível.

Separar quatro decisões: adequação estética, integridade
do arquivo, adequação ao local e aprovação funcional
na campanha. Uma aprovação visual não autoriza alteração
de colisão, inventário ou geração por si só. Preservar fonte,
licença quando aplicável, versão, hash, unidade e evidência
de aprovação. Não importar em massa, substituir manifesto
ou gerar artefatos na biblioteca curada nesta tarefa.

### Frentes de apresentação consultadas

| Frente independente | Revisão observada | Escopo observado |
|---|---|---|
| Assets da vila | b8207eb | Normais conectadas de bacias e campo no shader |
| Personagem/animação | ea7a18a | Balanço de braços e flexão de cotovelos no visual voxel |
| Iluminação | 4b6fa93 | Revisão ancestral da base; não comprova alterações posteriores |
| Materiais | 72338af | Presets de madeira natural, pintada, degradada e molhada |
| Vegetação | 8cbf5d9 | Gradiente e translucidez da grama |

Revisões consultadas em 2026-12-07. Não foram combinadas
nem renderizadas nesta rodada. Evidência de protótipo não
é aprovação na campanha. O próximo refinamento deve comparar
cenas equivalentes sob a mesma câmera, hora, resolução
e renderer antes de adotar uma nova linguagem visual.

Fontes: [câmera](../../codigo/apresentacao/camera_isometrica.gd),
[ator](../../codigo/jogador/isometric_actor_3d.gd),
[ator de sobrevivência](../../codigo/jogador/survival_actor_3d.gd),
[materiais](../../codigo/mundo/streamed_materials.gd),
[perfil de luz](../../dados/iluminacao/campanha.tres),
[manifesto](../../dados/mundo/landmark_manifest.json),
[streaming](../../codigo/sistema/streamed_environment.gd),
[integração de assets](../../testes/asset_integration_checks.gd).
Ver [roteiro de revisão artística](CHECKLIST.md#roteiro-de-revisão-artística-task-024).


## Física, movimento e consistência espacial (TASK-024, rodada 16)

Direção proposta: o mundo deve responder de forma previsível ao
movimento e às interações. Priorizar consistência entre geometria,
colisão, animação e regras de sobrevivência antes de acrescentar
simulações mais complexas. Referência funcional: revisão `5d41b19`.

### Movimento físico existente

O ator da campanha é CharacterBody3D, controlado por intenção
de movimento e move_and_slide(), não um corpo rígido dirigido
por forças. A cápsula de referência tem raio 0,24 m, altura
0,8 m e centro local a 0,4 m. O ator da campanha usa snap de
piso de 0,3 m e velocidade constante em piso inclinado.
A entrada horizontal é limitada à magnitude unitária.

| Estado isolado | Fator nominal | Velocidade nominal |
|---|---:|---:|
| Caminhada saudável | 1 | 3,60 m/s |
| Corrida saudável | 1,65 | 5,94 m/s |
| Agachamento saudável | 0,5 | 1,80 m/s |
| Preparação de golpe pesado | 0,25 | 0,90 m/s |
| Recarga ou golpe em andamento | 0,4 | 1,44 m/s |
| Caminhada, infecção a partir de 35% | 0,7 | 2,52 m/s |
| Caminhada, infecção a partir de 80% | 0,3 | 1,08 m/s |
| Esquiva | Velocidade própria | 9,50 m/s |

Os fatores de infecção e postura podem se combinar com
modificadores de ação; esquiva retorna velocidade própria antes
das demais reduções de ação. Valores são alvos horizontais,
não deslocamento efetivo garantido. Colisão, estado, bloqueio
de controle, vigor e movimento real alteram o resultado.

A campanha aplica velocidade vertical de -0,5 m/s quando
apoiada, ou gravidade de 18 m/s² com limite inferior de
-35 m/s quando no ar. Não inferir dano de queda, ragdoll,
massa corporal ou impulso físico a partir desses parâmetros.
Aliados usam controlador próprio, com -0,2 m/s no piso e
gravidade de 20 m/s²; essa diferença deve ser considerada
na comparação de travessias, não corrigida arbitrariamente.

### Degraus, rampas e pavimentos

O passo auxiliar da campanha admite subida positiva maior
que 0,005 m e até 0,28 m, somente quando movimento encontra
obstáculo e ator está no chão. Verifica subida livre, avanço
livre e superfície de aterrissagem com normal aceitável.
É reposicionamento limitado por consultas de colisão, não
uma simulação biomecânica de subida de degrau.

O hospital usa pavimentos a cada 3,2 m. Seus lances definidos
sobem 3,2 m em 32 m de extensão, com 32 degraus visuais:
desnível nominal de 0,10 m por degrau e inclinação de suporte
aproximada de 5,71 graus. O suporte físico é uma cunha convexa
contínua sob os degraus, para evitar que a cápsula emperre.
O aliado percorre esse suporte usando seu próprio movimento,
sem depender do solver de degraus do jogador.

Portas, vãos, pisos e escadas devem ser testados com corpos
reais. Alterar a visibilidade de telhados ou andares não deve
desativar paredes e suporte. Não exigir colisão por degrau
visual se a aproximação contínua preserva o percurso e a
experiência; registrar discrepâncias visuais de apoio.

### Interações e colisão

| Elemento | Contrato a preservar |
|---|---|
| Terreno e edifícios | Suporte físico contínuo e limites consistentes com passagem consultada |
| Água e travessias | Água profunda bloqueada; pontes e vaus utilizáveis conforme geração |
| Atores | Camadas e máscaras compatíveis com papéis; distinguir movimento próprio e réplica |
| Portas e barricadas | Estado de abertura, dano e colisão coerentes |
| Recipientes | Coleta autorizada pelo host e posição real |
| Vegetação | Deformação local não equivale a corpo rígido nem novo obstáculo |
| Armas e bolsas | Interação física por proximidade; não implica inventário espacial ou arremesso |

A consulta comum _near usa distância horizontal de até 2,5 m
por padrão e diferença vertical de até 1 m. O controlador de
interação também usa distância tridimensional inferior a 2 m
para bolsas e armas no cenário, e inferior a 2,5 m na seleção
de recipiente mais próximo. Nem toda interação passa pelo
mesmo teste espacial, e proximidade não equivale a linha de
visão. O resgate de NPC possui verificação adicional conforme
V14. Não documentar oclusão universal onde ela não existe.

Revisar ambiguidades quando vários objetos competem pelo mesmo
comando, especialmente em interiores ou perto de paredes:
a ordem existente prioriza aliado NPC, contexto de abrigo,
sobrevivente caído, bolsa, arma e recipiente. A interface deve
comunicar o alvo efetivo antes de mudanças irreversíveis.
Qualquer filtro novo de oclusão ou seleção depende de aprovação
da frente responsável e testes de acessibilidade.

### Evolução física proposta

| Camada | Proposta | Condição para evolução |
|---|---|---|
| Locomoção | Apoio, aceleração e desaceleração visual coerentes | Preservar distância, colisão e resposta ao comando |
| Objetos | Interações previsíveis com portas, móveis e estruturas | Definir autoridade, massa se pertinente, limites e persistência |
| Superfícies | Diferenciar piso seco, molhado e terreno irregular | Não atribuir atrito ou dano só pela aparência |
| Contato | Melhorar resposta de vegetação e materiais | Não alterar passagem sem contrato explícito |
| Dinâmica | Avaliar objetos móveis e impactos quando úteis | Limitar custo, replicação e estados persistentes |

Não introduzir automaticamente ragdoll, destruição integral,
flutuabilidade, veículos, empilhamento físico ou dano por queda.
Cada candidato precisa demonstrar uma decisão útil, comportamento
em limites, segurança de carregamento de chunks e custo real.
A simulação deve preservar o controle do host e evitar que
a apresentação local se torne fonte de deslocamento ou dano.

### Frentes relacionadas e limites

Na consulta de 2026-12-07, não foi localizada branch dedicada
com nome física/physics na lista de branches e worktrees do
repositório. Não atribuir a esta revisão resultados de uma
frente de física externa sem identificar sua referência.
Foram observadas as seguintes evoluções independentes:

- `multi-ia/predios-interiores`, `b64fbb7`: janelas operáveis,
  vidro quebrável e cortinas, com testes próprios.
- `multi-ia/agua-canal`, `75a6302`: construção a frio e travessia
  de chunk do protótipo de inundação V105.
- `multi-ia/personagem-animacao`, `ea7a18a`: refinamento de
  braços e cotovelos na representação voxel.

Não houve merge, execução de testes ou alteração desses
worktrees nesta rodada. A combinação exige revisão das
interfaces entre movimento, geometria, estado de objetos,
água, apresentação e replicação.

Fontes: [ator de campanha](../../codigo/jogador/campaign_actor.gd),
[ator base](../../codigo/jogador/isometric_actor_3d.gd),
[ator aliado](../../codigo/jogador/ally_travel_actor.gd),
[sessão](../../codigo/sistema/full_session.gd),
[layout](../../codigo/mundo/world_layout.gd),
[streaming](../../codigo/sistema/streamed_environment.gd),
[estado](../../codigo/sistema/campaign_state.gd),
[interação](../../codigo/sistema/expedition_campaign.gd),
[escadas de aliados](../../testes/ally_travel_stairs_checks.gd).
Ver [roteiro de revisão física](CHECKLIST.md#roteiro-de-revisão-física-task-024).
