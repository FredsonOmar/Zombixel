# Plano de tarefas

Regra: executar um cartão por vez. Um cartão só termina com seus testes e seu aceite específico; regressão headless não substitui revisão visual.

## T00 — Reorganação e perfis de iluminação

**Objetivo:** separar código e dados sem alterar gameplay.

**Escopo:** `dados/`, `codigo/apresentacao/`, `codigo/mundo/residencial/`, `codigo/mundo/vegetacao/`, `codigo/prototipos/banco/`, `cenas/`, imports, testes e runner.

**Critérios:** referências antigas removidas, `.uid` preservados, suítes afetadas verdes, regressão completa executada, documentação atualizada.

### Bloqueios herdados do catálogo

A suíte final executou 61 testes: **58 aprovados, 2 falhas e 1 erro**. Os três problemas são anteriores à reorganização e ficam fora do cartão de iluminação:

1. A rota `/asset/referencias/referencias 3d/A-5/Gemini_Generated_Image_b2yyj3b2yyj3b2yy.jpg` contém um espaço e quebra tanto o cliente HTTP quanto a extração standalone. Log: `output/validation/final-catalog-tests.log`.
2. O GLB residencial tem **12.463.676 bytes**, acima do limite herdado de **12.000.000**. O teste de geometria/collisão continua intacto; não reduzir geometria nem aumentar o limite apenas para ficar verde.

Esses itens exigem cartão próprio antes que o catálogo possa ser declarado verde.

## T01 — Refino da iluminação

**Objetivo:** melhorar legibilidade, atmosfera e custo de renderização.

**Arquivos permitidos:** `dados/iluminacao/`, `codigo/apresentacao/iluminacao/`, overrides residenciais de apresentação, testes e capturas de iluminação.

**Fora de escopo:** gameplay, materiais de assets, streaming, câmera do jogador.

**Passos:**

1. Capturar mesma seed/câmera/horário antes da mudança.
2. Medir tempo de frame e custo de GPU disponível.
3. Ajustar um eixo por vez: céu/horizonte, sol/sombras, noite/lua, névoa, SSAO/SSIL.
4. Comparar capturas e desempenho.
5. Executar `lighting_profile_checks`, `lighting_runtime_checks`, `residential_shadow_profile_checks` e regressão completa.

**Aceite:** capturas dia/entardecer/noite revisadas, sem halos/listras, leitura noturna preservada e melhoria objetiva de custo quando aplicável.

### Evidência da execução

- Baseline e candidato renderizados na mesma cópia importada, seed `17321`, câmeras e horários fixados pelas ferramentas de captura.
- As oito vistas da campanha estão em `output/validation/lighting/` e `output/validation/lighting/candidate-campaign/`. A prancha `output/validation/lighting-campaign-review.png` mostra cada par lado a lado.
- As seis vistas residenciais estão em `output/validation/residential-quality/` e `output/validation/residential-quality/candidate-residential-v3/`. A prancha `output/validation/lighting-residential-review.png` mostra cada par lado a lado.
- Benchmark alternado, três pares, AMD Radeon RX 6600, Forward+, 2560×1440, 4×MSAA, SSAO/SSIL ativos: mediana de **90,75 FPS / 11,02 ms** no baseline e **113,11 FPS / 8,84 ms** no candidato (**+24,63% FPS**, **−19,77% tempo de frame**). Amostras em `output/validation/lighting-performance-samples.jsonl`.
- Escopo da medição: oito segundos parado fora do hospital streamado, com relógio avançando e simulação viva; não representa FPS de combate nem do mundo inteiro.
- Checks focais: 34 verificações aprovadas entre perfil, runtime e sombras residenciais, sem `SCRIPT ERROR`/`ERROR:`.
- As três suítes que falharam na migração passaram na cópia isolada em 2026-12-02. Foram 23 verificações de arquitetura, 19 de snapshots e 9 de materiais, com marcadores finais válidos e sem erros do motor. Relatório em `output/validation/t01-migration-checks/summary.json`.
- Hashes dos perfis, capturas, pranchas, amostras e logs focais: `output/validation/lighting-evidence.json`.
- A regressão completa de 2026-12-02 aprovou as 93 suítes e 3.661 verificações, sem erros do motor ou bloqueios. Relatório em `.regression/results/20261202T115147.185073Z/summary.json`.
- Aceite visual dado pelo usuário em 2026-12-02 para as pranchas da campanha e da cena residencial. T01 concluído.

