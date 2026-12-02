# Farol costeiro octogonal — autoria bruta local

Origem: geometria original por script Mixar/bpy, materiais analíticos, sem fontes externas ou texturas. Unidade nominal em metros e autoria Z-up; GLB exportado Y-up. Dimensões artísticas revisáveis; nenhum significado de navegação, engenharia ou certificação.

`build.py` cria a geometria diretamente, sem ler `specification.json`. `specification_generator.py` fixa independentemente o contrato nominal, sem ler o construtor nem o GLB. `specification.json` lista malhas, faces, materiais, funções e apoios. `run_pair.py` registra dois processos Mixar e snapshots. `render.py` reimporta o GLB e registra quatro vistas.

Resultados em `output/coastal-octagonal-lighthouse/raw-build/` e `raw-render-v2/`. A primeira tentativa `raw-render/` é preservada; a vista superior estava muito vertical e ocultava a lanterna. A segunda usa elevação oblíqua. O detalhe enquadra cornija, lanterna e cobertura; o recorte inferior é deliberado. A autoria e inspeção dos renders não substituem auditoria independente de malhas/contatos, aprovação estética humana, importação Godot, integração ou testes de runtime. Não há abertura/interior, luz funcional, colisão ou gameplay.
