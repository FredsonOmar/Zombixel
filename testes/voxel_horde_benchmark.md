# Benchmark gráfico de hordas — TASK-004

Cena isolada com os atores reais da campanha, sem iniciar IA de perseguição, combate, carregamento de mapa ou saves. Os sprites mantêm o relógio de caminhada e os modelos executam a apresentação procedural. Piso físico, câmera ortográfica, luz direcional com sombras, ambiente fixo. A formação em grade e os IDs são determinísticos. A janela usa as configurações do projeto, VSync desligado e sem limite de FPS.

## Executar

Na raiz do worktree:

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn
```

Opções após `--`: `--warmup=60`, `--samples=180`, `--all-visible` (amplia a câmera para enquadrar a horda), `--capture-dir=<diretório existente>`. `--smoke` é somente uma checagem de construção headless, sem métricas gráficas.

O log emite HORDE CONFIG, HORDE SAMPLE por tamanho e HORDE RESULT ao concluir. Tempos são intervalos de parede entre quadros, não tempos exclusivos de GPU. FPS é 1000 dividido pelo tempo médio. Os contadores de renderização incluem toda a cena e os passes do motor, não somente os infectados. Os níveis de LOD incluem margens de segurança fora da tela. Não interpretar tier 0 como contagem exata de personagens visíveis.

## Primeira medição (curta)

Godot 4.7.2, Forward+, Vulkan, AMD Radeon RX 6600, janela 1280x720, viewport lógico 640x360, câmera fixa, 10 quadros de aquecimento e 10 amostras por tamanho. Execução gráfica concluída com código 0.

| Atores | FPS médio | Quadro médio (ms) | P95 (ms) | Draw calls | Primitivas |
|---:|---:|---:|---:|---:|---:|
| 50 | 12,44 | 80,415 | 111,264 | 1098 | 455600 |
| 100 | 3,83 | 260,852 | 295,758 | 1218,1 | 911264 |
| 200 | 1,79 | 558,394 | 607,882 | 1553,2 | 1808226 |
| 500 | 0,74 | 1343,078 | 1488,595 | 1820 | 3090532,8 |

Capturas PNG e log local em `.godot/horde_benchmark/` (não versionados). O teste headless também emitiu quatro amostras, mas excedeu o timeout do executor na finalização; não foi considerado aprovado.

Esses números são uma linha de base preliminar, não representam FPS da campanha nem isolam custo de CPU/GPU. O benchmark não integra a suíte automática de gameplay.

## Diagnóstico por subsistema

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --diagnose --count=100 --warmup=20 --samples=30
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --profile-poses --count=100 --warmup=20 --samples=30
```

Diagnóstico reutiliza a mesma formação e os mesmos atores; congela somente a pose e o relógio do sprite, alterna sombras da luz e oculta somente os modelos em animation_only. Contadores de Performance são auxiliares e podem permanecer defasados após mudanças de modo; não são utilizados para calcular FPS. Capturas incluem o modo no nome para não sobrescrever outras configurações.

Medição de 100 infectados, Ryzen 7 5700X3D, Radeon RX 6600, Forward+, 20 quadros de aquecimento e 30 amostras por modo:

| Modo | Quadro médio (ms) | FPS | Draw calls | Ticks físicos nas 30 amostras |
|---|---:|---:|---:|---:|
| animated_shadows | 274,924 | 3,64 | 1218 | 240 |
| frozen_shadows | 3,843 | 260,25 | 1220 | 7 |
| animated_no_shadows | 266,067 | 3,76 | 549 | 240 |
| frozen_no_shadows | 2,876 | 347,77 | 549 | 5 |
| animation_only | 278,733 | 3,59 | 1 | 240 |

O custo se mantém sem desenhar os infectados; sombras não explicam a maior parte do gargalo nessa carga. O motor atingiu oito ticks físicos por quadro nos modos animados, agravando a queda de FPS. A comparação de FPS não é uma medição isolada de tempo de GPU nem uma soma aditiva dos custos.

O modo profile-poses chama explicitamente as três etapas uma vez por ator por amostra, dentro de physics_frame. Usa fase sintética e yaw fixo, não inclui todo o caminho de _physics_process. Resultado de 30 amostras após 20 ticks de aquecimento:

| Etapa | Tempo médio por 100 atores (ms) |
|---|---:|
| Antecipação do terreno | 3,051 |
| Pose procedural | 13,186 |
| Contato/IK | 12,183 |
| Total | 28,420 |

Máximo observado: 36,204 ms. Ambas as execuções gráficas encerraram com código 0 e marcador HORDE RESULT. Outros processos Godot estavam abertos na máquina; as medições são indicativas, não um teste com recursos exclusivos. Priorizar redução do custo de pose e IK, preservando o comportamento e medindo novamente nas mesmas condições.

## Reutilização exata da consulta central

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --profile-probes --count=100 --warmup=20 --samples=30
```

Comparação sequencial dentro do mesmo processo, com os mesmos 100 atores e parâmetros de raycast reutilizáveis em ambos os modos:

| Cache central | Consultas físicas | Antecipação (ms) | Pose (ms) | Contato (ms) | Total (ms) |
|---|---:|---:|---:|---:|---:|
| Desativado | 15000 | 2,272 | 8,536 | 7,835 | 18,643 |
| Ativado | 12000 | 1,897 | 8,165 | 6,940 | 17,003 |

Economia determinística de 20% das consultas nesta carga de réplicas caminhando; redução observada de 8,8% no tempo das etapas. O teste é sequencial, sujeito a variação temporal. Não representa ganho confirmado de FPS. A execução gráfica completa com 100 atores, 20 quadros de aquecimento e 30 amostras, registrou 3,28 FPS (305,303 ms), ante 3,64 FPS na rodada anterior; não houve melhoria de FPS confirmada. A máquina não estava dedicada exclusivamente ao benchmark. Testes específicos: 660/660 infectados e 11/11 movimento secundário do sobrevivente. A regressão geral permanece pendente.

## Simplificação de cálculos da pose

Redução de escritas redundantes nas rotações, reutilização dos ângulos das pernas e referências às malhas, cálculo de impacto somente quando direcional, exclusão da varredura de folga corporal quando não há descida solicitada. A projeção mínima da mão usa AABB.get_support para selecionar um único canto extremo, mantendo a geometria de contato.

Testes de equivalência: 2048 caixas transformadas e orientações arbitrárias, erro máximo observado de 0 m na comparação com a enumeração de oito cantos. Microbenchmark de 32768 projeções equivalentes: 39,115 ms por enumeração e 28,343 ms pelo método nativo (27,5% de redução observada). 662/662 verificações dos infectados passaram.

Perfil gráfico das etapas, 100 atores, 20 ticks de aquecimento e 60 amostras: antes 14,508 ms; primeira versão 15,992 ms; versão final com get_support 22,856 ms. O custo de antecipação (não alterado nesta etapa) também variou de 1,527 para 2,967 ms, indicando condições diferentes entre rodadas. Não há redução confirmada no tempo total ou no FPS. Próximo passo: orçamento de atualização por importância visual para evitar a espiral de ticks físicos acumulados, com prioridade para combate e contato próximo.

## Orçamento adaptativo das poses

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --compare-budget --count=100 --warmup=20 --samples=30
```

Ranking local ao viewport a cada seis ticks. Os 12 atores mais próximos do centro projetado mantêm 60 Hz; os demais no tier 0 usam intervalos de 1 a 6 ticks, distribuídos por slots. Ataques visíveis, hurt, pivôs e transições de queda/recuperação ignoram a limitação. Mudanças de estado e promoção forçam avaliação. Limite de seis ticks evita espera indefinida mesmo com alterações de ranking. A meta de 20 avaliações adicionais por tick é aproximada: o teto de intervalo e exceções de prioridade permitem excedê-la. O orçamento afeta somente a apresentação; geometria, sombras, colisões e temporizadores de gameplay não mudam. Entre avaliações, a pose é mantida (sem interpolação visual adicional).

Comparação sequencial no mesmo processo, com 100 atores, sombras ativas, 20 quadros de aquecimento, 30 quadros medidos:

| Orçamento | FPS | Quadro médio (ms) | P95 (ms) | Draw calls | Ticks físicos | Avaliações de pose |
|---|---:|---:|---:|---:|---:|---:|
| Desativado | 3,66 | 273,241 | 321,433 | 1217,9 | 240 | 24000 |
| Ativado | 68,86 | 14,523 | 22,229 | 1217,5 | 26 | 769 |

12 atores a 60 Hz, 88 a 12 Hz. Normalizando pelo número de ticks: 100 versus 29,58 avaliações/tick. Ambos os modos mantiveram 911264 primitivas por quadro em média. Teste adicional de 200 atores com orçamento ativo: 7,45 FPS, 134,239 ms por quadro, P95 153,838 ms, 232 ticks em 30 quadros; 12 atores a 60 Hz e 188 a 10 Hz. Ainda não escala a hordas muito grandes. Não é resultado da campanha, nem garantia de FPS sustentado. A avaliação visual da cadência reduzida e regressão geral permanecem pendentes.

Teste automatizado com 80 atores em callbacks reais de física: 1740/4800 avaliações em 60 ticks; 12 protegidos, 68 a 15 Hz; maior tempo acumulado antes de avaliação de 0,05 s. Ataque e queda imediatos e restauração da frequência após redução da horda verificados. 667/667 verificações dos infectados passaram.

## Hordas densas e interpolação seletiva

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --compare-dense --count=200 --warmup=20 --samples=30
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --count=500 --warmup=10 --samples=20
```

A partir de 120 atores no tier 0, os 12 centrais mantêm o caminho integral; os demais podem usar intervalos até 12 ticks. Na categoria densa, antevisão do terreno, tecido e detalhes faciais são reduzidos, mas a resolução de contato continua nas avaliações de pose. Até 24 atores adicionais recebem prioridade para interpolação da cabeça e dos ombros (exceto Crawler); pés e braços de apoio não são interpolados. A interpolação usa o estado avaliado anterior para alimentar o solver, sem realimentar a pose exibida. Mudanças de estado e combate interrompem a interpolação. As demais articulações podem parecer entrecortadas, especialmente a 5–6 Hz.

A interpolação ampla de cinco articulações em todos os atores secundários teve custo excessivo (7,18 FPS versus 20,37 FPS sem interpolação na mesma rodada de 200 atores); foi substituída pela versão seletiva. Na rodada final de 200 atores, 30 amostras por modo, sombras ativas:

| Modo | FPS | Quadro médio (ms) | P95 (ms) | Poses/tick | Interpolações |
|---|---:|---:|---:|---:|---:|
| Orçamento anterior | 9,97 | 100,291 | 197,125 | 43,34 | 0 |
| Denso sem suavização | 59,33 | 16,855 | 19,920 | 30,80 | 0 |
| Denso seletivo | 75,45 | 13,253 | 17,780 | 30,83 | 390 |

Não atribuir a diferença de FPS entre os dois modos densos à interpolação: a carga da máquina variou entre fases. O ganho observado é preliminar; a frequência de pose integral caiu de 10 para 6 Hz nos atores secundários. Ambos mantiveram cerca de 1553 draw calls e 1,81 milhão de primitivas por quadro.

500 atores: 3,01 FPS, 332,515 ms/quadro, P95 373,960 ms, 160 ticks físicos, 14892 avaliações de pose e 2492 interpolações. Tiers 400/95/5. Ainda insuficiente para essa carga, inclusive por causa dos atores nos guard bands e do custo de atualização por rig. Prioridade seguinte: separar o orçamento de poses da área de guarda de sombras e implementar representação de multidões de menor custo.

Testes: 674/674 verificações dos infectados, incluindo equivalência no ponto intermediário, término, recuperação do estado avaliado, cancelamento e callbacks com 120 atores. Nessa carga houve 800 interpolações de atores em pé e nenhuma de Crawler em 60 ticks; 24 vagas de prioridade, 108 atores densos. A inspeção visual em movimento e a regressão geral continuam pendentes.


## Representação compacta de multidões

Comparação realizada no mesmo processo em Forward+, RX 6600, viewport 640x360, janela 1280x720, 20 quadros de aquecimento, 30 amostras por configuração e sombras ativas:

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --compare-crowd --count=500 --warmup=20 --samples=30
```

| Modo | FPS | Quadro médio (ms) | P95 (ms) | Draw calls | Primitivas/quadro | Poses completas/tick |
|---|---:|---:|---:|---:|---:|---:|
| Sem representação compacta | 3,51 | 284,852 | 329,164 | 1819,67 | 3090515 | 93,08 |
| Com representação compacta | 7,42 | 134,851 | 182,366 | 1550,97 | 601774 | 15,00 |

452 dos 500 atores utilizaram a representação compacta (malha 3D de superfície única, oito fases de locomoção e uma pose parada, compartilhada por tipo e variante); os outros 48 mantiveram o rig articulado. O teste observou redução de 80,5% de primitivas e 83,9% de avaliações completas por tick. As malhas compactas não usam IK do terreno: são alinhadas a um plano local e podem perder precisão em rampas. Não equivalem visualmente à geometria completa. A meta de 60 FPS ainda não foi atingida. A troca instantânea de malha e a simplificação podem ser perceptíveis; captura de tela salva pelo benchmark, inspeção visual não concluída.

Foram adicionados testes de compartilhamento de malha, limite de triângulos, alinhamento plano, integridade das camadas de colisão, restauração do rig em ataques e quedas, priorização de 48 rigs e ausência de avaliações completas/raios na representação compacta. O teste sintético de ranking reutiliza apenas entradas secundárias; não substitui o benchmark com 500 atores reais. Esses novos testes ainda não foram executados, pois o acesso por arquivos MCP foi restabelecido, mas os comandos do terminal continuam expirando. Commit e regressão geral também pendentes.


## Experimento MultiMesh (não ativado na campanha)

