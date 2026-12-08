# Regressão automatizada — Zombixel

## Executar

Na raiz `C:/Projects/jogo godot 2`:

```powershell
python .regression/test_runner.py
python .regression/run.py
# Motor alternativo:
python .regression/run.py --godot 'C:/caminho/Godot.exe'
```

Contrato do executor central: `.regression/project.json`; `{python}` é resolvido pelo central para seu interpretador. Não foi criado watcher, agendamento nem processo persistente. A observação inclui `assets` (texturas, malhas, áudio, fontes), cenas, scripts, testes, ferramentas e configuração; exclui `.godot`, output, dist, cache, resultados e estado temporário.

Motor encontrado e exercitado: Godot **4.7.2.stable.steam.ed1daf0bf**, em `C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe`. A resolução atual aceita, em ordem, `--godot`, `GODOT_EXE`, `GODOT_BIN` (CommandDeck) e o caminho Steam histórico. O contrato central não fixa mais um caminho Steam que pode não existir.

## Execução seletiva e reexecução

```powershell
python .regression/run.py --list-suites
python .regression/run.py --suite campaign_checkpoint_checks --suite campaign_state_checks
python .regression/run.py --rerun-failed '.regression/results/<UTC>/summary.json'
```

A seleção usa nomes exatos, inclusive variantes com argumentos próprios. A reexecução usa apenas suítes falhas ou bloqueadas de um relatório final do mesmo worktree; não executa comandos armazenados no relatório, nem reutiliza aprovações anteriores. Suítes removidas, identidades incompatíveis, nomes ambíguos e seleção vazia são rejeitados antes de importar (erro de argumentos, código 2). Relatórios antigos de versão 1 continuam aceitos se forem finais e tiverem a identidade das suítes. Relatórios parciais não servem de entrada para reexecução.

Os relatórios parcial e final informam `escopo` (integral/seletivo), `suites_descobertas`, `suites_total`, `suites_selecionadas` e `relatorio_origem`. Código 0 de uma rodada seletiva aprova somente as suítes escolhidas, nunca toda a regressão. A seleção não reduz a cópia de recursos nem elimina a importação fria. O contrato central continua executando a rodada integral sem filtros.

## Diagnóstico de instabilidade

```powershell
python .regression/run.py --suite campaign_checkpoint_checks --diagnose-retries 2
python .regression/run.py --rerun-failed '.regression/results/<UTC>/summary.json' --diagnose-retries 1
```

O diagnóstico é opcional (0 a 3 repetições, padrão 0), limitado às falhas de verificações com protocolo consistente. Cada tentativa usa um novo processo, mas a mesma cópia importada; estado persistido entre tentativas pode influenciar os resultados. Uma falha seguida de aprovação é classificada como intermitente observada, não prova de aleatoriedade ou de causa. Falhas repetidas são persistentes na amostra; erro operacional durante repetição torna o diagnóstico inconclusivo. Timeouts, erros de motor, protocolo inválido e dependências ausentes são classificados como infraestrutura/execução e não são repetidos automaticamente. Suítes sem repetição recebem diagnóstico nao_repetido ou aprovado, conforme o resultado.

O relatório preserva a primeira tentativa, o código de saída e as contagens originais. Uma repetição aprovada nunca converte falha em sucesso. Cada tentativa tem log separado e o resumo inclui diagnósticos agregados e a lista de tentativas. O checkpoint guarda as tentativas anteriores durante uma repetição. A rodada integral do contrato central continua sem repetições extras.

## Histórico de desempenho

```powershell
python .regression/run.py --compare-performance '.regression/results/<BASE>/summary.json' '.regression/results/<ATUAL>/summary.json'
python .regression/run.py --compare-performance base.json atual.json --slowdown-percent 20 --min-delta-seconds 1
```

