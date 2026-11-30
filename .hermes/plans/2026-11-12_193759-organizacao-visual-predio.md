# Plano — organização visual do bloco residencial

## Objetivo

Organizar a leitura do prédio inteiro por módulos arquitetônicos coerentes, preservando as correções recentes e aprovando a composição geral antes de alterar novas partes da geometria.

## Escopo e estado deste documento

- Este é um **plano**, não autorização para executar alterações agora.
- A solicitação é interpretada como **organização visual do edifício**, pois o usuário respondeu à dúvida de escopo mostrando a vista geral do modelo; não como reorganização de pastas ou da árvore do Godot.
- A primeira entrega será um diagnóstico visual numerado e uma proposta de composição. **Não uniformizar automaticamente todas as janelas, trocar todas as varandas, mudar as três entradas ou reconstruir o prédio.**
- As tarefas 1–8 têm escopo definido. A implementação geométrica descrita nos marcos posteriores depende da aprovação da proposta e de um contrato numérico específico. Sem isso, o implementador deve parar naquele gate, não inventar coordenadas ou gosto do usuário.
- Somente este Markdown foi criado nesta rodada. Não executar nenhum comando abaixo durante o modo de planejamento.

## Contexto verificado

### Projeto e governança

- Workspace: `C:/Projects/jogo godot 2`.
- Ler `AGENTS.md`, `.regression/README.md` e `.regression/project.json` antes de executar.
- A consulta atual de `git status --short` e `git branch --show-current` retornou `fatal: not a git repository`. **Não executar `git init`, commits, push, reset ou limpeza para contornar isso.** Substituir os marcos de commit por recibos imutáveis com hashes. Caso um repositório seja disponibilizado depois, commits pequenos só com autorização separada.
- Preservar `C:/Projects/regression-automation/state/STOP`; nunca removê-lo para conseguir um GREEN.
- Owner desta sequência: `soviet-housing-conversation-video-exterior`.
- Outros chats trabalham em outros assets. Não usar seus snapshots como fila de trabalho nem alterar arquivos de suas produções.

### Fonte efetiva, não o modelo canônico antigo

Entrada de inspeção atual:

`docs/main/references/soviet-buildings/free-inspection120.json`

Ela aponta para o modelo:

`output/soviet-housing-video-exterior/review-65/entry-wall-overlays120/candidate/bloco_baixo_video_envelhecido_parede_sem_ressaltos.glb`

SHA-256 congelado para este plano:

`529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f`

Inventário desse arquivo: **134 definições de malha e 104416 triângulos**. Metadados históricos indicam cinco pavimentos, 18 módulos e largura artística de 54 unidades; esses metadados ajudam a localizar peças, mas **não comprovam a posição atual de cada componente depois das revisões**.

Inspeção atual:

- Projeto: `output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot/project.godot`.
- Cena: `output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot/entrada_inspecao_livre.tscn`.
- Câmera: `output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot/inspection_free.gd`.
- Harness: `output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot/free_inspection_checks.gd`.
- Motor já exercitado: `C:/Projects/_tools/Godot_v4.7.2-stable_win64.exe`.
- Launchers: `Ver entrada corrigida.vbs` e `Abrir entrada corrigida no Godot.vbs`.

O catálogo existente tem `Abrir catálogo visual.lnk` e `Catalogo visual.html`; o HTML é informativo. **Não criar outro catálogo, abrir o catálogo para provocar rebuild ou promovê-lo como parte desta correção.** A avaliação permanece no projeto isolado de inspeção.

### O que a imagem permite concluir

- Há três conjuntos de entrada com aparências diferentes.
- A entrada intermediária revisada não tem o mesmo acabamento/desenho das duas entradas azuladas das extremidades.
- Existem tipos diferentes de varanda aberta/fechada, caixilharia e painéis.
- Alguns vãos têm posições e tamanhos diferentes no trecho intermediário.
- Esses fatos **não comprovam** que toda assimetria ou diferença de janela está errada: parte pode pertencer à referência ou a vãos de circulação. Não inventar uma planta interna para justificar ou remover essas diferenças.

O próprio `tools/soviet_housing/video_exterior/build.py` contém `balcony_schedules`, variações por pavimento e ajustes locais de referência. Portanto, não transformar a variedade existente inteira em um defeito.