O protótipo em `testes/voxel_crowd_batch.gd` agrupa exclusivamente proxies que compartilham a mesma malha de pose/variante; grupos de uma unidade mantêm o MeshInstance3D original. O MultiMesh conserva transformações globais, camadas, sombras e limites de visibilidade calculados pelo AABB combinado. O sincronizador é executado por quadro de apresentação, em vez de cada tick físico. Ao perder membros ou liberar o grupo, restaura a visibilidade dos proxies ainda ativos. Não modifica colisões, lógica de combate ou a cena da campanha.

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn -- --compare-batches --count=500 --warmup=20 --samples=30
```

O modo compara proxies individuais e agrupados no mesmo processo, registra atores agrupados, lotes MultiMesh, proxies unitários e custo médio do sincronizador, além dos contadores gráficos existentes. Verifica a contabilidade dos proxies. O agrupamento por malha exata pode gerar muitos lotes pequenos; AABB combinado também pode reduzir a eficiência de culling. Não há ganho de FPS confirmado. Terminal ainda indisponível (TIMEOUT inclusive em Write-Output), portanto compilação, testes, comparação gráfica e commit seguem pendentes. Não habilitar na campanha até validar os resultados.


### Revisão do sincronizador MultiMesh

O agrupamento agora exige também igualdade de camadas e modo de sombra; material override/overlay mantém a representação individual. Transformações idênticas não são reenviadas ao renderizador, e os limites combinados são recalculados apenas quando posição, capacidade ou população mudam. O crescimento do buffer invalida o cache para evitar instâncias sem transformação. A liberação desativa o processamento para impedir recriação antes da remoção do nó. O benchmark registra escritas e reaproveitamentos de transformações.

Novo teste isolado (13 verificações planejadas): compatibilidade de malhas e materiais, visibilidade exclusiva, transformação sob pais diferentes, AABB, sombras/camadas, reaproveitamento estático, movimento individual, crescimento de capacidade, promoção de rig, migração de fase, remoção de ator, reutilização de lote e liberação.

```powershell
& $env:GODOT_BIN --headless --path . --quit-after 600 --script res://testes/voxel_crowd_batch_checks.gd
```

Exigir a linha CROWD BATCH RESULT com failed vazio e ausência de erros de script antes de executar a comparação gráfica. Se o renderer dummy não fornecer leitura das transformações, repetir em Forward+ com janela. Nenhum teste ou ganho de desempenho desta revisão foi confirmado: o terminal MCP continua expirando. O protótipo permanece exclusivo do benchmark.


### Validação consolidada

O script PowerShell `testes/validate_crowd.ps1` reúne o diff check, as verificações dos infectados, as 13 verificações MultiMesh com renderer Forward+ e a comparação gráfica com 500 atores (30 quadros de aquecimento, 120 amostras por configuração por padrão). Exige marcador JSON de conclusão, código de saída zero e ausência de erros; verifica a contabilidade dos proxies e calcula a relação de FPS e redução de draw calls. Cada execução tem seu próprio diretório de logs, capturas e result.json sob .godot/horde_validation. O timeout encerra somente o processo Godot iniciado pelo script. Não faz commit, merge ou alterações em saves.

```powershell
& "C:\CommandDeck\work\zombixel-multi-ia\personagem-animacao\testes\validate_crowd.ps1"
```

Para rodar apenas os testes, adicionar `-TestsOnly`. O script foi gravado, mas não executado: o terminal remoto ainda retorna TIMEOUT mesmo para Write-Output. Não interpretar a existência do script como aprovação das verificações ou validação de desempenho.


### Validação retomada — 2026-12-07

Terminal recuperado. Corrigidos dois problemas do validador PowerShell: pipeline de revisão Git com Select-Object -First (status de saída incorreto) e perda do handle nativo antes da leitura do ExitCode. Execução consolidada com -Count 500 -Warmup 20 -Samples 30 -TimeoutSeconds 90 concluída com código 0: 703/703 testes de infectados, 13/13 testes MultiMesh no Forward+ e benchmark A/B real RX 6600.

| Modo | FPS | Média ms | P95 ms | Draw calls | Primitivas |
|---|---:|---:|---:|---:|---:|
| Proxies individuais | 23,74 | 42,118 | 133,241 | 1550,10 | 601526 |
| MultiMesh por malha exata | 8,12 | 123,126 | 189,917 | 1503,40 | 646180 |

452 proxies em ambos os modos. MultiMesh agrupou 308 em 123 lotes; 144 permaneceram individuais. Sincronização média de 5,507 ms, 7798 escritas e 2052 reaproveitamentos em 32 sincronizações. Draw calls caíram 3,01%, mas primitivas cresceram 7,42% (possível efeito do culling agregado) e o FPS caiu nesta amostra. A diferença de carga entre as fases e o P95 elevado exigem repetição e contrabalanceamento para estimar o efeito causal. Não habilitar MultiMesh na campanha. Próxima investigação: reduzir cardinalidade de lotes sem sacrificar diversidade visual, melhorar granularidade espacial e comparar com ordem invertida. Capturas e logs reais em .godot/horde_validation/20261207-160539-764; inspeção visual e regressão geral ainda pendentes.


### Comparações contrabalanceadas ABBA

RX 6600, Forward+, 500 atores, 30 quadros de aquecimento e 60 amostras por fase. Dois processos separados; não comparar os valores absolutos entre processos como efeito causal. A ordem ABBA reduz, mas não elimina, o efeito de aquecimento e carga externa.

| Experimento | A1 individual FPS | B1 FPS | B2 FPS | A2 individual FPS |
|---|---:|---:|---:|---:|
| MultiMesh global por malha exata | 19,26 | 13,89 | 25,61 | 77,83 |
| MultiMesh espacial, célula 8 m, mínimo 3 | 54,21 | 39,36 | 29,59 | 71,51 |

Global: 121–131 lotes, 308–315 atores agrupados, 3,54–4,69 ms de sincronização; aproximadamente 1503 draws e 646 mil primitivas, contra 1552 draws e 602 mil primitivas individuais. Espacial: nenhum lote elegível nesta distribuição, todos os 452 proxies permanecem individuais, sincronização desperdiça 2,61–2,77 ms. A versão espacial evita agrupamento de atores distantes e restaura todos os membros abaixo do limite; as 15 verificações do MultiMesh passaram no Forward+. Não ativar nenhuma variante na campanha. A cardinalidade das combinações de pose/variante é o obstáculo central do agrupamento por malha exata nesta população. Investigar animação por shader com dados por instância ou reduzir custo dos proxies individuais; não reduzir diversidade sem comparação visual.

Reprodução: `--compare-batches-balanced --count=500 --warmup=30 --samples=60` e `--compare-spatial-batches --count=500 --warmup=30 --samples=60`. Logs .godot/horde_benchmark/balanced_500.log e spatial_500.log. O pico de 77,83 FPS não comprova 60 FPS sustentados: P95 da fase foi 20,34 ms; as demais fases variaram consideravelmente. Regressão geral e inspeção visual pendentes.


### VAT experimental — animação por textura de vértices

O modo --compare-vat usa nove poses existentes por variante, preserva cores e correspondência de cantos dos triângulos, grava posição e normal em textura RGBAF e usa VERTEX_ID/INSTANCE_CUSTOM no shader espacial. Agrupa por variante, independentemente da fase de caminhada. AABB conservador abrange todas as poses. A CPU ainda troca as malhas dos proxies originais e sincroniza dados de fase e transformação; não é uma migração integral da animação para GPU. Referências: https://docs.godotengine.org/en/stable/tutorials/performance/using_multimesh.html e https://docs.godotengine.org/en/stable/classes/class_multimesh.html.

Forward+, RX 6600, 500 atores, 30 aquecimento + 60 amostras/fase, ABBA:

| Modo | FPS | Draw calls | Primitivas | P95 ms |
|---|---:|---:|---:|---:|
| Individual A1 | 37,17 | 1550,47 | 601738 | 103,46 |
| VAT B1 | 36,31 | 1148 | 668896 | 38,57 |
| VAT B2 | 15,31 | 1148 | 668896 | 124,93 |
| Individual A2 | 60,52 | 1552,20 | 601627 | 38,87 |

Todos os 452 proxies agrupados em 48 lotes, nenhuma variante rejeitada. Cerca de 26% menos draw calls, 11% mais primitivas, sincronização média 4,25–5,15 ms. FPS não melhorou consistentemente; não ativar na campanha. Comparação visual estática das capturas reais confirmou silhuetas, paletas e poses plausíveis, sem comprovar equivalência pixel a pixel (fases diferentes) nem qualidade em movimento. 707/707 testes dos infectados e 15/15 MultiMesh aprovados; quatro novos testes comparam todos os cantos e normais das nove poses para cada tipo. Logs e imagens em .godot/horde_benchmark/vat_500.log e horde_500_animated_vat_shadows.png / horde_500_animated_shadows.png (última fase de cada modo). Próximo passo: eliminar troca de malha nos proxies gerenciados pelo VAT, reduzir chamadas de atualização por instância via buffer e subdividir espacialmente os lotes apenas quando vantajoso. Regressão geral pendente.


### VAT V2 — buffers agrupados e supressão de troca de malha

O gerenciador experimental assume a pose somente quando o proxy está efetivamente agrupado; o rig mantém fase e alinhamento ao solo, mas evita trocar a malha oculta. Ao sair do lote, restaura a malha da fase corrente. Ao voltar ao rig completo, cancela a propriedade externa. O padrão da campanha permanece inalterado. O buffer usa 16 floats por instância (transformação 3D row-major e 4 floats de dados customizados), enviado apenas quando há alterações. Layout conforme https://docs.godotengine.org/en/latest/classes/class_renderingserver.html#class-renderingserver-method-multimesh-set-buffer.

Forward+, RX 6600, 500 atores, 30 quadros de aquecimento e 60 amostras por fase (ABBA):

| Modo | FPS | P95 ms | Trocas de malha | Mudanças de pose | Uploads de buffer |
|---|---:|---:|---:|---:|---:|
| VAT V1 A1 | 36,83 | 55,117 | 8574 | 8574 | 0 |
| VAT V2 B1 | 50,69 | 30,621 | 0 | 6419 | 2660 |
| VAT V2 B2 | 59,83 | 21,271 | 0 | 5309 | 2479 |
| VAT V1 A2 | 44,96 | 34,461 | 7310 | 7310 | 0 |

Tempo médio combinado de quadro: V1 24,695 ms, V2 18,221 ms (redução de 26,2%; throughput equivalente 40,49 para 54,88 FPS, +35,5%). Os 452 proxies permaneceram agrupados em 48 lotes, 1148 draw calls e 668896 primitivas em todas as fases. Custo de sincronização permanece em aproximadamente 4 ms; o ganho observado inclui supressão de troca de malha e envio agrupado, não é isolável por mecanismo neste teste. Captura real conferida estaticamente: silhuetas e paletas preservadas, sem comprovação de qualidade em movimento. 715/715 verificações dos infectados e 17/17 MultiMesh aprovadas. Reprodução: --compare-vat-bulk --count=500 --warmup=30 --samples=60. Log vat_bulk_500.log e captura horde_500_animated_vat_bulk_shadows.png em .godot/horde_benchmark. Ainda não comprova 60 FPS sustentados nem ganho sobre proxies individuais; falta comparação direta, culling espacial adequado, regressão geral e inspeção em movimento. Não ativar VAT na campanha.


### VAT espacial e caminho compacto individual

Comparação direta ABC CBA de 500 atores, 30 quadros de aquecimento e 60 amostras por fase, RX 6600 / Forward+:

| Modo | FPS primeira fase | FPS segunda fase | Primitivas/quadro | Lotes |
|---|---:|---:|---:|---:|
| Individual | 63,74 | 87,84 | ~601769 | 0 |
| VAT V2 global | 27,03 | 37,07 | 668896 | 48 |
| VAT V2 espacial 12 m | 23,09 | 24,39 | 625888 | 105 |

Espacial agrupa 268/452 proxies, deixa 184 individuais e aumenta o custo de sincronização para 5,93–6,20 ms. Apesar de reduzir primitivas em relação ao VAT global, perde a economia de chamadas e de trocas de malha; não é recomendado para essa distribuição. VAT permanece experimental. Log vat_spatial_500.log em .godot/horde_benchmark.

O caminho compacto individual passa a reutilizar a classificação de câmera já calculada no ranking a cada seis ticks, exclusivamente durante locomoção compacta. Amostras expiradas ou de outra câmera exigem projeção atual. Rigs completos e combate mantêm cálculo imediato. Limpa também a direção de impacto anterior após retornar à locomoção normal. Não altera mesh, material, sombra ou colisão.

| Experimento ABBA | A1 sem cache FPS | B1 cache FPS | B2 cache FPS | A2 sem cache FPS |
|---|---:|---:|---:|---:|
| 30 aquecimento / 60 amostras | 31,84 | 124,87 | 89,15 | 29,19 |
| 60 aquecimento / 120 amostras | 10,17 | 102,24 | 117,00 | 113,21 |

Reutilizações de projeção: 31188 e 59212 nas duas execuções; 452 proxies e tiers 400/95/5 preservados. Na repetição longa, P95 das fases com cache 16,453 e 15,042 ms; sem cache 200,470 e 15,871 ms. A segunda rodada sem cache chegou a 113 FPS, evidenciando variação externa substancial; não atribuir a diferença bruta de FPS ao cache nem extrapolar para a campanha. A redução de consultas é confirmada pelos contadores, sem ganho percentual causal confiável. Cenário isolado sem IA nem movimento de deslocamento. Testes 719/719 infectados e 17/17 MultiMesh aprovados, incluindo expiração, identidade da câmera e limpeza de impacto. Reprodução --compare-proxy-camera --count=500 --warmup=60 --samples=120. Logs proxy_camera_500.log e proxy_camera_500_repeat.log. Regressão geral e validação de movimento na campanha pendentes.


### Horda em movimento — cenário de estresse dinâmico

Novo cenário isolado `testes/voxel_horde_motion.tscn` reutiliza o palco e os atores reais do benchmark. Um controlador determinístico move 500 raízes sobre um collider inclinado de 12% (~6,84 graus), varia direção, posição e zoom da câmera e intercala ataques, knockdown e flash de dano. A IA, navegação, resolução de colisões entre atores e campanha continuam desabilitadas; o controlador escreve as posições diretamente. Não equivale a um teste de campanha ou a uma prova de contato anatômico com o solo.

Forward+, RX 6600, 30 ticks de aquecimento + 240 ticks medidos. Auditoria da representação a cada tick concluído:
- 136753 verificações repetidas de invariantes, zero falhas, em duas execuções auditadas.
- 157 promoções para rig completo, 156 retornos ao compacto, 74 promoções em estados urgentes; 1749 verificações de estados urgentes.
- 442–448 proxies ativos; deslocamento acumulado 1648,139 m.
- Erro da raiz em relação à equação da rampa abaixo de 0,000001 m (posição imposta pelo controlador, não prova de IK).
- 4,14 FPS na execução inicial; 4,31 FPS na revisão auditada (P95 325,171 ms, 30 quadros medidos); 4,13 FPS sem auditoria (P95 325,586 ms). O controlador custa ~7,1–7,4 ms/tick e a auditoria ~1,55 ms/tick. A remoção da auditoria não resolveu o gargalo. A carga externa varia; não atribuir a diferença de FPS entre execuções à auditoria.
- Captura real inspecionada estaticamente: orientações variadas, poses compactas e completas coexistem. A distribuição artificial permite interpenetração entre atores, e a representação compacta não resolve IK em rampas. A suavidade temporal não foi validada.

Reprodução:
```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_motion.tscn -- --count=500 --warmup=30 --samples=240
```
Adicionar --motion-no-audit para medir sem as verificações de invariantes; os campos não medidos são omitidos. Logs motion_500.log, motion_500_audit.log, motion_500_no_audit.log e captura horde_500_motion.png em .godot/horde_benchmark. Não alterar a campanha com base no FPS estático. Próxima etapa: isolar custo de propagação de transformações das hierarquias ocultas, atualização de orientação/pose e renderização quando as raízes mudam; otimizar e repetir a carga dinâmica. Regressão geral pendente. Nenhum código da campanha alterado nesta etapa.


### Isolamento da hierarquia oculta durante deslocamento

O corpo articulado oculto passa a usar top_level durante a representação compacta, mantendo a transformação local original em cache. A árvore permanece anexada para preservar propriedade, recursos e ciclo de vida; apenas deixa de herdar transformações globais da raiz em movimento. Ao promover o ator, restaura a transformação local e a orientação do proxy antes de tornar o corpo visível. Sem alteração de colisões ou IA. Quando não há direção de movimento, o yaw é obtido do proxy ativo, não do corpo estacionado.

Comparação ABBA em quatro processos separados, RX 6600 / Forward+, 500 atores, 30 ticks de aquecimento + 240 ticks de amostra, auditoria habilitada:

| Modo | FPS | Média ms/quadro | P95 ms | Controlador ms/tick |
|---|---:|---:|---:|---:|
| Hierarquia anexada A1 | 3,71 | 269,582 | 362,220 | 7,649 |
| Hierarquia isolada B1 | 6,27 | 159,388 | 210,186 | 2,164 |
| Hierarquia isolada B2 | 7,86 | 127,231 | 175,050 | 1,884 |
| Hierarquia anexada A2 | 4,70 | 212,739 | 299,159 | 5,972 |

Média das duas fases por modo: controlador 6,810 para 2,024 ms/tick (-70,3%); FPS aritmético 4,21 para 7,07 (+68,1%). Resultados sujeitos à carga externa e aos poucos quadros renderizados por fase (30–34), não comprovação de ganho causal exato. Em cada execução, 136753 verificações repetidas sem falhas, 157 promoções, 156 demissões, 74 promoções urgentes. Testes direcionados: 727/727 infectados (oito novos testes de isolamento e restauração para os quatro tipos) e 17/17 MultiMesh. Reproduzir cenário motion com --motion-no-park para o controle; padrão usa isolamento. Logs motion_attached_*.log e motion_park_*.log em .godot/horde_benchmark. Ainda longe de 60 FPS em deslocamento; falta perfil do custo das poses completas e renderização dinâmica. Regressão geral e inspeção visual específica pós-alteração pendentes; não confundir este teste com a campanha real.


### Perfil dinâmico e orçamento de orientação

Diagnóstico opcional --motion-profile mede tempo dos callbacks de proxy e rig completo, inclusive ranking, com relógio de microssegundos. Com 500 atores e 270 ticks comandados, sombras ligadas: proxy 8,589 ms/tick, rig completo 6,718 ms/tick, controlador 2,358 ms/tick, auditoria 1,482 ms/tick, 6,15 FPS. Sem sombras: proxy 7,534, completo 6,195, controlador 2,024, auditoria 1,308 ms/tick, 6,66 FPS. O perfil inclui aquecimento e callbacks adicionais na última janela de renderização; não é decomposição exclusiva do tempo de GPU. A diferença de sombras isoladamente não explica o gargalo. Logs motion_profile_shadow.log e motion_profile_no_shadow.log.

O caminho compacto preserva as trocas de fase e acompanha os estados a cada tick, mas acumula delta para pequenas mudanças de orientação (erro <0,25 rad) com intervalo de 1/30 s. Curvas acentuadas e mudança de estado ignoram o limite. Rig completo mantém comportamento anterior. Cache de nome do estado e número de quadros invalida ao mudar clip ou recurso SpriteFrames (assume recursos de animação estáticos durante jogo). O controle --motion-no-heading-budget mantém a mesma versão do cache, isolando o orçamento de orientação.

ABBA, 500 atores, Forward+, 30+240 ticks, sombras e auditoria ligadas:

| Modo | FPS | Proxy ms/tick | P95 ms | Orientações coalescidas |
|---|---:|---:|---:|---:|
| Sem limite A1 | 5,67 | 8,043 | 240,544 | 0 |
| Limite B1 | 7,43 | 6,879 | 187,538 | 58701 |
| Limite B2 | 10,43 | 6,271 | 164,616 | 59145 |
| Sem limite A2 | 8,67 | 6,779 | 193,589 | 0 |

Médias aritméticas: 7,17 -> 8,93 FPS (+24,6% observado), custo proxy 7,411 -> 6,575 ms/tick (-11,3% observado). 136753 invariantes sem falhas por execução, 157 promoções e 156 retornos, 74 promoções urgentes em cada. Variação de carga e 31–44 quadros por fase limitam a inferência de ganho causal. 739/739 testes infectados e 17/17 MultiMesh aprovados; 12 novos testes garantem manutenção de fase, integração temporal e curvas acentuadas. Logs motion_heading_full_*.log e motion_heading_budget_*.log. A orientação compacta é agora amostrada a 30 Hz em curvas pequenas, podendo ser perceptível; qualidade temporal e regressão geral ainda pendentes. Próximo passo: reduzir custo do rig completo e da sincronização de transformações, além de avaliar VAT dinâmico.


### VAT V2 em deslocamento — comparação dinâmica

O cenário motion aceita --motion-vat para usar o gerenciador experimental com buffers agrupados, mantendo o controlador de movimento, terreno, combate e câmera idênticos. A auditoria física permite propriedade externa do proxy; após cada quadro renderizado verifica propriedade exclusiva, ausência de duplicatas na lista suprimida, visibilidade dos rigs completos e contabilidade das instâncias dos MultiMesh. Sincronização e uploads medidos após aquecimento. Não valida pixel a pixel nem cada slot de GPU individualmente.

ABBA em quatro processos separados, 500 atores, 30+240 ticks, Forward+ RX 6600, sombras ligadas, perfil habilitado, auditoria desabilitada para igualar custos:

| Modo | FPS | Draw calls | Primitivas | Trocas de malha (inclui aquecimento) | P95 ms |
|---|---:|---:|---:|---:|---:|
| Individual A1 | 10,47 | 1564,42 | 650921 | 19514 | 156,632 |
| VAT B1 | 11,28 | 1178,24 | 713459 | 603 | 135,962 |
| VAT B2 | 11,61 | 1177,13 | 712612 | 603 | 131,979 |
| Individual A2 | 8,95 | 1581,10 | 655825 | 18236 | 175,783 |

Média aritmética de FPS 9,71 -> 11,45 (+17,9% observado); draw calls -25,1%, trocas de malha -96,8%, primitivas +9,1%. Cerca de 445 atores agrupados em 48 lotes, sincronização de 5,11–5,21 ms/quadro. A diferença de carga, poucos quadros de apresentação e ausência de IA impedem atribuição causal exata ou extrapolação à campanha. Uma execução auditada final alcançou 13,22 FPS (53 quadros medidos), 190673 verificações repetidas sem falhas, 57 auditorias pós-renderização, 157 promoções, 156 retornos, 74 promoções urgentes. 739/739 infectados e 17/17 MultiMesh aprovados. Captura estática real conferida; sem prova de suavidade temporal. Cenário ainda permite interpenetração por movimento imposto. Logs motion_compare_*.log e motion_vat_audit_final.log, captura horde_500_motion_vat.png em .godot/horde_benchmark.

Reprodução: `res://testes/voxel_horde_motion.tscn -- --count=500 --warmup=30 --samples=240 --motion-vat --motion-profile`. Remover --motion-vat para controle individual; adicionar --motion-no-audit para medição de desempenho sem auditoria. VAT segue experimental e nenhuma alteração de produção foi realizada nesta etapa. Próximo passo: reduzir custo dos rigs completos e dos ~5 ms de sincronização por quadro, comparar com carga de movimento maior e validar regressão geral/qualidade temporal antes de qualquer integração.


