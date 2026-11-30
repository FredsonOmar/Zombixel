# Plano — uma seção pequena, repetida de 3 a 6 vezes

## Objetivo

Preparar **uma única seção vertical de prédio, com uma entrada e os cinco pavimentos existentes**, que depois possa ser repetida lado a lado de 3 a 6 vezes, sem reconstruir o edifício inteiro ou desfazer as correções já feitas.

## Decisão de escopo

Este plano substitui a estratégia do documento `.hermes/plans/2026-11-12_193759-organizacao-visual-predio.md`: **não harmonizar agora as três entradas antigas e não reformar a fachada inteira**. O documento anterior permanece preservado como histórico, mas não é a fila desta etapa.

O trabalho executável inicial termina na entrega de **uma seção isolada e revisável**. O montador de 3–6 seções está especificado abaixo como fase posterior; não executar essa fase automaticamente antes da revisão do módulo. Não alterar o gerador da campanha.

### O que significa “uma parte”

- Não é uma janela e não é um andar avulso.
- É uma faixa vertical completa: uma entrada, parede/vãos acima e ao lado, varandas que pertencem à faixa, fachada traseira existente e a porção correspondente da cobertura/fundação.
- Uma única fonte de geometria e materiais; as cópias futuras usam essa mesma fonte.
- Sem interiores, escadas internas, animação de porta, apartamentos, navegação ou colisão persistente novos.
- Nada de novos geradores externos, downloads de assets, créditos ou serviços pagos.

## Contexto verificado e hipóteses

### Origem que deve ser preservada

Workspace: `C:/Projects/jogo godot 2`.

Owner: `soviet-housing-conversation-video-exterior`.

Pointer da inspeção atual:

`docs/main/references/soviet-buildings/free-inspection120.json`

GLB atual:

`output/soviet-housing-video-exterior/review-65/entry-wall-overlays120/candidate/bloco_baixo_video_envelhecido_parede_sem_ressaltos.glb`

SHA-256 conferido durante o planejamento:

`529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f`

O GLB tem 134 definições de malha e 139 nodes. Não possui transforms locais explícitos nos nodes; ainda assim, o extrator deve validar a árvore ativa, não assumir que qualquer GLB futuro terá a mesma estrutura.

Ler antes da execução:

- `AGENTS.md`.
- `.regression/README.md` e `.regression/project.json`.
- `output/soviet-housing-video-exterior/review-65/entry-wall-overlays120/claim.json`.
- `tools/soviet_housing/video_exterior/build.py`, principalmente linhas 270–305 e 357–499.
- `tools/soviet_housing/video_exterior/build_bulb81.py`, funções `read`, `append`.
- `tools/soviet_housing/video_exterior/build_patch127.py`, função `values`.

Não reexecutar `build.py` como reconstrução da revisão atual: ele guarda a receita antiga de 18 módulos de fachada e não incorpora sozinho todas as correções posteriores. Não mudar seus números globais para “encolher” o prédio; isso poderia deslocar/esticar portas, janelas e acabamentos.

### Corte proposto — dimensão artística, não levantamento histórico

Usar inicialmente o intervalo **X=0 até X=18** do GLB atual, mantendo Y e Z. Esse trecho contém a entrada corrigida em X≈7,5 e as duas faixas de varanda vizinhas identificáveis na receita histórica, sem incluir as entradas antigas de X≈−16,5 e X≈22,5.

O limite de 18 unidades é uma **proposta de seção derivada do modelo existente**, não uma medida real de todas as Khrushchyovkas, nem a afirmação de que cada unidade tenha essa largura. A revisão visual do corte faz parte da entrega; se ele parecer grande ou cortar componentes completos, ajustar o limite do módulo com evidência antes de consolidá-lo.

O eixo da porta não fica exatamente no meio desse trecho. Isso é deliberado para manter a composição existente: não recentralizar portas/janelas sem pedido. O pivot local fica no plano de junção esquerdo, em `(0,0,0)`; plano direito em X=18, frente para +Z e chão Y=0.

A generalização histórica não é uma dependência técnica: o jogo adotará o contrato de seções em linha escolhido pelo usuário. “3–6” é a regra de geração desejada para este asset, não uma regra universal de uma categoria histórica inteira.

### Dependências instaladas e estado de proteção

