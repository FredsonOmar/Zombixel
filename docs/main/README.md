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