### Correções que não podem regredir

Na entrada revisada: porta e batente no chão; sem escada/patamar; suportes estreitos girados, cinzas e encurtados em profundidade; cobertura já baixada; reboco no lugar do azul; caixa baixada; plaquinha branca removida; ressaltos cosméticos da parede removidos. Preservar a janela e o peitoril já corrigidos, os acabamentos salvos, os modelos históricos e os canônicos de `assets/environment_3d/soviet_housing/`.

O vão lateral atual é nominalmente 0,94 na escala do modelo. A cápsula do script `scripts/isometric_actor_3d.gd` usa raio 0,24 e altura 0,8. A passagem foi verificada em uma bancada isolada, **não na campanha**. Não transformar esse teste em certificação de acessibilidade ou validação de um avatar humano de outra escala.

## Arquitetura / abordagem proposta

Tratar o edifício em três escalas: **composição geral → famílias de componentes → detalhes locais**. Criar primeiro um inventário ligado ao hash atual e uma prancha frontal com eixos/pavimentos; depois propor uma linguagem comum para as entradas e uma regra explícita de repetição/variação das janelas e varandas, mantendo o telhado atual como elemento contínuo. Implementar apenas a primeira família aprovada em um derivado novo, comparar com a fachada inteira e só então avançar para a próxima.

Não reexecutar `tools/soviet_housing/video_exterior/build.py` como se ele reconstruísse a revisão atual: seu output padrão é `review-64/candidate` e ele não incorpora sozinho todas as cirurgias posteriores. Reutilizar os helpers de leitura/exportação dos derivados e manter os scripts históricos intocados.

## Direção visual proposta — ainda não aprovada

1. **Entradas:** usar uma mesma família arquitetônica nas três entradas, com material e proporções coerentes. A entrada revisada é a candidata inicial de referência, não uma aprovação automática para copiá-la. A proposta deve mostrar quais partes seriam repetidas e quais continuariam diferentes.
2. **Janelas:** conferir os eixos dentro de cada faixa vertical. Corrigir somente desvios não sustentados pelas referências; não deslocar vãos de circulação para forçar uma grade residencial uniforme.
3. **Varandas:** manter variedade de uso/desgaste, mas separar isso de mudanças gratuitas de largura, profundidade ou alinhamento. A regra de família estrutural vem antes de cor e envelhecimento.
4. **Cobertura:** preservar a cobertura existente e seus equipamentos. Só alterar um elemento quando uma incompatibilidade visível e localizada for demonstrada; não inventar uma redistribuição de volumes técnicos.
5. **Materiais:** não reiniciar refinamento do reboco. Harmonizar somente diferenças da família que estiver sendo corrigida, reutilizando materiais existentes quando apropriado.

**Não buscar simetria perfeita. Buscar uma regra que explique a composição sem apagar a identidade do prédio.**

## Caminhos de trabalho futuros

Criar somente após autorização de execução e verificação de colisões/ownership:

- Tooling novo: `tools/soviet_housing/facade_organization121/`.
- Evidências e estudos: `output/soviet-housing-video-exterior/review-65/facade-organization121/`.
- Estado de proposta: `output/soviet-housing-video-exterior/review-65/facade-organization121/proposal.json`.
- Mapa de componentes: `output/soviet-housing-video-exterior/review-65/facade-organization121/component-map.json`.
- Prancha: `output/soviet-housing-video-exterior/review-65/facade-organization121/proposta-fachada.png`.
- Aprovação específica: `output/soviet-housing-video-exterior/review-65/facade-organization121/layout-approval.json`.

Esses caminhos são **propostos**, não arquivos já implementados. Se qualquer namespace pertencer a outra produção, não sobrescrever: registrar o bloqueio e escolher um namespace próprio antes de executar.

## Tarefas de 2–5 minutos

### 1. Conferir a origem e os limites — 3 minutos

Arquivos: `AGENTS.md`, `.regression/README.md`, `.regression/project.json`, `docs/main/references/soviet-buildings/free-inspection120.json` e `output/soviet-housing-video-exterior/review-65/entry-wall-overlays120/claim.json`.

Comando somente leitura, a partir da raiz do workspace:

