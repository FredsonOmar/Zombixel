# Checklist do projeto — estado em 2026-11-30

Reconstrução. O checklist original se perdeu junto com `docs/main/`.

## Infraestrutura

| Item | Estado | Evidência |
|---|---|---|
| Controle de versão | **OK** | git reiniciado 2026-11-30; `.git` anterior era esqueleto vazio |
| Runner versionado | **OK** | `.gitignore` não ignora mais `.regression/` inteiro |
| Descoberta de suítes | **OK** | 88 suítes descobertas em `testes/` |
| Cópia isolada completa | **OK** | `preparar_copia` inclui `codigo`, `cenas`, `testes` |
| Contrato do runner | **OK** | `python .regression/test_runner.py` → 14 testes OK |
| Recibos de aprovação versionados | **OK** | `output/**/user-approval.json` re-incluído no `.gitignore` |
| `ferramentas/` na cópia isolada | **OK** | sem isto a importação emitia `ERROR:` e reprovava a rodada inteira |
| `*.blend.import` excluído da cópia | **OK** | evita `.import` órfão na importação headless |
| Importação de assets no projeto fonte | **RESOLVIDA E REVERTIDA** | causa diagnosticada; artefatos revertidos a pedido do usuário |
| Blender configurado no Godot | **OK** | `blender_path` apontando para o Blender 5.3 |
| Histórico de regressões | **PERDIDO** | `.regression/results/` estava vazio |

## Jogo

| Item | Estado |
|---|---|
| Cena principal abre | OK — `res://cenas/principal/expedition_campaign.tscn` |
| Mundo procedural 8192×8192 m, chunks de 128 m | OK |
| Geração de mundo | v6 acrescenta o canal e a passarela. v1–v5 regeneram a geografia de suas versões |
| Saves anteriores à v4 | OK — não serializam `landmarks`, então `_equivalent()` continua batendo |
| Streaming libera e reconstrói chunks | OK |
| Save/load com marcos preservados | OK — `to_dict()` serializa `landmarks` |
| Sobreviventes, aliados, infectados, combate, coleta | Implementado |
| Condições de vitória/derrota na campanha | **PENDENTE** de levantamento |
| IA de hordas / agressividade coletiva | **NÃO IMPLEMENTADO** — pesquisa perdida |
| Aceite visual humano dos marcos integrados | **PENDENTE** |

## Assets 3D

