# Handoff vivo

## Correções de 2026-11-30

Auditoria do estado real do projeto. O histórico abaixo foi preservado; estas
correções não reescrevem as entradas, apenas registram o que mudou ou se perdeu.

- **Caminhos desatualizados.** As entradas abaixo citam `assets/environment_3d/…`;
  a biblioteca foi reorganizada e hoje vive em `assets/3d/mapas/environment_3d/…`.
  Torre d'água e passarela foram conferidas por hash no novo caminho e **batem**
  com o registrado no jornal.
- **Perdas confirmadas.** `docs/main/` inteiro (GDD, checklist,
  `research/ZOMBIES_AND_HORDES.md` e os docs de produção) não existe mais e não
  havia cópia. A cadeira executiva R88, aprovada em 2026-11-23, não está no disco.
  Todos os recibos `user-approval.json` em `output/` citados abaixo se perderam —
  restou apenas `output/residential-interior21`. `.regression/results/` estava vazio.
- **Causa.** `.git` era um esqueleto vazio, sem HEAD, config ou objetos: nada era
  recuperável. `.gitignore` ignorava `.regression/` inteiro, então o runner nunca
  foi versionado. Repositório reiniciado com commit baseline em 2026-11-30, e o
  `.gitignore` revisado para versionar o runner e os recibos.
- **Regressão destravada.** O runner procurava suítes só em `tests/` e a cópia
  isolada não incluía `codigo/` nem `cenas/`, herança da renomeação de diretórios
  de 2026-11-19. Corrigido: 88 suítes voltaram a ser descobertas. Isso explica as
  falhas "sem suítes" e "cena principal ausente" registradas em 2026-11-22 e 2026-11-23.
- **Documentação reconstruída** em `docs/main/` a partir de código verificado. É
  reconstrução, não restauração: a intenção de design original não é recuperável.

## Integração de assets aprovados (2026-11-30)

Torre d'água e passarela metálica integradas ao mundo gerado da campanha, com
colocação determinística por semente, colisão e escala real em metros. Detalhes e
a decisão de arte pendente em `docs/main/ASSET_INTEGRATION.md`. Verificado por
`testes/asset_integration_checks.gd`: 26 checks, zero falhas. **O aceite visual
humano ainda não foi feito** — headless não é aceitação.

A passarela tem 9,4 m e o rio tem 56 m: cobre um sexto do vão. Não é aceitável
visualmente até haver decisão de arte.

## Reorganização modular (2026-12-01)

- Código, dados e cenas separados por responsabilidade; mapa em `docs/main/ARQUITETURA.md`.
- Perfis de iluminação versionáveis em `dados/iluminacao/`; rig em `codigo/apresentacao/iluminacao/`.
- Manifesto de landmarks e JSON residenciais movidos para `dados/mundo/`.
- Módulos residenciais e de vegetação agrupados; cenas de entrada e protótipos separadas.
- Backlog de uma tarefa por vez em `docs/main/PLANO_DE_TAREFAS.md`; primeiro cartão técnico: iluminação.
- Iluminação: 34 checks focais aprovados; benchmark alternado no mesmo cenário passou de 90,75 para 113,11 FPS de mediana (+24,63%). Capturas e limites da medição estão registrados no cartão T01.
- Regressão completa final executada em 2026-12-01: **90/93 suítes aprovadas, 3 falhas, 3.611 verificações**. Relatório: `.regression/results/20261201T163626.138424Z/summary.json`; cópia de evidência em `output/validation/regression-final-summary.json`. A cópia isolada testada corresponde byte a byte ao runtime final em `codigo/`, `dados/`, `cenas/`, `testes/` e `project.godot`.
- Catálogo: 58/61 testes aprovados; ficaram herdados uma rota com espaço (2 falhas e 1 erro) e o GLB residencial de 12.463.676 bytes acima do limite de 12.000.000. Não mascarar nem misturar esses defeitos com iluminação.

### Ponto de parada para continuação em outra IA — 2026-12-02

**Não fazer commit ainda.** A reorganização e a iluminação estão implementadas, mas a regressão completa ainda não está verde e o aceite visual humano não foi dado.

Falhas da regressão completa a corrigir, sem alterar gameplay:

1. `testes/building_architecture_checks.gd:28` chama `stream._build_materials()`, método removido na extração. A fábrica agora é `codigo/mundo/streamed_materials.gd` e `streamed_environment.gd` inicializa `_materials` em `refresh()`. Atualizar o teste para o novo caminho de inicialização preservando o critério de arquitetura.
2. `testes/streamed_materials_checks.gd:21` tem duas chamadas `check()` na mesma linha, causando parse error. Separar as duas chamadas em linhas distintas.
3. `testes/campaign_snapshot_codec_checks.gd` tem 19 verificações semanticamente aprovadas no `RESULT`, mas `check()` não imprime `PASS`/`FAIL`; o runner rejeita a suíte por divergência de contagem. Fazer `check()` imprimir os marcadores sem remover o `RESULT`.

Depois das três correções:

1. Rodar as três suítes na cópia isolada e confirmar marcadores `RESULT`, contagens e ausência de `SCRIPT ERROR`/`ERROR:`.
2. Rodar a regressão completa com Godot e Blender:

```bash
python .regression/run.py --godot "C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe" --blender "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
```

3. Exigir 93/93 suítes aprovadas. O contrato `.regression/project.json` já usa timeout externo de 3600 s e inclui o Blender instalado fora do PATH.
4. Atualizar `docs/main/PLANO_DE_TAREFAS.md` e esta seção com o resultado final.
5. Regenerar `output/validation/lighting-evidence.json` incluindo a captura final `candidate-residential-v3`, a prancha final, os logs focais e o relatório final da regressão.
6. Revisar `git status`, stagear também os oito `.uid` novos e fazer o commit final autorizado, **sem push**.
7. Apresentar `output/validation/lighting-campaign-comparison.png` e `output/validation/lighting-residential-comparison-final.png` para aceite visual humano. Não declarar conclusão antes desse aceite.

Evidências já prontas:

- Capturas residenciais finais: `output/validation/residential-quality/candidate-residential-v3/`.
- Prancha residencial final: `output/validation/lighting-residential-comparison-final.png`.
- Benchmark: `output/validation/lighting-performance-samples.jsonl` (+24,63% FPS mediano, −19,77% tempo de frame).
- Checks focais: 34 aprovados nos logs `lighting_profile_checks.log`, `lighting_runtime_checks.log` e `residential_shadow_profile_checks.log`.
- Contrato do runner: 15/15 testes aprovados em `output/validation/runner-contract-final.log`.
- Catálogo: `output/validation/final-catalog-tests.log`, com os três bloqueios herdados já documentados.
- `docs/context/JOURNAL.md` permanece inalterado.

## Estado atual
- Encaixe e acabamento do chanfro dos dois cantos frontais do beiral da mercearia aprovados definitivamente em 2026-11-27, na Prévia 99 do Godot. As duas vistas por baixo e a medição do perfil passaram na verificação local. Recibo com hashes e inventário da limpeza em `output/soviet-grocery-store/v31-red-panel/quina-cobertura99/user-approval.json`. Preservar a revisão aprovada, suas dependências e o atalho `Revisar mercearia - Previa 99.vbs`. O aceite é visual e restrito ao beiral mostrado.
- Cadeira executiva ergonômica R88 aprovada em 2026-11-23 (“aprovo”), no escopo do modelo articulado e da prévia interativa apresentados. GLB `assets/3d/mapas/environment_3d/commercial_office_tower/cadeira_executiva_ergonomica_R88.glb`, SHA `992fcfe1c073045a2def66cd37ad077fecd3800788ee46ab37e2a6b3b78cd2fe`; recibo `output/commercial-office-tower/revision-88-ergonomic-chair/user-approval.json`. Verificadores locais de mecanismos e carga da torre passaram; regressão central falhou sem suítes por ausência de `res://cenas/principal/expedition_campaign.tscn`. A torre R88 é um asset estático e sua aparência completa não foi aprovada separadamente. Preservar o aceite restrito; detalhes em `docs/main/COMMERCIAL_OFFICE_CHAIR_PRODUCTION.md`.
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

Executar o cartão **T01 — Refino da iluminação** em `docs/main/PLANO_DE_TAREFAS.md`, depois de registrar a regressão completa da reorganização. Não misturar essa tarefa com streaming, materiais ou balanceamento.

A pesquisa de zumbis, agressividade coletiva e hordas de Death Road to Canada que estava em `docs/main/research/ZOMBIES_AND_HORDES.md` **foi perdida** e não é recuperável; refazê-la é trabalho novo, não restauração. O pedido original do usuário continua válido e a proposta de comportamento segue não aprovada nem implementada. A IA atual continua com perseguição direta e sem ocupação física entre infectados (`codigo/inimigos/urban_infected.gd`, 74 linhas).

Continuam pendentes três itens da integração de assets:
1. Aceite visual humano dos marcos no Godot — obrigatório, headless não é aceitação.
2. Decisão de arte sobre a passarela (9,4 m) versus o rio (56 m).
3. Mercearia soviética: re-confirmação visual e exportação do `.scn` de 258 MB, sem o qual não pode entrar no mundo em streaming.

Há também um bloqueio de infraestrutura não diagnosticado: `godot --import` não dispara reimportação no projeto fonte, embora funcione na cópia isolada da regressão. Documentado em `docs/main/ASSET_INTEGRATION.md`.

## Decisões confirmadas
- Começar pela experiência single-player.
- Consultar documentação oficial do motor quando houver dúvida de implementação ou de sistemas nativos.
- Evitar abstrações especulativas; priorizar sistemas compreensíveis, desacoplados, erros visíveis e UX coesa.

## Atenção
- Não afirmar que funcionalidades estão prontas sem executar e verificar no Godot.
- Não implementar multiplayer antes de uma fatia solo funcional.
- Atualizar este documento e acrescentar uma entrada ao jornal apenas após a tarefa correspondente ser concluída e aprovada pelo usuário.
