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
