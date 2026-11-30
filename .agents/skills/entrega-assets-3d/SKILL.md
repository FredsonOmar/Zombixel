---
name: entrega-assets-3d
description: Organize, verify, and deliver finished 3D assets. Use for complete models, reusable parts, and textures in the asset library, including cleanup of superseded work files in the project and library.
---

# Entrega de assets 3D

Reúna versões finais de modelos 3D que evoluíram em cenas, scripts, materiais ou múltiplas revisões. Entregue cada modelo completo e seus assets reutilizáveis em pastas claras do CommandDeck e deixe o projeto com nomes reconhecíveis.

## Defina o escopo

- Trabalhe somente no modelo ou conjunto que o usuário indicou, a menos que ele peça para fazer isso no projeto inteiro.
- Não conclua que todo arquivo antigo está sem uso apenas porque deixou de aparecer na entrega final. Confira referências no projeto antes da limpeza. Preserve assets compartilhados e fontes de outros trabalhos.

Quando o usuário pedir o projeto inteiro:

- Percorra o projeto e agrupe os modelos e cenas 3D, prévias, scripts de montagem, texturas, materiais, sons e arquivos de origem. Consulte os catálogos e as referências existentes para reconhecer as dependências e a intenção de cada asset.
- Resolva a versão final para cada modelo com base nas mudanças aceitas pelo usuário. Relacione cada modelo principal aos componentes reutilizáveis e dependências. Inclua todos os modelos concluídos dentro do escopo.
- Preserve separadas as linhas de trabalho que tenham finalidades distintas. Continue com os grupos cujo estado final está claro enquanto investiga um grupo ambíguo.
- Faça um inventário de arquivos compartilhados e referências antes de mover ou remover qualquer coisa. Reutilize o mesmo arquivo quando vários modelos usam a mesma textura ou componente, sem quebrar referências existentes.
- Compare o inventário final com as pastas atuais do projeto e da biblioteca. Identifique origens e duplicatas por referência e hash. Relate o que foi incorporado, reaproveitado ou deixado de fora.
- Faça a limpeza de cada modelo entregue após verificar a versão final e suas dependências, conforme a seção abaixo.

## Localize a versão final

- Leia as instruções `AGENTS.md` do projeto e observe as alterações atuais antes de editar arquivos.
- Use as solicitações e correções visuais do usuário para identificar o estado aceito. Uma revisão com número maior ou timestamp recente, por si só, não estabelece que ela é a entrega final.
- Em prévias montadas em runtime, leia o launcher e a cadeia de cenas e scripts que ele carrega. Incorpore geometria, materiais, texturas, animações, sons e outros recursos que aparecem apenas durante a prévia.
- Preserve uma cena nativa Godot quando ela mantém interações ou materiais que não cabem em um formato portátil. Gere GLB completo para outros usos quando solicitado ou quando fizer parte da entrega esperada.
- Não altere o edifício ou os assets durante a tarefa de embalagem, a menos que o usuário também tenha pedido uma correção de conteúdo.

## Prepare a biblioteca

Use a pasta de Assets que o usuário indicou. Neste projeto, a pasta indicada foi `G:\Meu Drive\CommandDeck\Assets`. Confira a estrutura atual antes de gravar. Organize os arquivos por tipo de conteúdo:

- Modelo inteiro em `3D\Mapas\<Nome do modelo>`.
- Peças independentes que possam ser reutilizadas em `3D\Props\<Nome do modelo>`.
- Mapas de textura realmente usados pelo modelo em `Texturas\PBR\<Nome do modelo>`.

Dê nomes curtos, descritivos e finais em português, salvo preferência diferente do usuário. Não ponha números de revisão, termos como `test`, `candidate` ou nomes temporários nos assets finais. Não crie um sidecar JSON nem uma imagem de revisão como rotina. Inclua esses arquivos somente se um consumidor do asset realmente precisar deles.

Faça cada peça reutilizável fácil de colocar novamente na cena. Preserve escala real, pivô, orientação, materiais e, quando pertinente, a posição local da peça móvel. Separe peças completas com valor de reutilização, como uma escada ou uma folha articulada. Evite transformar cada face ou pedaço decorativo em um arquivo próprio.

## Verifique a entrega

- Abra cada cena ou GLB final pelo importador do consumidor previsto. Confirme que geometria e materiais carregam, que todas as texturas necessárias estão embutidas ou entregues na pasta de texturas e que peças animadas conservam o movimento esperado.
- Faça uma conferência visual do modelo completo. Verifique especialmente falhas de junção, peças ausentes, materiais brancos inesperados, escala e origem da cena. Use uma captura local para essa inspeção sem tomar controle da tela do usuário.
- Confira hashes dos arquivos copiados e confirme que cada textura entregue é usada pelo modelo. Exclua mapas duplicados comparando conteúdo, não apenas nomes.
- Para mudanças de código, cenas ou configuração, siga a regressão documentada pelo próprio projeto. Não chame uma falha antiga de teste de asset. Registre resultados de recursos, gameplay e infraestrutura separadamente. Não reduza o escopo de gameplay para liberar a entrega do modelo.

## Limpe e encerre

A limpeza faz parte da entrega final. Depois de validar os arquivos finais, confira a biblioteca e a área de trabalho do modelo no projeto, incluindo pastas de saída e atalhos na raiz. Remova, na própria entrega, capturas e logs de revisão descartáveis, caches de prévias aposentadas, exportações substituídas, cópias redundantes e atalhos que ficaram sem destino. A entrega final autoriza essa limpeza dos intermediários comprovadamente obsoletos dentro do escopo. Respeite pedidos de manter uma prévia ou uma revisão específica.

Antes de remover uma pasta inteira, confira suas referências de carregamento, importação, geração e testes. Compare cópias por conteúdo. Preserve uma fonte editável capaz de reproduzir o modelo final, todas as suas dependências, assets compartilhados, saves, relatórios de regressão e arquivos históricos que o projeto manda manter. Se a revisão antiga contiver fonte única ainda necessária ou seu uso estiver incerto, preserve o que for necessário e siga com a limpeza dos demais itens. Mantenha scripts, capturas e exportações de verificação da entrega em uma pasta temporária pelo tempo necessário.

Confira os caminhos absolutos antes de mover itens. Prefira a Lixeira a uma exclusão definitiva. Após a limpeza, liste as pastas finais, confira que os arquivos necessários continuam acessíveis e informe quantos arquivos saíram da área de trabalho. Se os arquivos foram para a Lixeira, descreva o tamanho removido do projeto sem tratá-lo como espaço já liberado no disco.

Encerre com os caminhos diretos do modelo completo, dos componentes e das texturas, a localização do asset no projeto, o atalho da prévia se existir e um resumo curto das verificações ou limitações pendentes.

Em entregas para o projeto inteiro, resuma quantos modelos e componentes foram entregues, quais recursos são compartilhados, a estrutura de pastas, a limpeza executada e o espaço efetivamente liberado.