```bash
python -c "import pathlib,json,hashlib; r=pathlib.Path.cwd(); p=json.loads((r/'docs/main/references/soviet-buildings/free-inspection120.json').read_text()); h=hashlib.sha256(pathlib.Path(p['model']).read_bytes()).hexdigest(); assert h==p['model_sha256']=='529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f'; assert pathlib.Path('C:/Projects/regression-automation/state/STOP').exists(); print('SOURCE_OK STOP_PRESENT')"
```

Esperado: `SOURCE_OK STOP_PRESENT`, saída 0. Se o modelo mudou, parar para reconciliar a revisão; não atualizar o hash do plano silenciosamente.

### 2. Congelar o inventário sem copiar o GLB — 5 minutos

Criar, na execução futura, `tools/soviet_housing/facade_organization121/audit.py` com o código completo do Apêndice A. Ele lê o modelo apontado pela inspeção e gera apenas um relatório JSON novo; não gera arte, não reexporta geometria e não altera o pointer.

Aplicar TDD com o Apêndice B antes de implementar o auditor. O RED inicial pode ser `ModuleNotFoundError` enquanto o módulo ainda não existe; isso é RED de tooling, **não prova de defeito arquitetônico**. Depois da implementação:

```bash
python -m unittest discover -s tools/soviet_housing/facade_organization121 -p 'test_audit.py' -v
```

Esperado: quatro testes, `OK`, saída 0. Em seguida:

```bash
python tools/soviet_housing/facade_organization121/audit.py
```

Esperado: `BASELINE_OK meshes=134 triangles=104416`, saída 0, e relatório novo em `output/soviet-housing-video-exterior/review-65/facade-organization121/baseline.json`. Se o relatório existir, o auditor deve recusar, não sobrescrever.

**Checkpoint 01:** arquivar hashes do auditor, teste, relatório e fonte; não fazer commit neste workspace sem Git.

### 3. Mapear as três entradas no export atual — 5 minutos

Usar `baseline.json`, `tools/soviet_housing/video_exterior/build.py` e os claims das revisões locais para escrever `component-map.json`. Localização inicial por metadados históricos: esquerda X≈−16,5; intermediária revisada X≈7,5; direita X≈22,5. Confirmar limites reais antes de usá-los para uma edição.

Cada entrada terá registros separados para porta/batente/ferragens, parede do vão, cobertura/rufos/lâmpada, suportes/remates, degraus/patamar, caixa e placa. Para cada componente, registrar `mesh`, `primitive`, IDs de triângulos atuais, material, limites XYZ, hash de origem e status `confirmed` ou `unresolved`.

Não selecionar tudo dentro de uma caixa XYZ: paredes longas, janelas vizinhas e lotes de material são compartilhados. Não contar `components` histórico como geometria já selecionada. Um componente incerto fica `unresolved` e bloqueia a respectiva alteração.

Verificação, ajustando apenas o conteúdo real do arquivo criado, não as regras:

```bash
python -c "import json,pathlib; p=pathlib.Path('output/soviet-housing-video-exterior/review-65/facade-organization121/component-map.json'); d=json.loads(p.read_text()); assert d['source_sha256']=='529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f'; assert set(d['entrances'])=={'left','middle','right'}; assert all('components' in v for v in d['entrances'].values()); print('ENTRANCE_MAP_3_SECTORS')"
```

Esperado: `ENTRANCE_MAP_3_SECTORS`. Isso verifica o mapa, não aprova seus seletores: a revisão visual e a comparação com os triângulos continuam obrigatórias.

### 4. Registrar as vistas atuais e os controles preservados — 4 minutos

Não abrir ou fechar janelas alheias. Reutilizar o harness privado existente, após confirmar que ele ainda usa o mesmo hash do modelo.

Criar somente uma pasta nova de evidências:

```bash
python -c "from pathlib import Path; Path('output/soviet-housing-video-exterior/review-65/facade-organization121/baseline-views').mkdir(parents=True,exist_ok=False)"
FREE_INSPECTION_BASELINE=0 FREE_INSPECTION_OUTPUT='C:/Projects/jogo godot 2/output/soviet-housing-video-exterior/review-65/facade-organization121/baseline-views' 'C:/Projects/_tools/Godot_v4.7.2-stable_win64.exe' --path 'C:/Projects/jogo godot 2/output/soviet-housing-video-exterior/review-65/detached-columns120/inspecao-godot' --resolution 1300x1000 --position -10000,-10000 --audio-driver Dummy --script res://free_inspection_checks.gd
```