- Godot: `C:/Projects/_tools/Godot_v4.7.2-stable_win64.exe` existe.
- Mixar: `C:/Program Files/Mixar/mixar.exe` existe; não chamá-lo de Blender instalado. O método proposto é manipulação local de mesh/export, não modelagem manual via GUI.
- `C:/Projects/regression-automation/state/STOP` existe e deve permanecer byte-idêntico.
- `git status --short` / `git branch --show-current`: `fatal: not a git repository`. Não criar Git, commitar ou reescrever histórico para satisfazer a forma do plano. Usar checkpoints com hashes; commits só se um repositório real for disponibilizado e o usuário autorizar.
- Os namespaces propostos abaixo não existiam durante este levantamento. Revalidar antes de reservar: a ausência observada não é um lock nem prova de que outro chat não reservou depois.

## Arquitetura / abordagem proposta

Separar o asset em **miolo repetível + tampa esquerda + tampa direita**: o miolo contém a seção de fachada/cobertura/fundação sem fechamento nas duas interfaces laterais; as tampas aparecem somente nas extremidades externas do conjunto. Um montador simples instancia a mesma seção em X=`i × largura`, sem escala e sem espaçamento artificial, e coloca apenas duas tampas no conjunto. Primeiro entregar e aprovar uma seção; depois validar junções com duas cópias em bancada e finalmente permitir 3, 4, 5 ou 6 no gerador de inspeção.

Referências de API consultadas: documentação oficial Godot, edição online `stable`, páginas **Nodes and scene instances** (`PackedScene.instantiate`), **PackedScene** e **Random number generation** (`RandomNumberGenerator.seed`, gerador local). A compatibilidade do código proposto com o executável 4.7.2 instalado ainda precisa do RED/GREEN indicado abaixo; a consulta documental não a comprova. Não introduzir MultiMesh, CSG em runtime, autoload, varredura de pastas ou framework de geração para resolver poucas cópias estáticas.

## Contrato do asset

### Organização proposta — arquivos futuros, não criados neste turno

Tooling:

`tools/soviet_housing/khrushchyovka_section01/`

Evidências e candidato:

`output/soviet-housing-video-exterior/review-65/khrushchyovka-section01/`

Arquivos principais de tooling:

- `spec.json` — fonte, planos de corte, orientação e exclusões.
- `test_extract_section.py` — observador independente de cobertura/recursos/preservação.
- `extract_section.py` — extrator de derivado isolado.

Entrega candidata, sob diretório fresco `candidate/`:

- `secao_miolo.glb` — só o módulo repetível.
- `tampa_esquerda.glb` e `tampa_direita.glb` — acabamentos de extremidade reutilizando a lateral existente, separados do miolo.
- `manifest.json` — arquivos/hashes, limites de encaixe e escopo.

Bancada Godot isolada, sem alterar a inspeção entregue:

`output/soviet-housing-video-exterior/review-65/khrushchyovka-section01/inspecao/`

Arquivos previstos nessa bancada:

- `project.godot`.
- `secao.tscn` — wrapper do miolo, raiz Node3D em escala 1.
- `secao_fechada.tscn` — miolo + duas tampas, apenas para inspeção individual.
- `inspection_free.gd` — cópia de revisão da câmera privada, não editar o original.
- `inspection.tscn` — ambiente de inspeção reutilizado, apontando para `secao_fechada.tscn`.
- `section_layout.gd` e `section_layout_checks.gd` — fase posterior, código completo no Apêndice A/B.

A inspeção deve apontar para os arquivos candidatos por links locais verificados quando possível; qualquer cópia necessária ao importer deve ser identificada e hash-conferida. Não duplicar bibliotecas de texturas ou o prédio inteiro para montar a bancada.

### Geometria das interfaces

