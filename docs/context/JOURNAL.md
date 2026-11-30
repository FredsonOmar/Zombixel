# Jornal incremental

Este arquivo é append-only: não reescrever nem apagar entradas anteriores. Acrescentar uma entrada somente quando uma tarefa estiver concluída e aprovada pelo usuário.

## Modelo de entrada

### AAAA-MM-DD — Título curto
- **Entregue:** resultado verificável.
- **Decisões:** decisões aprovadas nesta tarefa.
- **Verificação:** como foi testado e resultado.
- **Próximo passo:** continuação recomendada.

### 2026-10-21 — Documentação e handoff do projeto
- **Entregue:** GDD e checklist em `docs/main/`; handoff e jornal em `docs/context/`; fluxo em `skills/project-context/SKILL.md`.
- **Decisões:** começar o jogo solo, mantendo coop como possibilidade futura.
- **Verificação:** arquivos criados e confirmados no repositório; ainda não há implementação de jogo.
- **Próximo passo:** iniciar o protótipo solo em Godot.

### 2026-10-21 — Diretrizes para agentes
- **Entregue:** `AGENTS.md` compacto, em inglês, com regras de consulta à documentação, anti-overengineering, erros visíveis, desacoplamento e UX.
- **Decisões:** evitar reconstruir sistemas complexos sem necessidade confirmada e não usar layouts placeholder.
- **Verificação:** conteúdo do arquivo lido de volta e conferido.
- **Próximo passo:** aplicar as diretrizes nas próximas implementações.

### 2026-10-22 — Direção do cenário urbano aceita
- **Entregue:** cena urbana em pixel art com fachadas, carros, destroços, HUD compacto e loop de coleta/retorno ao abrigo.
- **Aprovação:** o usuário disse que estava legal, mas pediu corrigir o personagem que parecia um PNG se movendo. Aceite restrito ao cenário/direção geral, não à animação dos personagens.
- **Verificação:** testes de gameplay com renderização Godot e captura real; movimento, colisões, coleta, combate e estados de vitória/derrota/reinício passaram.
- **Próximo passo:** refinar silhueta e animação dos personagens na direção de Death Road to Canada; a nova iteração requer avaliação própria.

### 2026-10-22 — Personagens animados aceitos
- **Entregue:** personagens originais caricatos, caminhada por quadros, idle, golpe com preparação e arma separada, reação a dano e sombra; infectados com arte própria.
- **Aprovação:** usuário respondeu "isso" e pediu estudar zumbis agressivos em conjunto e hordas de Death Road to Canada.
- **Verificação:** testes de animação e regressão de gameplay passaram no Godot com renderização; GIF do runtime capturado e quadros inspecionados.
- **Próximo passo:** pesquisar comportamento coletivo antes de alterar a IA; não registrar o estudo ou implementação futura como aprovado.

### 2026-10-25 — Modelo da espingarda sobreposta aprovado
- **Entregue:** prop GLB com seis clipes nativos e refinamentos dos encontros metal/madeira; revisão 7 em `assets/weapons/over_under_reference.glb`.
- **Aprovação:** usuário respondeu "ta aprovado" após a correção do pequeno painel estriado. Aceite do visual atual; não estabelece integração ou aprovação de gameplay, mãos ou personagem.
- **Verificação:** hash aprovado `027ce2648d7e21d87f855089db049beb797660017e39279a4001540ba780909e`; 14 testes de recurso, 216 verificações de estúdio Godot e regressão geral aprovada em `.regression/results/20261025T170653.549867Z/summary.json`. Prévia gráfica e reprodução conferidas; relatório em `output/over-under-reference/validation.json`.
- **Próximo passo:** preservar este visual; aguardar solicitação de integração ou nova tarefa, sem ampliar o escopo automaticamente.

### 2026-11-04 — Torre de caixa-d’água industrial aprovada
- **Entregue:** estrutura exterior original por script/Mixar/PBR em `assets/environment_3d/industrial_water_tower/torre_agua.glb`, 5.068 triângulos; renders e launcher individual.
- **Aprovação:** usuário respondeu “sim” à aprovação da aparência e continuação para outra estrutura. Aceite restrito ao modelo apresentado, hash `0d0fa16006f8aa11ce50cb7915d44cbff6e761a4bd10cdd2c7ef11640a544419`, conferido intacto.
- **Verificação:** auditoria de recurso sem erros, seis texturas decodificadas; render do GLB reimportado, viewer com giro/zoom e encerramento normal/crash testados. Godot/regressão geral bloqueados por lock central ocupado; sem integração ou colisões.
- **Próximo passo:** produzir passarela metálica independente, sem repetir trabalhos dos demais chats, mantendo avaliação visual individual. Preservar torre aprovada.