### VAT V3 experimental — cache de variantes, buffer persistente e AABB conservador

Modo --motion-vat-fast mantém o mapeamento de recursos de pose para variante, atualiza apenas slots modificados no buffer persistente e evita reatribuir propriedade externa já estabelecida. AABB de cada lote recebe margem de 0,35 m e só é reescrito quando deixa de conter a geometria corrente. Limites podem ficar maiores que o mínimo após uma redução da população; a margem pode custar culling. O cache assume recursos de pose compartilhados e imutáveis, como no catálogo atual. A opção antiga permanece para controle. Sem alteração de código de produção.

ABBA, quatro processos separados, RX 6600, Forward+, 500 atores, 30+240 ticks, sombras e perfil ativos, auditoria desligada igualmente:

| Modo | FPS | Sincronização ms/quadro | Escritas AABB (inclui aquecimento) | Quadros medidos | P95 ms |
|---|---:|---:|---:|---:|---:|
| VAT V2 A1 | 17,67 | 4,987 | 3744 | 74 | 103,975 |
| VAT V3 B1 | 21,02 | 3,496 | 322 | 83 | 95,430 |
| VAT V3 B2 | 8,33 | 4,574 | 308 | 37 | 193,756 |
| VAT V2 A2 | 11,31 | 5,449 | 2544 | 49 | 147,166 |

Média aritmética de sincronização: 5,218 -> 4,035 ms/quadro (-22,7% observado); escritas de AABB totais 6288 -> 630 nas duas execuções por modo (incluindo aquecimento, números de quadros diferentes). FPS médio aritmético 14,49 -> 14,68, diferença inconclusiva diante da variação externa substancial. 48 lotes e cerca de 445 atores agrupados mantidos; primitivas semelhantes. A versão V3 continua experimental.

Execução auditada final: 174596 verificações repetidas sem falhas, 40 auditorias de quadro, 157 promoções, 156 retornos, 74 promoções urgentes, 7,90 FPS, sincronização 4,658 ms/quadro. Captura estática real inspecionada; sem comprovação da suavidade em movimento. Testes direcionados 739/739 infectados e 25/25 MultiMesh, incluindo oito novos testes com leitura das transformações e fases no renderer, cache, AABB, realocação, compactação e restauração. Logs motion_sync_normal_*.log, motion_sync_fast_*.log e motion_sync_fast_audit.log, captura horde_500_motion_vat_fast.png em .godot/horde_benchmark. Reproduzir cenário motion com --motion-vat-fast --motion-profile; controle --motion-vat. Próximo passo: medir e reduzir o custo das poses completas e evitar depender de FPS de rodadas curtas; regressão geral e validação em campanha pendentes.


### Rig completo — cache exato dos limites locais e perfil por etapa

Os AABBs locais das malhas imutáveis são armazenados ao construir o rig e atualizados em cada troca de LOD geométrico. O cálculo de altura mínima continua usando a transformação global atual de cada parte, incluindo articulações animadas; não há cache de posição mundial, aproximação de IK ou redução de geometria. A rejeição antecipada durante apoio de recuperação mantém a mesma ordem e limiar. --motion-no-clearance-cache restaura consultas diretas à malha para controle. Perfil opcional separa preparação (incluindo callbacks sem pose, ranking e previsão de terreno), aplicação da pose e contatos/finalização. Tempo de clearance está contido nesses estágios, não deve ser somado.

ABBA em quatro processos, 500 atores, Forward+ RX 6600, 30+240 ticks, sombras, auditoria e perfil ativos, proxies individuais:

| Modo | FPS | Clearance us/chamada | Preparação ms/tick | Pose ms/tick | Contato ms/tick |
|---|---:|---:|---:|---:|---:|
| Consulta direta A1 | 6,26 | 26,187 | 3,362 | 1,941 | 1,309 |
| Cache B1 | 7,70 | 18,418 | 2,953 | 1,740 | 1,201 |
| Cache B2 | 9,62 | 16,840 | 2,845 | 1,635 | 1,125 |
| Consulta direta A2 | 7,13 | 23,909 | 3,240 | 1,810 | 1,235 |

Médias por modo: clearance 25,048 -> 17,629 us/chamada (-29,6% observado); aproximadamente 2005–2026 chamadas por execução. O ganho local corresponde a cerca de 0,055 ms/tick, portanto não explica sozinho a diferença de FPS (6,69 -> 8,66). Variação externa permanece significativa; não atribuir ganho global ao cache. Preparação é a maior etapa do rig completo neste perfil, próxima investigação prioritária. 743/743 testes infectados e 25/25 MultiMesh aprovados, incluindo quatro verificações com 18 poses e transições de LOD por tipo, comparando o mínimo e a saída antecipada com consultas diretas. Cada rodada dinâmica passou 136753 invariantes, 157 promoções, 156 retornos, 74 promoções urgentes. Logs motion_clearance_live_*.log e motion_clearance_cached_*.log. Reproduzir motion com --motion-profile; controle --motion-no-clearance-cache. VAT segue experimental. Regressão geral e inspeção visual pós-alteração pendentes.


### Ranking — projeção compartilhada e perfil isolado

O ranking periódico usa uma única projeção por candidato à faixa próxima, reaproveitando as coordenadas para classificação e distância ao centro da tela. Retângulo e dimensão curta da viewport são compartilhados na atualização. Guard bands, verificação atrás da câmera, desempate por ID, intervalos e prioridades permanecem iguais. Rigs completos continuam consultando a câmera ao vivo. Controle --motion-no-shared-ranking restaura dupla projeção. O perfil opcional mede cada atualização de ranking, incluindo enumeração, classificação, ordenação e atribuição de orçamento.

ABBA em quatro processos, 500 atores, Forward+ RX 6600, 30+240 ticks, sombras, auditoria e perfil ativos:

| Modo | FPS | Ranking ms/atualização | Atualizações | Projeções reaproveitadas |
|---|---:|---:|---:|---:|
| Dupla A1 | 8,98 | 3,297 | 46 | 0 |
| Compartilhada B1 | 8,48 | 3,155 | 46 | 18473 |
| Compartilhada B2 | 9,86 | 3,069 | 46 | 18473 |
| Dupla A2 | 7,51 | 3,616 | 47 | 0 |

Média aritmética do ranking 3,457 -> 3,112 ms/atualização (-10,0% observado), 18473 projeções redundantes eliminadas por execução otimizada. FPS médio 8,25 -> 9,17, sem comprovação causal devido à variação de carga e poucos quadros medidos. O teste de equivalência compara todos os campos de prioridade em 80 rigs no mesmo tick, incluindo atores fora da tela e atrás da câmera. 744/744 infectados, 25/25 MultiMesh aprovados; 136753 invariantes dinâmicos sem falhas por rodada, mesmos 157 retornos ao rig completo, 156 retornos ao compacto e 74 promoções urgentes. Logs motion_rank_double_*.log e motion_rank_shared_*.log. Regressão geral e inspeção visual pós-alteração pendentes. Próximo passo: eliminar escritas redundantes dos campos de orçamento e perfilar a preparação individual (movimento, inércia e transições), sem alterar a cadência de combate.


### Preparação do rig — experimento sem alocações temporárias

Variante experimental evita calcular o hash de identificação quando o slot é zero ou substituído pelo orçamento, evita cinco escritas de reset em candidatos próximos cujos campos são integralmente atribuídos na ordenação, e integra a mesma mola criticamente amortecida de inércia diretamente, sem Array temporário. A cadência, as equações, a geometria e os estados de combate não mudam. Quatro testes adicionais comparam ângulos, velocidades e filtragem por 180 atualizações em cada espécie, incluindo delta limitado e rotação através de PI. O teste de equivalência do ranking compara a versão de referência à variante otimizada.

ABBA em quatro processos, RX 6600 Forward+, 500 atores, 30+240 ticks, sombras, perfil e auditoria ativos:

| Modo | FPS | Preparação ms/tick | Ranking ms/atualização | P95 ms |
|---|---:|---:|---:|---:|
| Referência A1 | 9,26 | 2,818 | 2,850 | 178,128 |
| Variante B1 | 6,86 | 3,026 | 3,124 | 263,962 |
| Variante B2 | 7,61 | 2,846 | 2,965 | 167,960 |
| Referência A2 | 7,39 | 3,134 | 3,029 | 211,683 |

Preparação média 2,976 -> 2,936 ms/tick (diferença pequena); FPS médio observado 8,32 -> 7,24. Não há evidência de ganho global, e a carga externa também varia. Por prudência, preparação experimental DESATIVADA por padrão, tanto na campanha quanto no cenário motion. Para reproduzir após a alteração de default, adicionar --motion-fast-preparation; omitir para referência. Cada execução otimizada evitou 14365–14692 hashes, 13173–13470 arrays temporários e 18473–18906 resets de cinco campos. 748/748 testes infectados e 25/25 MultiMesh aprovados após alterar o default; quatro rodadas anteriores com 136753 invariantes sem falhas, 157 promoções, 156 retornos e 74 promoções urgentes cada. Logs motion_prepare_reference_*.log e motion_prepare_fast_*.log. Regressão geral e validação visual temporal pendentes. Próxima etapa: priorizar gargalos maiores, especialmente custo de representação em movimento e preparação em estados urgentes; não acumular micro-otimizações não comprovadas.


### Transformações compactas — atualização combinada experimental

