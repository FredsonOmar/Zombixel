# Zombixel — catálogo visual

## Organização do projeto

- `codigo/`: runtime separado por domínio; apresentação e iluminação ficam em `codigo/apresentacao/`.
- `dados/`: manifests, composição do mundo, catálogos de itens e perfis de iluminação versionáveis.
- `cenas/principal/`: entrada da campanha; `cenas/prototipos/`: inspeção e demonstrações.
- `assets/`: arte curada e metadados de aprovação; `ferramentas/`: catálogo, captura e importação fora do runtime.
- `testes/`: regressões recursivas; `.regression/`: executor central e relatórios isolados.
- `tools/`: apenas o importador que ainda é exigido por um `.import` existente.

O mapa de dependências está em `docs/main/ARQUITETURA.md`. Para trabalhar uma melhoria por vez, use os cartões de `docs/main/PLANO_DE_TAREFAS.md`.

## Abrir o catálogo

Dê dois cliques em **`Abrir catálogo visual`** (atalho real do Windows, `pythonw ferramentas/open_asset_catalog.py`). Ele verifica alterações **somente ao abrir** e abre uma janela própria do Microsoft Edge. O servidor somente leitura fica em `127.0.0.1`, numa porta livre, **apenas enquanto essa janela existe**. Fechar a janela ou encerrar/crashar o navegador encerra servidor e processo lançador; não há watcher, atualização por polling, serviço residente ou inicialização com Windows.

**`Catalogo visual.html`** agora é uma entrada informativa leve, não uma cópia portátil. Use o atalho para abrir o catálogo completo: modelos 3D individuais com arraste/zoom, capturas reais Godot, personagens/animações, Texturas e Assets 2D. Nenhum asset/modelo é incorporado em Base64. As imagens originais e os GLBs/capturas exportados são servidos por URL local; o renderizador fica em `ferramentas/catalog_ui/`, sem dependência de scratch, CDN ou Internet.

Os artefatos ficam em `output/asset_catalog_open/`, fora do jogo e dos inputs observados. `light-state.json` reconcilia hashes das fontes, categorias, IDs e exports; `catalog.html` é o frontend pequeno. O fingerprint separado do motor permite alterar o frontend/classificador sem recapturar geometria. Fontes/exports do motor alterados geram uma nova pasta imutável em `generations/`; uma abertura sem alterações reutiliza a geração. Falha/inventário inválido/fontes mudando durante captura preservam o manifesto e exports anteriores. O jornal guarda somente frontend/manifesto pequenos, nunca uma cópia do HTML antigo pesado. O atalho não executa testes de gameplay nem altera assets/scripts/cenas/saves.

O servidor não publica diretórios do projeto: permite apenas as imagens/modelos/capturas do manifesto e o código UI necessário, exige sessão aleatória, verifica Host/Origin e rejeita escrita e caminhos não permitidos. Edge usa perfil exclusivo deste projeto e Job Object Windows, sem encerrar outros navegadores. `window-session.json` e `last-window-result.json` registram encerramento e reaproveitamento; `last-error.txt` registra falhas. Só uma janela própria pode ser aberta por vez.

### Categorias de imagens

- **Texturas**: mapas consumidos por materiais (albedo/normal/etc.), incluindo atlas UV. O classificador rastreia atribuições, parâmetros de helpers em `.gd` e referências de recursos `.tres`/`.tscn`; não considera todo PNG urbano uma textura.
- **Personagens**: atlases e animações atuais, props de personagem e arte direcional anterior da mesma família (preservada, não apresentada como animação atual).
- **Assets 2D**: sprites de cenário/itens e o fundo urbano utilizados como arte 2D.
- **Imagens**: arte avulsa sem consumidor de material/sprite identificado; a aba só aparece quando houver itens.

Cada arquivo mantém seu ID de origem, mesmo quando dois arquivos têm bytes iguais. O checkpoint inclui categoria e evidências por fonte; a publicação valida ID, bytes, categoria e painel sem omissões/duplicações. O classificador em `ferramentas/catalog_image_categories.py` participa do fingerprint da atualização. A classificação é análise estática dos usos suportados, não execução de código arbitrário de carregamento.

Executar `ferramentas/asset_preview_server.py` diretamente também encaminha ao lançador de janela; a antiga porta fixa 8765 não é usada. As rotinas explícitas de empacotamento standalone no módulo legado existem apenas para regressões históricas, não são dependência de produção e não geram backup automático.