A comparação é offline, somente leitura, e produz JSON com a origem dos dois relatórios, contagens, diferenças em segundos e percentual, classificação e motivo de exclusão. Considera apenas primeiras tentativas aprovadas, com mesma identidade (script, motor, argumentos, protocolo, modo gráfico e quantidade de verificações), tempo positivo, sem timeout, mesmo worktree e mesma versão Godot. Não compara Blender por falta de versão registrada. Suítes novas, ausentes, falhas ou incompatíveis são explicitamente listadas. Por padrão, variações precisam atingir simultaneamente 20% e 1 segundo para serem relevantes (ambos configuráveis). Código 0 significa comparação realizada com amostras, 1 significa nenhuma amostra comparável e 2 indica entrada inválida; não é código de aprovação de gameplay.

Os relatórios novos registram a duração da cópia, importação, soma das primeiras tentativas, soma das repetições e as dez suítes medidas mais lentas, além da duração total da rodada até a gravação final. Os valores são tempos de processo (incluindo inicialização), não FPS. Comparar uma amostra de cada rodada é um indicador de variação, não confirmação estatística de regressão; carga concorrente, mudanças de conteúdo, cache e ambiente podem afetar o resultado. Relatórios históricos ficam intactos.

## Cópia isolada e orçamento de disco

Antes da cópia, o runner estima quantidade de arquivos e bytes lógicos dos diretórios e arquivos de execução, usando a mesma exclusão de fontes Blender e caches locais (`.godot`, `__pycache__`) da cópia efetiva. O relatório registra `copia` (arquivos, bytes, espaço livre e status) e a duração da cópia. Se o espaço livre for inferior ao tamanho lógico estimado, a rodada termina bloqueada, código 2, sem copiar nem importar. Erros de leitura/escrita na preparação são reportados como falha de infraestrutura, código 1, com suítes bloqueadas. Links simbólicos e junções encontrados na seleção são rejeitados no preflight para evitar atravessar outros diretórios. A estimativa é um limite inferior: não garante espaço para blocos do sistema de arquivos, cache de importação, logs ou crescimento concorrente.

Rodadas que contêm exclusivamente suítes Blender dispensam a consulta de versão e a importação Godot; o relatório registra `importacao.status: dispensada`. Rodadas com qualquer suíte Godot mantêm a importação fria e a cópia isolada de todos os recursos. Não há hardlinks, reutilização de cache de importação nem alteração do checkout original. As suítes Blender continuam exigindo seu próprio executável e zero verificações de gameplay são atribuídas a elas.

## Comparação entre revisões Git

```powershell
python .regression/run.py --compare-revisions '.regression/results/<BASE>/summary.json' '.regression/results/<ATUAL>/summary.json'
```

Cada rodada registra `git.commit`, `git.sujo` e `git.sparse` antes da descoberta e uma segunda observação ao finalizar (`git.fim`, `git.estavel`). A coleta é somente leitura; ausência do Git ou de repositório próprio não impede executar testes, mas impede atribuir a rodada a uma revisão. A igualdade das duas observações não é garantia de que não houve alterações transitórias, arquivos ignorados ou mudanças externas durante a execução.

A comparação offline exige relatórios finais integrais, do mesmo worktree, com checkout completo, limpo nas duas observações, revisão estável e mesma versão Godot. Relatórios históricos sem identidade Git, parciais, seletivos ou de sparse checkout são rejeitados. Suítes novas/ausentes, identidade alterada, falha persistente, nova falha, correção e infraestrutura são categorias separadas. A classificação usa o resultado da primeira tentativa e não trata uma aprovação diagnóstica como correção. A comparação de Blender não é feita por falta de versão registrada. Mudanças de quantidade de verificações em suítes comparáveis são registradas separadamente; isso não equivale a cobertura de linhas de código.

Se os dois commits estiverem disponíveis no repositório local correspondente, o JSON também inclui até 500 caminhos de `git diff --name-status` e a contagem total; se não estiverem disponíveis, o campo fica nulo. Os caminhos são contexto, não prova de causalidade. Código 0 indica que a comparação foi produzida, mesmo se identificar novas falhas, e código 2 indica entrada incompatível. Nenhum checkout, merge ou reexecução é feito pelo comparador.

## Relatório consolidado de qualidade

```powershell
python .regression/run.py --quality-report '.regression/results/<ATUAL>/summary.json'
python .regression/run.py --quality-report atual.json --baseline base.json
python .regression/run.py --quality-report parcial.json
```