A opção --motion-combined-proxy reúne a altura da pose e a orientação em uma única escrita Transform3D quando ambas mudam no mesmo tick. Mantém o caminho anterior nos demais casos, incluindo atualização de altura quando a orientação é coalescida. Pressupõe o proxy com escala local unitária e rotação exclusivamente em Y, como construído pelo rig. Quatro novos testes comparam fase, recurso de malha e transformação global entre os caminhos em 120 atualizações de cada espécie, incluindo idle, caminhada e curvas. A opção fica DESATIVADA por padrão.

ABBA, quatro processos, RX 6600 Forward+, 500 atores, 30+240 ticks, sombras, perfil e auditoria ativos:

| Modo | FPS | Proxy ms/tick | Escritas combinadas | P95 ms |
|---|---:|---:|---:|---:|
| Separadas A1 | 7,02 | 7,239 | 0 | 222,743 |
| Combinadas B1 | 7,02 | 7,522 | 9101 | 174,062 |
| Combinadas B2 | 6,67 | 8,443 | 8164 | 205,408 |
| Separadas A2 | 5,69 | 8,735 | 0 | 230,633 |

Médias aritméticas: proxy 7,987 -> 7,983 ms/tick (praticamente igual), FPS 6,35 -> 6,84 (inconclusivo). Cada escrita combinada substitui duas escritas anteriores; nenhuma altura idêntica foi detectada pelo comparador exato nesta carga. Não atribuir ganho de FPS à variante; a variação externa e a quantidade reduzida de quadros impedem conclusão. 752/752 testes infectados e 25/25 MultiMesh aprovados, 136753 invariantes dinâmicos sem falhas em cada fase, mesmas 157 promoções, 156 retornos e 74 promoções urgentes. Logs motion_transform_separate_*.log e motion_transform_combined_*.log. Regressão geral e inspeção temporal pendentes. Priorizar mudanças de arquitetura mensuráveis ou validar a campanha real, em vez de adicionar micro-otimizações sem ganhos comprovados.


### Preparação da regressão central — 2026-12-07

Os três testes da Task 4 emitem agora também o marcador JSON padrão RESULT, preservando os marcadores específicos usados pelos validadores direcionados. O parser real de .regression/run.py validou 752 verificações dos infectados, 25 MultiMesh (Forward+ real), 11 movimento secundário e 23 codec de snapshots. Teste de combate da campanha concluiu 73 verificações inicialmente com erro de carregamento do survivor_atlas.png devido ao .ctex ausente no cache local; o parser corretamente reprovou. O PNG e o .import rastreados estavam intactos. Reimportação desse recurso em miniprojeto temporário sob .godot gerou o .ctex com o nome esperado; copiado somente para cache local ausente, sem mudar fontes ou assets rastreados. Reexecução de combate com fixed-fps 60, áudio Dummy e headless: 73 aprovadas, zero erros pelo parser. Total direcionado aceito pelo parser: 884 verificações (752+25+11+23+73). Não equivale a uma regressão geral ou campanha completa.

Bloqueio adicional reproduzido: voxel_crowd_batch_checks.gd em headless Dummy retorna 9 falhas de leitura de transformação/dados customizados, apesar de passar 25/25 em Forward+. O runner central só marca prototype_checks como gráfico. É necessário coordenar a inclusão desta suíte gráfica no runner compartilhado, com teste RED/GREEN de infraestrutura; nenhum critério gráfico foi relaxado, nem o runner modificado neste worktree de personagem. O runner integral também requer importação fria documentada de 393–517 s, superior ao limite de 180 s por comando remoto; não foi executado integralmente nesta etapa. Não afirmar regressão geral aprovada. Logs em .godot/horde_validation/20261207-165637-753 (inclui campaign_combat_recheck.log). Nenhuma mudança de código de produção nesta etapa; campanha gráfica completa e validação temporal permanecem pendentes.


### Campanha real — importação isolada e validação gráfica

Cópia preparada a partir de 75d8e9d com a função preparar_copia do runner central, em .godot/campaign_validation_75d8e9d. Exclui cache original, .blend e saves; diretório user:// redirecionado somente na cópia para Zombixel-task004-validation-75d8e9d e persistência automática desativada pelos cenários. Nenhum asset ou configuração rastreada da campanha foi alterado. As três primeiras importações foram interrompidas pelo limite de processo (121,131 s, 145,298 s e 146,199 s); a quarta concluiu em 133,964 s, código 0, sem erros registrados nos quatro logs. Cache final: 2233 arquivos gerados. A cópia fica preservada para validações direcionadas subsequentes; não é uma importação fria integral do runner em uma única execução.

Forward+ Vulkan 1.4.315, RX 6600, resolução 1280x720, fixed-fps 60 e áudio Dummy, teste full_campaign_runtime_checks.gd: 22/22 aprovadas pelo parser central, zero erros, 24,542 s de execução. Inclui movimento por input e colisões em terreno gerado, cartografia, pausa, interação, abrigo e restauração de checkpoint de fixture. Captura full-campaign-runtime.png inspecionada.

Captura existente capture_full_campaign.gd: código 0, 26,009 s, sem erros, 32 quadros de caminhada e 9 vistas de cena/UI. Deslocamento real de 15,362 m para hall_0, cinco quadros distintos do clip walk_north; cutaway ativado. Inspeção estática dos quadros full-motion-15.png e full-motion-31.png confirmou sobrevivente renderizado no cenário com sombras. Limites: staging inicial por teleporte, IA próxima congelada pelo roteiro, resolução/zoom normal da campanha, fixed-fps não mede desempenho sustentado, nenhum combate dinâmico ou aceitação da suavidade temporal comprovados. Worktree contém a versão de ambiente desta branch, não as alterações paralelas de água/vegetação/iluminação. Não equivale à regressão integral.

Evidências: .godot/campaign_validation_75d8e9d/import-validation.log, import-resume.log, import-resume-2.log, import-resume-3.log, campaign-runtime-forward.log, campaign-motion-forward.log e output/validation/full-motion.json e PNGs. Próximo foco: captura de encontro controlado com IA e combate reais na campanha, usando a cópia já importada e sem alterar saves do usuário.


### Combate gráfico na campanha e quatro encontros com IA real

Na cópia já importada .godot/campaign_validation_75d8e9d, com user:// isolado, Forward+ Vulkan RX 6600, 1280x720 e fixed-fps 60, campaign_playable_combat_checks.gd -- --capture concluiu 42/42 verificações (34,952 s, código 0, zero erros pelo parser central), incluindo entradas reais, disparo, melee, recarga interrompida por ataque, esquiva perfeita, finalização, investigação de ruído, perseguição de runner, consulta de painéis, checkpoint e reinício. Sete capturas existentes de HUD/combate foram geradas. Nenhuma alteração ao teste original.

Novo roteiro capture_voxel_campaign_encounters.gd herda a fixture de campanha e faz quatro encontros separados, seed 812, spawn controlado a 3 m, supressão dos guardas ambientais para isolar cada espécie, IA e colisões do alvo ativas, sem congelar a animação. Observa perseguição, preparação, visual articulado e dano real na saúde do sobrevivente. Primeira execução com janela de 180 iterações falhou em 3 de 17 verificações porque o crawler não completou ataque dentro da janela. Sem alterar gameplay, janela ampliada para 420 iterações, mantendo todos os critérios. Reexecução: 17/17 aprovadas, 19,699 s, código 0, zero erros. Cada espécie gerou 3 capturas (perseguição, preparação, impacto), 12 no total. Dano observado: walker 12, runner 12, crawler 12, special 20. Capturas reais de preparação de crawler e special e finalização do teste existente inspecionadas estaticamente na câmera normal do jogo. Personagens pequenos no enquadramento, portanto detalhes finos e fluidez temporal ainda não aprovados visualmente.

Reprodução na cópia importada: Godot --path <copia> --rendering-method forward_plus --resolution 1280x720 --fixed-fps 60 --audio-driver Dummy --script res://testes/capture_voxel_campaign_encounters.gd -- --capture. Logs campaign-combat-forward.log, voxel-encounters-forward.log (primeira execução), voxel-encounters-forward-v2.log; manifesto output/validation/voxel-campaign-encounters.json e playable-combat-voxel-*.png. O roteiro é uma captura controlada, não suíte headless descoberta automaticamente. Não mede FPS, não representa uma horda natural e não comprova integração com as branches paralelas. Nenhum código de produção ou save real modificado. Regressão geral ainda pendente.


### Antecipação de ataque — legibilidade das poses na campanha

A antecipação visual atinge o máximo na fase normalizada 0,27 (runner), 0,32 (crawler), 0,30 (walker/special), antes de 0,43. O início da aceleração e a curva de extensão/recuperação continuam iguais; não foram alterados temporizadores, alcance, dano, física ou IA. Aumentados recuo do tronco, abertura de ombros e flexão preparatória das pernas (apenas bípedes); especial abre ambos os braços com mais amplitude. Quatro testes a 60 Hz verificam retração do braço >0,30 rad e recuo do tronco >0,08 rad até a fase 0,28, além dos critérios anteriores de extensão no impacto, recuperação e contato do crawler. 756/756 infectados e 25/25 MultiMesh aprovados.

O roteiro de encontros ganhou SubViewport independente 960x540 com câmera ortográfica próxima, compartilhando o mundo sem substituir a câmera de jogo ou alterar seu ranking de LOD. Captura perseguição, início, meio da preparação e impacto em cada espécie (16 imagens de gameplay + 16 próximas). Imagens podem corresponder a ticks adjacentes por causa da espera de renderização; não são comparação pixel a pixel. Baseline e versão atual: 33/33 verificações, zero erros em cada execução Forward+ na cópia isolada, 28,648 s e 31,298 s respectivamente; fixed-fps não mede desempenho. Dano final permaneceu 12/12/12/20. A captura próxima do especial no meio da preparação confirma discreta diferença de postura/abertura; não afirmar melhora perceptual conclusiva na câmera distante. Baseline preservado em output/validation/voxel-attack-baseline; imagens novas voxel-close-*.png, playable-combat-voxel-*.png. Logs voxel-close-baseline.log e voxel-close-anticipation.log. Regressão integral e aceitação temporal permanecem pendentes. Nenhum save real alterado.


### Direção visual do golpe e sequência temporal na campanha

Defeito reproduzido: um infectado que inicia ataque dentro do alcance sem caminhar pode conservar facing anterior, embora charge_direction já aponte para o alvo. campaign_actor.gd agora atribui somente facing a partir da direção comprometida do golpe no início da preparação. Não muda aim_direction (percepção), charge_direction, alcance, dano, duração ou IA de perseguição. O snapshot existente já transmite facing; nenhum campo ou versão de protocolo alterado.

capture_voxel_campaign_encounters.gd ganhou quatro encontros adicionais, começando a 0,85 m com facing deliberadamente incorreto e aim_direction independente. Saúde restaurada a 100 entre fixtures para não misturar morte acumulada com a última espécie; IA e colisões continuam ativas. Verifica direção replicável ao iniciar, percepção intacta, estabilidade da direção durante preparação, alinhamento do corpo no impacto (produto escalar >0,99) e um único dano real. RED com campaign_actor.gd de 98903f5 na cópia isolada: 37/49 aprovadas, 12 falhas de direção nos quatro tipos, sem erros do motor. GREEN com correção: 49/49, 31,716 s, zero erros. Sequências registradas com 43, 37, 52 e 46 amostras (178 no total), correspondentes a 42/36/51/45 ticks decorridos; dano 12/12/12/20. Amostras incluem yaw, tronco, braços, tempo restante e saúde. Não equivalem a vídeo ou avaliação subjetiva de fluidez.

Regressões direcionadas pós-correção: 756 infectados + 25 MultiMesh + 49 encontros + 73 combate + 23 codec snapshots + 42 combate jogável = 968/968 verificações. Logs voxel-attack-heading-red.log, voxel-attack-heading-green.log, campaign_combat_full_checks-heading.log, campaign_snapshot_codec_checks-heading.log e campaign_playable_combat_checks-heading.log na cópia .godot/campaign_validation_75d8e9d. Manifesto atualizado output/validation/voxel-campaign-encounters.json e capturas próximas/normais dos encontros de perseguição. Não foram capturados todos os quadros da sequência estacionária; a validação temporal é numérica. Regressão integral, multiplayer com dois clientes reais e aceitação visual da fluidez ainda pendentes. Nenhum save real alterado.


### Recuperação articulada antes de retornar ao proxy

O rig mantém janela visual de 0,12 s após attack/hurt ou flash de dano, impedindo a troca imediata para proxy. Em 60 Hz, são sete callbacks de locomoção ainda articulados e retorno permitido no oitavo, se o orçamento solicitar. Na faixa próxima, a recuperação também usa cadência completa, sem throttling de pose. Novo ataque renova a janela, e queda/morte usam o mecanismo de colapso existente. Não altera cronômetro de combate, física, dano ou equações de pose. A janela não interpola diretamente as duas malhas; ainda pode haver diferença visual na troca final.

Testes direcionados: 759/759 infectados (três novas verificações de retenção, liberação e novo ataque) e 25/25 MultiMesh. Campanha Forward+ isolada: 53/53 verificações, 39,784 s, zero erros; quatro verificações adicionais de recuperação com dez amostras por espécie (40 novas amostras, total 218 junto às 178 de ataque), sem dano repetido ou corpo oculto. Manifesto output/validation/voxel-campaign-encounters.json; log voxel-combat-recovery.log na cópia .godot/campaign_validation_75d8e9d.

Horda de 500 em movimento, 270 ticks, RX 6600, sombras e perfil ativos: proxies individuais 138183 invariantes sem falhas, VAT V3 experimental 170302 invariantes sem falhas e 34 auditorias pós-renderização. Ambos 385 callbacks de proxy evitados durante recuperação (não 385 transições distintas), 157 promoções, 156 demissões, 74 promoções urgentes, 1749 verificações urgentes, 441–447 proxies. FPS observados 5,01 e 3,80 respectivamente, 30 quadros medidos por execução; não constituem comparação de desempenho controlada e não demonstram ganho. Retenção pode aumentar custo de rigs em combate denso. Logs motion_combat_recovery.log e motion_combat_recovery_vat.log. VAT continua experimental; avaliação visual temporal, impacto de custo por ABBA, regressão integral e multiplayer real pendentes. Nenhum save real alterado.


### Correspondência de fases e poses entre rig articulado e proxy

O proxy de locomoção passa a usar ângulos nominais equivalentes aos do rig articulado: fase de aparência, irregularidade de passada do walker, apoio e balanço assimétricos, amplitude por espécie, flexão dos cotovelos e arrasto do crawler. O cálculo ocorre na geração das malhas compartilhadas, não a cada callback. A seleção dos oito quadros de caminhada usa arredondamento cíclico para o quadro mais próximo, reduzindo o limite teórico de erro de fase de 1/8 para 1/16 ciclo (12,5% para 6,25%). Mantidos nove recursos por variante, topologia, contagem de triângulos e caminho de VAT. Não equivale a copiar a pose dinâmica completa: IK, inércia, velocidade, expressões e detalhes do corpo continuam diferentes.

Oito novos testes: comparação direta do solver articulado em condições nominais, 3 aparências x 9 poses x 2 membros por espécie, e 128 amostras de seleção de fase por espécie. Erro angular vetorial máximo 5,96e-8 rad, erro de fase observado máximo 0,061853 ciclo. 767/767 infectados e 25/25 MultiMesh aprovados. Horda dinâmica de 500 atores, 270 ticks, Forward+ RX6600: 138183 invariantes individuais e 170302 com VAT V3, zero falhas; 157 promoções, 156 demissões, 74 promoções urgentes e 385 retenções de recuperação em cada rodada. FPS observado 6,52 e 5,04, respectivamente, sem comparação controlada de desempenho. Logs motion_matched_pose.log e motion_matched_pose_vat.log; capturas horde_500_motion.png e horde_500_motion_vat_fast.png. As capturas foram geradas, mas não inspecionadas nesta etapa. Não houve validação visual contínua da troca, nem regressão integral ou nova execução na campanha. Próximo foco: medir discrepância de posição das extremidades e silhueta nas promoções e demissões reais, e ajustar somente com evidência.


