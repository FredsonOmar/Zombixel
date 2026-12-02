# Integração de assets 3D na campanha

Criado em 2026-11-30. Documenta a costura que liga a biblioteca de assets 3D
aprovados ao mundo gerado da campanha.

## Por que um manifesto autoral

A biblioteca tem 286 GLBs e 216 sidecars `.asset.json`, mas o schema dos sidecars
é inconsistente — 200+ nomes de campo distintos entre arquivos que deveriam ser
iguéis, com a aprovação registrada ora como `visual_approval`, ora como
`human_approval`, `human_appearance_approved`, `aesthetic_acceptance` ou
`aesthetic_approval`. Nenhum arquivo traz esses campos com valor verdadeiro; os
valores reais são `false`, `"pending"` e `"pending_user_review"`.

Ou seja: **os sidecars não servem para saber o que foi aprovado.** A autoridade
é o `docs/context/JOURNAL.md`, que registra a aprovação do usuário com data e a
palavra exata usada. Por isso a integração parte de um manifesto autoral que
fixa essa informação por SHA-256.

Manifesto: `dados/mundo/landmark_manifest.json`
Loader: `codigo/mundo/landmark_manifest.gd`

O loader confere o SHA-256 do manifesto contra o arquivo no disco
(`LandmarkManifest.verify`). Hash divergente é `push_error` e o marco não entra —
um asset trocado ou corrompido não pode aparecer no jogo silenciosamente.

## Assets aprovados e verificados

Conferidos por hash contra o jornal em 2026-11-30:

| Asset | Caminho | SHA-256 | Aprovado |
|---|---|---|---|
| Torre de água industrial | `assets/3d/mapas/environment_3d/industrial_water_tower/torre_agua.glb` | `0d0fa160…4419` | 2026-11-04, "sim" |
| Passarela metálica | `assets/3d/mapas/environment_3d/pedestrian_footbridge/passarela_metalica.glb` | `9e295599…6244f4` | 2026-11-04, "sim" |

Fora desta integração:

- **Espingarda over-under** (`assets/weapons/over_under_reference.glb`, hash confere).
  O handoff diz explicitamente que "integração de gameplay e mãos/personagem
  continuam fora desta entrega". Não é um prop de mundo.
- **Cadeira executiva R88** — aprovada em 2026-11-23, mas o arquivo não existe
  mais no disco. Perdida.
- **Mercearia soviética** — ver seção própria abaixo.
- **Os outros ~283 GLBs** — estudos pendentes de revisão, sem aprovação registrada.

## A costura

Não existia nenhuma abstração de "modelo colocável": o código inteiro carregava
um único GLB (`codigo/prototipos/banco/bank_portal_demo.gd:4`) e o mundo era 100% procedural.
A costura reutiliza os padrões que já existiam em vez de criar um sistema novo.

**Dados** — `codigo/mundo/world_layout.gd`:

- `var landmarks: Array[Dictionary]`, com `{id, asset_id, node_name, model, position: Vector3, rotation_y}`
- `_build_landmarks()` roda no fim de `generate()`, depois de `_refine_biomes()`,
  para que `_parcel_clear()` enxergue edificações e ruas já indexadas
- `_clear_landmark_site()` varre candidatos deterministicamente e usa
  `_surface_passable()` + `_parcel_clear()`, as mesmas funções das parcelas autorais
- `_bucket()` / `_index_data()` / `chunk_data()` indexam marcos por chunk
- `to_dict()` serializa `landmarks`, então o save preserva a colocação

**Renderização** — `codigo/sistema/streamed_environment.gd`:

- `_landmarks(chunk, key)` é chamado por `_build_chunk()` logo após as edificações
- `_landmark_scene()` mantém cache por `asset_id`: chunks são liberados e
  reconstruídos o tempo todo, então a verificação de hash e o `load()` acontecem
  uma vez, não a cada stream-in
- `_add_landmark_collision()` aplica `StaticBody3D` com `collision_layer = 1`,
  `collision_mask = 0` e `mesh.create_trimesh_shape()` por `MeshInstance3D`,
  seguindo o precedente de `codigo/prototipos/banco/bank_portal_demo.gd:120-129`. Os GLBs
  aprovados declaram explicitamente "sem colisões"

**Escala** — 1 unidade = 1 metro em todo o projeto (`world_layout.gd:2`), e os
assets foram modelados em metros reais. Entram sem redimensionar. O manifesto
grava dimensões em Z-up (Blender); no Godot a altura é o eixo Y, e
`LandmarkManifest.height_m()` faz essa conversão. Confirmado em teste: a torre
instancia com 12,72 m de altura, exatamente o valor do manifesto, e 105
`StaticBody3D` — o sidecar declara 105 malhas.

## Rota de carregamento, e um bloqueio em aberto