1. Planos de junção X=0 e X=W; W inicial=18. O comprimento de encaixe é definido por esses planos, **não** pela AABB global incluindo sacadas, beirais ou antenas.
2. Fachadas frontal e traseira, piso de fundação e cobertura encostam no plano; não deve haver um fechamento de empena dentro de cada miolo.
3. Tampa lateral esquerda/direita só fora da linha completa. Duplicar uma seção já fechada seis vezes deixaria paredes e remates internos duplicados, portanto não é o formato de produção.
4. A cobertura/fundação atual cruza os planos de corte. Recortar polígonos com interpolação dos atributos; não descartar todo triângulo que toque o limite, nem manter triângulos só pelo centroide.
5. Não tentar fechar toda borda aberta do GLB como se fosse defeito: interfaces do miolo são intencionalmente abertas. Fechamentos sólidos cortados da cobertura/fundação pertencem às tampas externas; não fechar cada interface de repetição.
6. Dividir superfícies coplanares ao plano em um único dono para não criar duplicação nas fronteiras. Incluir controle negativo com uma face duplicada na validação.
7. Não cortar janela, varanda, caixa, porta ou equipamento pela metade. Se uma peça discreta atravessar o plano, classificar como `unresolved` e parar a publicação: mudar o corte ou definir uma peça de extremidade, sem apagar o fragmento silenciosamente.
8. Roof hardware que pertence ao trecho pode repetir junto no primeiro protótipo. Hardware/condutos atravessando a borda exige mapeamento explícito; não distribuir objetos aleatoriamente nem inventar versões ocultas.
9. Materiais/imagens das faces existentes permanecem iguais, inclusive UVs originais no recorte. Mapas atlas existentes podem revelar repetição visual; não reiniciar o reboco para esconder isso.
10. As laterais visíveis da seção isolada reutilizam os desenhos laterais já presentes no modelo quando compatíveis. Se a lateral existente não permitir um encaixe correto sem inventar geometria, registrar a lacuna e pedir a vista/decisão faltante em vez de fabricar uma fachada lateral detalhada.

## Etapas pequenas — primeira seção apenas

Cada tarefa é uma unidade de 2–5 minutos de trabalho focado. Esperas de render/importação e revisão humana não contam nesse intervalo; se uma tarefa se expandir, dividir na fronteira indicada, não executar o prédio inteiro de uma vez.

### 1. Congelar fonte e proteções — 3 min

Conferir pointer, GLB, claim e STOP. Na execução autorizada futura, reservar o namespace com owner e hash de origem; não escrever em namespaces de outros assets.

Comando somente leitura:

```bash
python -c "from pathlib import Path; import hashlib,json; p=json.loads(Path('docs/main/references/soviet-buildings/free-inspection120.json').read_text()); h=hashlib.sha256(Path(p['model']).read_bytes()).hexdigest(); assert h==p['model_sha256']=='529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f'; assert Path('C:/Projects/regression-automation/state/STOP').is_file(); print('SECTION_SOURCE_OK STOP_PRESENT')"
```

Esperado: `SECTION_SOURCE_OK STOP_PRESENT`, saída 0. Fonte divergente bloqueia a execução até reconciliação.

Snapshot futuro: apenas hashes, spec e ponteiros; preservar os GLBs históricos no lugar, sem pacote duplicado de todo o projeto.

### 2. Mapear as duas fronteiras do módulo — 5 min

Criar `.../khrushchyovka-section01/cut-map.json`, a partir dos triângulos reais do GLB, com grupos `inside`, `outside`, `crossing_continuous`, `boundary_only`, `crossing_discrete` e a origem `(node, mesh, primitive, triangle)` de cada item.

A receita histórica já indica cruzamento de fundação, roof, fascias, calhas, membrane deck, parapets, coping e algumas fixações/juntas nos planos X=0 e X=18. Esse inventário é **pista**, não substitui o mapa dos triângulos atuais.

Critério verificável: todos os triângulos da cena ativa classificados uma única vez; nenhum sumiço entre grupos; todo `crossing_discrete` tem decisão explícita antes do export. Não exigir contagem inventada de triângulos de seção.

### 3. RED da extração planar — 4 min

Arquivo: `tools/soviet_housing/khrushchyovka_section01/test_extract_section.py`.

Antes do builder, escrever fixtures sintéticas independentes para:

- triângulo totalmente dentro: idêntico;
- totalmente fora: ausente;
- cruzando X=0: cobertura recortada exata sem ultrapassar o plano;
- cruzando X=W: mesmo critério;
- coplanar ao plano: um dono, sem duplicação;
- UV interpolado conhecido, NORMAL/TANGENT finitos e coerentes;
- triângulo degenerado rejeitado;
- destino já existente e fora do namespace rejeitados antes de mkdir/export.

Comando futuro:

```bash
python -m unittest discover -s tools/soviet_housing/khrushchyovka_section01 -p 'test_extract_section.py' -v
```

Esperado RED: falhas com a implementação ausente/incompleta e casos geométricos listados; registrar o log bruto. Não confundir esse RED sintético com prova de que o prédio está errado.

### 4. GREEN do recorte, sem export final — 5 min

