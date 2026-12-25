# docs/main — reconstrução

## O que aconteceu

O `docs/main/` original foi perdido por completo em data desconhecida. Eram 346 referências
a ele espalhadas por `docs/context/HANDOFF.md`, `docs/context/JOURNAL.md` e
`assets/ASSET_CATALOG.md`, incluindo:

- GDD e checklist do projeto (criados em 2026-10-21, conforme o jornal)
- `docs/main/research/ZOMBIES_AND_HORDES.md` — a pesquisa de zumbis e hordas de
  Death Road to Canada que era o próximo passo sugerido no handoff
- `docs/main/WATER_TOWER_PRODUCTION.md`
- `docs/main/PEDESTRIAN_FOOTBRIDGE_PRODUCTION.md`
- `docs/main/COMMERCIAL_OFFICE_CHAIR_PRODUCTION.md`
- `docs/main/OVER_UNDER_REFERENCE.md`

Não havia cópia em nenhum outro lugar do projeto. O `.git` era um esqueleto vazio
(sem `HEAD`, sem `config`, sem objetos), então não existia histórico de onde recuperar.
Os recibos `user-approval.json` em `output/` que comprovavam as aprovações também
se perderam, e `output/` estava no `.gitignore`.

## O que esta reconstrução é, e o que não é

Estes documentos **não** são o conteúdo original. A intenção de design registrada
nele não é recuperável. O que está aqui é o estado atual **verificado em código**
em 2026-11-30, com caminho e linha para cada afirmação, mais o que o handoff e o
jornal preservam sobre decisões já aprovadas.

Onde o original tinha intenção de design (por que uma escolha foi feita, o que
estava planejado e nunca foi implementado), isso está marcado como **perdido** em
vez de ser reinventado. Não confundir reconstrução com restauração.

## Arquivos

- `GAME_DESIGN.md` — o jogo como ele existe hoje em código, com referências verificáveis
- `CHECKLIST.md` — estado das partes do projeto
- `ASSET_INTEGRATION.md` — a costura que liga a biblioteca de assets 3D aprovados à campanha
- `ARQUITETURA.md` — responsabilidade dos diretórios e dependências permitidas
- `PLANO_DE_TAREFAS.md` — cartões independentes, começando por iluminação

## O que mudou para não repetir a perda

- Repositório git reiniciado com commit baseline do estado atual (2026-11-30).
- `.gitignore` não ignora mais `.regression/` inteiro — o runner é versionado.
  Ignorar o runner foi o que permitiu ele quebrar na renomeação de diretórios de
  2026-11-19 sem que ninguém notasse.
- Recibos `output/**/user-approval.json` passam a ser versionados; renders e
  staging continuam ignorados.


## Coordenação das frentes paralelas (TASK-024, rodada 17)

**Inventário de 09/12/2026, não status de aceite.** Após `git fetch origin --no-tags`, a referência `origin/main` era `5d41b19`. A fila local `.cd-tasks/QUEUE.md` mantém 24 frentes abertas por decisão de processo; uma rodada concluída não encerra a frente. O plano T00–T31 da campanha principal tem numeração distinta de TASK-001–024 e não deve ser confundido com as issues.

Os números abaixo são um retrato dos commits locais à frente de `origin/main` e dos caminhos alterados desde o merge-base de cada branch. Não medem percentual de conclusão. "Local" indica que não havia ref remota correspondente após fetch (confirmada com ls-remote); não significa perda do trabalho. "Fora" usa comparação de caminhos com os padrões do cartão local, não uma avaliação de necessidade técnica. "Main" é a interseção com os caminhos pendentes na árvore principal (78 caminhos rastreados ou não rastreados e não ignorados). O retrato não inclui mudanças ainda não commitadas nos worktrees das tarefas.

| Task | Frente | HEAD observado | Commits | Caminhos | Fora | Main | Publicação observada |
|---|---|---|---:|---:|---:|---:|---|
| 001 | Iluminação | 4b6fa93 | 0 | 0 | 0 | 0 | Local; ancestral de main |
| 002 | Água | 8ffbbcb | 122 | 252 | 11 | 2 | Remota igual |
| 003 | Vegetação | 8cbf5d9 | 1 | 1 | 0 | 0 | Remota igual |
| 004 | Personagem | 4223c62 | 134 | 44 | 32 | 2 | Local |
| 005 | Assets do mapa | e9baab9 | 163 | 185 | 0 | 0 | Local |
| 006 | UI e menus | af28713 | 8 | 8 | 3 | 6 | Remota igual |
| 007 | Áudio | ac7229c | 7 | 129 | 1 | 1 | Remota igual |
| 008 | Infectados e IA | 80e78b2 | 8 | 25 | 13 | 0 | Remota igual |
| 009 | Combate e armas | 7f5a73d | 64 | 15 | 0 | 0 | Remota igual |
| 010 | Cartografia | 4b9fb97 | 7 | 3 | 0 | 2 | Remota igual |
| 011 | Câmera | ba3ad0c | 13 | 2 | 0 | 0 | Remota igual |
| 012 | Aliados e NPCs | 2a64d85 | 4 | 5 | 0 | 2 | Remota igual |
| 013 | Abrigos | 3c5025f | 39 | 2 | 0 | 2 | Remota igual |
| 014 | Sobrevivência | 30d9775 | 2 | 3 | 0 | 1 | Remota igual |
| 015 | Mundo e streaming | 648ce6b | 2 | 3 | 0 | 0 | Remota igual |
| 016 | Rede e coop | 4133fc3 | 65 | 5 | 0 | 0 | Remota igual |
| 017 | Campanha | 443cf4d | 12 | 5 | 0 | 3 | Remota igual |
| 018 | Prédios e interiores | f8d55a8 | 11 | 9 | 0 | 0 | Remota igual |
| 019 | Materiais | 12cda5d | 17 | 34 | 0 | 0 | Remota igual |
| 020 | Catálogo | 062795d | 10 | 9 | 0 | 7 | Remota igual |
| 021 | Pipeline 3D | ab2a854 | 2 | 3 | 0 | 0 | Remota igual |
| 022 | Regressão | 0f6f769 | 22 | 4 | 0 | 1 | Remota igual |
| 023 | Protótipos | 45885c4 | 14 | 7 | 0 | 0 | Remota igual |
| 024 | Design e documentação | 41aabb7 | 16 | 2 | 0 | 2 | Remota igual antes desta rodada |

### Pontos de integração compartilhados

Oito caminhos aparecem em mais de um diff de branch. Isso indica revisão conjunta, não conflito de merge confirmado.

| Caminho | Tasks |
|---|---|
| `codigo/sistema/expedition_campaign.gd` | 002, 004, 007, 017 |
| `codigo/jogador/campaign_actor.gd` | 002, 004, 008 |
| `codigo/sistema/streamed_environment.gd` | 002, 015 |
| `codigo/mundo/isometric_world_3d.gd` | 004, 023 |
| `testes/isometric_3d_test.gd` | 004, 011 |
| `testes/physical_map_hud_checks.gd` | 006, 010 |
| `.regression/run.py` | 004, 022 |
| `.regression/test_runner.py` | 004, 022 |

Revisar extensão de escopo nas TASK-002, 004, 006, 007 e 008 (60 caminhos somados fora dos padrões, inclusive testes). Não excluir testes nem descartar alterações por essa classificação. A TASK-005 também exige delimitação funcional com a TASK-002: os commits recentes tratam de transporte de espuma dentro de `assets/3d/mapas/`, permitido pelo cartão, mas potencialmente duplicado com a frente de água. Comparar funções, testes e objetivo antes de escolher integração. Não presumir equivalência pela nomenclatura.

### Ordem proposta de triagem (não ordem obrigatória de merge)

1. Preservar a main de trabalho e identificar alterações ainda não commitadas do T31, da fila e do catálogo; não fazer stash, reset, checkout nem commit coletivo da árvore de outro agente.
2. Confirmar publicação e ponto de retomada com responsáveis pelas TASK-004 e 005, que possuem commits locais sem branch remota observada; TASK-001 não tem commits novos em relação à main.
3. Revisar candidatas de escopo delimitado e sem sobreposição observada: 003, 009, 016, 018, 019 e 021. Cada uma ainda requer leitura de evidências, dependências reais e regressão; não se presume pronta.
4. Coordenar contratos antes de integrar os grupos compartilhados: 004/022 (runner), 002/004/007/008/015/017 (runtime), 004/011/023 (protótipos e câmera), 006/010 (mapa/HUD). Tratar 002/005 como revisão de possível duplicidade funcional.
5. Conciliar trabalho local da main nas TASK-012/013/014/020/024, além das interseções dos grupos anteriores. Rodar integração sobre uma revisão explícita em worktree próprio e preservar resultados por commit.

O próximo ciclo é atualizar este inventário com estado de publicação, alterações pendentes nos worktrees e evidências por HEAD, depois simular a integração de um candidato delimitado sem tocar nas branches produtivas. O status aberto da fila permanece até decisão do usuário.


## Triagem de evidências e integração simulada (TASK-024, rodada 18)

Retrato posterior ao inventário da rodada 17, em 09/12/2026, após fetch. A base remota continua `5d41b19`. Avançaram Água (`d655f4c`), Personagem (`5739996`), Combate (`4f1472d`) e a própria documentação (`afb816c`). A classificação é por revisão observada, não por porcentagem de conclusão.

### Estado das frentes e evidência encontrada

"Pend." conta linhas de `git status --porcelain --untracked-files=normal`; diretórios não rastreados podem aparecer agrupados. Não equivale à quantidade de arquivos. "Igual" indica igualdade de HEAD local e ref remota no momento do fetch. Os relatórios listados são os últimos `.regression/results/*/summary.json` encontrados em cada worktree; quando não contêm SHA, não comprovam o HEAD atual. A busca não foi uma auditoria de todos os logs focais, capturas ou evidências externas.

| Task | HEAD | Remota | Pend. | Evidência localizada / encaminhamento |
|---|---|---|---:|---|
| 001 | 4b6fa93 | Ausente | 99 | HEAD ancestral de main; alterações locais e diretórios de validação lighting/t09; preservar e revisar. |
| 002 | d655f4c | Igual | 1 | V124; diretório t09 não comprova rodada atual; revisar evidências e interfaces compartilhadas. |
| 003 | 8cbf5d9 | Igual | 24 | Simulação Git limpa; diretório t09 sem vínculo com HEAD; requer revisão visual e preservação do trabalho local. |
| 004 | 5739996 | Ausente | 1 | Mensagem de commit relata V46, 64/67 verificações angulares e três critérios pendentes; diretório V47 observado, ainda não auditado. Publicação e contratos físicos pendentes. |
| 005 | e9baab9 | Ausente | 6 | Diretório ripple-irregular-stream-v80 e diretórios do runner sem summary.json encontrado; investigar evidência, publicação e possível duplicidade com 002. |
| 006 | af28713 | Igual | 0 | Diretório task006-v31; falta conferir vínculo com HEAD e integração do HUD. |
| 007 | ac7229c | Igual | 0 | 20261209T181227.342874Z: falhou, 3.811 verificações, 93 suítes listadas; falha residential_mixed_leaf_profiles_checks. |
| 008 | 80e78b2 | Igual | 0 | 20261208T021419.070562Z: falhou, 3.884 verificações, 99 suítes listadas; falhas residential_mixed_leaf_profiles_checks e urban_runtime_test. |
| 009 | 4f1472d | Igual | 2 | Simulação Git limpa; diretório t09 sem vínculo com HEAD; preservar pendências e conciliar contrato de áudio com 007. |
| 010 | 4b9fb97 | Igual | 0 | Diretório t09; falta evidência vinculada ao HEAD e contrato mapa/HUD com 006. |
| 011 | ba3ad0c | Igual | 0 | Sem summary.json ou diretório de validação encontrado na busca; verificar evidência focal e contrato com 004. |
| 012 | 2a64d85 | Igual | 0 | Sem relatório encontrado na busca; conciliar runtime de aliados com main local. |
| 013 | 3c5025f | Igual | 0 | Sem relatório encontrado na busca; conciliar estado de abrigos com main local. |
| 014 | 30d9775 | Igual | 0 | 20261208T012346.110041Z: bloqueado, executável Godot indisponível, zero verificações. |
| 015 | 648ce6b | Igual | 0 | 20261208T012057.617079Z: bloqueado, executável Godot indisponível, zero verificações. |
| 016 | 4133fc3 | Igual | 0 | 20261208T112455.665344Z: bloqueado, executável Godot indisponível, zero verificações; simulação Git limpa. |
| 017 | 443cf4d | Igual | 0 | 20261208T023328.523851Z: bloqueado, executável Godot indisponível, zero verificações. |
| 018 | f8d55a8 | Igual | 0 | 20261207T225821.587952Z: bloqueado, executável Godot indisponível, zero verificações; simulação Git limpa. |
| 019 | 12cda5d | Igual | 0 | 20261208T023208.290963Z: bloqueado, executável Godot indisponível, zero verificações; simulação Git limpa. |
| 020 | 062795d | Igual | 0 | Diretório catalog-hardening; conferir testes e reconciliar catálogo com main local. |
| 021 | ab2a854 | Igual | 0 | Simulação Git limpa; 16/16 testes Python de contratos reproduzidos nesta rodada, sem Godot. |
| 022 | 0f6f769 | Igual | 0 | 20261208T023332.068376Z: bloqueado por orçamento de RAM, zero verificações; relatório seletivo de c92154d, árvore suja, não HEAD atual. |
| 023 | 45885c4 | Igual | 0 | Diretórios task23-urban e task23-survival; conferir evidência e contrato com 004. |
| 024 | afb816c | Igual | 0 | Rodada 17 documentada e publicada; rodada 18 em curso no momento do retrato. |

Resultado: 6 worktrees com pendências, 3 branches sem ref remota (001, 004 e 005), 9 relatórios recentes efetivamente lidos (6 bloqueados por executável, 1 por recursos, 2 com falhas). Nenhum desses nove relatórios comprova uma regressão integral verde do HEAD atual. A falha de folhas residenciais aparece em duas frentes e deve ser investigada contra a mesma baseline antes de atribuir causa. O GDD vivo registra o executável local Godot 4.7.2; a correção do caminho deve ser coordenada com 022, sem editar configurações de outras frentes.