O plano original era importar em tempo de editor e usar `load()` sobre a
`PackedScene`. **Isso não foi possível.** A biblioteca não tem arquivos `.import`
e três tentativas de gerá-los no projeto fonte falharam sem erro aparente:

```
godot --headless --path . --editor --import     # exit 0, nada importado
godot --headless --path "$(pwd)" --import       # exit 0, nada importado
```

Nos dois casos o log mostra apenas `first_scan_filesystem`, `update_scripts_classes`,
`_update_scan_actions` e `loading_editor_layout`. Os passos `preload_reimporting_scene`,
`reimport` e `import` **não aparecem**, e `.godot/imported/` fica vazio. Afastar o
`.godot` para forçar importação a frio não mudou nada.

**Causa raiz confirmada por bisseção** (projetos mínimos em `/tmp`, um por hipótese):
o gatilho é a presença de **qualquer arquivo `.blend`** na árvore escaneada
combinada com `--headless`. Em modo headless o Godot 4.7.2 não consegue
configurar o caminho do Blender (`modules/gltf/editor/editor_scene_importer_blend.cpp:552`)
e, ao encontrar um `.blend`, **aborta a fase inteira de reimportação** — saindo
com código 0 e sem nenhum aviso de que nada foi importado.

Reprodução mínima: projeto com `project.godot` + um GLB importa normalmente;
acrescentar um único `.blend` faz os passos `import`/`reimport`/`preload_reimporting_scene`
desaparecerem do log.

Isso explica o contraste com a regressão: `preparar_copia` exclui `*.blend`
(`shutil.ignore_patterns`), então a cópia isolada importa 279 GLBs sem problema,
enquanto o projeto fonte, que tem 6 `.blend`, nunca importou nada.

Hipóteses descartadas pela mesma bisseção: `project.godot` real, `project.godot`
aninhado em `output/`, os 47 scripts de `ferramentas/`, `docs/`, `references/`,
`skills/`, `.hermes/`, `.perch/`, `.agents/`, e uma cópia aninhada dentro de
`.regression/state/`. Todas importaram normalmente sem o `.blend`.

**Resolução:** configurar `filesystem/import/blender/blender_path` nas
configurações do editor (`%APPDATA%/Godot/editor_settings-4.7.tres`) apontando
para `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe` **e** importar
sem `--headless`. Com isso o projeto fonte importa tudo, `.glb` e `.blend`, sem
erros. Configurar o caminho sozinho não basta: em headless a limitação permanece.

Confirmado na prática em 2026-11-30: a importação com janela gerou 966 arquivos
`.import`, cobrindo 188 dos 286 GLB, com zero erros de Blender. Como efeito
colateral o Godot **extraiu 538 texturas embutidas** dos GLB para dentro das
próprias pastas de assets, com nomes prefixados pelo nome do modelo.

**Decisão do usuário: reverter esses artefatos.** A biblioteca de assets é curada,
com sidecar `.asset.json`, controle por SHA-256 e um fluxo de entrega próprio
(`.agents/skills/entrega-assets-3d/SKILL.md`), então misturar centenas de
arquivos gerados pelo motor às entregas não é aceitável. O commit dos `.import`
foi revertido e as 538 texturas extraídas foram removidas; `assets/`,
`references/` e `ferramentas/` voltaram a ser idênticos ao baseline. A remoção foi
feita por caminho exato, preservando `.perch/rules/`, `scripts/ferramentas/` e `scenes/`.

Isso não custa nada à integração: o runtime usa `GLTFDocument`, que lê o `.glb`
direto do disco e não depende de `.import`. A suíte passa com 43 verificações sem
nenhum `.import` de GLB no projeto. A configuração do Blender permanece útil para
quando alguém abrir o editor para autoria ou preview — só não deve ser usada para
gerar importações em massa sem decidir antes o que fazer com as texturas
extraídas.

Efeito colateral tratado: se a importação voltar a ser feita, ela gera
`*.blend.import`. Como `preparar_copia` exclui `*.blend` mas copiaria esses
`.import`, a cópia isolada receberia `.import` órfãos apontando para fontes
ausentes. Corrigido em `.regression/run.py` acrescentando `*.blend.import` ao
`ignore_patterns`, com teste RED → GREEN `test_copia_exclui_blend_import_orfao`.

Solução adotada: carregar por `GLTFDocument.append_from_file` + `generate_scene`,
empacotar em `PackedScene` e manter em cache por `asset_id`. É a rota que já
existe no repositório (`codigo/prototipos/banco/bank_portal_demo.gd:68-79`), inclusive com
pin de SHA-256. Não depende de `.import` e o cache preserva o benefício de
desempenho que motivava a importação em editor: parse uma vez, `instantiate()`
a cada stream-in.

Consequência prática: o editor do Godot mostra esses GLBs como não importados, e
qualquer asset novo adicionado ao manifesto precisa seguir a mesma rota. Se o
bloqueio do `--import` for resolvido, vale migrar para `load()`.


