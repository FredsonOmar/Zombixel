# Benchmark gráfico de hordas — TASK-004

Cena isolada com os atores reais da campanha, sem iniciar IA de perseguição, combate, carregamento de mapa ou saves. Os sprites mantêm o relógio de caminhada e os modelos executam a apresentação procedural. Piso físico, câmera ortográfica, luz direcional com sombras, ambiente fixo. A formação em grade e os IDs são determinísticos. A janela usa as configurações do projeto, VSync desligado e sem limite de FPS.

## Executar

Na raiz do worktree:

```powershell
& $env:GODOT_BIN --path . --rendering-method forward_plus --resolution 1280x720 res://testes/voxel_horde_benchmark.tscn
```

Opções após `--`: `--warmup=60`, `--samples=180`, `--all-visible` (amplia a câmera para enquadrar a horda), `--capture-dir=<diretório existente>`. `--smoke` é somente uma checagem de construção headless, sem métricas gráficas.

O log emite HORDE CONFIG, HORDE SAMPLE por tamanho e HORDE RESULT ao concluir. Tempos são intervalos de parede entre quadros, não tempos exclusivos de GPU. FPS é 1000 dividido pelo tempo médio. Os contadores de renderização incluem toda a cena e os passes do motor, não somente os infectados. Os níveis de LOD incluem margens de segurança fora da tela. Não interpretar tier 0 como contagem exata de personagens visíveis.

## Primeira medição (curta)

Godot 4.7.2, Forward+, Vulkan, AMD Radeon RX 6600, janela 1280x720, viewport lógico 640x360, câmera fixa, 10 quadros de aquecimento e 10 amostras por tamanho. Execução gráfica concluída com código 0.

| Atores | FPS médio | Quadro médio (ms) | P95 (ms) | Draw calls | Primitivas |
|---:|---:|---:|---:|---:|---:|
| 50 | 12,44 | 80,415 | 111,264 | 1098 | 455600 |
| 100 | 3,83 | 260,852 | 295,758 | 1218,1 | 911264 |
| 200 | 1,79 | 558,394 | 607,882 | 1553,2 | 1808226 |
| 500 | 0,74 | 1343,078 | 1488,595 | 1820 | 3090532,8 |

Capturas PNG e log local em `.godot/horde_benchmark/` (não versionados). O teste headless também emitiu quatro amostras, mas excedeu o timeout do executor na finalização; não foi considerado aprovado.

Esses números são uma linha de base preliminar, não representam FPS da campanha nem isolam custo de CPU/GPU. Repetir com aquecimento maior e comparar sombras ligadas/desligadas e poses congeladas/animadas antes de atribuir o gargalo a um subsistema. O benchmark não integra a suíte automática de gameplay.