## T02 — Streaming e chunks

Medir reconstrução, descarte e frequência; otimizar sem alterar determinismo nem saves.

### Evidência da execução

- O host continua atualizando o streaming a cada 0,4 s durante a simulação. Clientes atualizam ao aplicar snapshots. Posições no mesmo chunk agora compartilham o cálculo de vizinhança. Mover o foco dentro do chunk continua atualizando o recorte dos edifícios.
- A malha usa 81 amostras de altura e cor por chunk em vez de repetir a consulta para os 384 vértices emitidos. As assinaturas das malhas dos nove chunks rurais coincidiram nas quatro execuções.
- Benchmark headless com Godot 4.7.2, seed `17321`, cache de assets aquecido e ordem invertida entre as duas rodadas. Valores abaixo são a média das medianas de cada rodada.

| Operação | Antes | Depois |
|---|---:|---:|
| Reconstruir nove chunks | 2.359 ms | 1.978 ms |
| Cruzar a divisa rural alternando três chunks | 825 ms | 651 ms |
| Descartar nove chunks | 100 ms | 101 ms |
| Atualizar oito sobreviventes e 32 aliados com a mesma vizinhança | 132 µs | 26 µs |

- Resultados em `output/validation/t02/benchmark.json`, com 12 reconstruções, 12 descartes, 24 travessias e 5.000 atualizações de vizinhança estável por execução. A medição cobre o streaming síncrono no cenário rural selecionado.
- Validação técnica concluída em 2026-12-02. A regressão completa aprovou 93 suítes e 3.662 verificações, incluindo descarte de colisão de NPC sem recarga forçada, reconstrução de terreno idêntico, checkpoints legados e reprodução da geografia em rede nas quatro versões de geração. Relatório em `.regression/results/20261202T233743.085591Z/summary.json`.

## T03 — Materiais e shaders

Inventariar materiais runtime, orçamento de draw calls e shaders; preservar aparência aprovada.

### Evidência da execução