### Simulação individual de candidatos

Executado `git merge-tree --write-tree 5d41b19 <HEAD>` (Git 2.56.1.windows.1), sem checkout, merge commit ou alteração de branch produtiva. As seis simulações retornaram código 0. Os IDs de árvore são evidência reproduzível pelos commits; não são commits de integração nem garantia de retenção de objetos inalcançáveis.

| Task | HEAD simulado | Árvore resultante |
|---|---|---|
| 003 | 8cbf5d9 | 85741b90848a95565f18edcf4c5a86dea83ed234 |
| 009 | 4f1472d | f039834ca90545ed2d60a340f9a99be859e591dc |
| 016 | 4133fc3 | 33f3257e09afe7a219564af454c0c1b58961e439 |
| 018 | f8d55a8 | 40c0a96f7b0a9254dd27be446bd5720efc516be9 |
| 019 | 12cda5d | 1ab74369386589c346db3826ee6a97efac3619be |
| 021 | ab2a854 | f964430e08d4c0a465edf7ce9a046c2d79a8cac8 |

Cada simulação parte apenas da main commitada, não inclui alterações locais nem as outras cinco candidatas.

### Primeira candidata: TASK-021

Escolhida por escopo delimitado (3 arquivos, ferramenta de auditoria GLB, testes Python e documentação de integração), HEAD publicado e worktree limpo. Da árvore simulada `f964430e...`, materializados somente 222 arquivos versionados necessários à reprodução: contrato do runner, testes, scripts de captura/validação, project.godot e cena de referência. Sem baixar assets LFS ou rodar engine.

Comando na cópia temporária: `python -m unittest discover -s ferramentas -p test_capture_transform_sync.py -v`, com PYTHONUTF8=1 e PYTHONDONTWRITEBYTECODE=1.

- 5/5 contratos de sincronização de captura.
- 5/5 contratos da ferramenta de seleção e execução física.
- 6/6 contratos de auditoria de GLB sintético.
- Total 16/16, 1,218 s, exit code 0. Cópia removida após execução.

Resultado: candidata à revisão de integração de ferramentas, não aprovada para merge final. Não houve teste de colisão, importação gráfica, asset real ou regressão geral. Não interpretar os 16 testes Python como gameplay.

Próxima rodada: testar a composição cumulativa dos candidatos em árvores Git isoladas, revisar referências cruzadas (especialmente áudio 007/009 e runner 004/022) e preparar a validação física da 021 usando o executável confirmado, após preflight de recursos. Manter os status da fila abertos.


## Integração cumulativa e contratos cruzados (TASK-024, rodada 19)

Base `5d41b19`, 09/12/2026. O combate avançou durante a inspeção: `508c9ce` no primeiro fetch e `a983fbe` na simulação cumulativa. Os resultados abaixo são restritos aos SHAs indicados, não ao HEAD móvel. Usados `git merge-tree --write-tree` e `git commit-tree` para representar cada etapa com dois pais, sem criar branch, mover ref, fazer checkout ou alterar o trabalho de outro agente. Os objetos sintéticos são descartáveis e não constituem publicação.

### Composição cumulativa de seis candidatas

| Ordem | Task | Revisão | Árvore resultante | Git |
|---|---|---|---|---|
| 1 | 021 | ab2a854 | f964430e08d4c0a465edf7ce9a046c2d79a8cac8 | Limpo |
| 2 | 003 | 8cbf5d9 | d6bd71e8d81a0ea47337c1f0666734165f01a05e | Limpo |
| 3 | 019 | 12cda5d | 7a55c019142ec84f9dcb20abca6931900985ab64 | Limpo |
| 4 | 018 | f8d55a8 | 4c28222dff8088bdef9f9f0980b4a26eb2825c9c | Limpo |
| 5 | 009 | a983fbe | 51b10fa9d26394b6a8dd7c13a0d9db0abfedaa76 | Limpo |
| 6 | 016 | 4133fc3 | 6bd50b90b91c299177540430f0b23e0304917c76 | Limpo |

Resultado: 67 arquivos, +18.295/-256 linhas em relação à base; `git diff --check` sem ocorrências. O commit sintético final é `fadc0067fa9c6491ba49084a1a4a26c0d739c060`. Não inclui main local, outras frentes ou alterações pendentes. Não houve validação de runtime.

### Simulações cruzadas

16 pares testados com `merge-tree`: 11 limpos e 5 com conflito textual. Mesmo um par limpo exige revisão semântica. As revisões de cada par são as da rodada 18, salvo 009 em `a983fbe`.

| Par | Resultado | Ponto de atenção |
|---|---|---|
| 007/009 | Limpo | Dois bancos de efeitos de combate; contrato de reprodução abaixo. |
| 004/022 | Conflito | .regression/run.py |
| 002/005 | Limpo | Possível duplicação de solver/espuma; não resolvida. |
| 006/010 | Limpo | Teste de mapa/HUD compartilhado. |
| 002/015 | Conflito | codigo/sistema/streamed_environment.gd |
| 021/022 | Limpo | Contratos Python reproduzidos abaixo. |
| 002/004 | Limpo | Ator e campanha. |
| 002/007 | Limpo | Atualização de água/áudio na campanha. |
| 002/017 | Conflito | codigo/sistema/expedition_campaign.gd |
| 004/007 | Limpo | Campanha. |
| 004/008 | Conflito | codigo/jogador/campaign_actor.gd |
| 004/011 | Limpo | Testes de câmera. |
| 004/017 | Limpo | Campanha. |
| 004/023 | Limpo | Mundo isométrico. |
| 007/017 | Conflito | codigo/sistema/expedition_campaign.gd |
| 002/008 | Limpo | Ator. |

### Fichas de resolução para as cinco colisões

- **004/022 (5739996/0f6f769):** a 004 exige Forward+ a 640x360 para `voxel_crowd_batch_checks` (leitura de buffer MultiMesh), sem headless. A 022 reestrutura execução sequencial, paralela, orçamento de recursos, checkpoints e diagnóstico. Não escolher o bloco antigo inteiro; transportar a exigência gráfica para a criação de comando nos caminhos relevantes do runner atual. Testar descoberta, argumentos, execução sequencial/paralela e preservação dos marcadores e contagens. Preservar o runner central.
- **002/015 (d655f4c/648ce6b):** duas regiões em `_refresh_positions`: invalidação de flood na troca de layout versus invalidação de cache por geração, e sincronização do render de inundação versus agendamento de prefetch. Preservar as duas responsabilidades; definir ordem após construir os chunks. Testar mudança de seed, versão e objeto de layout, cruzamento de chunk, água ativa/inativa e ausência de colisão/terreno obsoleto. Medir custo com água e prefetch juntos.
- **002/017 (d655f4c/443cf4d):** após recarga do mundo, a 002 instala o checkpoint de inundação e define `checkpoint_path`; a 017 protege o checkpoint original na recuperação e reinicializa autosave. Preservar instalação de água validada e seleção de novo caminho de recuperação sem sobrescrever o original. Testar save íntegro, corrompido, recuperação, autosave e roundtrip de água.
- **004/008 (5739996/80e78b2):** conflitos em membros do ator, inicialização dos infectados e transições de ataque. A 004 introduz visual voxel e fixação de direção do golpe; a 008 introduz perfil de ataque, steering, alvo e recuperação. Preservar contrato autoritativo de ataque e direção usada pela apresentação, sem duplicar cooldown, lunge ou dano. Testar ataque comum/especial, alvo inválido, réplica coop, interrupção, recuperação e sincronização da pose. Não resolver apenas concatenando os blocos.
- **007/017 (ac7229c/443cf4d):** na inicialização da campanha, atualização da ambiência disputa posição com a oferta de retomada do save. Preservar ambas e garantir que o áudio reflita o layout efetivo depois de carregar ou cancelar. Testar primeiro acesso, retomada, troca de seed, pausa e ausência de reprodução duplicada.

Os conflitos acima foram observados no resultado Git, não solucionados. Responsáveis precisam coordenar as alterações e novas regressões antes de integrar.

### Contrato de áudio 007/009

A 007 define `dados/audio/perfil_combate.gd` com barramento Combate, pool de 16, seis categorias de efeitos, três amostras por categoria, ganho e alcance; a integração em `expedition_campaign.gd` instancia ambiência e passos. A 009 implementa no próprio `campaign_combat.gd` três vozes 3D reutilizáveis com amostras de `assets/weapons/sfx/`, guarda de autoridade, distância de 32 m e limpeza de reprodução. O trecho de criação dessas vozes não atribui barramento Combate. Os bancos diferentes não causam conflito textual, mas disparo, golpe, impacto e recarga têm cobertura funcional concorrente. Não remover amostras nem ligar um segundo produtor sem definir evento único, seleção de amostra, roteamento, alcance e ciclo de vida. Preservar sons especiais de esquiva/contra-ataque e separar áudio cosmético do ruído de IA. Critérios: uma emissão por evento, sem duplicação host/cliente, vozes limitadas, pausa e término corretos, ganho/barramento verificáveis. A recepção de som em clientes deve ser verificada, não presumida pelo código autoritativo.

### Validação de contratos em árvores simuladas

Repetido o teste Python da 021 em dois conjuntos: árvore cumulativa de seis candidatas `6bd50b90...` e par 021/022 `41e3c5edea0e01041dff067224e7ead3fb1ff242`. Cada cópia extraiu 222 arquivos necessários, sem assets LFS. Comando `python -m unittest discover -s ferramentas -p test_capture_transform_sync.py -v`.

- Seis candidatas: 16/16, 0,843 s, exit 0 do unittest.
- Pipeline/runner: 16/16, 0,663 s, exit 0 do unittest.
- São 32 execuções de 16 contratos, não 32 testes distintos nem gameplay.
- O wrapper MCP retornou timeout após imprimir os dois resultados completos e `TEMP_CLEANED True` para ambas as cópias. A inspeção posterior confirmou ausência dos diretórios task024-r19-* e worktree documental limpo antes da edição.

As validações não executaram Godot, não demonstram os novos contratos gráficos da 004 nem a integração total do runner. Próximo ciclo: verificar cruzamento funcional 002/005, reproduzir falhas de folhas residenciais contra a baseline e/ou preparar validação focal em árvore própria com orçamento de recursos. Nenhum merge definitivo, fechamento de task ou mudança de prioridade de outra IA.


## Delimitação da água e dos efeitos superficiais (TASK-024, rodada 20)

Base `5d41b19`, 09/12/2026. Inspeção fixada em TASK-002 `408aa79` (V126, ref remota igual) e TASK-005 `e9baab9` (ref remota ausente após fetch). Respectivamente 262 e 185 caminhos alterados desde a base, interseção vazia. `git merge-tree --write-tree 408aa79 e9baab9` retornou 0 e árvore `97d8a7fc7b0e61f58fe1f5e0c8ee59f310749457`. Busca Git de referências cruzadas pelos prefixos de scripts de água/ondulações não encontrou ligação direta entre os dois conjuntos. Não implica ausência de dependências indiretas.

### Responsabilidades observadas

| Aspecto | TASK-002 | TASK-005 |
|---|---|---|
| Estado de água | campaign_flood_grid.gd: volumes, leito, faces, água/solo, sedimentos, drenagem e chuva | colecao_vila_ripple_compartments.gd: perturbações lineares locais sobre superfície certificada, sem autoridade de gameplay |
| Domínio e passo | DX=0,5 m, STEP=0,1 s, janela de até 16.384 células | MAX_SIDE=15, STEP=1/120 s, até 24 passos; profundidade de 0,005 a 0,25 m |
| Espuma | foam_mass é escalar visual vezes volume de água, não massa física; advecção e decaimento no modelo hidráulico | tracer cosmético limitado, retenção, maturidade, anisotropia, compactação e transporte por faces |
| Superfície | campaign_flood_stream_adapter.gd, campos de textura, chuva, umidade e reflexos; local_water_sim.gd também mantém protótipo de ondas local | colecao_vila_ripple_irregular_stream.gd, circulação, ondas, malha, espuma e prioridades de publicação; opcional, até dois trabalhos irregulares |
| Gameplay | sample_contact e contact_speed alimentam mobilidade quando habilitados; a chuva experimental avança apenas em solo sem rede ativa | declara explicitamente não escrever água ou colisão de gameplay |
| Persistência | campaign_flood_checkpoint.gd, envelope v1 limitado a 1 MiB, integrado ao save solo | colecao_vila_stream_save.gd, formato de preview v14 limitado a 64 KiB, identidade por seed, geração e manifesto; não substituir checkpoint de campanha |
| Integração atual | hooks em streamed_environment, expedition_campaign e campaign_avatar_context | streamer de demonstração de assets e validadores em ferramentas/assets_mapa |

A distinção é funcional: não são dois solvers intercambiáveis, mas existe concorrência de ondas/espuma e custo de apresentação. A 002 já exclui da janela hidráulica interseção com corpos de água nativos. Sua simulação não representa toda a rede hídrica do mapa. A 005 depende de uma superfície quase plana certificada: diagonal da região até 1,4 m, 2–15 células por lado, profundidade mínima 5 mm, mesmo chunk residente e diferença entre superfície local e plano de referência de no máximo 5 mm. A amostragem de profundidade não pode simplesmente ser interpolada de uma malha de 0,5 m e considerada certificação de obstáculos de escala menor.

### Evidência existente, lida nesta rodada

- TASK-002: os seis logs em `output/agua_preview_project/v126_review/` registram 18/18 (headless), 128/128 (perfil headless), 130/130 (Forward+), 18/18 (V125), 18/18 (V124) e 19/19 (V40): 331/331 verificações, sem marcadores de erro do motor encontrados. O README do commit V126 registra que a otimização permaneceu opt-in pela variabilidade de latência; ainda não garante prazo de 100 ms na janela máxima. Não são testes novos da TASK-024.
- TASK-005: últimos logs de teste headless e Forward+ encontrados em `output/validation/ripple-irregular-stream-v80/` mostram 128/128 e 130/130, zero falhas e sem marcadores de erro. Sem SHA registrado nesses logs; não atribuir automaticamente ao HEAD e9baab9. Incluem preservação de save/collision query, descarte no unload e teste do streamer de preview, não a campanha integrada.