Implementar o recorte de polígono por dois planos em `extract_section.py` com dados dos cantos completos, triangulação de polígonos convexos resultantes e interpolação dos atributos. Preservar faces não cortadas exatamente; recortadas ficam rastreáveis ao triângulo de origem. Não modificar os helpers históricos.

Reexecutar o comando da tarefa 3: todos os testes presentes passam, nenhum skipped inesperado, `OK`, saída 0. Provar o observador com face removida, face duplicada e deslocamento de plano em fixture; os três controles devem falhar nos critérios correspondentes.

Não inserir aqui centenas de linhas de extrator especulativo: o código de extração só pode ser fechado depois de examinar `cut-map.json` e seus atributos reais. Se esse levantamento não sustentar um extrator simples, emitir um subplano exclusivamente desse extrator antes de escrever código; **não substituir o módulo por um paralelepípedo genérico nem fazer um corte destrutivo do original**.

### 5. Separar miolo e extremidades — 5 min

Extrair a faixa X=[0,18] para `secao_miolo.glb`, normalizada com chão Y=0 e planos X=0/W. Não alterar a escala de nenhum componente. Preparar tampas reutilizando as duas empenas originais com translação/recorte coerentes; conferir extremidades da cobertura, calhas e fundação, não só a parede vertical.

O miolo não recebe novas paredes fechando X=0/W. Para ver uma seção sozinha, usar as duas tampas no wrapper de inspeção. Registrar cada face nova de fechamento, motivo e material; não chamá-la de preservação exata da fonte.

### 6. Conferir o conteúdo da seção — 3 min

Criar no manifesto uma lista semântica conferida do export: uma entrada revisada, seus suportes/cobertura/caixa, aberturas dos cinco pavimentos e varandas efetivamente incluídas. Confirmar ausência das outras duas entradas, da placa removida, escada/patamar removidos e ressaltos removidos.

Não contar `balcony_slab` da receita como varandas já extraídas; conferir a cena exportada. Não anunciar apartamentos ou escadas internas existentes: são apenas fachadas e backing exterior.

### 7. Validação de recurso e preservação — 5 min

- Índices/acessores/chunks/imagens decodificáveis; zero faces degeneradas; bases tangentes válidas.
- Retidos integralmente: comparar multiconjuntos de triângulos com todos os atributos/material, não somente AABB/quantidade.
- Recortados: comparar cobertura orientada e canais interpolados contra o baseline restrito à faixa. A triangulação pode mudar, então não exigir diagonais idênticas.
- Imagens antigas e materiais reutilizados exatos; novas faces declaradas em lista separada.
- Fonte/STOP/canônicos/saves inalterados.

Esquema de resultado do verificador: `passed`, `checks>0`, `errors`, `source_sha256`, `model_hashes`, `preservation_scope`, `new_faces`. `passed:true` com zero verificações é inválido.

### 8. Criar inspeção isolada da seção — 4 min

Não alterar a bancada entregue em `.../detached-columns120/inspecao-godot/`.

Usar como fonte de apresentação:

- `.../detached-columns120/inspecao-godot/entrada_inspecao_livre.tscn`;
- `.../detached-columns120/inspecao-godot/inspection_free.gd`.

Adaptar apenas a nova cópia: `ModeloCorrigido` passa a instanciar `secao_fechada.tscn`; manter o alvo da entrada X≈7,5 e o atalho 6, que já enquadra a AABB real do modelo. Manter F, órbita/pan, WASD/QE e reset. Não alterar o script/cena original.

`project.godot` novo deve manter Compatibility/MSAA do viewer existente, sem autoloads; usar diretório de usuário exclusivo para não tocar saves.

### 9. Inspecionar a geometria exportada, não o viewport de autoria — 5 min

Capturas nativas em pasta fresca `captures/` da revisão:

- frente inteira da seção;
- oblíqua mostrando entrada e uma lateral;
- traseira existente;
- vista elevada mostrando cobertura;
- detalhe de cada interface sem tampa, explicitamente diagnóstico.

Abrir/inspecionar todas as imagens: não aceitar corte pela metade, fundo vazando no encontro fachada/tampa, pedaços flutuantes ou roof hardware seccionado. Se um detalhe não for legível, produzir close do modelo; uma ampliação artificial não comprova encaixe.

Comparação da frente ao baseline: mesma luz/perspectiva sempre que possível; mudança de enquadramento da seção isolada é apresentação, não melhoria geométrica.

