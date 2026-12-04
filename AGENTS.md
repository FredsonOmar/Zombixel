# Agent Guidelines

- If implementation is ambiguous, or you suspect the engine already provides a relevant system but are unsure, check the engine's official documentation before coding.
- Avoid overengineering: do not build complex systems or speculative abstractions unless requested or confirmed as necessary. Prioritize working behavior, clear semantics, and readable code over “clean architecture” within a system. Keep separate systems decoupled so they can be refactored, tested, and debugged independently.
- Do not silently swallow errors. Surface failures clearly so they can be diagnosed and fixed.
- Prioritize UX, cohesion, and clear visual feedback in every implemented system. Never use placeholder layouts or menu structures; placeholder assets are acceptable, placeholder layout is not.

## Regressão automatizada

- Leia `.regression/README.md`. O contrato para o executor central está em `.regression/project.json`; não crie watcher ou agendamento paralelo.
- Mantenha regressões de gameplay em `testes/*_test.gd` ou `testes/*_checks.gd`, preservando critérios e marcadores finais; cubra entrada/ação, progresso, conclusão e reinício.
- Antes de alterar o runner, observe um teste RED e confirme GREEN com `python .regression/test_runner.py`. Depois rode `python .regression/run.py` para alterações em scripts, cenas, configuração ou assets.
- Não altere gameplay apenas para tornar os testes verdes. Registre falhas herdadas, bloqueios de dependência e defeitos de infraestrutura separadamente.
- Nunca aprove zero verificações, término sem marcador ou `SCRIPT ERROR`/erro real do Godot, mesmo com exit code 0. Não conte testes do runner, capturas ou recursos como prova de gameplay; headless não é aceitação visual/humana.
- Preserve os arquivos existentes, saves e relatórios históricos; use a cópia isolada criada pelo runner. Não execute geradores de arte na regressão automática.
- Mantenha `dados` em `watch.include` e na cópia isolada. Separe dados de apresentação/gameplay de código; siga `docs/main/ARQUITETURA.md` e execute um cartão de `docs/main/PLANO_DE_TAREFAS.md` por vez.
- Mantenha `assets` em `watch.include` e exclua `.godot`, outputs, cache, resultados e estado temporário. Mantenha handoff e jornal sujeitos à aprovação explícita do usuário, conforme `skills/project-context/SKILL.md`.


## Entrega de Assets 3D e Skills Vivas (CommandDeck)

- **Entrega de Assets 3D (entrega-assets-3d)**: Leia .agents/skills/entrega-assets-3d/SKILL.md sempre que finalizar, entregar ou limpar modelos 3D, peças reutilizáveis ou texturas PBR. Copie arquivos finais validados (GLB/FBX/texturas) para G:\Meu Drive\CommandDeck\Assets\ com verificação por hash, renderize/valide em Blender/Godot e só remova arquivos temporários/supersedidos via Lixeira após confirmar todas as referências em .tscn/.gd/.tres.
- **Skills Vivas (living-skills)**: Ao implementar mecânicas reutilizáveis novas neste projeto, pergunte ao usuário se deseja salvar como Skill Viva; ao modificar scripts vinculados a uma Skill Viva existente, execute python C:\CommandDeck\tools\living-skills\living_skills.py sync <slug> --note "...".

<!-- COMMANDDECK-CONTEXT:START -->
## Contexto Compartilhado CommandDeck (jogo godot 2)

Este projeto usa uma **Fonte Única de Verdade** compartilhada entre todos os provedores (Codex, Claude, Gemini, APIs, MCP Web e Antigravity):
- **GDD / Contexto Vivo:** `docs/GDD.md` — leia antes de grandes decisões ou mudanças arquiteturais.
- **Diário de Passagem de Bastão:** `docs/HANDOFF_LOG.md` — leia as entradas recentes ao retomar trabalho vindo de outra IA.
- **Regra de sincronização:** ao concluir um marco importante, atualize `Estado Atual` e `Próximos Passos` em `docs/GDD.md` (ou via tool MCP `commanddeck_project_context_update`).
<!-- COMMANDDECK-CONTEXT:END -->

<!-- CD-DISPATCH:START -->
## Fila Automática de Tasks Paralelas (CommandDeck Multi-IA)

Este repositório mantém uma fila viva de tarefas paralelas em `.cd-tasks/QUEUE.md` (espelhada também nas GitHub Issues com label `ai-task`).

Quando o usuário pedir algo como **"faz uma task aberta"**, **"pega a próxima task"**, **"faz uma task leve/pesada"** ou **"faz a TASK-XXX"**:
1. Leia `.cd-tasks/QUEUE.md` (sem precisar escanear o resto do repositório).
2. Escolha a task `open` solicitada (ou a primeira disponível compatível com o peso pedido).
3. Faça `git fetch` e `git checkout <branch>` da task (ou trabalhe na pasta do worktree indicada) — **nunca** edite diretamente na `main`.
4. Edite **apenas** os arquivos listados em `Arquivos da Task` para evitar conflito com outras IAs trabalhando em paralelo.
5. Rode o comando de verificação indicado (se houver), faça `git add` + `git commit` + `git push` na branch da task e informe ao usuário que está pronta para revisão/merge no CommandDeck.
<!-- CD-DISPATCH:END -->