- Auditoria concluída em 2026-12-03, com sete vistas renderizadas no Godot 4.7.2, Forward+, RX 6600 e 4× MSAA. O Godot reportou textura de viewport de 2560 × 1440 e exportou capturas de 1280 × 720. Cada vista mediu 120 quadros após aquecimento. A campanha usou a seed `17321`, câmera de jogo, hora fixa e HUD aberto. A cena residencial usou o preset de inspeção.
- A fábrica do streaming tem 25 materiais, com variantes de concreto e tijolo e mapeamento triplanar para as superfícies texturizadas. A auditoria encontrou 19 recursos materiais distintos na base, 281 no exterior do hospital, 290 no interior e 62 na cena residencial. O inventário conta recursos de malhas e lotes ativos na árvore, inclusive fora do enquadramento. Sprites e rótulos 3D são enumerados à parte. Os contadores de draw calls vêm dos passes do viewport. [Referência do Godot](https://docs.godotengine.org/en/stable/classes/class_viewport.html#class-viewport-method-get-render-info)
- Shaders em uso nas vistas auditadas: `grass_contact.gdshader` deforma a grama da campanha com os dados das cápsulas, `residential_ground.gdshader` aplica a variação de cor, normal e rugosidade do solo, e o shader de folhagem em `residential_landscape_detail.gd` converte a paleta dos vértices e ilumina ambas as faces. Os shaders de vidro da biblioteca e os protótipos em `ferramentas/` ficam fora dessas vistas.

| Vista | Visível | Sombras | Canvas | GPU mediana |
|---|---:|---:|---:|---:|
| Campanha, base de dia | 10 | 44 | 27 | 1,83 ms |
| Campanha, hospital exterior | 34 | 238 | 27 | 1,29 ms |
| Campanha, hospital interior | 72 | 277 | 27 | 1,35 ms |
| Campanha, base à noite | 10 | 95 | 27 | 1,37 ms |
| Residencial, referência | 1.824 | 1.805 | 0 | 11,44 ms |
| Residencial, jardim | 944 | 1.786 | 0 | 11,86 ms |
| Residencial, noite | 1.824 | 3.614 | 0 | 13,58 ms |

- Os valores por passe são os limites de referência para repetir cada vista com a mesma configuração. A campanha chegou a 376 chamadas por quadro nas vistas medidas e a cena residencial chegou a 5.438. Em ambos os casos, o maior passe de sombras merece acompanhamento. Esses limites valem para os enquadramentos medidos.
- O cartão registrou a linha de base com o runtime e a arte aprovados. `output/validation/t03/` contém o script de auditoria, o relatório por vista, a comparação das entradas da cópia isolada e as sete capturas.

## T04 — Vegetação

Medir custo de grama/arbustos e contato; otimizar vegetação sem remover cobertura de gameplay.

### Evidência da execução

- O contato dos arbustos encerra a busca por uma deformação assim que uma face fica abaixo da margem. A distância exata continua sendo usada para a resposta dinâmica e o diagnóstico final. A grama visita cada cápsula uma vez na projeção e faz a conversão para o espaço local da malha apenas quando há contato.
- Benchmark na campanha renderizada com seed `812`, 5.184 tufos e 18 arbustos carregados. Duas rodadas antes/depois em ordem invertida, com 120 amostras de cada estado por execução. O tempo de CPU cobre a chamada de atualização do contato na campanha, com o jogador fixado e o passo de 50 ms. A GPU mede o frame pelo viewport.

| Estado | CPU mediana antes → depois | CPU p95 antes → depois | GPU mediana antes → depois |
|---|---:|---:|---:|
| Afastado da grama | 0,198 → 0,226 ms | 0,316 → 0,338 ms | 1,191 → 1,301 ms |
| Contato com grama | 1,081 → 1,058 ms | 1,255 → 1,247 ms | 1,251 → 1,253 ms |
| Contato com arbusto | 677,953 → 520,079 ms | 810,204 → 613,724 ms | 4,162 → 4,145 ms |
| Recuperação concluída | 0,226 → 0,241 ms | 0,324 → 0,325 ms | 1,286 → 1,291 ms |

- O contato com o arbusto ficou 23,3% mais rápido na média das medianas das duas rodadas. O cenário extremo, com 246 folhas promovidas, ainda custa cerca de meio segundo por atualização. O aviso preexistente de uma folha sem solução dentro da flexão permitida ocorreu nas duas versões. As medições de grama ficaram próximas e variaram por estado.
- Em cada par, posições, tufos, assinaturas dos dados de instância, consultas, folhas promovidas e chamadas de desenho coincidiram. O arbusto em contato ficou idêntico em pixels na segunda rodada. Na primeira, a diferença máxima foi de 1 nível por canal de 8 bits. As quatro suítes focadas passaram com 67 verificações, incluindo cápsulas simultâneas, soltura, pausa e reconstrução por streaming.
- Benchmark, scripts e capturas em `output/validation/t04/`. T04 concluído em 2026-12-03, com 93 suítes e 3.664 verificações de gameplay aprovadas na regressão completa. Relatório em `.regression/results/20261203T032409.788086Z/summary.json`.

## T05 — Itens e balanceamento

Balancear por cartões isolados, mantendo saves e regras atuais. O catálogo e os custos de habilidades e estoque ficam em `dados/itens/conteudo_sessao.gd`. A receita do mapa é aplicada em `codigo/sistema/full_session.gd`, e as receitas de construção configuráveis fazem parte do estado persistido da campanha.

### Linha de base

| Eixo | Regra atual |
|---|---|
| Primeiro mapa | Consome um papel e um lápis ou caneta, com prioridade para o lápis. As salas de suprimentos disponibilizam a receita completa. |
| Suprimentos | Comida repõe 35 pontos de fome e água repõe 40 pontos de sede. O consumo é manual. |
| Habilidades | A primeira visita a uma célula concede 2 XP e a primeira descoberta de um ponto de interesse concede 8 XP. As habilidades compráveis custam 8 ou 14 XP. |
| Estoque e construção | O estoque evolui de 24 para 40, 64 e 96 vagas, com custos de 8, 16 e 24 sucatas. A receita padrão de cama está pendente de definição. |

A regressão de referência de 2026-12-03 aprovou 569 verificações nas seis suítes de inventário, mapa, loot, provisões e checkpoint.

### Primeiro mapa

- A coleta automática preenchia as três vagas iniciais da mochila com suprimentos ou sucata, mesmo quando o recipiente tinha a receita completa do mapa. O primeiro ajuste prioriza uma unidade de cada ingrediente que falta para o sobrevivente sem mapa, desde que a receita possa ser completada com as vagas livres. A coleta usa as vagas restantes na ordem habitual.
- Em cinco seeds, foi selecionado o recipiente alcançável mais próximo em linha reta da posição inicial em cada distrito residencial e comercial, entre os recipientes térreos com a receita completa. Nos mesmos dez recipientes, a fabricação após uma coleta passou de **0/10 para 10/10**. A comparação fixa a posição no recipiente após verificar a existência de rota. A métrica é o número de interações, sem estimativa de tempo de caminhada.
- A ordem habitual se aplica a quem carrega mapa, já carrega a receita ou não consegue completá-la na coleta. A fabricação continua sendo uma ação explícita. Os estoques, receitas, versões de geração e formatos dos saves foram preservados.
- A suíte de loot pessoal passou com 59 verificações, incluindo receita parcial com uma vaga, reserva insuficiente, estoque independente, fabricação e reinício. Resultados da medição em `output/validation/t05/comparison.json`.
- Ajuste do primeiro mapa concluído em 2026-12-03. A regressão completa aprovou 93 suítes e 3.673 verificações de gameplay. Relatório em `.regression/results/20261203T040125.148390Z/summary.json`.

## T06 — Interface e HUD

Separar layout, textos e navegação; validar com resoluções e mouse/controle.

### Evidência da execução

- As regiões do HUD estão definidas em `campaign_hud_layout.gd`, os rótulos e instruções compartilhados em `dados/interface/textos_hud_campanha.gd` e as ligações de foco e atalhos em `campaign_hud_navigation.gd`. As abas usam uma fila horizontal e as listas rolam até o controle em foco.
- A mochila abre pelo novo botão do HUD, pelo atalho de teclado ou por Menu no controle. No controle, o direcional move o foco, A confirma e B fecha. Y abre ou fecha o mapa quando ele está na mochila. O direcional move o cursor no mapa, A seleciona e confirma, e X remove uma marca próxima. A substituição ao atingir dez marcas usa a seleção de marca pelo direcional.
- A campanha renderizada foi exercitada com cliques e eventos de controle em janelas de **640 × 360**, **1280 × 720** e **1024 × 768**. O canvas lógico de 640 × 360 permaneceu estável com a política de escala inteira. São doze capturas do HUD compacto, mochila, criação e mapa, reunidas em `output/validation/t06/final/`. Os eventos foram injetados no viewport do Godot.
- As suítes focais de HUD aprovaram 183 verificações, incluindo o primeiro clique após abrir as abas, foco de controle, limite de marcas, troca de abas, saída e reinício. A rodada inicial detectou seis falhas em `physical_map_hud_checks` provocadas pelo cálculo tardio dos retângulos das abas. O HUD passou a definir os retângulos na criação dos botões e a regressão completa foi reiniciada.
- T06 concluído em 2026-12-03. A regressão completa aprovou 93 suítes e 3.686 verificações de gameplay. Relatório em `.regression/results/20261203T105626.252121Z/summary.json`.

## T07 — Áudio e mixagem

Separar dados de áudio da lógica de playback e medir mixagem.

### Evidência da execução

- O áudio de voz recebida usa o barramento Voz, com limitador nativo ajustado a **−1 dBFS** e saída para o Master. O layout está em `dados/audio/mixagem.tres`. Os buffers, a expiração do player remoto e a curva de ganho por distância ficam em `dados/audio/perfil_voz.gd`. O barramento privado de captura continua mudo, com ativação explícita do microfone. [Referência do limitador](https://docs.godotengine.org/en/stable/classes/class_audioeffecthardlimiter.html)
- A medição injetou pacotes PCM sintéticos nos players de produção e capturou o Master a 44.100 Hz antes da conversão do dispositivo. A sobreposição em fase dos cenários de três e sete falantes força a soma dos sinais.

| Cenário | Pico antes | Pico depois |
|---|---:|---:|
| 1 falante com ganho integral | −8,72 dBFS | −8,50 dBFS |
| 1 falante com ganho de 50% | −14,52 dBFS | −14,52 dBFS |
| 2 falantes com sinal moderado | −2,48 dBFS | −2,48 dBFS |
| 3 falantes sobrepostos | +3,92 dBFS | −1,00 dBFS |
| 7 falantes sobrepostos | +11,50 dBFS | −1,00 dBFS |

- Os cinco cenários ficaram abaixo da escala máxima com o limitador. O teste focal passou com 39 verificações, incluindo ganho por distância, captura sintética em barramento mudo, reprodução com a captura desativada e soma de três vozes. A medição cobre o mixer com driver Dummy e fontes sintéticas. Relatório em `output/validation/t07/comparison.json`.
- T07 concluído em 2026-12-03. A regressão completa aprovou 93 suítes e 3.690 verificações de gameplay. Relatório em `.regression/results/20261203T162102.942043Z/summary.json`.

## T08 — Rede/coop

Isolar autoridade, snapshots e transporte; preservar testes de integração host/client.

### Evidência da execução

- As regras de orientação e marcas do mapa, alcance da voz e consumo da bateria do rádio ficam no estado da campanha. A cena encaminha cada ação à identidade associada à sessão do ENet.
- `campaign_replication.gd` monta a projeção de cada destinatário e aplica os dados recebidos ao modelo do cliente. A cena atualiza os nós visíveis. A validação compartilhada de identidades e credenciais permite processar os documentos sem criar um nó de transporte.
- Foram preservados os campos do protocolo, o codec do mapa e as quatro versões da geração. O teste focal verifica que o snapshot respeita o destinatário e que os dados privados projetados podem ser manipulados pelo consumidor sem alterar o estoque de nenhum jogador.
- Nove suítes focais aprovaram 320 verificações, incluindo integração real do host e cliente em loopback, reconexão, loot privado, cartografia, abrigo, aliados e reprodução das quatro versões da geografia. Relatório em `output/validation/t08/focal-summary.json`.
- T08 concluído em 2026-12-03. A regressão completa aprovou 93 suítes e 3.694 verificações de gameplay. Relatório em `.regression/results/20261203T170301.104377Z/summary.json`.

## T09 — Mercearia soviética

- O usuário respondeu “sim” em 2026-12-03 às quatro vistas no Godot. O recibo em `output/validation/t09/user-approval.json` vincula as capturas à cena original por SHA-256.
- A cena nativa `mercearia_sovietica.scn` passou de 258.463.269 para 121.046.120 bytes (−53,2%). O sidecar registra dimensões, geometria, hash e origem. A validação no Godot conferiu as malhas, os shaders, os pixels e mipmaps das texturas, os quadros-chave das duas animações da porta e as amostras WAV da campainha. Três das quatro vistas renderizaram pixel a pixel de forma idêntica. Na quarta, 0,007% dos canais RGB diferiram em até três níveis. A comparação está em `output/validation/t09/compact/comparison.json`.
- A mercearia entra no centro comercial nas campanhas criadas com a geração v5. O streamer valida o hash e pede a cena em segundo plano um anel de chunks antes da entrada. A cena fica em cache na sessão, e a instância com colisão acompanha seu chunk. Campanhas salvas em v1–v4 continuam a usar sua própria versão de geração.
- A regressão final aprovou as 93 suítes, com 66 verificações na integração de marcos e reprodução em rede nas cinco versões. O relatório está em `.regression/results/20261203T182553.175678Z/summary.json`.
- A cena e o sidecar foram copiados para `G:/Meu Drive/CommandDeck/Assets/3D/Mapas/Mercearia Soviética`. O SHA-256 de cada cópia confere com o arquivo do projeto.

## T10 — Passarela metálica

- O usuário escolheu usar o modelo aprovado sobre um curso estreito. A geração v6 coloca o GLB em escala original sobre um canal de 8 m de largura por 48 m de comprimento, em um lote livre na vila residencial.
- Duas rampas de 4 m ligam o chão ao tabuleiro a 0,80 m. O canal tem leito rebaixado e bloqueia a passagem fora da largura útil da passarela.
- A verificação de integração cobre posicionamento em 24 sementes, streaming e travessia física nos dois sentidos. Os testes mantêm as verificações da ponte e do vau do Rio das Pedras e exercitam saves e rede nas seis versões.
- T10 concluído em 2026-12-03. A regressão final aprovou 93 suítes e 3.811 verificações. Relatório em `.regression/results/20261203T215633.289437Z/summary.json`. A captura da campanha na semente 17321 está em `output/validation/t10/passarela-campanha.png`.