O comando é offline e somente leitura; imprime JSON consolidado com origem do relatório, resultado original, revisão Git, escopo, suítes aprovadas/reprovadas/bloqueadas/pendentes/fora do escopo, verificações observadas e verificações em suítes aprovadas (separadas por gameplay e recursos), diagnósticos, infraestrutura e duração. Aceita checkpoints parciais com esquema de escopo (V3 em diante); eles são sempre classificados como incompletos. As contagens são recalculadas a partir das suítes registradas e não incluem tentativas diagnósticas extras. O estado da suíte em andamento não equivale a resultado concluído.

A referência opcional consolida as comparações de revisões e desempenho conforme os critérios anteriores. Cada comparação declara disponível, indisponível com motivo, ou sem referência; nenhuma comparação indisponível altera o resultado da rodada atual. `evidencia_integral` exige aprovação integral, revisão Git observada limpa/estável sem sparse checkout e verificações de gameplay em suítes aprovadas; não representa certificação de release, cobertura de linhas, aprovação visual nem prova de ausência de bugs. Não há nota artificial de qualidade ou percentual de aprovação que oculte bloqueios. O código 0 deste comando indica somente que o relatório foi gerado; o resultado da regressão permanece em `resultado` e `codigo_original`. Entradas inconsistentes são rejeitadas com código 2. O comando não altera os relatórios de origem nem o contrato central.

## Priorização de suítes

```powershell
python .regression/run.py --plan-priority --prioritize-from HEAD~1
python .regression/run.py --prioritize-from HEAD~1 --priority-history '.regression/results/<BASE>/summary.json'
python .regression/run.py --priority-history '.regression/results/<BASE>/summary.json'
```

A priorização é opcional e nunca elimina suítes. O modo `--plan-priority` imprime JSON sem executar motores nem copiar o projeto. A referência Git é resolvida para um commit; a diferença até o checkout inclui alterações rastreadas (inclusive preparadas e removidas) e arquivos novos não ignorados. O histórico opcional deve ser final e do mesmo worktree; apenas identidades de suítes correspondentes recebem peso. O plano, sua origem e os caminhos alterados ficam em `prioridade` nos relatórios da rodada.

Pesos aditivos, uma vez por categoria: 400 para falha anterior de verificação, 300 para script de teste modificado, 200 para referência direta alterada, 100 para referência transitiva alterada, 50 para bloqueio ou outro erro anterior e 25 para mudança de configuração global (runner, contrato ou project.godot no Godot). Empates preservam a ordem original. A análise percorre referências literais `res://` de arquivos textuais conhecidos, com cache e proteção contra ciclos; não resolve dependências dinâmicas, classes implícitas, caminhos de Python nem arquivos ausentes no sparse checkout. Pontuação zero não demonstra ausência de impacto. A ordenação não é prova de causalidade e pode alterar interações entre suítes que compartilham estado na cópia. O contrato central permanece na ordem padrão, sem priorização. Para comparar tempos, prefira execuções com a mesma ordem e condições.

## Paralelismo experimental

```powershell
python .regression/run.py --suite campaign_state_checks --suite campaign_checkpoint_checks --jobs 2
```

O padrão continua sequencial (`--jobs 1`). Entre 2 e 4 jobs, a seleção deve conter somente suítes Godot headless com nomes únicos. Suítes gráficas e Blender não são elegíveis neste modo; não são descartadas silenciosamente. Cada suíte recebe cópia fria, importação, perfil de ambiente (APPDATA, LOCALAPPDATA, HOME, XDG e temporários), logs e artefatos próprios; as repetições diagnósticas usam a mesma cópia daquela suíte. O isolamento do `user://` foi validado no Godot Windows instalado. Não constitui sandbox de segurança para scripts com acesso a caminhos absolutos, rede ou outros recursos externos.