### Reprodução focal independente da TASK-005

Extraídos diretamente de e9baab9 apenas cinco scripts: `colecao_vila_ripple_compartments.gd`, `colecao_vila_ripple_compartment_foam.gd`, `colecao_vila_ripple_compartment_circulation.gd`, `colecao_vila_ripple_compartment_particles.gd` e `validar_ripple_foam_adjacency.gd`. Projeto mínimo temporário com renderer Compatibility, executado no Godot 4.7.2 headless com `--script res://ferramentas/assets_mapa/validar_ripple_foam_adjacency.gd`. Não modifica o teste, não importa assets, não executa gameplay nem a regressão central.

Marcador FOAM_ADJACENCY_CHECKS=13 FAILURES=0, exit 0, sem erros de motor. Verificadas equivalência do transporte esparso, reutilização do cache, invalidação após alteração de topologia com mesma contagem, fluxos assinados, massas pequenas, conservação sem decaimento e fallback denso/não certificado. Cópia temporária removida.

| Densidade do tracer | BASE_US | INDEXED_US | Visitas indexadas | Visitas evitadas |
|---|---:|---:|---:|---:|
| 1% | 237 | 80 | 800 | 73000 |
| 10% | 244 | 114 | 7800 | 66000 |
| 25% | 259 | 173 | 19200 | 54600 |
| 100% | 327 | 330 | 0 | 0 |

Medição focal única, não comparar microssegundos do tracer local com latência do ciclo hidráulico V126. A 005 seleciona faces incidentes a células ativas, usa o índice apenas com topologia certificada e suporte de até 25%, e cai no caminho denso caso contrário. A 002 transporta água e tracers acoplados; não portar o índice sem preservar a ordem de transferência, fontes, infiltração, drenagem e ressuspensão. A equivalência em um modelo não prova equivalência no outro.

### Proposta de contrato de integração (ainda não implementado)

1. A 002 é candidata a autoridade única da água dinâmica da campanha; o terreno/mundo mantém corpos nativos e colisão. A 005 mantém responsabilidade por assets e efeitos locais opcionais. Não mover arquivos nem encerrar a frente 005; isolar a interface antes de portar componentes.
2. Adaptador somente leitura: oferecer identificador de região, revisão de topologia, limites XZ, superfície, profundidade em metros, fluxo quando disponível e máscara/apertura certificada de faces. Diferenciar estado seco, ausente, não residente e não certificado. Reutilizar sample_contact/render_snapshot quando adequados sem depender de nós de render para estado físico.
3. Respeitar os limites de certificação da 005 e o ciclo de vida dos chunks. Não ativar detalhe irregular em superfície inclinada, cruzando chunk, ou abaixo da profundidade mínima sem nova validação. Invalidar por alteração de layout, geometria, porta/obstáculo, secagem e mudança real de topologia; não só por contagem de faces.
4. Um produtor de espuma base por região. Se a 005 for habilitada, deve representar detalhe de alta frequência ou uma alternativa de render, sem somar massa física ou segunda espuma base. Não duplicar impactos, reflexos, instâncias ou timers; medir com recurso ligado/desligado.
5. Persistência do estado hidráulico na campanha; efeitos cosméticos transitórios reconstruíveis. Não misturar formato de save de preview com campanha. Coop: manter desligado o estado hidráulico não replicado; não introduzir física independente no cliente.
6. Comparar orçamento total de solver + atualização de campos + publicação local, com mediana/p95/máximo e custo de primeira construção. Ativação gradual sob orçamento, sem reduzir critérios de correção ou assumir que uma região pequena resolve o custo da janela grande.

| ID | Ensaio de integração proposto |
|---|---|
| WTR-01 | Desabilitado: mesmo estado hidráulico, save, mobilidade e aparência de referência. |
| WTR-02 | Região plana certificada: detalhe local único, sem dupla emissão de espuma/impacto. |
| WTR-03 | Secagem, superfície inclinada, obstáculo e alteração de topologia com mesma contagem: fallback ou reconstrução correta. |
| WTR-04 | Unload/reload, troca de geração e checkpoint: estado físico preservado, detalhe descartado/recriado sem vazamento. |
| WTR-05 | Chuva, sedimentos, drenagem e interação do ator/carrinho: sem escrita da camada visual em água ou colisão. |
| WTR-06 | Coop, pausa e encerramento: nenhum solver autoritativo adicional no cliente. |
| WTR-07 | Comparativo CPU/GPU e revisão humana no mesmo cenário, orçamento e resolução; incluir p95 e máximos. |

Próximo ciclo: revisar conflito da água com streaming e checkpoint à luz deste contrato; preparar uma fixture de integração somente leitura ou investigar a falha compartilhada de folhas residenciais contra a baseline. A rodada não modificou as TASK-002/005, não publicou a branch local 005 e não implementou o adaptador.


## Conciliação de água, streaming e checkpoints (TASK-024, rodada 21)

Base remota `5d41b19`, em 09/12/2026. Revisões fixadas: água `c0cd995` (V127), mundo/streaming `648ce6b` e campanha/checkpoints `443cf4d`. Novas simulações por merge-tree, sem alteração de refs produtivas:

| Par | Resultado Git | Árvore diagnóstica |
|---|---|---|
| 002/015 | Conflito em streamed_environment.gd, dois blocos | ca4c9069aacdbac1c5d78470032af6f41fddd22f |
| 002/017 | Conflito em expedition_campaign.gd, um bloco | 6dd3860e6ddcb88947b2371b254643307d465a83 |
| 015/017 | Limpo | 9ea30f963e98f48820266ed341bb5488f3a59d18 |

### Ficha de resolução 002/015 — ciclo de vida da inundação

A resolução candidata combina invalidação da inundação, invalidação do cache de terreno por seed/geração/identidade e, depois de construir os chunks necessários, sincronização do renderer da água seguida do agendamento de prefetch. A atualização de cutaways permanece no fim. O refresh forçado com layout inalterado não deve apagar o estado físico.

A inspeção encontrou um caso que não é resolvido apenas unindo as duas versões: `world_layout.generate()` altera seed e generation_version do próprio objeto. Comparar somente `flood_grid.layout != layout` não detecta isso, pois a referência pode continuar igual. O grid guarda leito e máscara construídos anteriormente, mas exporta seed e geração a partir do objeto atual. Portanto existe risco de manter dados de terreno antigos sob identidade nova.

Proposta testada em fixture: armazenar seed e geração no momento da instalação do grid, e verificar antes de reutilizá-lo. Usar campos locais derivados, não mudar formato do save nesta rodada.

```gdscript
if flood_grid != null and (flood_grid.layout != layout or flood_seed != int(layout.seed_value) or flood_generation != int(layout.generation_version)):
    disable_local_flood()
force = force or _seed != int(layout.seed_value) or _source != layout.get_instance_id() or _generation != int(layout.generation_version)
```

Depois da instalação válida, atualizar flood_seed/flood_generation; ao desabilitar, limpar o estado associado. O contrato ainda precisa cobrir alterações geométricas que mantenham seed, geração e identidade (por exemplo mudanças de topologia em runtime), e impedir export/tick de grid obsoleto antes de refresh. Nenhuma dessas extensões é presumida validada. Não criar segunda autoridade hidráulica.

### Ficha de resolução 002/017 — recarga e recuperação

A versão candidata mantém a validação do documento e do codec antes da troca de campanha. Preserva a sequência: desabilitar inundação antiga, trocar layout, atualizar objetos e streaming, instalar flood_candidate validado (ou vazio para legado) e só então aplicar o roteamento de checkpoint e reiniciar timers/aliados da 017.

Para recuperação, conservar a criação de caminho com sufixo aleatório em vez de atribuir incondicionalmente checkpoint_path ao arquivo carregado. A recuperação por backup, histórico ou favorito não deve sobrescrever a origem; um carregamento normal mantém seu caminho. A política de autosave terminal diferencia recuperação de save normal.

**Bloqueio semântico adicional:** na árvore de merge com conflito, `save_campaign` já emite envelope v3 quando há inundação, e `load_campaign` aceita v1–v3. Porém `_protect_checkpoint` (linhas 1782–1789 da árvore diagnóstica) ainda aceita apenas v1/v2 e valida aliados somente na v2. Assim, um save hidráulico v3 não pode ser protegido como favorito pelo fluxo atual. Isso é evidência de código, não falha reproduzida em campanha.

Proposta para a 017 em coordenação com a 002: compartilhar a validação do envelope entre recarga e proteção, sem afrouxar critérios. Exigir contagens exatas de campos (v1=4, v2=5, v3=6), validar autoridade, aliados para v2/v3, codec de inundação para v3 contra o layout candidato, rejeitar payload inválido antes de gravar o favorito, preservar os bytes originais quando válido e manter a regra de não sobrescrever favorito. Verificar também o catálogo, histórico, backup, intent e caminhos proibidos. A extensão de `_protect_checkpoint` não foi implementada nem executada nesta rodada.

### Ensaio focal da resolução candidata

Executado Godot 4.7.2 headless em projeto mínimo temporário. Extraídos diretamente de c0cd995 três scripts reais: campaign_flood_checkpoint.gd, campaign_flood_grid.gd e campaign_rain_shelter.gd. A fixture temporária reutilizou o corpo de `_refresh_positions` da árvore diagnóstica com os dois blocos reconciliados, e o trecho final da recarga da campanha com instalação da água e política de recuperação combinadas. Campos de identidade foram adicionados à fixture.

Limites: layout plano simulado, chunks representados por Node3D vazios, prefetch/renderer/roteamento de arquivos e outras operações de cena substituídos por stubs instrumentados. Codec, solver, serialização e rejeição de estados executados de verdade. Não houve instância da campanha, geração real de mundo, prefetch real, gravação de saves, teste de favorito, render gráfico, rede ou regressão central. A fixture não equivale ao patch completo dos arquivos produtivos.

| Grupo | Verificações | Resultado |
|---|---:|---|
| Streaming inicial, injeção e roundtrip real do codec | 3 | 3/3 |
| Refresh forçado, travessia e retorno com água preservada | 3 | 3/3 |
| Troca de geração/seed/objeto e rejeição no codec | 5 | 5/5 |
| Recarga normal, timers e recuperação de backup/favorito/histórico | 5 | 5/5 |
| Legado sem flood e payload malformado | 2 | 2/2 |
| Total | 18 | 18/18 |

Marcador `TASK024_WATER_CONTRACT_CHECKS=18 FAILURES=0`, exit 0, stderr vazio. Diretório temporário removido. O caso de refresh forçado verificou preservação do grid e acionamento das duas operações, e a travessia/reentrada verificou export_state idêntico. Os testes de recuperação verificaram política de caminho e estado hidráulico, não proteção efetiva de arquivos no disco.

### Portas restantes antes de aceitar

| ID | Cenário na integração real |
|---|---|
| WSC-01 | Gerar mundo real e atravessar fronteiras com água ativa, cache/prefetch e render sincronizados; medir latência acumulada. |
| WSC-02 | Trocar seed, geração e topologia; impedir tick ou export de estado obsoleto antes do refresh. |
| WSC-03 | Validar checkpoints v1/v2/v3, inclusive payload inválido sem mutação da campanha. |
| WSC-04 | Proteger v3 como favorito e rejeitar corrupção; recuperação a partir de backup, histórico e favorito com hashes dos originais inalterados. |
| WSC-05 | Verificar intent e falha de publicação de save; retomada, autosave terminal, legacy e nova campanha. |
| WSC-06 | Verificar que água experimental continua opt-in/solo, sem autoridade duplicada em coop. |

Próxima rodada: conciliar 004/022 (runner gráfico) ou investigar falha compartilhada de folhas residenciais; encaminhar estas fichas aos responsáveis na integração. Nenhuma branch de água, streaming ou campanha foi editada. Os conflitos permanecem abertos para implementação e validação real.


## Conciliação dos contratos gráficos e do runner (TASK-024, rodada 22)

Base `5d41b19`, em 09/12/2026. Revisões fixadas: personagem `92d532f`, regressão `0f6f769` e pipeline 3D `ab2a854`. A simulação `git merge-tree --write-tree 92d532f 0f6f769` retornou 1, árvore diagnóstica `abe9c3c3e3096b015fbe1d46102f98aa4feb3433`, conflito em .regression/run.py; .regression/test_runner.py combinado automaticamente. Nenhuma ref produtiva alterada.

### Resolução candidata 004/022

A 004 inclui `voxel_crowd_batch_checks`, que verifica transformações, fase VAT, capacidade, buffer MultiMesh e limites por leitura de dados do renderer. O runner da 022 só classifica prototype_checks como gráfico; a execução paralela é explicitamente restrita a suites Godot headless com nomes únicos. Não substituir o runner novo pelo bloco antigo da 004, nem remover essa barreira de paralelismo.

Em cópia isolada de 0f6f769 foram transplantadas somente duas alterações da 004:

```python
# descobrir_testes: manter os demais campos
"grafico": caminho.stem in ("prototype_checks", "voxel_crowd_batch_checks")
# criação de comando na execução sequencial
if suite["nome"] == "voxel_crowd_batch_checks":
    comando += ["--rendering-method", "forward_plus", "--resolution", "640x360"]
elif not suite["grafico"]:
    comando.append("--headless")
```

Manter importação headless, áudio Dummy, fixed-fps, argumentos após --, logs por tentativa, classificação dos resultados, isolamento e limites de recursos. Manter worker paralelo headless e a rejeição de seleção gráfica em jobs > 1, inclusive adaptativo, em vez de executar essa suite silenciosamente sem GPU. Planejar rodada integral sequencial ou lotes explícitos com escopos identificados; relatórios seletivos não equivalem a relatório integral.

### Evidência focal

O test_runner.py da árvore diagnóstica preserva o teste original da 004 e os testes da 022. Em projeto temporário com o candidato, oito testes selecionados do arquivo combinado passaram:

| Teste | Resultado |
|---|---|
| test_multimesh_usa_renderizador_real | OK |
| test_importacao_fria_tem_orcamento_explicito | OK |
| test_paralelo_isola_copias_perfis_e_preserva_falha | OK |
| test_diagnostico_repeticoes_preserva_falha_original_e_nao_duplica_contagens | OK |
| test_adaptativo_limites_de_ram_cpu_disco_e_dados_ausentes | OK |
| test_adaptativo_reavalia_lotes_e_bloqueia_restante_sem_ocultar_resultados | OK |
| test_erro_godot_nao_passa_com_codigo_zero | OK |
| test_json_nao_pode_ocultar_falha_emitida | OK |

Três testes adicionais da TASK-024 verificaram classificação, rejeição do paralelismo gráfico antes de spawn e comandos das duas tentativas (Forward+ 640x360, sem headless, logs distintos, falha original preservada, suite comum headless, prototype gráfico e cart --loaded). Na primeira execução de 11 testes, o teste adicional de retry falhou porque a fixture não emitia marcadores PASS/FAIL e newline junto do RESULT. Corrigida a fixture para o protocolo real, não o validador: os três adicionais passaram em 2,234 s. Assim há 11 testes distintos aprovados nas execuções concluídas, não uma execução integral verde. As chamadas de engine nos testes focais foram simuladas.

**Bloqueios observados:** tentativa da suíte Python inteira atingiu timeout de 65 s durante fixture Godot paralela; a tentativa mais ampla sem três testes real_godot atingiu timeout de 30 s em log de subprocesso. Não contabilizar resultados incompletos como aprovados. Windows reteve temporariamente arquivos de log abertos durante a limpeza; inspeção posterior não encontrou processos Python/Godot associados aos dois prefixos temporários, e os dois diretórios foram removidos. Não houve encerramento de processos de outras frentes. A execução real do runner e a leitura MultiMesh no GPU continuam pendentes. Não reduzir timeouts ou reservas para forçar resultado verde.

### Dependência transversal 021/004/022

A função `suite_command` de ferramentas/check_physical_scope.py na 021 usa o indicador grafico para omitir --headless, mas não acrescenta Forward+ e resolução 640x360 para o teste MultiMesh. Logo a classificação do runner é necessária, mas insuficiente para manter o mesmo contrato em execução focal.

Extraída a função exata por AST para prova de comando, sem executar engine. A versão atual omite --headless e também os argumentos explícitos do renderer. Uma extensão candidata que prioriza `suite.get("nome") == "voxel_crowd_batch_checks"` e acrescenta os mesmos argumentos passou em três verificações: comando MultiMesh, cart headless com --loaded, e override gráfico para cart. Propor uma política central de construção de comandos compartilhada por 021/022, com compatibilidade com fixtures antigas sem nome e sem forçar GPU no worker paralelo. Esses três checks são de argumentos, não de renderização.

| ID | Validação restante |
|---|---|
| RGC-01 | Aplicar a resolução acordada em 004/022 e repetir testes unitários integrais, sem timeout. |
| RGC-02 | Executar voxel_crowd_batch_checks real em Forward+ 640x360, comprovar leitura MultiMesh e conclusão com marcadores/contagens válidos. |
| RGC-03 | Testar CLI jobs>1 e adaptativo; separar explicitamente suites gráficas, preservar cobertura e logs de falha/bloqueio. |
| RGC-04 | Alinhar execução focal 021 com runner 022 e conferir paridade dos argumentos e renderizador real. |
| RGC-05 | Usar executável Godot confirmado por variável de ambiente/argumento e comparar relatório com revisão e recursos registrados. |

Próximo ciclo: conciliar 004/008 (visual voxel e ataque autoritativo dos infectados), ou investigar a falha residencial compartilhada. A rodada é documentação e prova focal de comandos; nenhum patch foi aplicado em 004, 021 ou 022.


## Conciliação de animação voxel e IA de infectados (TASK-024, rodada 23)

Base `5d41b19`, 09/12/2026. Revisões fixadas: personagem `92d532f` e infectados `80e78b2`. `git merge-tree --write-tree 92d532f 80e78b2` retornou 1, árvore diagnóstica `798b5f04ea3a46b502767731749f7b9eee50c7eb`. Conflito em codigo/jogador/campaign_actor.gd, três blocos. Não houve alteração de refs produtivas.

### Resolução candidata testada

| Bloco | Resolução em cópia temporária |
|---|---|
| Membros e auxiliares do ator | Preservar declarações de steering, combate, horda, intensidade e alvo da 008, seguidas de campos e auxiliares voxel da 004. |
| Inicialização | Inicializar attack_profile no ramo de infectado antes de coletar sprites legados e criar apresentação voxel; preservar feedback e auxiliares da 004. |
| Transição de ataque | Usar integralmente o bloco da 008: cooldown conforme perfil, alvo comprometido, direção normalizada com fallback de aim_direction, aim_at, lunge durante attack_pending e pausa de recuperação com steering resetado. Não manter um segundo caminho de ataque da 004. |

A 004 atualiza apenas facing no início do ataque, para não alterar aim_direction usado na percepção. A 008 já usa aim_at para comprometer direção e facing em conjunto, conforme seu teste de combate. A resolução mantém esse comportamento autoritativo da 008, em vez de acrescentar uma rotação de IA controlada pelo visual. A fase, o feedback e o suporte dos pés não devem escrever dano, recuperação, alvo ou temporizadores de gameplay. O teste não prova equivalência da percepção em todos os ângulos; verificar especialmente alvo agachado, zero offset e interrupções.

As durações ATTACK_DURATION do visual 004 coincidem com windup da 008 na revisão inspecionada: walker 0,70 s, runner 0,60 s, crawler 0,85 s, special 0,75 s. O impacto do runtime ocorre com attack_time <= 0,12 s. Evitar divergência futura entre constantes duplicadas; usar contrato de perfil somente leitura ou teste explícito de paridade. O codec de snapshot transmite facing, aim_direction, ataque pendente, relógio, estado e frame, mas não precisa transferir attack_target, steering ou fila de ataques para simulação local na réplica.

### Prova focal Godot 4.7.2

Extraídos 22 arquivos da árvore diagnóstica, incluindo os atlas reais, animações, scripts de ator/visual, IA, sessões e testes. Projeto temporário mínimo Compatibility, importação headless, `--fixed-fps 60 --audio-driver Dummy`. Apenas os três conflitos do ator foram resolvidos em memória e gravados no temporário; nenhum arquivo da branch foi alterado.

1. `testes/voxel_infected_checks.gd` original da 004: 853/853, exit 0, stderr vazio, marcadores RESULT e INFECTED RESULT com 853 checks e nenhuma falha. Abrange, entre outros, rigs, apoio no terreno, transições de representação, VAT, colisão preservada e retorno ao rig articulado no ataque; não é comprovação de render GPU, pixels ou qualidade visual final.
2. `testes/campaign_infected_combat_checks.gd` original da 008: 18 marcadores PASS, exit 0, mas SCRIPT ERROR por acesso a home.combat inexistente em TestWorld durante atualização do voxel do sobrevivente. **Execução inválida**, não contabilizada como aprovação. O código do jogo não foi alterado para mascarar os erros.
3. Repetição em outro projeto temporário com 19 arquivos: mesma resolução do ator, mesmos 18 critérios de combate, TestWorld acrescido de stub IdleCombat (dodge_remaining, reload_remaining e swing_remaining zero, mode idle), mantendo o visual habilitado. Foram adicionados três checks com o codec real de snapshot. Importação e execução com exit 0, zero erros de motor e stderr vazio.

| Grupo final | Verificações aprovadas |
|---|---:|
| Visual voxel, suporte, representação e transições (suíte original) | 853 |
| Combate dos quatro tipos, recuperação, esquiva, parede, interrupção e troca de alvo (fixture adaptada) | 18 |
| Snapshot, ausência de alvo/autoridade local e timer/dano não avançados na réplica (novos checks) | 3 |
| Total de checks nas execuções válidas | 874 |

A fixture de combate chama o callback enemy_attack e conta impactos; não mede dano real da campanha. Os três checks de snapshot executam o codec real, desativam física autoritativa na réplica e verificam pose/temporização, mas não simulam transporte de rede, latência ou reconexão. Ambas as cópias temporárias foram removidas após os testes. A execução inválida não foi contada novamente.

### Portas antes da integração efetiva

| ID | Critério |
|---|---|
| AVI-01 | Conciliar os três blocos nas frentes responsáveis e atualizar as fixtures da 008 para o contrato de apresentação 004, sem reduzir asserções ou ignorar erros. |
| AVI-02 | Rodar combate, navegação, memória, horda, intensidade e stress contra o ator combinado; checar percepção agachada, alvo coincidente e direção após interrupção. |
| AVI-03 | Conferir paridade entre perfil de ataque e fase visual, transições de dano/queda/levantamento e sprites de fallback; revisão gráfica Forward+. |
| AVI-04 | Reexecutar coop real com snapshots, entradas atrasadas, troca de alvo e cancelamento; nenhuma réplica aplica dano ou fila de ataque. |
| AVI-05 | Medir custo integrado de horda, steering, rigs e MultiMesh sem trocar os critérios de aprovação; regressão global isolada com runner conciliado. |

Próximo ciclo: conciliar 007/017, ambiência na inicialização e retomada da campanha, incluindo a compatibilidade 007/009 registrada na rodada 19. A proposta 004/008 foi ensaiada em projeto mínimo, não aplicada nas branches. A main e os worktrees das outras tasks permanecem preservados.


## Conciliação de áudio, retomada e combate (TASK-024, rodada 24)

Base `5d41b19`, 09/12/2026. Revisões fixadas: áudio `ac7229c`, campanha/checkpoints `443cf4d`, combate `de9a797`.

| Par | Resultado Git | Árvore diagnóstica |
|---|---|---|
| 007/017 | Conflito em expedition_campaign.gd, um bloco no final de _ready | 8ee0bdd0f51cd1f00fcc0b2da10f6c4287df5a27 |
| 007/009 | Limpo | 798d2fd43eceed009590fe7e9a21c9f3d936adbd |
| 017/009 | Limpo | 1e9d089b5347b5f2c6a4edab60a03ea5c8e3c910 |

### Resolução candidata 007/017

Preservar a criação única de LocalAmbience e LocalSteps antes do spawn, a aplicação do contexto inicial após o spawn/streaming e a oferta de retomada com STARTUP_SKIP_META, automatic_persistence e _developer_mode da 017. No bloco conflitante, manter ambas as ações, inicializando a ambiência antes da oferta de retomada. Não replicar os eventos cosméticos ou confundi-los com ruído autoritativo da IA.

Lacunas semânticas adicionais: a amostragem de contexto usa intervalo de 0,25 s e o listener acompanha o ator a cada tick. Depois de uma recarga bem-sucedida, o contexto pode permanecer temporariamente associado ao layout anterior. Os passos recebem uma condição de pausa que não inclui _startup_choice_pending nem _checkpoint_browser_open da 017. Não substituir essa condição por simulation_paused() integral: essa função retorna true em clientes não autoritativos e bloquearia indevidamente passos de apresentação.

Proposta: acrescentar argumento opcional force em _update_ambience, mantendo o listener e a proteção de contexto inválido. Bypassar somente a espera de 0,25 s quando force for true. Após confirmar a nova campanha/layout e recriar atores, atualizar a ambiência imediatamente e limpar acumuladores de passada por uma API de reset de passos (a fixture acessa _tracks diretamente, não é proposta de acoplamento produtivo). Em erro de load, preservar contexto atual e diálogo. Acrescentar os dois estados de modal à condição de pausa de passos, sem alterar a autoridade do host. A ambiência pode continuar como fundo durante a escolha; não gerar passos de uma campanha ainda não retomada. Testar política de cauda de sons já emitidos: limpar tracks não interrompe automaticamente os emissores em reprodução.

### Prova focal do ciclo de vida

Projeto mínimo temporário Compatibility, Godot 4.7.2, Dummy. Extraídos 64 arquivos reais (.gd, .wav, .tres) de ac7229c; a fixture usa os nós ambiente_campanha e passos_campanha reais, e o corpo de _update_ambience extraído da árvore diagnóstica com extensão force. Campanha, layout, atores e decisões de recuperação simulados; não há cena de campanha, saves reais, rede, UI ou escuta humana.

| Grupo | Resultado |
|---|---:|
| Contexto inicial e quantidade de nós | 2/2 |
| Diálogo, catálogo e retomada de tracking | 3/3 |
| Troca de contexto, relógio, listener e reutilização de nós | 3/3 |
| Apresentação cliente, pausa e teardown | 4/4 |
| Total | 12/12 |

AUDIO_LIFECYCLE_CHECKS=12 FAILURES=0; importação e teste exit 0, sem erros de motor. Confirmado cinco filhos de ambiência (quatro players e listener), 12 emissores de passos, atualização imediata em contexto urbano com água/noite, amanhecer no cliente e liberação dos nós. Os passos foram observados via tracking; não é teste de reprodução de passos sobre colisores reais.

### Banco de efeitos e configuração de importação

A 007 fornece 18 amostras, seis famílias com três variantes, barramento Combate, perfil de ganho/alcance e POOL_SIZE=16 como preparação; não tem produtor de eventos de combate ativo na campanha. A 009 já possui produtor: três vozes reutilizáveis por controlador (CombatAudio, ShotContactAudio, ReloadHandlingAudio), 13 amostras de assets/weapons/sfx, guarda de autoridade, alcance de 32 m e limpeza baseada no estado real de playback. A última revisão separa conclusão de recarga de ataque. Na criação de voz ainda não atribui bus Combate. O risco de duplicação é futuro ao conectar o banco 007, não prova de dupla reprodução atual.