Esperado: marcador único `FREE_INSPECTION_RESULT`, `passed:true`, `checks:28`, saída 0, sem `SCRIPT ERROR`, `Parse Error` ou `ERROR:`. Conferir `validation.json` e decodificar as três imagens; registrar as dimensões reais. A vista `predio-inteiro.png` é o baseline nativo geral; não é teste de organização arquitetônica.

### 5. Fazer uma prancha de diagnóstico sem remodelar — 5 minutos

Arquivo: `.../facade-organization121/proposta-fachada.png`.

Usar a captura atual do próprio modelo, não ampliar o anexo pequeno do usuário para inventar detalhes. A prancha deve ter:

- topo: vista geral atual, sem cortes no prédio;
- base: três recortes de entrada com a mesma escala de exibição;
- rótulos A/B/C e os centros das entradas;
- marcações separadas para diferenças de entrada, eixos de janela e famílias de varanda;
- legenda com três classes: `diferença observada`, `hipótese a conferir`, `correção proposta`.

Nenhum desenho sobre a imagem deve ser apresentado como geometria já produzida. Inspecionar a prancha no tamanho de exibição e registrar o hash da captura usada e dos recortes. Se o detalhe estiver ilegível, produzir um close nativo do modelo na etapa de execução, não adivinhar nem solicitar ao usuário algo que o projeto já pode capturar.

### 6. Especificar a regra de composição — 5 minutos

Arquivo: `.../facade-organization121/proposal.json`.

Definir, em texto inequívoco e com uma região de imagem para cada item:

- `entrances`: proposta de família comum; partes repetidas e exceções;
- `windows`: eixos considerados corretos; desvios que realmente precisam de correção; vãos diferentes a preservar;
- `balconies`: estrutura comum versus variações de fechamento/material;
- `roof`: elementos preservados e somente os conflitos comprovados;
- `preserve`: todas as correções recentes;
- `not_in_scope`: interior, campanha, novo estilo, novo reboco, randomização e novos assets.

Prioridade sugerida: **entradas → alinhamentos comprovadamente errados → estrutura das varandas → acabamento residual**. Não começar distribuindo manchas, ruído ou cores para disfarçar composição ruim.

### 7. Gate de aprovação visual — 2 minutos de preparação, espera do usuário fora da estimativa

Mostrar a prancha e propor uma única primeira decisão: usar ou não a entrada revisada como família para as outras duas. Explicar que diferenças de janelas/varandas ainda serão avaliadas separadamente.

Registrar `layout-approval.json` somente após uma resposta que realmente resolva a decisão, com hash da prancha e o escopo aceito. Antes disso, `approved:false`. Uma resposta genérica “continue” não significa aprovação de todos os deslocamentos, materiais ou três entradas.

**Saída desta fase:** diagnóstico visual e regra de composição aprovável, não prédio reconstruído. Se houver referência insuficiente para mudar o ritmo dos vãos, deixar esses vãos intactos.

### 8. Fechar o contrato do primeiro incremento — 5 minutos

Depois da aprovação, criar `.../facade-organization121/entry-family-contract.json` para **uma única entrada ainda antiga**, escolhida pela ordem esquerda e depois direita. Não mudar as duas ao mesmo tempo.

O contrato deve conter fonte/hash, seletores atuais confirmados, componentes a substituir/reutilizar, transformações numéricas, geometria de parede/vão que precisa acompanhar e inventário esperado. Não copiar apenas a porta para dentro de uma abertura incompatível. Se o usuário aprovar repetir o conjunto inteiro, resolver também cobertura, apoios, chão, lâmpada e equipamentos; se aprovar só família/material, não converter isso em autorização para baixar portas ou remover degraus.

**Gate:** nenhum campo necessário pode ficar implícito ou ser preenchido com “ajustar até ficar bom”. Se forem necessárias novas coordenadas estéticas, mostrá-las na proposta antes de escrever o builder. Este contrato permite um plano de implementação geométrica completo sem adivinhar a intenção.