O preflight estima o tamanho lógico das cópias simultâneas e reavalia espaço antes de cada lote. Não há garantia de espaço para caches, importação, logs ou de disponibilidade de RAM/CPU. O limite de jobs restringe os processos de suíte e importação, não as threads internas de cada motor. Cada lote termina antes de iniciar o próximo. A ordem do relatório segue o plano, embora a conclusão possa ser diferente. `partial.json` identifica as suítes em andamento; `paralelo/<nome>/progress.json` registra a fase e as tentativas de cada suíte. Uma importação falha bloqueia somente a suíte correspondente e reprova a rodada; as outras continuam. Artefatos são preservados separadamente.

Os tempos de cópia/importação são somas das durações dos processos, não tempo de parede; `segundos_rodada` mede a duração total. Comparadores rejeitam modos/quantidades de jobs diferentes. O relatório de qualidade inclui ressalva experimental e não declara evidência integral para este modo. Cópias e importações adicionais podem tornar a rodada mais lenta, sobretudo com muitos assets. O contrato central continua sequencial.

## Concorrência adaptativa

```powershell
python .regression/run.py --suite campaign_state_checks --suite campaign_checkpoint_checks --jobs 4 --adaptive-jobs
python .regression/run.py --suite campaign_state_checks --suite campaign_checkpoint_checks --jobs 2 --adaptive-jobs --ram-reserve-mib 1024 --ram-per-job-mib 1536 --disk-reserve-mib 1024
```

A opção exige de 2 a 4 jobs solicitados e mantém a elegibilidade headless da V10. Antes de cada lote, consulta memória física disponível, quantidade de CPUs lógicas, ocupação agregada em amostra de 0,2 s e espaço livre no volume de trabalho. Windows usa APIs nativas; Linux usa /proc. O máximo real é o menor dos limites: jobs solicitados/restantes, (RAM livre - reserva de RAM) / RAM por job, (disco livre - reserva de disco) / bytes lógicos por cópia e CPUs lógicas ociosas / 2 (arredondados para baixo, com limite de CPU mínimo 1). Valores padrão: reserva de RAM 1024 MiB, RAM por job 1536 MiB, reserva de disco 1024 MiB. Sem telemetria de CPU, limita a um job; sem memória ou disco mensurável, bloqueia novos lotes. Se não houver capacidade para um job, as suítes restantes ficam bloqueadas, sem perder os resultados já registrados.

Os relatórios registram configuração, amostras, limites, decisões e fatores limitantes em `paralelismo.lotes`. Comparações entre revisões e desempenho exigem a mesma configuração e sequência de larguras de lote quando adaptativas; continuam sendo observacionais. O orçamento é heurístico, não uma reserva efetiva de recursos: importação, alocação interna dos motores e outros processos podem exceder estimativas. Não altera processos em execução, não suspende outros programas, não espera indefinidamente e não garante aceleração. A modalidade fixa da V10 e o contrato sequencial padrão são preservados.

## Telemetria individual de processos

O Windows registra, após o término de cada processo de importação e tentativa, o pico do working set em bytes (`pico_ram_bytes`) e o tempo acumulado de CPU em segundos (`cpu_segundos`), usando o handle do processo, sem instalar bibliotecas externas. A média de CPU (`cpu_media_percentual_um_nucleo`) corresponde ao tempo de CPU dividido pela duração de parede; pode superar 100% em processos multithread. Não representa FPS nem ocupação total do sistema. A coleta também é tentada após timeout. Em plataformas sem implementação individual ou quando a consulta falha, o status fica indisponível ou parcial, com motivo e campos nulos, sem transformar ausência de dados em zero nem mudar o resultado do teste.

A seção `desempenho.telemetria` dos relatórios parciais, finais e consolidados separa primeiras tentativas, repetições diagnósticas e importações. Registra quantidade de medições válidas, maior pico individual e soma dos tempos de CPU disponíveis; não soma picos como se fossem consumo simultâneo, nem duplica a primeira tentativa. Os tempos de cópia, importação, suíte e rodada permanecem nos campos anteriores. As métricas cobrem somente o processo principal, não a árvore de subprocessos, memória de GPU ou todos os processos concorrentes. Os orçamentos adaptativos permanecem configuráveis e incorporam picos válidos de importação na própria rodada, conforme a seção abaixo.

