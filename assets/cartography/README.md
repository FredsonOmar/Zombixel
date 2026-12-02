# Cartografia — recursos autorais locais

Arte vetorial SVG escrita no projeto e malhas procedurais determinísticas. Sem serviço generativo, modelos externos, downloads ou geração em runtime/regressão. `author_assets.py` usa somente stdlib Python e uma seed fixa para pequenos detalhes de fibras; todos os recursos finais já estão entregues.

## API de integração

```gdscript
const Props = preload("res://codigo/mundo/cartography_props.gd")
var visual: Node3D = Props.create_prop("map") # map | paper | pencil | pen
contents.add_child(visual)
icon.texture = load(Props.ICONS["map"])
background.texture = load(Props.PAPER_BACKGROUND)
recipe.texture = load(Props.RECIPE_THUMBNAIL)
```

- `static create_prop(kind: String) -> Node3D`: nó visual novo, destacado, sem colisão, inventário, scripts de estado ou dependência da cena principal. Tipo desconhecido retorna `null` e emite erro explícito.
- Metros, Y para cima; origem ao centro da pegada no chão. Papel/mapa deitados no plano XZ; ferramentas ao longo de X, ponta para -X. A escala de apresentação/loot e colisões ficam com o integrador.
- Mapa: aproximadamente 0,36 × 0,25 m, quatro painéis sanfonados com dobras reais, casca de 1,5 mm e duas folhas inferiores com bordas separadas. Papel: aproximadamente 0,28 × 0,37 m, casca real com vincos/cantos sutilmente amassados.
- Lápis: corpo hexagonal, madeira afiada, grafite, virola e borracha. Caneta: corpo, empunhadura com nervuras, ponta metálica, tampa e clipe 3D elevado. Os pequenos detalhes não impõem contagens ou regras de gameplay.
- As folhas 3D reutilizam `paper_background.svg`, **sem geografia ou linhas de mapa**. Os rabiscos do ícone são somente decorativos e não têm ligação com o mundo real/seed do jogo.

## Imagens e textura

| Caminho relativo a `assets/cartography/` | Dimensões | Uso |
|---|---:|---|
| `map.svg` | 128 × 128 | Ícone de mapa dobrado, fundo transparente |
| `paper.svg` | 128 × 128 | Ícone de papel, fundo transparente |
| `pencil.svg` | 128 × 128 | Ícone de lápis, fundo transparente |
| `pen.svg` | 128 × 128 | Ícone de caneta, fundo transparente |
| `paper_background.svg` | 1024 × 640 | Textura/base bege envelhecida: fibras, manchas e amassados nas bordas; centro limpo |
| `recipe.svg` | 384 × 144 | Composição dos mesmos vetores: papel + lápis/caneta → mapa; sem texto ou quantidades |

`map_folded.svg` e `map_recipe.svg` são aliases byte a byte de `map.svg` e `recipe.svg`, preservados após a escolha dos nomes finais pelo integrador; não são imagens distintas. As constantes públicas apontam aos nomes finais curtos.

## Letras manuscritas portáteis

`handwritten_labels.gd` contém glifos de traço autorais (não é `Font`/TTF nem depende de Segoe Print ou Roboto). Desenha capitais de lápis com leve inclinação e irregularidade determinística. Cobre A–Z, 0–9, espaço, `- / . ' & ?` e os acentos portugueses ÁÀÂÃÉÊÍÓÔÕÚÜÇ; letras minúsculas são apresentadas em capitais. `supports(text)` informa caracteres não cobertos; o desenho mostra `?` e avisa em vez de fingir cobertura.

```gdscript
const Hand = preload("res://assets/cartography/handwritten_labels.gd")
# Dentro de CanvasItem._draw(), depois dos traços das ruas:
Hand.draw_label(self, "Hospital São José", label_top_left, 14.0, Color("#454537"))
# Para posicionamento/limites, inclui altura dos acentos:
var label_size: Vector2 = Hand.measure_label("Hospital São José", 14.0)
```

A prancha inclui uma amostra sobreposta. A imagem `paper_background.svg` em si continua completamente sem texto/grafia no centro.

## Autoria e validação

Regeneração explícita opcional: `python assets/cartography/author_assets.py`. Não requer pip/rede. A regressão carrega os recursos prontos; não chama o autorador.

`tests/cartography_assets_checks.gd` verifica importação, dimensões/transparência, criação dos quatro props, malhas/materiais, UVs, cascas fechadas, winding horário compatível com Godot, dobras não coplanares, espessura/folhas, ausência de física e região central limpa. O marcador `RESULT` declara `kind: recursos`; estas verificações **não são gameplay**, nem aprovação visual humana. O runner atual ainda classifica nomes novos de suítes Godot como gameplay por padrão: o integrador deve manter a contagem destes checks separada ao apresentar resultados, sem alterar gameplay para satisfazê-los.

`preview_props.gd` é um harness gráfico explícito, não é cena de gameplay nem teste descoberto. Executar em cópia isolada importada:

```text
Godot.exe --path <copia> --rendering-method gl_compatibility --audio-driver Dummy --script res://assets/cartography/preview_props.gd -- --output=<captura.png>
```

A prancha mostra os quatro props reais, quatro ícones, textura e receita. A luz da prancha não usa sombras: o shadow map em pequenas folhas submilimétricas pode causar aliasing nas prévias ortográficas. Isso não modifica a iluminação/flags dos props em produção. Conferir iluminação, escala e sombras na integração real separadamente.

Não foram alterados HUD, root, model, state, pipeline de catálogo, handoff, journal, assets existentes ou saves.