| Item | Estado |
|---|---|
| Biblioteca no disco | 286 GLBs, 216 sidecars |
| Aprovados e verificados por hash | 3 (torre, passarela, espingarda) |
| Integrados na campanha | 1 (torre d'água) — 45 verificações, zero falhas |
| Passarela metálica | O modelo aprovado atravessa o canal de 8 m com rampas nas duas margens |
| Travessias livres de obstruções | Os demais marcos ficam fora das travessias. A passarela coincide com a faixa de circulação do canal |
| Vegetação excluída do footprint dos marcos | OK — `landmark_at()`, mesmo contrato de `building_at()` |
| `.import` de GLB no projeto fonte | **NÃO** — revertidos; runtime usa `GLTFDocument`, que não depende deles |
| Espingarda over-under | Fora — mãos/personagem fora da entrega original |
| Cadeira executiva R88 | **PERDIDA** — aprovada em 2026-11-23, arquivo não existe |
| Mercearia soviética | **PENDENTE** — re-confirmação visual + exportar de 258 MB `.scn` |
| Demais ~283 GLBs | Estudos pendentes de revisão, sem aprovação |
| Sidecars como fonte de aprovação | **NÃO SERVEM** — schema inconsistente |

## Documentação

| Item | Estado |
|---|---|
| `docs/main/README.md` | Reconstruído |
| `docs/main/GAME_DESIGN.md` | Reconstruído a partir de código verificado |
| `docs/main/ASSET_INTEGRATION.md` | Novo |
| `docs/main/CHECKLIST.md` | Este arquivo |
| `docs/main/research/ZOMBIES_AND_HORDES.md` | **PERDIDO** — refazer é trabalho novo |
| Docs de produção de assets (torre, passarela, cadeira, espingarda) | **PERDIDOS** |
| Caminhos no `HANDOFF.md` | Corrigidos em 2026-11-30 |


## Roteiro de aceite da expedição (TASK-024)

**Estado: proposto; não executado nesta rodada documental.** A referência
é `5d41b19`; registrar a revisão efetivamente aberta antes da validação.
Usar campanha descartável e separada dos saves pessoais. Começar em modo
normal, sem atalhos DEV para obter recursos ou saltar etapas. Se um cenário
exigir fixture controlada, identificá-la e não contar o resultado como
prova de uma expedição normal completa.

| ID | Procedimento manual | Resultado observável esperado | Evidência automatizada de referência |
|---|---|---|---|
| EXP-01 | Iniciar campanha nova, registrar semente e explorar o entorno | Controle disponível; ausência inicial de abrigo e mapa físico compreensível | `full_campaign_runtime_checks.gd` |
| EXP-02 | Coletar, fabricar mapa quando houver materiais e visitar um local | Recurso contabilizado; descoberta limitada ao conhecimento efetivo do personagem | `full_campaign_runtime_checks.gd`, `campaign_map_full_checks.gd` |
| EXP-03 | Em solo, consultar mapa e abrir habilidades; fechar ambos e voltar a agir | Mapa mantém tempo ativo; habilidades pausam; retorno não deixa controle preso | `full_campaign_runtime_checks.gd` |
| EXP-04 | Tentar ativar base sem cumprir requisitos; depois inspecionar, eliminar ameaças, colocar cama e ativar | Recusa explica impedimentos; base só ativa quando as condições reais são satisfeitas | `building_shelter_runtime_checks.gd` |
| EXP-05 | Com sobrevivente infectado e dose obtida, consumir a cura | Infecção zerada e imunidade aplicada; campanha continua | `campaign_state_checks.gd` |
| EXP-06 | Em cenário descartável de coop, derrubar e reanimar um sobrevivente; testar separadamente a morte definitiva | Estados e ações de recuperação distinguíveis; perda definitiva não é revertida por checkpoint antigo | `campaign_state_checks.gd`, `campaign_authority_lifecycle_checks.gd` |
| EXP-07 | Salvar uma campanha ativa, alterar o estado e recarregar; repetir o cenário com falha controlada de leitura/escrita | Progresso consistente com o checkpoint válido; erro visível sem mutação parcial ou perda do último arquivo íntegro | `campaign_checkpoint_checks.gd`, `campaign_authority_lifecycle_checks.gd` |
| EXP-08 | Em sessão privada, comparar uma ação de coleta/consumo e descoberta entre host e convidado | Inventários, mapas e saque pessoal permanecem individuais; host resolve efeitos compartilhados | `campaign_coop_runtime_checks.gd`, `campaign_map_full_checks.gd` |

### Registro mínimo por execução

- Revisão, branch, versão do Godot, semente, modo solo/coop e resolução.
- ID do cenário, passos reais, resultado observado, captura ou vídeo quando
  houver questão de interface, e relatório do runner quando aplicável.
- Resultado: **aprovado**, **reprovado**, **bloqueado** ou **não executado**.
  Registrar causa e passos de reprodução para falhas; falta de asset,
  dependência ou fixture não equivale a aprovação.
- Separar correção funcional, aceite de experiência e aprovação visual.
  Uma suíte headless não demonstra legibilidade, sensação de controle
  ou qualidade artística; uma captura isolada não prova persistência.

### Questões para a próxima rodada

1. O jogador entende a primeira ação sem consultar documentação externa?
2. Os riscos da primeira saída e a necessidade de preparar o retorno estão claros?
3. As recusas de interação informam o próximo passo sem revelar conhecimento
   que o personagem ainda não possui?
4. Quais problemas surgem em campanha normal, sem recursos fornecidos por fixtures?

Aprovação humana e eventual ajuste de regras ficam pendentes. A revisão
documental verifica apenas o escopo, as referências e a integridade do diff.


## Roteiro de balanceamento (TASK-024)

**Estado: protocolo proposto, sem medições de gameplay nesta rodada.**
Comparar pelo menos três sementes fixas escolhidas e registradas antes da
execução, repetir em solo e incluir uma sessão privada com dois jogadores.
Manter a mesma versão de geração, revisão, modo normal e método de
registro. Usar fixtures apenas em verificações isoladas de fronteiras.

| ID | Cenário | Evidência ou métrica | Suíte existente de referência |
|---|---|---|---|
| BAL-01 | Primeira saída sem abrigo | Tempo até primeiro suprimento, valores mínimos de fome/sede, motivo de retorno | `full_campaign_runtime_checks.gd`, `full_session_checks.gd` |
| BAL-02 | Coleta com mochila próxima do limite | Unidades aceitas/recusadas, ocupação e decisão de prioridade | `full_session_checks.gd`, `physical_personal_loot_checks.gd` |
| BAL-03 | Repetir rota, fabricar mapa e visitar área nova | XP por fonte; nenhum prêmio duplicado por revisita ou troca de mapa | `physical_map_progression_checks.gd` |
| BAL-04 | Comparar estilos e primeira habilidade | Custo, pré-requisitos, benefício real e dificuldade residual | `full_session_checks.gd` |
| BAL-05 | Infecção inicial, deslocamento e tratamento | Estágios, tempo ativo, mobilidade e margem até 100%; imunidade pós-cura | `full_session_checks.gd`, `campaign_state_checks.gd` |
| BAL-06 | Retornar à base, depositar, reparar e realizar nova saída | Saldo por recurso, custos, tempo de espera e capacidade | `full_session_checks.gd`, `building_shelter_runtime_checks.gd` |
| BAL-07 | Reabrir recipiente após intervalo; comparar host e convidado | Ciclo, saque pessoal, depósito comum, ausência de duplicação por reconexão | `physical_personal_loot_checks.gd`, `campaign_coop_runtime_checks.gd` |
| BAL-08 | Comparar descanso seguro e espera fora da base | Relógio simulado, necessidades, infecção, XP e saldo de recursos | `full_session_checks.gd`, `campaign_state_checks.gd` |

### Registro por expedição

Registrar semente, jogador, modo, horário inicial/final do jogo, segundos
simulados ativos, duração de parede separada, inventário antes/depois,
coleta e consumo por tipo, XP por fonte, saúde, fome, sede, infecção,
vigor, motivo da volta ou falha e intervenções de fixture. Para recursos
compartilhados, separar consumo, transferência e saque pessoal.

Comparar medianas e intervalos observados por cenário; não transformar
as fórmulas teóricas da V2 em resultados medidos. Um resultado só
pode ser classificado como equilíbrio aprovado depois de revisão
humana dos trade-offs; invariantes funcionais como ausência de
duplicação podem ser reprovados objetivamente.


## Roteiro de revisão ambiental (TASK-024)

**Estado: proposto; nenhuma captura ou sessão visual foi executada na V3.**
Usar campanha normal em três sementes fixas, com revisão, versão de
geração, modo gráfico e resolução identificados. Avaliar cinco regiões
essenciais e pelo menos uma região opcional quando presente. Comparar
dia e noite no mesmo local; não mudar a luz artificialmente sem
identificar a fixture. Registrar locais por ID e posição interna na
evidência técnica, sem revelar coordenadas desconhecidas no HUD.

| ID | Observação | Critério de aceite proposto | Contrato automatizado relacionado |
|---|---|---|---|
| AMB-01 | Vista de aproximação de cada tipo de edifício | Função reconhecível sem legenda; entrada real distinguível | `building_architecture_checks.gd` |
| AMB-02 | Entrada, circulação e saída de interior | Objetos e recortes não confundem caminho e colisão | `building_architecture_checks.gd`, `world_layout_checks.gd` |
| AMB-03 | Mesmo local em dois horários | Atmosfera muda sem incoerência de sombras ou perda injustificada de leitura | `lighting_runtime_checks.gd` |
| AMB-04 | Comparar duas sementes e repetir uma delas | Variação coerente entre sementes; identidade estática reprodutível | `world_layout_checks.gd` |
| AMB-05 | Observar uma investigação sonora em cenário controlado | A pista causal percebida corresponde ao evento; não confundir ambiência com alerta | `campaign_noise_travel_checks.gd` |
| AMB-06 | Chegar a um distrito desconhecido e consultar mapa antes/depois | Apresentação não antecipa conhecimento individual | `campaign_map_full_checks.gd` |
| AMB-07 | Sair de um chunk e voltar ao mesmo edifício | Elementos estáticos preservam identidade; estado dinâmico não é contradito | `building_architecture_checks.gd`, `campaign_checkpoint_checks.gd` |
| AMB-08 | Revisar uma composição de objetos em casa, comércio ou hospital | Função anterior e alteração plausível são inferíveis sem texto expositivo | Revisão humana; sem suíte estética equivalente |

### Ficha de observação

- Identificação: AMB-ID, revisão, semente, distrito, horário, câmera e
  resolução; captura sem edição que oculte problemas.
- Resposta espontânea do avaliador: que lugar parece ser, o que sugere
  ter ocorrido, onde parece ser possível entrar e qual perigo percebeu.
- Comparação com o estado real: acesso, colisão, ameaças, conhecimento
  e elementos estáticos/dinâmicos; anotar sinais falsos.
- Resultado funcional e resultado visual separados, com justificativa:
  aprovado, reprovado, bloqueado ou não executado.
- Encaminhar problemas reproduzíveis à frente responsável, com captura
  e caminho do recurso quando conhecido. Não registrar propostas como
  assets aprovados nem alterar manifesto ou geração nesta task.

Não estabelecer nota visual mínima arbitrária. A prioridade inicial é
detectar incoerências que prejudicam a decisão do jogador; avaliação de
estilo e cânone permanece dependente do usuário.


## Roteiro de revisão social (TASK-024)

**Estado: proposto; sem execução de gameplay nesta rodada documental.**
Separar a base `5d41b19`, que suporta o registro de aliados existentes,
das mudanças de recrutamento relatadas no GDD Vivo. Usar campanha normal
quando o recurso estiver integrado; marcar registro de aliado e eventos
forçados como fixtures. Não habilitar encontros aleatórios de perigo
para provar que fazem parte da experiência padrão.

| ID | Cenário | Resultado esperado ou hipótese | Contrato de referência |
|---|---|---|---|
| SOC-01 | Encontrar Lia, conversar e confirmar convite | Um único recrutamento explícito, sem duplicar NPC | Revisão da integração posterior T18; não disponível na base |
| SOC-02 | Enviar aliado, observar percurso e chegada | Ordem não teleporta; espera só após chegada real | `ally_travel_model_checks.gd`, `ally_travel_motion_checks.gd` |
| SOC-03 | Observar ameaça visível e obstáculo durante percurso | Fuga ou desvio físico; saúde e destino coerentes com estado | `ally_travel_perception_checks.gd` |
| SOC-04 | Chamar aliado em espera, testar rádio inativo e ativo | Ações obedecem permissões e retorno ocorre fisicamente | `ally_travel_coop_checks.gd` |
| SOC-05 | Configurar encontro de perigo em fixture descartável | Resgate exige condições reais; expiração não ressuscita aliado | `ally_travel_rescue_checks.gd`, `ally_travel_model_checks.gd` |
| SOC-06 | Deslocar aliado para fora do foco do jogador e recarregar | Colisão, posição e identidade persistem conforme contrato | `ally_travel_residency_checks.gd`, `ally_travel_rescue_checks.gd` |
| SOC-07 | Tentar ordenar NPC de outro responsável em coop | Recusa autoritativa, sem alteração de estado alheio | `ally_travel_coop_checks.gd` |
| SOC-08 | Apresentar bloqueio, fuga, chegada e morte a avaliador | Distingue intenção, impedimento e consequência; não interpreta bloqueio físico como deslealdade | Revisão humana; nenhum teste de personalidade existente |

### Registro social

Identificar revisão e modo, NPC, responsável, ordem inicial, estado
persistente e estado de movimento antes/depois, posição, saúde,
ameaça conhecida, mensagem apresentada e resultado no host/cliente.
Para encontros, registrar configuração, ID e prazo real. Para SOC-01,
identificar a revisão integrada que contém o recrutamento; para SOC-08,
registrar interpretação espontânea do avaliador, sem induzir resposta.

### Portas de decisão para evolução social

- Autonomia atual compreensível e consistente? Se não, priorizar a
  correção de movimento, feedback ou autoridade na frente correspondente.
- Há escolha de jogo que confiança, personalidade ou conflito acrescenta
  sem substituir decisões já existentes? Documentar um caso concreto.
- O jogador consegue observar causa e consequência? Se não, não
  introduzir punição social persistente.
- Se aprovado um novo estado, definir autoridade, privacidade,
  migração, reset, reconexão e teste antes de implementar.

Personalidades, confiança e conflitos são hipóteses de design, não
mecânicas implementadas ou aprovadas por este roteiro.


## Roteiro de revisão dos infectados (TASK-024)

**Estado: proposto; nenhuma execução de IA ou medição de desempenho
foi realizada nesta rodada.** Usar a campanha 3D real e registrar
revisão, semente, modo, quantidade de atores, geometria e configuração.
Cenários forçados não equivalem a frequência de encontros naturais.

| ID | Cenário | Resultado esperado ou hipótese | Contrato de referência |
|---|---|---|---|
| INF-01 | Comparar quatro tipos com ataque iniciado e evitado | Preparação e impacto distinguíveis; janela de resposta legível | `campaign_combat_full_checks.gd` |
| INF-02 | Emitir ruído dentro e fora do alcance e ocultar o emissor | Investiga a origem audível sem aquisição onisciente do alvo | `campaign_noise_travel_checks.gd` |
| INF-03 | Testar alvo visível, parede, diferença de piso e perda de visão | Oclusão e memória limitada; ataque sem atravessar geometria | `campaign_noise_travel_checks.gd`, `campaign_combat_full_checks.gd` (cobertura parcial) |
| INF-04 | Atrair vários atores com estímulo comum e observar passagem estreita | Convergência física e ataques legíveis; medir aglomeração | Revisão coletiva nova, sem suíte de horda equivalente |
| INF-05 | Perder linha de visão e tentar sair da zona de ameaça | O jogador pode distinguir perseguição, investigação e busca encerrada | `campaign_noise_travel_checks.gd` |
| INF-06 | Sair da zona de streaming e retornar; recarregar checkpoint | Registro de identidade, posição, tipo, saúde e morte coerente | `campaign_checkpoint_checks.gd`, `campaign_snapshot_codec_checks.gd` (cobertura parcial) |
| INF-07 | Atrair ameaça para entrada reforçada e observar aliado próximo | Dano real à barricada e percepção individual do NPC | `building_shelter_runtime_checks.gd`, `ally_travel_perception_checks.gd` |
| INF-08 | Repetir encontro em host/convidado com atores crescentes | Autoridade única, efeitos consistentes e custo medido | `campaign_coop_runtime_checks.gd`; desempenho coletivo requer medição nova |

### Protocolo de comparação

- Fixar cenário, semente, revisão e estímulo; comparar primeiro um ator,
  depois grupos candidatos com 4 e 8 atores em fixture identificada.
  Os tamanhos são amostras experimentais, não limites nem metas.
- Registrar tempos e distâncias, identidades, estados de alerta, dano,
  linha de visão, posição antes/depois e recursos gastos pelo jogador.
- Repetir cada configuração ao menos três vezes; documentar variação,
  falhas e condição da máquina. Medir frame p50/p95 quando aplicável.
- Considerar a cobertura das suítes existentes como referência, não
  aprovação automática de toda a linha. Cenários novos exigem prova
  específica da frente de IA, incluindo aceite visual.
- Não adicionar migração, diretor de dificuldade, novos tipos ou
  respawn coletivo enquanto sua contribuição e compatibilidade com
  saves, streaming e coop não estiverem definidas.

A V5 é uma especificação e roteiro de avaliação, sem alteração do
runtime, da configuração de IA ou do balanceamento.


## Roteiro de revisão ambiental integrada (TASK-024)

**Estado: proposto; nenhuma simulação de clima ou regressão visual
foi executada na V6.** Registrar revisão, branch, versão de geração,
semente, tempo acumulado, resolução, hardware e modo de renderização.
Fixar uma travessia, um local aberto e uma área construída para
comparação. Separar evidência da base, protótipo e composição integrada.

| ID | Cenário | Resultado esperado ou hipótese | Contrato de referência |
|---|---|---|---|
| ECO-01 | Acompanhar mudança de condição e passagem dia/noite | Relógio e condição reproduzíveis; ruído e visibilidade coerentes | `campaign_state_checks.gd`, `campaign_noise_travel_checks.gd` (parcial) |
| ECO-02 | Comparar a mesma vista diurna e noturna | Luz real, direção e sombras coerentes; leitura da rota | `lighting_profile_checks.gd`, `lighting_runtime_checks.gd` |
| ECO-03 | Percorrer ponte, vau e área de água profunda | Superfície, barreira e navegação concordam; travessia preservada | `world_layout_checks.gd` |
| ECO-04 | Atravessar grama e arbustos, parar e sair | Contato localizado, raízes fixas e recuperação sem dano | `campaign_grass_contact_checks.gd`, `campaign_shrub_contact_checks.gd` |
| ECO-05 | Pausar e retornar a chunk natural | Sem avanço indevido ou deformação acumulada | `campaign_grass_contact_checks.gd`, `campaign_shrub_contact_checks.gd` |
| ECO-06 | Simular chuva, cheia e vazante em protótipo isolado | Continuidade entre chunks, volume, umidade e tempo de recuperação mensuráveis | Evidência da frente de água na revisão efetivamente testada |
| ECO-07 | Comparar host/convidado e recarregar estado em mudança ambiental | Tempo comum e estado autoritativo; apresentação não altera gameplay | `campaign_coop_runtime_checks.gd`, `campaign_checkpoint_checks.gd` (parcial) |
| ECO-08 | Comparar exterior, abrigo e exposição em eventual sistema de temperatura | Causa, consequência e recuperação legíveis; nenhuma punição sem regra aprovada | Hipótese futura; não há teste de temperatura na base inspecionada |

### Medidas e portas de integração

- Registrar hora do jogo, condição, visibilidade, raio de ruído,
  estado da travessia, posição e amostras de contato antes/depois.
- Para água dinâmica, registrar separadamente entrada, saída,
  armazenamento, variação de volume e erro residual; não tratar
  mudança de cor como prova de conservação.
- Para umidade, distinguir superfície seca, molhada, submersa e
  vazante; para vegetação, separar geometria, colisão e resposta visual.
- Antes de combinar branches, verificar arquivos sobrepostos,
  propriedade do relógio, ordem de atualização, versão de geração,
  compatibilidade de checkpoint e autoridade em coop.
- Medir p50/p95 de frame, memória e custo de atualização sob as
  mesmas condições quando houver uma versão integrada; não extrapolar
  resultados de cena isolada para campanha completa.
- Executar regressão central e obter aceite humano somente na
  revisão que de fato integra os recursos. Falta de evidência,
  incompatibilidade de assets ou execução incompleta não é aprovação.

A V6 não autoriza mudanças fisiológicas, clima novo, natação,
colisão de vegetação adicional ou ativação de inundação na campanha.


## Roteiro de revisão de bases (TASK-024)

**Estado: proposto, sem execução de gameplay na V7.** Registrar
revisão, semente, modo, edifício, piso, custos efetivamente configurados
e estado de ameaças. Não usar fabricação DEV ou receita injetada como
prova de disponibilidade na campanha normal.

| ID | Cenário | Resultado esperado | Contrato existente |
|---|---|---|---|
| BAS-01 | Inspecionar salas, tentar ativar antes/depois de limpar ameaças | Recusas legíveis; inspeção pessoal e ameaça autoritativa | `building_shelter_model_checks.gd`, `building_shelter_hud_checks.gd` |
| BAS-02 | Fabricar e colocar cama em interior, parede e escada | Custo correto; recusa sem consumo; piso e área válidos | `building_shelter_model_checks.gd`, `building_shelter_runtime_checks.gd` |
| BAS-03 | Fechar, reforçar, sofrer dano, reparar e destruir entrada | Estado, ruído, colisão e custo coerentes; sem reparo sob ataque | `building_shelter_runtime_checks.gd`, `building_shelter_model_checks.gd` |
| BAS-04 | Depositar, expandir e acessar estoque por outro integrante | Capacidade e materiais únicos; sem acesso remoto ou duplicação | `full_session_checks.gd`, `building_shelter_coop_checks.gd` |
| BAS-05 | Dormir com e sem ameaça, solo e com parceiro acordado | Interrupção e escala de relógio corretas; infecção continua | `campaign_state_checks.gd`, `full_session_checks.gd` |
| BAS-06 | Abandonar base cheia, com mochila cheia e depois válida | Recusa atômica; cama recuperada; investimento local preservado | `building_shelter_model_checks.gd` |
| BAS-07 | Recarregar base ativa e antiga; reativar local | Estado, nível e barricadas persistem conforme revisão | `building_shelter_reload_checks.gd`, `campaign_checkpoint_checks.gd` |
| BAS-08 | Comparar base nova e fortificada em saída e retorno | Medir manutenção, risco, mobilidade e custo; defesa não impede fuga arbitrariamente | Revisão humana e ensaio de balanceamento novo |

### Registro de infraestrutura

Por local, registrar área/piso, inspeções, cama, entrada (aberta,
fechada, reforçada ou destruída), saúde das barreiras, materiais
carregados e comuns antes/depois, capacidade e tempo de sono.
Registrar ameaças elegíveis e duração efetiva de contato; comparar
dano observado com a fórmula, sem supor contribuição contínua.
Ao mudar de base, distinguir investimento local, cama portátil,
estoque retirado e destino dos aliados na revisão integrada.

Só declarar nova infraestrutura aprovada após esclarecer custo,
efeito, acesso, falha, manutenção, migração e comportamento em
coop. A cobertura das suítes citadas não substitui execução
da revisão integrada nem avaliação humana de balanceamento.


## Roteiro de revisão tática (TASK-024)

**Estado: proposto; sem execução de combate nesta rodada.**
Registrar revisão, semente, tipo de alvo, habilidades, arma, postura,
distância, estado inicial e configuração. Separar fixture de combate
da frequência e dificuldade observadas em campanha normal.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| TAC-01 | Golpe comum/pesado com acerto, erro e interrupção | Vigor, impacto único, desgaste e preparação coerentes | `campaign_combat_full_checks.gd`, `campaign_playable_combat_checks.gd` |
| TAC-02 | Esquiva, contra-ataque e empurrão por tipo de alvo | Janela real, alvo correto, resistência e feedback | `campaign_combat_full_checks.gd` |
| TAC-03 | Disparo, oclusão, recarga concluída e interrompida | Munição, desgaste, ruído, dispersão e impacto | `campaign_playable_combat_checks.gd`, `campaign_combat_full_checks.gd` |
| TAC-04 | Execução em alvo caído e furtiva, sucesso e falha | Elegibilidade, duração, custo e consequência da interrupção | `campaign_combat_full_checks.gd` |
| TAC-05 | Desgastar, reparar, melhorar e substituir arma | Identidade e custo real; arma destruída não recuperada | `full_session_checks.gd` |
| TAC-06 | Sofrer dano, cair, reanimar ou retornar | Estado, interrupção, bolsa e ameaça ao retorno | `campaign_state_checks.gd`, `campaign_authority_lifecycle_checks.gd` |
| TAC-07 | Comparar comando no host e réplica convidada | Sem efeito duplo, munição duplicada ou dano local não autorizado | `campaign_coop_runtime_checks.gd`, `campaign_combat_full_checks.gd` |
| TAC-08 | Comparar descrição, modelo e duração real das habilidades | Resolver divergências de contra-ataque, recuperação e detecção | `full_session_checks.gd`, `campaign_combat_full_checks.gd` (cobertura parcial) |

### Registro de encontro e aceite

Registrar vigor, saúde, durabilidade, munição carregada e reserva
antes/depois, tempo de preparação e impacto, alvo, ruído e resultado.
Distinguir impacto nominal de dano efetivo, erro de alcance,
interrupção, ação recusada e execução concluída. Comparar uma
abordagem que evita combate com uma que enfrenta o alvo, sem
forçar equivalência de recompensa. Em coop, registrar autoridade
e apresentação separadamente.

A revisão de TAC-08 exige confrontar valores exibidos e realmente
consumidos pelo runtime integrado; não escolher um valor final
arbitrariamente. Ferimentos anatômicos e novas regras de tratamento
permanecem propostas não aprovadas. Não encaminhar alterações
para implementação sem confirmar contribuição e escopo.


## Roteiro de revisão econômica (TASK-024)

**Estado: proposto, sem execução de gameplay nesta rodada.**
Fixar revisão, três sementes, modo normal, identidades, ciclo de
renovação e tempo inicial. Separar oferta gerada, oferta acessível,
coleta efetiva e estoque transportado.

| ID | Cenário | Resultado esperado ou hipótese | Contrato de referência |
|---|---|---|---|
| ECO-N01 | Comparar oferta inicial e renovada por distrito | Faixas e fontes coerentes; itens raros não tratados como renováveis sem evidência | `world_layout_checks.gd` |
| ECO-N02 | Coletar com mochila quase cheia e fabricar primeiro mapa | Prioridade válida, consumo de dois ingredientes, saldo líquido correto | `physical_map_crafting_checks.gd`, `physical_personal_loot_checks.gd` |
| ECO-N03 | Fabricar cama com receita válida, vazia e insuficiente | Transformação atômica e nenhuma fabricação gratuita | `bed_inventory_checks.gd` |
| ECO-N04 | Prévia, depósito concorrente e retirada no coop | Confirmação revalida espaço, saldo comum contado uma vez | `full_session_checks.gd`, `building_shelter_coop_checks.gd` |
| ECO-N05 | Consumir, estudar manual, recarregar e transmitir rádio | Cada débito corresponde a um efeito real e permitido | `full_session_checks.gd`, `campaign_combat_full_checks.gd` |
| ECO-N06 | Recuperar bolsa parcial, substituir arma e expirar bolsa | Sem duplicação; distinguir transferência, perda e desgaste | `campaign_state_checks.gd`, `full_session_checks.gd` (cobertura parcial) |
| ECO-N07 | Comparar reconexão e nova identidade em ciclo avançado | Estoque pessoal preservado; registrar efeito da nova oferta sobre o depósito | `physical_personal_loot_checks.gd`, `campaign_coop_runtime_checks.gd` |
| ECO-N08 | Registrar três expedições sucessivas com mesmo grupo | Saldo conciliado e custos observados; medir espera versus exploração | Ensaio de economia novo, sem aprovação automática |

### Ficha de conciliação

Para cada item e etapa, registrar quantidades iniciais, coleta,
transformação, transferências, consumo, perdas, saldo esperado e
saldo observado; identificar estoque pessoal ou comum, recipiente
e ciclo. Para divergência, registrar a primeira operação em que
o saldo deixa de fechar. Para armas, registrar também ID, desgaste
e melhoria antes/depois. Identificar carga de rádio separadamente.

O aceite funcional exige que diferenças sejam explicadas por
operações previstas; o aceite econômico exige avaliação humana de
escassez, variedade de decisões e custos. Não modificar oferta,
receitas ou capacidade com base em uma única expedição.


## Roteiro de revisão da exploração (TASK-024)

**Estado: proposto; nenhuma geração ou sessão de gameplay
foi executada na V10.** Registrar revisão, versão de geração,
semente, ponto de retorno, posse de mapa e identidade. Fixar
três sementes para percurso humano e uma amostra determinística
maior para análise da diversidade. Não mudar sementes após
observar um resultado desfavorável sem registrar a seleção.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| EXP-M01 | Repetir semente/versão e comparar versão diferente | Layout, IDs, loot e versão reproduzíveis; saves antigos preservados | `world_layout_checks.gd`, `procedural_refinement_checks.gd` |
| EXP-M02 | Amostrar regiões opcionais, lotes e marcos | Cinco essenciais sempre presentes; variação condicional sem bloquear recursos | `world_layout_checks.gd`, `procedural_refinement_checks.gd` |
| EXP-M03 | Consultar rotas dos oito retornos e caminhar até hospital | Rede conectada; porta, escada e sala da cura fisicamente acessíveis | `world_layout_checks.gd`, `procedural_network_checks.gd` |
| EXP-M04 | Comparar exploração antes/depois do primeiro mapa | XP pessoal sem duplicação; conhecimento não revelado retroativamente | `physical_map_progression_checks.gd`, `physical_map_crafting_checks.gd` |
| EXP-M05 | Visitar edifício, piso e salas; marcar destino | Registro conforme visita; seta não promete rota; sem revelar outro piso | `campaign_map_full_checks.gd`, `physical_map_model_checks.gd` |
| EXP-M06 | Comparar informação recente, obsoleta e estado real | Idade da observação correta; testar diferença entre proximidade e visão | `campaign_map_full_checks.gd` (cobertura parcial) |
| EXP-M07 | Separar host e convidado, afastar e retomar chunks | Conhecimento pessoal; suporte físico e estado preservado | `physical_map_coop_checks.gd`, `world_layout_checks.gd`, `clean_client_stream_checks.gd` |
| EXP-M08 | Fazer rotas alternativas sem mapa, depois com mapa | Medir desvio, orientação, risco, recursos e retorno; identificar sinais enganosos | Ensaio humano novo |

### Protocolo de diversidade e legibilidade

Registrar presença por região, número de repetições condicionadas,
distâncias e conectividade. Para amostra automatizada, guardar
lista de sementes e número de casos; reportar contagens e
frequências observadas, não exigir coincidência exata com
probabilidades nominais. Uma região rara ausente em amostra
pequena não prova defeito. Um retorno inacessível é uma falha
reproduzível, independentemente da frequência.

Em percurso humano, registrar rota pretendida, rota real,
desvios, marcos reconhecidos, tempo simulado e motivo de
mudança de plano. Registrar separadamente mapa do avaliador
técnico e informação disponível ao jogador. Validar prefetch,
persistência e orçamento de streaming na revisão integrada,
sem atribuir resultados de branches isoladas à campanha.


## Roteiro de revisão de interface (TASK-024)

**Estado: proposto; sem execução visual ou de gameplay na V11.**
Registrar revisão integrada, modo normal/DEV, idioma, resolução,
escala, dispositivo de entrada e estado inicial. Comparar a
tela lógica 640 × 360 e a saída em resoluções 1280 × 720 e
1920 × 1080 como amostras de avaliação; não presumir suporte
a outras proporções sem verificar.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| UX-01 | Alternar HUD compacto/detalhado e provocar estado crítico | Barras, valores e alerta presentes; sem sobreposição | `clean_hud_checks.gd` |
| UX-02 | Abrir, percorrer, rolar e fechar páginas com mouse, teclado e controle | Foco visível, ação acessível, sem armadilha de navegação | `full_campaign_hud_checks.gd` (cobertura parcial) |
| UX-03 | Abrir mapa sem item, fabricar e consultar; editar destino | Requisito claro, marcação pessoal e tempo ativo | `physical_map_hud_checks.gd`, `physical_map_runtime_checks.gd` |
| UX-04 | Comparar mochila, mapa, habilidades e pausa no solo/coop | Relógio e ameaça de acordo com estado real, sem pausa implícita | `campaign_combat_full_checks.gd`, `campaign_coop_runtime_checks.gd` |
| UX-05 | Exibir receita, custo, falta de material e confirmação de abandono | Ação recusada explicada; nenhum débito indevido | `building_shelter_hud_checks.gd` |
| UX-06 | Receber SOS, expirar aviso, mudar permissão ou remover aliado | Estado persistente disponível; foco e ações coerentes | `ally_travel_hud_checks.gd` |
| UX-07 | Avaliar contraste, texto, escala e alternativas a sinais por cor | Medições por condição e registro de barreiras; sem certificação automática | Ensaio de acessibilidade novo |
| UX-08 | Jogar com áudio normal, reduzido e sem áudio; interromper ação | Risco e consequência legíveis por sinais disponíveis | Revisão sensorial nova; `campaign_playable_combat_checks.gd` (parcial) |

### Registro de experiência e aceite

Capturar a tela completa, estado autoritativo associado e dispositivo.
Para cada tarefa, anotar objetivo, caminho de entrada, tempo até
concluir, recusa, erro de navegação, foco perdido e compreensão
do estado do mundo. Medir contraste nos fundos reais e registrar
elementos que dependem exclusivamente de cor, som ou animação.
Não tratar captura isolada como validação de todos os estados.

Separar aprovação funcional, avaliação visual e acessibilidade
humana. Avaliar as mudanças posteriores de foco e áudio na
revisão efetivamente integrada. Não chamar uma opção de
acessível ou aprovada antes de demonstrar seu funcionamento.


## Roteiro de revisão sonora (TASK-024)

**Estado: proposto; nenhuma captura de microfone, reprodução
ou teste de gameplay foi executado na V12.** Registrar revisão,
modo, dispositivo de áudio, driver, volume, contexto do mundo,
identidades e condição de rede. Usar PCM sintético para verificações
automatizadas e sessão privada consentida para escuta humana.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| SON-01 | Emitir ruído dentro/fora do alcance, de dia/noite e sob vento | Origem, raio e reação coerentes; não confundir som ouvido com alerta | `campaign_noise_travel_checks.gd`, `campaign_combat_full_checks.gd` |
| SON-02 | Iniciar sem consentimento, autorizar, usar PTT e revogar | Nenhuma captura automática; fim de transmissão e limpeza | `campaign_network_checks.gd`; dispositivo real requer teste humano |
| SON-03 | Voz a 0, 11, 18 e mais de 18 m | Audiência autorizada e ganho observado; avaliar corte na fronteira | `campaign_network_checks.gd`, `campaign_coop_runtime_checks.gd` (parcial) |
| SON-04 | Rádio desligado, ligado, sem carga e recepção | Autoridade, débito somente na transmissão e falha clara | `full_session_checks.gd`, `campaign_network_checks.gd` |
| SON-05 | Sobrepor vozes e efeitos, atrasar pacotes e sair da sessão | Limites de buffers, pico, limpeza, ausência de eco indevido | `campaign_network_checks.gd`; efeitos integrados requerem ensaio novo |
| SON-06 | Percorrer biomas, margem de água, amanhecer e retorno | Transição local suave e players limitados; nenhum ruído de gameplay inventado | Probes específicos da frente de áudio na revisão testada |
| SON-07 | Comparar exterior, interior, obstáculo e direção de fontes | Registrar capacidades atuais; oclusão e espacialização novas exigem implementação | Ensaio acústico futuro |
| SON-08 | Jogar com áudio reduzido, normal e desligado | Alertas críticos compreensíveis sem revelar ameaças ocultas | `clean_hud_checks.gd`, `campaign_playable_combat_checks.gd` (parcial) |

### Medidas e proteção de privacidade

Para voz, medir distância, destinatários, ganho, tamanho e
frequência de pacotes, latência percebida/medida, descartes,
picos e duração de transmissão. Não guardar conteúdo de fala
ou identificadores privados nas evidências; usar sinais de teste
e autorização explícita dos participantes para escuta real.
Para ambiência, registrar bioma, hora, água, número de players,
transições, repetição e custo de processamento. Separar picos
digitais de conforto e inteligibilidade, que exigem escuta.

O aceite deve distinguir protocolo, reprodução sintética,
dispositivo real, composição integrada e avaliação humana.
Não abrir microfone em execução automatizada. Não atribuir
resultados de um probe isolado a uma sessão de rede real.


## Roteiro de revisão multiplayer (TASK-024)

**Estado: proposto; nenhuma conexão ou sessão de gameplay
foi executada na V13.** Registrar revisão, semente, topologia,
identidades fictícias, número de registros e conexões, configuração
de rede, relógio e checkpoint isolado. Não incluir código de
acesso, tokens ou voz de participantes nas evidências.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| COOP-01 | Abrir sessão privada, conectar novo convidado e reconectar existente | Autenticação, limite total, kit inicial não duplicado e identidade preservada | `campaign_network_checks.gd`, `campaign_coop_runtime_checks.gd` |
| COOP-02 | Enviar ações válidas e inválidas com estado desatualizado | Autoridade do peer, recusa sem mutação indevida e retorno legível | `campaign_integration_guards_checks.gd`, `campaign_coop_runtime_checks.gd` |
| COOP-03 | Explorar separadamente e coletar recurso pessoal/comum | Mapas e estoque pessoal isolados; arma e depósito comuns únicos | `physical_map_coop_checks.gd`, `physical_personal_loot_checks.gd`, `building_shelter_coop_checks.gd` |
| COOP-04 | Transferir item, reanimar e carregar sob interrupção | Quantidade, custo, proximidade, tempo e estado corretos | `campaign_state_checks.gd`, `campaign_coop_runtime_checks.gd` |
| COOP-05 | Desconectar em ação, manter outro conectado e retomar | Entrada limpa, estado continua conforme relógio; nenhuma identidade nova | `campaign_coop_runtime_checks.gd`, `campaign_authority_lifecycle_checks.gd` |
| COOP-06 | Variar atraso, perda e volume de atualizações em rede isolada | Medir cadência, tamanho, rejeições e divergência visual; sem autoridade duplicada | `campaign_snapshot_codec_checks.gd`, `campaign_network_checks.gd` (parcial) |
| COOP-07 | Fechar host, simular falha de save e restaurar checkpoint | Falha comunicada; sem migração ou reversão de morte definitiva | `campaign_checkpoint_checks.gd`, `campaign_authority_lifecycle_checks.gd` |
| COOP-08 | Realizar expedição com 2 e depois grupo maior até o limite permitido | Avaliar logística, divisão voluntária de papéis, fuga e comunicação | Ensaio humano novo; reconexão automática exige revisão integrada |

### Registro de rede e continuidade

Anotar instantes de comando, decisão autoritativa e apresentação,
tamanho e cadência de snapshots, erros, estados divergentes e
primeira operação que os produz. Comparar contagem de identidades
persistidas e peers conectados. Registrar saúde, inventário,
posição, mapa, estado de aliados, relógio e estoque comum antes
da desconexão e após retomada. Simular perda de rede somente
em ambiente de teste autorizado, sem afetar sessões reais.

Executar separadamente testes de protocolo, integração do
controlador e jogo humano. A reconexão automática da frente
paralela não é requisito já aprovado na base; validar opt-in,
cancelamento, exaustão, identidade e retomada da cena na
revisão que efetivamente incorpora a mudança.


## Roteiro de revisão de acontecimentos (TASK-024)

**Estado: proposto; nenhum evento ou campanha foi executado
na V14.** Registrar revisão, semente, configuração de eventos,
origem do sorteio, relógio, identidade do ator e estado anterior.
Distinguir eventos emergentes em modo normal de fixtures com
taxa, rolagem ou prazo configurados explicitamente.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| EVT-01 | Viajar com configuração padrão e com sorteio controlado | Padrão sem sorteios; elegibilidade somente em viagem | `ally_travel_model_checks.gd`, `ally_travel_solo_checks.gd` |
| EVT-02 | Criar evento pendente em local livre e bloqueado | Prazo começa após perigo físico válido; sem spawn inválido | `ally_travel_model_checks.gd`, `ally_travel_rescue_checks.gd` |
| EVT-03 | Receber pista, aproximar e resolver cerco ou sequestro | Pista aproximada, condições de resgate e retorno físico coerentes | `ally_travel_rescue_checks.gd`, `ally_travel_hud_checks.gd` |
| EVT-04 | Pausar, salvar, recarregar e deixar prazo expirar | ID e estado persistem; prazo respeita pausa; morte não revertida | `ally_travel_model_checks.gd`, `ally_travel_rescue_checks.gd` |
| EVT-05 | Simular eventos simultâneos e pedidos de outro responsável | Isolar guardas e eventos; rejeitar ação sem autoridade | `ally_travel_coop_checks.gd`; teste adicional da frente de aliados |
| EVT-06 | Obter cura, consumir e continuar; perder último sobrevivente recuperável | Tratamento não encerra por vitória; fim e reinício explícitos | `campaign_state_checks.gd`, `campaign_authority_lifecycle_checks.gd` |
| EVT-07 | Comparar campanhas com mesma semente e decisões diferentes | Repetição de layout sem exigir repetição de resultados; preservar saves | `world_layout_checks.gd`, `campaign_checkpoint_checks.gd` |
| EVT-08 | Registrar objetivos espontâneos em três expedições | Medir variedade, escolhas, interrupções e consequências; sem forçar missão | Ensaio humano novo |

### Registro e aceite de eventos

Registrar tempo elegível de viagem, rolagens quando controladas,
ID do evento, tipo, posição aproximada disponível ao jogador,
posição técnica, prazo, guardas, resultado, motivo de recusa e
consequência persistente. Medir frequência por tempo elegível,
não por tempo total de sessão. Na configuração zero, não
interpretar ausência de sorteio como falha.

Para rejogabilidade, registrar objetivos escolhidos pelo jogador,
rotas, mudanças de plano, perdas, recursos e recuperação.
Comparar diversidade sem inventar taxa ideal de sucesso. A
eventual ativação de eventos raros exige avaliação da
viabilidade do resgate, concorrência, feedback e balanceamento
na versão integrada, não somente aprovação de fixtures.


## Roteiro de revisão artística (TASK-024)

**Estado: proposto; nenhuma captura ou renderização foi realizada
na V15.** Fixar revisão, renderer, hardware, resolução, câmera,
semente, local e hora de jogo. Comparar referência e candidato
sem mudar simultaneamente iluminação, exposição e materiais
sem documentar as diferenças.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| ART-01 | Comparar silhuetas de sobrevivente e quatro infectados na câmera normal | Tipos, postura e ameaça legíveis; escala física preservada | `campaign_playable_combat_checks.gd` (parcial) |
| ART-02 | Caminhar, correr, agachar, subir escada, golpear e cair | Sequência legível, apoio e transições coerentes; sem dano visual duplicado | `campaign_combat_full_checks.gd`; clipes 3D exigem avaliação própria |
| ART-03 | Comparar exterior, interior e recorte de telhado | Acesso e colisão mantidos; boa leitura sem revelar informação indevida | `world_layout_checks.gd`, `building_architecture_checks.gd` |
| ART-04 | Comparar concreto, tijolo, metal, madeira e terreno em movimento | Desgaste específico, escala, normais e texturas coerentes | `streamed_materials_checks.gd` (parcial) |
| ART-05 | Renderizar mesmo local ao amanhecer, meio-dia, entardecer e noite | Luz, sombra, contraste e silhueta coerentes com perfil real | `lighting_profile_checks.gd`, `lighting_runtime_checks.gd` |
| ART-06 | Verificar manifesto, hash, escala e colocar marco em geração compatível | Aprovação rastreável e asset correto; travessia e colisão preservadas | `asset_integration_checks.gd` |
| ART-07 | Aproximar vegetação, sair e retornar a chunk | Composição estável, reação localizada, sem clipping persistente | `campaign_grass_contact_checks.gd`, `campaign_shrub_contact_checks.gd` |
| ART-08 | Comparar composição integrada e desempenho com baseline | Aceite humano de identidade visual; medir frame p50/p95, memória e contagem de recursos | Ensaio novo, não inferido de protótipos |

### Evidências e porta de aprovação

Guardar imagens comparáveis da câmera normal, de aproximação e
dos ângulos relevantes; para animação, registrar sequência e
tempo de apoio/impacto. Identificar arquivo e hash, geração,
configuração gráfica e condições ambientais. Medir malha e
materiais quando necessário; não tratar quantidade de triângulos
como medida única de custo ou qualidade.

Registrar separadamente integridade, validação funcional,
desempenho e aprovação estética humana. Não declarar asset
aprovado por ausência de erro headless, nem transformar
captura de protótipo em aceite da campanha integrada. Não
modificar assets, manifesto ou regras de autoria na TASK-024.


## Roteiro de revisão física (TASK-024)

**Estado: proposto; sem execução de física ou gameplay na V16.**
Registrar revisão, semente, frequência de atualização, delta,
ator, estado, posição, direção, velocidade alvo e deslocamento
efetivo. Separar percurso por colisão real de consulta geométrica
e distinguir simulação autoritativa de apresentação.

| ID | Cenário | Evidência esperada | Contrato de referência |
|---|---|---|---|
| FIS-01 | Caminhar, correr, agachar e esquivar em piso livre | Velocidades e modificadores coerentes; sem duplicar movimento | `campaign_playable_combat_checks.gd`, `full_session_checks.gd` (parcial) |
| FIS-02 | Percorrer degraus, rampas e obstáculos baixos/altos | Subida dentro do limite; sem atravessar teto ou parede | `world_layout_checks.gd` (parcial); ensaio de limiares novo |
| FIS-03 | Subir e descer os dois lances do hospital com jogador e aliado | Apoio contínuo, pavimento correto, ausência de teleporte | `world_layout_checks.gd`, `ally_travel_stairs_checks.gd` |
| FIS-04 | Cruzar ponte, vau e passarela; tentar água profunda | Suporte e barreiras coerentes com geometria e passagem | `world_layout_checks.gd`, `asset_integration_checks.gd` |
| FIS-05 | Interagir próximo a paredes, pisos sobrepostos e objetos concorrentes | Alvo real, distância e autorização coerentes; registrar lacuna de oclusão | `building_shelter_runtime_checks.gd`, `physical_personal_loot_checks.gd` (parcial) |
| FIS-06 | Parar, afastar e retomar contato com vegetação | Resposta local e recuperação; não confundir deformação com bloqueio | `campaign_grass_contact_checks.gd`, `campaign_shrub_contact_checks.gd`, `grass_capsule_exclusion_checks.gd` |
| FIS-07 | Atravessar fronteira de chunks, pausar e replicar movimento | Suporte sem lacunas, timers coerentes e nenhuma física duplicada no cliente | `campaign_coop_runtime_checks.gd`, `world_layout_checks.gd` |
| FIS-08 | Comparar cena integrada com novos objetos e água dinâmica | Colisão, interação, estado, custo e persistência consistentes | Ensaio novo na revisão efetivamente integrada |

### Registro de movimento e aceite

Amostrar posição e suporte por passo de física; registrar
deslocamento máximo, erro de altura, contato, duração sem
suporte, transição de pavimento e motivo de bloqueio.
Comparar velocidades apenas em percurso compatível com
a hipótese de velocidade nominal. Repetir com ator de
referência, aliado e cliente replicado, sem equiparar seus
controladores. Para interação, registrar candidato selecionado,
distâncias, diferença vertical, oclusão quando aplicável
e efeito realmente autorizado.

Validar separadamente geometria, colisão, animação e estado
persistente. Captura visual ou teste de modelo isolado não
prova ausência de clipping físico. Definir tolerâncias e
orçamento de desempenho com medições da versão integrada,
não como promessa desta rodada documental.


## Roteiro de coordenação e integração Multi-IA (TASK-024)

**Estado: protocolo proposto; inventário Git executado na rodada 17.** Ver o [inventário das 24 frentes](README.md#coordenação-das-frentes-paralelas-task-024-rodada-17). Nenhum merge ou aceite de gameplay foi executado nesta rodada.

| ID | Verificação por candidato | Critério |
|---|---|---|
| INT-01 | Identidade | Task, issue, branch, HEAD, base e data registrados; ref remota conferida. |
| INT-02 | Preservação | Worktree da frente e main inspecionados sem alterar arquivos pendentes; candidato fixado por SHA. |
| INT-03 | Escopo | Diff desde merge-base comparado ao cartão; desvios justificados com o responsável. |
| INT-04 | Contratos compartilhados | Sobreposição de caminhos, dependências sem sobreposição textual e possíveis implementações duplicadas registradas. |
| INT-05 | Evidências | Testes e capturas vinculados ao SHA e ambiente; distinguir protótipo, gameplay integrado, desempenho e aceite humano. |
| INT-06 | Integração isolada | Simular integração fora da main; registrar conflitos reais e não resolver automaticamente em favor de um lado. |
| INT-07 | Regressão | Executar verificações focais e executor central conforme o contrato, com marcadores válidos e sem erros do motor; registrar bloqueios. |
| INT-08 | Decisão | Separar rodada validada, candidata à integração, integrada e aceite do usuário. Não encerrar frente só porque houve commit ou push. |

Ficha por rodada: TASK, HEAD/base/remoto, caminhos alterados e fora do escopo, alterações locais, dependências, evidência/resultado, limitações, próximo passo e decisão pendente. Não converter contagem de commits em progresso percentual. Atualizar o retrato se qualquer HEAD mudar antes da integração.


### Resultado da primeira triagem (rodada 18)

- [x] INT-01: HEAD e publicação das 24 frentes observados após fetch.
- [x] INT-02: pendências nos 24 worktrees inventariadas sem alterá-los.
- [x] INT-05 (levantamento inicial): nove summaries recentes lidos; bloqueios e falhas separados de ausência de evidência. Não equivale à aprovação das frentes.
- [x] INT-06 (parcial): seis simulações Git individuais limpas contra 5d41b19.
- [x] TASK-021: 16 testes Python reproduzidos de árvore simulada, 222 arquivos extraídos e cópia removida.
- [ ] INT-03/04: justificar desvios de escopo e conferir dependências sem sobreposição textual.
- [ ] INT-06: testar composição cumulativa e conciliar main local.
- [ ] INT-07: regressão e validação gráfica/física nos candidatos, com recursos disponíveis.
- [ ] INT-08: decisão de integração e aceite; nenhuma frente encerrada.

[Inventário e resultados da rodada 18](README.md#triagem-de-evidências-e-integração-simulada-task-024-rodada-18).


### Resultado de composição (rodada 19)

- [x] INT-06: seis candidatas compostas cumulativamente por Git, sem refs produtivas alteradas.
- [x] INT-04: 16 pares testados, cinco conflitos reais localizados; fichas de resolução registradas.
- [x] INT-04: contrato concorrente de efeitos de combate 007/009 identificado.
- [x] INT-05: 16/16 contratos Python em cada uma de duas árvores simuladas; 32 execuções, sem gameplay.
- [ ] INT-03/04: conciliar os cinco conflitos com responsáveis e investigar duplicidade 002/005.
- [ ] INT-07: executar testes Godot na revisão integrada, após conciliar main local e recursos.
- [ ] INT-08: aceite humano e decisão de integração.

[Composição e fichas da rodada 19](README.md#integração-cumulativa-e-contratos-cruzados-task-024-rodada-19).


### Resultado da delimitação de água (rodada 20)

- [x] INT-04: comparar responsabilidade, unidades, domínio, persistência e integração de 002/005.
- [x] INT-06 (par): merge-tree 408aa79/e9baab9 limpo, sem sobreposição textual.
- [x] INT-05: seis logs V126 e dois logs do preview irregular inspecionados, limitações de proveniência registradas.
- [x] INT-05: 13/13 verificações focais de espuma reproduzidas em Godot 4.7.2 headless, cinco scripts extraídos e temporário limpo.
- [ ] WTR-01–07: contrato somente leitura, compatibilidade visual, física, checkpoint, coop e orçamento integrado (ainda propostos).
- [ ] INT-03/04: obter acordo de escopo e publicação de 005; resolver conflitos com streaming e campanha.
- [ ] INT-07/08: regressão integrada e aceite humano.

[Delimitação e evidências da rodada 20](README.md#delimitação-da-água-e-dos-efeitos-superficiais-task-024-rodada-20).


### Resultado da conciliação água/streaming/checkpoints (rodada 21)

- [x] INT-04: confirmar dois conflitos textuais persistentes em 002/015/017 e identificar incompatibilidade semântica de proteção do envelope v3.
- [x] INT-05: 18/18 checks focais de resolução proposta com codec real e stubs de cena, sem erro de motor; cópia removida.
- [x] INT-04: documentar invalidação por identidade, seed e geração, e preservar instalação do grid e roteamento de recuperação.
- [ ] WSC-01–06: implementar soluções nas frentes responsáveis e validar streaming, persistência, recuperação e coop na campanha real.
- [ ] INT-07/08: regressão integrada e decisão do usuário.

[Conciliação e ensaio focal da rodada 21](README.md#conciliação-de-água-streaming-e-checkpoints-task-024-rodada-21).


### Resultado da conciliação gráfica/runner (rodada 22)

- [x] INT-04: reproduzir conflito 004/022 e delimitar resolução que preserva o runner recente.
- [x] INT-05: oito testes combinados e três adicionais aprovados em execuções focais; corrigida fixture de marcadores, não os critérios.
- [x] INT-04: lacuna de argumentos da execução focal 021 identificada; três checks de comando da extensão proposta aprovados.
- [x] INT-02: dois temporários removidos após timeouts e liberação de logs, sem tocar em processos/branches alheios.
- [ ] RGC-01–05: implementar acordo e executar suíte completa, leitura GPU e paridade de execução.
- [ ] INT-07/08: regressão integrada e aceite humano.

[Conciliação do runner na rodada 22](README.md#conciliação-dos-contratos-gráficos-e-do-runner-task-024-rodada-22).


### Resultado da conciliação voxel/IA (rodada 23)

- [x] INT-04: localizar três blocos do conflito 004/008, preservar perfil de ataque da 008 e apresentação da 004.
- [x] INT-05: 853/853 checks voxel originais aprovados em cópia mínima com assets reais.
- [x] INT-05: 18/18 checks de combate e 3/3 checks adicionais de snapshot aprovados após adaptar somente TestWorld; primeira execução com erros invalidada.
- [x] INT-02: remover os dois projetos temporários, sem tocar nas branches responsáveis.
- [ ] AVI-01–05: aplicar solução acordada, validar demais suítes IA, GPU, coop real e regressão global.
- [ ] INT-07/08: regressão integrada e aceite humano.

[Conciliação de animação e IA na rodada 23](README.md#conciliação-de-animação-voxel-e-ia-de-infectados-task-024-rodada-23).


### Resultado da conciliação áudio/campanha (rodada 24)

- [x] INT-04: confirmar conflito 007/017 e identificar lacunas de pausa/contexto e integração 007/009.
- [x] INT-05: 12/12 checks de ciclo de vida com nós de áudio reais e campanha simulada.
- [x] INT-05: 18/18 fontes PCM e probe original 38/38 com sidecars versionados; execução anterior sem sidecars reprovada e registrada.
- [x] INT-02: remover ambos os projetos temporários, sem alteração nas frentes produtivas.
- [x] INT-04: cinco conflitos históricos têm propostas ensaiadas parcialmente, não resoluções integradas.
- [ ] AUC-01–06: aplicar acordo de áudio, validar saves reais, playback, multiplayer e escuta.
- [ ] INT-07/08: regressão integral e aceite humano.

[Conciliação de áudio na rodada 24](README.md#conciliação-de-áudio-retomada-e-combate-task-024-rodada-24).


### Resultado da reauditoria (rodada 25)

- [x] INT-01/02/03: inventário 24 worktrees, 21 refs remotas iguais, cinco sujos, 60 caminhos fora de cinco cartões; preservar main.
- [x] INT-04/06: repetir 16 merges simulados, 11 limpos e cinco conflitos conhecidos ainda abertos.
- [x] INT-05: inspecionar dez últimos relatórios (inclui main), separar falha real, falha de checkout e bloqueio de infraestrutura.
- [x] INT-05: reproduzir divergência CRLF em 23/24 worktrees e confirmar regra existente da 004 em checkout descartável + Godot SHA (dois arquivos).
- [x] INT-04: consolidar B25-01–12 com prioridade, donos sugeridos e critérios.
- [ ] B25-01: incorporar regra de LF em integração acordada e reexecutar suite residencial real.
- [ ] B25-02–12: resolver bloqueios, validar composição integral e obter aceite do usuário.

[Reauditoria e fila da rodada 25](README.md#reauditoria-e-fila-de-integração-task-024-rodada-25).


### Resultado do diagnóstico urbano (rodada 26)

- [x] B25-10: reproduzir original 14/14 na base e 13/14 na 008, única falha de contato, sem erros de recurso após repetir com fonte do HUD.
- [x] B25-10: testar contrato de windup e recuperação na cena urbana real, 18/18 com teste candidato; sem alteração da lógica produtiva.
- [x] INT-02: quatro cópias temporárias removidas; não contabilizar primeiras execuções com dependência ausente.
- [ ] B25-10: incorporar teste acordado, verificar sinais de impacto/cancelamento/oclusão e rerun da regressão da 008.
- [ ] B25-09: reproduzir falha de desvio de aliado com proveniência estável.

[Diagnóstico de dano urbano na rodada 26](README.md#diagnóstico-do-dano-urbano-e-contrato-de-ataque-task-024-rodada-26).


### Resultado do diagnóstico de aliados (rodada 27)

- [x] B25-09: distinguir relatório histórico local do teste commitado; identificar seleção limitada à ameaça mais próxima.
- [x] B25-09: comparar base 3/8, 012 6/8 e main local 6/8 em fixture focal de métodos com raios/colisor reais.
- [x] B25-09: composição candidata 8/8, preservando desvio múltiplo e memória/cautela da 012; sem erros de motor.
- [x] INT-02: confirmar bytes do runtime local inalterados e remover temporários.
- [ ] B25-09: integração acordada e suites completas de aliados/campanha/coop em SHA estável.
- [ ] B25-01: executar suite residencial real com checkout LF corrigido.

[Diagnóstico de aliados na rodada 27](README.md#diagnóstico-de-percepção-e-desvio-dos-aliados-task-024-rodada-27).


### Resultado da validação residencial (rodada 28)

- [x] B25-01: extrair blobs canônicos, confirmar hashes e preservar sidecars.
- [x] B25-01: suite residencial original 17/17, importação e execução exit 0 sem erros; avisos SSIL/SDFGI no headless Compatibility registrados.
- [x] INT-05: registrar tentativas descartadas por CRLF e referência à cena principal não extraída; nenhuma asserção alterada.
- [x] INT-02: remover três cópias temporárias; nenhum arquivo de outra frente editado.
- [ ] B25-01: adotar regra LF em integração acordada e reexecutar via runner integrado.
- [ ] B25-02/05: roteiro de infraestrutura, configuração de motor e runner gráfico.

[Validação residencial na rodada 28](README.md#validação-integral-da-suíte-residencial-e-hashes-task-024-rodada-28).


### Resultado do preflight de infraestrutura (rodada 29)

- [x] B25-02: motor explícito, runner real em fixture Git limpa, importação fria 6,286 s, 1/1, perfil exclusivo e bloqueio de motor ausente.
- [x] B25-05: rejeição de suite gráfica em jobs=2 no CLI candidato.
- [x] B25-05: lacuna JSON checks/failed de três suítes voxel e extensão estrita com 16/16 casos de contrato.
- [x] INT-02: projeto/perfil temporários removidos, sem alteração de outros worktrees.
- [ ] B25-02: validar infraestrutura e relatórios integrais das frentes reais.
- [ ] B25-05: incorporar os contratos acordados, testar runner completo e GPU.
- [ ] B25-12: composição conjunta e regressão integral.

[Preflight da rodada 29](README.md#preflight-de-infraestrutura-e-protocolo-de-regressão-task-024-rodada-29).


### Resultado da composição conjunta (rodada 30)

- [x] INT-01/06: fixar 24 SHA e compor 21 passos limpos, adiar três frentes conflitantes.
- [x] INT-04/06: reconciliar cinco conflitos por par (oito blocos) em índice separado, preservar as 24 ancestralidades e incorporar ajustes transversais.
- [x] INT-05: git diff --check limpo; oito testes do runner, cinco casos JSON, três checks de argumentos aprovados.
- [x] INT-02: índices e fixtures removidos, refs produtivas intactas; objetos sintéticos não publicados.
- [ ] B25-03/04: obter estados estáveis, acordo de escopo/publicação.
- [ ] B25-09: incorporar conciliação de aliados após SHA estável; main suja excluída.
- [ ] INT-07/08: preflight real, importação/parse, regressão integral, GPU, coop e aceite humano.

[Composição conjunta da rodada 30](README.md#composição-conjunta-simulada-das-24-frentes-task-024-rodada-30).


### Resultado do preflight da composição (rodada 31)

- [x] INT-05/06: confirmar objeto sintético V30 e inventariar 6.126 entradas, 1.839 referências literais em 764 arquivos; 77 destinos a classificar fora de codigo/cenas/dados.
- [x] B25-02: 301/301 objetos LFS com tamanho e SHA-256 corretos; 26/26 URIs relativas dos seis glTF presentes.
- [x] INT-05: importação limpa de 468 arquivos reais, quatro scripts reconciliados aceitos por check-only, suite urbana 23/23.
- [x] INT-02: registrar extração inicial incompleta do glTF e prova inconclusiva de risco de importação de ferramenta; remover temporários.
- [ ] INT-07: instanciar campanha real, resolver dependências dinâmicas e revalidar composição com SHA atualizados.
- [ ] B25-12: regressão integral, GPU, coop e aceite explícito.

[Preflight da composição na rodada 31](README.md#preflight-de-dependências-e-compilação-da-composição-task-024-rodada-31).

### Como revisar a composição das frentes (INT-07 e B25-12)

Abra uma ficha por composição. Registre os commits, os patches locais e as
resoluções de conflitos. Exclua a variante V165 rejeitada. Se a base mudar,
identifique a nova composição e repita os testes afetados.

| Etapa | Procedimento | Evidência para o aceite |
|---|---|---|
| Campanha | Em perfil de teste, abrir `res://cenas/principal/expedition_campaign.tscn`, coletar um item e salvar em local seguro. Reabrir e conferir posição e inventário. | Passos, resultado esperado e observado e log da sessão. |
| Regressão | Rodar `python .regression/run.py` na composição e localizar a execução em `.regression/results/<execução>/summary.json`. | Exigir `codigo` 0, `status` aprovado, `problemas` vazio e `verificacoes_gameplay` positivo. Conferir as suítes previstas, os marcadores finais e a ausência de erros reais nos logs. |
| Imagem | Repetir o trajeto de dia e à noite com câmera e resolução fixas. Conferir a visibilidade do personagem junto às fachadas. | Pares de capturas com GPU e avaliação do revisor. |
| Cooperação | Em sessão privada, mover o convidado, coletar um item e reconectar. Conferir nos dois lados se a coleta ocorreu uma única vez. | Logs do anfitrião e do convidado com a mesma sequência de ações. |

Se uma suíte falhar, repita o caso na base sem a alteração, com a mesma configuração.
Classifique a falha como herdada apenas se ela também ocorrer na base. Mantenha a
suíte reprovada até passar na composição. Uma etapa sem evidência fica pendente.

- [ ] Anexar o resultado de `git diff --check` e as evidências da composição conjunta.
- [ ] Encaminhar os resultados e as pendências ao responsável pelo aceite antes da integração.