O executável Windows Godot `*_console.exe` é um launcher: suas métricas individuais recebem escopo `launcher_console` e não entram nos agregados de memória/CPU do motor. Para medir o processo Godot diretamente, use explicitamente `--godot C:/CommandDeck/tools/godot/Godot_v4.7.2-stable_win64.exe` (executável correspondente sem o sufixo `_console`). A execução padrão não troca o executável escolhido. A identificação pelo nome não detecta launchers arbitrários.

## Calibração de memória por histórico

```powershell
python .regression/run.py --godot C:/CommandDeck/tools/godot/Godot_v4.7.2-stable_win64.exe --suite campaign_state_checks --suite campaign_checkpoint_checks --jobs 4 --adaptive-jobs --ram-history '.regression/results/<BASE>/summary.json'
```

Repita `--ram-history` para incluir outros relatórios finais. O histórico deve pertencer ao mesmo worktree, mesmo caminho de executável e mesma versão Godot. Identidades de suítes devem coincidir. Relatórios duplicados por identificador de execução são contados uma vez. Só entram picos positivos de working set do processo principal, de suítes aprovadas com verificações e importações aprovadas; medições de launchers, timeouts e amostras ausentes não reduzem o orçamento. Relatórios incompatíveis são registrados como ignorados; relatórios malformados ou parciais são rejeitados. Não há descoberta automática de históricos nem exigência de mesmo commit: mudanças de conteúdo podem invalidar estimativas.

Para cada suíte, usa o maior entre o piso configurado, 150% do maior pico histórico da suíte e 150% do maior pico de importação aceito (arredondados para cima em MiB). A importação é considerada globalmente de forma conservadora. O escalonador soma os custos das próximas suítes na ordem do plano e reduz o lote até caber no orçamento de RAM, sem furar a fila. O plano, amostras, margem, custos e decisões ficam registrados em `paralelismo.calibracao_ram` e `paralelismo.lotes`. Não há redução automática do piso nem alteração dos limites de CPU e disco. Os valores são estimativas de memória residente do processo, não incluem subprocessos, GPU ou uma garantia de disponibilidade; uma suíte sem histórico mantém pelo menos o piso. O modo padrão permanece inalterado.

Históricos compatíveis com estruturas inválidas de importação ou telemetria, contagens negativas/não inteiras, timeout não booleano ou versão/código booleanos são rejeitados com diagnóstico de entrada inválida. Campos opcionais ausentes ou nulos continuam sem fornecer amostras, preservando o piso configurado.

## Diagnóstico agregado dos gargalos

`desempenho.gargalos_recursos` nos relatórios parciais, finais e de qualidade resume as decisões adaptativas registradas: quantidade sem restrição, reduzida ou bloqueada, empates e frequência de cada recurso limitante (RAM, CPU e disco). Um recurso só conta quando seu limite iguala a largura escolhida e esta é menor que a solicitada para aquele lote. Empates contam para cada recurso envolvido, portanto a soma das frequências pode superar o número de decisões restritas. `predominantes` lista os recursos empatados na maior frequência positiva. `sem_telemetria` contabiliza amostras ausentes ou inválidas e `limitacoes_sem_telemetria` identifica quais limitações incluíram essa condição, sem confundir ausência de medição com saturação comprovada.

O diagnóstico é recalculado dos lotes, inclusive em relatórios históricos compatíveis; não altera os resultados de testes nem a política de escalonamento. O modo não adaptativo retorna `nao_aplicavel`, a ausência de decisões retorna `sem_decisoes` e registros incompletos ou inconsistentes retornam `indisponivel`. As contagens representam decisões de orçamento, não tempo perdido, utilização contínua, lotes efetivamente iniciados ou bloqueios posteriores ao cálculo (por exemplo, falta de espaço na segunda checagem de disco).

## Recomendações de configuração

`desempenho.recomendacoes_recursos` oferece ações de diagnóstico conforme as decisões adaptativas: verificar telemetria ausente, liberar RAM ou disco e reduzir carga concorrente de CPU quando houve limitação com medição disponível. O executor preserva todos os orçamentos e reservas configurados; não encerra outros processos, não apaga arquivos nem altera a configuração automaticamente.

