# Fila de Tasks Paralelas — jogo godot 2

> Gerado automaticamente pelo **CommandDeck**. Para executar qualquer task, basta pedir à sua IA: *"faz uma task aberta"* (ou *"faz a TASK-001"*).

| Código | Peso | Status | Título | Branch | Issue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `TASK-001` | **Leve** | `merged` | Iluminação — legibilidade ao entardecer | `task/001-ilumina-o-legibilidade-ao-entard` | — |
| `TASK-002` | **Média** | `merged` | Água — material visual para o canal | `task/002-gua-material-visual-para-o-canal` | — |
| `TASK-003` | **Pesada** | `merged` | Vegetação — leitura e resposta da grama alta | `task/003-vegeta-o-leitura-e-resposta-da-g` | — |
| `TASK-004` | **Média** | `merged` | Personagem — leitura da caminhada do sobrevivente | `task/004-personagem-leitura-da-caminhada` | — |
| `TASK-005` | **Pesada** | `merged` | Assets do mapa — banco e jardineira para a vila | `task/005-assets-do-mapa-banco-e-jardineir` | — |

---

# TASK-001 — Iluminação — legibilidade ao entardecer

- **Projeto**: `jogo godot 2`
- **Peso / Complexidade**: **Leve**
- **Branch**: `task/001-ilumina-o-legibilidade-ao-entard`

## Objetivo
Produzir um ajuste incremental de exposição indireta, contraste ou sombras na campanha ao entardecer, a partir dos perfis já aprovados. Usar a travessia da passarela e a frente da mercearia da semente 17321 como pontos de comparação.

## Critério de Pronto (DoD)
Entregar diferenças mínimas nos perfis com comparação lado a lado de tarde e de noite, mesma câmera, hora e semente. Confirmar a leitura do personagem e da entrada. Registrar efeito observado no frame time. Manter a API do rig.

## Arquivos da Task (Escopo de Edição)
- `dados/iluminacao/campanha.tres`

## Arquivos de Contexto / Referência
- `AGENTS.md`
- `docs/GDD.md`
- `docs/main/ARQUITETURA.md`
- `docs/main/PLANO_DE_TAREFAS.md`
- `codigo/apresentacao/iluminacao/rig_iluminacao_3d.gd`
- `dados/iluminacao/residencial.tres`
- `testes/lighting_profile_checks.gd`
- `testes/lighting_runtime_checks.gd`

## Comando de Verificação
```powershell
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --headless --path . --fixed-fps 60 --audio-driver Dummy --script res://testes/lighting_profile_checks.gd
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --headless --path . --fixed-fps 60 --audio-driver Dummy --script res://testes/lighting_runtime_checks.gd
```

## Entrega
1. Trabalhe na branch `task/001-ilumina-o-legibilidade-ao-entard` (sem tocar na `main`).
2. Edite apenas os arquivos listados em **Arquivos da Task** para evitar conflito de merge.
3. Rode o comando de verificação (se informado) e faça `git add` + `git commit` na branch.

---

# TASK-002 — Água — material visual para o canal

- **Projeto**: `jogo godot 2`
- **Peso / Complexidade**: **Média**
- **Branch**: `task/002-gua-material-visual-para-o-canal`

## Objetivo
Preparar um material Godot de água com movimento discreto e contraste legível junto à passarela. Entregar uma cena isolada comparável à superfície atual. A futura ligação ao streamer fica com a integração do mapa.

## Critério de Pronto (DoD)
A cena de demonstração abre no Godot e mostra o material sob iluminação de dia e à noite. Entregar capturas com câmera fixa, informar parâmetros e custos de renderização observados. Limitar a entrega à apresentação da superfície.

## Arquivos da Task (Escopo de Edição)
- `assets/shaders/canal_surface.gdshader`
- `assets/shaders/canal_surface.gdshader.uid`
- `assets/materials/canal_surface.tres`
- `cenas/prototipos/agua_canal_preview.tscn`

## Arquivos de Contexto / Referência
- `AGENTS.md`
- `docs/GDD.md`
- `docs/main/ARQUITETURA.md`
- `docs/main/PLANO_DE_TAREFAS.md`
- `codigo/sistema/streamed_environment.gd`
- `codigo/mundo/streamed_materials.gd`
- `dados/mundo/passarela_metalica.gd`

## Comando de Verificação
```powershell
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --path . res://cenas/prototipos/agua_canal_preview.tscn
```

## Entrega
1. Trabalhe na branch `task/002-gua-material-visual-para-o-canal` (sem tocar na `main`).
2. Edite apenas os arquivos listados em **Arquivos da Task** para evitar conflito de merge.
3. Rode o comando de verificação (se informado) e faça `git add` + `git commit` na branch.

---

# TASK-003 — Vegetação — leitura e resposta da grama alta

- **Projeto**: `jogo godot 2`
- **Peso / Complexidade**: **Pesada**
- **Branch**: `task/003-vegeta-o-leitura-e-resposta-da-g`

## Objetivo
Refinar a resposta visual da grama alta à cápsula do personagem, com atenção à recuperação após a passagem e à estabilidade em grupos de até quatro atores. Usar a densidade atual como referência.