### Correspondência geométrica dos pontos articulares do proxy

A geração das malhas compartilhadas usa agora um esqueleto nominal relativo à pelve com balanço e inclinação do tronco, contrarrotação do crawler, rotação da cabeça, proporções da cabeça por espécie/aparência e flexão de tornozelo do rastejante. O caminho anterior é preservado somente como referência da comparação geométrica. Cálculo feito ao gerar cada recurso, não por ator a cada tick. Mesma topologia, quantidade de malhas e triângulos; VAT continua experimental.

Comparação com o solver articulado em condição nominal (sem IK, sem adaptação de velocidade, com fase exata), 3 aparências x 9 poses x 5 pontos por espécie: pescoço, dois punhos e dois tornozelos. Distâncias em unidades locais do rig, relativas à pelve, não distâncias mundiais nem erros de contato dos pés com o chão. Média de 135 pontos por espécie:

| Tipo | Referência anterior (mm locais) | Novo (mm locais) |
|---|---:|---:|
| walker | 15,992 | 1,445 |
| runner | 11,590 | 0,339 |
| crawler | 15,778 | 1,135 |
| special | 17,060 | 1,757 |

Média global 15,105 -> 1,169 mm (-92,3%). A primeira implementação teve erro de inferência do tipo de shift e, depois, falha no critério geométrico do crawler; corrigidos tipo explícito e sinal da contrarrotação do tronco. Validação final 771/771 infectados e 25/25 MultiMesh. Horda dinâmica de 500, 270 ticks, Forward+ RX6600: 138183 invariantes individuais e 171242 com VAT V3, zero falhas; 157 promoções, 156 demissões, 74 promoções urgentes e 385 retenções de recuperação por rodada. FPS 5,71 e 6,74 em apenas 31 quadros medidos por modo, sem comparação controlada de desempenho. Captura individual inspecionada estaticamente, com variedade de posturas; há sobreposições próprias do deslocamento imposto. Logs motion_landmark_match.log e motion_landmark_match_vat.log, captura horde_500_motion.png em .godot/horde_benchmark. O ganho mede aproximação nominal de articulações, não o salto real em todos os estados ou equivalência da silhueta. Cabeça ainda usa geometria simplificada, sem validação específica da superfície. Próximo foco: medir diferenças nas trocas reais, incluindo altura de contato, IK e movimento de recuperação. Regressão integral e avaliação visual temporal pendentes.


### Apoio planar de proxies em rampas — experimental

Opção --motion-ground-proxy: amostra normal do colisor do mundo a cada 0,10 s, na entrada do proxy ou após deslocamento de mais de 0,30 m. Rejeita ausência de contato próximo da raiz (45 mm) e normal.y<0,85. Calcula mínimo da projeção de vértices da malha de pose atual na normal, usando base transposta para yaw e escala não uniforme. Cache de vértices únicos por recurso. Corrige apenas altura visual, limitada a 0,12 unidade local (0,18 para crawler). Assume plano passando pela raiz; não representa degraus, bordas, piso em movimento, suspensão no ar, contato individual de pé ou interpolação entre rig e proxy. Não altera colisão, dano, topologia ou IA. A primeira validação falhou no crawler devido ao limite de 0,12; ampliado para 0,18 exclusivamente nessa espécie.

779/779 testes infectados e 25/25 MultiMesh aprovados. Oito novas verificações: 32 amostras de pose/orientação por espécie sobre colisor inclinado 0,22 rad, comparação do mínimo de todos os vértices contra o plano físico e retorno ao piso plano; erro final inferior a 1 mm em todas as amostras. Logs em .godot/horde_validation/20261207-174446-781.

Horda dinâmica 500 atores, 270 ticks, Forward+ RX6600, sombras, perfil e auditoria ativos. Duas execuções com controle plano e correção planar, 138183 invariantes sem falhas em cada, 156 demissões auditadas independentemente por vértices, 157 promoções, 74 urgentes, 385 retenções de recuperação. Métricas:

| Modo | Erro médio na demissão | Erro máximo | Proxy ms/tick | FPS |
|---|---:|---:|---:|---:|
| Plano horizontal | 23,505 mm | 72,766 mm | 6,608 | 8,41 |
| Compensação planar | 0,000044 mm | 0,000168 mm | 15,889 | 4,86 |

Valores submilimétricos da compensação refletem precisão numérica no plano ideal, não precisão no mundo real. Raízes seguem rampa de 12% por movimento imposto, não física real de locomoção; a auditoria mede apoio do proxy recém-selecionado, não a diferença de posição em relação ao rig anterior. 17391 sondagens de chão e 65974 escritas de altura no modo experimental; custo proxy observado mais que dobrou. Apenas uma rodada por modo, 36 e 30 quadros medidos; FPS não é comparação causal controlada. Por custo e limitações, modo DESATIVADO por padrão. Logs motion_ground_flat.log e motion_ground_plane.log em .godot/horde_benchmark. Próximo foco: reduzir custo do suporte usando cache direcional/convex hull ou amostragem seletiva na transição, com erro geométrico limitado. VAT combinado com este modo, campanha real em terreno irregular, regressão integral e avaliação visual temporal ainda não validados. Nenhum save real alterado.


### Apoio planar V2 — subconjunto conservador de vértices

Cada malha de pose compartilhada mantém um subconjunto de vértices potencialmente extremos. Para direção local (dx,1,dz) com norma horizontal <=0,75, elimina-se qualquer vértice cuja altura acima do vértice mais baixo exceda 0,75 vezes a distância horizontal, com margem numérica. Pela desigualdade de Cauchy-Schwarz, esse vértice não pode ser o mínimo nesse domínio. Fora do domínio mantém busca integral. Cache construído sob demanda por recurso, sem alterar geometria, resolução das poses ou quantidade de raycasts. --motion-ground-proxy ativa o experimento com poda; --motion-ground-all-points junto ao primeiro argumento restaura a busca anterior. Apoio planar permanece DESATIVADO na campanha.

Quatro novos testes com 144 consultas por espécie (576 comparações), diferentes fases, orientações e normais: nenhuma diferença numérica de altura detectada. Visitas totais: walker 24192->2916, runner 24192->3510, crawler 24192->10602, special 25344->3222. 783/783 infectados e 25/25 MultiMesh aprovados. Dois conflitos de nomes locais no novo teste causaram erros de compilação intermediários, corrigidos antes da validação final.

ABBA em quatro processos, 500 atores, Forward+ RX6600, 30+240 ticks, sombras, perfil e auditoria ativos:

| Modo | FPS | Proxy ms/tick | Vértices/consulta |
|---|---:|---:|---:|
| Integral A1 | 5,05 | 14,746 | 170,383 |
| Podado B1 | 5,57 | 13,560 | 35,391 |
| Podado B2 | 5,15 | 13,747 | 35,413 |
| Integral A2 | 4,47 | 16,455 | 170,383 |

Médias: 170,38->35,40 pontos/consulta (-79,2%); custo total dos proxies 15,600->13,653 ms/tick (-12,5% observado); FPS 4,76->5,36, sem prova causal de ganho global com apenas 30 quadros medidos por rodada e variação de carga. 120659 consultas de suporte e 17391 raycasts em cada execução, 138183 invariantes sem falhas em cada rodada (552732 no total); 156 demissões auditadas por rodada, erro máximo de apoio 0,000168 mm em todos os modos no plano ideal. A poda não resolve o custo restante de sondagens, consultas repetidas nem escritas de altura. Logs motion_support_all_*.log e motion_support_pruned_*.log; testes em .godot/horde_validation/20261207-174814-340. Próximo foco: evitar recalcular suporte quando fase e orientação não mudam, e reduzir sondagens usando normal de contato física válida ou amostragem seletiva. Sem validação de degraus, VAT combinado, campanha real, regressão integral ou inspeção visual nesta etapa.


### Apoio planar V3 — reaproveitamento temporal exato

Cache por rig da última altura calculada, indexado pela fase e pelas bases globais do proxy e da raiz e pela normal amostrada. Assume aparência e malhas imutáveis durante a vida do ator, como no catálogo atual. Invalida ao entrar na representação compacta; sem aproximação angular. A altura final é escrita após o ajuste de yaw, evitando a escrita intermediária da altura horizontal em trocas de fase. Mantida tolerância de escrita de 0,00001 unidade local. --motion-ground-proxy ativa V3; --motion-ground-no-reuse seleciona V2. O apoio em rampas permanece desativado por padrão na campanha. Oito novos testes de cache/invalidacao (fase, yaw, escala) e testes anteriores de rampa/retorno ao plano: 791 infectados + 25 MultiMesh aprovados.

ABBA, 500 atores, Forward+ RX6600, 30+240 ticks, sombras, perfil e auditoria ativos:
| Modo | FPS | Proxy ms/tick | Consultas |
|---|---:|---:|---:|
| V2 A1 | 4,539 | 14,505 | 120659 |
| V3 B1 | 4,932 | 14,888 | 66844 |
| V3 B2 | 5,142 | 12,178 | 66844 |
| V2 A2 | 5,384 | 15,364 | 120659 |

Médias 14,934->13,533 ms/tick (-9,4% observado), FPS 4,962->5,037 (inconclusivo); 53815 consultas evitadas (-44,6%) por execução, cerca de 2,37 milhões de visitas em vez de 4,27 milhões. Raycasts ainda 17391, escritas finais ~65950 (não inclui escritas intermediárias evitadas). 138183 invariantes sem falhas por rodada; 156 demissões auditadas por execução, erro máximo V3 0,001576 mm no plano ideal. Somente 30 quadros por rodada, carga externa variável. Teste adicional com VAT V3 + apoio V3: 170302 invariantes sem falhas, 34 auditorias pós-renderização, 48 lotes, 5,451 FPS, mesmos 53815 reaproveitamentos e erro máximo 0,001576 mm. Não confirma precisão de cada slot GPU nem ganho de FPS causal. Total 723034 invariantes nas cinco rodadas. Logs motion_support_cache_scan_*.log, motion_support_cache_reuse_*.log e motion_support_cache_vat.log; testes .godot/horde_validation/20261207-175141-940. Captura horde_500_motion_vat_fast.png gerada, não inspecionada. Próximo foco: reduzir sondagens físicas e custo de suporte em movimento, com verificação de normal física válida e limites de cache em descontinuidades. Degraus, campanha real, regressão integral e validação visual temporal pendentes.


### Apoio planar V4 — reutilização de contato físico local

campaign_actor.gd registra certificado visual após move_and_slide, somente para infectados com apoio experimental ativado. A normal exige colisão reportada com camada de mundo 1 e concordância com get_floor_normal; ausência de colisão reportada (inclusive snap), contato não certificado, teleporte ou tick antigo retornam à sonda original. Certificado de movimento aéreo limpa a inclinação. Válido somente no mesmo tick e posição; não transmitido em snapshots, não altera movimento, máscara de colisão de produção ou IA. Não garante que o plano sob a cápsula represente todos os membros, sobretudo em bordas.

16 novos testes: 24 movimentos reais sobre rampa por espécie (96 amostras), sem raycast de apoio, diferença máxima de altura local inferior a 0,001 mm versus normal nominal; teleporte, movimento aéreo e tick expirado. A primeira fixture aérea falhou nas quatro espécies; reposicionada acima do piso com velocidade ascendente para garantir condição aérea, sem alterar o critério. 807/807 infectados + 25/25 MultiMesh aprovados; logs .godot/horde_validation/20261207-175857-773.

Novo cenário --motion-slide utiliza move_and_slide com gravidade e trajetórias prescritas, não IA. Duas tentativas iniciais falharam por desvio máximo da raiz de 0,1534 m; trajetórias sobrepostas geravam colisões entre cápsulas. Na fixture final, inicia no primeiro ponto da trajetória e restringe máscara a mundo 1 (somente benchmark, ambos os modos). Não relaxado o limite de 45 mm. 500 atores, 270 ticks, RX6600 Forward+, sombras, auditoria e perfil ativos, --motion-ground-proxy --motion-slide, controle com --motion-ground-no-physics. Resultados:
| Modo | Sondagens de apoio | Reusos do contato | Proxy ms/tick | FPS |
|---|---:|---:|---:|---:|
| Raycasts | 17391 | 0 | 15,384 | 1,864 |
| Contato físico | 444 | 119771 | 12,649 | 2,211 |

Redução de 97,45% das sondagens específicas de apoio dos proxies; custo proxy -17,8% observado. Uma rodada por modo, 30 quadros medidos, forte variação de carga. O controlador executou certificação nos dois modos para controle experimental; não mede seu custo de forma isolada. 134484/135000 ticks-ator com chão (99,62%) e desvio máximo da raiz de 13,315 mm em ambos, 1670,93 m de deslocamento, 138184 invariantes sem falhas por rodada, 156 demissões, 157 promoções, 74 urgentes e 385 retenções. Erro máximo de apoio relativo à raiz 0,000163 mm em ambos; não é erro absoluto em relação ao piso físico, pois a cápsula tem afastamento próprio. FPS muito baixo, sem ganho causal global comprovado. Logs motion_slide_world_rays.log e motion_slide_world_contact.log, falhas intermediárias motion_slide_contact_initial.log e motion_slide_contact_staged.log. Apoio experimental permanece DESATIVADO na campanha. Colisões entre atores, degraus, bordas e superfícies descontínuas não validados na fixture final, nem regressão integral, multiplayer real ou inspeção visual. Próximo foco: limitar correções nas bordas e aproveitar contato local com teste de terreno descontínuo.


### Apoio planar V5 — proteção experimental em descontinuidades

Verificação de vizinhança com quatro sondagens cardinais, raio de 0,30 m (0,55 no crawler), apenas quando a normal de origem não é horizontal. Rejeita correção inclinada se uma amostra não tem chão, a normal discorda (dot <0,995), distância ao plano pela raiz supera 45 mm ou diferença dos resíduos supera 25 mm. Usa apoio horizontal relativo à raiz como fallback, não IK individual de membros. Cache válido por até 0,10 s e deslocamento de até 0,08 m, invalidado por mudança de normal e entrada no proxy. No caminho de raycast central, desvio normal à superfície acima de 25 mm também força nova sonda. Não modifica colisões ou movimentação.

24 novos testes (seis por espécie) em colliders reais: interior da rampa, cache estacionário, borda sem piso, patamar elevado 80 mm, retorno à rampa e invalidação por deslocamento vertical de 80 mm. Posições controladas, não travessia física de degraus. 831/831 infectados e 25/25 MultiMesh aprovados após deixar opção desativada por padrão. Logs .godot/horde_validation/20261207-180454-304.

Benchmark 500 atores com slide e colisão com mundo, rampa contínua, 270 ticks, RX6600 Forward+, sombras, perfil e auditoria. 138184 invariantes sem falhas em cada uma de duas execuções, 156 demissões, 157 promoções, 74 urgentes e 385 retenções por modo. Erro máximo relativo à raiz 0,000163 mm em ambos. Nenhuma falsa rejeição detectada na rampa ideal.
| Modo | Sondagens centrais | Sondagens extras | Proxy ms/tick | FPS |
|---|---:|---:|---:|---:|
| V4 | 444 | 0 | 14,484 | 1,959 |
| V5 | 444 | 75536 | 17,851 | 1,809 |