Um `jobs_candidato` entre 2 e 3 só é sugerido para experimentar em outra rodada finalizada sem decisões bloqueadas, bloqueios de execução ou amostras ausentes, quando pelo menos duas decisões solicitaram toda a largura configurada e todas foram restringidas. O candidato corresponde à maior largura observada e nunca aumenta o paralelismo solicitado. Decisões da cauda da fila não contam como evidência de restrição repetida. Se apenas um job foi observado nessas condições, a ação é avaliar o modo sequencial, sem sugerir `--adaptive-jobs --jobs 1` (combinação inválida); o isolamento do modo sequencial é diferente. Relatórios parciais têm recomendações provisórias sem candidato numérico. A sugestão não prevê aceleração, nem garante capacidade futura; compare novas medições antes de adotar qualquer alteração.

## Comparação histórica da eficiência do paralelismo

```powershell
python .regression/run.py --quality-report atual.json --baseline base.json
```

A seção `comparacoes.eficiencia` compara o tempo de parede total observado, inclusive quando os modos ou as quantidades de jobs diferem. Exige duas execuções distintas, finais e aprovadas, do mesmo worktree, commit limpo e estável (sem sparse checkout), executável e versão Godot, escopo e plano ordenado de suítes headless com identidades e contagens de verificações iguais. Não aceita falhas, timeouts, repetições diagnósticas ou importações incompletas. Pelo menos uma rodada precisa usar cópias por suíte. Relatórios seletivos são aceitos quando satisfazem todos esses critérios.

A aceleração corresponde ao tempo de parede da base dividido pelo atual; um valor maior que 1 indica redução de duração observada. O relatório separa a variação de tempo total das somas de duração de cópias, importações e primeiras tentativas, incluindo a quantidade de importações. Em paralelo, essas somas podem superar o tempo de parede e não representam tempo de CPU. Os modos e decisões registrados são mantidos como contexto. A comparação não modifica relatórios nem executa testes, não substitui o comparador estrito de desempenho por suíte e não atribui causalidade: carga externa, cache do sistema e diferenças de isolamento podem afetar o resultado. Repetir medições em condições semelhantes é necessário para avaliar ganhos sustentados.

## Benchmark de séries de execuções

```powershell
python .regression/run.py --benchmark-base base1.json base2.json base3.json --benchmark-current atual1.json atual2.json atual3.json
```

O comparador offline exige pelo menos três relatórios finais distintos por série, todos aprovados e compatíveis com os critérios da comparação de eficiência. Identificadores repetidos, inclusive entre séries, são rejeitados. Dentro de cada série, modo, quantidade de jobs, política adaptativa, reservas e calibração histórica devem coincidir; a largura efetivamente escolhida em cada lote adaptativo pode variar. Pelo menos uma das séries precisa ser paralela.

O JSON apresenta valores individuais, mediana, mínimo, máximo, amplitude e MAD (mediana dos desvios absolutos em relação à mediana) para tempo de parede, cópia, importação e execução de suítes. Também calcula a diferença e a variação percentual das medianas, além da razão entre medianas de tempo de parede. A classificação distingue intervalos observados separados de intervalos sobrepostos, sem teste de significância ou inferência causal. Nenhuma amostra é descartada automaticamente. O comando apenas analisa relatórios existentes, não inicia novas rodadas nem altera arquivos. Para obter amostras mais úteis, alterne manualmente as configurações em condições semelhantes e preserve todas as rodadas, inclusive as que falharem; falhas tornam a série incompatível com esta comparação de eficiência.

A seção `concorrencia` apresenta, por execução, as larguras planejadas dos lotes, sua quantidade, largura máxima e média por lote (não ponderada pelo tempo). Em modo adaptativo, exige lotes contíguos, larguras positivas compatíveis com os limites registrados, cobertura completa das suítes e nenhuma suíte ainda em andamento. Nos modos fixo e sequencial, o plano é inferido da configuração e da quantidade de suítes, com origem `plano_inferido`; nos adaptativos, a origem é `lotes_registrados`. Essas larguras não medem simultaneidade real de processos ou utilização de CPU.

