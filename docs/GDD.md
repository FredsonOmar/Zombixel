# GDD Vivo — jogo godot 2

> **Fonte Única de Verdade (CommandDeck)** · Última atualização: `2026-12-03 19:51` (`CommandDeck Auto-Scan`)
> Todos os provedores (APIs, Google Gemini, Codex CLI, Claude Code, MCP Web e Antigravity) leem este documento e `docs/HANDOFF_LOG.md`.

## Visão Geral & Conceito
- **Título na Engine (Godot):** Zombixel
- **Cena Principal:** `res://cenas/principal/expedition_campaign.tscn`
- **Stack / Engine:** Godot
- **Branch Git:** `main`

### Resumo do README
# Zombixel — catálogo visual

## Organização do projeto

- `codigo/`: runtime separado por domínio; apresentação e iluminação ficam em `codigo/apresentacao/`.
- `dados/`: manifests, composição do mundo, catálogos de itens e perfis de iluminação versionáveis.
- `cenas/principal/`: entrada da campanha; `cenas/prototipos/`: inspeção e demonstrações.
- `assets/`: arte curada e metadados de aprovação; `ferramentas/`: catálogo, captura e importação fora do runtime.
- `testes/`: regressões recursivas; `.regression/`: executor central e relatórios isolados.
- `tools/`: apenas o importador que ainda é exigido por um `.import` existente.

O mapa de dependências está em `docs/main/ARQUITETURA.md`. Para trabalhar uma melhoria por vez, use os cartões de `docs/main/PLANO_DE_TAREFAS.md`.

## Abrir o catálogo

Dê dois cliques em **`Abrir catálogo visual`** (atalho real do Windows, `pythonw ferramentas/open_asset_catalog.py`). Ele verifica alterações **somente ao abrir** e abre uma janela própria do Microsoft Edge. O servidor somente leitura fica em `127.0.0.1`, numa porta livre, **apenas enquanto essa janela existe**. Fechar a janela ou encerrar/crashar o navegador encerra servidor e processo lanç

## Pilares, Mecânicas & Sistemas
- *(Preencha ou peça a qualquer IA com `/gdd` para documentar os sistemas e mecânicas principais do projeto.)*

## Estrutura de Pastas & Arquivos-Chave
- `.agents/` (skills/)
- `.hermes/` (plans/)
- `.perch/` (rules/, mcp.json, PERCH.md)
- `.regression/` (results/, state/, .gdignore, project.json, README.md)
- `assets/` (3d/, actors/, audio/, cartography/, materials/, referencias/)
- `cenas/` (principal/, prototipos/)
- `codigo/` (apresentacao/, combate/, inimigos/, interface/, jogador/, mundo/)
- `dados/` (audio/, iluminacao/, interface/, itens/, mundo/)
- `docs/` (context/, main/, .gdignore)
- `ferramentas/` (agricultural_grain_silo/, arched_metal_shelter/, bicycle_parking_shelter/, boarded_window_insert/, boat_launch_slipway/)
- `output/` (residential-interior21/, validation/)
- `references/` (commercial_office_tower/)
- `skills/` (project-context/)
- `testes/` (actor_animation_test.gd, actor_animation_test.gd.uid, ally_travel_coop_checks.gd, ally_travel_coop_checks.gd.uid, ally_travel_hud_checks.gd, ally_travel_hud_checks.gd.uid)
- `tests/` (smoke_test.gd.uid)
- `tools/` (importar_bloco_residencial.gd, importar_bloco_residencial.gd.uid)
- `.gitattributes`
- `.gitignore`
- `Abrir catálogo visual.lnk`
- `AGENTS.md`
- `Catalogo visual.html`
- `project.godot`
- `README.md`

## Decisões Técnicas & Regras Fixas
- Manter `docs/GDD.md` (ou `docs/PROJECT_CONTEXT.md`) e `docs/HANDOFF_LOG.md` atualizados ao finalizar marcos relevantes.
- Nunca quebrar convenções ou arquivos já estáveis sem registrar o motivo nesta seção.

## Estado Atual (O que já funciona)
- A campanha integra a previsão de sono e a interface de reparo do Abrigo, a navegação dos infectados e a presença e queda do personagem substituto. A revisão de gameplay passou em 110 de 111 suítes. A atualização do teste de custos, única falha nova, passou em 29 verificações isoladas.
- Em 25/12/2026, o titular aprovou a integração local das 24 revisões na main. A rodada 20261225T103808.744048Z passou em 111 suítes, com 10.997 verificações de gameplay. Os 301 arquivos LFS foram conferidos por SHA-256.
- O plano atual termina no T10. A geração v6 inclui o canal de 8 m com a passarela e as rampas na vila residencial. Os testes carregaram saves v1–v5 e confirmaram a reprodução em rede nas seis gerações.
- A cena compacta da mercearia foi integrada a partir da geração v5. A cena e o sidecar têm cópias verificadas por SHA-256 na biblioteca do CommandDeck.
- A regressão do T10 aprovou 93 suítes e 3.811 verificações. O relatório local está em `.regression/results/20261203T215633.289437Z/summary.json`.

## Próximos Passos & Pendências
- Avaliar o contraste do personagem à noite e conciliar separadamente os ajustes locais de Lia e da interface preservados em backup/pre-integracao24-20261225.
- Revisar separadamente os ajustes locais de realismo dos infectados e as 21 falhas herdadas nas sondas de navegação.
