# Arquitetura e organização

## Princípios

- Uma responsabilidade por diretório; dados não são código.
- O runtime depende de `codigo/` e `dados/`; ferramentas não são dependências de gameplay.
- A campanha é a composição dos sistemas. Jogador, inimigos, combate, mundo e interface não devem conhecer a cena principal.
- Apresentação não altera estado autoritativo de gameplay.
- Toda migração preserva `.uid`, contratos públicos de nós e compatibilidade de saves.

## Mapa

| Caminho | Responsabilidade |
|---|---|
| `codigo/sistema/` | campanha, sessão, persistência, rede, áudio e composição |
| `codigo/mundo/` | layout, geração, streaming e geometria do mundo |
| `codigo/mundo/residencial/` | módulos da cena residencial |
| `codigo/mundo/vegetacao/` | grama, arbustos e resposta de contato |
| `codigo/apresentacao/` | câmera, iluminação, materiais runtime e cutaway |
| `codigo/mundo/streamed_materials.gd` | fábrica dos materiais triplanares do streaming |
| `codigo/apresentacao/camera_isometrica.gd` | construção e enquadramento da câmera ortográfica |
| `codigo/jogador/`, `inimigos/`, `combate/`, `interface/` | domínios de gameplay |
| `codigo/prototipos/` | demonstrações que não pertencem à campanha |
| `dados/mundo/` | manifests e layouts de composição |
| `dados/iluminacao/` | perfis tipados de iluminação |
| `dados/itens/` | catálogo, receitas, progressão e protocolo de saves |
| `cenas/principal/` | entrada da campanha |
| `cenas/prototipos/` | inspeção e demonstrações |
| `assets/` | arte e seus metadados de aprovação |
| `ferramentas/` | catálogo, importação fora do runtime, captura e geração |
| `tools/` | exceção temporária do importador referenciado por `.import` |
| `testes/` | regressão recursiva por domínio |
| `.regression/` | executor central; nunca criar runner paralelo |

## Iluminação

`dados/iluminacao/campanha.tres` contém os valores do rig compartilhado. O schema está em `codigo/apresentacao/iluminacao/perfil_iluminacao.gd`; a aplicação e o ciclo estão em `rig_iluminacao_3d.gd`.

A campanha continua dona de `campaign.minute`. O rig não escreve em sessão, progresso ou saves. `LateAfternoonSun`, `Moonlight` e `WorldEnvironment` são contratos preservados para testes e ferramentas de captura.

A cena residencial pode sobrescrever seu preset de inspeção, mas essas decisões devem permanecer na camada de apresentação. `dados/iluminacao/residencial.tres` preserva SDFGI e sombras ortogonais; a campanha usa duas divisões de sombra com blend, distância de 80 m e fade a partir de 0,8.

O ciclo continua sendo aplicado somente quando `campaign.minute` muda. Não há exposição automática: objetos claros e HUD não alteram o brilho da cena. Os perfis não escrevem em sessão, progresso ou saves.

## Dependências permitidas

- `sistema/` pode compor mundo, apresentação, jogador, inimigos, combate e interface.
- `mundo/` pode usar `nucleo/` e dados; não depende de HUD ou campanha.
- `apresentacao/` aplica dados visuais; não decide gameplay.
- Ferramentas podem importar runtime para captura, mas runtime não importa ferramentas.
- Exceção: `tools/importar_bloco_residencial.gd` permanece em `tools/` porque um `.import` existente o referencia.
- Os diretórios curados de assets (`3d/`, `weapons/`, `actors/`, `urban/`, etc.) preservam seus nomes e sidecars; não são renomeados apenas para trocar rótulos.

## Migração concluída nesta etapa

- Manifesto de landmarks e JSON residenciais movidos para `dados/mundo/`.
- Rig de iluminação movido para `codigo/apresentacao/iluminacao/`.
- Módulos `residential_*` agrupados em `codigo/mundo/residencial/`.
- Contato de vegetação agrupado em `codigo/mundo/vegetacao/`.
- Cenas de entrada movidas para `cenas/principal/`; protótipos para `cenas/prototipos/`.
- Scripts do banco movidos para `codigo/prototipos/banco/`.
- Catálogos estáticos extraídos para `dados/mundo/conteudo_mundo.gd` e `dados/itens/conteudo_sessao.gd`, sem leitura em construtores.
- Ferramentas movidas para `ferramentas/`; somente o importador exigido por `.import` permanece em `tools/`.
- Perfis residencial e de campanha separados em `dados/iluminacao/`.

## Validação

```bash
python .regression/test_runner.py
python .regression/run.py
```

Headless valida comportamento, não qualidade visual. Mudanças de iluminação exigem capturas renderizadas e revisão humana.