### 10. Entregar a seção e parar — 3 min

Fornecer `secao_miolo.glb`, wrappers/tampas, manifesto e prévia inspecionada; distinguir **miolo técnico aberto** de **seção fechada de inspeção**. Criar `Ver secao modular.vbs` somente quando a bancada estiver validada; seu alvo deve ser a nova bancada, sem redirecionar `Ver entrada corrigida.vbs`.

Exercitar o launcher real e verificar que a seção aparece no Godot e que F/órbita/zoom/reset funcionam. Mostrar a prévia e pedir revisão dessa única seção. **Não seguir corrigindo o prédio antigo ou já montar seis cópias como nova entrega principal.**

Registrar a produção planejada/validada somente na entrada pertinente do backlog/documento de produção, sem marcar aceite estético automático. Handoff/jornal só com autorização explícita. O catálogo principal permanece intocado; existe viewer equivalente para este estudo, não criar outro serviço/catalog por conveniência.

## Fase posterior — junção e montagem procedural, após revisão da seção

### 11. Bancada de duas seções — 4 min

Duas cópias são um **teste de junção**, não uma opção final de geração. Posicionar em X=0 e X=W, sem escala; ocultar tampas no encontro e manter duas tampas externas.

Inspecionar parede frontal, traseira, topo/roof e base no encontro. Testar ausência de vão e de superfície coplanar duplicada em amostras finitas; distinguir amostragem de certificação total. Caso o corte deixe faces em X=W e X=0, atribuir um dono ou retirar a tampa interna — não esconder z-fighting aumentando a sobreposição ou adicionando faixa cosmética.

A largura deve vir de `section_width` no manifesto. Não usar AABB contendo beirais para o passo de repetição.

### 12. RED do layout 3–6 — 3 min

Na bancada nova, adicionar primeiro `section_layout_checks.gd` do Apêndice B. Usar inicialmente um `section_layout.gd` com métodos declarados mas sem implementação para provar o RED de resultado; preservar o log. Não considerar “script não encontrado” como única evidência de sensibilidade do contrato.

Comando exato futuro, da raiz do workspace:

```bash
'C:/Projects/_tools/Godot_v4.7.2-stable_win64.exe' --headless --path 'C:/Projects/jogo godot 2/output/soviet-housing-video-exterior/review-65/khrushchyovka-section01/inspecao' --script res://section_layout_checks.gd
```

Esperado RED: `SECTION_LAYOUT_RESULT` com `passed:false`, `checks>0`, saída 1 e erros de resultado enumerados; não prosseguir com erro de parse.

### 13. GREEN do layout — 4 min

Implementar `section_layout.gd` do Apêndice A, repetir o comando. Esperado: exatamente um marcador `SECTION_LAYOUT_RESULT`, `passed:true`, `checks>0`, `errors:[]`, saída 0, nenhum `SCRIPT ERROR`, `Parse Error` ou erro real do motor.

O teste cria um miolo vazio com marcadores de junção para isolar o algoritmo. **Ele não conta como validação visual, GLB ou gameplay.** O motor realmente carregado precisa ser conferido; documentação consultada não substitui execução.

### 14. Instanciar o módulo real para os quatro comprimentos — 5 min

Reutilizar o miolo em memória por PackedScene; não gerar quatro pacotes duplicados de mesh/texturas. Montar 3, 4, 5 e 6, verificando:

- número de seções/entradas igual à contagem solicitada;
- transformações X=`i×W`, Y=Z=0 e escala 1;
- apenas duas tampas externas;
- teto/base/parede sem lacunas visíveis nos encontros;
- mesmo hash do asset fonte em todas as cópias.

Para W=18, os comprimentos de encaixe são 54, 72, 90 e 108 unidades; projeções de cobertura/equipamento podem alterar o limite visual externo. Não esticar um prédio de três entradas para parecer seis.

Política inicial: quantidade explícita para inspeção. A função de seed só fornece uma escolha reprodutível opcional entre 3 e 6, sem tocar o RNG global. Não escolher frequência, pesos ou variação de desgaste neste marco; repetição idêntica é intencional conforme o pedido.

### 15. Validar reconfiguração e entregar o montador — 4 min

Exercitar troca 3→6→3 na bancada: sem filhos velhos, sem acúmulo de tampas, sem `queue_free` deixando duplicatas durante o frame de montagem. O montador não roda em `_process` nem refaz geração todo frame.