## Marcos condicionais de implementação — não executar sem o gate acima

Cada marco abaixo deve ser dividido em tarefas de 2–5 minutos na execução. Não iniciar uma segunda família enquanto a primeira tiver defeito visível ou aceite pendente.

### Marco E1 — primeira entrada

Arquivos futuros: `tools/soviet_housing/facade_organization121/test_entry_family.py` e `tools/soviet_housing/facade_organization121/build_entry_family.py`.

TDD obrigatório:

1. Teste independente do contrato aprovado: forma/posição/material previstos, vão livre e ausência dos elementos explicitamente substituídos. O baseline deve falhar **no critério aprovado**, não por caminho inexistente.
2. Guardas para fonte divergente, destino existente, saída fora do namespace e owner incorreto.
3. Builder mínimo de derivado, sem alterar `tools/soviet_housing/video_exterior/build.py` nem os scripts de revisões anteriores.
4. GREEN exige todos os cantos exportados e materiais fora da seleção preservados, recursos válidos e zero degenerados. Igualdade de contagem ou AABB sozinha não comprova preservação.
5. Dois builds em processos separados e diretórios novos. Comparar bytes; se apenas equivalência geométrica passar, relatar isso em vez de chamar os arquivos byte-idênticos.
6. Reimportar no Godot, repetir a vista geral e o close da entrada alterada; fazer inspeção visual antes de publicar um novo pointer/launcher.
7. Checkpoint imutável de fonte, testes, export e capturas. Sem commit no estado atual sem Git.

O código geométrico deste marco **não está pré-escrito neste plano de direção**: ele depende do `entry-family-contract.json` aprovado, que ainda não existe. Não preencher essa lacuna por cópia cega ou seletores históricos.

### Marco E2 — segunda entrada

Reutilizar o mesmo procedimento e contrato sem duplicar algoritmos. Apenas adicionar os dados da segunda entrada e seus testes; excluir a primeira entrada corrigida do conjunto mutável e comprovar sua preservação. Novo close + nova fachada geral + gate de revisão.

### Marco J — janelas e varandas

Somente se a prancha demonstrar desvios e o usuário aprovar sua correção. Uma faixa vertical por vez, sem alterar as janelas/peitoris aprovados por conveniência; quando a mudança aprovada realmente atingir uma peça antes preservada, registrar explicitamente a supersessão limitada.

- Janelas: testar o eixo e os limites numéricos aprovados, mantendo dimensões/folhas quando não solicitadas.
- Varandas: tratar laje, painéis, caixilharia e retornos como conjunto; preservar fechamentos diferentes que tenham função visual definida.
- Não usar uma grade uniforme como teste universal: uma janela de circulação deslocada não é necessariamente defeito.

### Marco P — apresentação final

Criar cena de inspeção de revisão com o novo GLB, preservando a atual. Reutilizar a câmera livre e seus atalhos; atualizar `Ver entrada corrigida.vbs`, `Abrir entrada corrigida no Godot.vbs` e o default do projeto só depois de validar o candidato. Exercitar o launcher real e identificar o processo por projeto/cena; não reutilizar um PID histórico para fechar uma janela.

Atualizar apenas a entrada pertinente em `docs/main/ASSET_BACKLOG.md` e `docs/main/SOVIET_HOUSING_VIDEO_EXTERIOR.md`, com pointer novo em `docs/main/references/soviet-buildings/`. Não alterar handoff, jornal, catálogo principal, canônicos ou campanha sem autorização específica.

## Testes / aceitação

| Gate | Evidência exigida | Não significa |
|---|---|---|
| Identidade | Hash do modelo atual e STOP preservados | Aprovação estética |
| Diagnóstico | Prancha inspecionada e seletores atuais reconciliados | Autorização para corrigir toda assimetria |
| Direção | Aprovação ligada à prancha e à primeira família | Aprovação de todos os pavimentos |
| Recursos | GLB íntegro, índices/acessores/imagens válidos, zero degenerados | Fidelidade visual |
| Preservação | Cantos completos e materiais fora do alvo exatos | Que o alvo alterado ficou bonito |
| Passagem | Cápsula do projeto atravessa a região afetada nos dois sentidos; controle bloqueado detectado | Navegação/campanha ou acessibilidade certificadas |
| Visual | Frente geral, oblíqua e close atual do mesmo hash, sem buracos/interseções perceptíveis | Aceite humano automático |
| Entrega | Launcher real abre o novo arquivo e controles livres funcionam | Integração no jogo |