A seção `gargalos` consolida, separadamente para cada série adaptativa, as decisões reduzidas, bloqueadas, sem restrição e os empates, as frequências por recurso e as limitações com telemetria ausente. A porcentagem de decisões restritas usa somente as decisões das rodadas com diagnóstico disponível; também é registrada a quantidade de rodadas que sofreram restrições. Se parte dos diagnósticos estiver indisponível, o status é `parcial` e os identificadores omitidos são informados. Sem diagnóstico válido, não se publicam totais ou porcentagens artificiais; séries fixas ou sequenciais retornam `nao_aplicavel`. Essa agregação não comprova que os gargalos causaram as diferenças de tempo observadas.

## Aprendizado de memória durante a rodada

No modo `--adaptive-jobs`, mesmo sem `--ram-history`, o executor registra o maior pico válido do processo principal nas importações aprovadas já concluídas. O próximo lote usa o maior entre o piso configurado, o orçamento histórico individual (quando fornecido) e 150% desse pico observado, arredondado para cima em MiB. O piso observado nunca diminui dentro da rodada. Medições de launchers, timeouts, importações reprovadas e dados indisponíveis são ignorados; o pico de uma suíte de gameplay não é generalizado para outras suítes. Nenhum processo em andamento é interrompido por esse ajuste.

`paralelismo.aprendizado_ram` registra margem, quantidade de amostras, pico e orçamento observado; cada lote registra o piso conhecido antes de iniciar em `ram_importacao_observada_mib`. Comparações de execução adaptativa com relatórios anteriores a esta política são incompatíveis, mesmo se as larguras coincidirem. A modalidade fixa e a sequencial não são alteradas. A primeira importação ainda depende do orçamento inicial e o aprendizado não constitui garantia de memória disponível.

## Execução e limites

- Descobre recursivamente `testes/*_test.gd` e `testes/*_checks.gd` (e o `tests/` legado, se existir); o acervo atual são 88 suítes de gameplay. Arquivos `capture_*` e o `tests/smoke_test.gd.uid` órfão não são testes executáveis.
- Roda ambos no Godot real, sem janela, com passo fixo de 60 Hz e áudio Dummy. Verifica troca de quadros/texturas, ataque/preparação/impacto, movimento, colisão, coleta, HUD, combate, perseguição, dano, vitória, derrota e reinício. A opção gráfica de screenshot do teste urbano não é executada neste modo.
- Importa e executa cópia temporária em `.regression/state/`, sem aproveitar `.godot`, outputs ou relatórios anteriores; saves e credenciais não são lidos. Os arquivos originais do jogo não são alterados. Apenas temporários produzidos pelo próprio runner são limpos.
- Versão: limite 15 s; importação fria: 900 s (ajustável por `--import-timeout`); cada suíte: 240 s. O acervo atual levou 393–517 s para importar em cópias isoladas; o antigo limite de 180 s interrompia a importação e causava falhas de carregamento em cascata. Timeout encerra somente a árvore filha. Os testes existentes também têm watchdogs internos. Falhar uma suíte não impede executar as seguintes. Se a importação falhar (erro do motor, código não zero ou timeout), as suítes Godot ficam bloqueadas com zero verificações, sem mascarar a falha de infraestrutura; suítes Blender independentes ainda podem executar. O resumo inclui `importacao` com status, código, timeout, duração, erros e caminho do log. O passo externo do contrato central usa 3600 s: a rodada de 2026-12-01 foi interrompida aos 900 s após 20 suítes, antes do relatório final. O watchdog interno de 240 s por suíte continua separado e não foi afrouxado.
- Saídas: **0** aprovado, **1** falha (incluindo zero testes, `SCRIPT ERROR`, erro do motor, timeout, marcador ausente/inconsistente ou exit code não zero), **2** dependência indisponível. Falha prevalece sobre bloqueio.
- Relatórios e stdout/stderr são arquivados em `.regression/results/<UTC>/summary.json` e logs associados. Durante a rodada, `partial.json` é atualizado atomicamente antes da consulta de versão, cópia, importação, cada suíte e coleta de artefatos, e depois de cada suíte concluída ou bloqueada. Ele registra fase, suíte atual, contagens, resultados disponíveis e horário UTC da última atualização. Um parcial com `completo: false`, `status: em_andamento` e `codigo: null` nunca equivale a aprovação; pode representar uma execução já interrompida. Se houver `summary.json`, ele prevalece: só após sua publicação atômica o parcial é removido. A recuperação preserva evidência, não retoma automaticamente testes nem reaproveita a cópia temporária. Um eventual arquivo `.tmp` residual não é relatório publicado. `verificacoes_gameplay` não inclui testes do runner; `verificacoes_recursos` separa validações de assets quando existirem. Sem prova visual/humana implícita: headless não estabelece legibilidade, estética nem sensação de controle.