Custo proxy observado +23,2%; FPS inconclusivo (uma rodada por modo, 30 quadros cada e variação de carga). O volume de sondagens extras anula a economia do V4, portanto guard DESATIVADO por padrão, inclusive no modo experimental de apoio. Reproduzir com --motion-slide --motion-ground-proxy --motion-ground-edge-guard; omitir último argumento para controle. Logs motion_slide_edges_control.log e motion_slide_edges_guard.log. A amostragem cardinal não garante cobertura de toda a silhueta, a solução horizontal pode continuar penetrando/floating em degraus, e o cache permite atraso entre revalidações. Não é uma solução completa de degraus ou garantia de prevenção de penetração. Próximo foco: evitar sondagens contínuas com informação de geometria/zonas de borda ou restringir verificações a transições próximas relevantes. Campanha, colisões entre infectados, VAT combinado com guard, fluidez visual e regressão integral continuam pendentes. Nenhum save alterado.


### Apoio planar V6 — interior certificado de colisor

Atalho opcional para o guard V5: o certificado local de move_and_slide inclui CollisionShape3D apenas quando o colisor StaticBody3D tem metadata visual_clear_top=true. Essa marcação é um contrato explícito do autor do nível: face superior de BoxShape3D desobstruída e estática, sem outros obstáculos sobrepostos. Não inferir de AABB genérica nem marcar automaticamente geometria de campanha. Projeta a raiz verticalmente no plano superior, transforma em coordenadas da forma e verifica se todo o disco horizontal de amostragem (0,30/0,55 m) cabe na face, com margem de 5 mm e distância normal da raiz <=45 mm. Exige concordância entre normal da face e contato físico atual. Caso incerto, borda, réplica sem certificado ou colisor não marcado, permanece o caminho V5 de sondagens. O atalho não garante ausência de obstáculos se a metadata for incorreta, não valida contato individual dos membros nem é solução para degraus. Nenhum colisor da campanha foi marcado.

12 novos testes (3 por espécie): rampa não marcada não fornece certificado de face; contato físico real com interior marcado dispensa sondagens; limites de ambos os lados rejeitam extrapolação. Testes V5 anteriores de borda/patamar continuam aprovados. 843 infectados + 25 MultiMesh, sem falhas. Logs .godot/horde_validation/20261207-180744-087.

Benchmark 500 atores, rampa contínua isolada marcada, slide físico com colisão apenas com mundo, Forward+ RX6600, 270 ticks, sombras e perfil. Controle --motion-ground-no-box junto a --motion-slide --motion-ground-proxy --motion-ground-edge-guard; omitir --motion-ground-no-box para V6. Resultados:
| Modo | Sondagens extras | Aceites geométricos | Proxy ms/tick | FPS |
|---|---:|---:|---:|---:|
| V5 | 75536 | 0 | 15,6984 | 2,1434 |
| V6 | 1776 | 119312 | 15,6641 | 1,9987 |

Redução de 97,65% das sondagens extras (73760 evitadas), 444 sondagens centrais em ambos. Custo total proxy praticamente igual (-0,22% observado); FPS observado menor, uma rodada por modo com 30 quadros, sem evidência de ganho global. 138184 invariantes sem falhas por rodada (276368 total), 156 demissões auditadas, erro máximo relativo à raiz 0,000163 mm em ambos, nenhuma rejeição na rampa contínua. Logs motion_slide_certified_rays.log e motion_slide_certified_box.log. Custo da transformação/verificação repetida ainda alto; próximo passo pré-calcular projeção e limites para colisor estático certificado e reutilizar enquanto transformação e geometria não mudarem, ou abandonar o caminho se não houver ganho medido. Guard V5 e apoio planar permanecem desativados por padrão; atalho disponível somente dentro desse experimento. Sem validação em campanha, VAT combinado, travessia real de degraus, colisões entre atores, regressão integral ou avaliação visual nesta etapa.


### Apoio planar V7 — cache de projeção da face certificada

Pré-calcula ponto do plano, duas linhas de projeção vertical e limites internos da face de BoxShape3D para o raio de amostragem. Cache de uma entrada por rig (não compartilhado), chave exata de CollisionShape3D, transformação global, tamanho, normal e raio; qualquer mudança relevante recalcula. Mantém validação de forma ativa e contato atual do V6. Não adiciona marcação de produção. Oito novos testes: 1083 pontos por espécie (4332 comparações com a projeção direta, todas coincidentes) e invalidação por redução/restauração de tamanho e deslocamento/restauração da forma. 851/851 infectados e 25/25 MultiMesh aprovados na configuração final.

ABBA em quatro processos, 500 atores, 270 ticks, slide físico com colisão somente com mundo, RX6600 Forward+, sombras, perfil e auditoria. Resultados:
| Modo | Proxy ms/tick | FPS |
|---|---:|---:|
| V6 direto A1 | 15,086 | 2,159 |
| V7 cache B1 | 16,196 | 1,909 |
| V7 cache B2 | 14,383 | 2,179 |
| V6 direto A2 | 15,224 | 2,058 |

Médias 15,155->15,290 ms/tick (+0,9% observado), FPS 2,109->2,044. Cache 118819 acertos e 493 construções por rodada (99,59% de acertos); 119312 aceites, 1776 sondagens extras, 444 centrais e nenhuma rejeição na rampa contínua por modo. 138184 invariantes sem falhas por rodada (552736 total), 156 demissões auditadas por rodada, erro máximo de apoio relativo à raiz inferior a 0,000179 mm. Apenas 30 quadros por rodada, carga variável. Nenhum ganho de desempenho demonstrado; cache DESATIVADO por padrão, inclusive no experimento. Reproduzir V7 com --motion-slide --motion-ground-proxy --motion-ground-edge-guard --motion-ground-box-cache; omitir último argumento para V6. Logs motion_slide_face_direct.log, motion_slide_face_cached.log, motion_slide_face_cached_b2.log e motion_slide_face_direct_a2.log; testes finais .godot/horde_validation/20261207-181350-338. Não continuar micro-otimizações desse caminho sem evidência de benefício. Próximo foco: regressão da campanha com alterações acumuladas e avaliação visual das transições na câmera real. Apoio planar e guard continuam desativados; VAT combinado com guard, degraus reais, multiplayer e regressão integral pendentes.


### Validação acumulada e sequência temporal na campanha

Cópia importada isolada .godot/campaign_validation_75d8e9d recebeu campaign_actor.gd, voxel_infected_visual.gd e testes atualizados até e4c7184 e nova opção --sequence em capture_voxel_campaign_encounters.gd. Seed 812, Forward+ RX6600, --fixed-fps 60 (não mede desempenho), persistência automática desativada e user:// separado. Apoio planar/guard/cache experimental continuam desativados. Cena real, encontros controlados com um infectado e respawns ambientes suprimidos. Captura sequência da preparação à recuperação em câmera principal 1280x720 e câmera próxima fixa 960x540, a cada quatro ticks e nos limites da sequência. 57/57 verificações de encontro em 63,057 s, sem erros, incluindo quatro verificações adicionais de gravação. 61 instantes (15 walker, 13 runner, 17 crawler, 16 special), 122 PNG temporais, todos os quadros de cada espécie/câmera com pixels distintos; 32 PNG de poses pontuais anteriores também renovados. Dano único 12/12/12/20. build_voxel_sequence_review.py (Pillow, Arial no Windows) valida cadência e imagens, gera 8 GIFs e duas pranchas reais de 1600x860 com 5 instantes por espécie. GIFs usam duração derivada dos ticks (arredondamento do formato, pausa final de 500 ms), sem interpolação sintética; não são vídeo a 60 fps. Manifesto voxel-campaign-encounters.json, pranchas voxel-sequence-review-close.png e voxel-sequence-review-game.png, GIFs voxel-sequence-{walker,runner,crawler,special}-{close,game}.gif em output/validation da cópia isolada. Inspeção das duas pranchas: antecipação e extensão visíveis de perto, rastejante mais discreto, sobreposição de rótulos e atores em alguns momentos; câmera normal muito distante para avaliar articulações. Não declara aceitação subjetiva da fluidez, sincronização pixel a pixel nem comparação visual A/B. Falha intermediária ao montar pranchas por quoting no PowerShell corrigida com script reproduzível.

Regressões direcionadas adicionais na mesma cópia: 73/73 combate, 23/23 codec snapshots, 42/42 combate jogável, sem erros. Total desta etapa 195/195 (57+73+23+42). Logs voxel-sequence-campaign.log e campaign_combat_full_checks-accumulated.log, campaign_snapshot_codec_checks-accumulated.log, campaign_playable_combat_checks-accumulated.log. Não alterou implementação de produção nesta etapa, nenhum save real alterado, sem merge. Regressão integral e multiplayer real permanecem pendentes; os testes da campanha não exercitam troca de representação em horda. Próximo foco: melhorar legibilidade do ataque do rastejante e verificar transições dinâmicas em câmera de gameplay com múltiplos inimigos, ou executar regressão integral antes de entrega.


### Rastejante — alcance real do punho e antecipação assimétrica

A comparação geométrica revelou que a versão anterior passava nos testes de ângulos, mas o punho principal no impacto ficava atrás da posição neutra (coordenada z local 0,320767 contra 0,348713). O novo ataque usa o referencial inclinado do torso do crawler: braço principal retrai e estende até -2,55 rad no ombro, cotovelo abre até -0,08 rad; braço oposto mantém postura de apoio visual. Antecipação atinge o alvo de preparação em 0,28 da fase (antes 0,32); elevação do peito por inclinação de -0,57 rad e avanço mais moderado no golpe. Sem alterações em outros tipos, dano, alcance de gameplay, colisões, IA, cronômetro ou protocolo. A mão de apoio não é uma âncora IK durante o golpe; o envelope existente preserva contato da silhueta com o chão, não comprova apoio individual.

Dois testes novos medem punho e cabeça no referencial do corpo durante o ataque de 60 Hz. RED na versão 2a0e94c: 2 falhas esperadas, sem erros de compilação. Primeira correção passou extensão, mas elevou a cabeça somente 0,0513 unidade local; refinamento final passou também o limiar de 0,07. Valores finais:
| Métrica (unidades locais do corpo) | Antes | Depois |
|---|---:|---:|
| z do punho principal no impacto | 0,320767 | 0,695706 |
| z do punho neutro | 0,348713 | 0,348713 |
| Deslocamento frontal preparação-impacto | 0,093220 | 0,450944 |
| Elevação da cabeça na preparação vs neutro | -0,039854 | 0,079420 |
| Diferença vertical entre punhos no impacto | 0,030736 | 0,096587 |

853/853 infectados e 25/25 MultiMesh aprovados, incluindo envelope de chão do crawler durante todo o ataque. Cópia isolada da campanha .godot/campaign_validation_75d8e9d, seed812, Forward+, captura --sequence: 57/57, 63,743 s, nenhum erro. Total 935 verificações desta etapa. 61 instantes temporais em cada câmera, 8 GIFs regenerados. Baseline do crawler preservada em output/validation/crawler-strike-before, comparação real voxel-crawler-strike-comparison.png (ticks relativos 0,20,44,61), mesmos 17 instantes por câmera e mesma alteração de saúde 100->88 na amostra +44 em ambas as versões. Inspeção da prancha confirma preparação mais elevada, extensão visível parcialmente encoberta pelo sobrevivente e rótulo. Não equivale a medir alcance no mundo, contato com o jogador ou aceitação da fluidez a 60fps. Logs .godot/horde_validation/20261207-182056-984 (RED), 20261207-182141-559 (intermediário), 20261207-182215-468 (GREEN) e voxel-sequence-crawler-strike.log na cópia. Próximo foco: testar múltiplos infectados na câmera normal e regressão integral antes de entrega. Nenhum save real alterado, sem merge, experimentos de apoio desativados.


### Campanha real — quatro infectados e interrupção de ataque em grupo

Novo capture_voxel_campaign_group.gd, executado na cópia isolada .godot/campaign_validation_75d8e9d com implementação bdd4d54, seed 812, Forward+ RX6600, --fixed-fps 60, persistência desativada. Quatro IDs distintos de guardas, posições iniciais controladas ao redor do sobrevivente, respawns ambientes suprimidos, colisões e IA reais. Sem modificar a produção, os temporizadores de ataque, as máscaras de colisão ou a câmera principal. Câmera próxima independente fixa 960x540 e principal 1280x720. Dois cenários:
- Controle: 32/32 verificações, pico de quatro ataques pendentes, cada IA inicia e encerra um ataque, quatro recuperações, rigs articulados visíveis. Dano por tick relativo 35:12, 38:20, 44:12, 61:12, saúde final 44. Disparo real adicional após recuperação acerta corredor por 35 e gasta uma munição com flash.
- --interrupt-runner: 31/31 verificações, pico de quatro ataques pendentes; entrada real de mouse pelo viewport no tick relativo 47 durante preparação do corredor cancela seu ataque, causa 35 de dano, gasta uma munição, confirma stun/flash. Demais impactos mantêm ticks 35,38,44 e dano 12,20,12; saúde final 56, sem quarto dano. Todos recuperam, sem duplicação de sprite. O termo encerramento inclui cancelamento neste cenário.

63/63 verificações nas duas rodadas finais, zero falhas ou erros. 86 amostras temporais de quatro atores por rodada (344 estados por cenário); 24 instantes capturados no controle (incluindo disparo posterior) e 23 na interrupção, 94 PNG em duas câmeras, pixels distintos dentro de cada sequência/câmera. build_voxel_group_review.py gera quatro GIFs e duas pranchas comparativas de 1920x600. GIFs usam intervalo nominal dos ticks e pausa final, não são vídeo a 60fps; tick 90 do disparo posterior é rótulo nominal após a amostragem, não medição de relógio independente. Arquivos voxel-group.json, voxel-group-interrupt.json, voxel-group-comparison-close.png, voxel-group-comparison-game.png, voxel-group[-interrupt]-{close,game}.gif em output/validation. Inspeção da prancha próxima confirma flash no corredor durante interrupção, mas sobreposição severa de rótulos, incluindo texto escuro parcialmente oculto por outros atores; legibilidade em grupo precisa ser tratada, sem remover feedback de perigo e finalização. Não afirma que todos os membros sejam visíveis através de oclusão, nem valida fluidez contínua ou trocas de LOD (quatro rigs completos). Logs voxel-group-control.log e voxel-group-interrupt.log; execução inicial adicional 32/32 em voxel-group-initial.log, não somada ao total final. Próximo foco: melhorar legibilidade do feedback visual em grupos e executar regressão integral. Nenhuma alteração em produção ou merge, saves reais intactos; multiplayer real e horda na campanha não validados.


### Campanha — indicadores compactos de combate

A inspeção do confronto anterior mostrou sobreposição de nomes/avisos e contornos pretos residuais: a política antiga alterava alpha de modulate, mas não de outline_modulate. campaign_actor.gd mantém status.text e status.visible como contrato semântico de snapshots; a apresentação local usa camada de renderização 0 e alpha de texto/contorno 0 quando nome não deve aparecer. F1 ainda mostra nomes menores (pixel_size 0,0045 vs 0,009) quando ativos e sem aviso prioritário. Novo Label3D CombatCue, apenas não especiais: ! coral durante attack_pending, ? âmbar durante confirmação, E claro durante knockdown (prioritário), invisível no restante e em morte. Mantém teste de profundidade; não torna o alvo visível através de paredes. Especial permanece sem label, conforme regra de design. Atualização após física do ator e refresh de labels da campanha (inclui aplicação de snapshots); setters somente quando necessário. Nenhum campo de rede, dano, IA ou geometria alterado.

