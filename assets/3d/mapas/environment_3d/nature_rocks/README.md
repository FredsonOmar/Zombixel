# Props naturais — lote 01

Três modelos estáticos autorais para o cenário: rocha arredondada, pedra irregular e laje rochosa.

- GLBs: `rock_rounded.glb`, `rock_fractured.glb`, `rock_slab.glb`.
- 5.120 triângulos cada; um mesh e um material por modelo.
- Geometria procedural local em Mixar 4.3.5; sem gerador externo.
- Fontes editáveis e builder: `tools/nature_rocks/`.
- Validação estrutural do GLB e render após reimportação: `output/nature-rocks-01/validation.json` e pranchas/renders no mesmo diretório.
- Escala artística provisória. Os três GLBs foram importados e instanciados em fixture Godot 4.7.2 isolada, com os mesmos hashes dos canônicos; a apresentação na cena do jogo, integração/gameplay, colisão/LOD e aprovação estética permanecem pendentes.