### 2026-11-04 — Passarela metálica aprovada
- **Entregue:** modelo exterior original local por script/Mixar/PBR, `assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb`, 97 malhas e 1.164 triângulos; renders e launcher individual.
- **Aprovação:** usuário respondeu “sim” à aparência e continuação. Aceite restrito ao GLB apresentado, hash `9e29559909958a103a3ceaddaa2b34b155c5f602681db4c9de8cb3045d6244f4`, conferido intacto. Preservar este visual.
- **Verificação:** recurso sem erros/degenerados, quatro texturas decodificadas; apoios/passagem amostrados, renders reimportados e viewer real com giro/zoom/fechar/crash/reabrir verificados. Godot/regressão bloqueados pelo lock central; sem colisões ou integração.
- **Próximo passo:** cabine de energia original e independente, após reconciliação e reserva atômica de namespace; manter avaliação visual individual, sem repetir produções dos outros chats.

### 2026-11-14 — Faixa de textura da coluna da sacada aprovada
- **Entregue:** correção21 UV-only de quatro montantes contínuos, sem alterar geometria, encaixes20, tábuas, vidro ou animação. Modelo `output/coluna-uv-continuo21-workerA/candidate.glb`, SHA `6e794eb7f1aa4d0cf971281f600cabb66eb3dd6bba940395f364bbc76c5dd68d`.
- **Aprovação:** “ficou bom” aceita a correção mostrada na prancha21; modelo/preview exatos vinculados em `coluna-uv-continuo21-viewB/user-approval.json`. Não aceita prédio inteiro/outras variantes nem autoriza integração ou outra produção.
- **Verificação:** recursos/seis imagens/tangentes e16faces UV afins dentro do tile; fonte RED/candidato GREEN, mutações de wrap/geometria rejeitadas, rebuild igual, 752/861/50 checks nativos e launcher real com fechamento próprio normal; hashes conferidos nesta aprovação.
- **Próximo passo:** preservar bytes21 e encerrar refinamento desta faixa; aguardar novo pedido, sem modificar outras áreas.

### 2026-11-22 — Corrimãos da mercearia aceitos
- **Entregue:** prévia 52 dos dois corrimãos da entrada, com tubos redondos, curva contínua, bases nos degraus e acabamento de ferro escurecido.
- **Aprovação:** “pronto”, restrita ao componente apresentado. Recibo em `output/soviet-grocery-store/v31-red-panel/rail-model52/user-approval.json`.
- **Verificação:** prévia validada no Godot; hashes da geometria e da prancha reconferidos no aceite. A regressão geral não passou; não houve integração na campanha.
- **Próximo passo:** preservar a prévia, sem abrir nova revisão.

### 2026-11-23 — Cadeira executiva ergonômica R88 aprovada
- **Entregue:** cadeira articulada R88 com trilhos da cabeceira e armação alinhados ao encosto curvo, costura acompanhando os acolchoados, rodas funcionais no preview e reinício dos mecanismos/controles. Modelo em `assets/3d/mapas/environment_3d/commercial_office_tower/cadeira_executiva_ergonomica_R88.glb`, SHA-256 `992fcfe1c073045a2def66cd37ad077fecd3800788ee46ab37e2a6b3b78cd2fe`.
- **Aprovação:** usuário respondeu “aprovo” à R88 e à prévia interativa apresentada; escopo restrito à cadeira articulada. Recibo `output/commercial-office-tower/revision-88-ergonomic-chair/user-approval.json`.
- **Verificação:** Godot 4.7.2 passou o marcador local dos mecanismos, direção/limites das rodas e reinício. Carga da torre confirmou nove pisos e 180 cadeiras estáticas, sem aceite visual da torre completa. A regressão central falhou com zero suítes e importação bloqueada pela cena principal ausente `res://cenas/expedition_campaign.tscn`.
- **Próximo passo:** preservar a R88 aprovada; aguardar novo pedido antes de integração de gameplay ou outra revisão.

### 2026-11-27 — Beiral da mercearia aprovado na Prévia 99
- **Entregue:** quinas frontais centradas sobre a parede e pequeno degrau suavizado no chanfro.
- **Aprovação:** “pronto”, para o beiral mostrado na Prévia 99. Recibo em `output/soviet-grocery-store/v31-red-panel/quina-cobertura99/user-approval.json`.
- **Verificação:** as duas vistas por baixo foram comparadas no Godot 4.7.2 e a medição do perfil passou. Os hashes da prévia e das capturas foram reconferidos no aceite.
- **Próximo passo:** preservar a Prévia 99 e encerrar este refinamento.

### 2026-11-27 — Aprovação definitiva e limpeza dos rascunhos do beiral
- **Aprovação:** o usuário confirmou a aprovação definitiva da Prévia 99 e autorizou a limpeza dos arquivos descartáveis.
- **Limpeza:** removidas 23 capturas de tentativas descartadas e os atalhos substituídos das Prévias 97 e 98. A Prévia 99, suas dependências, as capturas aprovadas e os relatórios históricos foram preservados.
- **Verificação:** dez hashes da revisão aprovada conferidos ao final da limpeza. Inventário no recibo da Prévia 99.