Validação final: 853 infectados +25 MultiMesh (logs .godot/horde_validation/20261207-183628-348), 38/38 confronto controle e 32/32 interrupção (70), 73/73 combate completo, 23/23 codec e 42/42 combate jogável. Total 1086/1086 verificações direcionadas; 267 amostras de cue ativo (140 controle,127 interrupção) incluídas na auditoria agregada dos 688 estados de atores. Ataques/dano mantêm os ticks relativos e HP final da versão anterior. F1 não altera dicionário de snapshot; knockdown mantém texto semântico de finalizar e E local, inclusive ao aplicar snapshot a outro ator sem física. Não substitui teste real ENet. As 96 capturas temporais e 4 GIFs renovados; comparação antes/depois voxel-group-label-comparison.png, baseline group-label-before em output/validation da cópia importada. Inspeção da prancha próxima: remoção dos textos largos e contornos residuais clara, porém alguns marcadores e corpos ainda se ocluem (especialmente crawler atrás de runner); não há prova de legibilidade perfeita no zoom normal. Logs voxel-group-compact-cues.log, voxel-group-compact-interrupt.log e campaign_*_checks-compact-cues.log. Mudança de expedition_campaign.gd restrita ao refresh de labels, worktree isolado, sem merge ou alteração de saves reais. Apoio experimental desativado. Próximo foco: regressão integral/ENet e avaliação de legibilidade dos marcadores no zoom normal, evitando novas mudanças de interface sem evidência.


### Regressão acumulada — ENet e primeiro lote da suíte integral

Produção inalterada desde 2ef4ad1. Três verificações acrescentadas a campaign_coop_runtime_checks.gd: aviso compacto durante ataque replicado, troca para E após knockdown, independência do F1 cliente/host sem ocultar a finalização. Suíte real de dois mundos físicos separados e ENet loopback 127.0.0.1 no mesmo processo, sem autoridade local dos infectados no cliente: 55/55, 60,287 s, log campaign-coop-compact-cues.log na cópia importada. Não é teste entre duas máquinas, nem valida renderização gráfica do cliente.

Descoberta oficial .regression/run.py: 96 suítes Godot, sem Blender nesta revisão. Primeiro lote com executor e parser oficiais reutilizados na cópia isolada já importada (não execução integral oficial nem importação fria nesta etapa). Resultados finais:
| Suíte | Verificações |
|---|---:|
| actor_animation_test | 14 |
| voxel_secondary_motion_checks | 11 |
| campaign_network_checks | 39 |
| campaign_authority_lifecycle_checks | 27 |
| campaign_integration_guards_checks | 135 |
| campaign_session_checks | 140 |
| campaign_state_checks | 109 |
| full_session_checks | 338 |
| full_campaign_hud_checks | 81 |
| campaign_snapshot_codec_checks | 23 |
| needs_effort_checks | 27 |
| campaign_coop_runtime_checks | 55 |

12/96 suítes concluídas neste lote, 999 verificações aprovadas, 84 restantes no relatório incremental (não soma validações direcionadas anteriores). Duas suítes inicialmente excederam o limite de 65s (integration_guards, state), passaram com 150s (106,701s e 106,777s); full_session inicialmente reprovou duas proteções de caminho, pois exige res:// dentro de .regression/state/. Cópia física já isolada movida temporariamente para .regression/state/task004-isolated-validation, sem remover guardas, e restaurada ao caminho original em finally; full_session passou 338/338. user:// personalizado e distinto do projeto principal preservado. Relatórios por suíte e summary.json em .godot/campaign_validation_75d8e9d/task004-regression; helper local não versionado .godot/task004_regression.py permite retomar por nome com limite ajustável TASK004_SUITE_TIMEOUT e TASK004_COPY. Relatório registra base de produção 2ef4ad1 e extensão de três asserts ENet. Próximo lote: consultar remaining de summary.json, priorizar combate, runtime, HUD e streaming, depois demais suites. Não contar timeouts sem marcador como aprovação; parser oficial pode exigir tratamento explícito dos marcadores específicos de voxel. Não há merge ou regressão integral concluída.


### Regressão acumulada — segundo lote e correção do executor gráfico

Nove suítes adicionais concluídas na cópia isolada: campaign_combat_full_checks 73, campaign_playable_combat_checks 42, survival_combat_checks 26, tactical_combat_checks 21, voxel_infected_checks 853, voxel_crowd_batch_checks 25, clean_hud_checks 55, survival_session_checks 117, main_survival_checks 1. Total do lote 1213 verificações; acumulado 21/96 suítes, 2212 verificações aprovadas, 75 suítes restantes. Não soma execuções repetidas.

A primeira rodada de voxel_infected_checks usava cópia antiga do teste (851), detectada por comparação SHA256 dos .gd alterados desde 75d8e9d; sincronizado o teste e repetido 853/853. Scripts de produção alterados conferidos idênticos. A primeira rodada de voxel_crowd_batch_checks em headless teve nove falhas de leitura de recursos MultiMesh/VAT, conforme limitação já documentada em validate_crowd.ps1; execução real Forward+ 640x360 passou 25/25 sem modificar asserts. Corrigida descoberta e seleção de renderizador em .regression/run.py para esta suíte, preservado headless nas demais. Adicionado teste de contrato com fixture simulada em .regression/test_runner.py; primeira execução dos testes do runner encontrou caminho padrão do Godot inexistente, corrigido GODOT_EXE apontando para GODOT_BIN. Resultado final 16/16 testes do runner, separados da contagem de gameplay. Nenhuma alteração de produção, nenhuma alteração de saves reais, sem merge. Relatório .godot/campaign_validation_75d8e9d/task004-regression/summary.json atualizado, helper local .godot/task004_regression.py com seleção gráfica compatível. Próximo lote: campaign_runtime_checks, full_campaign_runtime_checks, clean_client_stream_checks e demais remaining, respeitando isolamento exigido pelas suítes de persistência e timeout. A regressão integral e a importação fria ainda não foram concluídas.


### Regressão acumulada — terceiro lote: campanha, streaming e geração

Onze suítes adicionais na cópia importada isolada: campaign_runtime_checks 29, full_campaign_runtime_checks 21, clean_client_stream_checks 4, campaign_checkpoint_checks 10, developer_mode_checks 22, developer_restoration_checks 10, world_layout_checks 50, biome_generation_checks 8, continuous_world_checks 5, procedural_refinement_checks 61 e procedural_network_checks 30. Total do lote 250 verificações aprovadas; acumulado 32/96 suítes, 2462 verificações e 64 suítes restantes. Todos os relatórios finais registrados com status aprovado, sem falhas ou erros. A chamada agrupada de geração excedeu o limite da ferramenta, mas os relatórios gravados confirmaram quatro suítes concluídas; procedural_network_checks excedeu inicialmente o limite de 100 s (20 verificações sem conclusão) e passou isoladamente com 155 s (153,198 s). Não contabilizar a execução incompleta. Relatório incremental .godot/campaign_validation_75d8e9d/task004-regression/summary.json atualizado. Próximo lote: consultar remaining, priorizar cartografia física, sobrevivência em expedição e aliados; executar suítes longas isoladamente e respeitar guardas de persistência. Nenhuma alteração de produção, nenhum merge, sem conclusão da regressão integral ou importação fria. A validação se refere à revisão isolada da Task 4, não à integração das branches concorrentes.


### Regressão acumulada — quarto lote: cartografia física e expedições

16 suítes adicionais concluídas: cartography_assets_checks 50, physical_cartography_checks 72, physical_map_model_checks 30, physical_map_hud_checks 47, physical_map_legacy_checks 8, exploration_map_checks 83, survival_expedition_checks 31, physical_map_crafting_checks 166, physical_map_progression_checks 26, physical_cartography_runtime_checks 16, physical_cartography_ui_checks 14, physical_map_runtime_checks 15, physical_map_coop_checks 29, physical_map_state_checks 31, campaign_map_full_checks 75 e physical_personal_loot_checks 59. Total do lote 752 verificações aprovadas, sem erros ou timeouts. Acumulado 48/96 suítes, 3214 verificações aprovadas, 48 restantes. Crafting e progression executados com a cópia temporariamente movida para .regression/state/task004-isolated-validation para preservar a exigência de isolamento dos testes de persistência, restaurada em finally; caminhos dos logs atualizados no relatório. Relatório incremental .godot/campaign_validation_75d8e9d/task004-regression/summary.json atualizado, nenhuma alteração de produção, sem merge ou importação fria. Próximo lote: aliados, abrigos e sobrevivência; consultar remaining e executar suites longas isoladamente. Não confundir validação isolada da branch com integração geral do projeto.


### Regressão acumulada — quinto lote: aliados, abrigos e sobrevivência

17 suítes adicionais concluídas: ally_travel_model_checks 71, ally_travel_hud_checks 44, ally_travel_motion_checks 44, ally_travel_perception_checks 6, ally_travel_rescue_checks 15, ally_travel_runtime_checks 16, ally_travel_stairs_checks 16, ally_travel_solo_checks 17, ally_travel_residency_checks 38, ally_travel_coop_checks 8, building_shelter_model_checks 57, building_shelter_hud_checks 59, bed_inventory_checks 294, provision_edge_checks 23, building_shelter_reload_checks 16, building_shelter_runtime_checks 21 e building_shelter_coop_checks 10. Total do lote 755 verificações aprovadas, acumulado 65/96 suítes e 3969 verificações, 31 suítes restantes. A primeira execução de bed_inventory_checks reprovou exclusivamente a proteção de caminho para persistência; a cópia foi movida temporariamente para .regression/state/task004-isolated-validation e a suíte passou integralmente (294/294), seguida pela recarga de abrigos. Cópia restaurada em finally e caminhos dos logs corrigidos. Nenhuma falha pendente nos relatórios finais; não contabilizar a execução intermediária. Relatório incremental .godot/campaign_validation_75d8e9d/task004-regression/summary.json atualizado. Próximo lote: consultar remaining, priorizar arquitetura, interiores, integração de assets, iluminação e vegetação; validação ainda isolada da branch, sem importação fria, merge ou regressão integral concluída.


### Regressão acumulada — sexto lote e conclusão das 96 suítes

31 suítes restantes concluídas: asset_integration_checks 140, building_architecture_checks 23, building_dimensions_checks 52, residential_garage_assembly_checks 12, residential_interior_checks 23, bank_revolving_portals_checks 60, residential_house_detail_checks 34, residential_quality_checks 23, residential_site_checks 7, streamed_materials_checks 9, lighting_profile_checks 15, lighting_runtime_checks 8, residential_shadow_profile_checks 11, residential_wind_checks 35, grass_capsule_exclusion_checks 14, grass_contact_math_checks 15, residential_botanical_checks 12, residential_medium_botany_checks 9, residential_mixed_leaf_profiles_checks 17, residential_leaf_bearing_sprays_checks 12, residential_layered_planting_checks 12, residential_garden_composition_checks 6, residential_garden_structure_checks 10, residential_landscape_detail_checks 55, residential_garden_contact_checks 20, campaign_grass_contact_checks 20, campaign_shrub_contact_checks 18, campaign_noise_travel_checks 7, conteudo_sessao_mundo_checks 28, isometric_3d_test 13 e urban_runtime_test 14. Total do lote 734 verificações aprovadas.

Falha intermediária do teste de perfis mistos exclusivamente na comparação SHA-256: core.autocrlf=true converteu LF para CRLF nos dois JSONs de dados. Hashes dos blobs Git correspondem exatamente aos valores revisados; bytes da cópia e worktree, após normalizar CRLF, são idênticos aos blobs. Restaurados bytes canônicos e acrescentadas regras text eol=lf exclusivamente para dados/mundo/mixed_leaf_profiles.json e dados/mundo/mixed_leaf_layout.json em .gitattributes, sem modificar o conteúdo versionado nem os asserts. Reexecução 17/17. Não contabilizar rodada intermediária.

Resultado final incremental: 96/96 suítes descobertas, 4703 verificações aprovadas, nenhuma suíte restante. Consolidado summary.json verificou correspondência exata entre nomes descobertos e relatórios finais, marcadores de conclusão, zero falhas/erros/timeouts finais e presença dos logs. Os 16 testes do executor são adicionais e não somados. Relatório em .godot/campaign_validation_75d8e9d/task004-regression/summary.json. Escopo: cópia importada isolada da Task 4, execução em seis lotes com validação oficial de saída, não uma execução única do runner com importação fria, nem integração de branches concorrentes. Sem mudança de lógica de produção ou saves reais neste lote. Apoio planar e VAT permanecem experimentais. Próximo foco: verificar prontidão de entrega da Task 4, importação limpa e integração controlada quando autorizada; não declarar validação em máquinas distintas nem qualidade visual perfeita.


### Auditoria de prontidão — importação fria e compatibilidade entre branches

Base auditada 58eecbf; main local 5d41b19, merge-base 4b6fa93. Simulações somente com git merge-tree --write-tree HEAD <branch>, sem checkout/merge efetivo: main 5d41b19, multi-ia/agua-canal 7ca5699, multi-ia/assets-vila cfe2188, multi-ia/vegetacao-contato 8cbf5d9 e multi-ia/iluminacao 4b6fa93 retornaram 0 (sem conflitos textuais). Água toca campaign_actor.gd e expedition_campaign.gd em trechos distintos; compatibilidade semântica de mobilidade, hidrologia, checkpoint e interação visual ainda precisa ser testada em integração autorizada. As simulações não comprovam funcionamento conjunto, e os hashes podem mudar com trabalho paralelo.

Importação fria não concluída: espaço livre inicial ~2,8 GiB, fontes de execução ~1,47 GB, cache anterior ~1,20 GB. Não duplicou o projeto inteiro. Sincronizados 243 descritores .import e quatro arquivos auxiliares na cópia de validação, preservado user:// isolado, cache antigo movido para pasta de backup. Tentativa 1 com cache vazio: 140,358 s, timeout, progresso exibido 84%, 2678 arquivos importados, zero linhas de erro detectadas. Tentativa 2 retomando cache parcial: 140,481 s, timeout, 2725 arquivos importados, zero linhas de erro detectadas; contagem inclui saídas diagnósticas e não representa porcentagem de conclusão. Espaço caiu para ~1 GB; removido exclusivamente o cache parcial produzido neste experimento e restaurado o cache anterior (2233 entradas). Logs task004-cold-import-1.log, task004-cold-import-2.log e task004-cold-import-status.json preservados na cópia .godot/campaign_validation_75d8e9d. Identificados 467 PNG diagnósticos que também estavam sendo importados; criado output/.gdignore apenas na cópia para excluir evidências de futuras importações, sem apagar imagens. Smoke após restauração: 853/853 infectados e 140/140 integração de assets, logs task004-restored-cache-infected.log e task004-restored-cache-assets.log. Não soma ao total incremental de 4703. Para importação fria definitiva, usar cópia nova sem outputs antigos, espaço suficiente, executor com orçamento de importação adequado e user:// isolado; limite máximo da ferramenta de comando 180s impede certificar execução longa única neste teste.

Escopo oficial conferido em main:.cd-tasks/QUEUE.md: TASK-004 pede caminhada do sobrevivente nas quatro direções, atlas/metadados, transições e preservação dos clipes de infectados, branch task/004-personagem-leitura-da-caminhada. A branch multi-ia/personagem-animacao contém escopo ampliado de rigs 3D, IK, infectados, combate e otimizações, fora da lista restrita original. Não equivale automaticamente a aceite do DoD. actor_animation_test passou 14/14 na regressão, mas exercita direção leste na cena 2D, não as quatro direções da campanha isométrica 3D. Próximo foco: evidência comparativa e teste de transições do sobrevivente nas quatro direções da campanha, avaliação dos metadados compartilhados e proposta explícita de entrega separando escopo original e ampliado. Manter TASK-004 aberta; não alterar fila/handoff, main ou branch oficial sem autorização. Nenhum save real modificado, sem merge.