## Manutenção

Aplique RED → GREEN nos testes de infraestrutura antes de mudar o runner. Para gameplay, mantenha os testes na pasta `testes` e cubra ação, progresso, conclusão e reinício pelo caminho de integração existente. Preserve os marcadores `RESULT`/`ANIMATION RESULT` e mensagens `PASS`/`FAIL`; um protocolo novo exige teste RED do parser. O JSON final deve corresponder às listas emitidas de PASS/FAIL; apenas o protocolo legado ANIMATION RESULT pode omitir a lista passed. Um FAIL emitido nunca pode ser apagado pela declaração final. Suítes novas com nome `_test.gd`/`_checks.gd` são descobertas automaticamente. Não reduza critérios nem altere gameplay só para tornar verde uma regressão; registre falhas herdadas separadamente.

A cópia isolada feita por `preparar_copia` precisa incluir todo diretório com conteúdo referenciado por `res://` — hoje `assets`, `cenas`, `codigo`, `dados`, `ferramentas`, `testes`, `tests` e `tools`. Os antigos `scripts/` e `scenes/` estão vazios e não entram mais na cópia. `tools/` é obrigatório porque `bloco_residencial_sovietico.glb.import` declara `import_script/path="res://tools/importar_bloco_residencial.gd"`; `ferramentas/` é obrigatório para catálogo, captura e geração. Sem o script na cópia a importação emite `ERROR: Failed loading resource`, e como `run.py` reprova a rodada inteira diante de qualquer `ERROR:` na importação, todas as suítes seriam marcadas como falha de infraestrutura. Ao renomear ou criar diretório de código/cena/teste, atualize essa tupla e `watch.include` em `project.json`; foi a omissão disso na renomeação de 2026-11-19 que deixou o runner descobrindo zero suítes e importando um projeto sem a cena principal.

A exclusão de `*.blend` e `*.blend.import` na cópia **não é otimização, é requisito**. Em modo headless o Godot 4.7.2 não configura o caminho do Blender (`editor_scene_importer_blend.cpp:552`) e, ao encontrar um `.blend`, aborta a fase inteira de reimportação saindo com código 0 e sem avisar que nada foi importado. Como o runner importa com `--headless`, qualquer `.blend` na cópia faria todas as suítes falharem por recursos ausentes. Excluir `*.blend.import` junto é necessário porque sem isso a cópia receberia `.import` órfão apontando para fonte ausente. Diagnosticado por bisseção em 2026-11-30; detalhes em `docs/main/ASSET_INTEGRATION.md`.

O runner compartilhado com o outro projeto também reconhece testes de recursos/Blender, sem acrescentá-los à prova de gameplay. Ele não executa geradores de arte nem capturas sem assertions. Handoff e jornal permanecem sujeitos à aprovação do usuário conforme as instruções locais.

## Evidência em 22/10/2026

- Infraestrutura: **12 testes aprovados** em execução real; as fixtures Godot/Python usadas nesses testes não contam como gameplay.
- Gameplay: **28 verificações aprovadas**, duas suítes de 14 cada, sem falhas nem bloqueios. Importação sem erros. Código final **0**.
- Relatório final: `.regression/results/20261022T100947.363477Z/summary.json`.
- Repetição anterior também aprovada: `.regression/results/20261022T100332.275545Z/summary.json`.
- Nenhum script/cena/teste de gameplay existente foi alterado. Não se realizou nesta tarefa avaliação humana nem inspeção visual de uma janela renderizada.
