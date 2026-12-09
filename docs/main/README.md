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
