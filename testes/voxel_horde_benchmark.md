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