Não rodar agora `.regression/run.py`. Na execução futura, uma alteração restrita à bancada continua com validação isolada e o bloqueio de regressão geral registrado. Integração produtiva exige o runner documentado e resolução explícita do STOP pelo usuário; nunca removê-lo automaticamente.

## Riscos, trade-offs e perguntas abertas

1. **Família comum não é cópia obrigatória.** Ainda é preciso aprovar se as outras entradas recebem todo o conjunto revisado ou somente uma linguagem compatível.
2. **Assimetrias podem ser intencionais.** Confirmar fonte antes de alinhar vãos de circulação ou apagar variações de varanda.
3. **Metadados envelhecidos:** nomes e `components` podem descrever geometrias antigas; o GLB atual e seus triângulos são a fonte efetiva.
4. **Rerun global perigoso:** o builder64 pode desfazer portas, sills, colunas e acabamentos corrigidos posteriormente. Preferir derivado localizado.
5. **Escala:** as unidades são propostas artísticas. Não rotular medidas como reais do prédio nem presumir que a cápsula de 0,8 de altura representa uma pessoa em escala humana.
6. **Materiais no Godot:** há aviso herdado de canais UV distintos para normal/base color; comparar o resultado no renderer entregue, não prometer paridade com outro renderer.
7. **Concorrência e autoria:** não sobrescrever uma revisão de outro chat. Congelar e conferir hashes antes da publicação.
8. **Detalhe versus composição:** o sucesso desta etapa é uma regra visual legível na fachada inteira, não mais ruído de textura ou muitos testes verdes.
9. **Sem Git:** não criar um repositório para cumprir formalmente “commits frequentes”. Usar checkpoints rastreáveis neste projeto.

## Apêndice A — auditor futuro completo

Salvar **apenas ao executar o plano** em `tools/soviet_housing/facade_organization121/audit.py`:

```python
from pathlib import Path
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parents[3]
POINTER = ROOT / 'docs/main/references/soviet-buildings/free-inspection120.json'
OUTPUT = ROOT / 'output/soviet-housing-video-exterior/review-65/facade-organization121/baseline.json'
EXPECTED = '529ad7361eae624ac40fba7e4157db521f7cc73791424adab74b8b813877d13f'


def parse_json_chunk(raw):
    if len(raw) < 28:
        raise ValueError('Truncated GLB')
    magic, version, length = struct.unpack_from('<III', raw)
    if (magic, version, length) != (0x46546C67, 2, len(raw)):
        raise ValueError('Invalid GLB header')
    size, kind = struct.unpack_from('<II', raw, 12)
    end = 20 + size
    if kind != 0x4E4F534A or end + 8 > len(raw):
        raise ValueError('Invalid JSON chunk')
    binary_size, binary_kind = struct.unpack_from('<II', raw, end)
    if binary_kind != 0x004E4942 or end + 8 + binary_size != len(raw):
        raise ValueError('Invalid BIN chunk')
    return json.loads(raw[20:end])


def inventory(doc):
    rows = []
    triangles = 0
    for mi, mesh in enumerate(doc['meshes']):
        for pi, primitive in enumerate(mesh['primitives']):
            count = doc['accessors'][primitive['indices']]['count']
            if count % 3:
                raise ValueError('Non-triangle index count')
            material = primitive.get('material')
            rows.append({
                'mesh': mi,
                'mesh_name': mesh.get('name', ''),
                'primitive': pi,
                'triangles': count // 3,
                'material': material,
                'material_name': None if material is None else doc['materials'][material].get('name', ''),
                'attributes': dict(primitive['attributes']),
            })
            triangles += count // 3
    return {
        'mesh_definitions': len(doc['meshes']),
        'triangles_in_definitions': triangles,
        'primitive_inventory': rows,
        'nodes': doc['nodes'],
        'scenes': doc['scenes'],
        'default_scene': doc.get('scene', 0),
        'warning': 'Mesh definitions and historical component metadata are not current component selectors or world-space measurements.',
    }


def audit(pointer=POINTER, expected=EXPECTED):
    pointer = Path(pointer)
    data = json.loads(pointer.read_text(encoding='utf-8'))
    source = Path(data['model'])
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected or digest != data['model_sha256']:
        raise ValueError('Source hash mismatch')
    result = inventory(parse_json_chunk(raw))
    result.update(source_model=str(source), source_sha256=digest)
    return result


def main():
    result = audit()
    if (result['mesh_definitions'], result['triangles_in_definitions']) != (134, 104416):
        raise ValueError('Current inventory changed')
    if not Path('C:/Projects/regression-automation/state/STOP').is_file():
        raise ValueError('STOP missing; reconcile before execution')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open('x', encoding='utf-8') as file:
        json.dump(result, file, indent=2, ensure_ascii=False)
    print('BASELINE_OK meshes=134 triangles=104416')


if __name__ == '__main__':
    main()
```

