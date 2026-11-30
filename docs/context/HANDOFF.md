# Handoff vivo

## Estado atual
- Encaixe e acabamento do chanfro dos dois cantos frontais do beiral da mercearia aprovados definitivamente em 2026-11-27, na Prévia 99 do Godot. As duas vistas por baixo e a medição do perfil passaram na verificação local. Recibo com hashes e inventário da limpeza em `output/soviet-grocery-store/v31-red-panel/quina-cobertura99/user-approval.json`. Preservar a revisão aprovada, suas dependências e o atalho `Revisar mercearia - Previa 99.vbs`. O aceite é visual e restrito ao beiral mostrado.
- Cadeira executiva ergonômica R88 aprovada em 2026-11-23 (“aprovo”), no escopo do modelo articulado e da prévia interativa apresentados. GLB `assets/3d/mapas/environment_3d/commercial_office_tower/cadeira_executiva_ergonomica_R88.glb`, SHA `992fcfe1c073045a2def66cd37ad077fecd3800788ee46ab37e2a6b3b78cd2fe`; recibo `output/commercial-office-tower/revision-88-ergonomic-chair/user-approval.json`. Verificadores locais de mecanismos e carga da torre passaram; regressão central falhou sem suítes por ausência de `res://cenas/expedition_campaign.tscn`. A torre R88 é um asset estático e sua aparência completa não foi aprovada separadamente. Preservar o aceite restrito; detalhes em `docs/main/COMMERCIAL_OFFICE_CHAIR_PRODUCTION.md`.
- Corrimãos tubulares da entrada da mercearia aceitos na prévia 52 (“pronto”). Geometria e prancha conferidas contra `review.json`; aceite em `output/soviet-grocery-store/v31-red-panel/rail-model52/user-approval.json`. Preservar a revisão; não implica aceite do exterior completo nem integração no jogo.
- Correção da faixa de textura da coluna da sacada aprovada em 2026-11-14 (“ficou bom”), somente no escopo mostrado21. Modelo `output/coluna-uv-continuo21-workerA/candidate.glb`, SHA `6e794eb7f1aa4d0cf971281f600cabb66eb3dd6bba940395f364bbc76c5dd68d`, conferido intacto. `output/soviet-housing-video-exterior/review-65/coluna-uv-continuo21-viewB/user-approval.json` vincula modelo/prancha exibida. Preservar coluna/encaixes e encerrar este refinamento; launcher `Ver secao simetrica.vbs` abre21. Recursos/tangentes, mutações negativas, 752/861/50 checks nativos e launcher real verificados. Sem aceite do prédio inteiro/outras variantes, integração ou nova produção autorizada; aguardar próximo pedido.
- Passarela metálica aprovada visualmente em 2026-11-04 (“sim”), modelo `assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb`, hash `9e29559909958a103a3ceaddaa2b34b155c5f602681db4c9de8cb3045d6244f4` conferido intacto. Auditoria/renders/viewer verificados; Godot/regressão bloqueados, colisões e integração pendentes. Continuação autorizada para cabine de energia independente (`electrical_service_cabin`), ainda não aprovada antecipadamente. Registro `docs/main/PEDESTRIAN_FOOTBRIDGE_PRODUCTION.md`.
- Torre de caixa-d’água industrial aprovada visualmente pelo usuário em 2026-11-04 (“sim”): `assets/environment_3d/industrial_water_tower/torre_agua.glb`, hash `0d0fa16006f8aa11ce50cb7915d44cbff6e761a4bd10cdd2c7ef11640a544419`. Modelo/renders e viewer verificados; Godot/regressão bloqueados pelo lock central, integração/colisões pendentes. Preservar o modelo. Continuação autorizada: outra estrutura distinta, passarela metálica; aprovação da torre não aprova previamente o próximo modelo. Registro: `docs/main/WATER_TOWER_PRODUCTION.md`.
- Modelo visual da espingarda sobreposta aprovado pelo usuário em 2026-10-25 ("ta aprovado"), revisão 7: `assets/weapons/over_under_reference.glb`. Detalhes e hash aprovados em `docs/main/OVER_UNDER_REFERENCE.md`. Preservar o visual aprovado; integração de gameplay e mãos/personagem continuam fora desta entrega.
- Documentação de projeto criada em `docs/main/` e `docs/context/`; fluxo registrado em `skills/project-context/SKILL.md`.
- Diretrizes para agentes registradas em `AGENTS.md`.
- Cena urbana solo implementada em `scenes/urban_street.tscn`, configurada como principal: movimento, coleta, combate, infectados, retorno ao abrigo, vitória/derrota e reinício.
- Cenário urbano e personagens redesenhados/animados aceitos pelo usuário. Arte original, quatro direções visuais, caminhada por quadros, golpe com preparação e impacto, reação a dano e sombra. Testes de animação e regressão passaram com renderização no Godot.
- Conceito: sobrevivência 2D top-down em mundo aberto, com referências a Mini DAYZ e Death Road to Canada.
- Direção aprovada: começar solo; coop é possibilidade futura, não parte do primeiro protótipo.

## Próxima ação sugerida
O usuário pediu estudar os zumbis, agressividade coletiva e hordas de Death Road to Canada. Pesquisa em `docs/main/research/ZOMBIES_AND_HORDES.md`; proposta de comportamento ainda não aprovada nem implementada. A IA atual continua com perseguição direta e sem ocupação física entre infectados.

## Decisões confirmadas
- Começar pela experiência single-player.
- Consultar documentação oficial do motor quando houver dúvida de implementação ou de sistemas nativos.
- Evitar abstrações especulativas; priorizar sistemas compreensíveis, desacoplados, erros visíveis e UX coesa.

## Atenção
- Não afirmar que funcionalidades estão prontas sem executar e verificar no Godot.
- Não implementar multiplayer antes de uma fatia solo funcional.
- Atualizar este documento e acrescentar uma entrada ao jornal apenas após a tarefa correspondente ser concluída e aprovada pelo usuário.
