# Plano de tarefas

Regra: executar um cartão por vez. Um cartão só termina com seus testes e seu aceite específico; regressão headless não substitui revisão visual.

## T00 — Reorganação e perfis de iluminação

**Objetivo:** separar código e dados sem alterar gameplay.

**Escopo:** `dados/`, `codigo/apresentacao/`, `codigo/mundo/residencial/`, `codigo/mundo/vegetacao/`, `codigo/prototipos/banco/`, `cenas/`, imports, testes e runner.

**Critérios:** referências antigas removidas, `.uid` preservados, suítes afetadas verdes, regressão completa executada, documentação atualizada.

### Bloqueios herdados do catálogo

A suíte final executou 61 testes: **58 aprovados, 2 falhas e 1 erro**. Os três problemas são anteriores à reorganização e ficam fora do cartão de iluminação:

1. A rota `/asset/referencias/referencias 3d/A-5/Gemini_Generated_Image_b2yyj3b2yyj3b2yy.jpg` contém um espaço e quebra tanto o cliente HTTP quanto a extração standalone. Log: `output/validation/final-catalog-tests.log`.
2. O GLB residencial tem **12.463.676 bytes**, acima do limite herdado de **12.000.000**. O teste de geometria/collisão continua intacto; não reduzir geometria nem aumentar o limite apenas para ficar verde.

Esses itens exigem cartão próprio antes que o catálogo possa ser declarado verde.

## T01 — Refino da iluminação

**Objetivo:** melhorar legibilidade, atmosfera e custo de renderização.

**Arquivos permitidos:** `dados/iluminacao/`, `codigo/apresentacao/iluminacao/`, overrides residenciais de apresentação, testes e capturas de iluminação.

**Fora de escopo:** gameplay, materiais de assets, streaming, câmera do jogador.

**Passos:**

1. Capturar mesma seed/câmera/horário antes da mudança.
2. Medir tempo de frame e custo de GPU disponível.
3. Ajustar um eixo por vez: céu/horizonte, sol/sombras, noite/lua, névoa, SSAO/SSIL.
4. Comparar capturas e desempenho.
5. Executar `lighting_profile_checks`, `lighting_runtime_checks`, `residential_shadow_profile_checks` e regressão completa.

**Aceite:** capturas dia/entardecer/noite revisadas, sem halos/listras, leitura noturna preservada e melhoria objetiva de custo quando aplicável.

### Evidência da execução

- Baseline e candidato renderizados na mesma cópia importada, seed `17321`, câmeras e horários fixados pelas ferramentas de captura.
- As oito vistas da campanha estão em `output/validation/lighting/` e `output/validation/lighting/candidate-campaign/`. A prancha `output/validation/lighting-campaign-review.png` mostra cada par lado a lado.
- As seis vistas residenciais estão em `output/validation/residential-quality/` e `output/validation/residential-quality/candidate-residential-v3/`. A prancha `output/validation/lighting-residential-review.png` mostra cada par lado a lado.
- Benchmark alternado, três pares, AMD Radeon RX 6600, Forward+, 2560×1440, 4×MSAA, SSAO/SSIL ativos: mediana de **90,75 FPS / 11,02 ms** no baseline e **113,11 FPS / 8,84 ms** no candidato (**+24,63% FPS**, **−19,77% tempo de frame**). Amostras em `output/validation/lighting-performance-samples.jsonl`.
- Escopo da medição: oito segundos parado fora do hospital streamado, com relógio avançando e simulação viva; não representa FPS de combate nem do mundo inteiro.
- Checks focais: 34 verificações aprovadas entre perfil, runtime e sombras residenciais, sem `SCRIPT ERROR`/`ERROR:`.
- As três suítes que falharam na migração passaram na cópia isolada em 2026-12-02. Foram 23 verificações de arquitetura, 19 de snapshots e 9 de materiais, com marcadores finais válidos e sem erros do motor. Relatório em `output/validation/t01-migration-checks/summary.json`.
- Hashes dos perfis, capturas, pranchas, amostras e logs focais: `output/validation/lighting-evidence.json`.
- A regressão completa de 2026-12-02 aprovou as 93 suítes e 3.661 verificações, sem erros do motor ou bloqueios. Relatório em `.regression/results/20261202T115147.185073Z/summary.json`.
- O cartão T01 aguarda o aceite visual humano das pranchas da campanha e da cena residencial.

## T02 — Streaming e chunks

Medir reconstrução, descarte e frequência; otimizar sem alterar determinismo nem saves.

## T03 — Materiais e shaders

Inventariar materiais runtime, orçamento de draw calls e shaders; preservar aparência aprovada.

## T04 — Vegetação

Medir custo de grama/arbustos e contato; otimizar vegetação sem remover cobertura de gameplay.

## T05 — Itens e balanceamento

Catálogo, receitas e progressão já residem em `dados/itens/`; balancear por cartões isolados, mantendo saves e regras atuais.

## T06 — Interface e HUD

Separar layout, textos e navegação; validar com resoluções e mouse/controle.

## T07 — Áudio e mixagem

Separar dados de áudio da lógica de playback e medir mixagem.

## T08 — Rede/coop

Isolar autoridade, snapshots e transporte; preservar testes de integração host/client.

## T09 — Mercearia soviética

Aguardar aceite visual, gerar formato de entrega menor e sidecar; então integrar como marco.

## T10 — Passarela metálica

Aguardar decisão de arte sobre vão/travessia antes de qualquer colocação.