Nova captura para 3 e 6 e close do encontro; entregar launcher da bancada. Isso ainda não integra o gerador da campanha. Só abrir um plano de integração depois de o usuário aprovar a seção e a montagem.

## TDD e checkpoints

1. Contrato de recorte definido independentemente do builder → fixtures RED → implementação mínima GREEN → controles de mutação que falham.
2. Extrair GLB fresco → validar recurso/preservação → render reimportado → revisar aparência.
3. Só após revisão, layout RED → GREEN → teste com o asset real → capturas dos encontros.
4. Checkpoints com hashes em cada fase: fonte, producer, testes, GLB, capturas, launcher. Dois rebuilds frescos devem comprovar repetibilidade quando a receita estiver concluída; não reutilizar logs antigos como evidência do export novo.
5. Sem Git, checkpoints substituem commits neste workspace. Sem alteração ao runner/scheduler/STOP.

Para mudanças em scripts/cenas/assets produtivos, executar o processo de regressão documentado após autorização e registrar eventual bloqueio do STOP. Testes de lógica/recursos da bancada não certificam gameplay da campanha. Este turno não executa testes, renders, builds ou importações: somente o Markdown é escrito.

## Riscos e decisões abertas

- **Tamanho da seção:** W=18 é o primeiro corte proposto que preserva a entrada revisada e sua vizinhança. Se “pequena” significar menos largura visual, revisar o enquadramento do módulo antes de produzir outro desenho de fachada; não reduzir escala global.
- **Cortes não são triviais:** várias superfícies atravessam a fronteira. Cortar só pelo AABB ou reexecutar o builder antigo pode produzir buracos/perdas de correções.
- **Empenas e cobertura:** não repetir as duas laterais fechadas a cada unidade. As bordas de cobertura que estavam nas extremidades do prédio antigo não viram automaticamente fronteiras de cada seção.
- **Roof hardware:** objetos discretos atravessando o limite não devem ser amputados. Exigem classificação local antes do export.
- **Imagens atlas:** repetição idêntica repete desgaste. Isso é aceitável para o primeiro sistema; variações ficam separadas e posteriores, sem reabrir reboco encerrado.
- **Direitos/história:** este plano não certifica série histórica exata ou fidelidade construtiva; reusa o asset local e um princípio modular escolhido para o jogo.
- **Lados não vistos:** reutilizar o verso existente é herdar uma aproximação, não reconstrução real. Não inventar interiores ou novas fachadas laterais detalhadas.
- **Performance:** poucas instâncias não eliminam custo de draw calls/triângulos. Não prometer FPS ou economia de GPU sem medir o conjunto de seis no hardware real.
- **Escopo:** primeiro uma seção acabada para revisão; não transformar isso em refazer simultaneamente 3–6 edifícios.

## Apêndice A — layout posterior completo (não criar neste turno)

Arquivo futuro: `.../inspecao/section_layout.gd`.

```gdscript
extends RefCounted

static func count_for_seed(seed_value: int) -> int:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	return rng.randi_range(3, 6)

static func positions(count: int, width: float) -> Array[Vector3]:
	var result: Array[Vector3] = []
	if count < 3 or count > 6 or not is_finite(width) or width <= 0.0:
		return result
	for i in range(count):
		result.append(Vector3(float(i) * width, 0.0, 0.0))
	return result

static func make_row(body: PackedScene, west: PackedScene, east: PackedScene,
		count: int, width: float) -> Node3D:
	var offsets: Array[Vector3] = positions(count, width)
	if offsets.is_empty() or body == null or west == null or east == null:
		return null
	var row := Node3D.new()
	row.name = "Secoes"
	for i in range(count):
		var raw: Node = body.instantiate()
		if not raw is Node3D:
			raw.free()
			row.free()
			return null
		var section: Node3D = raw
		row.add_child(section)
		section.name = "Secao_%02d" % i
		section.transform = Transform3D(Basis.IDENTITY, offsets[i])
		section.owner = row
	for entry in [[west, "TampaOeste", Vector3.ZERO],
			[east, "TampaLeste", Vector3(float(count) * width, 0.0, 0.0)]]:
		var cap_scene: PackedScene = entry[0]
		var raw_cap: Node = cap_scene.instantiate()
		if not raw_cap is Node3D:
			raw_cap.free()
			row.free()
			return null
		var cap: Node3D = raw_cap
		row.add_child(cap)
		cap.name = entry[1]
		cap.transform = Transform3D(Basis.IDENTITY, entry[2])
		cap.owner = row
	return row
```

