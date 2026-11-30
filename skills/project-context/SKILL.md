---
name: project-context
description: Maintain project docs and cross-session handoffs.
version: 0.1.0
author: Freds, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Project Docs, Handoff, Journal]
    related_skills: []
---
# Project Context Skill

Use este fluxo para manter a documentação do projeto e permitir continuidade entre sessões. Não substitui validação do jogo nem aprovação do usuário.

## Quando usar
- Ao iniciar ou retomar uma tarefa neste repositório.
- Depois que o usuário aprovar uma tarefa concluída.

## Procedimento
1. Leia `docs/context/HANDOFF.md`, `docs/context/JOURNAL.md` e os documentos relevantes de `docs/main/` antes de alterar o projeto.
2. Implemente a tarefa e valide o resultado com evidência adequada ao tipo de mudança. Para funcionalidades de jogo, prefira executar no Godot; não considere apenas escrever código como validação.
3. Relate o que foi feito, o que foi verificado e o que falta. Aguarde aprovação explícita do usuário.
4. Após aprovação, atualize o handoff com o estado atual, decisões confirmadas e próximo passo.
5. Na mesma atualização, acrescente uma nova entrada datada ao final do jornal. Nunca altere entradas anteriores.
6. Atualize `docs/main/STATUS.md` apenas com itens verificados; mantenha o GDD para visão, escopo e decisões de longo prazo.

## Verificação
- Handoff corresponde ao estado real do repositório.
- Jornal ganhou exatamente uma entrada para a tarefa aprovada e entradas anteriores foram preservadas.
- Checklist distingue claramente trabalho concluído de trabalho pendente.
- Nenhuma ideia provisória foi registrada como decisão aprovada.
