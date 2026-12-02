# Fibras colhidas — revisão visual 02 em staging

## Defeito e limite do diagnóstico

Estudo01: nove tiras largas quase paralelas com intervalos repetidos e pontas alinhadas, leitura de pente/varetas em vez de punhado de fibras. A inspeção do pai e o trecho recuperado da revisão de direção de arte `deleg_c7426fff` concordam nesse diagnóstico. O transcript disponível truncou o brief completo; não se afirma que os números abaixo foram prescritos pelo gerente. Esta é uma proposta paramétrica independente do pai sob a autorização contínua, sem nova espécie ou mecânica.

## Comparações fotográficas verificadas

Fotos do fabricante Procotex baixadas/decodificadas e pixels inspecionados em `references/harvested-fiber-tuft/`. A foto `hackled-flax-e1632991701245-540x315-comparison.jpg` é um detalhe de grupo de fibras alinhadas com fios finos/soltos e contorno irregular; suporta finura e variação de extremidades, não proporção do objeto completo, escala ou verso. `scutched-flax-comparison.jpg` mostra vários maços dobrados/agrupados, não um único asset montado. `scutched-flax-2-comparison.jpg` é contexto de fardos embalados num armazém, não referência de modelagem individual. `cottonized-flax-1-540x315-comparison.jpg` é detalhe de massas fofas/emaranhadas, família de processamento diferente; comparação secundária, não combinar automaticamente com feixe de fios longos.

Essas fotos de linho **não selecionam linho como planta do jogo**. Identidade/foto/uso de comparação e autorização de redistribuição são estados distintos: redistribuição não estabelecida. Fotos não são texturas e não serão embutidas no GLB. Escala/parte oculta e espécie do asset final continuam indefinidas.

## Unidade limitada da revisão

- Um punhado processado quase planar,64fios finos fechados com comprimentos/offsets/larguras variáveis; não uma planta, nó, corda, maço amarrado ou algodão fofo.
- O contrato utiliza **25seções/8vértices transversais por fio**, explícitos em `nominal.json`. As contagens antigas eram escolhas artísticas do agente, não requisito humano; continuam revisáveis.
- Comprimentos0,103...0,149m e deslocamentos menores são propostas artísticas, não medidas das fotos. Raios pequenos e proporções mais próximas de fio do que tira larga; pontas afuniladas e desencontradas, onda comum suave com pequenas irregularidades individuais.
- Três cores palha próximas/material fosco analítico, sem mapas/fibrilas inventadas. Não resolver a silhueta com ruído ou copiar fotos.
- A matriz exata de centros/raios/material por fio é escrita pelo pai antes do builder. `author_spec.py` é determinístico e `nominal.json` é fonte declarativa independente da exportação.

Préflight nominal executado: **2.016pares de fios**, separação conservadora por segmentos com intervaloX sobreposto/centroY linear/envelope máximo de raioY; mínimo **0,00023283907009832822m**, maior que tolerância1e-5m. Isso cobre o desenho nominal, não valida um futuro GLB; a mesma análise deve ser aplicada após correspondência de todas as superfícies exportadas. Sem fecho convexo do punhado curvo. Partes centrais inferiores emZ0, pontas finas levemente elevadas intencionalmente; sem estabilidade/força/manufatura certificadas.

## Preservação e gates

Estudo01 SHA `9670c20337bb53d1bc29369b7bb3b832bc14b2420b166c4c90204f3f47e32230`, GLB/capturas/receita/documentação identificados em `study-01-freeze.json` continuam intactos. Nada será substituído só por existir novo bruto. Fontes novas exclusivamente `ferramentas/harvested_fiber_tuft/revision_02/`, saídas `output/harvested-fiber-tuft/refinement-02/`.

Primeiro raw02 delegado `deleg_9c38416e`; exportação e inspeção real ainda pendentes neste registro. Pai mantém geometria independente, normais/tangentes/recursos, repetibilidade, render do GLB exato, comparação visual com estudo01, publicação guardada e launcher real. Espécie/planta colhível, ícone, coleta, gameplay, Godot, colisões/LODs e integração não autorizados por esta revisão. STOP/handoff/jornal intactos; estética humana pendente.