Contrato indispensável das tampas: raiz local no seu próprio plano de encaixe X=0. A esquerda cresce para o lado interno +X; a direita cresce para o lado interno −X; remates exteriores explicitamente declarados podem ultrapassar esse plano. O asset `tampa_direita.glb` não pode reter um offset global de 18 e receber mais `count×18` em runtime.

O montador cria uma árvore nova fora da cena ativa; o chamador só substitui a árvore anterior depois que a nova veio válida. A árvore antiga é removida de seu parent antes de ser liberada; rollback em erro mantém a anterior. Esse contrato pertence ao wrapper de inspeção, não ao gerador da campanha.

## Apêndice B — teste posterior completo do layout

Arquivo futuro: `.../inspecao/section_layout_checks.gd`.

```gdscript
extends SceneTree

const Layout = preload("res://section_layout.gd")
var checks := 0
var errors: Array[String] = []

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		errors.append(label)

func piece() -> PackedScene:
	var root := Node3D.new()
	var marker := Marker3D.new()
	marker.name = "Join"
	root.add_child(marker)
	marker.owner = root
	var scene := PackedScene.new()
	check(scene.pack(root) == OK, "pack fixture")
	root.free()
	return scene

func _initialize() -> void:
	var scene := piece()
	for count in range(3, 7):
		var points: Array[Vector3] = Layout.positions(count, 18.0)
		check(points.size() == count, "offset count %d" % count)
		for i in range(points.size()):
			check(points[i] == Vector3(float(i) * 18.0, 0.0, 0.0),
				"offset %d %d" % [count, i])
		var row: Node3D = Layout.make_row(scene, scene, scene, count, 18.0)
		check(row != null, "row exists %d" % count)
		if row == null:
			continue
		check(row.get_child_count() == count + 2, "only two caps %d" % count)
		for i in range(count):
			var node: Node3D = row.get_node("Secao_%02d" % i)
			check(node.position == Vector3(float(i) * 18.0, 0.0, 0.0), "placement")
			check(node.basis == Basis.IDENTITY, "no scale or rotation")
			check(node.owner == row, "owned instance")
		var west: Node3D = row.get_node("TampaOeste")
		var east: Node3D = row.get_node("TampaLeste")
		check(west.position == Vector3.ZERO, "west exterior")
		check(east.position == Vector3(float(count) * 18.0, 0.0, 0.0), "east exterior")
		row.free()
	for count in [-1, 0, 1, 2, 7]:
		check(Layout.positions(count, 18.0).is_empty(), "reject count %d" % count)
	for width in [0.0, -1.0, INF, NAN]:
		check(Layout.positions(3, width).is_empty(), "reject bad width")
	check(Layout.make_row(null, scene, scene, 3, 18.0) == null, "missing body")
	check(Layout.make_row(scene, null, scene, 3, 18.0) == null, "missing west")
	check(Layout.make_row(scene, scene, null, 3, 18.0) == null, "missing east")
	for seed_value in [0, 1, 42, 1000]:
		var count: int = Layout.count_for_seed(seed_value)
		check(count >= 3 and count <= 6, "seed range")
		check(count == Layout.count_for_seed(seed_value), "seed repeats")
	print("SECTION_LAYOUT_RESULT ", JSON.stringify({
		"passed": errors.is_empty(), "checks": checks, "errors": errors,
		"scope": "layout only; synthetic nodes, not model or gameplay validation"
	}))
	quit(0 if errors.is_empty() else 1)
```

Antes de chamar esse código de pronto, executar o RED/GREEN no motor instalado; este plano apenas define o contrato e fornece o código proposto. Acrescentar um teste de raiz não-Node3D e reconfiguração no wrapper quando os assets reais forem conectados.

## Definição de pronto desta primeira entrega

- Uma seção isolada derivada da revisão atual, não uma réplica do prédio inteiro em miniatura.
- Uma entrada com todas as correções preservadas.
- Planos de encaixe explícitos, tampas separadas e nenhum componente discreto amputado sem decisão.
- GLB reimportado, validado e visto em capturas atuais, incluindo cobertura e traseira.
- Launcher próprio realmente testado e prévia entregue.
- Aceite humano pendente até o usuário revisar; nada integrado na campanha.
- Montagem de 3–6 continua como próximo marco condicionado, não como implementação já realizada.