O probe original combate_assets_probe.gd inicialmente produziu 20 PASS/18 FAIL em projeto mínimo que omitiu os .wav.import versionados. Os 18 FAIL eram critérios PCM; mixer passou nas seis famílias. A configuração original exige compress/mode=0 e não força conversão de taxa/mono/8 bits. Repetida a prova sem mudar critérios, com 39 arquivos (18 WAV, 18 .wav.import, perfil, mixagem e probe), importação limpa. Python wave confirmou 18/18 fontes mono, 16-bit, 24 kHz e duração >0,1 s; o probe original confirmou 38/38, incluindo formato importado, três variantes, ganhos/alcances e sinal em cada família. Exit 0, sem erros do motor. Não usar os 20/18 da primeira execução como regressão do banco, nem ignorar a dependência dos sidecars. Ambos os temporários removidos.

Picos do mixer Dummy na segunda execução: disparo -36,66, golpe -34,16, impacto -43,87, recarga -84,87, infectado -42,23, ataque_infectado -29,13 dBFS. A recarga ficou próxima do piso de detecção do probe (-100 dBFS); não ajustar ganho só com essa medição, nem confundir com qualidade perceptiva ou nível de saída final.

### Contrato proposto 007/009

Manter a 009 como produtor de eventos de combate e a 007 como fornecedora de assets/mixagem; escolher uma única amostra/voz por evento lógico, sem disparar a família genérica em paralelo com a específica. Preservar a distinção entre disparo e contato (dois eventos intencionais), recarga de abertura e conclusão, esquiva/perfeita, contra-ataque, empurrão e execução. Mapear famílias de infectado para eventos ainda sem produtor, mediante acordo com a 008. Não trocar a semântica de ruído de IA.

Avaliar encaminhamento ao bus Combate com perfil de ganho explícito: bus tem -5 dB e Master limiter; preservar balanceamento relativo e alcance, não simplesmente somar novos ganhos. Dimensionar pool por cena/quantidade de controladores, pois três vozes por controlador não equivalem ao teto global de 16. Replicação de eventos cosméticos em cliente requer contrato próprio, deduplicação e não iniciar dano/IA; a guarda de autoridade atual não demonstra playback remoto. Não implementar segundo produtor antes dessa validação.

| ID | Porta de integração real |
|---|---|
| AUC-01 | Inicialização normal, skip, escolha de retomar/nova campanha, cancelamento e erro sem contexto obsoleto. |
| AUC-02 | Carregamento real pelo diálogo e catálogo, seed/posição/minuto diferentes, backup/favorito/histórico preservados. |
| AUC-03 | Pausa/modal, teleporte, respawn, sessão cliente e teardown, sem passos falsos ou emissores vazados. |
| AUC-04 | Uma emissão por evento, sem mascarar disparo/contato ou abertura/conclusão, roteamento e teto de vozes. |
| AUC-05 | Co-op real, latência, deduplicação, ruído de IA inalterado, escuta humana e ganho/alcance. |
| AUC-06 | Importação fria com sidecars, formatos de samples e regressão integral em revisão estável. |

Todas as cinco colisões textuais da rodada 19 agora têm propostas de resolução ensaiadas parcialmente (rodadas 21–24). Não foram aplicadas em branches produtivas nem fechadas. Próximo ciclo: reauditar as 24 refs e evidências mais recentes, investigar a falha residencial compartilhada e consolidar a fila de bloqueios com donos e critérios de aceite. Nenhuma alteração fora dos documentos desta task.


## Reauditoria e fila de integração (TASK-024, rodada 25)

Inventário de 09/12/2026 após fetch, base remota e HEAD local da main `5d41b19`. Os SHA abaixo são os observados durante a coleta, não promessa de HEAD imutável: outros agentes continuam trabalhando. Escopo comparado com os padrões dos cartões locais .cd-tasks, por caminhos alterados desde merge-base; não é julgamento de autorização prévia. Sujeira é quantidade de linhas de status porcelain, inclusive não rastreados, não necessariamente quantidade de arquivos. Nenhuma edição em cartões ou worktrees externos.

| TASK | HEAD | Commits à frente | Remoto | Linhas locais | Caminhos alterados | Fora do cartão |
|---|---|---:|---|---:|---:|---:|
| 001 | 4b6fa93 | 0 | ausente | 99 | 0 | 0 |
| 002 | 2298b62 | 129 | igual | 4 | 266 | 11 |
| 003 | 8cbf5d9 | 1 | igual | 24 | 1 | 0 |
| 004 | 151f4a1 | 138 | ausente | 1 | 44 | 32 |
| 005 | e9baab9 | 163 | ausente | 6 | 185 | 0 |
| 006 | af28713 | 8 | igual | 0 | 8 | 3 |
| 007 | ac7229c | 7 | igual | 0 | 129 | 1 |
| 008 | 80e78b2 | 8 | igual | 0 | 25 | 13 |
| 009 | 76adc70 | 75 | igual | 0 | 15 | 0 |
| 010 | 4b9fb97 | 7 | igual | 0 | 3 | 0 |
| 011 | ba3ad0c | 13 | igual | 0 | 2 | 0 |
| 012 | 2a64d85 | 4 | igual | 0 | 5 | 0 |
| 013 | 3c5025f | 39 | igual | 0 | 2 | 0 |
| 014 | 30d9775 | 2 | igual | 0 | 3 | 0 |
| 015 | 648ce6b | 2 | igual | 0 | 3 | 0 |
| 016 | 4133fc3 | 65 | igual | 0 | 5 | 0 |
| 017 | 443cf4d | 12 | igual | 0 | 5 | 0 |
| 018 | f8d55a8 | 11 | igual | 0 | 9 | 0 |
| 019 | 12cda5d | 17 | igual | 0 | 34 | 0 |
| 020 | 062795d | 10 | igual | 0 | 9 | 0 |
| 021 | ab2a854 | 2 | igual | 0 | 3 | 0 |
| 022 | 0f6f769 | 22 | igual | 0 | 4 | 0 |
| 023 | 45885c4 | 14 | igual | 0 | 7 | 0 |
| 024 | f3f98f7 | 24 | igual | 0 | 3 | 0 |

23/24 branches com commits novos, 21/24 refs remotas iguais, 5 worktrees sujos (001/002/003/004/005), 5 cartões com 60 caminhos fora do escopo; main com 76 linhas locais. A 001 não tem commits novos desde seu ponto ancestral; 004 e 005 têm commits apenas locais. Não publicar outras branches nem limpar alterações. Os oito caminhos compartilhados da rodada 17 permanecem os mesmos. Evolução desde as provas focais: 002 V129 altera malha/renderer de contato e chuva, 004 altera levantamento diagonal em voxel_infected_visual.gd, 009 altera áudio seguindo ator e burst da esquiva. Revalidar provas contra os novos SHA; não transferir aprovação automaticamente.

### Nova simulação dos pares críticos

16 pares fixados nos SHA da tabela: 11 sem conflito textual, cinco com conflito (mesmos pares da rodada 19). Nenhum merge real, checkout ou movimentação de refs.

| Par | Exit | Árvore |
|---|---:|---|
| 002/004 | 0 | b22774d1b2d7d2a2ba3c24ba635fc887e2a86a71 |
| 002/005 | 0 | 67df327640f17d7a2942fbc4e0315714bc3a92ec |
| 002/007 | 0 | 4b0cd0a815d1235ad62628ee6b9d82aa08da17fa |
| 002/008 | 0 | 3799c063135760a53094bf9396d3127b4eeb896d |
| 002/015 | 1 | 7becfe8e94402f09d16e14395d239ca501efc580 |
| 002/017 | 1 | ad059f4cc6bed49590621d9cb70150ef03021910 |
| 004/007 | 0 | e66ff8eaa6b3e9b9415a2693e8d09c25cfcc8b95 |
| 004/008 | 1 | 540960ac8dea677b774a4260a0079a0df013cb8e |
| 004/011 | 0 | 2c105279a385ec32d8c2760368bc3ef09c33c7df |
| 004/017 | 0 | 1da1dc8fa996de05fbc7f4b0f4a0c59c5fa40b46 |
| 004/022 | 1 | 51c5b7ba0917e5884824faf54b895792a9664f96 |
| 004/023 | 0 | 7bd82e3745a6a70e17db610f2dee895e0ef518f1 |
| 006/010 | 0 | 915abcdf2482a23cda884964f95421edf1149c95 |
| 007/009 | 0 | c174d425e7708f8db1a8cf251fe978e6bef1fe5d |
| 007/017 | 1 | 132c3e7d7e3c0227b58bfc2cf61725057d7c3def |
| 021/022 | 0 | 41e3c5edea0e01041dff067224e7ead3fb1ff242 |

Os cinco conflitos seguem em streamed_environment.gd (002/015), expedition_campaign.gd (002/017 e 007/017), campaign_actor.gd (004/008) e .regression/run.py (004/022). As rodadas 21–24 fornecem propostas parcialmente validadas; não resolveram o Git nas branches produtivas. Nenhum novo conflito nos pares inspecionados; não equivale a testar todas as 276 combinações ou composição conjunta.

### Evidências centrais disponíveis

Últimos summary.json por data de modificação encontrados em nove worktrees e na main; ausência de resumo não significa ausência de validações focais. A maior parte não registra SHA ou escopo; não atribuir a HEAD atual. Não repetir contagens como novos resultados.

| Origem | Relatório UTC | Suites listadas / checks | Estado |
|---|---|---|---|
| main | 20261208T011254.198239Z | 94 / 3900 | Falhou ally_travel_perception_checks |
| 007 | 20261209T181227.342874Z | 93 / 3811 | Falhou residential_mixed_leaf_profiles_checks |
| 008 | 20261208T021419.070562Z | 99 / 3884 | Falhou residential_mixed_leaf_profiles_checks e urban_runtime_test |
| 014 | 20261208T012346.110041Z | 93 / 0 | Godot indisponível/inválido |
| 015 | 20261208T012057.617079Z | 93 / 0 | Godot indisponível/inválido |
| 016 | 20261208T112455.665344Z | 93 / 0 | Godot indisponível/inválido |
| 017 | 20261208T023328.523851Z | 93 / 0 | Godot indisponível/inválido |
| 018 | 20261207T225821.587952Z | 93 / 0 | Godot indisponível/inválido |
| 019 | 20261208T023208.290963Z | 93 / 0 | Godot indisponível/inválido |
| 022 | 20261208T023332.068376Z | 2 / 0 | Seletivo bloqueado por recursos; c92154d, sujo |

Godot 4.7.2 console confirmado no caminho C:/CommandDeck/tools/godot/Godot_v4.7.2-stable_win64_console.exe, usado nas provas focais anteriores. Configurar explicitamente o motor na execução, sem alterar configuração global. Telemetria do launcher console não deve ser tratada como pico total do processo do motor. Espaço livre C: observado 46.039.781.376 bytes no início, variável; não autoriza regressão integral simultânea. A falha antiga da main é desvio de aliado diante de infectado à frente, e a falha urbana da 008 é aplicação de dano por contato. São investigações distintas; a baseline local contém outras mudanças. Não presumir que a correção de folhas resolve esses casos.

### Causa reproduzida da falha compartilhada de folhas

Os logs de 007/008 têm exatamente a falha `exact reviewed profile and layout bytes`; os outros 16 checks da suite passaram em ambos. Nem 007 nem 008 modificam o teste, dados, cena ou recursos residenciais no diff desde a base. A asserção de FileAccess.get_sha256 exige bytes idênticos de duas fontes. Os blobs da base e os arquivos na main correspondem aos valores esperados:

| Arquivo | SHA-256 esperado e blob LF | LF / bytes | SHA-256 checkout CRLF |
|---|---|---|---|
| dados/mundo/mixed_leaf_profiles.json | fde08a7207b57777973e061c1bb30d6e2f385ccbc08822c383cf8acd8949ac80 | 626 / 13153 | 83d49ea4809c939dde53adee50377e69e0b2f65ee355235d04a707ed0f36b3b2 |
| dados/mundo/mixed_leaf_layout.json | 839654c6edae0d9cc3f834aa79005b01b3f950665c64e6b78a7ce3e1ed6838f6 | 78 / 2204 | fbb00c779d654fa68c108b827e1d225fdc4bfa1ad34c9d5bfa5e6203cdd32ba1 |

core.autocrlf=true, base .gitattributes sem regra nesses dois JSON. Em 23/24 worktrees (todos exceto 004) ambos os arquivos têm CRLF, e substituir somente CRLF por LF em memória produz exatamente os blobs esperados. Nenhum conteúdo semântico diferente observado. A 004 já corrige a causa no commit `58eecbf` e seus dois arquivos estão byte a byte corretos. Não inventar outra correção nem enfraquecer a asserção; coordenar incorporação específica da regra já existente da 004 com integração/022:

```gitattributes
dados/mundo/mixed_leaf_profiles.json text eol=lf
dados/mundo/mixed_leaf_layout.json text eol=lf
```

Reprodução em repositório Git descartável com os dois blobs reais, core.autocrlf=true: checkout sem regras converteu ambos para CRLF; adicionar regras equivalentes ancoradas na raiz, recriar os arquivos a partir do índice e verificar status produziu ambos exatos (i/lf w/lf attr/text eol=lf), sem diff de conteúdo. Em Godot 4.7.2 headless, probe mínimo com as duas chamadas FileAccess.get_sha256 retornou HASH_CONTRACT=true, exit 0, stderr vazio. Diretório temporário removido. Não foi executada a cena residencial completa; os relatórios históricos não têm cópia preservada de bytes/SHA da execução, então a reprodução demonstra a causa consistente com a falha, não a proveniência exata de cada log. Aplicar regra em integração acordada, recheckout somente desses arquivos em cópia limpa, verificar SHA e reexecutar a suite original sem alterar critérios.

### Fila de bloqueios priorizada (proposta de coordenação)

P0 bloqueia aceitação da integração; P1 bloqueia a frente/combinação indicada; P2 melhoria de cobertura ou experiência. Dono sugerido é coordenação, não atribuição ou mudança de issue.