## Decisão pendente: a passarela não atravessa o rio

**Este é um problema real, e já causou uma regressão de gameplay.** A passarela tem
9,4 m de comprimento (`dimensions_m_xyz_z_up: [9.4, 2.45, 1.885]`). O rio gerado por
`world_layout.gd` tem **56 m** de largura (`Rect2(river_x - 28, -4096, 56, SIZE)`).

**A passarela NÃO está colocada no mundo, e não deve estar enquanto isto não for
resolvido.** A primeira implementação a colocava no centro do vau raso
(`river_ford`), e isso reprovou `world_layout_checks.gd`: aquela suíte faz uma
cápsula física (raio 0,3 m, altura 1,7 m) atravessar o vau em `z = 1536` de
`rx - 42` até `rx + 42`, e a passarela com colisão bloqueava a única travessia a
pe do rio. Não era só um problema visual — era regressão de gameplay.

Como 9,4 m não atravessam 56 m em nenhuma posição, não existe colocação coerente
sobre o rio. A passarela segue aprovada e listada no manifesto, mas sem
colocação. Opções, todas dependendo de decisão de arte:

1. Produzir uma passarela mais longa, ou um conjunto de vãos modulares
2. Estreitar o rio, ou gerar um curso d'água menor especificamente para ela
3. Reposicionar como píer/passadiço na margem do Lago do Cedro, onde não precisa
   atravessar nada — 9,4 m funcionam bem como trecho de margem

Para impedir a reintrodução do defeito, ficaram dois invariantes:
`_clear_landmark_site()` rejeita qualquer candidato sobre uma travessia
(`_on_crossing()`), e `_travessias_livres()` na suíte verifica em várias sementes
que nenhum marco intersecta o retângulo de nenhuma travessia. Precisa de
decisão antes de qualquer aceite visual.

## A mercearia soviética

Caso separado, e mais difícil que os dois GLBs:

- É um `.scn` binário Godot de **258 MB**
  (`assets/3d/mapas/environment_3d/soviet_grocery_store/mercearia.scn`), não um GLB
- **Não tem sidecar `.asset.json`**: sem SHA-256, sem dimensões, sem registro
- Os recibos das aprovações (corrimãos na prévia 52 em 2026-11-22, beiral na
  prévia 99 em 2026-11-27) estavam em `output/soviet-grocery-store/…`, que foi
  esvaziado. O mtime do `.scn` é 2026-11-28, posterior à aprovação, então
  provavelmente contém a revisão aprovada — **mas não há como provar**
- O tooling aponta para caminhos mortos: `ferramentas/soviet_grocery_store/build.py`
  gera em `output/soviet-grocery-store/staging/` e `finalize_versions.py:8`
  referencia `assets/environment_3d/soviet_grocery_store/soviet_grocery_store.glb`,
  que não existe mais. O metadata gravado por `build.py:248` diz
  `human_visual_acceptance: 'pending'` e `engine_gameplay_integration: 'not_authorized'`
- Dimensões artísticas registradas no build: `[13.15, 8.20, 5.05]` m

Passos necessários antes de integrar:

1. **Re-confirmação visual pelo usuário** — abrir o `.scn` no Godot e confirmar
   que é o beiral e os corrimãos aprovados. Sem isso não há base documental.
2. **Não carregar 258 MB no mundo em streaming.** Um chunk de 128 m é liberado e
   reconstruído conforme o jogador anda; instanciar 258 MB a cada stream-in é
   inviável, e ainda inflaria a cópia isolada da regressão. Exportar para GLB e
   tratar como os outros props é o caminho preferível.
3. Gerar o sidecar `.asset.json` faltante, com SHA-256 e dimensões, e só então
   acrescentar a entrada ao manifesto.

## Verificação

`testes/asset_integration_checks.gd` — descoberta automaticamente pelo runner por
terminar em `_checks.gd`. Cobre:

- manifesto lista os assets aprovados; modelos carregáveis; SHA-256 confere com o disco
- `world_layout.generate()` produz marcos; a torre é permanente
- a passarela existe se e somente se o rio foi gerado
- marcos dentro dos limites do mapa e apoiados na altura do terreno
- mesma semente reproduz os mesmos marcos (determinismo, não aleatório por execução)
- todo marco é indexado no chunk da sua posição; chunk vazio expõe lista vazia
- `to_dict()` serializa os marcos para o save
- o streaming instancia o marco, com `StaticBody3D` na layer 1
- altura do nó confere com a altura em metros do manifesto (escala real)
- o marco some quando o chunk sai do raio e volta quando retorna

**Headless não é aceitação visual.** Além da suíte, é obrigatório abrir o Godot,
andar até os marcos e conferir escala, colisão, sombra contra o terreno e o
comportamento da câmera ortográfica.