## Critério de Pronto (DoD)
Comparar uma passagem isolada e um grupo em cenário fixo, com o custo medido nos dois cenários. Verificar afastamento da cápsula e retorno ao repouso. Registrar os ajustes e resultados focais.

## Arquivos da Task (Escopo de Edição)
- `codigo/mundo/vegetacao/grass_contact_math.gd`
- `codigo/mundo/vegetacao/grass_contact_field.gd`
- `assets/shaders/grass_contact.gdshader`

## Arquivos de Contexto / Referência
- `AGENTS.md`
- `docs/GDD.md`
- `docs/main/ARQUITETURA.md`
- `docs/main/PLANO_DE_TAREFAS.md`
- `codigo/sistema/streamed_environment.gd`
- `codigo/jogador/campaign_actor.gd`
- `testes/grass_capsule_exclusion_checks.gd`
- `testes/campaign_grass_contact_checks.gd`

## Comando de Verificação
```powershell
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --headless --path . --fixed-fps 60 --audio-driver Dummy --script res://testes/grass_contact_math_checks.gd
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --headless --path . --fixed-fps 60 --audio-driver Dummy --script res://testes/grass_capsule_exclusion_checks.gd
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --headless --path . --fixed-fps 60 --audio-driver Dummy --script res://testes/campaign_grass_contact_checks.gd
```

## Entrega
1. Trabalhe na branch `task/003-vegeta-o-leitura-e-resposta-da-g` (sem tocar na `main`).
2. Edite apenas os arquivos listados em **Arquivos da Task** para evitar conflito de merge.
3. Rode o comando de verificação (se informado) e faça `git add` + `git commit` na branch.

---

# TASK-004 — Personagem — leitura da caminhada do sobrevivente

- **Projeto**: `jogo godot 2`
- **Peso / Complexidade**: **Média**
- **Branch**: `task/004-personagem-leitura-da-caminhada`

## Objetivo
Ajustar a leitura das poses e das transições da caminhada do sobrevivente na câmera isométrica, comparando as quatro direções. Restringir alterações à arte e aos metadados de animação.

## Critério de Pronto (DoD)
Entregar atlas ou ajuste de frames com evidência das quatro direções. O teste de animação cobre início, movimento, interrupção e volta ao repouso. Revisar os metadados compartilhados para preservar os clipes do infectado.

## Arquivos da Task (Escopo de Edição)
- `assets/actors/survivor_atlas.png`
- `assets/actors/survivor_atlas.png.import`
- `assets/actors/animations.json`

## Arquivos de Contexto / Referência
- `AGENTS.md`
- `docs/GDD.md`
- `docs/main/ARQUITETURA.md`
- `docs/main/PLANO_DE_TAREFAS.md`
- `codigo/jogador/campaign_actor.gd`
- `codigo/jogador/pixel_actor.gd`
- `testes/actor_animation_test.gd`
- `testes/capture_actor_motion.gd`

## Comando de Verificação
```powershell
& 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe' --headless --path . --fixed-fps 60 --audio-driver Dummy --script res://testes/actor_animation_test.gd
```

## Entrega
1. Trabalhe na branch `task/004-personagem-leitura-da-caminhada` (sem tocar na `main`).
2. Edite apenas os arquivos listados em **Arquivos da Task** para evitar conflito de merge.
3. Rode o comando de verificação (se informado) e faça `git add` + `git commit` na branch.

---

# TASK-005 — Assets do mapa — banco e jardineira para a vila

- **Projeto**: `jogo godot 2`
- **Peso / Complexidade**: **Pesada**
- **Branch**: `task/005-assets-do-mapa-banco-e-jardineir`

## Objetivo
Criar um banco e uma jardineira originais como peças reutilizáveis da vila residencial, coerentes com a mercearia e a passarela existentes. Preparar os assets para revisão em escala real antes da colocação no mundo.

## Critério de Pronto (DoD)
Entregar dois GLBs autossuficientes, fontes editáveis, dimensões em metros e pivôs alinhados ao chão. Validar materiais, importação no Godot e proposta de colisão. Mostrar as peças juntas com um personagem como referência de escala.

## Arquivos da Task (Escopo de Edição)
- `assets/3d/mapas/environment_3d/props_praca_vila/**`
- `ferramentas/props_praca_vila/**`

## Arquivos de Contexto / Referência
- `AGENTS.md`
- `docs/GDD.md`
- `docs/main/ARQUITETURA.md`
- `docs/main/PLANO_DE_TAREFAS.md`
- `docs/main/ASSET_INTEGRATION.md`
- `agents/skills/entrega-assets-3d/SKILL.md`
- `dados/mundo/landmark_manifest.json`

## Comando de Verificação
```powershell
python .regression/run.py --godot 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe'
```

## Entrega
1. Trabalhe na branch `task/005-assets-do-mapa-banco-e-jardineir` (sem tocar na `main`).
2. Edite apenas os arquivos listados em **Arquivos da Task** para evitar conflito de merge.
3. Rode o comando de verificação (se informado) e faça `git add` + `git commit` na branch.