| ID | Prioridade | Donos sugeridos | Bloqueio / condição de saída |
|---|---|---|---|
| B25-01 | P0 | integração + 004/022 | Transportar regra LF de 58eecbf sem incorporar toda 004; ambos SHA corretos em checkout limpo e suite residencial real aprovada. |
| B25-02 | P0 | 022 + 014–019 | Motor explícito, recursos e LFS suficientes; rerun de relatórios bloqueados com SHA, escopo e importação registrados. |
| B25-03 | P0 | 001/002/003/004/005 + integração | Preservar estados locais, obter SHA estáveis; autorização de publicação 004/005; tratar 001 separadamente (nenhum commit novo). |
| B25-04 | P0 | 002/004/006/007/008 + responsáveis | Acordar 60 caminhos fora de cartão, separar commits transversais ou obter aceite de escopo antes de merge. |
| B25-05 | P0 | 004/022/021 | Integrar runner gráfico e resolver timeouts sem relaxar critérios; RGC-01–05. |
| B25-06 | P1 | 002/015/017 | Reconciliar água/streaming/recuperação e envelope v3 protegido; WSC-01–06. |
| B25-07 | P1 | 004/008 | Reconciliar ator e fixtures de combate; AVI-01–05 na revisão atual. |
| B25-08 | P1 | 007/017/009 | Reconciliar áudio de retomada, passos e produtores; AUC-01–06, incluindo novas vozes ancoradas ao ator. |
| B25-09 | P1 | 012/008 + integração | Reproduzir falha de percepção do aliado na baseline estável e identificar se já foi corrigida no trabalho local, sem presumir. |
| B25-10 | P1 | 008 | Reproduzir urban_runtime_test de dano de contato contra baseline e revisão 008; preservar ataque comprometido. |
| B25-11 | P2 | 002/005 | Adaptador somente leitura e orçamento de detalhe; WTR-01–07. |
| B25-12 | P0 final | integração + usuário | Composição isolada de SHA acordados, regressão fria integral, inspeção gráfica/coop e aceite explícito; não fechar tasks automaticamente. |

Próxima rodada: prova focal do caso urbano comparando base e 008 ou preparação de um pacote de integração reproduzível para a correção de hashes (somente documentação/ensaio isolado nesta frente). Reavaliar fila quando os agentes publicarem novas revisões. Nenhuma alteração em main ou nas outras branches; 24 frentes continuam abertas.


## Diagnóstico do dano urbano e contrato de ataque (TASK-024, rodada 26)

Bloqueio B25-10. Base `5d41b19`, TASK-008 `80e78b2`, 09/12/2026. Fetch confirmou as duas refs; worktree 024 inicialmente limpo. O relatório 008 citado na rodada 25 registra falha de `urban_runtime_test` em "enemy contact applies damage". O teste original permanece idêntico nas duas revisões.

### Causa reproduzida

Em `codigo/inimigos/urban_infected.gd` da base, distância inferior a 18 e cooldown zero emitem imediatamente struck(10, global_position). A TASK-008 acrescenta verificação de linha de visão, alcance de 18, windup de 0,28 s, recuperação de 0,22 s e cancelamento de preparação ao receber dano. O impacto só ocorre ao zerar windup e se o alvo continuar visível e dentro do alcance. O teste original reposiciona o infectado a 12 unidades, zera cooldown, aguarda três frames e exige health == 90. Com física de 60 Hz, três frames correspondem a 0,05 s, insuficientes para o contrato novo. A presença de um inimigo próximo não implica dano imediato.

### Comparação isolada com a cena real

Extração de blobs das revisões fixadas, dependências de urban_street.tscn, scripts, atlas, JSON de animação, recursos urbanos, mixagem e sidecars disponíveis. Projeto temporário conserva entradas do project.godot, altera apenas cena principal para urban_street e renderer para Compatibility; Godot 4.7.2 headless, Dummy, --fixed-fps 60, perfil APPDATA/LOCALAPPDATA próprio. Nenhuma cena de campanha principal ou rede.

Na primeira coleta de 74/75 arquivos, a dependência dinâmica assets/ui/field_font.ttf não foi incluída e o HUD emitiu erros de recurso ausente. Apesar dos marcadores, as três execuções não são aprovadas. Repetição em novas cópias com 76/77 arquivos, incluindo a fonte e seu sidecar, importou sem erros. Os resultados válidos são:

| Revisão e teste | PASS / total | Exit | Erros |
|---|---:|---:|---|
| 5d41b19, teste original | 14/14 | 0 | Nenhum |
| 80e78b2, teste original | 13/14 | 1 | Apenas ERROR: FAIL enemy contact applies damage |
| 80e78b2, teste adaptado em cópia | 18/18 | 0 | Nenhum |

A última execução mediu windup_remaining de 0,24666666666667 s após três frames, equivalente a 15 ticks arredondados para cima. A asserção de dano permanece health == 90. Mantidos os outros 13 critérios originais (movimento, colisão, coleta, HUD, ataque do jogador, perseguição, conclusão, restart e derrota). O teste adaptado substitui apenas a antiga espera/asserção:

```gdscript
await frames(3)
check(game.player.health == 100 and remaining.windup_remaining > 0.0 and str(remaining.sprite.animation).begins_with("attack_"), "contact telegraphs without early damage")
var remaining_ticks := ceili(remaining.windup_remaining * 60.0)
await frames(maxi(0, remaining_ticks - 1))
check(game.player.health == 100, "no damage before windup expires")
await frames(3)
check(game.player.health == 90, "enemy contact applies damage after windup")
check(remaining.strike_time > 0.0, "recovery starts after impact")
await frames(10)
check(game.player.health == 90, "no repeated damage in recovery")
```

Isso acrescenta quatro critérios sem remover a exigência de dano. A proposta depende da semântica de sinal physics_frame e física fixa a 60 Hz; para runner com outras frequências, derivar ticks da configuração e testar a janela delimitada. A última asserção de health também pode ser influenciada pela imunidade do sobrevivente: para provar ausência de emissão duplicada, contar diretamente o sinal struck em teste adicional. O teste original da 008 não foi alterado na branch. Todos os quatro projetos temporários foram removidos.

### Condições de saída de B25-10

- [x] Reproduzir a baseline e a falha histórica com dependências completas.
- [x] Provar a hipótese de contrato temporal em cena urbana real, sem modificar lógica de gameplay.
- [ ] Acordar com 008 a atualização do teste no escopo transversal; incorporar 18 critérios, não simplesmente aumentar a espera e remover o teste de preparação.
- [ ] Acrescentar fixture de impacto com sinal contado, alvo fora do alcance, parede introduzida durante windup, cancelamento por dano e alvo removido; checar retomada/recovery e imunidade independentemente.
- [ ] Reexecutar regressão original da 008 após incorporar correção LF da rodada 25, sem ignorar os outros bloqueios.

Classificação: incompatibilidade entre teste antigo e alteração deliberada de tempo de ataque, comprovada para o cenário reproduzido; não significa que todas as regras de ataque ou a frente 008 estejam aprovadas. B25-10 passa de investigação para correção de teste acordada e validação adicional. Próxima rodada: investigar B25-09, desvio de aliado diante de infectado, separando baseline commitada de mudanças locais da main. Não houve alteração na main, em 008 ou nos cartões.


## Diagnóstico de percepção e desvio dos aliados (TASK-024, rodada 27)

Bloqueio B25-09. Base `5d41b196`, TASK-012 `2a64d85b`, 09/12/2026. O relatório histórico da main de 20261208T011254.198239Z falhou em "ally detours around a visible infected ahead even when another is closer to the side". A suite commitada na base tem seis critérios; o relatório tinha dez. A cópia local atual tem 12 critérios e alterações em runtime/ator/teste. Portanto o relatório não é evidência de execução do teste commitado nem da versão local atual. Leitura da main somente; snapshot dos bytes de codigo/sistema/ally_travel_runtime.gd com SHA-256 `e0f8b14b1c3bde1a9e6ec0b34da8e327fa69cb97bf19f6fc4fc3a248b34f081d`, confirmado inalterado ao final das provas.

### Causa e divergência de evolução

- Base: _avoid_infected escolhe somente o infectado visível mais próximo a menos de 11 m. Fora da zona de fuga, verifica apenas se o deslocamento desejado aponta para aquele infectado. Um segundo infectado à frente, mais distante que o lateral, fica ignorado. A fuga também pode apontar para outro infectado.
- 012: mantém a escolha do mais próximo, adiciona filtro de desnível, memória temporária da última ameaça e cautela por ruído. Não resolve sozinha a seleção de ameaça à frente.
- Main local: coleta todas as ameaças visíveis, considera qualquer ameaça à frente quando fora do raio de fuga, maximiza folga entre candidatos, usa teste físico de deslocamento, defesa se não há fuga e ameaça próxima. A implementação local não incorpora memória/cautela sonora da 012. Não é uma regressão comprovada da main commitada; é risco de perder funcionalidades da branch ao integrar.

### Comparação focal de métodos

Godot 4.7.2 headless, física a 60 Hz, projetos descartáveis e perfil isolado. Extraídos os métodos reais _avoid_infected, _steer_safe, _los e, quando presentes, _avoid_remembered_threat e _sound_caution. Fixture Node3D com CharacterBody3D, collider real do aliado, StaticBody3D para oclusão, raycast real e test_move real na versão que o utiliza. Layout passable sempre true; inimigos, callback de ruído e defesa simulados; não instanciada a campanha completa. As comparações imprimem resultados booleanos (exit 0 indica conclusão da fixture, não aprovação dos critérios).

| Cenário | Base | 012 | Main local | Composição proposta |
|---|---|---|---|---|
| Ameaça à frente apesar de outra mais próxima ao lado | FAIL | FAIL | PASS | PASS |
| Ameaça à frente ocluída, manter curso | PASS | PASS | PASS | PASS |
| Fuga lateral entre duas ameaças | FAIL | FAIL | PASS | PASS |
| Ameaça secundária ocluída, recuo permitido | PASS | PASS | PASS | PASS |
| Fuga de ameaça única visível | PASS | PASS | PASS | PASS |
| Desvio por memória de última ameaça | FAIL | PASS | FAIL | PASS |
| Cautela por ruído sem visão | FAIL | PASS | FAIL | PASS |
| Excluir ameaça em outro piso | FAIL | PASS | PASS | PASS |
| Total | 3/8 | 6/8 | 6/8 | 8/8 |

Os FAIL da base representam ausência de requisitos novos além do defeito alvo; não são oito critérios originalmente prometidos. Nenhum erro de motor nas execuções. No cenário do relatório, ameaça lateral em (8,5; 0; 0), ameaça à frente em (0; 0; -9,5), direção desejada (0; 0; -1). Base e 012 devolvem a direção original, enquanto a main local devolve aproximadamente (-0,5; 0; 0,866025). Na fuga entre ameaças opostas a 1,5 e 2,1 m, base e 012 devolvem (-1; 0; 0), e a local (0; 0; 1). São vetores de steering, não distâncias percorridas em campanha.

### Resolução candidata

Preservar _steer_safe e o levantamento de ameaças da main local. Preservar memória e cautela da 012: quando não há ameaça visível, primeiro avaliar _avoid_remembered_threat, depois _sound_caution; no ramo de fuga de ameaça dentro do alcance de visão, atualizar _threat_memory com posição do infectado mais próximo e THREAT_MEMORY_SECONDS. A prova usou esses dois transplantes mais os auxiliares da 012 sem mudar a geometria ou o algoritmo de ameaça à frente. COMPOSED_CHECKS=8 FAILURES=0, exit 0, stderr vazio, em projeto mínimo separado; ambos os temporários removidos.

A composição é de métodos, não merge integral do runtime. Antes de incorporar, conservar expiração e limpeza de memória/ruído na 012 e ciclos de vida/defesa/replica da main local; verificar callbacks de ruído, ausência de vazamento de IDs e ausência de conhecimento de inimigos ocluídos além da memória legítima. Considerar interação de nearest sight range com tipos distintos (não validada). Não sobrepor a 012 à main local nem descartar o trabalho de agentes.

### Condições de saída B25-09

- [x] Identificar a diferença de proveniência do relatório e a causa reproduzida no steering.
- [x] Confirmar, na fixture de métodos, que a versão local já contém solução do desvio e que a composição preserva memória/cautela.
- [ ] Aguardar SHA estável das mudanças locais; alinhar a integração da 012 e os hooks da 008, incluindo autoridade e eventos sonoros.
- [ ] Executar a suite ally_travel_perception_checks completa na campanha, com movimento real, e as suites de memória, audição, coop, defesa, residência e resgate. Registrar a revisão e não reusar os 8 checks como evidência integral.
- [ ] Validar barreiras reais, alturas, todos os tipos de infectado, alvos múltiplos, expiração de memória e pausa/reload.

B25-09 passa de investigação para composição acordada e validação completa. Próxima rodada: reexecutar o contrato residencial completo numa cópia isolada com a regra LF existente da 004, ou avançar no pacote de integração de infraestrutura caso o conjunto de assets não esteja disponível. Nenhuma branch alheia alterada.


## Validação integral da suíte residencial e hashes (TASK-024, rodada 28)

Bloqueio B25-01, 09/12/2026. Base `5d41b196`; regra de preservação LF já existente no commit `58eecbf` da 004, cujo HEAD observado no início desta rodada era `a606b962`. A prova usa a cena e o teste originais da base, não todas as mudanças da 004. As rodadas 25–27 permanecem registradas.

### Preparação reproduzível

Projeto descartável em output/validation da 024. Extração dos recursos residenciais versionados, incluindo glTF, binários, mapas de materiais, sidecars de importação, scripts e dados necessários. Resolvidas dependências literais recursivamente, mais a árvore completa de assets/residential_quality para os carregamentos dinâmicos das cinco espécies. A cena principal da campanha não foi carregada nem extraída com suas dependências LFS; o teste residencial apenas verifica o caminho configurado dela. Total de 225 arquivos antes da importação, 79 dependências literais (inclui a entrada do teste). Godot 4.7.2, perfil APPDATA/LOCALAPPDATA isolado, Dummy, headless, Compatibility e física fixa a 60 Hz.

Primeira tentativa: git archive com configuração padrão de autocrlf produziu JSON CRLF. A verificação de hash anterior ao teste interrompeu a preparação, sem iniciar Godot. Segunda: archive com core.autocrlf=false somente no comando, extração byte a byte dos dois blobs e regra LF no .gitattributes da cópia; importação tentou abrir a cena principal não extraída e emitiu erros apesar do exit 0. Essa importação não foi considerada válida. Terceira: mesmos recursos, cena residencial como main_scene somente durante importação; antes da execução da suite original, restaurado o caminho de campanha no project.godot. Nenhuma cena fictícia, nenhuma alteração no teste ou nas regras da vegetação.