Este auditor não lê coordenadas de triângulos nem substitui a validação geométrica. Sua finalidade limitada é congelar identidade e inventário real de primitives antes do mapa manual/verificado.

## Apêndice B — testes futuros completos do auditor

Salvar primeiro em `tools/soviet_housing/facade_organization121/test_audit.py`:

```python
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from audit import audit, inventory, parse_json_chunk


def document():
    return {
        'asset': {'version': '2.0'},
        'accessors': [{'count': 3}],
        'materials': [{'name': 'test_plaster'}],
        'meshes': [{'name': 'test_wall', 'primitives': [
            {'indices': 0, 'material': 0, 'attributes': {'POSITION': 1}}
        ]}],
        'nodes': [{'mesh': 0}],
        'scenes': [{'nodes': [0]}],
        'scene': 0,
    }


def container(doc):
    text = json.dumps(doc).encode('utf-8')
    text += b' ' * (-len(text) % 4)
    return (struct.pack('<III', 0x46546C67, 2, 28 + len(text))
            + struct.pack('<II', len(text), 0x4E4F534A) + text
            + struct.pack('<II', 0, 0x004E4942))


class AuditTests(unittest.TestCase):
    def test_inventory_preserves_identity(self):
        result = inventory(document())
        self.assertEqual(result['mesh_definitions'], 1)
        self.assertEqual(result['triangles_in_definitions'], 1)
        self.assertEqual(result['primitive_inventory'][0]['material_name'], 'test_plaster')
        self.assertEqual(result['nodes'], [{'mesh': 0}])

    def test_invalid_header_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Truncated|header'):
            parse_json_chunk(b'not a glb')

    def test_nontriangle_count_is_rejected(self):
        doc = document()
        doc['accessors'][0]['count'] = 4
        with self.assertRaisesRegex(ValueError, 'Non-triangle'):
            inventory(doc)

    def test_pointer_hash_is_bound_to_actual_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / 'synthetic.glb'
            model.write_bytes(container(document()))
            digest = hashlib.sha256(model.read_bytes()).hexdigest()
            pointer = root / 'pointer.json'
            pointer.write_text(json.dumps({'model': str(model), 'model_sha256': digest}), encoding='utf-8')
            self.assertEqual(audit(pointer, digest)['source_sha256'], digest)
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                audit(pointer, '0' * 64)


if __name__ == '__main__':
    unittest.main()
```

Os testes usam um container sintético mínimo apenas para conferir o auditor; não são validação de GLB renderizável nem gameplay. Antes de executá-los, definir `TMPDIR` para o scratch configurado pelo Hermes se o processo não herdar esse ambiente; não criar fixtures em diretórios de assets.

## Definição de pronto do primeiro marco

- Modelo atual identificado pelo hash congelado; nenhuma regressão de origem.
- Inventário auditado e mapa das três entradas sem seletores presumidos.
- Prancha atual legível com diagnóstico e proposta separados.
- Primeiro padrão arquitetônico explicitamente escolhido, ou uma pergunta de decisão ainda aberta registrada.
- Nenhum modelo refeito, campanha alterada ou aprovação estética inventada para preencher a ausência dessa escolha.
