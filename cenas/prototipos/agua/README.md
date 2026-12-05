# TASK-002 — Rodada 1: superfície do canal

Protótipo visual independente, com dois canais de 8 m, superfície a -0,36 m e câmera ortográfica no ângulo da campanha. O material atual está à esquerda e o novo à direita. O shader usa coordenadas de mundo e atenua cristas subpixel. Não altera colisão, terreno, travessias ou regras de jogo.

Abra `res://cenas/prototipos/agua_canal_preview.tscn` e execute a cena (F6). Para capturas, passe `-- --capture <arquivo.png> [segundo.png]` ao executar a cena em modo gráfico.

Evidência local: `output/agua_preview_project/comparativo_hd.png`, `comparativo_hd_frame2.png`, `comparativo_640.png`. Godot 4.7.2 Forward+ executou a cena isolada sem erros; comparação de dois recortes de 200 × 180 px em quadros sucessivos: material antigo 0 pixels alterados, novo 31.227 pixels alterados. Captura visual não é regressão de gameplay. A regressão completa não foi executada nesta rodada.

Integração pendente: o material de campanha ainda é criado em `codigo/mundo/streamed_materials.gd`. A alteração desse arquivo, fora do escopo reservado da TASK-002, depende de coordenação com a integração. Validar na campanha real antes de aprovar a aparência ou aplicar alterações às margens.