Verificados os hashes exatos antes da importação final:

| Arquivo | SHA-256 |
|---|---|
| dados/mundo/mixed_leaf_profiles.json | fde08a7207b57777973e061c1bb30d6e2f385ccbc08822c383cf8acd8949ac80 |
| dados/mundo/mixed_leaf_layout.json | 839654c6edae0d9cc3f834aa79005b01b3f950665c64e6b78a7ce3e1ed6838f6 |

### Resultado da suíte original

`testes/residential_mixed_leaf_profiles_checks.gd`, sem editar as asserções. Importação 13,69 s, suite 19,99 s, exit 0 em ambas; RESULT kind=resource com 17 passed e failed vazio. Nenhum ERROR, SCRIPT ERROR ou Parse Error. Houve avisos de SSIL e SDFGI indisponíveis no renderer Compatibility, esperados para a execução headless; não são aprovação de iluminação gráfica.

| Verificação | Resultado |
|---|---|
| Jardim Mixed visível por padrão | PASS |
| Marcador canônico de conclusão | PASS |
| Quatro perfis e seis colônias | PASS |
| SHA-256 exatos dos dois JSONs | PASS |
| Geometria dos quatro perfis revisados | PASS |
| Batches, poses, mapas, UVs, materiais e limites | PASS |
| Sprays originais mantidos ocultos | PASS |
| Vinte copas originais mantidas ocultas | PASS |
| Seis batches originais de grama, 90.000 instâncias, mantidos ocultos | PASS |
| Helper canônico disponível | PASS |
| Reaplicação preserva identidade e conteúdo | PASS |
| Preparação inválida não muta cena | PASS |
| Caminho de campanha, input, câmera, casa, terreno, poste e ambiente | PASS |
| Reconstrução independente reproduz conteúdo exato | PASS |
| Variante Original selecionável | PASS |
| Variante Layered selecionável | PASS |
| Variante Sprays selecionável | PASS |
| **Total** | **17/17** |

Os três diretórios descartáveis foram removidos. O resultado complementa a reprodução de checkout da rodada 25 (regra LF sob core.autocrlf=true). Agora há evidência da suíte original inteira com os bytes corrigidos, não apenas do probe de hash. No headless, o contrato de buffers usa os metadados de upload CPU; não é leitura GPU, captura ou validação visual Forward+. Não prova regressão integral da campanha ou nova execução dos relatórios 007/008.

### Encaminhamento B25-01

- [x] Causa CRLF reproduzida e regra existente da 004 identificada (rodada 25).
- [x] Arquivos canônicos restaurados em cópia isolada; importação sem erros e suíte residencial original 17/17.
- [ ] Incorporar as duas regras específicas de LF de 58eecbf ao candidato de integração acordado, sem transportar alterações alheias à correção.
- [ ] Confirmar SHA após checkout real do candidato e repetir a suíte no runner integrado, com escopo e SHA registrados.
- [ ] Reexecutar relatórios 007/008 e regressão fria integral; manter falhas independentes B25-09/10 separadas.

B25-01 passa de prova focal para correção demonstrada em suíte de recurso completa, ainda pendente de adoção nas branches produtivas. Próxima rodada: preparar roteiro reproduzível de integração de infraestrutura B25-02/05 (motor explícito, importação fria, recursos e runner gráfico), com verificações leves em cópia isolada. Nenhuma alteração na main, nas outras branches ou nos cartões.


## Preflight de infraestrutura e protocolo de regressão (TASK-024, rodada 29)

Bloqueios B25-02/05, 09/12/2026. Base `5d41b196`, runner 022 `0f6f7690`, personagem 004 `a606b962`, pipeline 021 `ab2a8546`. A prova não substitui regressão integral, não modifica o runner produtivo e não inicia tarefas em worktrees alheios.

### Procedimento proposto para uma execução de integração

1. Escolher um SHA de integração estável e checkout isolado, com árvore limpa. Verificar git status --porcelain, git rev-parse HEAD, sparse checkout, arquivos necessários, recursos LFS materializados e sidecars versionados. Não completar sparse checkout, baixar LFS ou trocar configuração global de outras frentes sem acordo. Conferir os dois hashes botânicos (rodada 25/28); não confiar apenas em git status para a igualdade de bytes.
2. Validar caminho e versão do Godot 4.7.2 instalado em C:/CommandDeck/tools/godot. O fallback da Steam em .regression/run.py não corresponde a essa instalação. Usar --godot explicitamente; GODOT_EXE ou GODOT_BIN são alternativas. Não mudar ambiente global. Há executável principal e launcher console; o relatório de telemetria distingue o launcher, não mede a árvore inteira.
3. Reservar perfil APPDATA/LOCALAPPDATA temporário exclusivo para a execução, inclusive sequencial. O caminho customizado de user:// é compartilhado por padrão entre projetos se o perfil não for separado. Preservar perfis e saves existentes; remover apenas o perfil criado para a própria execução, após encerrar todos os filhos.
4. Estimar tamanho da cópia com estimar_copia do runner, confirmar RAM/disco/CPU e margem para importação fria. O tamanho lógico não inclui cache de importação nem overhead. A amostra inicial desta rodada mostrou 47.246.872.576 bytes livres em C: e 13.658.184 KiB de RAM física livre, variáveis. Não usar esses números como autorização para jobs paralelos. O modo sequencial verifica espaço lógico, não a mesma reserva adaptativa dos lotes; verificar recursos antes de iniciar. Não reduzir reservas/timeouts para obter aprovação.
5. Começar por seleção focal sequencial; só usar jobs > 1 para suítes Godot headless com nomes únicos, depois de conciliar classificação gráfica. Não misturar Blender nem GPU em lotes headless. Importação deve finalizar sem erro de motor, mesmo que exit seja zero. Não reaproveitar .godot ou antigos resultados.
6. Ler summary.json: status, código, escopo, completo, suites_descobertas/selecionadas, git.commit/sujo/sparse/estavel, motor_versao, importação, logs, contagens e diagnósticos. Exit 0 aprovado, 1 falhou, 2 bloqueado. Repetição diagnóstica não apaga a falha inicial. Execução seletiva não equivale à integral. Guardar relatório em local acordado, associando SHA e configuração.

Exemplo PowerShell, **somente dentro do candidato isolado** que já contém runner e recursos acordados:

```powershell
$engine = 'C:/CommandDeck/tools/godot/Godot_v4.7.2-stable_win64_console.exe'
if (-not (Test-Path -LiteralPath $engine -PathType Leaf)) { throw 'Godot ausente' }
& $engine --version
if ($LASTEXITCODE -ne 0) { throw 'Godot invalido' }
git status --porcelain
git rev-parse HEAD
python .regression/run.py --list-suites
# Antes das chamadas seguintes, preparar perfil temporario exclusivo e preflight de recursos.
python .regression/run.py --godot $engine --jobs 1 --suite residential_mixed_leaf_profiles_checks
# Apos reconciliar 004/022, em etapa grafica separada:
python .regression/run.py --godot $engine --jobs 1 --suite voxel_crowd_batch_checks
# Somente apos os gates anteriores e com recursos acordados:
python .regression/run.py --godot $engine --jobs 1
```

O perfil externo deve ser fornecido aos subprocessos sem substituir variáveis persistentes do usuário; a prova abaixo usa env local no Python. O comando integral é plano, não execução desta rodada. A seleção gráfica precisa ser incorporada conforme rodada 22; não executar o comando gráfico no runner 022 original esperando Forward+.

### Prova real do runner em fixture Git limpa

Criado projeto mínimo descartável com cena válida, SVG importável, JSON de hash conhecido e duas suítes de teste. Runner real 0f6f769 com as duas alterações candidatas da rodada 22 (classificação voxel_crowd_batch_checks e argumentos Forward+ 640x360 no caminho sequencial). Commit sintético da fixture `bdc83594c6c0d42001f1678d87596a3da04d60e6`, não commit do jogo. Perfil externo isolado, arquivos de relatório e estado ignorados no Git da fixture.

| Prova | Resultado |
|---|---|
| Executável inexistente, --suite smoke_checks | Exit 2, bloqueado, 0 checks, relatório seletivo final |
| --suite voxel_crowd_batch_checks --jobs 2 | Exit 2, erro explícito de seleção gráfica, sem execução |
| Godot explícito, --jobs 1 --suite smoke_checks | Exit 0, 1/1, relatório seletivo aprovado |
| Importação fria da fixture | Exit 0, 6,286 s, nenhum erro |
| Proveniência | SHA estável, origem limpa, sparse=false |
| Isolamento de user:// | Um marcador smoke.txt dentro do perfil exclusivo; origem sem mudanças |

A telemetria registrou 7.331.840 bytes de pico no launcher console, tanto na importação quanto na suíte. Esse valor **não** é pico de RAM do motor; não usar como custo real de importação nem como justificativa para elevar jobs. A prova confirma caminho do motor, importação e contrato de relatório, não desempenho/recursos de Zombixel. Projeto e perfil descartáveis removidos. Não repetidos os seis relatórios bloqueados 014–019.

### Lacuna adicional no protocolo JSON da 004/022

Inspeção de a606b962 confirmou três suítes: voxel_infected_checks, voxel_crowd_batch_checks e voxel_secondary_motion_checks imprimem um PASS/FAIL por check e RESULT com checks (contagem inteira) e failed (lista), sem passed. O runner 022 aceita normalmente lista passed/failed ou o legado ANIMATION RESULT. O formato da 004 não é ANIMATION e, mesmo com contagem exata e zero falhas, a conclusão é recusada. A implementação 004 anterior aceita o JSON com menos garantias; não substituí-la integralmente no lugar do validador estrito da 022.

Proposta de compatibilidade no ramo json de validar_saida: preservar igualdade exata de failed com os marcadores emitidos, aceitar checks somente se type(checks) is int e checks == quantidade de marcadores, exigir essa mesma consistência se checks vier junto de passed. Preservar lista passed quando presente e compatibilidade ANIMATION. A condição final já exige quantidade > 0, ausência de erros, zero falhas e código 0. Alternativa acordável: adaptar as três suítes para emitir listas completas, preservando os checks atuais. Não permitir RESULT apenas com failed vazio em teste comum, não aceitar bool como int, não ocultar erros ou contagens.

Prova por extração AST do método real 022 e extensão em memória: 16/16 casos de contrato (resultado esperado, não 16 logs aprovados). Casos: contagem válida, incorreta, bool, float, negativa, falha omitida, falha explícita, marcador duplicado, erro de motor, marcador ausente, lista legada, ANIMATION legado, lista com contagem inconsistente, zero checks, exit não zero e JSON sem contagem/lista. O runner original recusou a contagem válida; candidato aceitou somente os três formatos válidos e recusou todos os negativos. A lista com contagem incorreta antes passava; extensão exige consistência. Prova de parser, não GPU nem execução das suítes voxel atuais. As provas 853/853 da rodada 23 foram lidas diretamente, não validadas por esse runner.

### Próximas portas

- [x] B25-02: verificar motor real e demonstrar execução seletiva fria do runner em fixture limpa, com bloqueio explícito em motor ausente.
- [x] B25-05: demonstrar barreira gráfica em CLI e identificar/ensaiar compatibilidade de protocolo JSON da 004.
- [ ] B25-05: integrar classificação, argumentos e protocolo acordados em 022/004/021; repetir suíte Python integral e testes gráficos reais.
- [ ] B25-02: reproduzir preflight de cópia/LFS e reexecutar 014–019 em SHA estável, sem reservas relaxadas.
- [ ] B25-12: executar candidato conjunto, relatório integral e aceite humano.

Próxima rodada: preparar uma composição simulada mais ampla com as revisões atuais, verificando a aplicação das cinco soluções propostas e das regras transversais, sem mover refs de outras frentes. Caso não seja possível compor com segurança, registrar os conflitos cumulativos adicionais e preservar os estados locais.


## Composição conjunta simulada das 24 frentes (TASK-024, rodada 30)

Base `5d41b196e0e67afeba9ebe3e53d58634900606f5`, 09/12/2026. Fetch e coleta dos HEADs locais, sem incluir alterações não commitadas. Os SHA fixados abaixo são insumos de uma simulação técnica, não autorização de integração ou publicação dos agentes. 001 é ancestral da base; 004 e 005 possuem histórico local. A 024 está incluída até a rodada 29.

| TASK | SHA fixado |
|---|---|
| 001 | 4b6fa9304f238cdaf88b02eed9cd8257abfc14c3 |
| 002 | ae9f3ea184631442576242b4928ed9639b7a1336 |
| 003 | 8cbf5d9acbe2699e04944623457b8bdfd1ba7cd3 |
| 004 | a606b9628d70e8b3c670f7149a10feeae8fc5db9 |
| 005 | e9baab962b904b58a4d05c62d8e3c56c373a05d4 |
| 006 | ecee69a03cf0b41abc692cb0268f5168ac589bc7 |
| 007 | ac7229cf87cc49bd69a99c8bd7cf178604bafae1 |
| 008 | 80e78b2d9b6e3caaa0331434c461dab6c1634659 |
| 009 | c880a2a9e2e3cead8b8addc05cf09d34670c0dc8 |
| 010 | 4b9fb9759fa6e10106d5641cc87c6395327dca16 |
| 011 | ba3ad0c45695137cb06bcb1e5cadc9f4cfcfe9c5 |
| 012 | 2a64d85b23bd4302583d75bbb2ee714390c7f67d |
| 013 | 3c5025f1e2988a37a3c318c6e3420935d0cddf96 |
| 014 | 30d977566a2810cf2aa25976aa36032ebccbc54f |
| 015 | 648ce6b5791ab02ac5b6e0f267f7f69ac15c568f |
| 016 | 4133fc3b68b00f3e1e26b071c328097f10fefd82 |
| 017 | 443cf4d3a4a45db7c75e0d9d991e827d39b7b0b8 |
| 018 | f8d55a85849fbd8391f99d4631cffea777f4d568 |
| 019 | 12cda5d2df6f4fcba15e8a857c9c5d0c2e07f3c8 |
| 020 | 062795d562af898f09ef8536f896e31aad5651e2 |
| 021 | ab2a85465691201953d27f5aba2a14b6f786b10e |
| 022 | 0f6f7690351e1f6ef8d7ce5b3f88f1ad413f1a0a |
| 023 | 45885c4c0d99d20f6f8001fb8088588119192d00 |
| 024 | 5882ca094bee3477712ce61292f7b09417b03ce5 |

