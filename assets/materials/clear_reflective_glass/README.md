# Vidro incolor refletivo — recurso reutilizável30

Material autoral para **Godot4.7.2**, independente do prédio e de sua inspeção. Esta pasta pode ser copiada para outro projeto mantendo os arquivos juntos: referências e includes são relativos. Não depende de fotos, HDRIs, texturas, UVs, nomes de nós, scripts residenciais ou downloads.

## Usar
1. Na malha que representa somente o vidro, atribua o `.tres` ao **Surface Material Override** da superfície de vidro. Não aplique ao caixilho/madeira nem a todas as superfícies de uma malha mista.
2. Escolha o preset:
   - `vidro_incolor_solido.tres`: vidro com espessura e normais externas, como uma caixa fina fechada. Culling traseiro evita desenhar a chapa inteira duas vezes.
   - `vidro_incolor_chapa.tres`: uma única superfície sem espessura; funciona vista pela frente e por trás. Não usar em sólidos fechados com duas faces sobrepostas.
   - `vidro_incolor_destaque.tres`: mesmo sólido, reflexo realçado artisticamente; é o preset usado na sacada30. Não é uma medição óptica da foto.
3. Garanta uma fonte de reflexão na cena: um `WorldEnvironment` com céu e/ou um `ReflectionProbe` que capture o entorno real. `probe_template.tscn` é apenas um ponto de partida, não uma configuração automática.
4. Posicione o probe perto da chapa, envolvendo o objeto sem pôr sua origem dentro da parede. O offset do exemplo aponta para +Z: ajuste à orientação do seu objeto. Evite volumes muito grandes para objetos próximos; um cubemap único distante produz erros de paralaxe. Teste ao mover a câmera.
5. O probe de exemplo usa captura única e não acrescenta luz ambiente difusa. Ele afeta as camadas padrão. Para restringir, use uma camada de vidro própria e configure `reflection_mask` no probe, preservando a camada que a câmera vê.

O material **não cria prédios ou interiores** e não leva o entorno da sacada junto. Se só existir céu, só haverá céu para refletir. Não remova paredes reais para fabricar transparência.

## Ajustes no Inspector

| Parâmetro | Base | Destaque | Significado |
|---|---:|---:|---|
| `index_of_refraction` |1.5|1.5|Controle da aproximação de Fresnel. Proposta de vidro comum, não leitura da referência.|
| `two_interfaces` |true|true|Representa as duas interfaces do vidro na única fronteira desenhada.|
| `roughness_value` |0.025|0.025|Nitidez do reflexo; aumentar suaviza a imagem refletida, não a geometria atrás.|
| `reflection_strength` |1.0|2.0|Ganho artístico coerente de reflexão/atenuação.1.0 mantém a aproximação baseada no IOR;2.0 realça sua leitura no jogo.|
| `reflections_enabled` |true|true|Controle diagnóstico; desligado mostra apenas a atenuação, não um preset final.|

Duplique o `.tres` antes de mudar uma aplicação específica. O shader pode ser compartilhado; o preset pode ser exclusivo de uma janela, vitrine ou outra peça. Alterar um recurso compartilhado altera todos os seus usuários.

Na inspeção30, os sliders **Força do reflexo** e **Rugosidade** alteram só a instância temporária. Eles não gravam o preset no disco nem aplicam o material aos outros modelos.

## Qualidade e custo do ambiente
- A inspeção desktop30 usa cubemaps1024 e volumes locais por sacada para examinar o close. Isso não é obrigação deste material nem configuração aplicada ao projeto principal. Aumentar a resolução e o número de probes custa memória e tempo de captura; avalie256/512 antes de usar1024 numa cena maior.
- Use `UPDATE_ONCE` para entorno estático; atualize quando o ambiente realmente mudar. A captura única não reflete automaticamente alterações posteriores em objetos fora do ciclo de atualização.
- A transparência continua sujeita à ordenação do renderer. Verifique chapas sobrepostas e objetos transparentes vizinhos no destino.

## O que foi refinado
A reflexão não é mais somada, já tonemapeada, sobre um fundo quase branco pelo caminho premultiplicado. O shader pede ao lóbulo especular nativo a radiância refletida e a mistura com o fundo pela mesma fração de Fresnel. O uso interno de `METALLIC=1` serve apenas como portador desse lóbulo sem difusa; não declara o vidro como metal. O material final combina reflexão e transmissão aparente uma vez, sem filme difuso branco ou pixels copiados de uma fotografia.

É uma **aproximação de vidro fino em tempo real**: não há refração traçada, absorção espectral, cáusticas, espessura óptica medida ou reflexão planar exata. `two_interfaces` usa uma soma aproximada de interfaces paralelas; o BRDF e o processamento de cor continuam sendo os do motor.

## Validação e limites
O pacote de materiais foi carregado e desenhado numa fixture independente, sem os modelos ou scripts do prédio: sólido, chapa vista dos dois lados, alvo quadriculado atrás e objetos reais atrás da câmera para testar reflexão. Ensaios executados em Compatibility/OpenGL, Forward+/Vulkan e Mobile/Vulkan no desktop; isto não é teste num celular real nem garantia de paridade de cor entre renderers.

Em cada renderer, IOR1 reproduziu o controle sem vidro nas regiões medidas e o contraste do fundo permaneceu visível. Nos dois modos Vulkan, este build do motor emitiu ao sair um aviso de7 texturas/RIDs; o mesmo aviso apareceu num controle só com sky/probe nativos, sem nenhum shader deste pacote. Nenhum erro de compilação ou script foi observado nos ensaios finais. Os logs e imagens ficam em `output/glass-refinement30/`; não confundir validação técnica com aprovação estética.

Fontes consultadas para API e semântica: documentação oficial de spatial shaders, ReflectionProbe e ProjectSettings, e implementação GLES3 de F0 e composição do Godot. Valores e acabamento desta revisão são propostas locais; a referência do usuário não foi usada como textura.
