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
| Geração de mundo | v4 — v4 acrescenta marcos; v1-v3 regeneram o mundo antigo sem marcos |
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
| Passarela metálica | **NÃO COLOCADA** — 9,4 m não atravessam o rio de 56 m; no vau, bloqueava a travessia a pé e reprovou `world_layout_checks` |
| Travessias livres de marcos | OK — invariante em `_clear_landmark_site()` e `_travessias_livres()` |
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