### Primeira passagem sem resolver conflitos

Ordem de merge-tree --write-tree: 021,003,019,018,009,016,010,011,012,013,014,020,023,006,015,017,007,008,022,004,002,005,024,001. A cada merge limpo, commit-tree com ambos os pais (exceto ancestral 001); nos três merges com conflito, manter o head anterior e adiar a frente completa, sem descartar blocos. Autor e committer sintéticos TASK024 simulation <simulation@example.invalid>, data fixa 2026-12-09T18:00:00-03:00; mensagens TASK024 r30 simulation seguidas do ID. Objetos locais sem refs.

21 passos limpos (20 frentes com commits novos e 001 ancestral), três adiados (007/004/002). Árvore parcial 51dd83423172a003597bd72073658928b1000df1, commit sintético 92dee621f5d52a00b95d14be441dbe6d58b56e7f, 330 arquivos alterados, +66844/-661. Nenhum conflito textual novo além dos cinco pares conhecidos. A composição pode conter incompatibilidade semântica mesmo em arquivos sem conflito.

### Segunda passagem: resolução em índice separado

Usado GIT_INDEX_FILE apontando a índice descartável, read-tree sobre cada árvore diagnóstica, hash-object -w dos textos resolvidos, update-index --cacheinfo, write-tree e commit-tree. Nenhum checkout ou movimento de refs. Mensagens TASK024 r30 resolved simulation seguidas do ID, mesma identidade/data.

| Frente | Árvore diagnóstica | Blocos | Árvore resolvida |
|---|---|---:|---|
| 007 | c875a8c60032b3026283fc47dad08a803884920f | 1 | b992f9d58bbc7be5f6b7581d98a01dcbb6d7364d |
| 004 | 492dd944e9b47686afaa5289e6c009f796ddf623 | 4 | d7635fec0a08ed1874ca376296055e390fc121d9 |
| 002 | 59a425d67b1892c416f52d598bbe5a3d05191c4d | 3 | e30a8f9f9ca0d72facb937b7c0e6fd742815735a |

Cinco conflitos por par, quatro arquivos distintos, oito blocos textuais resolvidos em sequência:

- 007/017: preservar atualização inicial de ambiência e oferta de retomada; acrescentar force para atualizar contexto sem espera e incluir os dois modais na pausa de passos.
- 004/022: conservar todo o bloco de execução/diagnóstico 022; classificação gráfica da 004 já combinada; acrescentar Forward+ 640x360 sequencial e validação estrita do JSON checks/failed (rodadas 22/29).
- 004/008: juntar declarações/auxiliares e inicialização dos dois lados; manter integralmente a transição de ataque 008 com perfil, alvo e recuperação.
- 002/017: instalar flood_candidate e manter caminho seguro de recuperação, timers e terminal; proteção de favorito aceita envelope 1–3 com contagem exata, autoridade, aliados e decode do flood v3. Atualizar listener e reset de passos depois do load bem-sucedido.
- 002/015: conservar invalidação de layout/generation e prefetch, sincronizar renderer após chunks; guardar seed/generation no momento de instalar flood e invalidar no refresh se divergem (não implementados ainda guards adicionais em export/tick).

Commit intermediário aa837c1c778b3382ee2aaea8100efc095e80b62a: 24/24 SHA ancestrais, 763 arquivos alterados, +159664/-692. Sem marcadores de conflito nos arquivos inspecionados. A regra LF da 004 já está presente em .gitattributes. A composição não incorpora a main suja, em particular a correção de aliados da rodada 27.

### Ajustes transversais na simulação

Em novo índice temporário sobre o commit intermediário: ferramentas/check_physical_scope.py recebe contrato explícito Forward+ 640x360 com nome opcional; passos_campanha.gd recebe reset_tracking() e expedition_campaign.gd usa essa API em vez de acessar _tracks; urban_runtime_test.gd recebe o teste de preparação/impacto/recuperação da rodada 26. Sem alteração na lógica de dano. Não ativada duplicação de banco de efeitos nem ligação de água cosmética, que dependem de contratos futuros. Mensagem do commit sintético: TASK024 r30 cross-contract simulation.

**Resultado final simulado:** commit `f490f1e4d7710078d616f79a1774f20b9dfac9cf`, árvore `77ea4aae66a82994b77ddaf0c9acd0739803de8f`, 763 caminhos alterados (+159678/-693); git diff --check exit 0; git merge-base --is-ancestor confirma 24/24 SHA fixados. Objetos sem referência permanente, sujeitos a coleta Git; não publicados, não confundidos com o commit de documentação da 024. Reproduzir com a ordem e os SHA fixados se necessário. Nenhuma autorização de integração inferida.

### Validação focal dos arquivos da composição

Extraídos run.py/test_runner.py diretamente do commit intermediário em diretório temporário. Oito testes unitários originais combinados aprovados em 15,113 s: MultiMesh renderer, orçamento de importação, isolamento paralelo, preservação de falha/retry, limites adaptativos, bloqueio de lote, rejeição de erro Godot e falha omitida no JSON. Mais cinco casos de parser (contagem válida, errada, bool, float, falha ocultada) aprovados. Chamadas de engine das fixtures simuladas, não execução real de campanha. O runner não mudou no commit transversal final. Três verificações do método suite_command final extraído por AST passaram: MultiMesh Forward+, cart headless --loaded, override gráfico de cart. Total 16 verificações focais distintas nesta rodada. Nenhuma suite Godot do conjunto foi executada. Todos os índices/cópias descartáveis foram removidos.

### Portas restantes

- [ ] Validar parse/importação e execução real do conjunto em candidato isolado com assets/LFS completos, perfil próprio e recursos acordados. Os 763 caminhos não são 763 arquivos validados funcionalmente.
- [ ] Incorporar a solução de aliados após revisão estável do trabalho local; preservar memória/ruído da 012 (rodada 27).
- [ ] Validar guards de identidade hidráulica antes de tick/export e demais WSC, AVI, AUC, RGC; adaptar fixtures reais 008 e contar sinais de impacto além da saúde. Não transferir aprovação dos ensaios anteriores para SHA novos.
- [ ] Resolver escopos, publicação e alterações locais B25-03/04 com os responsáveis; não publicar os objetos sintéticos ou integrar automaticamente.
- [ ] Regressão fria integral, GPU, coop, inspeção humana e aceite explícito B25-12.

Próximo ciclo: preflight estático e focal da árvore conjunta (dependências, LFS, parse dos contratos cruzados e testes leves que possam ser extraídos sem carregar toda a campanha); registrar bloqueios adicionais antes de sugerir execução integral. A única entrega persistente publicada nesta rodada é a documentação no escopo da 024.


## Preflight de dependências e compilação da composição (TASK-024, rodada 31)

09/12/2026. Objeto sintético da rodada 30 `f490f1e4d7710078d616f79a1774f20b9dfac9cf` disponível localmente, árvore `77ea4aae66a82994b77ddaf0c9acd0739803de8f`. Base remota ainda `5d41b196`. Após fetch, 002 `5f4a2d0f`, 004 `763ad746` e 009 `bee7c7bb` já avançaram em relação à composição; não atribuir resultados desta prova a esses HEADs. Nenhuma alteração em branches produtivas.

### Inventário estático

Leitura de git ls-tree -r -l -z e git cat-file --batch, sem checkout. Total de 6.126 entradas, 277.012.332 bytes lógicos dos blobs (inclui ponteiros LFS, não payloads).

| Verificação | Resultado |
|---|---:|
| Arquivos de texto examinados (.gd, .tscn, .tres, .gdshader, .gdshaderinc, .gltf, .godot) | 764 |
| Ocorrências de referências literais res:// com extensões de recurso reconhecidas | 1.839 |
| Destinos literais ausentes na árvore | 77 (114 ocorrências) |
| Referências formatadas com %, chaves ou wildcard, separadas da contagem literal | 12 |
| Destinos ausentes referenciados por codigo/, cenas/ ou dados/ | 0 |
| Ponteiros LFS / objetos distintos | 301/301 |
| Objetos LFS disponíveis com tamanho declarado | 301/301 |
| Objetos LFS com SHA-256 correspondente ao OID | 301/301 |
| glTF com URI relativa de buffers/imagens existente | 26/26 URIs em 6 arquivos |

Os 301 payloads LFS totalizam 1.225.365.604 bytes declarados. Leitura e hash de cada objeto na cache compartilhada .git/lfs/objects, sem download, materialização global ou mudança de configuração. Disponibilidade local não garante disponibilidade em outro computador/clone. A soma de blobs Git e payloads não equivale ao espaço de checkout/importação.

Dos 77 destinos ausentes, 58 são referenciados somente por testes (56 destinos da lista total ficam sob output/validation ou .regression/state; alguns são saídas de ferramentas/assets). Exemplos: checkpoints de fixtures, capturas, foreign.gd propositalmente inválido, diagnostic-house.png. Os outros 19 destinos têm referência em ferramentas/ ou assets/ (exemplos de projetos de inspeção: balcony_generator.gd, inspection.tscn, baseline05.glb, coating_install.gd e shaders históricos). Distribuição das 114 ocorrências: testes 63, ferramentas 46, assets 5. As quatro suítes que referenciam .regression/state criam seus diretórios. Não declarar 77 recursos produtivos faltantes nem criar placeholders. Classificar ferramentas por projeto de inspeção e entradas dinâmicas antes da regressão. A análise é lexical: não resolve UID, caminhos concatenados, dados carregados dinamicamente, dependências externas de GLB nem valida toda cena.

Prova de risco de importação: extraído o script real ferramentas/soviet_housing/balcony_access_doors10/access_doors.gd, que estende res://balcony_generator.gd, ausente na raiz. Editor headless em fixture mínima importou exit 0 sem erros tanto sem quanto com .gdignore nesse subdiretório. Assim, não foi reproduzido bloqueio automático de importação por esse script isolado; ainda não prova carregamento bem-sucedido da ferramenta ou de todo o projeto. Não adicionar .gdignore indiscriminadamente.

### Prova real dos scripts reconciliados e suite urbana

A partir da árvore sintética, selecionar cenas/principal/expedition_campaign.tscn, testes/urban_runtime_test.gd e dependências literais recursivas, recursos de atores, UI, áudio/urbano e sidecars. Usar blobs exatos por cat-file --batch, profile exclusivo APPDATA/LOCALAPPDATA, Godot 4.7.2, headless Compatibility, Dummy. Não instanciar a campanha principal; manter o caminho configurado. Primeira extração de 407 arquivos (406 dependências mais project.godot) omitiu binário externo searsia_lucida.bin do glTF, causando erros de importação apesar de exit 0. Os marcadores positivos posteriores dessa tentativa não são a prova final.

Repetição independente: 468 arquivos da composição, com toda a árvore de plantas residenciais, validação de 26/26 URIs relativas na cópia, importação fria e testes sem alteração do código ou das asserções do objeto sintético. A única alteração de configuração da cópia é Compatibility para a execução headless. Resultado final:

| Etapa | Exit | Tempo observado | Resultado |
|---|---:|---:|---|
| Importação fria do subconjunto | 0 | 14,72 s | Sem erros |
| --check-only expedition_campaign.gd | 0 | 0,97 s | Sem erros |
| --check-only campaign_actor.gd | 0 | 0,59 s | Sem erros |
| --check-only streamed_environment.gd | 0 | 0,85 s | Sem erros |
| --check-only passos_campanha.gd | 0 | 0,40 s | Sem erros |
| urban_runtime_test.gd --fixed-fps 60 | 0 | 0,49 s | 23/23, failed vazio, sem erros |

O teste urbano da composição contém cinco critérios adicionais de outras frentes em relação à prova da rodada 26, além dos quatro novos critérios de windup/recuperação já incorporados ao candidato. Todos os 23 passaram, incluindo impedimento de retorno precoce, dano após preparação, cancelamento de melee ao concluir, proteção de estado terminal e restart após derrota. Não é prova de ataque 3D da campanha principal, coop ou GPU.

A compilação check-only confirma que as quatro fontes conciliadas e dependências de parse disponíveis foram aceitas pelo Godot nessa cópia; não prova caminhos dinâmicos, inicialização da campanha, streaming/LFS completo, layout, runtime de checkpoint, execução de todos os scripts ou regressão fria integral. Todos os três projetos temporários foram removidos, e git diff --check da composição permanece exit 0.

### Encaminhamento

- [x] Confirmar existência e integridade de todos os 301 objetos LFS locais; verificar URIs de glTF versionados.
- [x] Mapear referências literais e separar recursos gerados de projetos auxiliares; nenhuma ausência literal em codigo/cenas/dados detectada pelo scanner.
- [x] Importar subconjunto com dependências reais e check-only dos quatro scripts reconciliados; urban_runtime 23/23 no SHA simulado.
- [ ] Instanciar a campanha real em candidato isolado com assets dinâmicos, LFS, fontes e sidecars completos, perfil separado e orçamento de recursos; revalidar HEADs novos e preservar estados locais.
- [ ] Executar suites cruzadas de áudio, água, checkpoint, ator e streaming sobre composição atualizada; não misturar resultados da V30 com os HEADs de hoje.
- [ ] B25-03/04/12: acordo de escopo, publicação e regressão integral, GPU/coop e aceite.

Próxima rodada: ensaiar a inicialização e os contratos cruzados de campanha na composição, começando pelo menor conjunto de dependências de runtime real que permita execução sem placeholders. Se o custo ou recursos impedirem, registrar os bloqueios e executar apenas as suites focais viáveis. A documentação é a única alteração persistente nesta branch.