### Sobrevivente — caminhada nas quatro direções da campanha real

Novo capture_voxel_survivor_walk.gd executa a cena principal seed812, persistência desativada, respawns ambientes suprimidos, posição inicial repetida por direção, 30 ticks de estabilização, 48 ticks de input direcional real e 24 de repouso. Mira alinhada explicitamente por aim_at antes de cada caminhada (a campanha permite mover e mirar independentemente); não altera regra de mira nem força a pose. Verifica início, oito frames, deslocamento real, orientação do rig, contato físico de chão, alternância de quadris, interrupção por soltura do input e retorno ao repouso. Headless 30/30, Forward+ final 70/70 em 42,510 s (inclui 40 verificações de captura), sem erros; execução gráfica intermediária também passou, mas descartada para evidência visual porque câmera auxiliar inicialmente vazia e cortava o ator no fim da marcha vertical. Corrigido somente enquadramento diagnóstico: câmera auxiliar segue ator com ângulo igual à câmera principal e tamanho ortográfico 2,2; câmera principal intacta. Distâncias em 48 ticks: leste 2,883756 m, oeste 2,883756 m, norte 2,880392 m, sul 2,883497 m; oito frames distintos do relógio de animação em todas as direções, quadril alterna aproximadamente -0,507 a +0,500 rad, peso de locomoção 0,0273 no repouso. Desvio transversal inferior a 0,10 m e deslocamento horizontal após soltura inferior a 0,015 m conforme asserts. Não mede deslizamento absoluto de cada pé nem irregularidades de terreno fora do local escolhido.

40 instantes em duas câmeras (80 PNG), 8 GIFs e duas pranchas 1920x984 geradas por build_survivor_walk_review.py (Pillow). Arquivos survivor-walk-review-close.png, survivor-walk-review-game.png, survivor-walk-{east,west,north,south}-{close,game}.gif e manifesto survivor-walk.json em output/validation da cópia isolada. Inspeção das pranchas finais: alternância de pernas visível na câmera próxima, personagem muito pequeno no enquadramento principal; não é prova de legibilidade perfeita em gameplay. GIFs são amostras sem interpolação e não vídeo a 60 fps. Logs survivor-walk-initial.log e survivor-walk-forward-framed.log. Não somar os testes novos à suíte incremental de 96/96, pois são captura diagnóstica com asserts, não uma suíte descoberta pelo executor oficial.

Auditoria com os blobs Git de 4b6fa93: os 16 registros de clipes originais em animations.json, tamanho 40x48 e pivô 20,44 são idênticos; os dois atlas foram ampliados de 320x768 para 320x1344, com todos os pixels RGBA da área original preservados, inclusive os clipes de caminhada e infectados. 12 novos registros de corrida/agachamento adicionados anteriormente. Portanto, evidência da caminhada 3D ampliada está registrada, mas não houve redesenho dos frames originais da caminhada 2D e a entrega estrita de atlas permanece distinta do rig 3D. Nenhuma mudança de produção nesta etapa. Próximo foco: melhorar legibilidade da caminhada na câmera principal com medição comparativa, ou separar proposta de ajuste de atlas original e escopo ampliado; importação fria e integração continuam pendentes. Sem merge, sem alterar main, fila ou saves reais.


### TASK-004 — Refinamento isolado do atlas original do sobrevivente

Alteração de produção restrita a assets/actors/survivor_atlas.png: 32 células de caminhada (quatro direções, oito frames), joelhos flexionados, fases de apoio e balanço alternadas, distinção de cor entre perna próxima e distante e passada lateral mais ampla. Preservados os pixels superiores de cada célula (linhas 0–36), o pivô 20,44, o limite de contato y44 e a resolução 320x1344. Comparação com blob HEAD 4411db4 confirma exatamente as 32 células modificadas; todas as outras células e os arquivos animations.json, infected_atlas.png e survivor_atlas.png.import permanecem idênticos (normalização LF apenas para os arquivos textuais). Script explícito testes/refine_survivor_walk_atlas.py, não executado pelo runner. Prancha ampliada nearest 4x survivor-atlas-walk-comparison.png e auditoria JSON em .godot/campaign_validation_75d8e9d/output/validation; inspeção da prancha confirma maior separação de pés, sem alegar aprovação humana ou legibilidade perfeita no zoom normal.

Teste actor_animation_test.gd ampliado de 14 para 34 asserts, cobrindo início, oito frames, deslocamento, interrupção e repouso nas quatro direções na cena urbana 2D real. Cópia isolada com user:// próprio e cache reaproveitado: 34/34 animação, 14/14 urban_runtime_test, 13/13 isometric_3d_test, total 61/61 verificações direcionadas, zero linhas ERROR/SCRIPT ERROR/FAIL nos logs finais. Hash MD5 do PNG importado corresponde ao source_md5 do cache a466400368747a9112a58006b569df75. Reimportação incremental do editor foi interrompida após mostrar 92% e não tem marcador de conclusão; nenhum erro detectado no trecho registrado. Logs task004-atlas-{animation,urban_runtime_test,isometric_3d_test,reimport}.log na cópia isolada. A regressão incremental anterior de 4703/96 precede este ajuste; não declarar nova regressão integral aprovada nem importação fria concluída. A campanha principal usa o rig articulado; esta mudança de atlas atende ao recurso legado e não modifica o rig 3D. Próximo foco: comparação gráfica no protótipo isométrico com atlas antigo/novo sob condições idênticas e revalidação integral quando houver capacidade de execução. Sem merge, alteração da fila ou saves reais.


### TASK-004 — Comparação A/B no protótipo isométrico real

Novos diagnósticos testes/capture_isometric_atlas_ab.gd e testes/build_isometric_atlas_ab_review.py. Baseline extraído diretamente de 4411db4:assets/actors/survivor_atlas.png; variante atual 0138f75 importada. Protótipo isometric_3d.tscn real, Forward+ Vulkan RX 6600, 1280x720, passo fixo 60 Hz, user:// isolado, câmera ortográfica original size 18,5. Quatro percursos por Input.action_press, oito frames distintos por direção; pausa temporária da árvore e do sprite entre os pares para trocar somente a textura do frame corrente e permitir atualização diferida do renderizador. Verificação de posição, transformação da câmera, clipe e frame idênticos. Inimigos congelados apenas para diagnóstico. Primeira rodada 37 asserts passou, mas todas as imagens A/B eram idênticas devido à captura antes da atualização diferida: descartada como evidência visual, log task004-atlas-ab-initial.log. Segunda rodada corrigida: 37/37 asserts, zero erros, 64 PNG reais (32 pares), todos os pares com pixels diferentes e diferenças contidas em recorte 160x160 centrado no personagem. Contagem de pixels RGB diferentes por par: leste 59–200, oeste 62–209, norte 94–139, sul 70–115; inclui possíveis efeitos locais de renderização e não é métrica de qualidade ou de contato físico do pé. Pranchas isometric-atlas-ab-zoom.png e isometric-atlas-ab-game.png, quatro GIFs isometric-atlas-{east,west,north,south}-ab.gif, manifest.json e pixel-audit.json em .godot/campaign_validation_75d8e9d/output/validation/isometric-atlas-ab. GIFs de oito amostras com duração nominal por ticks, não gravação contínua. Inspeção da prancha ampliada: mudanças discretas no zoom de gameplay, pés pequenos e parcialmente encobertos pela perspectiva/solo; não declarar melhoria visual suficiente nem ajuste de ancoragem 3D validado. Próximo foco: investigar altura visual do billboard do protótipo e relação entre pivô do atlas e plano do chão antes de propor alteração de posicionamento fora do escopo original. Nenhuma mudança de produção nesta etapa; regressão integral posterior ao atlas e importação fria continuam pendentes, sem merge nem alterações de saves/fila.


### TASK-004 — Pivo do sobrevivente no prototipo isometrico

Corrigida altura visual do billboard centrado em codigo/jogador/isometric_actor_3d.gd: 0,61 -> 0,86 m, derivada de (pivot.y - size.y/2) * pixel_size = (44 - 24)*0,043. Pivo antes 0,25 m abaixo da origem do corpo; agora coincide com ela. Somente survivor; infectados continuam 0,61 m, arma, sombra, escala, colisao, movimento, atlas e metadados intactos. Nao altera a campanha articulada. Piso visual e colisor do prototipo nao coincidem (malha y=-0,12, topo do colisor y=0,005); nao certificar contato exato de cada pixel/pe com a malha.

Teste isometric_3d_test.gd RED 16/17, falha exclusivamente no novo assert do pivo; GREEN 17/17, sem erros. Captura diagnostica capture_isometric_pivot_ab.gd: Forward+ RX 6600, 1280x720, 37/37 asserts, 64 PNG de 32 pares, quatro direcoes e oito poses, mesmo atlas, camera, frame e posicao fisica. Auditoria inicialmente rejeitou variacoes fora do recorte 160x160; inspecao quantificou maximo 23 pixels externos por par e delta RGB maximo 1/255. Builder agora aceita tolerancia externa explicitamente opt-in de 1, registra variacoes e mantem padrao estrito 0; revalidacao do atlas anterior passou no modo estrito. Todos os pares do pivo apresentam 1777-1899 pixels alterados dentro do recorte. Pranchas isometric-pivot-ab-zoom.png e isometric-pivot-ab-game.png, quatro GIFs, manifest.json e pixel-audit.json em .godot/campaign_validation_75d8e9d/output/validation/isometric-pivot-ab. Inspecao visual das pranchas mostra pernas mais expostas; arma e sombra mantidas, sem aceite humano nem medicao de deslizamento. Logs task004-pivot-red.log, task004-pivot-green.log e task004-pivot-ab.log. Regressao integral e importacao fria apos o novo atlas ainda pendentes; sem merge ou saves reais alterados. Proximo foco sugerido: contato visual com piso, alinhamento da arma e leitura em camera normal, sem modificar regras de combate.

### TASK-004 - Empunhadura direcional do sobrevivente isometrico

O pe de cabra 3D agora acompanha a mao proxima desenhada no atlas original: ancora horizontal espelhada para oeste, altura por quadro da caminhada (onda discreta de +/-2 pixels) e recuo lateral dos quadros de hurt. Atualizacao pelos sinais frame_changed e animation_changed, deslocamento de 0,06 m em direcao a camera fixa e inclinacao espelhada. A sombra isolada da haste foi desativada porque o billboard nao projeta sombra; sombra de contato do ator, geometria e material da arma, regra de visibilidade durante ataque, colisao, dano, cooldown, atlas e infectados preservados. Escopo apenas do prototipo isometrico; a campanha articulada nao muda. A ancora e aproximada a partir do desenho de build_actor_art.py, nao IK de uma mao 3D; clips de corrida/agachamento nao sao usados neste prototipo nem validados nesta rodada.

RED: 16/53, 37 falhas esperadas de ancora/repouso/sombra. GREEN inicial 53/53. GREEN ampliado: isometric_3d_test 63/63 (inclui recuo, espelhamento e visibilidade durante/depois do ataque), actor_animation_test 34/34, urban_runtime_test 14/14, total 111/111 verificacoes direcionadas, sem erros. Forward+ 1280x720: capture_isometric_grip_ab.gd 37/37 asserts, 64 PNG em 32 pares, oito poses por direcao, mesma posicao/camera/frame; auditoria de pixels 312-573 alterados no recorte por par, ate seis pixels externos com delta maximo 1/255, tolerancia explicita 1. Pranchas isometric-grip-ab-zoom.png e isometric-grip-ab-game.png, quatro GIFs e manifesto em .godot/campaign_validation_75d8e9d/output/validation/isometric-grip-ab. Inspecao da prancha ampliada confirma a inversao do lado oeste, acompanhamento da mao e desaparecimento da sombra isolada; nao e aceite humano nem medicao de encaixe subpixel. Logs task004-grip-*.log na copia isolada. Sem alteracao do mundo, saves reais, main ou fila; regressao integral posterior ao atlas e importacao fria continuam pendentes. Proximo foco: investigar contato visual do pe com o piso, cuja malha e colisor estao separados por 0,125 m, sem mudar regras fisicas ou arquivos de outras tasks sem coordenacao.


### TASK-004 - Contato visual com o asfalto

O piso renderizado do prototipo isometrico agora deriva sua altura da face superior do colisor existente: -0,12 -> +0,005 m, eliminando a separacao vertical de 0,125 m sem alterar dimensoes, posicao, camada ou regras da colisao. Pivo, empunhadura, atlas, sombra local, camera, combate e campanha articulada nao foram modificados. A area horizontal da malha permanece como antes.

RED: isometric_3d_test 65/67, falhas exclusivamente no alinhamento malha/colisor e pivo/asfalto. GREEN: isometric_3d_test 67/67, actor_animation_test 34/34, urban_runtime_test 14/14; 115/115 verificacoes direcionadas, sem ERROR, SCRIPT ERROR ou FAIL, todos exit 0. Logs task004-floor-*.log em .godot/campaign_validation_75d8e9d. Teste de pivo usa tolerancia de 0,015 m para corpo assentado; nao mede contato de cada pixel em cada fase da caminhada. Ainda falta captura grafica A/B para avaliar a sombra e os pes no piso, e regressao integral/importacao fria posterior ao atlas; disco C: com aproximadamente 3,94 GB livres, nao iniciada nova copia integral nesta rodada. Sem merge ou alteracao de main, fila e saves reais.


### TASK-004 - Captura A/B do contato com o asfalto

Diagnostico capture_isometric_floor_ab.gd em Forward+ Vulkan RX 6600, 1280x720, passo fixo de 60 Hz, cena real isometric_3d.tscn e camera ortografica original. Compara asfalto de a401dbd (+0,005 m) com altura de fd55dbc (-0,12 m) no mesmo instante fisico, alternando apenas a altura da malha visual durante pausa. 38/38 asserts, zero erros, 64 PNG (32 pares, oito poses por cada uma das quatro direcoes), mesma posicao do corpo, camera, frame, transformacao do sprite e colisor; altura restaurada apos cada par. Log task004-floor-ab.log.

O builder A/B passa a aceitar --global-change explicitamente para alteracoes de cenario, mantendo as auditorias estritas por padrao (regeneracao do A/B de atlas confirmou zero pixels alterados fora dos recortes). A auditoria do piso registra 19035-21710 pixels RGB alterados dentro de cada recorte 160x160 e ate 443272 fora, esperado pela mudanca do plano texturizado; nao e medida de qualidade. Pranchas isometric-floor-ab-zoom.png e isometric-floor-ab-game.png, quatro GIFs de amostras, manifest.json e pixel-audit.json em .godot/campaign_validation_75d8e9d/output/validation/isometric-floor-ab. Inspecao das duas pranchas: sombra local continua visivel junto aos pes, mudanca discreta no zoom normal; marcas de faixa permanecem visiveis nas poses capturadas. A sombra oval e geometrica e nao representa contato independente de cada pe. Nao certifica deslizamento, ausencia global de artefatos em todos os pontos da arena, nem aceite humano. Nenhuma alteracao de producao nesta etapa. Proximo foco: medir deslocamento do pe de apoio em pixels e unidades do mundo ao longo do ciclo, distinguindo o rig 3D da campanha do atlas legado. Regressao integral e importacao fria permanecem pendentes. Sem merge, fila, main ou saves reais alterados.
